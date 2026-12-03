"""Apply native lead dressups to an inch demo-bracket FreeCAD project and repost it.

Run with FreeCADCmd. BENCH_FC_SOURCE and BENCH_FC_OUTPUT select the input project
and output directory. BENCH_MILLBILL_SRC points to MillBill's src directory.
BENCH_FC_FINISH=1 enables slot wear and finishing. BENCH_FC_THREADED=1
adds the Micro 100 thread mill and both M6 holes.
"""

import hashlib
import json
import os
import re
import sys
from pathlib import Path

import FreeCAD as App
from Path.Dressup.Gui.LeadInOut import ObjectDressup
from Path.Post.scripts import linuxcnc_legacy_post

sys.path.insert(0, os.environ["BENCH_MILLBILL_SRC"])
from cam_agent.services.cnc import normalize_comments, validate_linuxcnc_comments


def dress_operation(doc, job, base, name, label, outside=False):
    base.touch()
    base.recompute()
    dress = doc.addObject("Path::FeaturePython", name)
    proxy = ObjectDressup(dress, base)
    job.Proxy.addOperation(dress, base, removeBefore=True)
    proxy.setup(dress)
    for prop in ("RadiusIn", "RadiusOut"):
        dress.setExpression(prop, None)
    if outside:
        dress.StyleIn = dress.StyleOut = "Arc"
        dress.AngleIn = dress.AngleOut = 90
        dress.RadiusIn = dress.RadiusOut = 5
        dress.ExtendIn = dress.ExtendOut = 10
        dress.RetractThreshold = 0
    else:
        dress.StyleIn = "Tangent"
        dress.RadiusIn = base.ToolController.Tool.Diameter.Value / 2 + 4
        dress.LeadOut = False
    dress.Label = label
    return dress


def operations_and_post(job):
    postables = []
    rows = []
    previous = None
    for op in job.Operations.Group:
        base = op.Base if hasattr(op, "LeadIn") else op
        tc = base.ToolController
        if len(op.Path.Commands) < 3 or "Invalid" in op.State:
            raise ValueError(f"{op.Label} has no usable path")
        if previous != tc:
            postables.append(tc)
            previous = tc
        postables.append(op)
        rows.append(
            {
                "operation": op.Label,
                "tool_number": tc.ToolNumber,
                "diameter_mm": tc.Tool.Diameter.Value,
                "commands": len(op.Path.Commands),
            }
        )
    post = linuxcnc_legacy_post
    if job.PostProcessor == "bracket_linuxcnc_wear":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import bracket_linuxcnc_wear_post as post
    text = normalize_comments(post.export(postables, "-", job.PostProcessorArgs))
    validate_linuxcnc_comments(text)
    return rows, text


