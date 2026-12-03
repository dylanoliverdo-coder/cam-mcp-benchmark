"""Check the posted D3 wear moves on the demo bracket's open slot."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys


def check_slot_comp(nc: str, parse, tool_diameter_mm: float = 6.0) -> dict:
    radius = tool_diameter_mm / 2
    marker = "OPEN SLOT WALL FINISH WEAR D3"
    before, found, remainder = nc.partition(marker)
    if not found or "OPEN SLOT ROOT CORNER REST" not in remainder:
        raise ValueError("The slot wall finish and its following rest operation must be present")
    finish = remainder.split("OPEN SLOT ROOT CORNER REST", 1)[0].split("\n", 1)[1].rsplit("\n", 1)[0]
    if min(before.find("DRILL 4X"), before.find("DRILL 2X")) < 0:
        raise ValueError("Both drill operations must appear before the slot finish")
    if max(before.find("DRILL 4X"), before.find("DRILL 2X")) > before.find("OPEN SLOT"):
        raise ValueError("Drilling must precede the first open-slot operation")

    units = re.search(r"\bG(20|21)\b", before)
    if not units:
        raise ValueError("Missing explicit program units")
    scale = 25.4 if units[1] == "20" else 1.0
    comp_rows = []
    for line in finish.splitlines():
        code = line.split("(", 1)[0]
        comp = re.search(r"\bG(40|41|42)\b", code)
        if not comp:
            continue
        x = re.search(r"\bX([+-]?(?:\d+(?:\.\d*)?|\.\d+))", code)
        d3 = bool(re.search(r"\bD0*3\b", code))
        if x:
            comp_rows.append({"code": int(comp[1]), "x_mm": round(float(x[1]) * scale, 4), "d3": d3})
    active = [row for row in comp_rows if row["code"] in (41, 42)]
    codes = [row["code"] for row in comp_rows]
    pairs = list(zip(codes[::2], codes[1::2]))
    if not active or len(codes) != 2 * len(active) or any(a not in (41, 42) or b != 40 for a, b in pairs):
        raise ValueError("The slot finish must engage and cancel wear compensation")
    if any(not row["d3"] for row in active) or any(row["x_mm"] <= 122 + radius for row in comp_rows):
        raise ValueError("D3 must engage and cancel outside the blank plus the nominal cutter radius")
    if len({row["code"] for row in active}) != 1:
        raise ValueError("All finish passes must use the same compensation side")

    side = 1 if active[0]["code"] == 41 else -1
    parsed = parse(f"G{units[1]} G90 G17\nT3 M6\n" + finish)
    floor_walls = {}
    for op in parsed["ops"]:
        for x0, y0, z0, x1, y1, z1, cutting, _ in op["moves"]:
            if not cutting or max(abs(z0 - 14), abs(z1 - 14)) > 0.005:
                continue
            if not min(x0, x1) < 106 < max(x0, x1) or abs(y1-y0) > 0.005:
                continue
            # At D3=0 the programmed centers sit one nominal radius from each wall.
            expected_y = 36 + radius if side * (x1 - x0) > 0 else 44 - radius
            if abs(y1 - expected_y) > 0.005:
                raise ValueError(f"G{active[0]['code']} points into solid on the floor pass at Y{y1:.4f}")
            floor_walls[expected_y] = round(y1, 4)
    if set(floor_walls) != {36 + radius, 44 - radius}:
        raise ValueError("The floor pass must finish both slot walls from the clear side")
    return {
        "compensation": f"G{active[0]['code']} D3",
        "engage_and_cancel": comp_rows,
        "floor_tool_center_y_mm": floor_walls,
        "wear_assumption": "Programmed centers use nominal cutter geometry. D3 starts at zero wear.",
    }


def check_rest_leads(nc: str) -> dict:
    marker = "OPEN SLOT ROOT CORNER REST FINISH WEAR"
    prior, found, remainder = nc.partition(marker)
    if not found or "OPEN SLOT ROOT CORNER REST ROUGH" not in prior:
        raise ValueError("The D8 rest finish must follow the staged rest rough cut")
    units = re.search(r"\bG(20|21)\b", prior)
    scale = 25.4 if units and units[1] == "20" else 1.0
    leads = []
    in_finish = False
    xy = {}
    for line in (prior + marker + remainder.partition("OP4 OUTER")[0]).splitlines():
        if marker in line:
            in_finish = True
        code = line.split("(", 1)[0]
        start = xy.copy()
        for axis, value in re.findall(r"\b([XY])([+-]?(?:\d+(?:\.\d*)?|\.\d+))", code):
            xy[axis] = float(value) * scale
        toggle = re.search(r"\bG(40|41|42)\b", code)
        if not toggle or not in_finish or start == xy:
            continue
        if set(start) != {"X", "Y"} or set(xy) != {"X", "Y"}:
            raise ValueError("The D8 approach and exit need known XY coordinates")
        if toggle[1] != "40" and not re.search(r"\bD0*8\b", code):
            raise ValueError("The rest finish must engage D8 wear")
        cutter_r = 3.175 / 2
        # On both posts the lead travels at a fixed Z along a straight XY move.
        for point in (start, xy):
            if not (95 + cutter_r - 0.005 <= point["X"] <= 120):
                raise ValueError("The D8 lead crosses the protected slot root")
            if not (36 + cutter_r - 0.005 <= point["Y"] <= 44 - cutter_r + 0.005):
                raise ValueError("The D8 lead crosses a protected slot wall")
        leads.append({
            "code": int(toggle[1]),
            "xy_from_mm": [round(start[axis], 4) for axis in "XY"],
            "xy_to_mm": [round(xy[axis], 4) for axis in "XY"],
        })
    codes = [row["code"] for row in leads]
    if not codes or any(code not in (41, 42) for code in codes[::2]) or codes[1::2] != [40] * len(codes[::2]):
        raise ValueError("D8 must engage and cancel on paired leads in the cleared slot")
    return {"register": 8, "lead_moves": leads}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nc", type=Path, required=True)
    parser.add_argument("--millbill-src", type=Path, required=True)
    parser.add_argument("--setup", type=Path, help="Read the actual T3 diameter from the setup")
    args = parser.parse_args()
    sys.path.insert(0, str(args.millbill_src.resolve()))
    from cam_agent.services.gcode import parse
    try:
        nc = args.nc.read_text(encoding="utf-8")
        diameter = 6.0
        if args.setup:
            tools = json.loads(args.setup.read_text(encoding="utf-8"))["tools"]
            diameter = next(t["diameter_mm"] for t in tools if t["tool_number"] == 3)
        result = check_slot_comp(nc, parse, diameter)
        result["rest_finish"] = check_rest_leads(nc)
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
