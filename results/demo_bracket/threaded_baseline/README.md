# Demo bracket CamCraft threaded baseline

CamCraft 0.28 posted all eight operations to Haas NC. OP7 thread mills both M6×1.0 locations after the Ø5 mm tap drill. CamCraft's native verification and post gate passed with zero findings and no operations dropped.

[Posted Haas NC](camcraft.nc) · [Verification receipt](verification.json) · [Ordered entry replay](entry_replay.json) · [Posted thread motion](thread_motion.json)

## Verification target

The smooth-bore source STEP has a Ø5 mm tap-drill cylinder at each thread location. To express the intended thread clearance, the [thread STEP](../../../parts/demo_bracket/demo_bracket_thread_envelope.step) subtracts only two Ø6 mm cylinders from the original solid, centered at F03 and F04 and spanning Z10 to Z20. F04 intersects the open slot, so its upper thread is interrupted. The envelope bounds the permitted cut. The NC check covers pitch, direction, diameter and depth of the programmed helix. Physical thread form and fit require a gauge.

The threaded recipe uses the declared minor-bore diameters from the part specification. It sets the major sweep to 6.0 mm and uses an R plane above the raw blank. When run with the original smooth-bore STEP, the same pinned recipe returns 90 gouge findings and refuses to post. With the envelope and zero depth allowance, the deliberately oversized sweep produces 42 findings and CamCraft again refuses to post.

For both bores the posted G3 arcs rise 1.0 mm per turn. The final orbit radius is 0.75 mm and the cutter diameter is 4.5 mm, yielding a 6.0 mm sweep. The stock replay found zero of 18 milling axial descents and zero of 44 below-top rapid segments engaged stock at both 0.10 mm and 0.05 mm XY spacing. The replay checks T6 at its full cutter diameter and keeps the tap-drilled stock present throughout OP7.

MillBill scores 99.53% of the original STEP within ±0.1 mm with T6 excluded from the swept-volume analysis. The estimated cycle for all eight posted operations is 10.87 min. The benchmark uses the declared blank without fixture geometry. CamCraft records through-drill breakthrough below the blank in the native verification receipt.

## Regenerate

Use the pinned CamCraft executable and companion assets in the [build manifest](../camcraft_0.28/build.json). The setup for the optional MillBill score is in the [repository quick-start](../../../README.md#reproduce-the-scores).

```bash
python harnesses/run_camcraft_mcp.py --threaded --reproduce \
  --camcraft-cli /path/to/camcraft-cli.exe \
  --cache-dir out/brep-samples --out-dir out/threaded-camcraft

python harnesses/check_demo_bracket_entries.py --threaded \
  --nc out/threaded-camcraft/demo_bracket_camcraft.nc --cell-mm 0.05
python harnesses/check_demo_bracket_entries.py --threaded \
  --nc out/threaded-camcraft/demo_bracket_camcraft.nc --cell-mm 0.1
```

For the smooth-bore control, omit `--reproduce`, pass `--step parts/demo_bracket/demo_bracket.step` and use a fresh output directory. For the oversize control, use a disposable copy of the runner with `thread_params["depth_allowance"] = 0` and a fresh output directory. Both controls should exit 1 with a native verifier failure and no posted NC.
