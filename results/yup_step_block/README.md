# Benchmark Part 2 · `yup_step_block` (Y-Up Orientation Trap + Shallow/Deep Pockets)

`parts/yup_step_block/yup_step_block.step` is a **100% synthetic, Apache-2.0** aluminum (`6061-T6`) benchmark part generated from [`harnesses/build_synthetic_parts.py`](../../harnesses/build_synthetic_parts.py) using FreeCAD 26.3 / OpenCascade 8.0.1.

It was created specifically to turn two major lab failure modes into an open, reproducible benchmark test:
1. **Sideways CAD orientation (`Y-up` trap):** The raw STEP spans `X=[0..100]`, `Y=[0..30]`, `Z=[0..80]` mm with the pocketed top face pointing along `+Y` (recreating the exact trap that caused `5 of 7` gouges in local-model blind rounds). Before machining, the part must be re-oriented flat onto `Z=[0..30]`, `X=[0..100]`, `Y=[0..80]` mm.
2. **Mixed shallow vs. deep pocket geometry & tool reach:** Pairs a **shallow `0.3×D` pocket** (`3 mm` deep) with a **deep `2.0×D` pocket** (`20 mm` deep for a `10 mm` cutter), a `30 mm` deep outer profile, 4× `Ø6.6 mm` through holes, and 4× `1 mm` top perimeter chamfers.

---

## Headless CamCraft 0.29 Reference Baselines (`600,000` B-Rep Samples, `±0.1 mm`)

Reproduced via [`harnesses/run_yup_step_block_ref.py`](../../harnesses/run_yup_step_block_ref.py) (`125–128 MiB` peak RAM, `0` native `verify` findings, `0` rapids into stock):

| Reference Variant | Deep `2.0×D` Pocket Strategy | Surface `±0.1 mm` | Excess / Gouge (cm³) | Cycle Estimate | Native `verify` | Headless Run Time | Receipts |
|---|---|---:|---:|---:|---|---:|---|
| **`pocket`** | 2D Pocket (`4 mm` stepdown, helical entry) | **`100.00%`** | **`0.001 / 0.001`** | **`4.26 min`** | **PASS (`0` findings)** | **`11.3 s`** | [NC](camcraft_ref/pocket/program.nc) · [Score](camcraft_ref/pocket/score.json) · [Entry](camcraft_ref/pocket/entry-0.05.json) · [Receipt](camcraft_ref/pocket/receipt.json) |
| **`hybrid_hsm`** | 2D Adaptive (`20 mm` full-depth, `10%` `optimal_load`, `2800 mm/min`, no finish contour) | `97.41%` | `0.501 / 0.000` | `5.17 min` | **PASS (`0` findings)** | `67.5 s` | [NC](camcraft_ref/hybrid_hsm/program.nc) · [Score](camcraft_ref/hybrid_hsm/score.json) · [Entry](camcraft_ref/hybrid_hsm/entry-0.05.json) · [Receipt](camcraft_ref/hybrid_hsm/receipt.json) |

### What These Two Reference Runs Demonstrate Publicly
1. **Re-orienting `Y-up → Z-up` cleanly hits `100.00%` B-rep conformance:** Rotating `+90°` about X and shifting `+80 mm` in Y maps the sideways STEP cleanly onto `X=[0..100], Y=[0..80], Z=[0..30]` (`100.00%` within `±0.1 mm`, `0.00%` gouge).
2. **CamCraft's machine-limit gate works in practice:** Trying to feed the `2D Adaptive` helix at `3800 mm/min` was automatically blocked by CamCraft's `post_gate` against the default 3-axis VMC's `3000 mm/min` Z-axis ceiling; lowering feed to `2800 mm/min` passed cleanly.
3. **Adaptive roughing needs a finish wall pass (and suffers on compact pockets):** On this `36 × 40 mm` deep pocket, `2D Adaptive` alone left `2.59%` excess area (`0.501 cm³` corner cusps) and ran slower than multi-step `2D Pocket` (`5.17` vs `4.26 min`) — confirming why strategy selection depends on pocket volume, machine limits, and upstream engagement behavior ([`NeoTech/Camcraft#5671`](https://github.com/NeoTech/Camcraft/issues/5671)).

---

## Autonomous AI Agent Runs on `yup_step_block`

| Model | Outcome | Turns / MCP Calls | Wall Time | Failure Mode | Receipts |
|---|---|---:|---:|---|---|
| **`bolt/nemotron-3.5-bolt-e4b`** (4B local, 8 GB VRAM) | Timeout (`0` ops posted) | `41` / `21` (`5` err) | `723 s` | Imported STEP & attempted `align_model_to_z_plane`, hit context compaction, `verify` refused empty setup (`no operations to post`) | [Receipt](agent_mcp/bolt_nemotron-3.5-bolt-e4b/receipt.json) · [Trace](agent_mcp/bolt_nemotron-3.5-bolt-e4b/tool_trace_summary.json) |

*(OpenCode's free tier reached its account usage cap right after completing the 10-model `demo_bracket` marathon; frontier/free OpenCode runs on `yup_step_block` can be added directly with the command below once quota resets.)*

## Reproduce

```bash
# 1. Regenerate the synthetic Y-up STEP part (FreeCAD 26.3 / OCCT)
FreeCADCmd harnesses/build_synthetic_parts.py

# 2. Run the headless CamCraft 0.29 pocket vs. adaptive reference A/B
python harnesses/run_yup_step_block_ref.py --camcraft-cli /path/to/camcraft-cli.exe

# 3. Benchmark any OpenCode model live on yup_step_block
python harnesses/run_opencode_camcraft_bench.py \
  --part yup_step_block \
  --camcraft-cli /path/to/camcraft-cli.exe \
  --models opencode/deepseek-v4.1-flash-free opencode/hy4-flash-free
```
