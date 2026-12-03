# Standard inch tooling · demo bracket

[Updated inch runs with Mastercam’s tangent profile leads, FreeCAD finishing and both M6 threads](../profile_leads_inch/README.md)

Nine G20 programs use the original 120 × 80 × 20 mm bracket and the original blank. The CAM systems regenerated the toolpaths for inch-size cutters. Four programs also cut both M6×1 threads. All nine drill the holes before opening the slot.

![Posted air-entry cutter centerlines in inches for CamCraft, FreeCAD and Mastercam](posted-toolpaths.png)

The plan views share axes. Lines show feed moves from the posted NC projected onto XY. The circles mark drill locations. The gray background is the STEP model.

## Air-entry runs

| Workflow | Ops | In tolerance | Excess / gouge (cm³) | Est. time | Files |
|---|---:|---:|---:|---:|---|
| CamCraft | 7 | 99.57% | 0.326 / 0.003 | 4.53 min | [NC](camcraft-air-entry/program.nc) · [Score](camcraft-air-entry/score.json) · [Setup](camcraft-air-entry/setup.json) · [Project](camcraft-air-entry/program.camproj.gz) |
| FreeCAD | 8 | 99.56% | 0.338 / 0.007 | 3.32 min | [NC](freecad-air-entry/program.ngc) · [Score](freecad-air-entry/score.json) · [Setup](freecad-air-entry/setup.json) · [Project](freecad-air-entry/program.FCStd) |
| Mastercam | 7 | 99.56% | 0.338 / 0.004 | 3.12 min | [NC](mastercam-air-entry/program.nc) · [Score](mastercam-air-entry/score.json) · [Setup](mastercam-air-entry/setup.json) |
| CamCraft · threaded | 8 | 99.57% | 0.326 / 0.003 | 10.76 min | [NC](camcraft-air-entry-threaded/program.nc) · [Score](camcraft-air-entry-threaded/score.json) · [Setup](camcraft-air-entry-threaded/setup.json) · [Project](camcraft-air-entry-threaded/program.camproj.gz) · [Both bores](camcraft-air-entry-threaded/thread-motion.json) |
| Mastercam · threaded | 8 | 99.56% | 0.338 / 0.004 | 3.61 min | [NC](mastercam-air-entry-threaded/program.nc) · [Score](mastercam-air-entry-threaded/score.json) · [Setup](mastercam-air-entry-threaded/setup.json) · [Both bores](mastercam-air-entry-threaded/thread-motion.json) |

## Shop-finish runs

| Workflow | Ops | In tolerance | Excess / gouge (cm³) | Est. time | Files |
|---|---:|---:|---:|---:|---|
| CamCraft | 15 | 99.47% | 0.299 / 0.013 | 8.32 min | [NC](camcraft-shop-finish/program.nc) · [Score](camcraft-shop-finish/score.json) · [Setup](camcraft-shop-finish/setup.json) · [Project](camcraft-shop-finish/program.camproj.gz) · [D3/D8](camcraft-shop-finish/slot-comp.json) |
| Mastercam | 17 | 99.48% | 0.299 / 0.012 | 4.04 min | [NC](mastercam-shop-finish/program.nc) · [Score](mastercam-shop-finish/score.json) · [Setup](mastercam-shop-finish/setup.json) · [D3/D8](mastercam-shop-finish/slot-comp.json) |
| CamCraft · threaded | 16 | 99.47% | 0.299 / 0.013 | 14.55 min | [NC](camcraft-shop-finish-threaded/program.nc) · [Score](camcraft-shop-finish-threaded/score.json) · [Setup](camcraft-shop-finish-threaded/setup.json) · [Project](camcraft-shop-finish-threaded/program.camproj.gz) · [Both bores](camcraft-shop-finish-threaded/thread-motion.json) · [D3/D8](camcraft-shop-finish-threaded/slot-comp.json) |
| Mastercam · threaded | 18 | 99.40% | 0.299 / 0.022 | 4.54 min | [NC](mastercam-shop-finish-threaded/program.nc) · [Score](mastercam-shop-finish-threaded/score.json) · [Setup](mastercam-shop-finish-threaded/setup.json) · [Both bores](mastercam-shop-finish-threaded/thread-motion.json) · [D3/D8](mastercam-shop-finish-threaded/slot-comp.json) |

## Cutting tools

