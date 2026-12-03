"""Compare resolved Mastercam motion in named operations with an independently checked G20 post."""

import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re

WORD = re.compile(r"([A-Z])\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))")
MARKER = re.compile(r"^\( ([^()]+) \)$")
G_CODES = {0, 1, 2, 3, 17, 20, 28, 40, 41, 42, 43, 49, 54, 80, 81, 83, 90, 91, 98, 99}
M_CODES = {0, 1, 3, 4, 5, 6, 7, 8, 9, 30}
ROOT = Path(__file__).resolve().parent.parent
SLOT = "OPEN SLOT WALL FINISH WEAR D3"
REST = "OPEN SLOT ROOT CORNER REST FINISH WEAR D8"
STEPS = (
    "DRILL 4X",
    "DRILL 2X",
    "OPEN SLOT ROUGH",
    "OPEN SLOT FLOOR FINISH",
    SLOT,
    "OPEN SLOT ROOT CORNER REST ROUGH",
    REST,
)
PIN = "21ba1e5bec987d3da0ac4b722ca10f4523c188d976056119e3a03e80d83e1f55"


def words(line):
    code = re.sub(r"\([^()]*\)", "", line).strip()
    if code in ("", "%"):
        return []
    if WORD.sub("", code).strip():
        raise ValueError("unsupported word, macro, comment or control flow")
    result = [(k, Decimal(v)) for k, v in WORD.findall(code)]
    if any(k not in "ONGMFTSHDXYZAIJQR" for k, _ in result):
        raise ValueError("unsupported word or axis")
    gs = [v for k, v in result if k == "G"]
    ms = [v for k, v in result if k == "M"]
    if set(gs) - G_CODES or set(ms) - M_CODES:
        raise ValueError(f"unsupported G/M word in {code}")
    if any(k == "A" and v != 0 for k, v in result):
        raise ValueError("rotated A axis is outside the bracket frame")
    if any(n > 1 for k, n in Counter(k for k, _ in result if k not in "GM").items()):
        raise ValueError("duplicate word")
    if (
        any(
            sum(g in family for g in gs) > 1
            for family in (
                (0, 1, 2, 3, 81, 83),
                (40, 41, 42),
                (90, 91),
                (43, 49),
                (98, 99),
            )
        )
        or len(set(ms) & {3, 4, 5}) > 1
    ):
        raise ValueError("conflicting modal words")
    return result


def scopes(program, names, boundaries=None):
    s = dict(
        units=None,
        plane=None,
        wcs=None,
        distance=None,
        motion=None,
        comp=None,
        register=None,
        tool=None,
        pending_tool=None,
        length_mode=None,
        h=None,
        spindle=None,
        rotary=None,
        x=None,
        y=None,
        z=None,
    )
    records = {}
    headers = []
    active = None
    ended = False
    for number, raw in enumerate(program.splitlines(), 1):
        raw = raw.strip().upper()
        label = MARKER.fullmatch(raw)
        if label:
            headers.append(label[1].strip())
        if label and (boundaries is None or label[1].strip() in boundaries):
            title = label[1].strip()
            if title in names:
                if title in records:
                    raise ValueError(f"duplicate operation {title}")
                records[title] = []
                active = title
            else:
                active = None
        try:
            parsed = words(raw)
        except ValueError as e:
            raise ValueError(f"line {number}: {e}") from e
        if not parsed:
            continue
        if ended:
            raise ValueError(f"executable blocks after M30 at line {number}")
        w = dict(parsed)
        gs = {v for k, v in parsed if k == "G"}
        ms = {v for k, v in parsed if k == "M"}
        if "O" in w and any(k == "O" for k, _ in parsed) and s["units"] is not None:
            raise ValueError("multiple programs")
        if active and not records[active]:
            if any(
                s[k] != v
                for k, v in dict(
                    units=20, plane=17, wcs=54, distance=90, comp=40
                ).items()
            ):
                raise ValueError(f"{active}: entry requires known G20 G17 G54 G90 G40")
            # The D register is inert under G40. A tool preselection is inert until M6.
            state = tuple(
                (k, s[k])
                for k in (
                    "units",
                    "plane",
                    "wcs",
                    "distance",
                    "motion",
                    "comp",
                    "tool",
                    "length_mode",
                    "h",
                    "spindle",
                    "rotary",
                    "x",
                    "y",
                    "z",
                )
            )
            records[active].append((number, ("entry", state)))
        if active:
            if 28 in gs or 30 in ms:
                if s["comp"] != 40:
                    raise ValueError(f"{active}: missing G40 before retract/end")
            # Retain XYZ, I/J, motion, comp and D/H even on lead-in and cancel blocks.
            # Feed, RPM and sequence numbers do not change this geometric comparison.
            signature = tuple(sorted((k, v) for k, v in parsed if k not in "NFS"))
            if signature:
                records[active].append((number, signature))
        for key, family in (
            ("units", {20}),
            ("plane", {17}),
            ("wcs", {54}),
            ("distance", {90, 91}),
            ("motion", {0, 1, 2, 3, 80, 81, 83}),
            ("comp", {40, 41, 42}),
            ("length_mode", {43, 49}),
        ):
            if selected := gs & family:
                if key == "motion" and len(selected) > 1:
                    selected.discard(80)
                s[key] = next(iter(selected))
        if "T" in w:
            s["pending_tool"] = w["T"]
        if 6 in ms:
            s["tool"] = s["pending_tool"]
        if "D" in w:
            s["register"] = w["D"]
        if "H" in w:
            s["h"] = w["H"]
        if spin := ms & {3, 4, 5}:
            s["spindle"] = next(iter(spin))
        if "A" in w and s["distance"] == 90:
            s["rotary"] = w["A"]
        for axis in "XYZ":
            key = axis.lower()
            if axis in w:
                if 28 in gs:
                    s[key] = None
                elif s["distance"] == 90:
                    s[key] = w[axis]
                elif s[key] is not None:
                    s[key] += w[axis]
        if s["motion"] in (81, 83):
            s["z"] = None  # subsequent program must explicitly establish Z
        if 30 in ms:
            ended = True
    if not ended or set(records) != set(names):
        raise ValueError(f"missing M30 or named operation: {set(names) - set(records)}")
    return records, headers


