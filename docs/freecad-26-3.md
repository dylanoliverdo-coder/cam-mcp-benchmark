# FreeCAD 26.3 · standard-inch bracket

The finishing jobs use FreeCAD CAM cutter-center paths, a benchmark LinuxCNC wear post and the original STEP. The native projects can be opened and edited directly. Both use a helical entry into the closed pocket, a separate floor skim and wall finish, and an entry from air for the open slot. The six countersinks precede the slot. The two .010″ fourth-side breaks stop at its mouth. [Finishing project](../results/demo_bracket/profile_leads_inch/freecad-finishing/program.FCStd) · [Threaded project](../results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/program.FCStd)

## Where the post adds wear compensation

The native path already contains the nominal cutter radius. The benchmark post engages G41 D3 outside the blank for the slot walls and G41 D8 in the cleared slot for the root finish. In the LinuxCNC tool table used here, both entries are signed **diameter wear**, initially zero. The stock LinuxCNC post emits the cutter centerlines. To repost the finishing job from FreeCAD, place the benchmark post on the CAM postprocessor search path, select `bracket_linuxcnc_wear`, and use `--no-show-editor --inches`. [Wear post source](../harnesses/bracket_linuxcnc_wear_post.py) · [Reproduction commands](../results/demo_bracket/profile_leads_inch/README.md#reproduce)

LinuxCNC’s standalone interpreter ran each finishing post five times. At zero and with each register independently changed by ±.002″ diameter wear, the affected pair of wall passes moved .001″ radially in opposite directions. The other register’s walls stayed in place. The D3 slot leads are 60° tangent arcs. The 90° arcs are on the outside profile. [Finishing interpreter measurements](../results/demo_bracket/profile_leads_inch/freecad-finishing/linuxcnc-wear.json) · [Threaded interpreter measurements](../results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/linuxcnc-wear.json)

## Posted results

| FreeCAD program | Operations | Within ±0.1 mm | Estimated cycle | Posted evidence |
|---|---:|---:|---:|---|
| Finishing | 20 | 99.48% | 4.87 min | [LinuxCNC post](../results/demo_bracket/profile_leads_inch/freecad-finishing/program.ngc) · [Score](../results/demo_bracket/profile_leads_inch/freecad-finishing/score.json) |
| Finishing with both M6×1 threads | 21 | 99.48% | 5.41 min | [LinuxCNC post](../results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/program.ngc) · [Score](../results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/score.json) |

In the threaded post, both bores have ten ascending final-radius turns, mean pitch 0.999998 mm and a 5.99948 mm nominal swept major diameter. The cycle estimate includes thread motion. The standard surface score omits its sweep. [Per-bore measurements](../results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/thread-motion.json)
