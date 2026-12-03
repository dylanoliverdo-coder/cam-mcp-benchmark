"""Measure the final T6 helical cut in each demo bracket bore from the inch post."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import re


def measure(program, diameter_in):
    centers = [(25.0, 40.0), (95.0, 40.0)]
    turns = [0.0, 0.0]
    rise = [0.0, 0.0]
    radii = [[], []]
    heights = [[], []]
    tool = motion = None
    xyz = {}
    scale = None
    for line in program.splitlines():
        code = re.sub(r"\([^)]*\)", "", line.upper())
        words = [(letter, float(value)) for letter, value in re.findall(r"([A-Z])\s*([-+]?(?:\d+[.]?\d*|[.]\d+))", code)]
        w = dict(words)
        gs = {value for letter, value in words if letter == "G"}
        if 20 in gs:
            scale = 25.4
        if 21 in gs:
            raise ValueError("Expected an inch post")
        if "T" in w and ("M", 6) in words:
            tool = int(w["T"])
            xyz = {}
        if tool != 6:
            continue
        if gs & {28, 30, 53}:
            xyz = {}
            continue
        if gs & {0, 1, 2, 3}:
            motion = next(iter(gs & {0, 1, 2, 3}))
        if scale is None:
            raise ValueError("Expected G20 before thread motion")
        prior = xyz.copy()
        xyz.update({k:w[k]*scale for k in "XYZ" if k in w})
        if motion not in (2, 3) or "Z" not in w or not all(k in prior for k in "XYZ") or not ("I" in w or "J" in w):
            continue
        x0, y0 = prior["X"], prior["Y"]
        cx = x0 + w.get("I", 0)*scale
        cy = y0 + w.get("J", 0)*scale
        r = math.hypot(x0-cx, y0-cy)
        bore = min(range(2), key=lambda i: math.dist(centers[i], (cx, cy)))
        if math.dist(centers[bore], (cx, cy)) > 0.006:
            continue  # separate entry and exit arcs
        swept = 2*r + diameter_in*scale
        if swept > 6.006:
            raise ValueError("Thread-mill sweep overshoots the nominal major diameter")
        if swept < 5.994:
            continue  # roughing infeed
        dz = xyz["Z"]-prior["Z"]
        if motion != 3 or dz <= 0:
            raise ValueError("Finishing helix must ascend counterclockwise")
        end = math.atan2(xyz["Y"]-cy, xyz["X"]-cx)
        start = math.atan2(y0-cy, x0-cx)
        fraction = ((end-start) % math.tau)/math.tau
        if not fraction:
            fraction = 1
        if abs(dz/fraction - 1.0) > 0.02:
            raise ValueError("Pitch on a finishing arc exceeds inch-post rounding tolerance")
        turns[bore] += fraction
        rise[bore] += dz
        radii[bore].append(r)
        heights[bore].extend([prior["Z"], xyz["Z"]])
    result = []
    for i, center in enumerate(centers):
        if abs(turns[i]-10) > 0.02:
            raise ValueError(f"Expected ten full-radius turns at {center}, measured {turns[i]}")
        result.append({"center_mm":center, "ascending_G3_blocks":len(radii[i]), "turns":round(turns[i],5),
                       "mean_pitch_mm":round(rise[i]/turns[i],6),
                       "swept_major_diameter_range_mm":[round(2*f(radii[i])+diameter_in*25.4,5) for f in (min,max)],
                       "full_radius_tip_z_range_mm":[round(f(heights[i]),5) for f in (min,max)]})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nc", type=Path)
    parser.add_argument("--setup", required=True, type=Path)
    args = parser.parse_args()
    raw = args.nc.read_bytes()
    setup = json.loads(args.setup.read_text())
    t6 = next(t for t in setup["tools"] if t["tool_number"] == 6)
    print(json.dumps({"nc_sha256":sha256(raw).hexdigest(),"bores":measure(raw.decode(), t6["diameter_in"])}, indent=2))
