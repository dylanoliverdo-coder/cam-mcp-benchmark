"""Run a FreeCAD bracket finishing post through LinuxCNC rs274 with signed D3/D8 wear."""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path


def measured_walls(trace, register):
    op = (
        "OPEN SLOT WALL FINISH WEAR D3"
        if register == 3
        else "OPEN SLOT ROOT CORNER REST FINISH WEAR D8"
    )
    section = trace.split(f"begin operation: {op}", 1)[1].split(
        f"finish operation: {op}", 1
    )[0]
    sample_x = 4.45 if register == 3 else 3.95
    walls = {}
    previous = None
    for kind, x, y in re.findall(
        r"(STRAIGHT_FEED|ARC_FEED|STRAIGHT_TRAVERSE)\(([-.0-9]+), ([-.0-9]+),", section
    ):
        point = float(x), float(y)
        if previous is not None and kind == "STRAIGHT_FEED":
            x0, y0 = previous
            if (
                min(x0, point[0]) < sample_x < max(x0, point[0])
                and abs(y0 - point[1]) < 0.00001
            ):
                walls["north_y_in" if point[0] < x0 else "south_y_in"] = point[1]
        previous = point
    if len(walls) != 2:
        raise ValueError(f"Missing full-width wall motion in {op}: {walls}")
    return walls


def run(nc, executable):
    nc = nc.resolve()
    rows = []
    for d3, d8 in [(0, 0), (0.002, 0), (-0.002, 0), (0, 0.002), (0, -0.002)]:
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            table, variables, trace = [
                work / s for s in ("tool.tbl", "parameters.var", "canonical.txt")
            ]
            table.write_text(
                "".join(
                    f"T{n} P{n} Z0 D{ {3: d3, 8: d8}.get(n, 0):.4f}\n"
                    for n in range(1, 9)
                )
            )
            variables.write_text("".join(f"{n} 0.000000\n" for n in range(5161, 5390)))
            proc = subprocess.run(
                [
                    str(executable),
                    "-g",
                    "-n",
                    "2",
                    "-t",
                    str(table),
                    "-v",
                    str(variables),
                    str(nc),
                    str(trace),
                ],
                cwd=work,
                check=False,
                capture_output=True,
                text=True,
                timeout=60,
            )
            raw = trace.read_bytes() if trace.exists() else b""
            if proc.returncode or b"PROGRAM_END()" not in raw:
                raise ValueError(
                    f"rs274 failed at D3={d3} D8={d8}: {proc.stderr} {proc.stdout}"
                )
            result = {"D3_diameter_in": d3, "D8_diameter_in": d8, "program_end": True}
            for register, wear in [(3, d3), (8, d8)]:
                walls = measured_walls(raw.decode(), register)
                neutral = rows[0][f"D{register}_walls"] if rows else walls
                for side, sign in [("north_y_in", -1), ("south_y_in", 1)]:
                    if abs(walls[side] - neutral[side] - sign * wear / 2) > 0.00011:
                        raise ValueError(
                            f"D{register} {side} has the wrong displacement at D3={d3} D8={d8}: {walls}"
                        )
                result[f"D{register}_walls"] = walls
            rows.append(result)
    return {
        "nc_sha256": hashlib.sha256(nc.read_bytes()).hexdigest(),
        "interpreter": "LinuxCNC rs274",
        "runs": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nc", type=Path)
    parser.add_argument("--rs274", default="rs274")
    args = parser.parse_args()
    print(json.dumps(run(args.nc, args.rs274), indent=2))
