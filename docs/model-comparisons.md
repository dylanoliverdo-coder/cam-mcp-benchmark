# AI Model Comparisons in CAM Workflows

One of the central questions behind this benchmark is practical: **how well can today's free, open-weight, local, and frontier models actually drive a live CAM kernel from `STEP` to verified G-code — and where do they still break?**

We now evaluate models across **five layers** of CAM automation, starting with our **live 10-model autonomous CamCraft MCP benchmark** on `demo_bracket.step`.

---

## 1. Live 10-Model Autonomous CamCraft 0.29 MCP Benchmark (`demo_bracket.step`)

Every model below received the exact same prompt ([`harnesses/agent_mcp_prompt.md`](../harnesses/agent_mcp_prompt.md)) inside an isolated workspace with **no bash and no file-write access**, forcing it to drive headless **CamCraft 0.29 MCP (`158` tools)** directly from `demo_bracket.step` + `spec.json` within a 12-minute cap (`$0.00` spend across all 10 models).

![Live 10-model autonomous CamCraft 0.29 MCP leaderboard](../assets/charts/live_agent_mcp_leaderboard.png)

| Model | Outcome | Surface `±0.1 mm` | Excl. Drill Cones | Excess / Gouge (cm³) | Cycle Time | Entry Replay (`0.05 mm`) | Turns / MCP Calls | Wall Time |
|---|---|---:|---:|---:|---:|---|---:|---:|
| **`opencode/deepseek-v4.1-flash-free`** | **Posted (9 ops)** | **`99.47%`** | **`99.61%`** | **`0.319 / 0.003`** | `6.96 min` | `0` rapids · `7` axial plunges | `55` / `48` | `573 s` |
| **`opencode/hy4-flash-free`** | **Posted (7 ops)** | **`99.35%`** | **`99.48%`** | `0.472 / 0.003` | `7.06 min` | `0` rapids · `7` axial plunges | `43` / `88` | **`322 s`** |
| **`opencode/seaglass-alpha-free`** | Partial NC (3 ops) | `66.25%` | `66.39%` | `47.548 / 0.000` | `1.60 min` | `0` rapids · `4` axial plunges | `93` / `135` | `722 s` |
| **`opencode/flint-40b-free`** | **Blocked by `verify`** | — | — | — | — | Caught `OuterProfile` gouge (move 24) | `21` / `23` | `726 s` |
| **`opencode/nemotron-3.5-super-vl-free`** | Saved 7-op `.camproj` | — | — | — | — | Timed out on latency before `verify`/`post` | `6` / `3` | `722 s` |
| **`opencode/nemotron-3.5-lightning-free`** | Setup-switch loop | — | — | — | — | `post_gate` refused empty active setup | `81` / `171` | `728 s` |
| **`opencode/iceman-free`** | Timeout (tools + 8 ops) | — | — | — | — | Hit 12m cap before `verify`/`post` | `15` / `42` | `723 s` |
| **`opencode/subq-savant-1.4-free`** | Timeout (setup phase) | — | — | — | — | Hit 12m cap on WCS/stock/features | `31` / `44` | `723 s` |
| **`opencode/big-pickle`** | Timeout (tools + 5 ops) | — | — | — | — | Hit 12m cap before `verify`/`post` | `26` / `43` | `724 s` |
| **`bolt/nemotron-3.5-bolt-e4b`** (4B local) | Ungrounded claim | — | — | — | — | Claimed verified & done with 0 posted NC | `18` / `13` | `194 s` |

**Key findings from the live 10-model run:**
- **Zero-cost autonomous CAM works on prismatic parts:** `DeepSeek V4.1 Flash` (`99.47%`) and `HY4 Flash` (`99.35%`) both autonomously imported the STEP, defined tools, generated all operations including all 3 modeled chamfers (`100.00%`), self-repaired tool/parameter errors, verified, and posted clean NC at `$0.00` cost.
- **Built-in CAM safety rails caught real failures:** CamCraft's `verify` gate blocked `Flint 40B`'s gouging contour before posting and blocked `Nemotron 3.5 Lightning`'s empty-setup post.
- **Layered verification still matters:** Both `99.4%+` winners still had `7` small endmill axial stepdowns (`0.045–0.12 mm³`) caught only by our independent `0.05 mm` ordered stock-entry replay — proving built-in CAM verification and independent entry replay complement each other.

→ Full receipts, NC programs, scores, and traces: [`results/demo_bracket/agent_mcp/README.md`](../results/demo_bracket/agent_mcp/README.md)

---

## 2. Structured Shop & MillBill Pipelines vs. Multi-Part Blind Lab Runs

![AI model comparison across structured pipelines and blind autonomous CAM](../assets/charts/ai_model_comparison.png)

