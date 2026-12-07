#!/usr/bin/env python3
"""Run multiple AI models via OpenCode against live headless CamCraft MCP on demo_bracket.step.

For each model:
  1. Creates an isolated git-initialized workspace with ONLY demo_bracket.step + spec.json.
  2. Wires the pinned CamCraft 0.29 CLI as a local stdio MCP server in opencode.json,
     denying bash/write/edit/external_directory so the model must program strictly via MCP.
  3. Runs `opencode run --auto --format json -m <model>` with a hard wall-clock timeout.
  4. Parses the JSONL event trace (wall time, turns, MCP tool calls, errors, tokens, cost).
  5. Extracts the actual tool table from program.camproj into setup.json.
  6. Scores program.nc with MillBill's exact 600,000-point B-rep swept-volume evaluator
     and ordered cutter-vs-remaining-stock entry replay (0.10 mm and 0.05 mm).
  7. Archives clean public receipts in results/demo_bracket/agent_mcp/<model_slug>/.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
HARNESS_DIR = Path(__file__).resolve().parent
PROMPT_FILE = HARNESS_DIR / "agent_mcp_prompt.md"
PART_STEP = REPO_ROOT / "parts" / "demo_bracket" / "demo_bracket.step"
PART_SPEC = REPO_ROOT / "parts" / "demo_bracket" / "spec.json"
DEFAULT_RESULTS = REPO_ROOT / "results" / "demo_bracket" / "agent_mcp"

PARTS_REGISTRY: dict[str, dict[str, Any]] = {
    "demo_bracket": {
        "prompt": HARNESS_DIR / "agent_mcp_prompt.md",
        "input_step": REPO_ROOT / "parts" / "demo_bracket" / "demo_bracket.step",
        "score_step": REPO_ROOT / "parts" / "demo_bracket" / "demo_bracket.step",
        "spec": REPO_ROOT / "parts" / "demo_bracket" / "spec.json",
        "stock_min": [-2.0, -2.0, 0.0],
        "stock_max": [122.0, 82.0, 21.0],
        "probe_cap_mm": 20.0,
        "no_default_blind_holes": False,
        "results_dir": REPO_ROOT / "results" / "demo_bracket" / "agent_mcp",
    },
    "yup_step_block": {
        "prompt": HARNESS_DIR / "agent_mcp_prompt_yup.md",
        "input_step": REPO_ROOT / "parts" / "yup_step_block" / "yup_step_block.step",
        "score_step": REPO_ROOT / "parts" / "yup_step_block" / "yup_step_block_zup_ref.step",
        "spec": REPO_ROOT / "parts" / "yup_step_block" / "spec.json",
        "stock_min": [-2.0, -2.0, 0.0],
        "stock_max": [102.0, 82.0, 31.0],
        "probe_cap_mm": 30.0,
        "no_default_blind_holes": True,
        "results_dir": REPO_ROOT / "results" / "yup_step_block" / "agent_mcp",
    },
}

DEFAULT_OPENCODE = Path(shutil.which("opencode") or "opencode")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def slugify_model(model: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", model).strip("_").lower()


def kill_tree(pid: int) -> None:
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        try:
            os.kill(pid, 9)
        except OSError:
            pass


def map_camcraft_tool(entity: dict[str, Any]) -> dict[str, Any] | None:
    """Convert a CamCraft .camproj tool entity into MillBill setup.json format."""
    t = entity.get("tool") or {}
    num = t.get("number")
    diam = t.get("diameter")
    if num is None or diam is None:
        return None
    kind = str(t.get("kind", "end_mill")).lower()
    name = str(entity.get("name") or f"T{num}")
    diam_mm = float(diam)
    tip_angle = float(t.get("tip_angle") or 0.0)
    corner_r = float(t.get("corner_r") or 0.0)

    if kind == "face_mill" or ("face" in name.lower() and diam_mm >= 30.0):
        return {
            "tool_number": int(num),
            "name": name,
            "category": "face_mill",
            "diameter_mm": diam_mm,
        }
    if kind in ("drill", "twist_drill", "spot_drill"):
        cat = "spot_drill" if kind == "spot_drill" else "twist_drill"
        return {
            "tool_number": int(num),
            "name": name,
            "category": cat,
            "diameter_mm": diam_mm,
            "shape_params": {
                "Diameter": diam_mm,
                "TipAngle": tip_angle if tip_angle > 0 else 118.0,
            },
        }
    if kind in ("taper", "chamfer_mill", "chamfer") or "chamfer" in name.lower():
        return {
            "tool_number": int(num),
            "name": name,
            "category": "chamfer_mill",
            "diameter_mm": diam_mm,
            "shape_params": {
                "Diameter": diam_mm,
                "CuttingEdgeAngle": tip_angle if tip_angle > 0 else 90.0,
                "TipDiameter": 0.0,
            },
        }
    if "thread" in kind or "thread" in name.lower():
        return {
            "tool_number": int(num),
            "name": name,
            "category": "thread_mill",
            "diameter_mm": diam_mm,
        }
    if kind == "ball_mill":
        return {
            "tool_number": int(num),
            "name": name,
            "category": "ball_endmill",
            "diameter_mm": diam_mm,
            "shape_params": {"Diameter": diam_mm},
        }
    entry: dict[str, Any] = {
        "tool_number": int(num),
        "name": name,
        "category": "endmill",
        "diameter_mm": diam_mm,
    }
    if corner_r > 0:
        entry["corner_radius_mm"] = corner_r
    return entry


def extract_setup_from_camproj(camproj_path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Read tools and operation summaries directly from a saved .camproj or .camproj.gz."""
    raw = camproj_path.read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    data = json.loads(raw.decode("utf-8"))
    tools: list[dict[str, Any]] = []
    ops: list[dict[str, Any]] = []
    for ent in data.get("entities", []):
        k = ent.get("kind")
        if k == "tool":
            mapped = map_camcraft_tool(ent)
            if mapped is not None:
                tools.append(mapped)
        elif k == "operation":
            op_info = ent.get("operation") or {}
            params = op_info.get("params") or {}
            op_type = next(iter(params.keys()), "unknown") if isinstance(params, dict) else "unknown"
            ops.append({
                "name": ent.get("name"),
                "order": op_info.get("order"),
                "tool": op_info.get("tool"),
                "type": op_type,
            })
    tools.sort(key=lambda x: x["tool_number"])
    ops.sort(key=lambda x: (x["order"] if x["order"] is not None else 999, str(x["name"])))
    setup = {
        "up": "+Z",
        "translation_mm": [0.0, 0.0, 0.0],
        "tools": tools,
        "operations": [],
    }
    return setup, ops


