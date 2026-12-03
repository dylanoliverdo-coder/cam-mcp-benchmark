"""Generate the demo bracket in FreeCAD CAM using the saved, model-free recipe."""

from __future__ import annotations

import argparse
import json
import os
import math
import re
from pathlib import Path
import subprocess
import sys
import time

REPO_ROOT = Path(__file__).resolve().parents[1]
PART_DIR = REPO_ROOT / "parts" / "demo_bracket"
BUILD_SOURCE_ENV = "CAM_MCP_FREECAD_SOURCE"
CLEARANCE_Z = 50.0
RETRACT_Z = 22.0


def build_inside_freecad() -> None:
    import FreeCAD
    from Path.Base.Generator.leadinout import LeadInOut
    from Path.Op import MillFace, Slot

    source = Path(os.environ[BUILD_SOURCE_ENV])
    sys.path[:0] = [str(source), str(source / "cam_agent" / "services" / "fc_scripts")]
    import _common

    run_request = _common.main
    # The upstream script calls main at import. Run it once after installing the native operation overrides.
    _common.main = lambda _build: None
    try:
        import build_cam_job as adapter
    finally:
        _common.main = run_request

    upstream_create = adapter.create_op
    upstream_post = adapter.post_process

    def create_op(doc, job, base, operation, tcs):
        kind = operation["op_type"]
        step = operation["step"]
        if kind in {"Slot", "MillFace"}:
            factory = Slot if kind == "Slot" else MillFace
            op = factory.Create(f"Op{step:02}_{kind}", parentJob=job)
            op.Label = operation["label"]
            op.ToolController = tcs[operation["tc"]]
            op.CoolantMode = operation["coolant_mode"]
            for prop, key in (
                ("StartDepth", "start_depth"), ("FinalDepth", "final_depth"), ("StepDown", "doc_mm")
            ):
                op.setExpression(prop, None)
                setattr(op, prop, adapter.q(operation[key]))
            if kind == "Slot":
                lane = operation["lane"]
                op.Base = []
                op.CustomPoint1 = FreeCAD.Vector(126, lane, 14)
                op.CustomPoint2 = FreeCAD.Vector(operation.get("end_x", 98), lane, 14)
                op.CutPattern = "Directional"
            else:
                op.Base = [(base, operation["faces"])]
                op.BoundaryShape = "Boundbox"
                op.ClearEdges = True
                op.ClearingPattern = "ZigZag"
                op.StepOver = round(100 * operation["woc_mm"] / operation["tool_diameter"])
                op.Angle = 0
        else:
            op = upstream_create(doc, job, base, operation, tcs)

        if kind == "Pocket":
            op.ClearingPattern = "Helix"
            op.StartAt = "Center"
        elif kind == "Profile":
            op.RampMethod = "Helix"
        elif kind == "Drilling":
            if hasattr(op, "RetractHeight"):
                op.setExpression("RetractHeight", None)
                op.RetractHeight = adapter.q(RETRACT_Z)
            op.ExtraOffset = "None"  # The recipe specifies the drill-tip endpoint.
        for prop, value in (("ClearanceHeight", CLEARANCE_Z), ("SafeHeight", RETRACT_Z)):
            op.setExpression(prop, None)
            setattr(op, prop, adapter.q(value))
        return op

    def post_with_air_leads(job, operations, post_name, out_path):
        for op in operations:
            # Air approach for the face and open chamfer. The other operations own their entries.
            if op.Label not in {"01 FACE", "08 CHAMFER"}:
                continue
            tc = op.ToolController
            lead_length = tc.Tool.Diameter.Value / 2 + 4.0
            path = LeadInOut(
                op.Path, styleIn="Tangent", radiusIn=lead_length, leadOut=False,
                horizFeed=tc.HorizFeed.Value, vertFeed=tc.VertFeed.Value,
                clearanceHeight=CLEARANCE_Z, safeHeight=RETRACT_Z, startDepth=op.StartDepth.Value,
            ).generate()
            if not path or len(path.Commands) < 3:
                raise RuntimeError(f"FreeCAD produced no air lead for {op.Label}")
            op.Path = path
        if os.environ.get("BENCHMARK_STANDARD_INCH") == "1":
            from Path.Post.scripts import linuxcnc_legacy_post
            from cam_agent.services.cnc import executable_state, normalize_comments, sanitize_operation_headers, validate_linuxcnc_comments
            sanitize_operation_headers(operations)
            postables = []
            previous = None
            for op in operations:
                if previous != op.ToolController:
                    postables.append(op.ToolController)
                    previous = op.ToolController
                postables.append(op)
            job.PostProcessorArgs = "--no-show-editor --inches"
            text = normalize_comments(linuxcnc_legacy_post.export(postables, "-", job.PostProcessorArgs))
            validate_linuxcnc_comments(text)
            request = json.loads(Path(os.environ["CAM_FC_REQUEST"]).read_text(encoding="utf-8"))
            for operation in request["operations"]:
                operation.setdefault("tc", operation["tool_number"])
            executable_state(text, request)
            expected = {t["tool_number"]: t["diameter_mm"] for t in request["tools"]}
            for op in operations:
                tc = op.ToolController
                if not math.isclose(tc.Tool.Diameter.Value, expected[int(tc.ToolNumber)], abs_tol=1e-7):
                    raise RuntimeError(f"{op.Label} has an unexpected tool diameter")
            units = re.findall(r"\bG(?:20|21)\b", re.sub(r"\([^)]*\)", "", text))
            if not units or set(units) != {"G20"}:
                raise RuntimeError("Expected one inch program from the LinuxCNC post")
            Path(out_path).write_text(text, encoding="utf-8")
            return "freecad:linuxcnc_legacy --inches"
        return upstream_post(job, operations, post_name, out_path)

    adapter.create_op = create_op
    adapter.post_process = post_with_air_leads
    run_request(adapter.run)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freecad-cmd", required=True, type=Path)
    parser.add_argument("--millbill-src", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--standard-inch", action="store_true", help="Regenerate with inch tooling and LinuxCNC G20 output")
    args = parser.parse_args()
    freecad = args.freecad_cmd.resolve()
    millbill = args.millbill_src.resolve()
    out = args.out_dir.resolve()
    if not freecad.is_file():
        parser.error("--freecad-cmd must point to the FreeCADCmd executable")
    if not (millbill / "cam_agent/services/fc_scripts/build_cam_job.py").is_file():
        parser.error("--millbill-src must contain the upstream cam_agent package")
    if out.exists():
        parser.error("--out-dir must be a fresh directory")
    out.mkdir(parents=True)
    request_path = out / "request.json"
    response_path = out / "response.json"
    nc = out / "program.ngc"
    recipe = "freecad_standard_inch.json" if args.standard_inch else "freecad_air_entry.json"
    request = json.loads((PART_DIR / recipe).read_text(encoding="utf-8"))
    request.update(path=str(PART_DIR / "demo_bracket.step"), out_dir=str(out))
    request["controllers"] = [dict(tc=tool["tool_number"], **tool) for tool in request["tools"]]
    request_path.write_text(json.dumps(request, indent=2), encoding="utf-8")
    env = {key: value for key, value in os.environ.items() if key not in {"PYTHONHOME", "PYTHONPATH"}}
    env.update({
        "BENCHMARK_STANDARD_INCH": "1" if args.standard_inch else "0", BUILD_SOURCE_ENV: str(millbill), "CAM_FC_REQUEST": str(request_path),
        "CAM_FC_RESPONSE": str(response_path), "PYTHONDONTWRITEBYTECODE": "1",
    })
    start = time.perf_counter()
    with (out / "freecad.log").open("w", encoding="utf-8") as log:
        process = subprocess.run(
            [str(freecad), str(Path(__file__).resolve())],
            cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=180,
        )

    result = json.loads(response_path.read_text(encoding="utf-8")) if response_path.is_file() else {}
    expected_ops = [op["label"] for op in request["operations"]]
    if process.returncode or not result.get("verification", {}).get("ok") or result.get("operations") != expected_ops or not nc.is_file():
        print(f"FreeCAD generation or posting failed. See {out / 'freecad.log'} and {response_path}.", file=sys.stderr)
        return 1
    print(json.dumps({
        "nc_file": str(nc), "freecad_version": result["freecad_version"],
        "operations": result["operations"], "seconds": round(time.perf_counter() - start, 2),
    }, indent=2))
    return 0


if os.environ.get(BUILD_SOURCE_ENV):
    build_inside_freecad()
elif __name__ == "__main__":
    raise SystemExit(main())
