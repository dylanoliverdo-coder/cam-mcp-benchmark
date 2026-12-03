# Mastercam 2027 operator-assisted rerun

Both programs use the original [demo bracket STEP](../../../parts/demo_bracket/demo_bracket.step), the benchmark blank and the shop's inch configuration. The posts are G20. The [manifest](manifest.json) records both the original and public NC hashes. Only the two path comments at lines 4 and 5 were changed in each post. All NC blocks match the original output.

| Run | Posted NC | Setup and tool map | Surface area within ±0.1 mm | Estimated excess / gouge | Estimated cycle |
|---|---|---|---:|---:|---:|
| Seven-operation baseline | [G20 NC](baseline/demo_bracket_baseline_final.NC) | [JSON](baseline/setup.json) | 99.57% | 0.289 / 0.004 cm³ | 3.09 min |
| Eight-operation threaded variant | [G20 NC](threaded/demo_bracket_threaded_final.NC) | [JSON](threaded/setup-corrected-thread.json) | 99.57% | 0.289 / 0.004 cm³ | 3.60 min |

Both geometry scores estimate target surface area within tolerance from 600,000 area-weighted B-rep samples. The standard threaded score excludes the T6 sweep. The raw program includes it, so the threaded cycle estimate includes its motion. Both programs passed the ordered cutter-stock replay with zero findings at 0.10 mm and 0.05 mm XY spacing. The replay flags a stock bite deeper than 0.01 mm at a sampled column.

## What changed from the first MCP post

![Pocket floor cutter sweep on the southwest R5 corner before and after the Mastercam rerun, with the three-bevel surface scores](pocket-and-chamfer-comparison.png)

Both posts specify a 10 mm T2 end mill. The picture overlays its swept area on the modeled pocket corner for feed moves at the Z12 floor. Amber marks stock the first path left inside the pocket. MillBill measured **13.90%** of the three modeled top bevels within ±0.1 mm on the first post and **99.82%** on this seven-operation rerun. These results precede the December 3 shop handback. [First score](../mastercam_2027_mcp/millbill_exact_eval.json) · [Rerun score](baseline/score.json) · [Figure source](../../../harnesses/render_mastercam_bracket_comparison.py)

## Baseline

The baseline covers facing, the closed pocket, the open slot, the outer profile, through drills, blind tap drills and all three modeled top chamfers. It uses a helical entry in the offset pocket and enters the open slot from air. The chamfer follows the modeled edges with zero additional width. Its fourth connecting segment stays clear of the blank.

![Mastercam baseline native project view](baseline/viewport.png)

[Geometry score](baseline/score.json) · [0.10 mm entry replay](baseline/entry-0.1.json) · [0.05 mm entry replay](baseline/entry-0.05.json)

## Threaded variant

The separate variant adds both right-hand M6×1 bores with ascending G3 motion. The [posted-motion audit](threaded/thread-motion.json) records 10 turns per bore, a mean pitch of 0.999998 mm, and a nominal 5.9986 mm swept major diameter. It assumes zero T6 wear offset. The open slot interrupts the upper thread of one bore. Physical form and fit require a gauge.

![Mastercam threaded variant native project view](threaded/viewport.png)

[Geometry score](threaded/score.json) · [0.10 mm entry replay](threaded/entry-0.1.json) · [0.05 mm entry replay](threaded/entry-0.05.json)

The screenshots are native project views.

## Lab follow-up: native stock export

On December 2, the shop log recorded successful Stock Model regeneration for baseline op 15 and threaded op 11. Both immediate conversions returned false and wrote zero STL bytes. On the licensed lab seat we then reopened each saved project and called `OperationsManager.ExportStockModelToSTL` separately on the clean operation. Both exports succeeded. [Shop converter log excerpts and lab retry receipts](native-stock/export-retries.json)

We also exercised the no-reopen path on a fresh Stock Model, **op 32**, in the open lab document. Its combined call returned `regen_ok: true`, `export_ok: false` and zero bytes. A separate export request returned `DirtyOperation`. An explicit managed regen reported zero errors and still listed op 32 in `still_dirty`. The December 3 shop handback independently reports a native STL with four non-manifold edges. Its summary omits the export sequence, so it cannot establish whether a reopen was needed for that mesh. [Op 32 receipts](native-stock/export-retries.json) · [December 3 shop handback](../mastercam_shop_2026-12-03/README.md)

| Saved Stock Model | Native binary STL | Triangles | Mesh check |
|---|---|---:|---|
| Baseline, op 15 | [Baseline STL](native-stock/baseline-saved-stock-op15.stl) | 1,322 | Watertight |
| Threaded, op 11 | [Threaded STL](native-stock/threaded-saved-stock-op11.stl) | 9,650 | 48 non-manifold edges near the two thread bores |

The native STL coordinates are in inches. Multiply them by 25.4 when comparing with the millimetre STEP. Both meshes passed five point checks covering the pocket, slot and through-hole. The raw threaded STL requires topology repair and revalidation for closed-solid use. [File hashes, bounds and point checks](native-stock/verification.json)

## Operator assistance

The operator corrected inch-mode handling, supplemental chamfer width and tool angle, chain direction and compensation, the missing thread cycle, and the thread tool definition. The operator manually corrected the face tool's secondary diameter and supplied the exact bridge source. The agent added typed geometry editing and used it to correct the thread tool, then verified that the changes persisted after saving and reopening. The initial attempt also mislabeled clockwise and counterclockwise direction and changed chain direction and compensation together. This run is operator-assisted.

## Rescore and replay

Set up the pinned MillBill checkout and FreeCADCmd as described in the [repo quick-start](../../../README.md#reproduce-the-scores). Run from the benchmark repository root.

```bash
mc=results/demo_bracket/mastercam_2027_operator_assisted
for run in baseline threaded; do
  if [ "$run" = baseline ]; then
    program=demo_bracket_baseline_final.NC
    setup=setup.json
    flags=()
  else
    program=demo_bracket_threaded_final.NC
    setup=setup-corrected-thread.json
    flags=(--threaded)
  fi
  python harnesses/score_nc_millbill_exact.py \
    --nc "$mc/$run/$program" --setup "$mc/$run/$setup" \
    --cache-dir out/brep-samples --out-dir "out/mastercam-$run"
  for cell in 0.1 0.05; do
    python harnesses/check_demo_bracket_entries.py \
      --nc "$mc/$run/$program" --setup "$mc/$run/$setup" \
      --cell-mm "$cell" "${flags[@]}"
  done
done
```
