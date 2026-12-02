# cam-mcp-benchmark

Reproducible 3-arm CNC CAM MCP benchmark on the open MIT **`demo_bracket.step`** (`120 × 80 × 20 mm`, AL6061-T6, starting blank `[-2, -2, 0] .. [122, 82, 21] mm`), evaluated under **one identical geometric verifier**: MillBill's exact 600,000-point B-rep swept-volume scorer (`tol = ±0.1 mm`, `arc_tol = 0.0005 mm`, `rapids = cut`).

## Headline 3-Way Comparison (`demo_bracket.step`, 600,000 B-Rep Samples, ±0.1 mm)

| Arm | Within `±0.1 mm` | Excl. Drill Cones | Excess Area / Vol | Gouge Area / Vol | Cycle Time | Independent `nc_check` | Wall Time / Peak RSS |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Arm 1: MillBill** *(FreeCAD, saved best)* | `90.63%` *(4B: `88.84%`)* | `90.76%` | `8.87%` / `27.624 cm³` | `0.50%` / `0.030 cm³` | `6.03–6.33 min` | — | `1187.7 s` *(18 LLM calls)* |
| **Arm 2: CamCraft 0.28 Rust MCP** *(7 ops: OP1–OP6 + OP8 chamfer)* | **`99.35%`** | **`99.48%`** | **`0.65%`** / **`0.472 cm³`** | **`0.00%`** / `0.003 cm³` | `3.68 min` | `12 err* / 0 warn` | **`4.40 s`** / **`171 MiB`** |
| **Arm 3: Mastercam 2027 MCP** *(OP1–OP6 MillBill-std, no chamfer yet)* | **`96.99%`** *(+OP7 thread: `96.05%`)* | **`97.12%`** | `3.01%` / `0.765 cm³` | **`0.00%`** / `0.004 cm³` | **`3.14 min`** *(`2.67` MC27)* | **`0 err / 0 warn`** | `8.44 s` / `1.60 GiB` |

*\*CamCraft `nc_check` flags 12 zero-clearance `G0` plunges to already-faced `Z20.0` and already-cleared pocket/slot floors (`Z16–20`); all 12 are physically collision-free in the swept stock (`0.00%` gouge under `rapids=True`), whereas Mastercam's post maintains a `22.0 mm` R-plane above raw stock `Z21.0` (`0` errors, `0` warnings).*

## Visual Evidence

| Mastercam 2027 MCP (7 Ops, Native Viewport) | CamCraft 0.28 Rust MCP (Deviation-Colored Stock + Toolpaths) |
|---|---|
| ![Mastercam 2027 Toolpaths](results/demo_bracket/mastercam_2027_mcp/demo_bracket_toolpaths.png) | ![CamCraft 0.28 Toolpaths](results/demo_bracket/camcraft_0.28/camcraft_toolpaths.png) |

## Transparency Notes (Operation Scope & Real Catches)

1. **Same part, same blank, same scorer:** Every arm cuts `parts/demo_bracket/demo_bracket.step` from `[-2, -2, 0] .. [122, 82, 21] mm` and is scored on the identical `600,000` B-rep surface points at `±0.1 mm`.
2. **Operation scope differences (documented honestly, not hidden):**
   - **Arm 3 (Mastercam 2027)** posted `OP1–OP7` (Face, Closed Pocket, Open Slot, Outer Contour, 4× Ø6.6 mm Thru Drill, 2× Ø5.0 mm Blind Drill, 2× M6×1.0 Thread Mill with `G41 D6` wear comp) **without** the 1 mm top outer chamfer (`Faces 3, 7, 9`, `1.28%` of part area). Adding the chamfer and switching pocket finish from Ø10 mm to Ø6 mm accounts for nearly all of the `2.36 pp` gap vs. Arm 2.
   - **Arm 2 (CamCraft 0.28)** automatically found the closed pocket, open slot, and both flat-bottom blind holes via `detect_pockets`, and found all 3× 1 mm top outer chamfers via `list_features` (cutting them to **`100.00%`** within ±0.1 mm), while `detect_holes` returned `0` on this tessellated STEP (so the harness falls back to `parts/demo_bracket/spec.json` hole positions). Its strict built-in `verify` gate caught a shank collision on a `4.0 mm` thread-mill shank (fixed to `2.8 mm`) and then held `OP7` M6×1.0 thread milling because `demo_bracket.step` models unthreaded Ø5.0 mm tap-drill cylinders rather than helical thread crests; posting proceeded cleanly once `OP7` was removed (`verify.ok == true`, `0` gouges).
   - **Arm 1 (MillBill)** ran autonomously with local LLMs (including chamfering and rest finishing) but left undrilled hole material across `F01–F06`, producing `27.624–29.936 cm³` excess.
3. **Header path scrubbing:** Only two parenthesized local file-path comment lines in `results/demo_bracket/mastercam_2027_mcp/demo_bracket.NC` were scrubbed to relative filenames; zero G-code motion blocks were altered.

## Quick-Start Reproduce

```bash
# 1. Run Arm 2 (CamCraft Rust MCP) end-to-end and score with MillBill 600k exact verifier:
python harnesses/run_camcraft_mcp.py \
  --camcraft-cli /path/to/camcraft-cli \
  --step parts/demo_bracket/demo_bracket.step \
  --millbill-src /path/to/millbill/src \
  --out-dir out/camcraft_run

# 2. Score any posted NC program with MillBill's exact 600k-point swept-volume verifier:
python harnesses/score_nc_millbill_exact.py \
  --nc results/demo_bracket/mastercam_2027_mcp/demo_bracket.NC \
  --step parts/demo_bracket/demo_bracket.step \
  --millbill-src /path/to/millbill/src \
  --out-dir out/mc27_score

# 3. Evaluate any cut-stock STL against a STEP B-rep (includes --self-test):
python harnesses/eval_stl_vs_step.py \
  --stl out/cut_stock.stl \
  --step parts/demo_bracket/demo_bracket.step \
  --stl-units mm \
  --tol-mm 0.1
```

## Repository Layout

- `parts/demo_bracket/` — MIT `demo_bracket.step` CAD fixture and machine-readable `spec.json`.
- `harnesses/` — Portable CLI harnesses (`run_camcraft_mcp.py`, `score_nc_millbill_exact.py`, `eval_stl_vs_step.py`).
- `results/demo_bracket/` — Full audited comparison (`comparison.md`), MillBill summary, CamCraft 0.28 posted NC/JSON/PNGs, and Mastercam 2027 posted NC/JSON/PNGs.
- `docs/` — Architecture & engineering notes (`camcraft-mcp-and-adaptations.md`, `mastercam-2027-net10-sdk-notes.md`).

## License & Credits

Licensed under **Apache-2.0** (see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE)). Full credit to:
- **MillBill** (`kulibinai/millbill`, MIT, Savrasov et al., arXiv:2611.22565) for `demo_bracket.step` and the exact 600,000-point B-rep swept-volume evaluation methodology.
- **CamCraft** (`NeoTech/Camcraft`, Apache-2.0) for the headless Rust CAM kernel and 158-tool MCP server.
- **FunSize77/MastercamMCP** (MIT) and **Praket7/mastercam-mcp** (Apache-2.0) for Mastercam MCP bridge and safety-layer foundations.
