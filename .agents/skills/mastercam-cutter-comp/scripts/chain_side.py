"""Resolve cutter side using paired material probes in a finished STEP section."""

import argparse
import hashlib
import json
import math
from pathlib import Path


def point(value):
    if len(value) != 2 or not all(
        isinstance(x, (int, float)) and math.isfinite(x) for x in value
    ):
        raise ValueError("expected two finite coordinates in operation-plane mm")
    return tuple(value)


def material(p, edges):
    x, y = p
    inside = False
    for (ax, ay), (bx, by) in edges:
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
    return inside


def boundary_distance(p, edges):
    nearest = math.inf
    for a, b in edges:
        dx, dy = b[0] - a[0], b[1] - a[1]
        length2 = dx * dx + dy * dy
        if length2:
            k = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
            nearest = min(
                nearest, math.hypot(p[0] - a[0] - k * dx, p[1] - a[1] - k * dy)
            )
    return nearest


def vertices(c):
    pts = [point(x) for x in c["vertices_uv_mm"]]
    if not isinstance(c["closed"], bool):
        raise ValueError("closed must be true or false")
    if c["closed"] and pts and pts[0] == pts[-1]:
        pts.pop()
    if len(pts) < (3 if c["closed"] else 2):
        raise ValueError("incomplete chain")
    return pts


def frame_matches(section, observed):
    if observed.get("section_height_mm") != section["section_height_mm"]:
        raise ValueError("material witness height differs from the contract")
    for key in ("origin_world_mm", "plane_x_world", "tool_z_world"):
        a, b = section[key], observed[key]
        if (
            len(b) != 3
            or not all(math.isfinite(x) for x in b)
            or math.dist(a, b) > 1e-6
        ):
            raise ValueError(
                "native readback uses a different coordinate frame: " + key
            )


