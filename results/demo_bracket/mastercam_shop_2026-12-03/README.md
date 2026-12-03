# Mastercam 2027 shop handback · December 3, 2026

The shop ran the [18-step CamCraft process plan](../../../docs/camcraft-process-plan.md) on the licensed Mastercam seat for the [public demo bracket](../../../parts/demo_bracket/demo_bracket.step). The shop reports that both native finish chains passed. It preserved the first lab post that returned **HOLD** and produced a corrected native G20 repost that returned **PASS**.

| Shop check | Reported result |
|---|---|
| D3 open-slot wall finish | Native chain check passed. |
| D8 slot-root rest finish | Native chain check passed. |
| First lab post | Held and preserved for comparison. |
| Corrected native repost | Passed the posted cutter-comp check. |
| T1 face-mill angle | The autonomous change, restore and reopen check passed. |
| Native stock STL | The review found four non-manifold edges. Closed-solid use remains pending. |
| Archive integrity | The shop verified the archive hashes and CRC. |

The shop identifies the deliverable as `shop-handoff-digital-20261203.zip`. It contains the native MCAM, untouched posted NC, native stock STL, actual maps, receipts and repeatable checks. Its `handback/README.txt` records geometry residuals, post and material discrepancies, and outstanding physical tooling and thread checks. The lab has received the shop's summary. Archive inspection and independent replay of this shop post are pending transfer of the ZIP.

The corrected repost’s surface score, excess stock, raw gouge and cycle estimate are pending lab replay. [Machine-readable results](shop-result.json)

Digital work stopped at verification. Dylan retains spindle release. The [head-to-head scores](../profile_leads_inch/README.md) belong to the earlier comparison runs.
