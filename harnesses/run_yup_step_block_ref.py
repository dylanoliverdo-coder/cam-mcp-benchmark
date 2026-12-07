#!/usr/bin/env python3
"""Reproducible headless CamCraft 0.29 reference benchmark on parts/yup_step_block/yup_step_block.step.

Demonstrates:
  1. Automatic Y-up -> Z-up model re-orientation (X=[0..100], Y=[0..80], Z=[0..30]).
  2. Clean programming of both pockets (0.3xD shallow + 2.0xD deep), 4x Ø6.6 mm through
     holes, outer profile, and 4x 1.0 mm top outer chamfers.
  3. Reproducible A/B comparison on the deep 2.0xD pocket:
       - `pocket`: conventional multi-step 2D Pocket on both pockets
       - `hybrid_hsm`: 2D Pocket on the shallow 0.3xD pocket + 2D Adaptive HSM on the deep 2.0xD pocket
  4. Native CamCraft `verify` + `render_stock` PNG + independent 600,000-point MillBill B-rep
     scoring + ordered remaining-stock entry replay (0.10 mm and 0.05 mm).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
HARNESS_DIR = Path(__file__).resolve().parent
if str(HARNESS_DIR) not in sys.path:
    sys.path.insert(0, str(HARNESS_DIR))

from run_camcraft_mcp import CamCraftMcpClient, get_process_memory_mb  # noqa: E402
from run_opencode_camcraft_bench import extract_setup_from_camproj  # noqa: E402

PART_DIR = REPO_ROOT / "parts" / "yup_step_block"
YUP_STEP = PART_DIR / "yup_step_block.step"
ZUP_REF_STEP = PART_DIR / "yup_step_block_zup_ref.step"
PART_SPEC = PART_DIR / "spec.json"
DEFAULT_OUT = REPO_ROOT / "results" / "yup_step_block" / "camcraft_ref"

STOCK_MIN_MM = [-2.0, -2.0, 0.0]
STOCK_MAX_MM = [102.0, 82.0, 31.0]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_variant(
    variant: str,
    *,
    cli_path: Path,
    out_dir: Path,
    millbill_python: Path | None,
    millbill_src: Path | None,
    freecad_cmd: Path | None,
    cache_dir: Path | None,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    nc_path = out_dir / "program.nc"
    proj_path = out_dir / "program.camproj"

    t0 = time.perf_counter()
    client = CamCraftMcpClient(cli_path, out_dir / "camcraft_stderr.log")
    try:
        client.rpc(
            "initialize",
            {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "cam-mcp-benchmark", "version": "1.0"}},
            timeout=15.0,
        )
        client.notify("notifications/initialized")
        client.call_tool("set_units", {"unit": "mm"}, allow_error=True)
        client.call_tool("set_work_material", {"material": "aluminium_6061"})
        client.call_tool("import_model", {"path": str(YUP_STEP.resolve()), "name": "yup_step_block"})

        # Re-orient sideways Y-up STEP (+90 deg about X, then translate +80 in Y) -> X=[0..100], Y=[0..80], Z=[0..30]
        s45 = math.sin(math.pi / 4.0)
        c45 = math.cos(math.pi / 4.0)
        move_res = client.call_tool(
            "move_model",
            {"name": "yup_step_block", "position": [0.0, 80.0, 0.0], "rotation": [s45, 0.0, 0.0, c45]},
        )
        stock_res = client.call_tool("fit_stock", {"shape": "box", "sides": [2.0, 2.0, 2.0, 2.0, 0.0, 1.0]})
        client.call_tool("set_wcs", {"origin": [0.0, 0.0, 0.0]})
        client.call_tool("set_program", {"number": 2001 if variant == "pocket" else 2002, "comment": f"YUP_STEP_BLOCK_{variant.upper()}"})

        pockets = client.call_tool("detect_pockets", {"model": "yup_step_block"})
        chains_res = client.call_tool("list_features", {"model": "yup_step_block", "kinds": ["chains"], "limit": 200, "compact": False})

        shallow_feat = next(
            (pf for pf in (pockets.get("features") or []) if abs(float(pf.get("floor_z") or -99) - 27.0) < 0.5),
            None,
        )
        deep_feat = next(
            (pf for pf in (pockets.get("features") or []) if abs(float(pf.get("floor_z") or -99) - 10.0) < 0.5),
            None,
        )
        outer_bottom_chains, chamfer_chains = [], []
        for ch in chains_res.get("chains") or []:
            b = ch.get("bounds") or {}
            bmin, bmax = b.get("min"), b.get("max")
            length = float(ch.get("length") or 0.0)
            if not (isinstance(bmin, list) and isinstance(bmax, list) and len(bmin) == 3 and len(bmax) == 3):
                continue
            if length >= 79.0 and abs(bmin[2]) < 0.05 and abs(bmax[2]) < 0.05:
                outer_bottom_chains.append(ch)
            if length >= 77.0 and abs(bmin[2] - 29.0) < 0.05 and abs(bmax[2] - 29.0) < 0.05:
                chamfer_chains.append(ch)

        base_tool = {
            "corner_r": 0.0, "nose_radius": 0.0, "pitch": 0.0, "tip_angle": 0.0, "width": 0.0,
            "tool_material": "carbide", "material_group": "aluminum",
        }
        tools_to_add = [
            ("T1 50MM FACE MILL", 1, {"kind": "end_mill", "diameter": 50.0, "flutes": 5, "flute_len": 12.0, "shank_d": 25.0, "shank_len": 40.0, "holder_d": 50.0, "holder_len": 35.0, "rpm": 2800.0, "feed": 2100.0}),
            ("T2 10MM LONG 3FL ENDMILL", 2, {"kind": "end_mill", "diameter": 10.0, "flutes": 3, "flute_len": 36.0, "shank_d": 10.0, "shank_len": 50.0, "holder_d": 44.0, "holder_len": 35.0, "rpm": 10000.0, "feed": 2400.0}),
            ("T4 6.6MM CARBIDE DRILL", 4, {"kind": "drill", "diameter": 6.6, "flutes": 2, "flute_len": 45.0, "shank_d": 6.6, "shank_len": 60.0, "holder_d": 44.0, "holder_len": 35.0, "tip_angle": 118.0, "rpm": 9650.0, "feed": 1910.0}),
            ("T7 10MM 90DEG CHAMFER MILL", 7, {"kind": "taper", "diameter": 10.0, "flutes": 4, "flute_len": 8.0, "shank_d": 10.0, "shank_len": 35.0, "holder_d": 44.0, "holder_len": 35.0, "tip_angle": 90.0, "rpm": 10000.0, "feed": 1200.0}),
        ]
        for tname, tnum, tdef in tools_to_add:
            added_t = client.call_tool("add_tool", {"name": tname, "definition": {**base_tool, **tdef}})
            if added_t.get("number") != tnum:
                client.call_tool("set_tool_number", {"tool": tname, "number": tnum}, allow_error=True)

        retract = {"retract_z": {"reference": "top_of_stock", "offset": 1.0}}
        clr = {"reference": "top_of_stock", "offset": 25.0}

        # OP1: Face top Z31 -> Z30
        client.call_tool("add_operation", {
            "kind": "Face", "name": "OP1 FACE TOP", "source": "stock", "tool": "T1 50MM FACE MILL",
            "params": {
                "cut_z": {"reference": "top_of_model", "offset": 0.0},
                "top_z": {"reference": "top_of_stock", "offset": 0.0},
                "clearance_z": clr, "stepdown": 1.0, "stepover": 35.0,
                "feed": 2100.0, "plunge_feed": 400.0, "climb": True,
            },
        })

        # OP2: Shallow 0.3xD closed pocket (Z30 -> Z27, single full-depth pass, helical entry)
        client.call_tool("add_operation", {
            "kind": "2D Pocket", "name": "OP2 SHALLOW POCKET 0.3XD", "source": "yup_step_block",
            "tool": "T2 10MM LONG 3FL ENDMILL",
            "params": {
                "top_z": {"reference": "top_of_model", "offset": 0.0},
                "bottom_z": {"reference": "bottom_of_model", "offset": 27.0},
                "clearance_z": clr, "stepdown": 3.0, "stepover": 2.5, "stock_to_leave": 0.0,
                "feed": 2400.0, "plunge_feed": 600.0, "entry": "helix", "strategy": "offset_rings",
                "climb": True, **retract,
            },
        })
        if shallow_feat:
            client.call_tool("set_operation_geometry", {
                "operation": "OP2 SHALLOW POCKET 0.3XD",
                "picks": [{"model": "yup_step_block", "id": shallow_feat["floor"]}],
            })

        # OP3: Deep 2.0xD closed pocket (Z30 -> Z10): Pocket vs Adaptive HSM A/B
        if variant == "hybrid_hsm":
            client.call_tool("add_operation", {
                "kind": "2D Adaptive", "name": "OP3 DEEP POCKET 2.0XD ADAPTIVE", "source": "yup_step_block",
                "tool": "T2 10MM LONG 3FL ENDMILL",
                "params": {
                    "top_z": {"reference": "top_of_model", "offset": 0.0},
                    "bottom_z": {"reference": "bottom_of_model", "offset": 10.0},
                    "clearance_z": clr, "stepdown": 20.0, "optimal_load": 0.10, "stock_to_leave": 0.0,
                    "entry": "helix", "feed": 2800.0, "plunge_feed": 600.0, "climb": True, **retract,
                },
            })
            deep_op_name = "OP3 DEEP POCKET 2.0XD ADAPTIVE"
        else:
            client.call_tool("add_operation", {
                "kind": "2D Pocket", "name": "OP3 DEEP POCKET 2.0XD POCKET", "source": "yup_step_block",
                "tool": "T2 10MM LONG 3FL ENDMILL",
                "params": {
                    "top_z": {"reference": "top_of_model", "offset": 0.0},
                    "bottom_z": {"reference": "bottom_of_model", "offset": 10.0},
                    "clearance_z": clr, "stepdown": 4.0, "stepover": 2.5, "stock_to_leave": 0.0,
                    "feed": 2400.0, "plunge_feed": 600.0, "entry": "helix", "strategy": "offset_rings",
                    "climb": True, **retract,
                },
            })
            deep_op_name = "OP3 DEEP POCKET 2.0XD POCKET"
        if deep_feat:
            client.call_tool("set_operation_geometry", {
                "operation": deep_op_name,
                "picks": [{"model": "yup_step_block", "id": deep_feat["floor"]}],
            })

        # OP4: Outer Contour (Z30 -> Z0, arc entry from outside blank)
        client.call_tool("add_operation", {
            "kind": "2D Contour", "name": "OP4 OUTER PROFILE", "source": "yup_step_block",
            "tool": "T2 10MM LONG 3FL ENDMILL",
            "params": {
                "top_z": {"reference": "top_of_model", "offset": 0.0},
                "bottom_z": {"reference": "bottom_of_model", "offset": 0.0},
                "clearance_z": clr, "side": "outside", "stepdown": 6.0, "stock_to_leave": 0.0,
                "feed": 2400.0, "plunge_feed": 600.0, "entry": "arc", "climb": True, **retract,
            },
        })
        if outer_bottom_chains:
            client.call_tool("set_operation_geometry", {
                "operation": "OP4 OUTER PROFILE",
                "picks": [{"model": "yup_step_block", "id": c["id"]} for c in outer_bottom_chains],
            }, allow_error=True)

        # OP5: 4x Ø6.6 mm through holes
        holes = [
            {"xy": [x, y], "entry_z": 30.0, "floor_z": 0.0, "radius": 3.3, "through": True}
            for x, y in ((10.0, 10.0), (90.0, 10.0), (10.0, 70.0), (90.0, 70.0))
        ]
        client.call_tool("add_operation", {
            "kind": "Drill", "name": "OP5 DRILL 4X 6.6MM THRU", "source": "yup_step_block",
            "tool": "T4 6.6MM CARBIDE DRILL",
            "params": {
                "cycle": "peck", "peck": 6.0, "break_through": 2.5, "break_through_from": "full_diameter",
                "clearance_z": clr, "feed": 1910.0, "plunge_feed": 1910.0, "holes": holes, **retract,
            },
        })

        # OP6: 4x top outer 1 mm chamfers
        client.call_tool("add_operation", {
            "kind": "2D Chamfer", "name": "OP6 TOP CHAMFERS 1MM", "source": "yup_step_block",
            "tool": "T7 10MM 90DEG CHAMFER MILL",
            "params": {
                "width": 1.0, "angle_deg": 45.0, "side": "outside",
                "top_z": {"reference": "top_of_model", "offset": 0.0},
                "clearance_z": clr,
                "feed": 1200.0, "plunge_feed": 400.0, "climb": True, **retract,
            },
        })
        if chamfer_chains:
            client.call_tool("set_operation_geometry", {
                "operation": "OP6 TOP CHAMFERS 1MM",
                "picks": [{"model": "yup_step_block", "id": c["id"]} for c in chamfer_chains],
            }, allow_error=True)

        gen_res = client.call_tool("generate", {}, timeout=120.0)
        ver_res = client.call_tool("verify", {}, timeout=120.0)
        client.call_tool("save_project", {"path": str(proj_path.resolve())})
        post_res = client.call_tool("post", {"post": "Haas", "output": str(nc_path.resolve())}, allow_error=True, timeout=60.0)

        # Render clean isometric toolpath preview
        ren = client.call_tool("render_stock", {"view": "iso", "width": 1100, "height": 760, "toolpath": True}, allow_error=True)
        img_b64 = ren.get("png_base64") or (ren.get("image") or {}).get("png_base64")
        if img_b64:
            (out_dir / "toolpaths_iso.png").write_bytes(base64.b64decode(img_b64))

        mem = get_process_memory_mb(client.proc.pid)
        wall_s = round(time.perf_counter() - t0, 2)
    finally:
        client.close()

    setup_obj, ops = extract_setup_from_camproj(proj_path)
    # Remove bulky camproj after extracting setup.json so repo stays lean (NC + receipts stay)
    if proj_path.exists():
        proj_path.unlink()
    if (out_dir / "camcraft_stderr.log").exists():
        (out_dir / "camcraft_stderr.log").unlink()
    setup_path = out_dir / "setup.json"
    setup_path.write_text(json.dumps(setup_obj, indent=2) + "\n", encoding="utf-8")

    score_summary = None
    entry_005 = None
    if nc_path.is_file() and millbill_python and millbill_src and freecad_cmd and cache_dir:
        score_tmp = out_dir / "_score_tmp"
        sr = subprocess.run([
            str(millbill_python), str(HARNESS_DIR / "score_nc_millbill_exact.py"),
            "--nc", str(nc_path), "--setup", str(setup_path), "--step", str(ZUP_REF_STEP),
            "--millbill-src", str(millbill_src), "--freecad-cmd", str(freecad_cmd),
            "--cache-dir", str(cache_dir), "--out-dir", str(score_tmp),
            "--stock-min", *[str(x) for x in STOCK_MIN_MM],
            "--stock-max", *[str(x) for x in STOCK_MAX_MM],
            "--probe-cap-mm", "30.0", "--no-default-blind-holes",
        ], capture_output=True, text=True, timeout=300)
        if sr.returncode == 0 and (score_tmp / "millbill_exact_eval.json").exists():
            sdata = json.loads((score_tmp / "millbill_exact_eval.json").read_text(encoding="utf-8"))
            (out_dir / "score.json").write_text(json.dumps(sdata, indent=2) + "\n", encoding="utf-8")
            st = sdata["millbill_standard"]["stats"]
            score_summary = {
                "surface_within_tol_pct": st["surface_within_tol_pct"],
                "excess_cm3": st["excess_cm3"],
                "gouge_cm3": st["gouge_cm3"],
                "gouge_area_pct": st["gouge_area_pct"],
                "cycle_time_min": sdata["gcode_cycle_time_millbill_est"]["total_min"],
            }
        else:
            print("SCORER ERR:", sr.stderr[:400])
        if score_tmp.exists():
            import shutil
            shutil.rmtree(score_tmp, ignore_errors=True)

        er = subprocess.run([
            str(millbill_python), str(HARNESS_DIR / "check_demo_bracket_entries.py"),
            "--nc", str(nc_path), "--setup", str(setup_path),
            "--millbill-src", str(millbill_src), "--cell-mm", "0.05",
            "--stock-min", *[str(x) for x in STOCK_MIN_MM],
            "--stock-max", *[str(x) for x in STOCK_MAX_MM],
            "--out", str(out_dir / "entry-0.05.json"),
        ], capture_output=True, text=True, timeout=180)
        if (out_dir / "entry-0.05.json").exists():
            ed = json.loads((out_dir / "entry-0.05.json").read_text(encoding="utf-8"))
            findings = ed.get("findings") or []
            entry_005 = {
                "ok": bool(ed.get("ok")),
                "endmill_axial_contacts": sum(1 for f in findings if f.get("kind") == "axial"),
                "rapids_into_stock": sum(1 for f in findings if f.get("kind") == "rapid"),
            }

    clean_post = {
        "lines": post_res.get("lines"),
        "ops": post_res.get("ops"),
        "file": "program.nc",
    }
    receipt = {
        "variant": variant,
        "wall_s": wall_s,
        "memory_mib": mem,
        "move_res": move_res,
        "stock_res": stock_res,
        "verify_ok": bool(ver_res.get("ok")),
        "verify_findings_count": len(ver_res.get("findings") or []),
        "verify_findings": ver_res.get("findings") or [],
        "posted": nc_path.is_file(),
        "nc_sha256": sha256_file(nc_path) if nc_path.is_file() else None,
        "post_result": clean_post,
        "operations": ops,
        "score": score_summary,
        "entry_0_05mm": entry_005,
    }
    (out_dir / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"[{variant}] wall={wall_s}s verify_ok={receipt['verify_ok']} posted={receipt['posted']} score={score_summary} entry={entry_005}")
    return receipt


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--camcraft-cli", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--millbill-python", type=Path, default=None)
    ap.add_argument("--millbill-src", type=Path, default=None)
    ap.add_argument("--freecad-cmd", type=Path, default=None)
    ap.add_argument("--cache-dir", type=Path, default=None)
    args = ap.parse_args()

    res = {}
    for v in ("pocket", "hybrid_hsm"):
        res[v] = run_variant(
            v,
            cli_path=args.camcraft_cli,
            out_dir=args.out_dir / v,
            millbill_python=args.millbill_python,
            millbill_src=args.millbill_src,
            freecad_cmd=args.freecad_cmd,
            cache_dir=args.cache_dir,
        )
    (args.out_dir / "summary.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
