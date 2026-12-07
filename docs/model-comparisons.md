# AI Model Comparisons in CAM Workflows

One of the central questions behind this benchmark is practical: **how much of automated CNC programming actually needs a frontier cloud model, and how much can run locally on a 4B-parameter model in 8 GB of VRAM?**

We evaluated local and frontier models across four distinct layers of CAM automation — from structured process-sheet pipelines to blind, end-to-end `STEP → posted G-code` programming.

![AI model comparison across structured pipelines and blind autonomous CAM](../assets/charts/ai_model_comparison.png)

---

## Key Takeaway

> **Small local models (`~4B` active parameters, 8 GB VRAM) already match `35B+` and frontier models on structured CAM and shop workflows (~96–99%).**
>
> **The remaining gap is spatial 3D machining judgment in blind, open-ended programming** — orienting parts correctly, recognizing when features are still uncut, and selecting strategies without hand-holding.

---

## 1. Open Public Benchmark (`demo_bracket.step` via MillBill / FreeCAD)

All four runs below are archived directly in [`results/demo_bracket/millbill/summary.json`](../results/demo_bracket/millbill/summary.json) and scored with the exact 600,000-point B-rep swept-volume evaluator at `±0.1 mm`.

| Model | Mode | Surface within `±0.1 mm` | Excl. Drill Cones | Excess Volume | Cycle Estimate | Wall Time | LLM Calls |
|---|---|---:|---:|---:|---:|---:|---:|
| `nemotron-3.5-bolt-e4b` | Deterministic plan | `90.63%` | `90.76%` | `27.62 cm³` | `6.33 min` | `121.1 s` | `2` |
| `nemotron-3.5-bolt-e4b` | Parallel | `88.84%` | `88.97%` | `29.94 cm³` | `5.86 min` | `405.5 s` | `15` |
| `inkling-2-mini` (run 1) | Parallel | `90.63%` | `90.76%` | `27.62 cm³` | `6.05 min` | `1,545.3 s` | `19` |
| `inkling-2-mini` (run 2) | Parallel | `90.63%` | `90.76%` | `29.70 cm³` | `6.03 min` | `1,187.7 s` | `19` |

**What this showed:** Swapping models inside MillBill barely moved accuracy (`88.8%–90.6%`) because the bottleneck was the CAM pipeline itself leaving hole features undrilled (`27.6 cm³` excess), not model intelligence. In parallel mode, the 4B model also dropped finishing (`88.84%`).

---

## 2. Four-Model Open-Weight Comparison (3 Multi-Setup Parts, MillBill + FreeCAD)

We ran four open/local models through the same FreeCAD-backed MillBill pipeline on three multi-feature test parts (aggregate anonymized scores, `±0.1 mm` B-rep surface match):

| Model | Part A | Part B | Part C | 3-Part Mean | Safety Flags | Cutting-Data Notes |
|---|---:|---:|---:|---:|---:|---|
| **Inkling 2 Mini** | `96.40%` | `99.87%` | `99.88%` | **`98.72%`** | `0` | 2 cutting-data flags on Part B |
| **DeepSeek V4 Flash** | `96.03%` | `99.94%` | `99.88%` | **`98.62%`** | `0` | Clean |
| **Nemotron 3.5 Bolt E4B** (4B local) | `95.93%` | `99.90%` | `99.88%` | **`98.57%`** | `0` | Clean |
| **Qwen 3.6 35B** | `95.70%` | `99.93%` | `99.88%` | **`98.50%`** | `0` | 8 feeds/speeds out of range |

**Shared harness catch across all 4 models:** Even at `95.7%–99.9%` surface accuracy, an upstream orientation/feature-recognition bug caused *every* model to rough deep cavities with `1–5 mm` end mills at `6–11×D`, producing absurd multi-thousand-minute cycle times — and silently dropping setups when FreeCAD returned an empty job. Surface accuracy alone hides catastrophic cycle-time and tool-reach errors.

---

## 3. Structured Shop Workflows & Machining Q&A

When geometry, stock, and tool evidence are extracted deterministically ahead of the model, a 4B local model running on a single 8 GB GPU hits the ceiling alongside much larger models:

| Evaluation | Model | Score | Notes |
|---|---|---:|---|
| **63-Pack Process Sheets** (G6 rule) | `Bolt E4B` (4B local, thinking ON) | **`61 / 63` (96.8%)** | 2/63 unpassable due to pack source data |
| **63-Pack Process Sheets** (G6 rule) | `ERNIE` | **`61 / 63` (96.8%)** | Tied at ceiling |
| **63-Pack Process Sheets** (G6 rule) | `GPT-6 Luna` | `60 / 63` (95.2%) | 1 miss |
| **Machining Q&A** (107 questions, 2 samples) | `Bolt E4B` (thinking ON) | **`101, 104 / 107` (95.8%)** | +14 pp gain from test-time thinking |
| **Machining Q&A** (107 questions, 2 samples) | `Bolt E4B` (thinking OFF) | `91, 84 / 107` (81.8%) | Baseline without thinking |

---

## 4. Blind Autonomous CAM Programming (`STEP + Print → Posted NC`, Dec 4–7)

This is the hardest test: give an agent an unseen STEP + print inside a sandboxed harness with live MCP access to either **Mastercam 2027** or **headless CamCraft**, and grade the posted G-code against swept-volume geometry and zero-gouge safety.

| Agent & CAM Backend | Clean NC Posted | Geometry Pass (0 Gouges) | Cost / Speed | Main Failure Modes Observed |
|---|---:|---:|---|---|
| **Claude Opus 5.5** (Mastercam 2027 MCP) | **`3 / 3` (100%)** | **`100.00%`** surface, `0` gouges on first scored pass | `21.6 min / $11.57` (r03) → **`12 min / $5.01`**, `0` tool errors (r06) | Self-repaired 4 post faults (reversed chain, negative R plane, side-plane drill Y, op names); early flat-endmill plunges fixed in harness |
| **Bolt E4B** — Pre-fix baseline | `0 / 6` CamCraft · `0 / 3` Mastercam | `0%` | — | Dominated by harness faults: solid-only `NoChains`, text-emitted tool calls, missing post assets |
| **Bolt E4B** — Mastercam 2027 MCP (Dec 5–6) | **`3 / 3` (100%)** (`258` real tool calls, `0` text) | **`0 / 18`** dev panel (`4 / 18` gate pass) | 15–30 min/part | **7 gouges (5 of 7 from parts modeled sideways Y-up)** where the model read Y as Z height; stopping after facing only |
| **Bolt E4B** — CamCraft MCP (Dec 7, slot 6) | **`3 / 3` (100%)** (`0` harness faults) | **`0 / 3`** | **`11 min`** total (3 parts) | Pure model-level misses: e.g., ran a single face pass and ignored a `2.3 mm` pocket |

### Why Dec 7 Was a Turning Point

Until Dec 6, small-model blind CAM runs were unreadable because **harness bugs masked model behavior** (text-emitted tool calls, missing post directories, solid-only Mastercam chains failing with `NoChains`, shared-instance collisions).

After fixing those infrastructure gaps — grammar-constrained tool calling via proxy, Clipper2 solid-edge extraction (`create_edge_curves` v1.0.8), pinned CamCraft assets, and per-seat isolation — **Bolt E4B posted 3 of 3 blind parts in 11 minutes with zero harness faults**. That turns blind CAM programming from a noisy infrastructure problem into a clean, verifiable **RL/SFT training signal**.
