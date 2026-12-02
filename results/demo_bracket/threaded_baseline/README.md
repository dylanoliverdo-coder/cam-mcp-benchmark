# Demo bracket CamCraft threaded baseline

The [CamCraft 0.29 fork](../camcraft_fork/build.json) posted all eight operations from the original STEP to Haas NC. OP7 thread mills both M6×1.0 bores after the Ø5 mm tap drill. CamCraft passed native verification and the post gate with zero findings.

[Posted Haas NC](camcraft.nc) · [Verification receipt](verification.json) · [Ordered entry replay](entry_replay.json) · [Posted thread motion](thread_motion.json)

## Verification target

Both the round bore and the slot-interrupted bore use the original [demo bracket STEP](../../../parts/demo_bracket/demo_bracket.step). The STEP models smooth tap-drill cylinders. The fork applies the programmed thread allowance at the round mouth and the connected slot opening. The published Windows 0.29.0 build held this recipe with 90 blocking findings. [Upstream fix](https://github.com/NeoTech/Camcraft/pull/5267)

Three controls used the same original STEP. The verifier held the oversized sweep with 111 findings and the off-center sweep with 29 findings. The below-floor control failed generation and the post held. None wrote NC.

For both bores, the posted G3 arcs rise 1.0 mm per turn. The final orbit radius is 0.75 mm and the cutter diameter is 4.5 mm, yielding a 6.0 mm sweep. At both 0.10 mm and 0.05 mm XY spacing, the stock replay found zero of 18 milling axial descents and zero of 44 below-top rapid segments engaged stock. The replay checks T6 at its full cutter diameter against the stock left by the tap drill.

The Haas NC matches the earlier program byte for byte. MillBill scores 99.53% of the original STEP within ±0.1 mm with T6 excluded from the swept-volume analysis. The estimated cycle for all eight posted operations is 10.87 min. CamCraft records through-drill breakthrough below the blank in the native verification receipt. Physical thread form and fit require a gauge.

## Regenerate

Use the pinned executable and companion assets in the [fork build manifest](../camcraft_fork/build.json). Set `MILLBILL_SRC` using the [repository quick-start](../../../README.md#reproduce-the-scores) for the replay and optional score.

```bash
python harnesses/run_camcraft_mcp.py --threaded --reproduce \
  --camcraft-cli /path/to/fork/camcraft-cli.exe \
  --cache-dir out/brep-samples --out-dir out/threaded-camcraft

python harnesses/check_demo_bracket_entries.py --threaded \
  --nc out/threaded-camcraft/demo_bracket_camcraft.nc --cell-mm 0.05
python harnesses/check_demo_bracket_entries.py --threaded \
  --nc out/threaded-camcraft/demo_bracket_camcraft.nc --cell-mm 0.1
```
