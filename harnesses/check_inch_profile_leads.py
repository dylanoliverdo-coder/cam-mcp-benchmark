"""Compare the G20 outside-profile cutting laps in two demo-bracket NC programs."""

import argparse
import hashlib
import json
import math
import re
from pathlib import Path

WORD = re.compile(r"([A-Z])([+-]?(?:\d+(?:\.\d*)?|\.\d+))")
TOL = 0.0002  # inches; the three posts round coordinates independently to four places


def operation(line):
    if line.startswith("(OPERATION: "):  # Haas
        return line[12:].split(" - ")[0]
    if line.startswith("(BEGIN OPERATION: "):  # LinuxCNC
        return line[18:].rstrip(")")
    if line.startswith("( ") and line.endswith(" )"):  # Mastercam
        return line[2:].rstrip(" )")
    return None


def cutting_laps(text):
    """Keep every XY feed in the selected ops. Split at a retract or change of depth."""
    modes = [0, 17, 90]
    axes = dict.fromkeys("XYZ", 0.0)
    active = None
    groups = []
    lap = None
    for original in text.upper().splitlines():
        line = original.strip()
        name = operation(line)
        if name is not None:
            active = (
                name
                if any(
                    k in name
                    for k in (
                        "OUTER PROFILE",
                        "OUTER CONTOUR",
                        "OUTSIDE PROFILE",
                        "OUTLINE RAMP",
                    )
                )
                else None
            )
            lap = None
        words = WORD.findall(re.sub(r"\([^)]*\)", "", line))
        gs = [float(v) for k, v in words if k == "G"]
        for i, group in enumerate(((0, 1, 2, 3), (17, 18, 19), (90, 91))):
            for g in gs:
                if g in group:
                    modes[i] = int(g)
        p = {k: float(v) for k, v in words if k in "XYZIJ"}
        start = tuple(axes[k] for k in "XYZ")
        for k in "XYZ":
            if k in p:
                axes[k] = p[k] if modes[2] == 90 else axes[k] + p[k]
        end = tuple(axes[k] for k in "XYZ")
        if not active or not p:
            continue
        if modes[0] == 0 or abs(start[2] - end[2]) > 1e-7:
            if modes[0] != 0 and start[:2] != end[:2]:
                raise ValueError(f"{active}: XY feed changes Z: {line}")
            lap = None
            continue
        if start[:2] == end[:2]:
            continue
        if modes[1:] != [17, 90]:
            raise ValueError(f"{active}: unexpected plane or coordinate mode: {line}")
        if lap is None:
            lap = []
            groups.append((active, end[2], lap))
        segment = (modes[0], start[:2], end[:2], (p.get("I", 0), p.get("J", 0)))
        # FreeCAD splits straight walls at STEP vertices. Coalesce only codirectional lines.
        if lap and lap[-1][0] == segment[0] == 1:
            prev = lap[-1]
            a = (prev[2][0] - prev[1][0], prev[2][1] - prev[1][1])
            b = (end[0] - start[0], end[1] - start[1])
            if (
                prev[2] == start[:2]
                and abs(a[0] * b[1] - a[1] * b[0]) < 1e-10
                and a[0] * b[0] + a[1] * b[1] > 0
            ):
                lap[-1] = (1, prev[1], end[:2], (0, 0))
                continue
        lap.append(segment)
    return groups


def compare(reference, candidate):
    programs = [p.read_bytes() for p in (reference, candidate)]
    runs = []
    for raw in programs:
        text = raw.decode()
        units = {
            int(float(v))
            for k, v in WORD.findall(re.sub(r"\([^)]*\)", "", text.upper()))
            if k == "G" and float(v) in (20, 21)
        }
        if units != {20}:
            raise ValueError("Expected an inch post")
        runs.append(cutting_laps(text))
    if len(runs[0]) not in (4, 5) or len(runs[1]) != len(runs[0]):
        raise ValueError(
            f"Outside-profile lap counts: reference {len(runs[0])}, candidate {len(runs[1])}"
        )
    result = []
    for (refname, z, master), (name, depth, trial) in zip(*runs):
        if [s[0] for s in master] != [1, 3, 1, 2, 1, 2, 1, 2, 1, 2, 1, 3, 1]:
            raise ValueError(f"Unexpected reference geometry in {refname}")
        if [s[0] for s in trial] != [s[0] for s in master]:
            raise ValueError(f"{name} at {depth}: line/arc sequence differs")
        delta = max(
            [abs(z - depth)]
            + [
                abs(x - y)
                for a, b in zip(master, trial)
                for pair1, pair2 in zip(a[1:], b[1:])
                for x, y in zip(pair1, pair2)
            ]
        )
        if delta > TOL:
            raise ValueError(
                f"{name} at {depth}: coordinate or arc offset differs by {delta:.6f} in"
            )
        result.append(
            {
                "operation": name,
                "z_in": depth,
                "in_line_in": round(math.dist(trial[0][1], trial[0][2]), 5),
                "in_radius_in": round(math.hypot(*trial[1][3]), 5),
                "out_radius_in": round(math.hypot(*trial[-2][3]), 5),
                "out_line_in": round(math.dist(trial[-1][1], trial[-1][2]), 5),
                "max_coordinate_difference_in": round(delta, 6),
            }
        )
    return {
        "reference_sha256": hashlib.sha256(programs[0]).hexdigest(),
        "nc_sha256": hashlib.sha256(programs[1]).hexdigest(),
        "tolerance_in": TOL,
        "laps": result,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.reference, args.candidate), indent=2))
