# CAM MCP Benchmark

**An open, geometry-verified benchmark for headless open-source CAM ([CamCraft](https://github.com/NeoTech/Camcraft)), desktop production CAM (Mastercam 2027), FreeCAD CAM, and the AI models trying to drive them.**

Every program in this repository is posted to real G-code and verified independently against the original STEP using **600,000-point swept-volume B-rep scoring (`±0.1 mm`)** plus an **ordered cutter-vs-remaining-stock replay** — because static G-code checkers pass programs that miss real features.

---

## The Short Story: Automatic vs. Manual Transmission

This isn't a "which CAM is better" cage match. Running headless **CamCraft** alongside **Mastercam 2027** on the same parts made their complementary roles obvious:

- **Headless CamCraft is like a modern automatic with active safety rails.** It runs from a CLI/MCP server in **`4.4 s`** and **`171 MiB` RAM** with no GUI and no license dongle, reproduces posted NC byte-for-byte, and enforces a strict built-in stock and shank verifier before posting. For an AI agent or automated planning loop, it is the faster, safer way to get from `STEP` to verified toolpaths.
- **Mastercam 2027 is like a manual transmission.** It hands the driver deep control over every chain direction, tangent lead, open-chain wear offset (`G41/G42`), and cycle-time optimization (`3.12–4.54 min`). For an autonomous agent, it's easier to stall or miss a feature silently — **but when a part gets tricky or cycle time matters on the floor, a skilled programmer with manual control can extract better performance.**
- **Together is the point:** We used headless CamCraft to work out and verify the full 16-operation process plan without tying up a licensed seat, then transferred that route to a licensed Mastercam 2027 seat at the shop (`99.40%` surface match, `4.99 min`, `0` plunges or rapids into stock).

![Headless CamCraft and Mastercam 2027 executive scorecard](assets/charts/camcraft_vs_mastercam_scorecard.png)

---

## At a Glance: Where Each System Shines

| Dimension | Headless CamCraft (Rust MCP) | Mastercam 2027 (Desktop + MCP) | FreeCAD 26.3 (Open Control) |
|---|---|---|---|
| **Geometric accuracy** (`demo_bracket.step`, `±0.1 mm`) | **`99.57%`** air-entry · **`99.47%`** finishing | **`99.56%`** air-entry · **`99.40%`** finishing | **`99.56%`** air-entry · **`99.48%`** finishing |
| **Runtime footprint** | **`4.4 s` · `171 MiB` RAM** (headless, parallelizable) | `8.4 s` · `1.60 GiB` RAM (Windows GUI + HASP dongle) | `121.1 s` (via MillBill pipeline) |
| **Posted cycle time** (standard inch, finishing + M6 threads) | `8.02 min` · `14.25 min` threaded¹ | **`4.04 min` · `4.54 min` threaded** | `4.87 min` · `5.41 min` threaded |
| **Built-in safety verification** | Strict pre-post stock & shank verifier (blocks collisions before posting) | Relies on programmer / external verification (Round 1 posted with `0` static warnings while missing 3 chamfers) | Requires custom post + external verification |
| **Cutter comp & open-chain leads** | Closed air-guide workaround with straight leads on the open slot | **Native `G41` wear comp + `60°` tangent arc leads** on open chains | Native centerline + custom LinuxCNC wear post (`60°` tangent arcs) |
| **Best role today** | **Autonomous AI agents**, headless batch planning, fast parallel simulation | **Shop-floor production**, tight cycle times, complex manual control | Open-source baseline & custom post experiments |

*¹ CamCraft's longer threaded cycle time (`+6.2 min`) comes from a conservative `3.28 ipm` thread-milling feedrate (vs. Mastercam's `13.78 ipm`) and finer pocket stepovers — not a kernel limitation.*

---

## 1. Head-to-Head on `demo_bracket.step` (Standard Inch Tooling)

**The part:** A public `120 × 80 × 20 mm` `6061-T6` aluminum bracket from [MillBill](https://github.com/kulibinai/millbill) (`+2 mm` stock per side, `+1 mm` top) with a faced top, `50 × 30 × 8 mm` R5 closed pocket, `25 × 8 × 6 mm` square-root open slot, four `Ø6.6 mm` through holes, two `M6×1.0` blind threaded bores (one intersected by the open slot), and three `1 mm` modeled top chamfers. ([Part specification](parts/demo_bracket/spec.json))

### Why Swept-Volume Scoring Matters
In Round 1, our first Mastercam 2027 MCP post passed static G-code verification with **zero errors and zero warnings** — yet missed all three modeled top chamfers (`13.90%` within tolerance across the chamfer faces) and left material in all four R5 pocket corners. Swept-volume B-rep scoring caught both misses immediately, and an operator-assisted rerun brought the chamfers to **`99.82%`**. ([Round 1 vs. operator-assisted breakdown](results/demo_bracket/mastercam_2027_operator_assisted/README.md#what-changed-from-the-first-mcp-post))

### Standard-Inch Results (12 Matched Posts + Dec 3 Shop Transfer)

Every program below passed **ordered cutter-vs-remaining-stock replay** at `0.10 mm` and `0.05 mm` XY resolution with **0 endmill plunges and 0 rapids into stock**.

| Program Variant | CamCraft 0.29 Fork | FreeCAD 26.3 | Mastercam 2027 |
|---|---:|---:|---:|
| **Air-entry** (helical pocket, open-air slot entry) | `99.57%` · `4.38 min` | `99.56%` · `3.29 min` | `99.56%` · **`3.12 min`** |
| **Air-entry + M6×1 threads** | `99.57%` · `10.60 min` | `99.56%` · `3.83 min` | `99.56%` · **`3.61 min`** |
| **Shop finishing** (separate finish passes, slot wear comp, 1/8″ root rest, edge breaks) | `99.47%` · `8.02 min` | `99.48%` · `4.87 min` | `99.48%` · **`4.04 min`** |
| **Shop finishing + M6×1 threads** | `99.47%` · `14.25 min` | `99.48%` · `5.41 min` | `99.40%` · **`4.54 min`** |
| **Dec 3 shop transfer** *(CamCraft plan → licensed Mastercam seat)* | — | — | **`99.40%` · `4.99 min`** (`99.53%` excl. breaks) |

*Why do the "Shop finishing" rows score `99.40–99.48%` vs. `99.56–99.57%` for Air-entry? Because the finishing programs add intentional `.010″` deburr edge breaks on unmodeled edges, which the raw CAD STEP scorer counts as minor surface removal (`99.53%` excluding edge breaks). For threaded runs, cycle time includes threading while the standard geometry score excludes the thread-mill sweep into unthreaded Ø5 mm tap-drill CAD cylinders.*

### Visual Proof: Where Lead Geometry & Cutter Comp Differ

On the outside profile, all three systems matched Mastercam's `90°` tangent lead-in/out across 36 cutting laps within `.0001″`. Where they still diverge is on the **open slot**: Mastercam and FreeCAD roll in on `60°` tangent arcs with wear compensation (`G41`), whereas CamCraft refused wear comp on the open 3-sided chain and required a closed guide extended into air with straight leads:

![Open slot wall finish and 1/8-inch root rest finish across CamCraft, FreeCAD, and Mastercam](results/demo_bracket/profile_leads_inch/slot-finish-detail.png)

*Full per-run receipts, NC hashes, outside-profile arc overlays, and LinuxCNC wear-register tests live in [`results/demo_bracket/comparison.md`](results/demo_bracket/comparison.md) and [`results/demo_bracket/profile_leads_inch/README.md`](results/demo_bracket/profile_leads_inch/README.md).*

---

## 2. Weekend Lab Findings (Dec 4–7): Strategy Physics & Automation Hardening

Moving beyond one bracket, our December 4–7 lab sprint focused on two practical questions: **how CAM strategy choices behave under real cutting physics**, and **what it takes to harden desktop Mastercam automation**.

![Area clearing by depth in headless CamCraft](assets/charts/weekend_strategy_depth_ab.png)

- **Depth-keyed area clearing (6061-T6, 12.7 mm 3-flute):**
  - **Shallow pockets (`<0.5×D`, tested at `0.24×D` / 3.03 mm):** Conventional 2D Pocket (`25% ae`) ran in **`3.7 min`** vs. **`15.5–21.9 min`** for Adaptive (**`4.2×` faster**; confirmed on a synthetic plate control: `3.7` vs `18.2–19.2 min`).
  - **Deep pockets (`>1×D`, tested at `2.1×D` / 26.7 mm):** Tuned HSM Adaptive (`2×D` stepdown, `10% ae`, chip-thinned) ran in **`98.0 min`** vs. **`210.7 min`** for 2D Pocket (**`2.15×` faster**) and **`334.0 min`** for CamCraft's default Adaptive (**`3.4×` faster**).
- **Engagement simulation caught a real kernel bug:** Running a `0.25 mm` in-process heightmap check showed CamCraft's 2D Adaptive cutting at ~1/3 of its requested `optimal_load` while spiking to `145–180°` radial engagement at helix-bore breakout — filed upstream with a synthetic reproducer as [`NeoTech/Camcraft#5671`](https://github.com/NeoTech/Camcraft/issues/5671).
- **Mastercam 2027 MCP bridge hardening:**
  - Replaced brittle solid-edge boundary chaining with vendored **Clipper2** (`create_edge_curves` v1.0.8: `37/37` native checks, `172/172` fault injections, `0` crashes), eliminating `NoChains` failures on solid-only STEP files.
  - Fixed Mastercam host startup crashes (`ucrtbase 0xc0000409`: **`4/10` → `0/10` crashes** across read-only and post cycles) and Code Expert popup leaks (`10/10` → `0` left open).

→ Full write-up and tables: [`docs/roadmap-and-weekend-findings.md`](docs/roadmap-and-weekend-findings.md)

---

## 3. AI Model Comparisons: Live 10-Model CamCraft MCP Leaderboard & Lab Benchmarks

We ran **10 live models** (`9` free models via OpenCode at `$0.00` spend + local 4B `Bolt E4B`) directly against our pinned headless **CamCraft 0.29 MCP server** on `demo_bracket.step` — isolated with no bash and no file-write tools, 12-minute cap, and independent 600k-point B-rep + ordered stock-entry scoring.

![Live 10-model autonomous CamCraft 0.29 MCP leaderboard](assets/charts/live_agent_mcp_leaderboard.png)

### Live Autonomous CamCraft MCP Highlights (`demo_bracket.step`, `$0.00` Cost)

| Model | Outcome | Surface `±0.1 mm` | Gouge | Cycle Time | Entry Replay (`0.05 mm`) | Wall Time |
|---|---|---:|---:|---:|---|---:|
| **`opencode/deepseek-v4.1-flash-free`** | **Posted (9 ops)** | **`99.47%`** (`99.61%` excl. cones) | `0.00%` | `6.96 min` | `0` rapids · `7` axial plunges | `573 s` |
| **`opencode/hy4-flash-free`** | **Posted (7 ops)** | **`99.35%`** (`99.48%` excl. cones) | `0.00%` | `7.06 min` | `0` rapids · `7` axial plunges | **`322 s`** |
| **`opencode/seaglass-alpha-free`** | Partial NC (3 ops) | `66.25%` | `0.00%` | `1.60 min` | `0` rapids · `4` axial plunges | `722 s` |
| **`opencode/flint-40b-free`** | **Blocked by `verify`** | — | — | — | CamCraft caught `OuterProfile` gouge (move 24) | `726 s` |
| **`opencode/nemotron-3.5-super-vl-free`** | Saved 7-op `.camproj` | — | — | — | Timed out on latency before `verify`/`post` | `722 s` |
| `lightning` / `iceman` / `subq-savant` / `big-pickle` | Timeout (0 posted) | — | — | — | Setup loop (`post_gate` refused) or 12m API cap | `723–728 s` |
| **`bolt/nemotron-3.5-bolt-e4b`** (4B local) | Ungrounded claim | — | — | — | Claimed verified & done with 0 posted NC | `194 s` |

- **Two free models matched hand-written CAM accuracy autonomously:** `DeepSeek V4.1 Flash` (`99.47%`, `0.319 cm³` excess) and `HY4 Flash` (`99.35%`, `5.4 min`) cut all 3 modeled chamfers to `100.00%` with `0.00%` gouge at `$0.00` cost.
- **The automatic-transmission safety rails held:** Zero gouging NC programs escaped CamCraft's `verify` gate (`Flint 40B`'s contour gouge was blocked before posting). Yet independent `0.05 mm` ordered entry replay still caught `7` small axial stepdowns (`0.045–0.12 mm³`) in both top runs — proving layered verification beats any single check.

→ Full 10-model leaderboard, posted NC files, scores & traces: [`results/demo_bracket/agent_mcp/README.md`](results/demo_bracket/agent_mcp/README.md)

### Broader Lab Model Comparisons (Structured Pipelines vs. Multi-Part Blind CAM)

![AI model comparison across structured pipelines and blind autonomous CAM](assets/charts/ai_model_comparison.png)

1. **On structured shop & CAM pipelines, a 4B local model matches `35B+` and frontier models:** `Bolt E4B` (local 4B, ~8 GB VRAM) hit **`61/63` (96.8%)** on shop process sheets (tying `ERNIE` and matching `GPT-6 Luna`'s `60/63`), landed within `0.2 pp` of `DeepSeek V4 Flash`, `Inkling 2 Mini`, and `Qwen 3.6 35B` on 3-part MillBill scoring (`98.5%–98.7%`), and jumped from `81.8%` to **`95.8%`** on machining Q&A with thinking enabled.
2. **On unguided multi-part blind CAM (`STEP + Print → Posted NC`), spatial 3D judgment is the frontier:** `Claude Opus 5.5` autonomously posted `3/3` held-out parts on Mastercam MCP (`12 min`, `$5.01`, `100.00%` surface / `0` gouges on its first scored pass), while local 4B `Bolt E4B` reached `3/3` clean posting with `0` harness faults (Dec 7) but `0/3` full-part passes (e.g., stopping after facing or misreading `Y-up` parts).

→ Full model tables & failure analysis: [`docs/model-comparisons.md`](docs/model-comparisons.md)

---

## 4. Benchmark Suite & Where Development Goes Next

This repo is evolving from a single-bracket experiment into an open multi-part suite for **headless CAM parity and autonomous CNC agents**:

- **Part 1 — `parts/demo_bracket/`** (MillBill `120 × 80 × 20 mm` bracket): 3-way CAM parity (`CamCraft` / `FreeCAD` / `Mastercam`), shop transfer proof, and the **10-model live OpenCode + CamCraft MCP leaderboard**.
- **Part 2 — `parts/yup_step_block/` (NEW, synthetic Apache-2.0):** Sideways **`Y-up` orientation trap** + **shallow (`0.3×D`) vs. deep (`2.0×D`) pockets** + `30 mm` reach test ([full results & A/B receipts](results/yup_step_block/README.md)):
  - Re-oriented CamCraft 0.29 `pocket` baseline hits **`100.00%`** within `±0.1 mm` (`0.001 cm³` excess, `4.26 min`, `11.3 s`, `0` native verify findings).
  - CamCraft `hybrid_hsm` (`2D Adaptive` roughing alone on the `2.0×D` pocket) hits `97.41%` (`0.501 cm³` wall cusps, `5.17 min`), demonstrating live why adaptive roughing needs a wall finish pass and validating CamCraft's built-in VMC Z-feed limit gate.

### Next Priorities

1. **Close the CamCraft ↔ Mastercam feature gap:** Sync our CamCraft fork to upstream `v0.29+`, upstream engagement/verification fixes (`#5267`, `#5460`, `#5671`), add open-chain `G41/G42` wear comp with tangent leads, and replace conservative threading/pocket feeds with shop-calibrated cutting data.
2. **Train small local models on real machining judgment:** Pair physics-backed strategy cards (`<0.5×D` pocket vs `>1×D` HSM adaptive) and `Y-up` orientation checks with verifiable RL/SFT rewards (`0 gouges` × `print conformance` × `cycle cost`).
3. **Add Part 3 (two-setup flip part):** Extend `harnesses/build_synthetic_parts.py` with a two-setup part testing datum transfer and in-process stock handoff, plus run more models on `yup_step_block`.
4. **Calibrate cycle times to the real floor:** Tie benchmark cycle and cost models to anonymized shop timers and live machine telemetry (MTConnect / FOCAS) so scores reflect real spindle economics.

→ Detailed roadmap: [`docs/roadmap-and-weekend-findings.md`](docs/roadmap-and-weekend-findings.md)

---

## Reproduce the Scores

Scoring any archived NC program requires **no CAM license and no LLM endpoint** — only Python and [MillBill at `a7c55e0`](https://github.com/kulibinai/millbill/tree/a7c55e0c07cdd57242d4cef32444ad0e7fa6ceec) with `FreeCADCmd 26.3`:

```bash
export MILLBILL_SRC=/path/to/millbill

# Rescore any posted NC against demo_bracket.step (600,000 B-rep samples, ±0.1 mm)
python harnesses/score_nc_millbill_exact.py \
  --nc results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/program.nc \
  --setup results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/setup.json \
  --cache-dir out/brep-samples --out-dir out/camcraft-score

# Benchmark any OpenCode model live against headless CamCraft 0.29 MCP
python harnesses/run_opencode_camcraft_bench.py \
  --camcraft-cli /path/to/camcraft-cli.exe \
  --models opencode/deepseek-v4.1-flash-free opencode/hy4-flash-free

# Regenerate the benchmark charts in assets/charts/
python harnesses/render_benchmark_charts.py
```

<details>
<summary><strong>Regenerate CamCraft runs from the pinned headless CLI binary</strong></summary>

Download the [pinned Windows x64 CamCraft fork ZIP](https://github.com/dylanoliverdo-coder/cam-mcp-benchmark/releases/download/v0.1.0/camcraft-cli-0.29.0-fork-34c077d19-win-x64.zip) (see [`results/demo_bracket/camcraft_fork/build.json`](results/demo_bracket/camcraft_fork/build.json) for SHA-256 checksums and source commit [`34c077d19`](https://github.com/dylanoliverdo-coder/Camcraft/tree/34c077d19e1d83165aec33e2d901a9b2be208104)), keep `assets/` beside `camcraft-cli.exe`, and run:

```bash
python harnesses/run_camcraft_mcp.py --air-entry --reproduce \
  --camcraft-cli /path/to/camcraft-cli.exe --out-dir out/camcraft-air-entry

python harnesses/run_camcraft_mcp.py --threaded --reproduce \
  --camcraft-cli /path/to/camcraft-cli.exe --out-dir out/camcraft-threaded
```

For the matched outside-profile leads, FreeCAD wear-comp runs, and historical Round 1 commands, see [`results/demo_bracket/profile_leads_inch/README.md`](results/demo_bracket/profile_leads_inch/README.md#reproduce) and [`results/demo_bracket/comparison.md`](results/demo_bracket/comparison.md).

</details>

---

## Repository Guide

| Path | What's Inside |
|---|---|
| [`results/demo_bracket/agent_mcp/`](results/demo_bracket/agent_mcp/README.md) | **Live 10-model CamCraft 0.29 MCP leaderboard** — posted NC, scores, stock replays & traces (`$0` spend). |
| [`docs/model-comparisons.md`](docs/model-comparisons.md) | Live 10-model MCP results + local 4B vs. 35B+ vs. frontier model evaluations across CAM workflows. |
| [`docs/roadmap-and-weekend-findings.md`](docs/roadmap-and-weekend-findings.md) | Dec 4–7 strategy physics A/B, Mastercam SDK hardening, and next development priorities. |
| [`results/demo_bracket/comparison.md`](results/demo_bracket/comparison.md) | Full cross-phase scoreboard: Dec 3 shop transfer, 12 inch posts, original tooling, and Round 1 per-feature residuals. |
| [`results/demo_bracket/profile_leads_inch/`](results/demo_bracket/profile_leads_inch/README.md) | Matched standard-inch programs, native projects, lead overlays, and LinuxCNC wear-comp checks. |
| [`results/demo_bracket/mastercam_shop_2026-12-03/`](results/demo_bracket/mastercam_shop_2026-12-03/README.md) | Licensed shop Mastercam 2027 handback archive, stock export receipts, and independent lab replay. |
| [`parts/demo_bracket/`](parts/demo_bracket/) · [`parts/yup_step_block/`](parts/yup_step_block/) | Public benchmark STEP parts: MillBill bracket + synthetic Y-up deep/shallow orientation-trap block. |
| [`results/yup_step_block/`](results/yup_step_block/README.md) | Part 2 (`yup_step_block`) CamCraft 0.29 `100.00%` pocket vs. `97.41%` adaptive A/B + local Bolt run. |
| [`harnesses/`](harnesses/) | Scoring, replay, thread/wear/lead checkers, CamCraft/FreeCAD runners, and chart generator. |
| [`.agents/skills/mastercam-cutter-comp/`](.agents/skills/mastercam-cutter-comp/SKILL.md) | Reusable agent skill for orienting Mastercam chains and checking posted wear compensation. |
| [`docs/`](docs/) | Deep technical notes: [18-step shop process plan](docs/camcraft-process-plan.md), [CamCraft fork notes](docs/camcraft-mcp-and-adaptations.md), [Mastercam 2027 .NET 10 SDK notes](docs/mastercam-2027-net10-sdk-notes.md), [FreeCAD LinuxCNC wear notes](docs/freecad-26-3-and-linuxcnc-wear-notes.md). |

---

## License & Credits

Licensed under **Apache-2.0** ([`LICENSE`](LICENSE) · [`NOTICE`](NOTICE)). Full credit to:
- **MillBill** (`kulibinai/millbill`, MIT, Savrasov et al., arXiv:2611.22565) for `demo_bracket.step` and the 600,000-point B-rep swept-volume scoring methodology.
- **CamCraft** (`NeoTech/Camcraft`, Apache-2.0) for the headless Rust CAM kernel and 158-tool MCP server.
- **FunSize77/MastercamMCP** (MIT) and **Praket7/mastercam-mcp** (Apache-2.0) for Mastercam MCP bridge foundations.
