# Lab replay of the December 3 shop post

On December 4 the lab received the shop's handback ZIP and replayed two posts from it. The ZIP's SHA-256 is `63f9132b0d7e9c5b09f3a320fbc427d085b4a36781e3c47dca05d5510ec3a3a1`, the value the shop reported.

| Post | Archive path | Original SHA-256 |
|---|---|---|
| Corrected native G20 repost | `shop.nc` | `cc5ed97eeccb3b8c9bb0dd6979d633c0111868e03cad991143f915f371235bbe` |
| First lab post, held by the shop | `history/lab-first-post-hold/first-lab-raw-post.nc` | `efae285294068973d4a8c71a3943e0071b7a2212c4c02eb512beefbbb522662c` |

Both posts use the shop's actual tool map, [`setup.json`](setup.json), from `maps/setup.json` in the ZIP. It names the corrected post by its SHA-256. The held post carries the same eight-tool header.

The posted NC is published here with the two path comments at lines 4 and 5 shortened to file names. All other lines match the shop's files. The [manifest](manifest.json) records the original and public hashes. The public files give the same score and entry results.

## Results

Scored with the [MillBill scorer at `a7c55e0`](https://github.com/kulibinai/millbill/tree/a7c55e0c07cdd57242d4cef32444ad0e7fa6ceec) on a clean checkout, using the benchmark harnesses at `455562a`, Python 3.14.3 and FreeCADCmd 26.3rc2. A second run on the lab's working MillBill copy gave identical results.

| Post | Surface area within ±0.1 mm | Without blind-hole drill points | Excess / gouge (cm³) | Cycle estimate | Feed travel | Endmill plunges into stock | Rapids into stock |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Corrected repost](shop/shop.nc) | [99.40%](shop/score.json) | 99.53% | 0.299 / 0.022 | 4.99 min | 6,636.7 mm | 0 | 0 |
| [Held first post](held-first/held-first.nc) | [99.40%](held-first/score.json) | 99.53% | 0.299 / 0.022 | 5.05 min | 6,664.7 mm | 0 | 0 |

The two posts leave the same stock. The corrected repost has 28.0 mm less feed travel and runs 0.06 min shorter. Every figure the shop reported for the corrected repost was reproduced exactly: the surface statistics, per-feature residuals, cycle estimate and all entry findings at both grid spacings.

The score uses 600,000 area-weighted B-rep samples on the original STEP. As in the rest of the benchmark, the standard score excludes the T6 thread-mill sweep. The cycle estimate includes it. The maximum excess and gouge depths of 20 mm are the scorer's probe limit, not measured depths.

## Entry replay and the T7 countersinks

The ordered cutter-stock replay ran at 0.10 mm and 0.05 mm XY spacing. Both posts return `ok: false` at both spacings. The only findings are six axial descents of T7, the 3/8″ 90° chamfer mill:

| Location (mm) | Mouth | Deepest bite at 0.10 / 0.05 mm |
|---|---|---:|
| (10, 10), (110, 10), (110, 70), (10, 70) | Through holes | 0.25 / 0.25 mm |
| (25, 40), (95, 40) | Blind holes | 0.76 / 0.76 mm |

These are the intended countersinks of shop steps 4 and 5, cut before the slot opens one blind bore. The shop's [`entry-disposition.json`](entry-disposition.json) marks all six as expected T7 contacts. It also records zero unexpected contacts, zero rapids into stock and zero endmill axial findings. The end mills T2, T3 and T8 have no findings. T6 has no findings. The replay checks the thread mill at full cutter diameter and credits no thread stock removal.

[Corrected repost: 0.10 mm](shop/entry-0.1.json) · [0.05 mm](shop/entry-0.05.json) · [Held first post: 0.10 mm](held-first/entry-0.1.json) · [0.05 mm](held-first/entry-0.05.json)

## Rescore and replay

Set up the pinned MillBill checkout and FreeCADCmd as described in the [repo quick-start](../../../../README.md#reproduce-the-scores). Run from the benchmark repository root.

```bash
bash results/demo_bracket/mastercam_shop_2026-12-03/lab-replay/run_replay.sh out/shop-2026-12-03-replay
```

The entry checks exit 1 because they report the six T7 countersink descents. [Replay script](run_replay.sh) · [Shop handback](../README.md)
