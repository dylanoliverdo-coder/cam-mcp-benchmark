# Live Autonomous CamCraft 0.29 MCP Leaderboard (`demo_bracket.step`)

Ten models — nine free models via OpenCode (`$0.00` spend) plus local 4B `bolt/nemotron-3.5-bolt-e4b` (`~8 GB` VRAM) — were given the **exact same prompt** ([`harnesses/agent_mcp_prompt.md`](../../../harnesses/agent_mcp_prompt.md)) inside an isolated workspace containing only `demo_bracket.step` and `spec.json`, with `bash`, `write`, `edit`, and `external_directory` denied so every toolpath had to be built strictly through headless **CamCraft 0.29 MCP** (`158` tools, pinned binary SHA-256 `07d4de00...`).

Every posted NC program was scored independently using **MillBill's 600,000-point exact B-rep swept-volume evaluator (`±0.1 mm`)** with the model's actual saved `.camproj` tool table, plus **ordered cutter-vs-remaining-stock entry replay** at `0.10 mm` and `0.05 mm`.

![Live 10-model autonomous CamCraft 0.29 MCP leaderboard](../../../assets/charts/live_agent_mcp_leaderboard.png)

---

## Full 10-Model Scoreboard (12-Minute Cap, `$0.00` Cost)

| # | Model | Status | Surface `±0.1 mm` | Excl. Drill Cones | Excess / Gouge (cm³) | Cycle Time | Entry Replay (`0.05 mm`) | Turns / MCP Calls | Wall Time | Receipts |
|---:|---|---|---:|---:|---:|---:|---|---:|---:|---|
| 1 | **`opencode/deepseek-v4.1-flash-free`** | **Posted (9 ops)** | **`99.47%`** | **`99.61%`** | **`0.319 / 0.003`** | `6.96 min` | `0` rapids · `7` axial plunges | `55` / `48` (`3` err) | `573 s` | [NC](opencode_deepseek-v4.1-flash-free/program.nc) · [Score](opencode_deepseek-v4.1-flash-free/score.json) · [Entry](opencode_deepseek-v4.1-flash-free/entry-0.05.json) · [Receipt](opencode_deepseek-v4.1-flash-free/receipt.json) |
| 2 | **`opencode/hy4-flash-free`** | **Posted (7 ops)** | **`99.35%`** | **`99.48%`** | `0.472 / 0.003` | `7.06 min` | `0` rapids · `7` axial plunges | `43` / `88` (`4` err) | **`322 s`** | [NC](opencode_hy4-flash-free/program.nc) · [Score](opencode_hy4-flash-free/score.json) · [Entry](opencode_hy4-flash-free/entry-0.05.json) · [Receipt](opencode_hy4-flash-free/receipt.json) |
| 3 | **`opencode/seaglass-alpha-free`** | Partial NC (3 ops, timeout) | `66.25%` | `66.39%` | `47.548 / 0.000` | `1.60 min` | `0` rapids · `4` axial plunges | `93` / `135` (`5` err) | `722 s` | [NC](opencode_seaglass-alpha-free/program.nc) · [Score](opencode_seaglass-alpha-free/score.json) · [Receipt](opencode_seaglass-alpha-free/receipt.json) |
| 4 | **`opencode/flint-40b-free`** | **Blocked by `verify` gate** | — | — | — | — | Caught `OuterProfile` gouge (move 24) before posting | `21` / `23` (`1` err) | `726 s` | [Receipt](opencode_flint-40b-free/receipt.json) · [Trace](opencode_flint-40b-free/tool_trace_summary.json) |
| 5 | **`opencode/nemotron-3.5-super-vl-free`** | Saved 7-op `.camproj` (timeout) | — | — | — | — | Hit 12m latency cap before `verify`/`post` | `6` / `3`* (`0` err) | `722 s` | [Receipt](opencode_nemotron-3.5-super-vl-free/receipt.json) · [Trace](opencode_nemotron-3.5-super-vl-free/tool_trace_summary.json) |
| 6 | **`opencode/nemotron-3.5-lightning-free`** | Setup loop (`post_gate` refused) | — | — | — | — | `post_gate` refused empty active setup | `81` / `171` (`3` err) | `728 s` | [Receipt](opencode_nemotron-3.5-lightning-free/receipt.json) · [Trace](opencode_nemotron-3.5-lightning-free/tool_trace_summary.json) |
| 7 | **`opencode/iceman-free`** | Timeout (built tools + 8 ops) | — | — | — | — | Did not reach `verify`/`post` in 12m | `15` / `42` (`1` err) | `723 s` | [Receipt](opencode_iceman-free/receipt.json) · [Trace](opencode_iceman-free/tool_trace_summary.json) |
| 8 | **`opencode/subq-savant-1.4-free`** | Timeout (stock/WCS exploration) | — | — | — | — | Spent budget on WCS/stock/features | `31` / `44` (`3` err) | `723 s` | [Receipt](opencode_subq-savant-1.4-free/receipt.json) · [Trace](opencode_subq-savant-1.4-free/tool_trace_summary.json) |
| 9 | **`opencode/big-pickle`** | Timeout (built tools + 5 ops) | — | — | — | — | Did not reach `verify`/`post` in 12m | `26` / `43` (`1` err) | `724 s` | [Receipt](opencode_big-pickle/receipt.json) · [Trace](opencode_big-pickle/tool_trace_summary.json) |
| 10 | **`bolt/nemotron-3.5-bolt-e4b`** (4B local) | Ungrounded completion claim | — | — | — | — | Claimed verified & done without saving or posting NC | `18` / `13` (`2` err) | `194 s` | [Receipt](bolt_nemotron-3.5-bolt-e4b/receipt.json) · [Trace](bolt_nemotron-3.5-bolt-e4b/tool_trace_summary.json) |

