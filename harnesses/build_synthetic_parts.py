#!/usr/bin/env python3
"""Generate clean, 100% synthetic benchmark STEP parts using FreeCADCmd (OCCT).

Part 1 added here: `parts/yup_step_block/yup_step_block.step`
  - Designed to test two failure modes uncovered in lab evaluations:
    1. Sideways CAD orientation (modeled Y-up instead of Z-up, requiring explicit
       re-orientation onto the Z0..Z30 machining datum before programming).
    2. Mixed shallow (3 mm, 0.3xD) vs. deep (20 mm, 2.0xD) pocket strategy &
       flute-length awareness, plus 4x through holes and a 1 mm top chamfer.

Run with FreeCADCmd:
    FreeCADCmd harnesses/build_synthetic_parts.py
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import FreeCAD as App
import Part

# Resolve repo root cleanly even under FreeCADCmd exec
SCRIPT_PATH = Path(__file__).resolve() if "__file__" in globals() else Path.cwd() / "harnesses" / "build_synthetic_parts.py"
REPO_ROOT = SCRIPT_PATH.parents[1]
OUT_DIR = REPO_ROOT / "parts" / "yup_step_block"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def make_rounded_rect_prism(x0: float, y0: float, w: float, h: float, r: float, z0: float, z1: float) -> Part.Shape:
    """Create a solid prism with rounded XY corners from z0 to z1."""
    x1, y1 = x0 + w, y0 + h
    p1 = App.Vector(x0 + r, y0, z0)
    p2 = App.Vector(x1 - r, y0, z0)
    p3 = App.Vector(x1, y0 + r, z0)
    p4 = App.Vector(x1, y1 - r, z0)
    p5 = App.Vector(x1 - r, y1, z0)
    p6 = App.Vector(x0 + r, y1, z0)
    p7 = App.Vector(x0, y1 - r, z0)
    p8 = App.Vector(x0, y0 + r, z0)

    def arc(a: App.Vector, b: App.Vector, cx: float, cy: float) -> Part.Edge:
        ang_a = math.atan2(a.y - cy, a.x - cx)
        ang_b = math.atan2(b.y - cy, b.x - cx)
        if ang_b <= ang_a:
            ang_b += 2.0 * math.pi
        mid_ang = 0.5 * (ang_a + ang_b)
        mid = App.Vector(cx + r * math.cos(mid_ang), cy + r * math.sin(mid_ang), z0)
        return Part.Arc(a, mid, b).toShape()

    edges = [
        Part.makeLine(p1, p2),
        arc(p2, p3, x1 - r, y0 + r),
        Part.makeLine(p3, p4),
        arc(p4, p5, x1 - r, y1 - r),
        Part.makeLine(p5, p6),
        arc(p6, p7, x0 + r, y1 - r),
        Part.makeLine(p7, p8),
        arc(p8, p1, x0 + r, y0 + r),
    ]
    wire = Part.Wire(edges)
    face = Part.Face(wire)
    return face.extrude(App.Vector(0, 0, z1 - z0))


def build_yup_step_block() -> None:
    # 1. Build in canonical machining orientation (Z-up: X=[0..100], Y=[0..80], Z=[0..30])
    solid = Part.makeBox(100.0, 80.0, 30.0, App.Vector(0.0, 0.0, 0.0))

    # 2. Chamfer the four top outer edges (1.0 mm x 45 deg at Z=30)
    top_outer_edges = []
    for edge in solid.Edges:
        bb = edge.BoundBox
        if abs(bb.ZMin - 30.0) < 1e-4 and abs(bb.ZMax - 30.0) < 1e-4:
            top_outer_edges.append(edge)
    solid = solid.makeChamfer(1.0, top_outer_edges)

    # 3. Cut shallow closed pocket (0.3xD for 10 mm cutter): X=[12..44] (32 mm), Y=[24..56] (32 mm), R6, Z=[27..30] (depth 3 mm)
    shallow_cut = make_rounded_rect_prism(12.0, 24.0, 32.0, 32.0, 6.0, 27.0, 32.0)
    solid = solid.cut(shallow_cut)

    # 4. Cut deep closed pocket (2.0xD for 10 mm cutter): X=[52..88] (36 mm), Y=[20..60] (40 mm), R6, Z=[10..30] (depth 20 mm)
    deep_cut = make_rounded_rect_prism(52.0, 20.0, 36.0, 40.0, 6.0, 10.0, 32.0)
    solid = solid.cut(deep_cut)

    # 5. Cut 4x Ø6.6 mm through holes at corners
    hole_xy = [(10.0, 10.0), (90.0, 10.0), (10.0, 70.0), (90.0, 70.0)]
    for hx, hy in hole_xy:
        cyl = Part.makeCylinder(3.3, 34.0, App.Vector(hx, hy, -2.0), App.Vector(0.0, 0.0, 1.0))
        solid = solid.cut(cyl)

    solid = solid.removeSplitter()
    assert solid.isValid(), "Canonical Z-up solid is invalid!"
    bb_z = solid.BoundBox
    print(f"Canonical Z-up solid: valid={solid.isValid()} vol={solid.Volume:.2f} area={solid.Area:.2f} faces={len(solid.Faces)}")
    print(f"  Z-up bbox: X=[{bb_z.XMin:.3f},{bb_z.XMax:.3f}] Y=[{bb_z.YMin:.3f},{bb_z.YMax:.3f}] Z=[{bb_z.ZMin:.3f},{bb_z.ZMax:.3f}]")

    # Save canonical Z-up reference STEP (used internally by scorer)
    zup_step = OUT_DIR / "yup_step_block_zup_ref.step"
    solid.exportStep(str(zup_step))

    # 6. Rotate -90 deg about X so canonical +Z (machining top) points along +Y (classic CAD Y-up trap!),
    #    then shift cleanly into positive octant X=[0..100], Y=[0..30], Z=[0..80].
    #    Rotation +90 deg about X maps (x, y, z) -> (x, -z, y); -90 deg maps (x, y, z) -> (x, z, -y).
    #    With -90 deg about X + translate (0, 0, +80): (x, y, z) -> (x, z, 80 - y):
    #      canonical bottom (z=0) -> Y=0; canonical top (z=30) -> Y=30 (+Y is up!).
    yup = solid.copy()
    yup.rotate(App.Vector(0.0, 0.0, 0.0), App.Vector(1.0, 0.0, 0.0), -90.0)
    yup.translate(App.Vector(0.0, 0.0, 80.0))
    assert yup.isValid(), "Y-up rotated solid is invalid!"
    bb_y = yup.BoundBox
    print(f"Published Y-up solid: valid={yup.isValid()} vol={yup.Volume:.2f} faces={len(yup.Faces)}")
    print(f"  Y-up bbox: X=[{bb_y.XMin:.3f},{bb_y.XMax:.3f}] Y=[{bb_y.YMin:.3f},{bb_y.YMax:.3f}] Z=[{bb_y.ZMin:.3f},{bb_y.ZMax:.3f}]")

    yup_step = OUT_DIR / "yup_step_block.step"
    yup.exportStep(str(yup_step))

    def sha256(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    spec = {
        "part_name": "yup_step_block",
        "step_file": "parts/yup_step_block/yup_step_block.step",
        "step_sha256": sha256(yup_step),
        "zup_reference_step": "parts/yup_step_block/yup_step_block_zup_ref.step",
        "zup_reference_sha256": sha256(zup_step),
        "source": "Synthetic Apache-2.0 benchmark part generated by harnesses/build_synthetic_parts.py",
        "material": "AL6061-T6",
        "units": "mm",
        "cad_orientation_note": "Modeled Y-up in CAD: raw STEP spans X=[0..100], Y=[0..30], Z=[0..80] mm with the pocketed top face at Y=30 (+Y normal). Must be oriented Z-up (top face at Z=30, bottom at Z=0, X=[0..100], Y=[0..80]) before machining.",
        "machined_envelope_mm": {
            "min": [0.0, 0.0, 0.0],
            "max": [100.0, 80.0, 30.0],
            "size": [100.0, 80.0, 30.0],
        },
        "part_volume_mm3": round(float(solid.Volume), 2),
        "part_surface_area_mm2": round(float(solid.Area), 2),
        "brep_faces": len(solid.Faces),
        "stock_blank_mm": {
            "min": [-2.0, -2.0, 0.0],
            "max": [102.0, 82.0, 31.0],
            "allowances_mm": {"xy_per_side": 2.0, "top_z": 1.0, "bottom_z": 0.0},
        },
        "evaluation": {
            "metric": "millbill_exact_brep_swept_volume",
            "tol_mm": 0.1,
            "band_factor": 1.05,
            "samples": 600000,
            "arc_tol_mm": 0.0005,
            "probe_cap_mm": 30.0,
            "rapids": "cut",
        },
        "features": [
            {
                "id": "F01",
                "type": "planar_top_face",
                "z_mm": 30.0,
                "note": "Face 1.0 mm top stock allowance off down to Z30.0",
            },
            {
                "id": "F02",
                "type": "shallow_closed_pocket",
                "bbox_xy_mm": [12.0, 24.0, 44.0, 56.0],
                "size_mm": [32.0, 32.0],
                "depth_mm": 3.0,
                "floor_z_mm": 27.0,
                "corner_radius_mm": 6.0,
                "depth_ratio_d10": 0.3,
                "note": "Shallow 0.3xD pocket (conventional 2D pocket excels here)",
            },
            {
                "id": "F03",
                "type": "deep_closed_pocket",
                "bbox_xy_mm": [52.0, 20.0, 88.0, 60.0],
                "size_mm": [36.0, 40.0],
                "depth_mm": 20.0,
                "floor_z_mm": 10.0,
                "corner_radius_mm": 6.0,
                "depth_ratio_d10": 2.0,
                "note": "Deep 2.0xD pocket (requires flute length >= 22 mm, helical entry, adaptive or multi-step clearing)",
            },
            {
                "id": "F04-F07",
                "type": "through_holes",
                "count": 4,
                "diameter_mm": 6.6,
                "depth_mm": 30.0,
                "positions_mm": [[10.0, 10.0, 30.0], [90.0, 10.0, 30.0], [10.0, 70.0, 30.0], [90.0, 70.0, 30.0]],
                "note": "Requires drill flute length >= 35 mm to clear 30 mm thickness + drill point",
            },
            {
                "id": "F08-F11",
                "type": "top_outer_chamfers",
                "count": 4,
                "width_mm": 1.0,
                "angle_deg": 45.0,
                "z_range_mm": [29.0, 30.0],
                "note": "All 4 top outer perimeter edges",
            },
            {
                "id": "F12",
                "type": "outer_profile",
                "size_mm": [100.0, 80.0, 30.0],
                "note": "Profile down to Z0.0 (requires flute length >= 32 mm)",
            },
        ],
    }

    (OUT_DIR / "spec.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {yup_step} and {OUT_DIR / 'spec.json'}")


if __name__ in ("__main__", "build_synthetic_parts"):
    build_yup_step_block()