def parse_opencode_trace(trace_path: Path) -> dict[str, Any]:
    """Extract clean telemetry from an OpenCode --format json JSONL stream."""
    turns = 0
    cost_usd = 0.0
    tokens = {"input": 0, "output": 0, "reasoning": 0, "cache_read": 0, "cache_write": 0}
    tool_calls: list[dict[str, Any]] = []
    tool_counts: dict[str, int] = {}
    mcp_calls = 0
    mcp_errors = 0
    verify_calls = 0
    post_calls = 0
    last_verify_output: str | None = None
    text_chunks: list[str] = []
    errors: list[str] = []

    for raw_line in trace_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        etype = ev.get("type")
        part = ev.get("part") or {}

        if etype == "step_finish":
            turns += 1
            cost_usd += float(part.get("cost") or 0.0)
            tok = part.get("tokens") or {}
            tokens["input"] += int(tok.get("input") or 0)
            tokens["output"] += int(tok.get("output") or 0)
            tokens["reasoning"] += int(tok.get("reasoning") or 0)
            cache = tok.get("cache") or {}
            tokens["cache_read"] += int(cache.get("read") or 0)
            tokens["cache_write"] += int(cache.get("write") or 0)

        elif etype == "tool_use":
            tname = str(part.get("tool") or "")
            state = part.get("state") or {}
            status = str(state.get("status") or "")
            inp = state.get("input") or {}
            code_str = str(inp.get("code") or "") if isinstance(inp, dict) else ""
            out_str = str(state.get("output") or state.get("error") or "")
            is_err = (
                status.lower() == "error"
                or '"error"' in out_str[:300].lower()
                or "invalid parameters" in out_str[:300].lower()
                or "invalid arguments" in out_str[:300].lower()
                or "could not generate" in out_str[:300].lower()
                or out_str.lstrip().startswith(("Error:", "SyntaxError:", "TypeError:"))
            )
            tool_counts[tname] = tool_counts.get(tname, 0) + 1

            # OpenCode v2.2 Code-Mode calls MCP servers as `tools.camcraft.<method>(...)` or `tools["camcraft"]["<method>"](...)`
            cc_methods = re.findall(r'tools(?:\.camcraft\.|\["camcraft"\]\["|\[\'camcraft\'\]\[\')([a-zA-Z0-9_]+)(?:["\']\])?\s*\(', code_str)
            if not cc_methods and "camcraft" in code_str:
                cc_methods = re.findall(r'\b(?:cc|camcraft)\.([a-zA-Z0-9_]+)\s*\(', code_str)
            if cc_methods:
                for cm in cc_methods:
                    ckey = f"camcraft.{cm}"
                    tool_counts[ckey] = tool_counts.get(ckey, 0) + 1
                    mcp_calls += 1
                    if cm == "verify":
                        verify_calls += 1
                        last_verify_output = out_str[:1200]
                    if "post" in cm:
                        post_calls += 1
                if is_err:
                    mcp_errors += 1
            elif tname.startswith("camcraft"):
                mcp_calls += 1
                if is_err:
                    mcp_errors += 1
                if "verify" in tname:
                    verify_calls += 1
                    last_verify_output = out_str[:1200]
                if "post" in tname:
                    post_calls += 1

            tool_calls.append({
                "tool": tname,
                "camcraft_methods": cc_methods,
                "status": status,
                "is_error": is_err,
                "output_preview": out_str[:240],
            })

        elif etype == "text":
            txt = str(part.get("text") or "").strip()
            if txt:
                text_chunks.append(txt)

        elif etype == "error":
            err_obj = ev.get("error") or {}
            errors.append(str(err_obj.get("message") or err_obj)[:400])

    return {
        "turns": turns,
        "cost_usd": round(cost_usd, 6),
        "tokens": tokens,
        "total_tool_calls": len(tool_calls),
        "mcp_tool_calls": mcp_calls,
        "mcp_tool_errors": mcp_errors,
        "distinct_tools": len(tool_counts),
        "verify_calls": verify_calls,
        "post_calls": post_calls,
        "tool_counts": dict(sorted(tool_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "last_verify_preview": last_verify_output,
        "errors": errors[:10],
        "final_text": text_chunks[-1][:1500] if text_chunks else "",
        "trace_events": tool_calls,
    }


def normalize_feature_residuals(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return {
            str(k): {
                "within_pct": v.get("within_tol_pct"),
                "excess_cm3": v.get("excess_cm3"),
                "gouge_cm3": v.get("gouge_cm3"),
            }
            for k, v in raw.items()
            if isinstance(v, dict)
        }
    if isinstance(raw, list):
        out: dict[str, Any] = {}
        for item in raw:
            if isinstance(item, dict) and item.get("group"):
                out[str(item["group"])] = {
                    "within_pct": item.get("within_tol_pct"),
                    "excess_cm3": item.get("excess_cm3"),
                    "gouge_cm3": item.get("gouge_cm3"),
                }
        return out
    return {}


def write_workspace_config(
    work_dir: Path, camcraft_cli: Path, model: str, bolt_url: str
) -> None:
    cfg: dict[str, Any] = {
        "permission": {
            "external_directory": "deny",
            "bash": "deny",
            "edit": "deny",
            "write": "deny",
            "read": "allow",
        },
        "mcp": {
            "servers": {
                "camcraft": {
                    "type": "local",
                    "command": [str(camcraft_cli.resolve()).replace("\\", "/"), "mcp"],
                }
            }
        },
    }
    if model.startswith("bolt/"):
        model_id = model.split("/", 1)[1]
        cfg["provider"] = {
            "bolt": {
                "npm": "@ai-sdk/openai-compatible",
                "name": "Local Bolt (llama.cpp)",
                "options": {
                    "baseURL": bolt_url,
                    "apiKey": "local",
                },
                "models": {
                    model_id: {
                        "name": model_id,
                        "limit": {"context": 65536, "output": 8192},
                    }
                },
            }
        }
    (work_dir / "opencode.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def run_one_model(
    model: str,
    *,
    part_name: str,
    opencode_exe: Path,
    camcraft_cli: Path,
    millbill_python: Path,
    millbill_src: Path,
    freecad_cmd: Path,
    cache_dir: Path,
    work_root: Path,
    results_root: Path,
    timeout_sec: int,
    bolt_url: str,
    rescore_existing: bool = False,
) -> dict[str, Any]:
    part_cfg = PARTS_REGISTRY[part_name]
    input_step: Path = part_cfg["input_step"]
    score_step: Path = part_cfg["score_step"]
    part_spec: Path = part_cfg["spec"]
    prompt_file: Path = part_cfg["prompt"]

    slug = slugify_model(model)
    work_dir = work_root / part_name / slug
    if not rescore_existing:
        if work_dir.exists():
            shutil.rmtree(work_dir)
        work_dir.mkdir(parents=True, exist_ok=True)

        # Minimal isolated git workspace with only the public part + spec
        subprocess.run(["git", "init", "-q"], cwd=str(work_dir), check=True)
        shutil.copy2(input_step, work_dir / input_step.name)
        shutil.copy2(part_spec, work_dir / "spec.json")
        write_workspace_config(work_dir, camcraft_cli, model, bolt_url)

    prompt = prompt_file.read_text(encoding="utf-8")
    trace_path = work_dir / "trace.jsonl"
    stderr_path = work_dir / "stderr.log"

    env = os.environ.copy()
    env.pop("MSYS_NO_PATHCONV", None)
    env.pop("MSYS2_ARG_CONV_EXCL", None)

    if rescore_existing:
        timed_out = False
        rc = 0
        # Derive elapsed seconds from first and last trace event timestamps if available
        ts_vals = []
        for raw_l in trace_path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                t_ms = json.loads(raw_l).get("timestamp")
                if isinstance(t_ms, (int, float)):
                    ts_vals.append(float(t_ms))
            except Exception:
                pass
        wall_s = round((max(ts_vals) - min(ts_vals)) / 1000.0, 2) if len(ts_vals) >= 2 else 0.0
        print(f"\n=== [{model}] rescoring existing workspace (trace span={wall_s}s) ===", flush=True)
    else:
        cmd = [
            str(opencode_exe),
            "run",
            "--auto",
            "--format",
            "json",
            "-m",
            model,
            "--title",
            f"cam-bench-{slug}",
            prompt,
        ]

        print(f"\n=== [{model}] starting (timeout={timeout_sec}s) ===", flush=True)
        t0 = time.perf_counter()
        timed_out = False
        rc = -1
        with trace_path.open("w", encoding="utf-8") as out_fh, stderr_path.open("w", encoding="utf-8") as err_fh:
            proc = subprocess.Popen(
                cmd,
                cwd=str(work_dir),
                stdin=subprocess.DEVNULL,
                stdout=out_fh,
                stderr=err_fh,
                env=env,
            )
            try:
                rc = proc.wait(timeout=timeout_sec)
            except subprocess.TimeoutExpired:
                timed_out = True
                kill_tree(proc.pid)
                rc = -9
        wall_s = round(time.perf_counter() - t0, 2)

    trace = parse_opencode_trace(trace_path)
    print(
        f"=== [{model}] finished in {wall_s}s rc={rc} timed_out={timed_out} "
        f"turns={trace['turns']} mcp_calls={trace['mcp_tool_calls']} "
        f"mcp_errs={trace['mcp_tool_errors']} ===",
        flush=True,
    )

    # Locate posted NC and saved .camproj
    nc_candidates = sorted(
        [p for p in work_dir.rglob("*") if p.is_file() and p.suffix.lower() in (".nc", ".ngc") and p.stat().st_size > 0],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    camproj_candidates = sorted(
        [p for p in work_dir.rglob("*") if p.is_file() and p.name.lower().endswith((".camproj", ".camproj.gz")) and p.stat().st_size > 0],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    nc_path = nc_candidates[0] if nc_candidates else None
    camproj_path = camproj_candidates[0] if camproj_candidates else None

    out_dir = results_root / slug
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    setup_path: Path | None = None
    tool_map_source = "none"
    camproj_ops: list[dict[str, Any]] = []
    if camproj_path is not None:
        try:
            setup_obj, camproj_ops = extract_setup_from_camproj(camproj_path)
            if setup_obj["tools"]:
                setup_path = out_dir / "setup.json"
                setup_path.write_text(json.dumps(setup_obj, indent=2) + "\n", encoding="utf-8")
                tool_map_source = "camproj"
        except Exception as exc:
            trace["errors"].append(f"camproj_parse_error: {exc}")

    score_summary: dict[str, Any] | None = None
    entry_01_summary: dict[str, Any] | None = None
    entry_005_summary: dict[str, Any] | None = None
    nc_sha: str | None = None
    nc_bytes = 0

    if nc_path is not None:
        dest_nc = out_dir / "program.nc"
        shutil.copy2(nc_path, dest_nc)
        nc_sha = sha256_file(dest_nc)
        nc_bytes = dest_nc.stat().st_size
        if setup_path is None:
            tool_map_source = "default_demo_bracket_tools"

        # 1. Exact 600,000-point MillBill B-rep swept-volume scoring
        score_tmp = work_dir / "score_out"
        score_cmd = [
            str(millbill_python),
            str(HARNESS_DIR / "score_nc_millbill_exact.py"),
            "--nc", str(dest_nc),
            "--step", str(score_step),
            "--millbill-src", str(millbill_src),
            "--freecad-cmd", str(freecad_cmd),
            "--cache-dir", str(cache_dir),
            "--out-dir", str(score_tmp),
            "--stock-min", *[str(x) for x in part_cfg["stock_min"]],
            "--stock-max", *[str(x) for x in part_cfg["stock_max"]],
            "--probe-cap-mm", str(part_cfg["probe_cap_mm"]),
        ]
        if part_cfg["no_default_blind_holes"]:
            score_cmd.append("--no-default-blind-holes")
        if setup_path is not None:
            score_cmd += ["--setup", str(setup_path)]
        print(f"    scoring {dest_nc.name} ({nc_bytes} B, tools={tool_map_source})...", flush=True)
        sr = subprocess.run(score_cmd, capture_output=True, text=True, timeout=300, env=env)
        score_json_src = score_tmp / "millbill_exact_eval.json"
        if sr.returncode == 0 and score_json_src.exists():
            shutil.copy2(score_json_src, out_dir / "score.json")
            sdata = json.loads(score_json_src.read_text(encoding="utf-8"))
            st = sdata["millbill_standard"]["stats"]
            score_summary = {
                "surface_within_tol_pct": st["surface_within_tol_pct"],
                "surface_within_tol_pct_excl_expected": st.get("surface_within_tol_pct_excl_expected"),
                "excess_area_pct": st["excess_area_pct"],
                "gouge_area_pct": st["gouge_area_pct"],
                "excess_cm3": st["excess_cm3"],
                "gouge_cm3": st["gouge_cm3"],
                "cycle_time_min": sdata["gcode_cycle_time_millbill_est"]["total_min"],
                "parse_warnings": len(sdata.get("gcode_parse_warnings") or []),
                "skipped_ops": sdata["millbill_standard"].get("skipped_ops") or [],
                "feature_residuals": normalize_feature_residuals(
                    sdata["millbill_standard"].get("feature_residuals")
                ),
            }
            print(
                f"    SCORE: {score_summary['surface_within_tol_pct']:.2f}% within ±0.1mm | "
                f"excess {score_summary['excess_cm3']:.3f} cm³ | gouge {score_summary['gouge_cm3']:.3f} cm³ | "
                f"cycle {score_summary['cycle_time_min']:.2f} min",
                flush=True,
            )
        else:
            trace["errors"].append(f"scorer_failed rc={sr.returncode}: {(sr.stderr or sr.stdout)[:300]}")
            print(f"    SCORER FAILED rc={sr.returncode}: {(sr.stderr or sr.stdout)[:200]}", flush=True)

        # 2. Ordered cutter-vs-remaining-stock entry replay (0.10 mm & 0.05 mm)
        for cell, fname in ((0.1, "entry-0.1.json"), (0.05, "entry-0.05.json")):
            ecmd = [
                str(millbill_python),
                str(HARNESS_DIR / "check_demo_bracket_entries.py"),
                "--nc", str(dest_nc),
                "--millbill-src", str(millbill_src),
                "--cell-mm", str(cell),
                "--stock-min", *[str(x) for x in part_cfg["stock_min"]],
                "--stock-max", *[str(x) for x in part_cfg["stock_max"]],
                "--out", str(out_dir / fname),
            ]
            if setup_path is not None:
                ecmd += ["--setup", str(setup_path)]
            er = subprocess.run(ecmd, capture_output=True, text=True, timeout=180, env=env)
            if (out_dir / fname).exists():
                edata = json.loads((out_dir / fname).read_text(encoding="utf-8"))
                findings = edata.get("findings") or []
                esum = {
                    "ok": bool(edata.get("ok")),
                    "endmill_axial_contacts": sum(1 for f in findings if f.get("kind") == "axial"),
                    "rapids_into_stock": sum(1 for f in findings if f.get("kind") == "rapid"),
                    "unmapped_below_top_moves": len(edata.get("unmapped_below_top_moves") or []),
                    "operations_checked": len(edata.get("operations") or []),
                }
                if cell == 0.1:
                    entry_01_summary = esum
                else:
                    entry_005_summary = esum
            else:
                trace["errors"].append(f"entry_{cell}_failed rc={er.returncode}: {(er.stderr or er.stdout)[:200]}")

    # Write clean trace summary (scrubbing local workspace paths for public reproducibility)
    trace_summary = {k: v for k, v in trace.items() if k != "trace_events"}
    trace_summary["first_30_events"] = trace["trace_events"][:30]
    ts_json = json.dumps(trace_summary, indent=2) + "\n"
    wd_fwd = str(work_dir.resolve()).replace("\\", "/")
    wd_bck = str(work_dir.resolve()).replace("\\", "\\\\")
    ts_json = ts_json.replace(wd_bck, "<workspace>").replace(wd_fwd, "<workspace>")
    (out_dir / "tool_trace_summary.json").write_text(ts_json, encoding="utf-8")

    receipt = {
        "schema": "cam-mcp-benchmark.agent-run.v1",
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "part": part_name,
        "model": model,
        "slug": slug,
        "camcraft_cli_version": "0.29.0-fork-34c077d19",
        "camcraft_cli_sha256": sha256_file(camcraft_cli),
        "step_file": str(input_step.relative_to(REPO_ROOT)).replace("\\", "/"),
        "step_sha256": sha256_file(input_step),
        "prompt_file": str(prompt_file.relative_to(REPO_ROOT)).replace("\\", "/"),
        "prompt_sha256": sha256_file(prompt_file),
        "wall_s": wall_s,
        "returncode": rc,
        "timed_out": timed_out,
        "turns": trace["turns"],
        "cost_usd": trace["cost_usd"],
        "tokens": trace["tokens"],
        "mcp_tool_calls": trace["mcp_tool_calls"],
        "mcp_tool_errors": trace["mcp_tool_errors"],
        "distinct_tools": trace["distinct_tools"],
        "verify_calls": trace["verify_calls"],
        "post_calls": trace["post_calls"],
        "posted_nc": nc_path is not None,
        "nc_bytes": nc_bytes,
        "nc_sha256": nc_sha,
        "saved_camproj": camproj_path is not None,
        "camproj_operations_count": len(camproj_ops),
        "camproj_operations": camproj_ops,
        "tool_map_source": tool_map_source,
        "score": score_summary,
        "entry_0_1mm": entry_01_summary,
        "entry_0_05mm": entry_005_summary,
        "errors": trace["errors"],
    }
    (out_dir / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def rebuild_summary(results_root: Path, part_name: str = "demo_bracket") -> None:
    runs = []
    for rec_path in sorted(results_root.glob("*/receipt.json")):
        runs.append(json.loads(rec_path.read_text(encoding="utf-8")))
    runs.sort(
        key=lambda r: (
            -(r["score"]["surface_within_tol_pct"] if r.get("score") else -1.0),
            r.get("wall_s") or 99999.0,
        )
    )
    part_cfg = PARTS_REGISTRY[part_name]
    summary = {
        "schema": "cam-mcp-benchmark.agent-summary.v1",
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "part": str(part_cfg["input_step"].relative_to(REPO_ROOT)).replace("\\", "/"),
        "camcraft_cli": "0.29.0-fork-34c077d19",
        "run_count": len(runs),
        "runs": runs,
    }
    (results_root / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--part", choices=sorted(PARTS_REGISTRY.keys()), default="demo_bracket", help="Benchmark part to run")
    ap.add_argument("--models", nargs="+", required=True, help="OpenCode model IDs (e.g. opencode/deepseek-v4.1-flash-free)")
    ap.add_argument("--opencode-exe", type=Path, default=DEFAULT_OPENCODE, help="Path to opencode executable (default: from PATH)")
    ap.add_argument("--camcraft-cli", type=Path, required=True, help="Path to camcraft-cli executable")
    ap.add_argument("--millbill-python", type=Path, default=Path(sys.executable), help="Python interpreter with MillBill dependencies")
    ap.add_argument("--millbill-src", type=Path, default=Path(os.environ.get("MILLBILL_SRC", "millbill/src")), help="Path to millbill/src (or set MILLBILL_SRC)")
    ap.add_argument("--freecad-cmd", type=Path, default=Path(os.environ.get("FREECADCMD", "FreeCADCmd")), help="Path to FreeCADCmd (or set FREECADCMD)")
    ap.add_argument("--cache-dir", type=Path, default=REPO_ROOT / "out" / "brep-samples")
    ap.add_argument("--work-root", type=Path, default=REPO_ROOT / "out" / "agent_runs")
    ap.add_argument("--results-dir", type=Path, default=None)
    ap.add_argument("--timeout-sec", type=int, default=720)
    ap.add_argument("--bolt-url", type=str, default="http://127.0.0.1:18081/v1")
    ap.add_argument("--skip-summary", action="store_true", help="Skip rewriting summary.json (useful when running models in parallel)")
    ap.add_argument("--rescore-existing", action="store_true", help="Re-parse and rescore an existing workspace without re-invoking OpenCode")
    args = ap.parse_args()

    results_dir = args.results_dir or PARTS_REGISTRY[args.part]["results_dir"]
    results_dir.mkdir(parents=True, exist_ok=True)
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    args.work_root.mkdir(parents=True, exist_ok=True)

    for m in args.models:
        run_one_model(
            m,
            part_name=args.part,
            opencode_exe=args.opencode_exe,
            camcraft_cli=args.camcraft_cli,
            millbill_python=args.millbill_python,
            millbill_src=args.millbill_src,
            freecad_cmd=args.freecad_cmd,
            cache_dir=args.cache_dir,
            work_root=args.work_root,
            results_root=results_dir,
            timeout_sec=args.timeout_sec,
            bolt_url=args.bolt_url,
            rescore_existing=args.rescore_existing,
        )
        if not args.skip_summary:
            rebuild_summary(results_dir, args.part)

    if not args.skip_summary:
        print(f"\nUpdated {results_dir / 'summary.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