def run(nc, reference, names, bracket, setup):
    expected, reference_labels = scopes(
        reference.read_text(encoding="utf-8-sig"), names
    )
    actual, labels = scopes(
        nc.read_text(encoding="utf-8-sig"), names, set(reference_labels)
    )
    if bracket:
        if sha256(reference.read_bytes()).hexdigest() != PIN:
            raise ValueError("benchmark reference hash differs")
        hits = [[i for i, v in enumerate(labels) if k in v] for k in STEPS]
        if any(len(h) != 1 for h in hits) or [h[0] for h in hits] != sorted(
            h[0] for h in hits
        ):
            raise ValueError(
                "expected both drills before slot rough, floor, D3, rest rough and D8"
            )
        for name, following in (
            (SLOT, "OPEN SLOT ROOT CORNER REST ROUGH"),
            (REST, "OP4 OUTER PROFILE"),
        ):
            pos = labels.index(name)
            if labels[pos + 1 : pos + 2] != [following] or labels.count(following) != 1:
                raise ValueError(f"{name}: unexpected operation boundary")
        shop_setup = json.loads(setup.read_text(encoding="utf-8-sig"))
        if shop_setup.get("up") != "+Z" or shop_setup.get("translation_mm") != [
            0,
            0,
            0,
        ]:
            raise ValueError(
                "shop setup must use the bracket +Z frame and zero translation"
            )
        tools = shop_setup["tools"]
        for n, diameter in ((3, 6.35), (8, 3.175)):
            rows = [t for t in tools if t["tool_number"] == n]
            if (
                len(rows) != 1
                or rows[0]["category"] != "endmill"
                or abs(Decimal(str(rows[0]["diameter_mm"])) - Decimal(str(diameter)))
                > Decimal("0.00001")
                or abs(
                    Decimal(str(rows[0]["diameter_in"])) * Decimal("25.4")
                    - Decimal(str(diameter))
                )
                > Decimal("0.00001")
            ):
                raise ValueError(
                    f"T{n} readback must be the specified flat endmill diameter"
                )
    receipts = []
    for op in names:
        old, new = expected[op], actual[op]
        for k, ((_, ref), (line, trial)) in enumerate(zip(old, new)):
            if ref != trial:
                raise ValueError(
                    f"{op}, candidate line {line}: expected {ref}, received {trial}; inspect chain, lead or inherited state"
                )
        if len(old) != len(new):
            raise ValueError(
                f"{op}: expected {len(old) - 1} geometry/state blocks, saw {len(new) - 1}"
            )
        receipts.append({"operation": op, "matched_blocks": len(old) - 1})
    return {
        "scope": "named operation geometry and incoming state against reference, nominal wear",
        "nc_sha256": sha256(nc.read_bytes()).hexdigest(),
        "reference_sha256": sha256(reference.read_bytes()).hexdigest(),
        "matched": receipts,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("nc", type=Path)
    ap.add_argument("--setup", type=Path)
    ap.add_argument("--reference", type=Path)
    ap.add_argument("--operation", action="append")
    a = ap.parse_args()
    if bool(a.operation) != bool(a.reference):
        ap.error(
            "custom comparison requires both --reference and at least one --operation"
        )
    if not a.reference and not a.setup:
        ap.error("bracket check requires --setup from the shop")
    try:
        result = run(
            a.nc,
            a.reference or ROOT / "references/bracket-mastercam.nc",
            a.operation or [SLOT, REST],
            not a.reference,
            a.setup,
        )
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, KeyError, TypeError, ArithmeticError) as error:
        raise SystemExit(f"HOLD: {error}")
