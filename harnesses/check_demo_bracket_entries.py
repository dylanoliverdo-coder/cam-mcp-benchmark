"""Replay the demo bracket's posted work-coordinate moves against the stock in motion order."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import ceil, floor, hypot
import os
from pathlib import Path
import re
import sys
from types import SimpleNamespace

import numpy as np

from score_nc_millbill_exact import STOCK_MAX_MM, STOCK_MIN_MM, default_demo_bracket_tools

STOCK_BITE_MM = 0.01
MACHINE_SPACE = re.compile(r"(?<![A-Z])G(?:53|28|30)(?![.0-9])", re.I)
DRILLS = {"twist_drill", "spot_drill", "tap", "thread_mill"}


def footprint(grid, move, radius):
    x0, y0, _, x1, y1, _ = move[:6]
    first_x = max(0, floor((min(x0, x1) - radius - grid.x0) / grid.res))
    first_y = max(0, floor((min(y0, y1) - radius - grid.y0) / grid.res))
    last_x = min(grid.nx, ceil((max(x0, x1) + radius - grid.x0) / grid.res) + 1)
    last_y = min(grid.ny, ceil((max(y0, y1) + radius - grid.y0) / grid.res) + 1)
    if last_x > first_x and last_y > first_y:
        return np.s_[first_y:last_y, first_x:last_x]
    return None


def replay_entry(
    raw_nc: bytes,
    nc_name: str,
    cell: float,
    setup: dict,
    *,
    check_thread_mill=False,
    stock_min=None,
    stock_max=None,
) -> dict:
    from cam_agent.services import exact, gcode
    from cam_agent.services.cnc import code_body
    from cam_agent.services.dexel import DexelMap, shape_for
    from cam_agent.services.verify import ops_meta_for

    lo = list(stock_min) if stock_min is not None else STOCK_MIN_MM
    hi = list(stock_max) if stock_max is not None else STOCK_MAX_MM
    nx, ny = (ceil((hi[i] - lo[i]) / cell) for i in (0, 1))
    grid = SimpleNamespace(
        x0=lo[0] + cell / 2, y0=lo[1] + cell / 2, nx=nx, ny=ny, res=cell, shape=(ny, nx),
    )
    stock = DexelMap(grid, np.full(grid.shape, hi[2]), np.full(grid.shape, lo[2]))
    blocks = raw_nc.decode("utf-8").splitlines()
    work_blocks = [line for line in blocks if not MACHINE_SPACE.search(code_body(line))]
    program = gcode.parse("\n".join(work_blocks) + "\n", arc_tol=exact.ARC_TOL)
    tools = setup["tools"] if setup else default_demo_bracket_tools(sweep_thread_mill=False)
    metadata = ops_meta_for(program, setup.get("operations", []), tools)
    operation_rows = []
    findings = []
    unmapped = []

    for operation, tool in zip(program["ops"], metadata):
        thread_mill = check_thread_mill and tool["category"] == "thread_mill"
        profile = tool["tool"]
        process = tool["process"] or ""
        if thread_mill:
            # Use the full crest radius to probe entries. Leave the tap-drilled stock
            # in place throughout this operation for a conservative clearance check.
            profile = {**profile, "category": "endmill"}
            process = ""
        shape = shape_for(profile, process) if profile else None
        moves = [move for move in operation["moves"] if min(move[2], move[5]) < hi[2] - 1e-6]
        if shape is None:
            if moves:
                unmapped.append({"operation": operation["name"], "below_top_segments": len(moves)})
            continue

        is_mill = thread_mill or tool["category"] not in DRILLS
        row = {"operation": operation["name"], "tool": tool["tool"]["tool_number"],
               "below_top_rapids": 0, "milling_axial_descents": 0, "descending_xy_feed_segments": 0}
        for index, move in enumerate(operation["moves"], start=1):
            x0, y0, z0, x1, y1, z1, cutting, _ = move
            if min(z0, z1) >= hi[2] - 1e-6:
                continue
            axial = hypot(x1 - x0, y1 - y0) < 1e-6
            descending = z0 - z1 > 1e-6
            category = None
            if not cutting:
                category = "rapid"
                row["below_top_rapids"] += 1
            elif is_mill and descending:
                if axial:
                    category = "axial"
                    row["milling_axial_descents"] += 1
                else:
                    row["descending_xy_feed_segments"] += 1

            region = footprint(grid, move, shape.R) if category else None
            if region is None:
                if cutting and not thread_mill:
                    stock.cut(shape, *move[:6])
                continue

            before = stock.h[region].copy()
            preserve_stock = not cutting or thread_mill
            if preserve_stock:
                owner = stock.owner[region].copy()
            stock.cut(shape, *move[:6])
            bite = np.maximum(before - lo[2], 0) - np.maximum(stock.h[region] - lo[2], 0)
            deepest = float(bite.max())
            if deepest > STOCK_BITE_MM:
                findings.append({
                    "operation": row["operation"], "tool": row["tool"], "segment": index, "kind": category,
                    "from_xyz_mm": list(move[:3]), "to_xyz_mm": list(move[3:6]),
                    "max_bite_mm": round(deepest, 4), "stock_mm3": round(float(bite.sum() * cell**2), 4),
                })
            if preserve_stock:
                stock.h[region] = before
                stock.owner[region] = owner
        operation_rows.append(row)

    return {
        "nc_file": nc_name, "nc_sha256": sha256(raw_nc).hexdigest(),
        "cell_mm": cell, "stock_bbox_mm": [*lo, *hi], "stock_bite_threshold_mm": STOCK_BITE_MM,
        "excluded_machine_coordinate_blocks": len(blocks) - len(work_blocks),
        "parse_warnings": program["warnings"], "unmapped_below_top_moves": unmapped,
        "operations": operation_rows, "findings": findings,
        "ok": bool(operation_rows) and not (findings or unmapped or program["warnings"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nc", type=Path, required=True)
    parser.add_argument("--millbill-src", type=Path, default=os.environ.get("MILLBILL_SRC"))
    parser.add_argument("--setup", type=Path, help="Optional tool and operation map for a saved MillBill run")
    parser.add_argument("--threaded", action="store_true", help="Check thread-mill entry against the tap-drilled bores")
    parser.add_argument("--cell-mm", type=float, choices=(0.1, 0.05), default=0.05)
    parser.add_argument("--stock-min", type=float, nargs=3, default=STOCK_MIN_MM)
    parser.add_argument("--stock-max", type=float, nargs=3, default=STOCK_MAX_MM)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.millbill_src is None or not (args.millbill_src / "cam_agent").is_dir():
        parser.error("provide --millbill-src or set MILLBILL_SRC")
    sys.path.insert(0, str(args.millbill_src.resolve()))
    setup = json.loads(args.setup.read_text(encoding="utf-8")) if args.setup else {}
    result = replay_entry(
        args.nc.read_bytes(),
        args.nc.name,
        args.cell_mm,
        setup,
        check_thread_mill=args.threaded,
        stock_min=args.stock_min,
        stock_max=args.stock_max,
    )
    if args.threaded:
        result["thread_mill_entry_check"] = "full cutter diameter; no thread stock removal credited"
    receipt = json.dumps(result, indent=2) + "\n"
    if args.out is not None:
        args.out.write_text(receipt, encoding="utf-8")
    sys.stdout.write(receipt)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
