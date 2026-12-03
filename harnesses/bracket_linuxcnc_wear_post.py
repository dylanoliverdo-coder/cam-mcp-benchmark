"""LinuxCNC inch post for the demo bracket's two machine-adjustable wall finishes.

Install beside FreeCAD external posts if posting the finishing job from the GUI.
D3 and D8 are signed *diameter wear* entries starting at zero in the LinuxCNC tool
table. The native toolpaths already include the nominal cutter radius.
"""

import itertools
import re
from pathlib import Path

from Path.Post.scripts import linuxcnc_legacy_post as linuxcnc

# The legacy post queries these module globals during discovery.
TOOLTIP = "LinuxCNC demo bracket with D3/D8 diameter wear"
TOOLTIP_ARGS = getattr(linuxcnc, "TOOLTIP_ARGS", "")
UNITS = "G20"
OPERATIONS = {
    "OPEN SLOT WALL FINISH WEAR D3": 3,
    "OPEN SLOT ROOT CORNER REST FINISH WEAR D8": 8,
}


def add_wear(text):
    lines = text.splitlines(keepends=True)
    spans = {}
    for i, line in enumerate(lines):
        for label in OPERATIONS:
            if line.strip() == f"(begin operation: {label})":
                if label in spans:
                    raise ValueError(f"Duplicate operation {label}")
                end = next(
                    j
                    for j in range(i + 1, len(lines))
                    if lines[j].strip() == f"(finish operation: {label})"
                )
                spans[label] = (i, end)
    if set(spans) != set(OPERATIONS):
        raise ValueError("Expected both tagged bracket wear finishes")
    for label, (begin, end) in spans.items():
        xy = [
            j
            for j in range(begin + 1, end)
            if re.match(r"^G[123] ", lines[j])
            and re.search(r"\b[XY][-+.0-9]", lines[j])
        ]
        if len(xy) < 5:
            raise ValueError(f"No complete single-depth wall pass in {label}")
        first, last = xy[0], xy[-1]
        coords = lambda line: {
            k: float(v) for k, v in re.findall(r"([XYZ])([-+.0-9]+)", line)
        }
        if not (
            lines[first].startswith("G1 ")
            and lines[last].startswith("G1 ")
            and all(abs(coords(lines[j]).get("Z", 0) - 0.5512) < 0.0002 for j in xy)
        ):
            raise ValueError(f"The lead must be linear at the slot floor for {label}")
        if any(re.match(r"^G0 ", lines[j]) for j in range(first, last + 1)):
            raise ValueError(f"Unexpected retract inside {label}")
        register = OPERATIONS[label]
        # This bracket has a north-wall entry heading toward -X. Reverse travel
        # requires the other compensation side and must be independently checked.
        points = [coords(lines[j]) for j in xy]
        if not any(
            b.get("X", 0) < a.get("X", 0)
            and abs(b.get("Y", 0) - a.get("Y", 99)) < 0.0002
            and b.get("Y", 0) > 40 / 25.4
            for a, b in itertools.pairwise(points)
        ):
            raise ValueError(f"North wall travel is reversed for {label}")
        lines[first] = lines[first].replace("G1 ", f"G1 G41 D{register} ", 1)
        lines[last] = lines[last].replace("G1 ", "G1 G40 ", 1)
    return "".join(lines)


def export(objects, filename, argstring):
    if "--inches" not in argstring.split():
        raise ValueError("The demo bracket wear post requires --inches")
    source = linuxcnc.export(objects, "-", argstring)
    output = add_wear(source)
    if filename != "-":
        Path(filename).write_text(output, encoding="utf-8")
    return output
