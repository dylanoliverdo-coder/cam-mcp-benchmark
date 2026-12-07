# Demo Bracket · Full Cross-Phase Comparison

All runs below cut the same public [`120 × 80 × 20 mm` `6061-T6` bracket](../../parts/demo_bracket/spec.json) (`[-2, -2, 0] .. [122, 82, 21] mm` blank) and are evaluated with the same **600,000-point B-rep swept-volume scorer (`±0.1 mm`)** plus ordered cutter-vs-remaining-stock replay.

For the executive summary, weekend strategy physics, and AI model comparisons, see the [main README](../../README.md), [`docs/model-comparisons.md`](../../docs/model-comparisons.md), and [`docs/roadmap-and-weekend-findings.md`](../../docs/roadmap-and-weekend-findings.md).

---

## 1. Standard-Inch Head-to-Head (12 Matched Posts + Dec 3 Shop Transfer)

Every program below passed ordered remaining-stock replay at `0.10 mm` and `0.05 mm` XY spacing with **0 endmill plunges and 0 rapids into stock**.

| Variant | CamCraft 0.29 Fork | FreeCAD 26.3 | Mastercam 2027 | Notes |
|---|---:|---:|---:|---|
| **Air-entry** | [99.57% · 4.38 min](profile_leads_inch/camcraft-air-entry/score.json) | [99.56% · 3.29 min](profile_leads_inch/freecad-air-entry/score.json) | [99.56% · 3.12 min](standard_inch/mastercam-air-entry/score.json) | Matched 90° outside leads (≤.0001″ delta) |
| **Air-entry + M6 threads** | [99.57% · 10.60 min](profile_leads_inch/camcraft-air-entry-threaded/score.json) | [99.56% · 3.83 min](profile_leads_inch/freecad-air-entry-threaded/score.json) | [99.56% · 3.61 min](standard_inch/mastercam-air-entry-threaded/score.json) | CamCraft threads at 3.28 ipm vs. 13.78 ipm |
| **Shop finishing** | [99.47% · 8.02 min](profile_leads_inch/camcraft-shop-finish/score.json) | [99.48% · 4.87 min](profile_leads_inch/freecad-finishing/score.json) | [99.48% · 4.04 min](standard_inch/mastercam-shop-finish/score.json) | Adds pocket/slot finishes, D3/D8 wear, 1/8″ root rest, `.010″` edge breaks |
| **Shop finishing + M6 threads** | [99.47% · 14.25 min](profile_leads_inch/camcraft-shop-finish-threaded/score.json) | [99.48% · 5.41 min](profile_leads_inch/freecad-finishing-threaded/score.json) | [99.40% · 4.54 min](standard_inch/mastercam-shop-finish-threaded/score.json) | Edge breaks lower raw STEP % slightly (`99.53%` excl. breaks) |
| **Dec 3 licensed shop repost** | *(supplied the 18-step route)* | — | [**99.40% · 4.99 min**](mastercam_shop_2026-12-03/lab-replay/shop/score.json) | Corrected native G20 repost; 2/2 native wear chains passed; 0.299 / 0.022 cm³ excess/gouge |