> **Pattern across all evaluations:** On structured pipelines where geometry and stock are extracted upfront, a **4B local model (`Bolt E4B`, 8 GB VRAM)** matches `35B+` and frontier models (`96–99%`). On unguided 3D CAM programming, larger models with strong multi-step tool-use (`DeepSeek V4.1 Flash`, `HY4 Flash`, `Claude Opus 5.5`) separate sharply from smaller models.

### A. Open Benchmark (`demo_bracket.step` via MillBill / FreeCAD)

Archived in [`results/demo_bracket/millbill/summary.json`](../results/demo_bracket/millbill/summary.json) (600,000-point B-rep scorer at `±0.1 mm`):

| Model | Mode | Surface within `±0.1 mm` | Excl. Drill Cones | Excess Volume | Cycle Estimate | Wall Time | LLM Calls |
|---|---|---:|---:|---:|---:|---:|---:|
| `nemotron-3.5-bolt-e4b` | Deterministic plan | `90.63%` | `90.76%` | `27.62 cm³` | `6.33 min` | `121.1 s` | `2` |
| `nemotron-3.5-bolt-e4b` | Parallel | `88.84%` | `88.97%` | `29.94 cm³` | `5.86 min` | `405.5 s` | `15` |
| `inkling-2-mini` (run 1) | Parallel | `90.63%` | `90.76%` | `27.62 cm³` | `6.05 min` | `1,545.3 s` | `19` |
| `inkling-2-mini` (run 2) | Parallel | `90.63%` | `90.76%` | `29.70 cm³` | `6.03 min` | `1,187.7 s` | `19` |

### B. Four-Model Open-Weight Comparison (3 Multi-Setup Parts, MillBill + FreeCAD)

Aggregate anonymized surface accuracy (`±0.1 mm` B-rep match):

| Model | Part A | Part B | Part C | 3-Part Mean | Safety Flags | Cutting-Data Notes |
|---|---:|---:|---:|---:|---:|---|
| **Inkling 2 Mini** | `96.40%` | `99.87%` | `99.88%` | **`98.72%`** | `0` | 2 cutting-data flags on Part B |
| **DeepSeek V4 Flash** | `96.03%` | `99.94%` | `99.88%` | **`98.62%`** | `0` | Clean |
| **Nemotron 3.5 Bolt E4B** (4B local) | `95.93%` | `99.90%` | `99.88%` | **`98.57%`** | `0` | Clean |
| **Qwen 3.6 35B** | `95.70%` | `99.93%` | `99.88%` | **`98.50%`** | `0` | 8 feeds/speeds out of range |

### C. Structured Shop Workflows & Machining Q&A

| Evaluation | Model | Score | Notes |
|---|---|---:|---|
| **63-Pack Process Sheets** (G6 rule) | `Bolt E4B` (4B local, thinking ON) | **`61 / 63` (96.8%)** | 2/63 unpassable due to pack source data |
| **63-Pack Process Sheets** (G6 rule) | `ERNIE` | **`61 / 63` (96.8%)** | Tied at ceiling |
| **63-Pack Process Sheets** (G6 rule) | `GPT-6 Luna` | `60 / 63` (95.2%) | 1 miss |
| **Machining Q&A** (107 questions, 2 samples) | `Bolt E4B` (thinking ON) | **`101, 104 / 107` (95.8%)** | +14 pp gain from test-time thinking |
| **Machining Q&A** (107 questions, 2 samples) | `Bolt E4B` (thinking OFF) | `91, 84 / 107` (81.8%) | Baseline without thinking |

### D. Blind Multi-Part Autonomous CAM (`STEP + Print → Posted NC`, Dec 4–7 Lab Runs)

| Agent & CAM Backend | Clean NC Posted | Geometry Pass (0 Gouges) | Cost / Speed | Main Failure Modes Observed |
|---|---:|---:|---|---|
| **Claude Opus 5.5** (Mastercam 2027 MCP) | **`3 / 3` (100%)** | **`100.00%`** surface, `0` gouges on first scored pass | `21.6 min / $11.57` (r03) → **`12 min / $5.01`**, `0` tool errors (r06) | Self-repaired 4 post faults (reversed chain, negative R plane, side-plane drill Y, op names) |
| **Bolt E4B** — Pre-fix baseline | `0 / 6` CamCraft · `0 / 3` Mastercam | `0%` | — | Dominated by harness faults: solid-only `NoChains`, text tool calls, missing post assets |
| **Bolt E4B** — Mastercam 2027 MCP (Dec 5–6) | **`3 / 3` (100%)** (`258` real tool calls) | **`0 / 18`** dev panel (`4 / 18` gate pass) | 15–30 min/part | **7 gouges (5 of 7 from parts modeled sideways Y-up)** where Y was misread as Z height |
| **Bolt E4B** — CamCraft MCP (Dec 7, slot 6) | **`3 / 3` (100%)** (`0` harness faults) | **`0 / 3`** | **`11 min`** total (3 parts) | Pure model-level misses: e.g., faced top only and skipped a `2.3 mm` pocket |
