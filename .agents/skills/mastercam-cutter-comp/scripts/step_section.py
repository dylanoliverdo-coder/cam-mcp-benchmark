"""Export material loops at one wall height, in millimetres in the operation plane."""

import argparse
import hashlib
import json
import math
from pathlib import Path


def section(step, origin, x_dir, normal, height, deflection):
    import cadquery as cq

    if not all(
        math.isfinite(v) for v in [*origin, *x_dir, *normal, height, deflection]
    ):
        raise ValueError("nonfinite frame or section setting")
    if (
        abs(math.hypot(*x_dir) - 1) > 1e-6
        or abs(math.hypot(*normal) - 1) > 1e-6
        or abs(sum(a * b for a, b in zip(x_dir, normal))) > 1e-6
    ):
        raise ValueError(
            "supply perpendicular unit X and +tool Z in STEP/world coordinates"
        )
    if deflection <= 0:
        raise ValueError("deflection must be positive")
    part = cq.importers.importStep(str(step)).val()
    if len(part.Solids()) != 1:
        raise ValueError("select one finished solid for this section")
    plane = cq.Plane(origin=origin, xDir=x_dir, normal=normal)
    slice_ = cq.Workplane(plane).newObject([part]).section(height).val()
    rings = []
    for face in slice_.Faces():
        for wire in face.Wires():
            if not wire.IsClosed():
                raise ValueError("open section boundary")
            points, _ = wire.sample(deflection)
            ring = []
            for point in points:
                uv = plane.toLocalCoords(point)
                pt = [round(uv.x, 8), round(uv.y, 8)]
                if not ring or math.dist(ring[-1], pt) > 1e-8:
                    ring.append(pt)
            if len(ring) > 1 and math.dist(ring[-1], ring[0]) <= 1e-8:
                ring.pop()
            if len(ring) < 3:
                raise ValueError("degenerate section boundary")
            rings.append(ring)
    if not rings:
        raise ValueError("empty section; choose a height through the vertical wall")
    return dict(
        step_sha256=hashlib.sha256(step.read_bytes()).hexdigest(),
        units="mm",
        origin_world_mm=origin,
        plane_x_world=x_dir,
        tool_z_world=normal,
        section_height_mm=height,
        deflection_mm=deflection,
        rings_uv_mm=rings,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("step", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--height", required=True, type=float)
    ap.add_argument("--origin", nargs=3, type=float, default=[0, 0, 0])
    ap.add_argument("--x-dir", nargs=3, type=float, default=[1, 0, 0])
    ap.add_argument("--normal", nargs=3, type=float, default=[0, 0, 1])
    ap.add_argument("--deflection", type=float, default=0.005)
    args = ap.parse_args()
    result = section(
        args.step, args.origin, args.x_dir, args.normal, args.height, args.deflection
    )
    args.output.write_text(
        json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    print(f"Exported {len(result['rings_uv_mm'])} closed boundaries")
