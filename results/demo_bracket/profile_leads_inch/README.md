# Inch tooling with matched outside-profile leads

The threaded CamCraft finishing project below supplied the December 3 shop plan. It contains the pocket and slot finishes, D3 wall wear, D8 corner rest, fourth-side edge breaks and both M6 threads. [Guided run gallery and NC](camcraft-shop-finish-threaded/README.md) · [18-step Mastercam route and tool crib](../../../docs/camcraft-process-plan.md)

![Native CamCraft stock and toolpaths from the 16-operation guided project](camcraft-shop-finish-threaded/guided-toolpaths.png)

## Posted results

The later [December 3 Mastercam shop result](../mastercam_shop_2026-12-03/README.md) records the corrected G20 repost and native chain checks. The [lab replay](../mastercam_shop_2026-12-03/lab-replay/README.md) scored that NC at 99.40% / 4.99 min.

| Run | Ops | In tolerance | Excess / raw gouge (cm³) | Est. min | Evidence |
|---|---:|---:|---:|---:|---|
| CamCraft · air-entry | 7 | 99.57% | 0.326 / 0.003 | 4.38 | [NC](camcraft-air-entry/program.nc) · [Score](camcraft-air-entry/score.json) · [Project](camcraft-air-entry/program.camproj.gz) · [Laps](camcraft-air-entry/profile-comparison.json) |
| FreeCAD · air-entry | 8 | 99.56% | 0.338 / 0.007 | 3.29 | [NC](freecad-air-entry/program.ngc) · [Score](freecad-air-entry/score.json) · [Project](freecad-air-entry/program.FCStd) · [Laps](freecad-air-entry/profile-comparison.json) |
| Mastercam · air-entry | 7 | 99.56% | 0.338 / 0.004 | 3.12 | [NC](../standard_inch/mastercam-air-entry/program.nc) · [Score](../standard_inch/mastercam-air-entry/score.json) |
| CamCraft · air-entry · threads | 8 | 99.57% | 0.326 / 0.003 | 10.60 | [NC](camcraft-air-entry-threaded/program.nc) · [Score](camcraft-air-entry-threaded/score.json) · [Project](camcraft-air-entry-threaded/program.camproj.gz) · [Laps](camcraft-air-entry-threaded/profile-comparison.json) · [Bores](camcraft-air-entry-threaded/thread-motion.json) |
| FreeCAD · air-entry · threads | 9 | 99.56% | 0.338 / 0.007 | 3.83 | [NC](freecad-air-entry-threaded/program.ngc) · [Score](freecad-air-entry-threaded/score.json) · [Project](freecad-air-entry-threaded/program.FCStd) · [Laps](freecad-air-entry-threaded/profile-comparison.json) · [Bores](freecad-air-entry-threaded/thread-motion.json) |
| Mastercam · air-entry · threads | 8 | 99.56% | 0.338 / 0.004 | 3.61 | [NC](../standard_inch/mastercam-air-entry-threaded/program.nc) · [Score](../standard_inch/mastercam-air-entry-threaded/score.json) · [Bores](../standard_inch/mastercam-air-entry-threaded/thread-motion.json) |
| CamCraft · finishing | 15 | 99.47% | 0.299 / 0.013 | 8.02 | [NC](camcraft-shop-finish/program.nc) · [Score](camcraft-shop-finish/score.json) · [Project](camcraft-shop-finish/program.camproj.gz) · [Laps](camcraft-shop-finish/profile-comparison.json) · [Wear](camcraft-shop-finish/slot-comp.json) |
| FreeCAD · finishing | 20 | 99.48% | 0.299 / 0.015 | 4.87 | [NC](freecad-finishing/program.ngc) · [Score](freecad-finishing/score.json) · [Project](freecad-finishing/program.FCStd) · [Laps](freecad-finishing/profile-comparison.json) · [Wear](freecad-finishing/slot-comp.json) |
| Mastercam · finishing | 17 | 99.48% | 0.299 / 0.012 | 4.04 | [NC](../standard_inch/mastercam-shop-finish/program.nc) · [Score](../standard_inch/mastercam-shop-finish/score.json) · [Wear](../standard_inch/mastercam-shop-finish/slot-comp.json) |
| CamCraft · finishing · threads | 16 | 99.47% | 0.299 / 0.013 | 14.25 | [NC](camcraft-shop-finish-threaded/program.nc) · [Score](camcraft-shop-finish-threaded/score.json) · [Project](camcraft-shop-finish-threaded/program.camproj.gz) · [Laps](camcraft-shop-finish-threaded/profile-comparison.json) · [Bores](camcraft-shop-finish-threaded/thread-motion.json) · [Wear](camcraft-shop-finish-threaded/slot-comp.json) |
| FreeCAD · finishing · threads | 21 | 99.48% | 0.299 / 0.015 | 5.41 | [NC](freecad-finishing-threaded/program.ngc) · [Score](freecad-finishing-threaded/score.json) · [Project](freecad-finishing-threaded/program.FCStd) · [Laps](freecad-finishing-threaded/profile-comparison.json) · [Bores](freecad-finishing-threaded/thread-motion.json) · [Wear](freecad-finishing-threaded/slot-comp.json) |
| Mastercam · finishing · threads | 18 | 99.40% | 0.299 / 0.022 | 4.54 | [NC](../standard_inch/mastercam-shop-finish-threaded/program.nc) · [Score](../standard_inch/mastercam-shop-finish-threaded/score.json) · [Bores](../standard_inch/mastercam-shop-finish-threaded/thread-motion.json) · [Wear](../standard_inch/mastercam-shop-finish-threaded/slot-comp.json) |

