# FreeCAD 26.3 and LinuxCNC cutter-compensation wear notes

The finishing jobs use FreeCAD CAM cutter-center paths, a benchmark LinuxCNC wear post and the original STEP. The native projects can be opened and edited directly. Both use a helical entry into the closed pocket, a separate floor skim and wall finish, and an entry from air for the open slot. The six countersinks precede the slot. The two .010″ fourth-side breaks stop at its mouth. [Finishing project](../results/demo_bracket/profile_leads_inch/freecad-finishing/program.FCStd) · [Threaded project](../results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/program.FCStd)

## Runs and harnesses

The original-tooling FreeCADCmd 26.3.0 run (revision 20261018) used eight native operations, including two slot passes starting outside the blank. MillBill measured **99.57%** within ±0.1 mm, **0.286 / 0.006 cm³** excess/gouge and a **3.32 min** estimated cycle. At both grid spacings, zero of 13 milling axial descents and zero of 19 below-top rapids engaged remaining stock. The earlier paths had three axial contacts. Repeating generation reproduced the NC apart from the post timestamp. [Original score](../results/demo_bracket/entry_baseline/freecad_score.json) · [Entry replay](../results/demo_bracket/entry_baseline/freecad_entry_replay.json) · [Regeneration notes](../results/demo_bracket/entry_baseline/README.md)

| Harness | What to use it for |
|---|---|
| [Original FreeCAD air-entry runner](../harnesses/run_freecad_air_entry.py) | Generate and post the eight-operation original-tooling baseline. |
| [Standard-inch FreeCAD runner](../harnesses/freecad_inch_profile_leads.py) | Generate the four matched-lead variants, reopen each project and check its posted paths. |
| [LinuxCNC wear post](../harnesses/bracket_linuxcnc_wear_post.py) and [interpreter check](../harnesses/check_linuxcnc_bracket_wear.py) | Emit D3/D8 wear and exercise each register independently in the LinuxCNC interpreter. |
| [Outside-profile checker](../harnesses/check_inch_profile_leads.py) | Compare a candidate post with the corresponding Mastercam reference on every outside-profile lap. |
| [Remaining-stock replay](../harnesses/check_demo_bracket_entries.py) | Check feed descents and rapids against material present at each move at 0.10 or 0.05 mm XY spacing. |

The original-tooling archive contains the NC, its score and entry replay. The [first inch FreeCAD project](../results/demo_bracket/standard_inch/freecad-air-entry/program.FCStd) and the [four matched-lead projects](../results/demo_bracket/profile_leads_inch/README.md#posted-results) are later jobs. Each matched-lead folder includes its own FCStd, LinuxCNC post, tool map and verification.

## Where the post adds wear compensation

The native path already contains the nominal cutter radius. The benchmark post engages G41 D3 outside the blank for the slot walls and G41 D8 in the cleared slot for the root finish. In the LinuxCNC tool table used here, both entries are signed **diameter wear**, initially zero. The stock LinuxCNC post emits the cutter centerlines. To repost the finishing job from FreeCAD, place the benchmark post on the CAM postprocessor search path, select `bracket_linuxcnc_wear`, and use `--no-show-editor --inches`. [Wear post source](../harnesses/bracket_linuxcnc_wear_post.py) · [Reproduction commands](../results/demo_bracket/profile_leads_inch/README.md#reproduce)

LinuxCNC’s standalone interpreter ran each finishing post five times. At zero and with each register independently changed by ±.002″ diameter wear, the affected pair of wall passes moved .001″ radially in opposite directions. The other register’s walls stayed in place. The D3 slot leads are 60° tangent arcs. The 90° arcs are on the outside profile. [Finishing interpreter measurements](../results/demo_bracket/profile_leads_inch/freecad-finishing/linuxcnc-wear.json) · [Threaded interpreter measurements](../results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/linuxcnc-wear.json)

## Standard-inch posted results

The four FreeCAD programs contributed 18 of the 36 matched outside-profile laps across FreeCAD and CamCraft. Each FreeCAD lap matched its earlier Mastercam reference within .0001″ per checked coordinate or arc-center offset. [Profile comparison and references](../results/demo_bracket/profile_leads_inch/README.md#outside-profile-leads)

| FreeCAD program | Operations | Within ±0.1 mm | Estimated cycle | Posted evidence |
|---|---:|---:|---:|---|
| Air-entry | 8 | 99.56% | 3.29 min | [LinuxCNC post](../results/demo_bracket/profile_leads_inch/freecad-air-entry/program.ngc) · [Score](../results/demo_bracket/profile_leads_inch/freecad-air-entry/score.json) |
| Air-entry with both M6×1 threads | 9 | 99.56% | 3.83 min | [LinuxCNC post](../results/demo_bracket/profile_leads_inch/freecad-air-entry-threaded/program.ngc) · [Score](../results/demo_bracket/profile_leads_inch/freecad-air-entry-threaded/score.json) |
| Finishing | 20 | 99.48% | 4.87 min | [LinuxCNC post](../results/demo_bracket/profile_leads_inch/freecad-finishing/program.ngc) · [Score](../results/demo_bracket/profile_leads_inch/freecad-finishing/score.json) |
| Finishing with both M6×1 threads | 21 | 99.48% | 5.41 min | [LinuxCNC post](../results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/program.ngc) · [Score](../results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/score.json) |

In the threaded post, both bores have ten ascending final-radius turns, mean pitch 0.999998 mm and a 5.99948 mm nominal swept major diameter. The cycle estimate includes thread motion. The standard surface score omits its sweep. [Per-bore measurements](../results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/thread-motion.json)