- **Lab-to-shop transfer details:** [Shop handback record](mastercam_shop_2026-12-03/README.md) · [Lab replay verification](mastercam_shop_2026-12-03/lab-replay/README.md) · [18-step route & tool crib](../../docs/camcraft-process-plan.md)
- **Lead & wear-comp details:** [Outside-profile & slot lead comparison](profile_leads_inch/README.md#how-the-finishing-operations-compare) · [LinuxCNC wear measurements](../../docs/freecad-26-3-and-linuxcnc-wear-notes.md)

---

## 2. Original Metric-Tooling Baselines (`v0.1.0`)

Before standardizing on inch shop tooling, we established air-entry and threaded baselines with metric tools:

| Program | Operations | Surface within `±0.1 mm` | Excess / Gouge (cm³) | Cycle Estimate | Stock Replay |
|---|---:|---:|---:|---:|---|
| [CamCraft 0.29 fork · air-entry](entry_baseline/camcraft_score.json) | 7 | `99.53%` | `0.314 / 0.003` | `4.69 min` | 0 plunges · 0 rapids |
| [FreeCAD 26.3 · air-entry](entry_baseline/freecad_score.json) | 8 | `99.57%` | `0.286 / 0.006` | `3.32 min` | 0 plunges · 0 rapids |
| [Mastercam 2027 · operator-assisted baseline](mastercam_2027_operator_assisted/baseline/score.json) | 7 | `99.57%` | `0.289 / 0.004` | `3.09 min` | 0 plunges · 0 rapids |

- **Threaded variants:** [CamCraft 8-op threaded](threaded_baseline/README.md) scored **`99.53%` / `10.87 min`** (0 native verification findings). [Mastercam operator-assisted threaded](mastercam_2027_operator_assisted/README.md#threaded-variant) scored **`99.57%` / `3.60 min`** (native stock STL had 48 non-manifold edges near the bores; baseline STL was watertight).
- **Receipts:** [Air-entry baseline receipts](entry_baseline/README.md) · [Early shop-finish follow-up](shop_finish/README.md)

---

## 3. Historical Round 1: Out-of-the-Box Autonomous MCP Comparison

Round 1 ran each system out of the box on `demo_bracket.step` before manual tuning, exposing why swept-volume verification is essential and establishing the runtime/memory footprint baseline.

### Summary Table

| Metric | Arm 1: MillBill (Deterministic) | Arm 1b: MillBill (4B Parallel) | Arm 2: CamCraft 0.28 Rust MCP | Arm 3: Mastercam 2027 MCP (OP1–OP6) | Arm 3b: Mastercam 2027 MCP (+OP7 T6) |
|---|---:|---:|---:|---:|---:|
| **`surface_within_tol_pct`** | `90.63%` | `88.84%` | **`99.35%`** | `96.99%` | `96.05%` |
| **`excl_expected` (excl. drill cones)** | `90.76%` | `88.97%` | **`99.48%`** | `97.12%` | `96.18%` |
| **`excess_area_pct` / `excess_cm3`** | `8.87%` / `27.624` | `11.16%` / `29.936` | **`0.65%` / `0.472`** | `3.01%` / `0.765` | `2.99%` / `0.760` |
| **`gouge_area_pct` / `gouge_cm3`** | `0.50%` / `0.030` | `0.00%` / `0.001` | **`0.00%` / `0.003`** | **`0.00%` / `0.004`** | `0.96%` / `0.193`* |
| **Posted NC Cycle Estimate** | `6.33 min` | `5.86 min` | `3.68 min` | — | **`3.14 min`** |
| **Static `nc_check`** | — | — | `12 err** / 0 warn` | **`0 err / 0 warn`** | **`0 err / 0 warn`** |
| **Wall Time / Peak RSS** | `121.1 s` | `405.5 s` | **`4.40 s` / `171 MiB`** | — | `8.44 s` / `1.60 GiB` |

*\*Intentional `0.500 mm` radial M6×1.0 thread cut inside the two unthreaded Ø5.0 mm CAD tap-drill holes.*
*\*\*Static checker flagged 12 rapid plunges below raw stock top in Round 1 CamCraft NC; fixed in all subsequent air-entry runs (0 rapids into stock).*

### Per-Feature Residual Breakdown (Round 1: CamCraft 0.28 vs. Mastercam 2027)

| Feature Group | Area (`mm²`) | CamCraft 0.28 (`within%` / `excess cm³`) | Mastercam 2027 OP1–OP6 (`within%` / `excess cm³`) | Physical Cause of Remaining Residual |
|---|---:|---:|---:|---|
| **`top_face`** (`Face 8`) | `7,437.16` | **`100.00%`** / `0.0000` | **`100.00%`** / `0.0000` | Clean facing to `Z20.0`. |
| **`bottom_face`** (`Face 4`) | `9,463.15` | **`100.00%`** / `0.0000` | **`100.00%`** / `0.0000` | Datum bottom at `Z0.0`. |
| **`top_chamfer`** (`Faces 3, 7, 9`) | `449.72` | **`100.00%`** / `0.0000` | `13.90%` / `0.1273` | Round 1 Mastercam omitted the 3× 1 mm top chamfers (fixed to `99.82%` in rerun). |
| **`outer_wall`** | `7,931.00` | `98.98%` / `0.0994` | `99.33%` / `0.0340` | Outer walls `100%`; residual at sharp slot roots (reduced with 1/8″ rest in finishing). |
| **`pocket_or_slot_floor`** | `1,668.72` | `98.99%` / `0.0846` | `97.97%` / `0.1694` | CamCraft cleared R5 corners with Ø6 mm; Round 1 Mastercam left R7.54 fillets with Ø10 mm. |
| **`pocket_or_slot_wall`** | `1,370.70` | `97.23%` / `0.1576` | `72.68%` / `0.3023` | Same R5 pocket-corner residual + 118° blind drill cone. |
| **`hole_wall`** | `1,847.26` | `98.83%` / `0.1009` | `98.83%` / `0.1019` | 4× Ø6.6 mm through holes `100%`; residual is 118° drill-point cone on blind hole. |
| **`blind_hole_floor`** | `39.27` | `0.26%` / `0.0298` | `0.26%` / `0.0298` | Flat CAD floor vs. 118° twist-drill tip (excluded in `excl_expected`). |

### Round 1 Viewport Captures

| Mastercam 2027 MCP (Native Viewport) | CamCraft 0.28 Rust MCP (Deviation-Colored Stock) |
|---|---|
| ![Mastercam 2027 Toolpaths](mastercam_2027_mcp/demo_bracket_toolpaths.png) | ![CamCraft 0.28 Toolpaths](camcraft_0.28/camcraft_toolpaths.png) |