def finish_slot(doc, job, before):
    """Finish the slot on authored cutter-center chains in the cleared channel."""
    import Part
    from Path.Op import Engrave
    from Path.Tool import Controller
    from Path.Tool.toolbit import ToolBit

    slot = doc.getObject("Op05_Slot")
    mill = slot.ToolController
    bit = ToolBit.from_shape_id(
        "endmill.fcstd", label="1/8 IN FLAT REST MILL"
    ).attach_to_doc(doc)
    bit.Diameter = 3.175
    bit.CuttingEdgeHeight = 8
    bit.Length = 44
    tc = Controller.Create("TC_T8", tool=bit, toolNumber=8)
    tc.Label = "TC T8 1/8 IN FLAT REST MILL"
    tc.SpindleSpeed = 12000
    tc.HorizFeed = "1828.8 mm/min"
    tc.VertFeed = "400 mm/min"
    job.Proxy.addToolController(tc)

    model = doc.getObject("Model")
    floors = [
        f.BoundBox
        for f in model.Shape.Faces
        if abs(f.BoundBox.ZMin - 14) < 1e-5
        and f.BoundBox.ZLength < 1e-5
        and f.BoundBox.XLength > 20
    ]
    if len(floors) != 1:
        raise ValueError("Expected one open-slot floor")
    floor = floors[0]
    left, south, north = floor.XMin, floor.YMin, floor.YMax
    mid = (south + north) / 2
    # The hole interrupts the floor; use the outer boundary of its rectangular slot.
    if abs(left - 95.0) > 1e-5:
        raise ValueError("Unexpected slot root on original STEP")
    for name, sign in [("Op05_Slot", -1), ("Op06_Slot", 1)]:
        rough = doc.getObject(name)
        skim = doc.copyObject(rough, False)
        skim.Label = "OPEN SLOT FLOOR FINISH " + ("SOUTH" if sign < 0 else "NORTH")
        job.Proxy.addOperation(skim, before)
        y = mid + sign * ((north - south) / 2 - mill.Tool.Diameter.Value / 2 - 0.2)
        for op in (rough, skim):
            op.CustomPoint1 = App.Vector(126, y, 14)
            op.CustomPoint2 = App.Vector(
                left + mill.Tool.Diameter.Value / 2 + 0.2, y, 14
            )
        rough.Label = "OPEN SLOT ROUGH " + ("SOUTH" if sign < 0 else "NORTH")
        rough.setExpression("FinalDepth", None)
        rough.FinalDepth = 14.15
        skim.setExpression("StartDepth", None)
        skim.StartDepth = 14.15

    def trace(label, controller, points, first_z, step):
        vectors = [App.Vector(x, y, 14) for x, y in points]
        base = doc.addObject("Part::Feature", "SlotGuide")
        base.Label = label + " CENTERLINE"
        base.Shape = Part.makePolygon(vectors)
        op = Engrave.Create("SlotCenterTrace", parentJob=job)
        op.Label = label
        op.Base = [(base, [f"Edge{i + 1}" for i in range(len(vectors) - 1)])]
        op.ToolController = controller
        op.CoolantMode = "Flood"
        for key, value in (
            ("StartDepth", first_z),
            ("FinalDepth", 14),
            ("StepDown", step),
            ("SafeHeight", 22),
            ("ClearanceHeight", 50),
        ):
            op.setExpression(key, None)
            setattr(op, key, value)
        group = list(job.Operations.Group)
        group.remove(op)
        group.insert(group.index(before), op)
        job.Operations.Group = group
        return op

    radius = mill.Tool.Diameter.Value / 2
    hi, lo, root = north - radius, south + radius, left + radius
    wall = trace(
        "OPEN SLOT WALL BASE",
        mill,
        [(131, hi), (root, hi), (root, lo), (131, lo)],
        20,
        6,
    )
    wall_leads = dress_operation(
        doc, job, wall, "SlotWallLeads", "OPEN SLOT WALL FINISH WEAR D3", outside=True
    )
    wall_leads.RadiusIn = wall_leads.RadiusOut = 4
    wall_leads.AngleIn = wall_leads.AngleOut = 60
    wall_leads.ExtendIn = wall_leads.ExtendOut = 4

    for allowance, label, step in [(0.25, "ROUGH", 2), (0.0, "FINISH", 6)]:
        offset = tc.Tool.Diameter.Value / 2 + allowance
        hi, lo, root = north - offset, south + offset, left + offset
        points = [
            (104, mid),
            (102, hi),
            (root, hi),
            (root, lo),
            (102, lo),
            (104.1, mid),
        ]
        # Two distinct endpoints keep the wire open and the return inside cleared stock.
        if label == "FINISH":
            points = [
                (104, hi - 2),
                (104, hi),
                (root, hi),
                (root, lo),
                (104.1, lo),
                (104.1, lo + 2),
            ]
            label = "FINISH WEAR D8"
        path = trace("OPEN SLOT ROOT CORNER REST " + label, tc, points, 20, step)
        path.recompute()
        # Engrave sorts open wires geometrically. Orient both passes from the
        # north wall toward the slot root, as on the posted Mastercam operation.
        lateral = [
            cmd.Parameters
            for cmd in path.Path.Commands
            if cmd.Name in ("G1", "G01")
            and "X" in cmd.Parameters
            and "Y" in cmd.Parameters
        ]
        if next((p["Y"] for p in lateral if abs(p["Y"] - mid) > 1), mid) < mid:
            path.Reverse = not path.Reverse