| Tool | Inch size | Application |
|---|---:|---|
| T1 | 2″ | Face mill |
| T2 | 3/8″ | Flat end mill for profile and, in Mastercam, pocketing |
| T3 | 1/4″ | Flat end mill for the slot and pocket operations that call for it |
| T4 | Letter F, .2570″ | Four through holes. The cutter is .0722 mm smaller in diameter than the modeled 6.6 mm bores. |
| T5 | No. 9, .1960″ | Two blind holes. The tap drill is .0216 mm smaller than the modeled 5 mm bores. |
| T6 | .1800″ cutting diameter | Single-form thread mill, Micro 100 TM-180-12. The programmed pitch remains 1 mm. |
| T7 | 3/8″, 90° included | Chamfer mill. The Mastercam definition retains its .100″ tip flat. CamCraft and FreeCAD use a pointed tip. |
| T8 | 1/8″ | Flat rest mill in the shop-finish programs |

The letter G drill in the first CamCraft trial crossed the modeled through-hole wall. The letter F passed the native gate. The comparison retains the resulting hole-size difference. T6 has a .090″ neck, .750″ reach and .250″ shank. The CamCraft definition represents the neck and wider shank as consecutive collision bodies. Tool sizes describe the programmed benchmark setup. [Thread-mill dimensions](https://www.micro100.com/products/tool-details-tm-180-12)

## Verification

- **Geometry.** MillBill replayed each posted program against 600,000 area-weighted samples on the original STEP at ±0.1 mm (±.00394″). Each run folder contains the per-feature results, physical tool map, and NC. Cycle estimates include tool changes. The standard score excludes the T6 sweep. Added edge breaks count toward raw gouge.
- **Entry.** All 18 ordered replays at 0.10 and 0.05 mm XY spacing found zero endmill plunges and zero rapids into remaining stock. The raw shop-finish receipts also report deliberate T7 contacts on hole rims at each resolution. CamCraft has five interpolated-chamfer entries and one G18 profile arc that MillBill linearized. Mastercam has six canned countersink contacts. The receipts preserve those findings. These checks cover the modeled cutter and work-coordinate motion. A machine run, fixtures, holders, actual wear offsets and gauged thread fit are outside their scope.
- **Wear and threads.** The four shop-finish posts engage D3 in air, cut both slot walls with the 1/4″ end mill, and engage and cancel D8 inside the cleared slot. Each threaded post has ten final-radius turns per bore. The measured nominal swept major diameter in all four was 5.99948 mm. The slot interrupts the upper part of one thread.
- **Lower interrupted rim.** A separate 1/8″, 90° chamfer-tool trial fit inside the 5 mm bore. An exact STEP intersection check showed clearance over the central 90° of its lower semicircle. CamCraft’s full-edge 2D Chamfer operation held all three trials at the two wall junctions. The lower rim is uncut in the posted programs. [1/8″ fit and generation checks](camcraft-eighth-inch-rim-fit.json) · [Earlier 4.6 mm trial](camcraft-lower-rim-recheck.json)

The CamCraft programs used fork 34c077d19 and its Haas post. FreeCAD 26.3 used its LinuxCNC inch post. Mastercam 2027 read back the revised tool diameters after save and reopen, then posted G20. Each run folder includes its native verification evidence. The native Mastercam files contain embedded workstation paths and stay in the lab handoff. The public records include their hashes and reopened operation and tool geometry.

## Reproduce

A CamCraft project is a gzip-compressed single .camproj file. Extract it beside the download and open it with the pinned fork. All four extracted CamCraft projects reopened, passed native verification and reproduced their published Haas NC byte for byte. The FreeCAD project opens directly. To build it again, run the command below with the installed FreeCAD command-line executable and MillBill source. [Pinned CamCraft build](../camcraft_fork/build.json)

~~~bash
python harnesses/run_freecad_air_entry.py --standard-inch \
  --freecad-cmd /path/to/FreeCADCmd --millbill-src /path/to/millbill/src \
  --out-dir out/freecad-standard-inch
~~~

From the repository root, choose a run folder and pass its setup alongside its NC. FreeCAD’s program has the extension .ngc. Add --threaded to the entry check for a threaded run.

~~~bash
run=results/demo_bracket/standard_inch/camcraft-shop-finish-threaded
python harnesses/score_nc_millbill_exact.py --nc "$run/program.nc" \
  --setup "$run/setup.json" --millbill-src /path/to/millbill/src \
  --cache-dir out/brep-samples --out-dir out/inch-score
python harnesses/check_demo_bracket_entries.py --nc "$run/program.nc" \
  --setup "$run/setup.json" --millbill-src /path/to/millbill/src --cell-mm 0.05 --threaded
python harnesses/check_demo_bracket_slot_comp.py --nc "$run/program.nc" \
  --setup "$run/setup.json" --millbill-src /path/to/millbill/src
python harnesses/check_inch_threads.py "$run/program.nc" --setup "$run/setup.json"
~~~

[All nine NC checksums, scores and replay counts](summary.json) · [Original part specification](../../../parts/demo_bracket/spec.json)
