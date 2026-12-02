# 3-Way Benchmark Analysis: `demo_bracket.step`

All three arms were scored under **one identical geometric evaluator**: MillBill's exact 600,000-point B-rep swept-volume scorer (`verify.surface_metric` + `exact.workpiece`), using the identical `demo_bracket.step` B-rep sample set, identical starting blank `[-2, -2, 0] .. [122, 82, 21] mm`, `tol = ±0.1 mm`, `arc_tol = 0.0005 mm`, and `rapids = cut`.

## 1. Summary Table

| Metric | Arm 1: MillBill (Best Saved) | Arm 1b: MillBill (4B Parallel) | Arm 2: CamCraft 0.28 Rust MCP | Arm 3: Mastercam 2027 MCP (OP1–OP6) | Arm 3b: Mastercam 2027 MCP (OP1–OP7 incl. T6) |
|---|---:|---:|---:|---:|---:|
| **`surface_within_tol_pct`** | `90.63%` | `88.84%` | **`99.35%`** | `96.99%` | `96.05%` |
| **`surface_within_tol_pct_excl_expected`** | `90.76%` | `88.97%` | **`99.48%`** | `97.12%` | `96.18%` |
| **`band_pct` (`1.0–1.05× tol`)** | `0.03%` | `0.02%` | **`0.00%`** | `0.02%` | `0.02%` |
| **`excess_area_pct`** | `8.87%` | `11.16%` | **`0.65%`** | `3.01%` | `2.99%` |
| **`gouge_area_pct`** | `0.50%` | `0.00%` | **`0.00%`** | **`0.00%`** | `0.96%`* |
| **`excess_cm3`** | `27.624–29.696` | `29.936` | **`0.472`** | `0.765` | `0.760` |
| **`gouge_cm3`** | `0.030` | `0.001` | **`0.003`** | `0.004` | `0.193`* |
| **G-code Parse Warnings** | — | — | **`0`** | **`0`** | **`0`** |
| **Cycle Time (`gcode.cycle_time_min`)** | `6.03–6.33 min` | `5.86 min` | `3.68 min` | **`3.14 min`** (`2.67` live) | **`3.14 min`** |
| **Independent `nc_check`** | — | — | `12 err / 0 warn`** | **`0 err / 0 warn`** | **`0 err / 0 warn`** |
| **Wall Time / Peak RSS** | `1187.7 s` | — | **`4.40 s` / `171 MiB`** | `8.44 s` / `1.60 GiB` | `8.44 s` / `1.60 GiB` |

*\*Intentional `0.500 mm` radial M6×1.0 thread cut (`(6.0 - 5.0)/2`) inside the two unthreaded Ø5.0 mm CAD holes (`Face 18` and `Face 20`).*
*\*\*Zero-clearance `G0` plunges to already-faced `Z20.0` and already-cleared pocket/slot floors (`Z16–20`); `0.00%` physical gouge under `rapids=True`.*

## 2. Per-Feature Residual Breakdown (Arm 2 vs. Arm 3)

