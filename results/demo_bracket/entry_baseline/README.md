# Demo bracket air-entry baseline

All three programs cover facing, closed pocket, open slot, outside profile, through drills, blind drills and the top chamfers. This baseline uses the modeled minor bores for the thread locations. FreeCAD uses two native Slot operations for the open slot.

| Arm | Posted NC | Surface area within tolerance | Estimated excess / gouge | Estimated cycle | Native operations |
|---|---|---:|---:|---:|---:|
| CamCraft 0.29 fork | [Haas](camcraft.nc) | 99.53% | 0.314 / 0.003 cm³ | 4.69 min | 7 |
| FreeCAD 26.3 | [LinuxCNC](freecad.ngc) | 99.57% | 0.286 / 0.006 cm³ | 3.32 min | 8 |
| Mastercam 2027, operator-assisted | [G20 NC](../mastercam_2027_operator_assisted/baseline/demo_bracket_baseline_final.NC) | 99.57% | 0.289 / 0.004 cm³ | 3.09 min | 7 |

The [threaded CamCraft variant](../threaded_baseline/README.md) adds OP7 for both M6×1.0 locations and includes its own posted NC and verification receipts.

## Entry verification

- CamCraft used offset rings with a helical entry for the closed pocket. It positioned the entire slot cutter outside the raw blank before descending, then entered horizontally. The contour used an arc entry.
- FreeCAD used Pocket Shape's helical ramp along its innermost offset and two native Slot passes that begin outside the blank. The outside contour ramps along its path. FreeCAD's lead generator moved the facing and chamfer descents into air.
- The replay updates stock after each feed move. Each rapid is inspected against the stock present at that point. At both 0.10 mm and 0.05 mm XY spacing, CamCraft had **0 of 8** milling axial descents and **0 of 44** below-top rapid segments engage stock. FreeCAD had **0 of 13** milling axial descents and **0 of 19** below-top rapid segments engage stock. A cut deeper than 0.01 mm at a sampled column counts as contact. The same replay detects four axial entries in the original CamCraft program and three in FreeCAD before the air leads.
- The raw-stock-height checker still reports 13 rapid flags for the new CamCraft post and zero for FreeCAD. The ordered replay computes contact with material left at each move. Its scope is 3-axis work-coordinate cutter motion against the benchmark blank. Machine-coordinate homes, holders, fixtures and machine limits are outside that replay.
- The geometric scores estimate target surface area within ±0.1 mm from the original 600,000 area-weighted B-rep samples. Cycle times are estimates from the posted NC.

[Summary and hashes](summary.json) · [CamCraft verification](camcraft_verification.json) · [CamCraft entry replay](camcraft_entry_replay.json) · [FreeCAD entry replay](freecad_entry_replay.json) · [CamCraft geometry](camcraft_score.json) · [FreeCAD geometry](freecad_score.json)

## Regenerate and score

Use the scorer and FreeCADCmd version in the [repository quick-start](../../../README.md#reproduce-the-scores). Set `MILLBILL_SRC` to the public MillBill checkout and `FREECADCMD` to the FreeCADCmd executable. Extract the pinned [CamCraft fork bundle](../camcraft_fork/build.json) with its assets beside the executable.

```bash
python harnesses/run_camcraft_mcp.py --air-entry --reproduce \
  --camcraft-cli /path/to/camcraft-cli.exe --out-dir out/entry-camcraft

python harnesses/run_freecad_air_entry.py --millbill-src "$MILLBILL_SRC" \
  --freecad-cmd "$FREECADCMD" --out-dir out/entry-freecad

python harnesses/check_demo_bracket_entries.py --nc out/entry-camcraft/demo_bracket_camcraft.nc
python harnesses/check_demo_bracket_entries.py --nc out/entry-freecad/program.ngc

python harnesses/score_nc_millbill_exact.py --nc out/entry-freecad/program.ngc \
  --cache-dir out/brep-samples --out-dir out/entry-freecad-score
```

The pinned fork verified all seven operations on the original STEP and regenerated the checked-in program byte for byte. The geometry scores use that same NC. Repeating the FreeCAD generation yielded the same program with a new post timestamp. The commands can run with a saved bracket and its open-source dependencies.

## Mastercam rerun

The [operator-assisted run](../mastercam_2027_operator_assisted/README.md) covers all seven feature groups and supplies independent replay receipts, a tool map, native project views, and a separate threaded post.

For another rerun, use the checked-in [STEP and stock definition](../../../parts/demo_bracket/spec.json) and cover the same seven feature groups. Add the modeled top chamfers and keep any thread-mill pass as a separately scored variant. Save the posted NC and the tool and operation data, then run the same entry checker and B-rep scorer from the repository root.

For the historical Mastercam tool numbering, the default scorer uses tool 6 for the optional thread sweep and tool 7 for chamfering. Supply `--setup` to both checkers if the new Mastercam tool numbering or profiles differ.
