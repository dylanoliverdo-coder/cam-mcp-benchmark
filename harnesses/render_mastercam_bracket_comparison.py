"""Compare the first Mastercam bracket post with the operator-assisted baseline."""
import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import LineString, MultiPolygon, box
from shapely.ops import unary_union


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/demo_bracket"
FIRST = RESULTS / "mastercam_2027_mcp"
RERUN = RESULTS / "mastercam_2027_operator_assisted"


def tool_sweep(parse, nc, radius, floor, window):
    op = parse(nc.read_text())["ops"][1]
    if op["tool"] != 2:
        raise ValueError("Expected the T2 closed pocket")
    segments = []
    for x0, y0, z0, x1, y1, z1, cut, _ in op["moves"]:
        if not cut or max(abs(z0 - floor), abs(z1 - floor)) > 0.01:
            continue
        line = LineString([(x0, y0), (x1, y1)])
        if line.distance(window) <= radius:
            segments.append(line.buffer(radius, quad_segs=48))
    if not segments:
        raise ValueError("No pocket floor passes in the selected window")
    return unary_union(segments).intersection(window)


def paint(axis, region, color):
    regions = region.geoms if isinstance(region, MultiPolygon) else [region]
    for polygon in regions:
        if not polygon.is_empty:
            axis.fill(*polygon.exterior.xy, color=color, linewidth=0)
            for ring in polygon.interiors:
                axis.fill(*ring.xy, color="white", linewidth=0)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--millbill-src", type=Path, required=True)
    args = cli.parse_args()
    sys.path.insert(0, str(args.millbill_src))
    from cam_agent.services.gcode import parse

    spec = json.loads((ROOT / "parts/demo_bracket/spec.json").read_bytes())
    pocket = next(f for f in spec["features"] if f["type"] == "closed_pocket")
    x, y, xmax, ymax = pocket["bbox_xy_mm"]
    r = pocket["corner_radius_mm"]
    model = box(x + r, y + r, xmax - r, ymax - r).buffer(r, quad_segs=96)
    crop = box(x - 1.5, y - 1.5, x + 10, y + 10)
    tools = json.loads((RERUN / "baseline/setup.json").read_bytes())["tools"]
    diameter = next(t["diameter_mm"] for t in tools if t["tool_number"] == 2)
    runs = [
        ("First MCP post", FIRST / "demo_bracket.NC", FIRST / "millbill_exact_eval.json",
         "mc27_millbill_standard_op1_op6"),
        ("Operator-assisted rerun", RERUN / "baseline/demo_bracket_baseline_final.NC",
         RERUN / "baseline/score.json", "millbill_standard"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), dpi=150)
    fig.subplots_adjust(left=.06, right=.94, bottom=.21, top=.76, wspace=.12)
    fig.text(.06, .93, "Mastercam 2027  /  What changed on the bracket",
             fontsize=19, color="#172c39", weight="bold")
    fig.text(.06, .87, "Southwest pocket corner at the floor  ·  posted T2 sweep, same Ø10 mm end mill",
             fontsize=11, color="#445966")
    for axis, (title, nc, score, key) in zip(axes, runs):
        sweep = tool_sweep(parse, nc, diameter / 2, pocket["floor_z_mm"], crop)
        axis.set_facecolor("#d4dbe0")
        paint(axis, model.intersection(crop), "#e6a446")
        paint(axis, sweep, "#ffffff")
        axis.plot(*model.exterior.xy, linewidth=1.6, linestyle="--", color="#244b68")
        axis.set(xlim=(crop.bounds[0], crop.bounds[2]), ylim=(crop.bounds[1], crop.bounds[3]),
                 xticks=[], yticks=[], aspect="equal")
        axis.set_title(title, loc="left", color="#172c39", fontweight="bold", fontsize=13)
        for spine in axis.spines.values():
            spine.set_visible(False)
        residuals = json.loads(score.read_bytes())[key]["feature_residuals"]
        chamfer = next(f for f in residuals if f["group"] == "top_chamfer")
        axis.set_xlabel(f'Three top bevels within tolerance: {chamfer["within_tol_pct"]:.2f}%',
                        fontsize=10, labelpad=10)
    fig.text(.06, .055, "Dashed  ·  modeled R5 wall       White  ·  cutter sweep       Amber  ·  stock left inside pocket",
             fontsize=10, color="#445966")
    fig.savefig(RERUN / "pocket-and-chamfer-comparison.png", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