| Feature Group | Area (`mm²`) | CamCraft 0.28 (`within%` / `excess cm³`) | Mastercam 2027 OP1–OP6 (`within%` / `excess cm³`) | Physical Cause of Remaining Residual |
|---|---:|---:|---:|---|
| **`top_face` (`Face 8`)** | `7437.16` | **`100.00%`** / `0.0000` | **`100.00%`** / `0.0000` | Clean facing to `Z20.0`. |
| **`bottom_face` (`Face 4`)** | `9463.15` | **`100.00%`** / `0.0000` | **`100.00%`** / `0.0000` | Datum bottom at `Z0.0`. |
| **`top_chamfer` (`Faces 3, 7, 9`)** | `449.72` | **`100.00%`** / `0.0000` | `13.90%` / `0.1273` | CamCraft ran `OP8` 2D Chamfer; Mastercam Round 1 omitted the chamfer (`1.28%` of part area). |
| **`outer_wall` (`Faces 1, 2, 5, 6, 14, 16`)** | `7931.00` | `98.98%` / `0.0994` | `99.33%` / `0.0340` | Outer walls `100%`; tiny residual is on `Faces 14, 16` where the `R3` endmill meets sharp slot corners. |
| **`pocket_or_slot_floor` (`Faces 15, 31`)** | `1668.72` | `98.99%` / `0.0846` | `97.97%` / `0.1694` | CamCraft cleared `R5` pocket corners cleanly with Ø6 mm; Mastercam's Ø10 mm pocket left `R7.54 mm` corner fillets. |
| **`pocket_or_slot_wall` (`Faces 17–19, 21–28`)** | `1370.70` | `97.23%` / `0.1576` | `72.68%` / `0.3023` | Same: Ø6 mm vs. Ø10 mm on `F09` `R5` corners + blind-hole cone on `Face 18`. |
| **`hole_wall` (`Faces 10–13, 20`)** | `1847.26` | `98.83%` / `0.1009` | `98.83%` / `0.1019` | All 4× Ø6.6 mm through holes are `100%`; residual is strictly the `1.50 mm` 118° drill-point cone on blind hole `F03`. |
| **`blind_hole_floor` (`Faces 29, 30`)** | `39.27` | `0.26%` / `0.0298` | `0.26%` / `0.0298` | Flat CAD bottom vs. 118° twist-drill tip (accounted for in `excl_expected`). |

## 3. Real Engineering Catches Across All Three Arms

- **Arm 1 (MillBill):** Autonomous LLM planning + FreeCAD CAM achieved `90.63%` with chamfering and rest finishing, but dropped hole operations on `F01–F06`, leaving `27.6–29.9 cm³` of excess stock and `0.50%` gouge on the best runs.
- **Arm 2 (CamCraft 0.28 Rust MCP):**
  - *Strengths:* Sub-5-second headless execution (`4.40 s`), tiny memory footprint (`171 MiB` peak RSS), automatic closed-pocket / open-slot / flat-bottom-blind-hole discovery via `detect_pockets` and 3× 1 mm top outer chamfer discovery via `list_features`, real stock-aware pre-drill verification (caught both an undrilled minor bore and a `4.0 mm` shank collision on `OP7`), and `99.35%` (`99.48%` excl. drill cones) geometric accuracy with `100.00%` on the 3 top chamfers.
  - *Honest catches:* (1) `detect_holes` returned `0` on this tessellated STEP (even though `detect_pockets` found both flat-bottom blind holes as circular pockets), so `harnesses/run_camcraft_mcp.py` falls back to `parts/demo_bracket/spec.json` hole positions. (2) Its strict `verify` gate blocks posting a thread mill against an unthreaded CAD hole (good safety default, though it requires an explicit thread-allowance override to post threaded holes). (3) Its Haas post emitted 12 zero-clearance `G0` plunges directly to `Z20.0` (faced top) and `Z16–19` (prior pocket floors) without a `2 mm` R-plane standoff — safe in swept stock (`0.00%` gouge), but flagged as 12 errors by independent `nc_check(stock_top_z=21.0)`.
- **Arm 3 (Mastercam 2027 MCP):**
  - *Strengths:* Production-ready Fanuc/Haas NC (`0` errors, `0` warnings in `nc_check`, full `R=22.0 mm` feed plane above raw stock), fastest cycle time (`2.67 min` Mastercam live / `3.14 min` MillBill estimator), genuine `G41 D6` wear-compensated helical M6×1.0 thread milling verified to exact `0.500 mm` radial engagement, and `96.99%` (`97.12%` excl. drill cones) on `OP1–OP6` even without the chamfer.
  - *Honest catches:* (1) Requires full Mastercam 2027 desktop + HASP seat (`1.60 GiB` RSS vs. `171 MiB` headless Rust). (2) Round 1 omitted the 1 mm top outer chamfer (`-1.28 pp`) and used a Ø10 mm endmill with default corner rounding on `F09` `R5` pocket corners (`-0.83 pp`). (3) Header comments in the public `demo_bracket.NC` copy had two local path lines scrubbed to relative filenames; all G-code motion blocks are byte-for-byte unmodified.
