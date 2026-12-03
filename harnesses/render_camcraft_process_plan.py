"""Plot selected feed moves from the archived, threaded CamCraft process-plan post."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np


RUN = (Path(__file__).resolve().parents[1] / "results/demo_bracket"
       / "profile_leads_inch/camcraft-shop-finish-threaded")
TEAL, BLUE, ORANGE = "#00786d", "#335d91", "#ac4c10"
GRAY, INK = "#959ea7", "#172c39"


def panel(axis, title):
    axis.set_title(title, loc="left", color=INK, fontsize=12, fontweight="bold", pad=9)
    axis.set_facecolor("#f4f6f7")
    axis.set_aspect("equal", adjustable="datalim")
    axis.set_xticks([])
    axis.set_yticks([])
    for spine in axis.spines.values():
        spine.set_visible(False)


def strokes(axis, segments, color, width=1.4):
    axis.add_collection(LineCollection(segments, colors=color, linewidths=width))


def feeds(operation):
    return np.asarray([[move[:3], move[3:6]] for move in operation["moves"]
                       if move[6] and max(move[2], move[5]) <= 21.001])


def legend(axis, lines):
    for color, label in lines:
        axis.plot([], [], color=color, label=label, linewidth=2.6)
    axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), frameon=False,
                ncol=len(lines), handlelength=1.4, columnspacing=1.1, fontsize=9)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--millbill-src", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=RUN / "guided-features.png")
    args = parser.parse_args()
    sys.path.insert(0, str(args.millbill_src))
    from cam_agent.services.gcode import parse

    nc = (RUN / "program.nc").read_bytes()
    plan = json.loads((RUN / "process-plan.json").read_bytes())
    if hashlib.sha256(nc).hexdigest() != plan["source"]["camcraft_nc_sha256"]:
        raise ValueError("The NC does not match the archived process plan")
    ops = parse(nc.decode("ascii"))["ops"]
    if [op["tool"] for op in ops] != [op["tool_number"] for op in plan["camcraft_operations"]]:
        raise ValueError("Posted operation order differs from the native plan")
    moves = {row["sequence"]: feeds(op) for row, op in zip(plan["camcraft_operations"], ops)}

    fig, grid = plt.subplots(2, 2, figsize=(12, 8), dpi=150)
    fig.subplots_adjust(left=0.05, right=0.97, top=0.86, bottom=0.08, hspace=0.48, wspace=0.12)
    fig.text(0.05, 0.952, "CamCraft  /  Guided finishing and threading",
             fontsize=21, fontweight="bold", color=INK)
    fig.text(0.05, 0.910, "Cutter-center feed moves from the 16-operation Haas post  ·  G54  ·  standard inch tools",
             fontsize=11, color="#445966")

    pocket, slot, edges, threads = grid.flat
    panel(pocket, "Pocket  /  Offset roughing and finishing")
    for seq, shift, color in [(4, -26, BLUE), (5, 26, TEAL)]:
        xy = moves[seq][:, :, :2].copy()
        xy[:, :, 0] += shift
        strokes(pocket, xy, color, 0.95)
    pocket.set_xlim(7, 113)
    pocket.set_ylim(21, 59)
    legend(pocket, [(BLUE, "Helical rough"), (TEAL, "Floor and wall finish")])

    panel(slot, "Open slot  /  Wall wear and root rest finish")
    # STEP walls and open mouth in G54 millimetres. The dashed line marks the part edge.
    slot.plot([120, 95, 95, 120], [36, 36, 44, 44], color=GRAY, linewidth=2)
    slot.plot([120, 120], [36, 44], color=GRAY, linestyle=":", linewidth=1.2)
    for seq, color, width in [(8, BLUE, 1.7), (9, ORANGE, 1.15), (10, TEAL, 1.7)]:
        strokes(slot, moves[seq][:, :, :2], color, width)
    slot.set_xlim(92, 135)
    slot.set_ylim(32, 48)
    legend(slot, [(BLUE, "D3 walls"), (ORANGE, "T8 rest rough"), (TEAL, "D8 finish")])

    panel(edges, "Edge breaks  /  Three bevels and the fourth side")
    for seq, color in [(14, BLUE), (15, ORANGE), (16, TEAL)]:
        strokes(edges, moves[seq][:, :, :2], color, 2)
    edges.set_xlim(-8, 128)
    edges.set_ylim(-7, 87)
    legend(edges, [(BLUE, "Modeled bevels"), (ORANGE, "Hole rims"), (TEAL, ".010″ breaks")])

    panel(threads, "M6 × 1  /  Full-radius tool-tip travel")
    threads.set_aspect("auto")
    bores = json.loads((RUN / "thread-motion.json").read_bytes())["bores"]
    tool_diameter = next(item["definition"]["diameter"] for item in plan["tools"]
                         if item["number"] == 6)
    for index, bore in enumerate(bores):
        cx, cy = bore["center_mm"]
        low, high = bore["full_radius_tip_z_range_mm"]
        trace = moves[13]
        # Include only the ascending final-radius turns measured in the thread receipt.
        mask = ((np.abs(trace[:, :, 0] - cx).max(axis=1) < 1)
                & (trace[:, 0, 2] >= low - 0.0001) & (trace[:, 1, 2] <= high + 0.0001)
                & (trace[:, 1, 2] > trace[:, 0, 2]))
        xy = trace[mask].copy()
        radius = np.hypot(xy[:, :, 0] - cx, xy[:, :, 1] - cy)
        finish_radius = (bore["swept_major_diameter_range_mm"][0] - tool_diameter) / 2
        xy = xy[(np.abs(radius - finish_radius) < 0.005).all(axis=1)]
        if not len(xy):
            raise ValueError(f"No full-radius path for bore at X{cx}")
        angles = np.arctan2(xy[:, :, 1] - cy, xy[:, :, 0] - cx)
        sweep = np.sum(np.angle(np.exp(1j * (angles[:, 1] - angles[:, 0]))))
        if not np.isclose(sweep / (2 * np.pi), bore["turns"], atol=0.005):
            raise ValueError(f"Turn count disagrees with the thread receipt at X{cx}")
        # Front projection of the tool tip. Plot each bore about its own X origin.
        front = xy[:, :, [0, 2]].copy()
        front[:, :, 0] += (2 * index) - cx
        strokes(threads, front, TEAL if index == 0 else BLUE, 1.15)
    threads.hlines(14, 1.15, 2.85, linestyles="dashed", colors=ORANGE, linewidth=1.2)
    threads.set_xlim(-1.05, 3.05)
    threads.set_ylim(9.5, 21.0)
    threads.set_yticks([10, 14, 20], ["10", "14", "20"])
    threads.set_ylabel("G54 Z (mm)", fontsize=9)
    threads.set_xticks([0, 2], ["X25  ·  intact", "X95  ·  slot floor at Z14"])
    threads.tick_params(length=0, labelsize=9)
    fig.savefig(args.output, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
