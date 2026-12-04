# CAM MCP benchmark

Our first Mastercam 2027 post passed its static NC check with zero warnings. It still missed all three modeled top chamfers and left stock in all four R5 pocket corners. Across the three chamfers, only 13.90% of the surface measured within ±0.1 mm. The operator-assisted rerun reached 99.82% and cut the pocket corners with the same 10 mm end mill. [First post and corrected pocket, side by side](results/demo_bracket/mastercam_2027_operator_assisted/README.md#what-changed-from-the-first-mcp-post)

![The full demo bracket with stock and toolpaths from the 16-operation CamCraft job used for the shop process plan](results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/guided-toolpaths.png)

*CamCraft’s guided finishing and threading job. All 16 operations regenerated from the saved project, and the Haas G20 repost matched the archived NC byte for byte.* [Stock, finishing passes, edge breaks and both thread paths](results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/README.md)

## From the STEP to the shop

We ran CamCraft, FreeCAD 26.3 and Mastercam 2027 on the same public 120 × 80 × 20 mm 6061-T6 bracket. The blank adds 2 mm on each side and 1 mm on top. MillBill measures the stock left by the posted NC against 600,000 area-weighted surface samples on the original STEP at ±0.1 mm. An ordered replay checks the cutter against the stock remaining at each move. Holders, fixtures, machine travel and machine-coordinate homes are outside that replay. [Original STEP and blank](parts/demo_bracket/spec.json) · [Scoring and replay](#reproduce-the-scores)

After the head-to-head, we used headless CamCraft to work out the operation order, finishing cuts and entries without occupying the licensed seat. The verified 16-operation job became an 18-step route for Mastercam. One deliberate change was to countersink all six mouths while they were intact, before opening the slot through one of the blind bores. At the shop, the operator could inspect the native chains, regenerate, and post against the shop configuration. [18-step route and eight-tool crib](docs/camcraft-process-plan.md) · [What changed across the runs](docs/process-plan-and-findings.md)

## December 3 · Mastercam shop results

The shop used the CamCraft process plan on the licensed Mastercam seat. It reports the following results for the digital run.

| What the shop checked | Result |
|---|---|
| D3 slot-wall and D8 slot-root rest finishes | **2/2 native chains passed** |
| First lab post | **HOLD** · original post preserved |
| Corrected native G20 repost | **PASS** · posted cutter-comp check |
| T1 face-mill angle | **PASS** · automatic change, restore and reopen |
| Native stock STL | [Op 38 exported after two reopens](results/demo_bracket/mastercam_shop_2026-12-03/README.md#stock-model-export-sequence) · 490,184 bytes · **4 non-manifold edges** |
| Corrected repost’s surface score and cycle estimate | [**99.40%** · 0.299 / 0.022 cm³ excess / gouge · **4.99 min**](results/demo_bracket/mastercam_shop_2026-12-03/lab-replay/README.md) · lab replay matched every shop figure · 0 endmill plunges or rapids into stock |

The shop verified the archive hashes and CRC. Its review records geometry residuals and post/material discrepancies. Physical tooling and thread-fit checks remain open. Dylan retains spindle release. [Shop handback record](results/demo_bracket/mastercam_shop_2026-12-03/README.md) · [Machine-readable shop results](results/demo_bracket/mastercam_shop_2026-12-03/shop-result.json) · [Cutter-comp checks](.agents/skills/mastercam-cutter-comp/SKILL.md)

## Head-to-head results · standard inch tools

Each cell links to the score for that posted NC. It gives the share of 600,000 surface samples within ±0.1 mm of the original STEP and the estimated cycle time including tool changes. These twelve posts precede the December 3 shop handback. For threaded programs the time includes thread milling and the standard surface score excludes its sweep.

| Program | CamCraft 0.29 fork | FreeCAD 26.3 | Mastercam 2027 |
|---|---:|---:|---:|
| Air-entry | [99.57% · 4.38 min](results/demo_bracket/profile_leads_inch/camcraft-air-entry/score.json) | [99.56% · 3.29 min](results/demo_bracket/profile_leads_inch/freecad-air-entry/score.json) | [99.56% · 3.12 min](results/demo_bracket/standard_inch/mastercam-air-entry/score.json) |
| Air-entry with M6 threads | [99.57% · 10.60 min](results/demo_bracket/profile_leads_inch/camcraft-air-entry-threaded/score.json) | [99.56% · 3.83 min](results/demo_bracket/profile_leads_inch/freecad-air-entry-threaded/score.json) | [99.56% · 3.61 min](results/demo_bracket/standard_inch/mastercam-air-entry-threaded/score.json) |
| Finishing | [99.47% · 8.02 min](results/demo_bracket/profile_leads_inch/camcraft-shop-finish/score.json) | [99.48% · 4.87 min](results/demo_bracket/profile_leads_inch/freecad-finishing/score.json) | [99.48% · 4.04 min](results/demo_bracket/standard_inch/mastercam-shop-finish/score.json) |
| Finishing with M6 threads | [99.47% · 14.25 min](results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/score.json) | [99.48% · 5.41 min](results/demo_bracket/profile_leads_inch/freecad-finishing-threaded/score.json) | [99.40% · 4.54 min](results/demo_bracket/standard_inch/mastercam-shop-finish-threaded/score.json) |

The finishing programs rough and finish the pocket, size the open slot with D3 wear and rest-machine its square roots with a 1/8″ end mill and D8 wear. The threaded versions cut both M6×1 bores. [Operation counts, excess stock, gouge and thread measurements](results/demo_bracket/profile_leads_inch/README.md#posted-results)

![CamCraft guided finishing post, with separate pocket passes, D3 and D8 slot cuts, fourth-side breaks and both thread paths](results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/guided-features.png)

*These cutter-center paths come from the 16-operation threaded CamCraft post. At X95 the open slot interrupts the upper part of the thread. The lower semicircular rim at the slot floor is still on hold.* [Posted NC and per-bore checks](results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/README.md#what-the-post-cuts)

CamCraft and FreeCAD match Mastercam’s 90° tangent lead on the outside profile across 36 cutting laps, within .0001″ per checked coordinate or arc-center offset. The 16 stock-entry replays for those eight posts found zero endmill plunges and zero rapids into remaining stock.

The outside-profile match covers that operation only. On the open slot, FreeCAD and the Mastercam reference use 60° tangent leads. CamCraft closes its D3 guide in air and uses straight leads. On the two FreeCAD finishing posts, ten LinuxCNC interpreter runs tested the two wear registers separately. A .002″ diameter-wear change shifted the corresponding wall passes .001″ radially. [Outside-profile arc detail](results/demo_bracket/profile_leads_inch/profile-detail.png) · [FreeCAD projects, post and wear measurements](docs/freecad-26-3-and-linuxcnc-wear-notes.md)

## Original tooling · air-entry baseline

| Posted program | Surface area within ±0.1 mm | Excess / gouge (cm³) | Cycle estimate | Milling axial entries into stock | Rapids into stock |
|---|---:|---:|---:|---:|---:|
| [CamCraft 0.29 fork](results/demo_bracket/entry_baseline/camcraft_score.json) | 99.53% | 0.314 / 0.003 | 4.69 min | 0 | 0 |
| [FreeCAD 26.3](results/demo_bracket/entry_baseline/freecad_score.json) | 99.57% | 0.286 / 0.006 | 3.32 min | 0 | 0 |
| [Mastercam 2027, operator-assisted](results/demo_bracket/mastercam_2027_operator_assisted/baseline/score.json) | 99.57% | 0.289 / 0.004 | 3.09 min | 0 | 0 |

All three runs use the same original STEP, nominal blank and 600,000-point scorer. The score estimates the share of target surface area within tolerance using area-weighted B-rep samples. Excess and gouge volumes are estimates from the same samples. Each run uses a helical pocket entry and starts the open slot from the air side. The ordered cutter-stock replay passed all three posts at 0.10 mm and 0.05 mm XY spacing. The Mastercam rerun cut all three modeled top chamfers and records the operator corrections that made the run possible.

[Programs, tool data and verification receipts](results/demo_bracket/entry_baseline/README.md)

[Shop-finish follow-up with D3 and D8 wear compensation](results/demo_bracket/shop_finish/README.md)

## Threaded variants

The separate [threaded CamCraft run](results/demo_bracket/threaded_baseline/README.md) posted all eight operations, including both M6×1.0 threads. The pinned fork verified the original, unmodified STEP with zero findings. The stock replay found zero milling descents or rapids into stock.

The operator-assisted [Mastercam threaded run](results/demo_bracket/mastercam_2027_operator_assisted/README.md#threaded-variant) also posted both bores from the original STEP. Its posted motion and entry replay passed. The standard geometry comparison excludes the thread-mill sweep. In the lab follow-up, Mastercam exported both native Stock Models from saved operations. The baseline STL is watertight. The threaded STL has 48 non-manifold edges near the two bores. [Native stock exports and checks](results/demo_bracket/mastercam_2027_operator_assisted/README.md#lab-follow-up-native-stock-export)

<details>
<summary><strong>Historical runs, viewport captures and first-pass findings</strong></summary>

## Historical three-way comparison (`demo_bracket.step`, 600,000 B-Rep Samples, ±0.1 mm)

| Arm | Within `±0.1 mm` | Excl. Drill Cones | Excess Area / Vol | Gouge Area / Vol | Posted NC Cycle Estimate | Independent `nc_check` | Recorded Run Time / Peak RSS |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Arm 1: MillBill** *(FreeCAD, saved deterministic plan)* | `90.63%` *(4B: `88.84%`)* | `90.76%` | `8.87%` / `27.624 cm³` | `0.50%` / `0.030 cm³` | `6.33 min` | — | `121.1 s` *(2 model calls for notes and reporting)* |
| **Arm 2: CamCraft 0.28 Rust MCP** *(7 ops: OP1–OP6 + OP8 chamfer)* | **`99.35%`** | **`99.48%`** | **`0.65%`** / **`0.472 cm³`** | **`0.00%`** / `0.003 cm³` | `3.68 min` | `12 err* / 0 warn` | **`4.40 s`** / **`171 MiB`** |
| **Arm 3: Mastercam 2027 MCP** *(OP1–OP6 MillBill-std, no chamfer in this run)* | **`96.99%`** *(+OP7 thread: `96.05%`)* | **`97.12%`** | `3.01%` / `0.765 cm³` | **`0.00%`** / `0.004 cm³` | `3.14 min` *(posted OP1–OP7)* | **`0 err / 0 warn`** | `8.44 s` / `1.60 GiB` |

*\*The static `nc_check` flags 12 rapid plunges below the raw stock top in the posted CamCraft NC. The geometric score measures the final shape with rapids included in the sweep. Clearance at each flagged move remains unverified. The Mastercam NC received 0 errors and 0 warnings in the static check.*

Recorded wall times cover different workflow boundaries. MillBill includes the saved planning and reporting session, CamCraft covers its MCP workflow before external scoring, and Mastercam measures the seven-operation MCP run against a running desktop session.

## Historical viewport captures

| Mastercam 2027 MCP (7 Ops, Native Viewport) | CamCraft 0.28 Rust MCP (Deviation-Colored Stock + Toolpaths) |
|---|---|
| ![Mastercam 2027 Toolpaths](results/demo_bracket/mastercam_2027_mcp/demo_bracket_toolpaths.png) | ![CamCraft 0.28 Toolpaths](results/demo_bracket/camcraft_0.28/camcraft_toolpaths.png) |

## Transparency Notes (Operation Scope & Real Catches)

1. **Same part, same blank, same scorer:** Every arm cuts `parts/demo_bracket/demo_bracket.step` from `[-2, -2, 0] .. [122, 82, 21] mm` and is scored using the same `600,000` area-weighted B-rep surface samples at `±0.1 mm`.
2. **Operation scope:**
   - **Arm 3 (Mastercam 2027)** posted `OP1–OP7` (Face, Closed Pocket, Open Slot, Outer Contour, 4× Ø6.6 mm Thru Drill, 2× Ø5.0 mm Blind Drill, 2× M6×1.0 Thread Mill with `G41 D6` wear comp) **without** the 1 mm top outer chamfer (`Faces 3, 7, 9`, `1.49%` of part area). The residuals on those chamfers and in the pocket explain most of the `2.36 pp` score gap. The table uses the full posted program for the cycle estimate and omits the T6 sweep for the standard geometry score.
   - **Arm 2 (CamCraft 0.28)** automatically found the closed pocket, open slot, and both flat-bottom blind holes via `detect_pockets`, and found all 3× 1 mm top outer chamfers via `list_features` (cutting them to **`100.00%`** within ±0.1 mm), while `detect_holes` returned `0` on this tessellated STEP (so the harness falls back to `parts/demo_bracket/spec.json` hole positions). Its strict built-in `verify` gate caught a shank collision on a `4.0 mm` thread-mill shank (fixed to `2.8 mm`) and then held `OP7` M6×1.0 thread milling because `demo_bracket.step` models unthreaded Ø5.0 mm tap-drill cylinders rather than helical thread crests; the remaining seven operations passed CamCraft’s native verification and posted.
   - **Arm 1 (MillBill)** used deterministic process sequencing, tool selection and CAM repair in the headline run. Its two model calls extracted a drawing note and wrote a report summary. The saved NC includes chamfering and rest finishing and leaves undrilled material across `F01–F06`. [Saved runs and programs](results/demo_bracket/millbill/summary.json)
3. **Header path scrubbing:** Only two parenthesized local file-path comment lines in `results/demo_bracket/mastercam_2027_mcp/demo_bracket.NC` were scrubbed to relative filenames; zero G-code motion blocks were altered.

</details>

## Reproduce the scores

Use the [MillBill scorer at `a7c55e0`](https://github.com/kulibinai/millbill/tree/a7c55e0c07cdd57242d4cef32444ad0e7fa6ceec) and set `MILLBILL_SRC` to its checkout root containing `cam_agent/`. The reference environment used Python 3.14.3, NumPy 2.4.6, SciPy 1.18.0, Numba 0.65.1, and FreeCADCmd 26.3.0 (revision 20261018). Put FreeCADCmd on PATH, set `FREECADCMD`, or pass `--freecad-cmd`. The first score creates the sample cache.

```bash
# MillBill headline program. The summary lists the NC and setup JSON for all four runs.
run=results/demo_bracket/millbill/20261127_150443_demo_bracket
python harnesses/score_nc_millbill_exact.py \
  --nc "$run/program.ngc" --setup "$run/setup.json" \
  --cache-dir out/brep-samples --out-dir out/millbill-score

# CamCraft posted NC
python harnesses/score_nc_millbill_exact.py \
  --nc results/demo_bracket/camcraft_0.28/demo_bracket_camcraft.nc \
  --cache-dir out/brep-samples --out-dir out/camcraft-score

# Historical Mastercam posted NC. Include the second score with the T6 sweep enabled.
python harnesses/score_nc_millbill_exact.py \
  --nc results/demo_bracket/mastercam_2027_mcp/demo_bracket.NC --sweep-thread-mill \
  --cache-dir out/brep-samples --out-dir out/mastercam-score
```

These commands rescore the historical outputs with the original blank and STEP. Scoring requires neither a model endpoint nor a CAM license. The [operator-assisted Mastercam baseline](results/demo_bracket/mastercam_2027_operator_assisted/README.md#rescore-and-replay) supplies two G20 posts and their individual tool maps. The Mastercam SDK notes describe the historical generation workflow.

### Regenerate the original-tooling CamCraft baselines

Use the [pinned Windows x64 ZIP](https://github.com/dylanoliverdo-coder/cam-mcp-benchmark/releases/download/v0.1.0/camcraft-cli-0.29.0-fork-34c077d19-win-x64.zip) and its [fork build manifest](results/demo_bracket/camcraft_fork/build.json). Keep the extracted `assets/` directory beside the executable. Both recipes import the original `demo_bracket.step`.

```bash
python harnesses/run_camcraft_mcp.py --air-entry --reproduce \
  --camcraft-cli /path/to/fork/camcraft-cli.exe --out-dir out/camcraft-air-entry
python harnesses/run_camcraft_mcp.py --threaded --reproduce \
  --camcraft-cli /path/to/fork/camcraft-cli.exe --out-dir out/camcraft-threaded
```

The manifest pins [the fork source](https://github.com/dylanoliverdo-coder/Camcraft/tree/34c077d19e1d83165aec33e2d901a9b2be208104) and records the ZIP, executable, assets, STEP and both posted programs by SHA-256. To rebuild from source, check out that commit, run `cargo build --locked -p camcraft-app --bin camcraft-cli`, and copy the source `assets/` directory beside the binary. Run without `--reproduce` for a locally rebuilt executable and compare the posted NC SHA-256 with the manifest.

### Regenerate the historical CamCraft comparison

Extract the Windows x64 reference bundle named in [`build.json`](results/demo_bracket/camcraft_0.28/build.json) with its `assets/` directory beside the executable. This CamCraft 0.28.0 bundle reproduces the archived three-way comparison.

```bash
python harnesses/run_camcraft_mcp.py --reproduce \
  --camcraft-cli /path/to/extracted/camcraft-cli.exe \
  --cache-dir out/brep-samples --out-dir out/camcraft-run
```

A posting refusal or an NC hash mismatch exits with an error and leaves the score empty. `--reproduce` checks the exact build and output. Omit it to measure another build as a separate run.

## Repository guide

| Where to look | What it contains |
|---|---|
| [Original part and setup](parts/demo_bracket/) | STEP, stock bounds, tolerance and feature dimensions. |
| [Cross-phase comparison](results/demo_bracket/comparison.md) | December 3 shop status, the 12 scored inch posts, original-tooling baselines and Round 1 per-feature results. |
| [Air-entry baselines](results/demo_bracket/entry_baseline/README.md) · [CamCraft threading](results/demo_bracket/threaded_baseline/README.md) · [Operator-assisted Mastercam](results/demo_bracket/mastercam_2027_operator_assisted/README.md) | Original-tooling baselines, both M6 bores, and the two native Mastercam stock exports. |
| [Early shop finishing](results/demo_bracket/shop_finish/README.md) · [First inch runs](results/demo_bracket/standard_inch/README.md) · [Matched inch posts](results/demo_bracket/profile_leads_inch/README.md) | Separate finishing operations, D3/D8 wear, smaller rest tool, lead geometry, and results by workflow. |
| [CamCraft guided run](results/demo_bracket/profile_leads_inch/camcraft-shop-finish-threaded/README.md) · [December 3 shop handback](results/demo_bracket/mastercam_shop_2026-12-03/README.md) | The source project used for the route, then the licensed-seat result and its open checks. |
| [Reproduction harnesses](harnesses/) · [Mastercam cutter-comp skill](.agents/skills/mastercam-cutter-comp/SKILL.md) | Commands for scoring, regenerating, plotting and checking posted motion, plus native D3/D8 chain preflight. |
| [CamCraft fork](docs/camcraft-mcp-and-adaptations.md) · [Mastercam SDK](docs/mastercam-2027-net10-sdk-notes.md) | Fork changes and findings from the native Mastercam bridge. |

### `docs/`

- [freecad-26-3-and-linuxcnc-wear-notes.md](docs/freecad-26-3-and-linuxcnc-wear-notes.md) — FreeCAD run receipts, LinuxCNC wear-post setup, and the measured effect of D3 and D8 on the slot walls.

## License & Credits

Licensed under **Apache-2.0** (see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE)). Full credit to:
- **MillBill** (`kulibinai/millbill`, MIT, Savrasov et al., arXiv:2611.22565) for `demo_bracket.step` and the exact 600,000-point B-rep swept-volume evaluation methodology.
- **CamCraft** (`NeoTech/Camcraft`, Apache-2.0) for the headless Rust CAM kernel and 158-tool MCP server. The current benchmark build includes the thread-verification fix submitted as [#5267](https://github.com/NeoTech/Camcraft/pull/5267).
- **FunSize77/MastercamMCP** (MIT) and **Praket7/mastercam-mcp** (Apache-2.0) for Mastercam MCP bridge and safety-layer foundations.
