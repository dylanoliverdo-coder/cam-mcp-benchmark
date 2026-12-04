# Demo bracket · cross-phase comparison

The benchmark uses one [120 × 80 × 20 mm bracket](../../parts/demo_bracket/spec.json). The comparisons below identify the exact post behind each score. The December 3 shop repost has its own row because it was generated after the head-to-head.

## December 3 · Mastercam shop repost

| Posted program | Shop-reported checks | Independent surface score / estimated cycle |
|---|---|---|
| Corrected native Mastercam 2027 G20 repost | D3 and D8 native chains passed. The first lab post was held and preserved. The corrected repost passed its posted cutter-comp check. | [**99.40% / 4.99 min**](mastercam_shop_2026-12-03/lab-replay/shop/score.json) · lab replay of the corrected NC with its actual tool map from `shop-handoff-digital-20261203.zip`. Excess / gouge 0.299 / 0.022 cm³. The held first post scored 99.40% / 5.05 min. [Lab replay](mastercam_shop_2026-12-03/lab-replay/README.md) |

The T1 angle change, restore and reopen check passed on the licensed seat. The [shop export sequence](mastercam_shop_2026-12-03/README.md#stock-model-export-sequence) records two document reopens before the separate op 38 export. The resulting 490,184-byte STL had four non-manifold edges. Physical tooling checks and thread gauging remain open. [Shop handback](mastercam_shop_2026-12-03/README.md) · [Machine-readable status](mastercam_shop_2026-12-03/shop-result.json)

## Standard-inch head-to-head

Each cell links to the score for that post and gives **surface area within ±0.1 mm / estimated cycle**. For threaded variants, the time includes threading and the standard geometry score excludes the thread-mill sweep.

| Variant | CamCraft fork | FreeCAD 26.3 | Mastercam 2027 reference |
|---|---:|---:|---:|
| Air-entry | [99.57% / 4.38 min](profile_leads_inch/camcraft-air-entry/score.json) | [99.56% / 3.29 min](profile_leads_inch/freecad-air-entry/score.json) | [99.56% / 3.12 min](standard_inch/mastercam-air-entry/score.json) |
| Air-entry with M6 threads | [99.57% / 10.60 min](profile_leads_inch/camcraft-air-entry-threaded/score.json) | [99.56% / 3.83 min](profile_leads_inch/freecad-air-entry-threaded/score.json) | [99.56% / 3.61 min](standard_inch/mastercam-air-entry-threaded/score.json) |
| Finishing | [99.47% / 8.02 min](profile_leads_inch/camcraft-shop-finish/score.json) | [99.48% / 4.87 min](profile_leads_inch/freecad-finishing/score.json) | [99.48% / 4.04 min](standard_inch/mastercam-shop-finish/score.json) |
| Finishing with M6 threads | [99.47% / 14.25 min](profile_leads_inch/camcraft-shop-finish-threaded/score.json) | [99.48% / 5.41 min](profile_leads_inch/freecad-finishing-threaded/score.json) | [99.40% / 4.54 min](standard_inch/mastercam-shop-finish-threaded/score.json) |

Eight matched CamCraft and FreeCAD posts reproduced the earlier Mastercam outside-profile leads over 36 laps. All 16 ordered replays found zero endmill plunges and zero rapids into remaining stock. In the finishing jobs, FreeCAD and the Mastercam reference countersink six mouths before slotting. CamCraft interpolates the hole breaks later and uses straight D3 leads on a guide closed in air. The guided 16-operation CamCraft job supplied the **later 18-step route** for the licensed Mastercam seat. [Finishing operations by system](profile_leads_inch/README.md#how-the-finishing-operations-compare) · [Guided project and shop route](../../docs/camcraft-process-plan.md) · [LinuxCNC wear checks](../../docs/freecad-26-3-and-linuxcnc-wear-notes.md)

## Original tooling · v0.1.0

| Program | Operations | Surface area within ±0.1 mm | Excess / gouge (cm³) | Estimated cycle |
|---|---:|---:|---:|---:|
| [CamCraft air-entry](entry_baseline/camcraft_score.json) | 7 | 99.53% | 0.314 / 0.003 | 4.69 min |
| [FreeCAD air-entry](entry_baseline/freecad_score.json) | 8 | 99.57% | 0.286 / 0.006 | 3.32 min |
| [Mastercam operator-assisted baseline](mastercam_2027_operator_assisted/baseline/score.json) | 7 | 99.57% | 0.289 / 0.004 | 3.09 min |

All three baseline posts passed the remaining-stock checks at 0.10 and 0.05 mm XY spacing. The CamCraft fork’s eight-operation threaded variant scored **99.53% / 10.87 min** and posted both M6 bores with zero native findings. The operator-assisted Mastercam threaded variant scored **99.57% / 3.60 min**. Its lab-exported stock STL had 48 non-manifold edges around the threads. [Baseline replay receipts](entry_baseline/README.md) · [CamCraft threading and controls](threaded_baseline/README.md) · [Mastercam threaded post and mesh](mastercam_2027_operator_assisted/README.md#threaded-variant)

## Historical Round 1

The historical arms used the same geometric evaluator, MillBill's exact 600,000-point B-rep swept-volume scorer (`verify.surface_metric` + `exact.workpiece`), using the identical `demo_bracket.step` B-rep sample set, identical starting blank `[-2, -2, 0] .. [122, 82, 21] mm`, `tol = ±0.1 mm`, `arc_tol = 0.0005 mm`, and `rapids = cut`.

### 1. Summary Table

| Metric | Arm 1: MillBill (Deterministic Plan) | Arm 1b: MillBill (4B Parallel) | Arm 2: CamCraft 0.28 Rust MCP | Arm 3: Mastercam 2027 MCP (OP1–OP6) | Arm 3b: Mastercam 2027 MCP (OP1–OP7 incl. T6) |
|---|---:|---:|---:|---:|---:|
| **`surface_within_tol_pct`** | `90.63%` | `88.84%` | **`99.35%`** | `96.99%` | `96.05%` |
| **`surface_within_tol_pct_excl_expected`** | `90.76%` | `88.97%` | **`99.48%`** | `97.12%` | `96.18%` |
| **`band_pct` (`1.0–1.05× tol`)** | `0.03%` | `0.02%` | **`0.00%`** | `0.02%` | `0.02%` |
| **`excess_area_pct`** | `8.87%` | `11.16%` | **`0.65%`** | `3.01%` | `2.99%` |
| **`gouge_area_pct`** | `0.50%` | `0.00%` | **`0.00%`** | **`0.00%`** | `0.96%`* |
| **`excess_cm3`** | `27.624` | `29.936` | **`0.472`** | `0.765` | `0.760` |
| **`gouge_cm3`** | `0.030` | `0.001` | **`0.003`** | `0.004` | `0.193`* |
| **G-code Parse Warnings** | — | — | **`0`** | **`0`** | **`0`** |
| **Cycle Time (`gcode.cycle_time_min`)** | `6.33 min` | `5.86 min` | `3.68 min` | — | `3.14 min` |
| **Independent `nc_check`** | — | — | `12 err / 0 warn`** | **`0 err / 0 warn`** | **`0 err / 0 warn`** |
| **Wall Time / Peak RSS** | `121.1 s` | `405.5 s` | `4.40 s` / `171 MiB` | — | `8.44 s` / `1.60 GiB` |

*\*Intentional `0.500 mm` radial M6×1.0 thread cut (`(6.0 - 5.0)/2`) inside the two unthreaded Ø5.0 mm CAD holes (`Face 18` and `Face 20`).*
*\*\*The static checker flagged 12 CamCraft rapid plunges below the raw stock top. The final-stock geometry score measures total swept removal. Clearance during those individual rapids remains unverified.*

### 2. Per-Feature Residual Breakdown (Arm 2 vs. Arm 3)

| Feature Group | Area (`mm²`) | CamCraft 0.28 (`within%` / `excess cm³`) | Mastercam 2027 OP1–OP6 (`within%` / `excess cm³`) | Physical Cause of Remaining Residual |
|---|---:|---:|---:|---|
| **`top_face` (`Face 8`)** | `7437.16` | **`100.00%`** / `0.0000` | **`100.00%`** / `0.0000` | Clean facing to `Z20.0`. |
| **`bottom_face` (`Face 4`)** | `9463.15` | **`100.00%`** / `0.0000` | **`100.00%`** / `0.0000` | Datum bottom at `Z0.0`. |
| **`top_chamfer` (`Faces 3, 7, 9`)** | `449.72` | **`100.00%`** / `0.0000` | `13.90%` / `0.1273` | CamCraft ran `OP8` 2D Chamfer; Mastercam Round 1 omitted the chamfer (about `1.28` percentage points of the whole-part score). |
| **`outer_wall` (`Faces 1, 2, 5, 6, 14, 16`)** | `7931.00` | `98.98%` / `0.0994` | `99.33%` / `0.0340` | Outer walls `100%`; tiny residual is on `Faces 14, 16` where the `R3` endmill meets sharp slot corners. |
| **`pocket_or_slot_floor` (`Faces 15, 31`)** | `1668.72` | `98.99%` / `0.0846` | `97.97%` / `0.1694` | CamCraft cleared `R5` pocket corners cleanly with Ø6 mm; Mastercam's Ø10 mm pocket left `R7.54 mm` corner fillets. |
| **`pocket_or_slot_wall` (`Faces 17–19, 21–28`)** | `1370.70` | `97.23%` / `0.1576` | `72.68%` / `0.3023` | Same: Ø6 mm vs. Ø10 mm on `F09` `R5` corners + blind-hole cone on `Face 18`. |
| **`hole_wall` (`Faces 10–13, 20`)** | `1847.26` | `98.83%` / `0.1009` | `98.83%` / `0.1019` | All 4× Ø6.6 mm through holes are `100%`; residual is strictly the `1.50 mm` 118° drill-point cone on blind hole `F03`. |
| **`blind_hole_floor` (`Faces 29, 30`)** | `39.27` | `0.26%` / `0.0298` | `0.26%` / `0.0298` | Flat CAD bottom vs. 118° twist-drill tip (accounted for in `excl_expected`). |

### 3. Real Engineering Catches Across All Three Arms

- **Arm 1 (MillBill):** The headline run used deterministic process sequencing, tool selection and CAM repair. Its two model calls handled drawing-note extraction and report writing. The saved FreeCAD job used Adaptive for the closed pocket and included neither the Ramp Entry nor Lead In/Out dressup. The saved program scored `90.63%` and left `27.624 cm³` of excess, primarily across the undrilled holes. [Saved runs and tool maps](millbill/summary.json)
- **Arm 2 (CamCraft 0.28 Rust MCP):**
  - *Strengths:* Sub-5-second headless execution (`4.40 s`), tiny memory footprint (`171 MiB` peak RSS), automatic closed-pocket / open-slot / flat-bottom-blind-hole discovery via `detect_pockets` and 3× 1 mm top outer chamfer discovery via `list_features`, real stock-aware pre-drill verification (caught both an undrilled minor bore and a `4.0 mm` shank collision on `OP7`), and `99.35%` (`99.48%` excl. drill cones) geometric accuracy with `100.00%` on the 3 top chamfers.
  - *Honest catches:* (1) `detect_holes` returned `0` on this tessellated STEP (even though `detect_pockets` found both flat-bottom blind holes as circular pockets), so `harnesses/run_camcraft_mcp.py` falls back to `parts/demo_bracket/spec.json` hole positions. (2) Its strict `verify` gate blocks posting a thread mill against an unthreaded CAD hole (good safety default, though it requires an explicit thread-allowance override to post threaded holes). (3) Its Haas post received 12 rapid-plunge errors from the static `nc_check`. The closed pocket used a helix. The open slot requested a ramp, and the verifier recorded an axial entry after the ramp was blocked.
- **Arm 3 (Mastercam 2027 MCP):**
  - *Strengths:* The full posted NC received `0` errors and `0` warnings from the static `nc_check`. It contains a helical thread routine with `G41 D6`. Its cycle estimate was `3.14 min` in MillBill and `2.67 min` in Mastercam. The `96.99%` geometry score treats T6 as non-cutting.
  - *Honest catches:* (1) Requires full Mastercam 2027 desktop + HASP seat (`1.60 GiB` RSS vs. `171 MiB` headless Rust). (2) Round 1 omitted the 1 mm top outer chamfer (`-1.28 pp`) and used a Ø10 mm endmill with default corner rounding on `F09` `R5` pocket corners (`-0.83 pp`). (3) Header comments in the public `demo_bracket.NC` copy had two local path lines scrubbed to relative filenames; all G-code motion blocks are byte-for-byte unmodified.