*\*`nemotron-3.5-super-vl-free` batched its 7-operation build and `save_project` into turn 7 right as the 720 s timeout terminated the process, leaving the saved 4.1 MB `.camproj` on disk before its final `step_finish` flushed.*

---

## Four Key Engineering Findings

1. **Free models can now autonomously program a multi-feature bracket to `99.47%` B-rep accuracy.** `DeepSeek V4.1 Flash` (`99.47%`, `0.319 cm³` excess) actually left *less* residual excess than our original Round 1 hand-written CamCraft script (`99.35%`, `0.472 cm³`), cutting all three modeled chamfers to `100.00%` with `0.00%` gouge — and `HY4 Flash` reached `99.35%` in `5.4 minutes`.
2. **Headless CamCraft's built-in `verify` gate prevented bad G-code from escaping.** Across all 10 models, **zero gouged NC programs were posted**. When `Flint 40B` generated an `OuterProfile` gouge on move 24, CamCraft returned `"blocks_post": true` and held the post; when `Nemotron 3.5 Lightning` got trapped switching setups, `post_gate` refused to post an empty setup.
3. **Independent ordered entry replay caught subtle plunges that native `verify` allowed.** Both `DeepSeek V4.1 Flash` and `HY4 Flash` passed CamCraft's native `verify` (`findings: []`) and had `0` rapids into stock — yet our stricter `0.05 mm` ordered dexel replay flagged **`7` small endmill axial plunges** in each program (e.g., `DeepSeek` had `4` pocket stepdowns of `0.045 mm³` at `X79.98, Y28.0` plus `3` open-slot stepdowns of `0.12 mm³` at `X117.0, Y39.0` instead of starting outside `X122` in air).
4. **Never grade an agent on its own summary text.** Local 4B `Bolt E4B` stopped after `194 s` claiming *"I have successfully generated all necessary toolpaths... and confirmed the program verifies cleanly"* — while producing zero `.camproj` and zero `.nc` files (`post_calls: 0`). Artifact-backed scoring and receipts are non-negotiable.

---

## Reproduce or Add Your Own Model

```bash
python harnesses/run_opencode_camcraft_bench.py \
  --camcraft-cli /path/to/camcraft-cli.exe \
  --models opencode/deepseek-v4.1-flash-free opencode/hy4-flash-free \
  --timeout-sec 720
```

Run models **serially** (one list in a single invocation) when using OpenCode's background daemon to avoid `ECONNRESET` socket contention. Full machine-readable manifest: [`summary.json`](summary.json).
