# Mastercam 2027 shop handback · December 3, 2026

The shop ran the [18-step CamCraft process plan](../../../docs/camcraft-process-plan.md) on the licensed Mastercam seat for the [public demo bracket](../../../parts/demo_bracket/demo_bracket.step). The shop reports that both native finish chains passed. It preserved the first lab post that returned **HOLD** and produced a corrected native G20 repost that returned **PASS**.

| Shop check | Reported result |
|---|---|
| D3 open-slot wall finish | Native chain check passed. |
| D8 slot-root rest finish | Native chain check passed. |
| First lab post | Held and preserved for comparison. |
| Corrected native repost | Passed the posted cutter-comp check. |
| T1 face-mill angle | The autonomous change, restore and reopen check passed. |
| Native stock STL | Op 38 exported after two reopens. The inch STL is 490,184 bytes and has four non-manifold edges. |
| Archive integrity | The shop verified the archive hashes and CRC. |

## Stock Model export sequence

The shop checked its existing receipts and bridge log. All times below are December 3, MST.

| Time | Op 38 in the licensed Mastercam document |
|---|---|
| 12:19:15 | Creation linked and regenerated the Stock Model. The inline export returned false and wrote zero bytes. The receipt omits the dirty state before the save. |
| 12:19:16 | After saving and reopening the file, the operation readback showed op 38 dirty. |
| 12:19:17 | Explicit regeneration returned false and listed op 38 as still dirty. The bridge called `OperationsManager.RefreshOperationsManager(true)` before checking its state. |
| 12:19:18 | After a second save and reopen, the open-file summary still counted one dirty operation. The following per-operation readback showed op 38 clean. The cause of that transition is unknown. |
| 12:20:07 | A separate `export_saved_stock_model` call invoked `OperationsManager.ExportStockModelToSTL(id, path)` and wrote the 490,184-byte STL. Inspection found four non-manifold edges. |

The successful export followed both reopens. The shop found no successful refresh-only export for this STL. The machine-readable record lists the receipt filenames, source lines and bridge-log location cited by the shop. [Evidence references](shop-result.json)

## Handback archive

The shop identifies the deliverable as `shop-handoff-digital-20261203.zip`. It contains the native MCAM, untouched posted NC, native stock STL, actual maps, receipts and repeatable checks. Its `handback/README.txt` records geometry residuals, post and material discrepancies, and outstanding physical tooling and thread checks. The shop recomputed the ZIP SHA-256 and matched the packaging receipt’s value of `63f9132b0d7e9c5b09f3a320fbc427d085b4a36781e3c47dca05d5510ec3a3a1`. The lab received the ZIP on December 4 and computed the same SHA-256.

## Lab replay

The lab replayed the corrected repost and the held first post with the pinned MillBill scorer and the shop’s actual tool map. Every figure the shop reported for the corrected repost was reproduced exactly.

| Post | Surface area within ±0.1 mm | Excess / gouge (cm³) | Cycle estimate | Endmill plunges / rapids into stock |
|---|---:|---:|---:|---:|
| Corrected native G20 repost | 99.40% | 0.299 / 0.022 | 4.99 min | 0 / 0 |
| First lab post, held | 99.40% | 0.299 / 0.022 | 5.05 min | 0 / 0 |

Both posts leave the same stock. The repost has 28.0 mm less feed travel. The entry replay flags only the six intended T7 countersink descents, which the shop’s disposition marks as expected. [Lab replay, posted NC and hashes](lab-replay/README.md) · [Machine-readable results](shop-result.json)

Digital work stopped at verification. Dylan retains spindle release. The [head-to-head scores](../profile_leads_inch/README.md) belong to the earlier comparison runs.
