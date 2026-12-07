# Weekend Lab Findings (Dec 4–7, 2026) & Development Roadmap

Between December 4 and December 7, we pushed headless CamCraft and our Mastercam 2027 MCP bridge beyond the single demo bracket into strategy physics A/B testing, SDK hardening, and blind autonomous programming loops.

---

## 1. Strategy Physics: Depth-Keyed Area Clearing in CamCraft

We ran controlled A/B tests in headless CamCraft on aluminum (`6061-T6`, `12.7 mm` 3-flute end mill, shop median cutting data: `763.5 SFM`, `0.002″/tooth`), measuring cycle time alongside **actual in-process radial engagement** (`0.25 mm` heightmap).

![Area clearing by depth in headless CamCraft](../assets/charts/weekend_strategy_depth_ab.png)

### Measured Results

| Pocket Geometry | Strategy | Cycle Time | Avg Engagement / MRR | Verdict |
|---|---|---:|---|---|
| **Shallow (`0.24×D`, 3.03 mm deep)** | **2D Pocket (`25% ae`, full depth)** | **`3.7 min`** | `60°` avg · `8,538 mm³/min` | **Best shallow (`4.2×` faster)** |
| Shallow (`0.24×D`) | 2D Adaptive (chip-thinned) | `15.5 min` | — | Overhead outweighs stepover |
| Shallow (`0.24×D`) | 2D Adaptive HSM (`10% ae`, chip-thinned) | `21.1 min` | `18.6°` (`2.6% ae`) | Under-engaged |
| Shallow (`0.24×D`) | 2D Adaptive (CamCraft defaults) | `21.9 min` | `24°` (`4.2%` vs `14.6%` target) | Under-engaged |
| *Synthetic Plate Control (3.03 mm)* | *Pocket vs Adaptive / HSM* | *`3.7` vs `19.2 / 18.2 min`* | *Matches part test* | *Confirmed on synthetic geometry* |
| **Deep (`2.1×D`, 26.67 mm, ~2.49M mm³)** | **2D Adaptive HSM (`2×D ap`, `10% ae`, chip-thinned)** | **`98.0 min`** | `37°` (`10.0% ae`) · `25,342 mm³/min` | **Best deep (`2.15×` faster)** |
| Deep (`2.1×D`) | 2D Pocket (multi-stepdown) | `210.7 min` | `57°` · `11,780 mm³/min` | Slow multi-depth stepping |
| Deep (`2.1×D`) | 2D Adaptive (chip-thinned, 5 mm steps) | `237.0 min` | — | Stepdown too shallow |
| Deep (`2.1×D`) | 2D Adaptive (CamCraft defaults) | `334.0 min` | — | **`3.4×` slower than tuned HSM** |

> *Note: Absolute minutes reflect conservative shop median aluminum card feeds (`5,833 RPM`, `889 mm/min`); the ratios between strategies hold regardless of feed scaling. The intermediate `0.5×D–1.0×D` band is still unmeasured — simulate both per part.*

### Two Real Toolpath Catches Found by Engagement Simulation

1. **First-cut slotting on every pocket:** Both helix and ramp entries still took a `163–180°` full-width slotting pass right after entry. A ramp removes the axial plunge, *not* the opening slot load.
2. **Upstream CamCraft Adaptive bug:** CamCraft's 2D Adaptive ran at roughly one-third of its requested `optimal_load` while peaking at `145–180°` during helix-bore breakout (exceeding `max_engagement`). Filed upstream with a synthetic reproducer as [`NeoTech/Camcraft#5671`](https://github.com/NeoTech/Camcraft/issues/5671).

---

## 2. Mastercam 2027 Automation Hardening (Dec 4–5)

Driving Mastercam autonomously ("letting an AI drive the manual transmission") surfaced concrete desktop-automation failure modes that we fixed and verified over the weekend:

- **Solid-only edge chaining (`create_edge_curves` v1.0.8):** Replaced brittle custom boundary logic with vendored **Clipper2** polygon operations (`37/37` native geometry checks, `172/172` fault injections, `0` unsafe approvals, `0` crashes). Eliminated the `NoChains` failure wall on solid-only STEP files.
- **Zero-crash Seat lifecycle:** Root-caused intermittent Mastercam startup crashes (`ucrtbase 0xc0000409`) to closing the host before initialization went idle. Waiting for idle dropped startup faults from **`4/10` crashes to `0/10`** across both read-only and post cycles (`10/10` posted cleanly).
- **Code Expert popup containment:** Prevented post-processing from stranding editor popups (`10/10` leaked before → `0` left open after close).
- **Multi-instance isolation:** Fixed an MCP bug where parallel rounds could call `select_mastercam` on another session's PID; each run is now strictly pinned to its own Mastercam instance.

---

## 3. Development Roadmap — Where This Benchmark Goes Next

We are reshaping this repository into an open, reproducible proving ground for **headless CAM kernels, desktop CAM bridges, and autonomous CNC agents**. Here are the four active workstreams:

### 1. Close the Headless CamCraft ↔ Mastercam Parity Gap
- **Sync CamCraft fork to upstream `v0.29+`** and contribute fixes upstream (building on [#5267](https://github.com/NeoTech/Camcraft/pull/5267) thread verification, [#5460](https://github.com/NeoTech/Camcraft/pull/5460) bull-nose rest verification, and [#5671](https://github.com/NeoTech/Camcraft/issues/5671) adaptive engagement).
- **Open-chain cutter compensation & tangent leads:** Add `G41/G42` wear-comp support with tangent arc leads on open chains (removing the need for closed air-guide workarounds on open slots).
- **Realistic cutting-data defaults:** Replace overly conservative default threading/pocket feeds (`3.28 ipm` on M6 thread milling) with real shop-calibrated aluminum/steel cutting data so CamCraft cycle times sit in the same `3–5 min` band as Mastercam.

### 2. Teach Small Local Models Real 3D Machining Judgment
- **Physics strategy cards in the harness:** Give agents verified rules of thumb (e.g., `<0.5×D` → pocket, `>1×D` → `2×D` HSM adaptive, entry engagement limits) paired with fast headless simulation so they verify rather than guess.
- **Part orientation & setup guardrails:** Address the #1 small-model blind-programming failure (`5 of 7` gouges came from Y-up STEP parts where the model misread part height).
- **Train on a verifiable "Job-Ready Score":** Now that harness faults are at zero on CamCraft blind runs, train small local models (SFT + RL) directly against swept-volume conformance, zero-gouge safety, and realistic cycle cost.

### 3. Expand the Public Benchmark Beyond One Bracket
- **Shipped (Part 2):** [`parts/yup_step_block/`](../parts/yup_step_block/) — synthetic Apache-2.0 **Y-up orientation-trap** block with both a shallow (`0.3×D`) and deep (`2.0×D`) pocket, `30 mm` reach through-holes, and verified CamCraft 0.29 pocket (`100.00%`, `4.26 min`) vs. adaptive (`97.41%`, `5.17 min`) baselines ([results](../results/yup_step_block/README.md)).
- **Next synthetic parts:**
  - **Two-setup / flip part** (testing datum transfer and in-process stock handoff)
  - **Thin-wall & open-slot wear-comp part** (testing tangent arc leads and radial deflection limits)

### 4. Ground Cycle Time & Economics in Real Shop Data
- Calibrate benchmark cycle times and programming/setup cost models against anonymized real-shop job timers and machine telemetry (MTConnect / FANUC FOCAS) so benchmark scores reflect real spindle economics — not just geometric overlap.
