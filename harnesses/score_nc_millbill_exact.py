"""Exact MillBill 600,000-point swept-volume evaluator for posted NC programs on demo_bracket.step.

Scores a demo-bracket program (G20 inch or G21 mm) using MillBill's `exact.workpiece(...)`
and `verify.surface_metric(...)` with the supplied CAM setup or the benchmark tool map and the standard
starting blank box `[-2, -2, 0] .. [122, 82, 21] mm` (`tol = 0.1 mm`, `arc_tol = 0.0005 mm`,
`rapids = cut`).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
HARNESS_DIR = Path(__file__).resolve().parent
if str(HARNESS_DIR) not in sys.path:
    sys.path.insert(0, str(HARNESS_DIR))

import eval_stl_vs_step as stl_eval  # noqa: E402

DEFAULT_STEP = REPO_ROOT / "parts" / "demo_bracket" / "demo_bracket.step"
DEFAULT_NC = REPO_ROOT / "results" / "demo_bracket" / "mastercam_2027_mcp" / "demo_bracket.NC"
DEFAULT_OUT = REPO_ROOT / "out" / "millbill_exact_eval"

STOCK_MIN_MM = [-2.0, -2.0, 0.0]
STOCK_MAX_MM = [122.0, 82.0, 21.0]

_WORD_RE = re.compile(r"([A-Z])\s*([-+]?(?:\d+\.?\d*|\.\d+))")


def normalize_g20_to_g21_mm(nc_text: str) -> str:
    """Convert a G20 inch NC program to an equivalent G21 mm program without altering geometry."""
    out_lines: list[str] = []
    scale = 1.0
    for raw in nc_text.splitlines():
        s = raw.strip()
        if not s or s.startswith("%") or (s.startswith("(") and s.endswith(")")):
            out_lines.append(raw)
            continue
        comment = ""
        code_part = raw
        if "(" in raw:
            idx = raw.index("(")
            code_part = raw[:idx]
            comment = raw[idx:]
        upper = code_part.upper()
        if re.search(r"\bG0?20\b", upper):
            scale = 25.4
            code_part = re.sub(r"\bG0?20\b", "G21", code_part, flags=re.I)
            out_lines.append(code_part + comment)
            continue
        if re.search(r"\bG0?21\b", upper):
            scale = 1.0
            out_lines.append(code_part + comment)
            continue
        if scale == 1.0:
            out_lines.append(raw)
            continue

        def _repl(m: re.Match[str]) -> str:
            letter = m.group(1).upper()
            val = float(m.group(2))
            if letter in ("X", "Y", "Z", "I", "J", "K", "R", "Q", "F"):
                return f"{letter}{val * scale:.4f}"
            return m.group(0)

        out_lines.append(_WORD_RE.sub(_repl, code_part) + comment)
    return "\n".join(out_lines) + "\n"


def default_demo_bracket_tools(*, sweep_thread_mill: bool) -> list[dict[str, Any]]:
    """Standard 7-tool benchmark set (mm) shared by the demo_bracket arms."""
    return [
        {"tool_number": 1, "name": "50MM FACE MILL", "category": "face_mill", "diameter_mm": 50.0},
        {"tool_number": 2, "name": "10MM 3FL ENDMILL", "category": "endmill", "diameter_mm": 10.0},
        {"tool_number": 3, "name": "6MM 3FL ENDMILL", "category": "endmill", "diameter_mm": 6.0},
        {
            "tool_number": 4,
            "name": "6.6MM CARBIDE DRILL",
            "category": "twist_drill",
            "diameter_mm": 6.6,
            "shape_params": {"Diameter": 6.6, "TipAngle": 118.0},
        },
        {
            "tool_number": 5,
            "name": "5.0MM M6 TAP DRILL",
            "category": "twist_drill",
            "diameter_mm": 5.0,
            "shape_params": {"Diameter": 5.0, "TipAngle": 118.0},
        },
        {
            "tool_number": 6,
            "name": "M6X1.0 THREAD MILL",
            "category": "endmill" if sweep_thread_mill else "thread_mill",
            "diameter_mm": 4.5,
        },
        {
            "tool_number": 7,
            "name": "10MM 90DEG CHAMFER MILL",
            "category": "chamfer_mill",
            "diameter_mm": 10.0,
            "shape_params": {"Diameter": 10.0, "CuttingEdgeAngle": 90.0, "TipDiameter": 0.0},
        },
    ]


def default_blind_hole_features() -> list[dict[str, Any]]:
    """Blind hole definitions for MillBill's `expected_mask` (drill-point cone exclusion)."""
    return [
        {"id": "F03", "type": "hole", "diameter": 5.0, "depth": 12.0, "through": False, "vertical": True, "top": [25.0, 40.0, 20.0], "top_z": 20.0},
        {"id": "F04", "type": "hole", "diameter": 5.0, "depth": 12.0, "through": False, "vertical": True, "top": [95.0, 40.0, 20.0], "top_z": 20.0},
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nc", type=Path, default=DEFAULT_NC, help="Path to posted NC program (.nc / .NC / .ngc)")
    ap.add_argument("--setup", type=Path, help="JSON with the run's frame, operation mapping and tool definitions")
    ap.add_argument("--step", type=Path, default=DEFAULT_STEP, help="Path to target STEP file")
    ap.add_argument("--millbill-src", type=Path, default=None, help="Path to millbill/src (or set MILLBILL_SRC env var)")
    ap.add_argument("--cache-dir", type=Path, default=None, help="Optional B-rep sample cache directory")
    ap.add_argument("--freecad-cmd", type=Path, default=None, help="Optional path to FreeCADCmd executable")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT, help="Output directory for JSON report and optional STL")
    ap.add_argument("--tol-mm", type=float, default=0.1, help="Surface tolerance in mm (default: 0.1)")
    ap.add_argument("--samples", type=int, default=600000, help="Number of B-rep samples (default: 600000)")
    ap.add_argument("--sweep-thread-mill", action="store_true", help="Also run physical T6 thread-mill sweep variant")
    ap.add_argument("--export-stl", action="store_true", help="Export closed machined STL via exact.mesh_nets")
    ap.add_argument("--stock-min", type=float, nargs=3, default=STOCK_MIN_MM, metavar=("X", "Y", "Z"), help="Stock blank min corner in mm")
    ap.add_argument("--stock-max", type=float, nargs=3, default=STOCK_MAX_MM, metavar=("X", "Y", "Z"), help="Stock blank max corner in mm")
    ap.add_argument("--probe-cap-mm", type=float, default=20.0, help="Maximum probe distance in mm")
    ap.add_argument("--no-default-blind-holes", action="store_true", help="Do not apply demo_bracket blind-hole expected mask")
    args = ap.parse_args()
    if args.setup is not None and args.sweep_thread_mill:
        ap.error("--sweep-thread-mill applies only to the default demo tool map")

    mb_src = args.millbill_src or (Path(os.environ["MILLBILL_SRC"]) if os.environ.get("MILLBILL_SRC") else None)
    if mb_src is None or not (mb_src / "cam_agent").is_dir():
        ap.error("--millbill-src /path/to/millbill/src (or MILLBILL_SRC env var) is required")
    if str(mb_src) not in sys.path:
        sys.path.insert(0, str(mb_src))

    from cam_agent.services import exact as E
    from cam_agent.services import gcode
    from cam_agent.services.stock import box_mesh
    from cam_agent.services.verify import surface_metric
    from cam_agent.services.voxel import Frame

    args.out_dir.mkdir(parents=True, exist_ok=True)
    raw_nc = args.nc.read_text(encoding="utf-8", errors="replace")
    norm_nc = args.out_dir / f"{args.nc.stem}_mm_norm.ngc"
    norm_nc.write_text(normalize_g20_to_g21_mm(raw_nc), encoding="utf-8")

    parsed_raw = gcode.parse(str(args.nc), arc_tol=E.ARC_TOL)
    samples = stl_eval.load_or_generate_brep_samples(
        args.step,
        n_samples=args.samples,
        cache_dir=args.cache_dir,
        freecadcmd=args.freecad_cmd,
        millbill_src=mb_src,
    )
    features = [] if args.no_default_blind_holes else default_blind_hole_features()
    stock_min = list(args.stock_min)
    stock_max = list(args.stock_max)
    stock_raw = box_mesh(stock_min, stock_max)
    setup = json.loads(args.setup.read_text(encoding="utf-8")) if args.setup is not None else None
    frame = Frame(setup["up"], setup["translation_mm"]) if setup else Frame("+Z", [0.0, 0.0, 0.0])
    operations = setup["operations"] if setup else []

    def _run_variant(sweep_thread: bool, stl_out: Path | None) -> dict[str, Any]:
        t0 = time.perf_counter()
        tools = setup["tools"] if setup else default_demo_bracket_tools(sweep_thread_mill=sweep_thread)
        wp, per = E.workpiece(stock_raw, [(frame, args.nc, operations, tools)], rapids=True, arc_tol=E.ARC_TOL, cell=2.0)
        sd = surface_metric(samples, wp.inside, args.tol_mm, features=features, max_probe=args.probe_cap_mm)
        P, N, w, face = samples["P"], samples["N"], samples["w"], samples["face"]
        L = stl_eval.probe_ladder(args.tol_mm, args.probe_cap_mm)
        ex = stl_eval._run_length(wp.inside, P, N, 1.0, L, True)
        gg = stl_eval._run_length(wp.inside, P, N, -1.0, L, False)
        win = (ex < args.tol_mm - 1e-9) & (gg < args.tol_mm - 1e-9)
        per_face, feat_res, recs = stl_eval._build_residual_breakdown(P, N, w, face, ex, gg, win, args.tol_mm)
        mesh_info = None
        if stl_out is not None:
            V0 = np.asarray(stock_raw["vertices"], float)
            V, F, _ = E.mesh_nets(wp, V0.min(0), V0.max(0), step=0.25, bisect=8, block=16, leaf=4)
            stl_eval.write_binary_stl(stl_out, V[F])
            chk = E.mesh_check(V, F)
            mesh_info = {"stl_file": stl_out.name, "faces": int(len(F)), "valid": chk["valid"]}
        return {
            "sweep_thread_mill": sweep_thread,
            "stats": sd["stats"],
            "skipped_ops": per[0]["skipped_ops"],
            "feature_residuals": feat_res,
            "recommended_repairs": recs,
            "top_faces_by_deviation": [f for f in per_face if f["excess_area_pct"] > 0 or f["gouge_area_pct"] > 0][:15],
            "mesh": mesh_info,
            "seconds": round(time.perf_counter() - t0, 2),
        }

    std_res = _run_variant(False, (args.out_dir / f"{args.nc.stem}_exact.stl") if args.export_stl else None)
    all_res = _run_variant(True, None) if args.sweep_thread_mill else None

    report = {
        "nc_file": args.nc.name,
        "step_file": args.step.name,
        "setup_file": args.setup.name if args.setup is not None else None,
        "stock_bbox_mm": [*stock_min, *stock_max],
        "tol_mm": args.tol_mm,
        "samples": args.samples,
        "arc_tol_mm": E.ARC_TOL,
        "gcode_parse_warnings": parsed_raw["warnings"],
        "gcode_cycle_time_millbill_est": gcode.cycle_time_min(parsed_raw),
        "millbill_standard": std_res,
        "physical_incl_thread_mill": all_res,
    }
    out_json = args.out_dir / "millbill_exact_eval.json"
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out_json": str(out_json), "stats": std_res["stats"], "cycle_time": report["gcode_cycle_time_millbill_est"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