def finish_operations(doc, job, profile):
    """Derive finish operations from their native bases on this bracket."""
    pocket = doc.getObject("Op04_Pocket")
    slot = doc.getObject("Op05_Slot")
    chamfer = doc.getObject("Op08_Deburr")

    def duplicate(base, label, before):
        op = doc.copyObject(base, False)
        op.Label = label
        job.Proxy.addOperation(op, before)
        return op

    def depth(op, name, value):
        op.setExpression(name, None)
        setattr(op, name, value)

    # Pointed T7. The 90-degree tool's tip depths below the faced top are
    # .1385 and .1080 inch for .010 inch radial breaks on F and #9 drills.
    for base_name, label, tip_depth in [
        ("Op02_Drilling", "THROUGH HOLE COUNTERSINK 0.010 IN", 0.1385),
        ("Op03_Drilling", "BLIND HOLE COUNTERSINK 0.010 IN", 0.1080),
    ]:
        countersink = duplicate(doc.getObject(base_name), label, pocket)
        countersink.ToolController = chamfer.ToolController
        countersink.PeckEnabled = False
        countersink.DwellEnabled = False
        countersink.ExtraOffset = "None"
        depth(countersink, "FinalDepth", 20 - 25.4 * tip_depth)

    pocket_finish = duplicate(pocket, "POCKET FLOOR FINISH", slot)
    pocket.Label = "POCKET HELIX ROUGH"
    pocket.ExtraOffset = 0.2
    depth(pocket, "FinalDepth", 12.15)
    pocket_finish.ExtraOffset = 0.2
    depth(pocket_finish, "StartDepth", 12.35)
    depth(pocket_finish, "FinalDepth", 12)
    depth(pocket_finish, "StepDown", 0.35)
    pocket_wall = duplicate(profile, "POCKET WALL FINISH BASE", slot)
    pocket_wall.Base = pocket.Base
    pocket_wall.ToolController = pocket.ToolController
    pocket_wall.Side = "Inside"
    pocket_wall.Direction = "CCW"
    pocket_wall.StartPoint = App.Vector(60, 51.825, 12)
    depth(pocket_wall, "StartDepth", 20)
    depth(pocket_wall, "FinalDepth", 12)
    depth(pocket_wall, "StepDown", 8)
    wall_lead = dress_operation(
        doc, job, pocket_wall, "PocketWallLeads", "POCKET WALL FINISH", outside=True
    )
    wall_lead.RadiusIn = wall_lead.RadiusOut = 2
    wall_lead.ExtendIn = wall_lead.ExtendOut = 2
    finish_slot(doc, job, profile)
    model = doc.getObject("Model")
    edges = [
        (n, e.BoundBox)
        for n, e in enumerate(model.Shape.Edges, 1)
        if abs(e.BoundBox.XMin - 120) < 1e-5
        and abs(e.BoundBox.XMax - 120) < 1e-5
        and abs(e.BoundBox.ZMin - 20) < 1e-5
        and abs(e.BoundBox.ZMax - 20) < 1e-5
        and e.BoundBox.YLength > 1
    ]
    if len(edges) != 2:
        raise ValueError("Expected two original top edges on the open side")
    for (number, _), side in zip(
        sorted(edges, key=lambda item: item[1].YMin), ("LOWER", "UPPER")
    ):
        edge_break = duplicate(chamfer, f"FOURTH SIDE {side} EDGE BASE", None)
        edge_break.Base = [(model, [f"Edge{number}"])]
        edge_break.Width = 0.254
        edge_break.ExtraDepth = 1
        depth(edge_break, "StepDown", 3)
        lead = dress_operation(
            doc,
            job,
            edge_break,
            f"FourthSide{side.title()}Leads",
            f"FOURTH SIDE {side} EDGE BREAK 0.010 IN",
            outside=True,
        )
        lead.RadiusIn = lead.RadiusOut = 4
        lead.ExtendIn = lead.ExtendOut = 4
    profile_finish = duplicate(profile, "OUTSIDE WALL FINISH BASE", chamfer)
    profile.OffsetExtra = 0.2
    depth(profile_finish, "StepDown", 20)
    dress_operation(
        doc,
        job,
        profile_finish,
        "OutsideFinishLeads",
        "OUTSIDE PROFILE WALL FINISH",
        outside=True,
    )