def segment_stations(a, b, edges):
    """Partition at every section intersection, including overlapping collinear edges."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    ts = {0.0, 1.0}
    for u, v in edges:
        ex, ey = v[0] - u[0], v[1] - u[1]
        ox, oy = u[0] - a[0], u[1] - a[1]
        det = dx * ey - dy * ex
        if abs(det) > 1e-12:
            t = (ox * ey - oy * ex) / det
            e = (ox * dy - oy * dx) / det
            if 0 < t < 1 and -1e-10 <= e <= 1 + 1e-10:
                ts.add(t)
        elif abs(ox * dy - oy * dx) < 1e-8:
            for x, y in (u, v):
                t = ((x - a[0]) * dx + (y - a[1]) * dy) / length2
                if 0 < t < 1:
                    ts.add(t)
    stations = sorted(ts)
    return stations, [
        (u + v) / 2 for u, v in zip(stations, stations[1:]) if v - u > 1e-12
    ]


def resolve(c, section):
    side = c["side"].lower()
    mode = c["mode"].lower()
    if mode not in ("wear", "computer", "control") or side not in ("left", "right"):
        raise ValueError(
            "expected wall geometry and wear, computer or control with explicit left/right"
        )
    diameter = c["diameter_mm"]
    if not math.isfinite(diameter) or diameter <= 0:
        raise ValueError("tool diameter must be positive and finite")
    if c.get("geometry") != "nominal_wall":
        raise ValueError(
            "supply nominal wall geometry; cutter-center wires require a separate path strategy"
        )
    pts = vertices(c)
    edges = []
    for ring in section["rings_uv_mm"]:
        xy = [point(x) for x in ring]
        edges.extend(zip(xy, xy[1:] + xy[:1]))
    tol = section["deflection_mm"]
    if not edges or not 0 < tol < 0.05:
        raise ValueError("empty or coarse section; export using a finer deflection")
    probe_offsets = (4 * tol, 8 * tol, 16 * tol)
    segments = list(zip(pts, pts[1:] + (pts[:1] if c["closed"] else [])))
    rows = []
    observed_sides = set()
    for i, (a, b) in enumerate(segments):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if length < 1e-8:
            raise ValueError(f"zero-length segment {i + 1}")
        nx, ny = -dy / length, dx / length
        votes = set()
        witness = None
        cuts, intervals = segment_stations(a, b, edges)
        # Within each interval the polyline is on the boundary, in material,
        # or in clear space. A short penetration cannot hide between stations.
        gaps = [(point(u), point(v)) for u, v in c.get("clear_gaps_uv_mm", [])]
        for t in cuts + intervals:
            p = (a[0] + t * dx, a[1] + t * dy)
            distance = boundary_distance(p, edges)
            if distance > 1e-7 and material(p, edges):
                raise ValueError(f"segment {i + 1} enters protected material at {p}")
            if distance > 2 * tol and boundary_distance(p, gaps) > 2 * tol:
                raise ValueError(
                    f"segment {i + 1}: ambiguous wall or undeclared extension/interruption at {p}"
                )
        # The interrupted bore and any extension in air can split one geometric wall.
        count = max(7, min(121, math.ceil(length)))
        for t in intervals + [(k + 0.5) / count for k in range(count)]:
            mid = (a[0] + t * dx, a[1] + t * dy)
            distance = boundary_distance(mid, edges)
            if distance > 2 * tol:
                if material(mid, edges):
                    raise ValueError(
                        f"segment {i + 1} runs inside the finished solid at {mid}"
                    )
                continue
            for offset in probe_offsets:
                left = (mid[0] + offset * nx, mid[1] + offset * ny)
                right = (mid[0] - offset * nx, mid[1] - offset * ny)
                if (
                    min(boundary_distance(left, edges), boundary_distance(right, edges))
                    < 1.5 * tol
                ):
                    continue
                l, r = material(left, edges), material(right, edges)
                if l != r:
                    votes.add("right" if l else "left")
                    witness = {
                        "on_wall_uv_mm": mid,
                        "material_uv_mm": left if l else right,
                        "clear_uv_mm": right if l else left,
                    }
                    break
        if len(votes) != 1:
            raise ValueError(
                f"segment {i + 1}: ambiguous or conflicting wall evidence; split at the transition or take another section"
            )
        clear = votes.pop()
        observed_sides.add(clear)
        rows.append(
            {
                "segment": i + 1,
                "from_uv_mm": a,
                "to_uv_mm": b,
                "clear_side_as_given": clear,
                **witness,
            }
        )
    if len(observed_sides) != 1:
        raise ValueError("material changes side across this chain; split the chain")
    reverse = side not in observed_sides
    recommended = list(reversed(pts)) if reverse else pts
    if reverse and c["closed"]:
        recommended = [recommended[-1]] + recommended[:-1]
    token = {
        "wear": {
            "programmed_offset_mm": diameter / 2,
            "initial_register": "zero signed wear",
        },
        "computer": {
            "programmed_offset_mm": diameter / 2,
            "initial_register": "no lateral D correction",
        },
        "control": {
            "programmed_offset_mm": 0,
            "initial_register": "full nominal cutter offset in control convention",
        },
    }[mode]
    return {
        "chain": c["name"],
        "action": "reverse" if reverse else "keep",
        "mode": mode,
        "side": side,
        "recommended_vertices_uv_mm": recommended,
        "closed": c["closed"],
        "witnesses": rows,
        **token,
    }


def match_readback(planned, native, section):
    if native.get("observed_via") not in ("chain_manager", "native_api"):
        raise ValueError(
            "provide a Chain Manager or native API observation, separate from the proposed wire"
        )
    frame_matches(section, native)
    if (
        native.get("step_sha256") != section["step_sha256"]
        or native.get("units") != "mm"
    ):
        raise ValueError(
            "native readback must identify the matching STEP and projected units"
        )
    observed = {x["name"]: x for x in native["chains"]}
    if len(observed) != len(native["chains"]) or set(observed) != {
        x["name"] for x in planned
    }:
        raise ValueError("missing, extra or duplicate native chains")
    for c in planned:
        n = observed[c["name"]]
        for key in ("closed", "mode", "side", "geometry", "diameter_mm"):
            if n[key] != c[key]:
                raise ValueError(f"{c['name']}: readback differs for {key}")
        if c["mode"] in ("wear", "control") and (
            not isinstance(c.get("register"), int)
            or c["register"] <= 0
            or n.get("register") != c["register"]
        ):
            raise ValueError(f"{c['name']}: D register mismatch")
        want = resolve(c, section)["recommended_vertices_uv_mm"]
        pts = vertices(n)
        if len(pts) != len(want):
            raise ValueError(f"{c['name']}: native curve or vertex count differs")
        starts = range(len(pts)) if c["closed"] else (0,)
        if not any(
            all(
                math.dist(want[k], pts[(k + i) % len(pts)]) <= section["deflection_mm"]
                for k in range(len(pts))
            )
            for i in starts
        ):
            raise ValueError(
                f"{c['name']}: selected chain, start or travel differs from STEP-side solution"
            )
        if (
            resolve(dict(n, clear_gaps_uv_mm=c.get("clear_gaps_uv_mm", [])), section)[
                "action"
            ]
            != "keep"
        ):
            raise ValueError(
                f"{c['name']}: native travel puts cutter on protected side"
            )


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--section", type=Path, required=True)
    p.add_argument("--step", type=Path, required=True)
    p.add_argument("--chains", type=Path, required=True)
    p.add_argument("--resolved", type=Path)
    p.add_argument(
        "--write-plan",
        type=Path,
        help="write STEP-oriented nominal chains for CAM selection",
    )
    p.add_argument(
        "--require-oriented",
        action="store_true",
        help="hold if any submitted travel needs reversal",
    )
    args = p.parse_args()
    s, d = load(args.section), load(args.chains)
    if (
        s["step_sha256"] != hashlib.sha256(args.step.read_bytes()).hexdigest()
        or s["units"] != "mm"
    ):
        raise ValueError("STEP hash or units differ from the material section")
    frame_matches(s, d)
    if d.get("units") != "mm" or d.get("step_sha256") != s["step_sha256"]:
        raise ValueError("chain contract and section must use the same STEP and mm")
    cs = d["chains"]
    if not cs or len({x["name"] for x in cs}) != len(cs):
        raise ValueError("missing or duplicate chain names")
    results = [resolve(c, s) for c in cs]
    if args.write_plan:
        if args.write_plan.resolve() in {
            path.resolve()
            for path in (args.step, args.section, args.chains, args.resolved)
            if path
        }:
            raise ValueError("write the oriented plan to a separate path")
        planned = dict(
            d,
            observed_via="derived_plan",
            chains=[
                dict(chain, vertices_uv_mm=result["recommended_vertices_uv_mm"])
                for chain, result in zip(cs, results)
            ],
        )
        args.write_plan.write_text(
            json.dumps(planned, indent=2) + "\n", encoding="utf-8"
        )
    if args.require_oriented and any(row["action"] == "reverse" for row in results):
        raise ValueError(
            "reverse the proposed travel for "
            + ", ".join(row["chain"] for row in results if row["action"] == "reverse")
        )
    if args.resolved:
        match_readback(cs, load(args.resolved), s)
    print(
        json.dumps(
            {
                "status": "native travel matches" if args.resolved else "planning only",
                "step_sha256": s["step_sha256"],
                "chains": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, TypeError, IndexError) as error:
        raise SystemExit(f"HOLD: {error}")