All scores use the original STEP, the same blank and 600,000 area-weighted samples at ±0.1 mm. Raw gouge includes the added edge breaks. The standard geometry score excludes the thread-mill sweep. MillBill estimates elapsed time from each complete post, including tool changes. The eight new programs passed 16 ordered stock-entry replays at 0.10 and 0.05 mm XY spacing with zero endmill plunges and zero rapids into remaining stock. The finish replays also record five intended T7 contacts per CamCraft program and six per FreeCAD program. Each run folder includes both replay receipts, setup and native project. [Run manifest and checksums](summary.json)

[Earlier comparison image · plan views of the three unthreaded air-entry programs](posted-toolpaths.png)

## How the finishing operations compare

| Feature | CamCraft fork | FreeCAD 26.3 | Mastercam 2027 reference |
|---|---|---|---|
| Outside | Four rough laps and separate full-depth wall finish | Same | Same |
| Closed pocket | Helical entry, separate floor/wall finishing | Helical roughing, separate floor skim and tangent-entry wall finish | Offset pocket with helical entry and separate finishing |
| Open slot | Rough, finish floor, finish both walls with D3 | Rough from air, skim floor, finish both walls with D3 | Rough from air, finish floor and both walls with D3 |
| Square slot roots | 1/8″ rest roughing and D8 finishing | 1/8″ rest roughing at three depths and full-depth D8 finishing | 1/8″ rest roughing at three depths and full-depth D8 finishing |
| Hole mouths | Five interpolated chamfer entries | Six countersinks after drilling and before opening the slot | Six countersinks after drilling and before opening the slot |
| Top edges | Three modeled chamfers and fourth-side .010″ breaks | Open three-edge chamfer and two separate .010″ fourth-side breaks with tangent leads | Open three-edge chamfer and two separate .010″ fourth-side breaks with tangent leads |
| M6×1 variants | Both bores, ten ascending final-radius turns each | Both bores, ten ascending final-radius turns each | Both bores, ten ascending final-radius turns each |

The closed pocket has vertical walls and R5 mm plan-view corners. The open slot has square internal roots in the STEP. Rest machining reduces the stock left there to the radius reachable with a 1/8″ end mill. The lower bore rim interrupted by the slot remains unfinished. [Bracket specification](../../../parts/demo_bracket/spec.json) · [Lower-rim clearance trial](../standard_inch/camcraft-eighth-inch-rim-fit.json)

![Cutter centers on both slot walls and the square-root finish at the final depth](slot-finish-detail.png)

The FreeCAD and Mastercam D3 paths enter the open slot on 60° tangent arcs. CamCraft uses a straight lead in air. On the same original bracket, the fork refused wear compensation on the selected open three-sided chain. The published CamCraft finish uses a closed guide extended beyond the blank to keep D3 adjustable. [Native trial result](camcraft-open-slot-wear-trial.json)