def add_threads(doc, job):
    """Use the same physical TM-180-12 tool and nominal swept diameter as the reference posts."""
    from Path.Op import ThreadMilling
    from Path.Tool import Controller
    from Path.Tool.toolbit import ToolBit

    bit = ToolBit.from_shape_id(
        "thread-mill.fcstd", label="MICRO 100 TM-180-12"
    ).attach_to_doc(doc)
    bit.Diameter = 4.572
    bit.Crest = 0.0381  # Axial width of the OD cylinder in the manufacturer's STEP.
    bit.cuttingAngle = 60
    bit.NeckDiameter = 2.286
    bit.NeckLength = 19.05
    bit.ShankDiameter = 6.35
    bit.Length = 63.5
    bit.Flutes = 4
    tc = Controller.Create("TC_T6", tool=bit, toolNumber=6)
    tc.Label = "TC T6 MICRO 100 TM-180-12"
    tc.SpindleSpeed = 8000
    tc.SpindleDir = "Forward"
    tc.HorizFeed = "400 mm/min"
    tc.VertFeed = "200 mm/min"
    job.Proxy.addToolController(tc)
    op = ThreadMilling.Create("M6ThreadMilling", parentJob=job)
    op.Label = "THREAD MILL TWO M6X1"
    op.ToolController = tc
    op.Base = doc.getObject("Op03_Drilling").Base
    op.ThreadType = "CustomInternal"
    op.ThreadOrientation = "RightHand"
    op.Direction = "Climb"
    op.CoolantMode = "Flood"
    op.Pitch = 1
    op.TPI = 0
    op.Passes = 2
    op.LeadInOut = True
    op.MinorDiameter = 4.9784
    op.addProperty(
        "App::PropertyLength",
        "NominalSweep",
        "Benchmark",
        "Requested physical major diameter swept by the measured cutter",
    )
    op.NominalSweep = 6
    # FreeCAD 26.3 adds the theoretical V tip and subtracts crest truncation.
    # Invert that native radius law to request a 6 mm physical sweep.
    # Keep the measured tool dimensions and nominal thread visible in the document.
    op.setExpression(
        "MajorDiameter",
        f"(NominalSweep + 0.2 * MinorDiameter + sqrt(3) * {bit.Name}.Crest) / 1.2",
    )
    for key, value in (
        ("StartDepth", 20),
        ("FinalDepth", 10),
        ("SafeHeight", 22),
        ("ClearanceHeight", 50),
    ):
        op.setExpression(key, None)
        setattr(op, key, value)
    return op


def main():
    out = Path(os.environ["BENCH_FC_OUTPUT"])
    out.mkdir(parents=True, exist_ok=True)
    import Path.Preferences as preferences

    preferences.addAddonPostPath(str(Path(__file__).resolve().parent))
    doc = App.openDocument(os.environ["BENCH_FC_SOURCE"])
    job = doc.getObject("Job")
    profile = doc.getObject("Op07_Profile")
    profile.RampMethod = "None"
    profile.UseStartPoint = True
    profile.StartPoint = App.Vector(60, 84.7625, 20)
    profile.RetractThreshold = 0
    profile.Label = "07 OUTLINE"
    finish = os.environ.get("BENCH_FC_FINISH") == "1"
    if finish:
        job.PostProcessor = "bracket_linuxcnc_wear"
        doc.getObject("Op02_Drilling").Label = "DRILL 4X LETTER F THRU"
        doc.getObject("Op03_Drilling").Label = "DRILL 2X NUMBER 9 BLIND"
        finish_operations(doc, job, profile)
    for name, feature, label in [
        ("Op01_MillFace", "FaceLead", "01 FACE FROM AIR"),
        (
            "Op07_Profile",
            "OutsideProfileLeads",
            "07 OUTSIDE PROFILE WITH TANGENT LEADS",
        ),
        ("Op08_Deburr", "ChamferLead", "08 CHAMFER FROM AIR"),
    ]:
        dress_operation(
            doc,
            job,
            doc.getObject(name),
            feature,
            label,
            outside=name == "Op07_Profile",
        )
    threaded = os.environ.get("BENCH_FC_THREADED") == "1"
    if threaded:
        add_threads(doc, job)
    doc.recompute()
    rows, text = operations_and_post(job)
    assert len(rows) == (20 if finish else 8) + int(threaded)
    native = out / "program.FCStd"
    doc.saveAs(str(native))
    App.closeDocument(doc.Name)
    doc = App.openDocument(str(native))
    doc.recompute(None, True)
    reopened, second = operations_and_post(doc.getObject("Job"))

    # The legacy post inserts a local timestamp on its third header line.
    def motion(text):
        return [
            re.sub(r"(?<=[A-Z])-0\.0000\b", "0.0000", line.strip())
            for line in text.splitlines()
            if line.strip() and not line.lstrip().startswith("(")
        ]

    if reopened != rows or motion(second) != motion(text):
        raise ValueError("Reopened job differs from the generated program")
    nc = out / "program.ngc"
    nc.write_bytes(second.encode("utf-8"))
    receipt = {
        "operations": rows,
        "reopened_motion_identical": True,
        "nc_sha256": hashlib.sha256(nc.read_bytes()).hexdigest(),
        "version": App.Version()[:3],
    }
    (out / "native-verification.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    App.closeDocument(doc.Name)
    print("Reopened and reposted FreeCAD job", flush=True)


main()
