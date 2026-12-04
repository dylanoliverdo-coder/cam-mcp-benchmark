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

The shop identifies the deliverable as `shop-handoff-digital-20261203.zip`. It contains the native MCAM, untouched posted NC, native stock STL, actual maps, receipts and repeatable checks. Its `handback/README.txt` records geometry residuals, post and material discrepancies, and outstanding physical tooling and thread checks. The shop recomputed the ZIP SHA-256 and matched the packaging receipt’s value of `63f9132b0d7e9c5b09f3a320fbc427d085b4a36781e3c47dca05d5510ec3a3a1`. The lab has the shop’s records report. Archive inspection and independent replay of this shop post are pending transfer of the ZIP.

The corrected repost’s surface score, excess stock, raw gouge and cycle estimate are pending lab replay. [Machine-readable results](shop-result.json)

Digital work stopped at verification. Dylan retains spindle release. The [head-to-head scores](../profile_leads_inch/README.md) belong to the earlier comparison runs.