**Slot wear at the control.** The FreeCAD finishing jobs use native cutter-center operations and the supplied LinuxCNC wear post. It engages G41 D3 outside the blank and G41 D8 inside the cleared slot. **D3 and D8 must contain signed diameter wear starting at zero.** The programmed paths already include the nominal tool radii. Entering the .250″ and .125″ cutter diameters in those compensation entries would offset the path a second time. The unmodified LinuxCNC post emits the native centerlines. We ran the two published finishing posts through LinuxCNC’s standalone interpreter with each register separately at zero and ±.002″ diameter wear. Each .002″ change moved its own two wall cuts by .001″ radially in opposite directions and left the other register’s cuts in place. [FreeCAD post](../../../harnesses/bracket_linuxcnc_wear_post.py) · [Interpreter output measurements](freecad-finishing/linuxcnc-wear.json) · [LinuxCNC cutter compensation](https://linuxcnc.org/docs/stable/html/gcode/g-code.html#gcode:g41-g42)

**Threads.** All four regenerated threaded programs posted ten final-radius turns per bore with a measured mean pitch of 0.999998 mm and nominal swept diameter of 5.99948 mm. For FreeCAD we measured the .0381 mm crest flat from the two OD-cylinder faces of the manufacturer’s cutter STEP (SHA-256 0a39d62859f15f0b42669f81a5dae88aa6380d5b83f9e07aafdf0512091bdc78). Entering a 6 mm major diameter directly in the native thread operation produced an oversize sweep. The saved job exposes a 6 mm nominal sweep and calculates the custom operation diameter using FreeCAD’s crest correction. The air-entry and finishing posts both pass the independent pitch, diameter and entry checks. Mastercam additionally posts thread wear on D6. Physical thread fit still requires a gauge. [FreeCAD thread motion](freecad-finishing-threaded/thread-motion.json) · [CamCraft thread motion](camcraft-shop-finish-threaded/thread-motion.json) · [Micro 100 TM-180-12 and simulation STEP](https://www.micro100.com/products/tool-details-tm-180-12)

## Outside-profile leads

The 3/8″ end mill starts in air, takes a .3937″ straight lead, then rolls onto the north wall with a 90° G3 arc of nominal radius .19685″. It cuts clockwise and leaves on a second G3 arc and straight extension. All eight regenerated CamCraft and FreeCAD programs match the corresponding Mastercam post on every outside-profile cutting lap. The maximum difference in a posted coordinate or I/J offset was .0001″. The earlier ramps remain available in the [first inch runs](../standard_inch/README.md).

![North-wall entry and exit in the three air-entry posts](profile-detail.png)

The plots show the cutter center. The entry and exit share one tangent point on the wall pass and occur a full lap apart. Air-entry programs cut at Z .5906″, .3937″, .1969″ and 0. The finishing programs leave .2 mm radially on those four roughing passes and take a fifth lap to size at Z0. The outside profile uses computer compensation in all three systems.

## Reproduce

Start with the corresponding project in the first inch runs. The four packaged CamCraft projects reopened in fork `34c077d19`, passed its native gate and reproduced the published Haas NC byte for byte.

~~~bash
base=results/demo_bracket/standard_inch
python harnesses/run_camcraft_inch_profile_leads.py --cli /path/to/camcraft-cli \
  --source "$base/camcraft-shop-finish-threaded/program.camproj.gz" --out out/camcraft-finish
~~~

For FreeCAD, open the published FCStd directly. To repost a finishing job from the UI, put `bracket_linuxcnc_wear_post.py` in a configured CAM postprocessor search directory before opening the file. Select `bracket_linuxcnc_wear` and use `--no-show-editor --inches`. To regenerate from the earlier project, run the following from the repository root. Set either flag to 0 to omit that operation family. The script saves, reopens, recomputes and checks the posted motion.

~~~bash
export BENCH_FC_SOURCE="$PWD/results/demo_bracket/standard_inch/freecad-air-entry/program.FCStd"
export BENCH_FC_OUTPUT="$PWD/out/freecad-finish"
export BENCH_MILLBILL_SRC=/path/to/millbill/src
export BENCH_FC_FINISH=1 BENCH_FC_THREADED=1
FreeCADCmd "$PWD/harnesses/freecad_inch_profile_leads.py"
~~~

Compare any candidate with the matching Mastercam post and rescore it with its own setup. The profile checker compares depth, the direction and endpoints of every line and arc, and I/J offsets. It coalesces collinear STEP edges. Both earlier ramp-entry programs fail the comparison. The LinuxCNC test uses temporary interpreter files and tests the two wear registers independently.

~~~bash
run=results/demo_bracket/profile_leads_inch/freecad-finishing-threaded
python harnesses/check_inch_profile_leads.py \
  results/demo_bracket/standard_inch/mastercam-shop-finish-threaded/program.nc "$run/program.ngc"
python harnesses/check_linuxcnc_bracket_wear.py "$run/program.ngc" --rs274 /path/to/rs274
python harnesses/check_inch_threads.py "$run/program.ngc" --setup "$run/setup.json"
~~~

[MillBill score and entry-replay commands](../standard_inch/README.md#reproduce)
