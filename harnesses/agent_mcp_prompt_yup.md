# Autonomous CamCraft MCP Programming Task (`yup_step_block.step`)

You are an autonomous CNC programmer driving a live headless **CamCraft 0.29** MCP server (`camcraft.*` tools). Your workspace contains `yup_step_block.step` and `spec.json`.

## Objective

Import and **re-orient** `yup_step_block.step` onto the `+Z` machining plane, program all features in one top-side 3-axis setup using CamCraft MCP tools, verify with `camcraft.verify`, save `program.camproj`, and post `program.nc` with the `Haas` post processor.

## Critical Orientation Requirement (CAD Y-Up Trap)

- The raw `yup_step_block.step` model was exported sideways (**Y-up**: `X=[0..100]`, `Y=[0..30]`, `Z=[0..80]` mm, with the pocketed top face pointing along `+Y`).
- **First step after import:** Rotate and position the model so the flat bottom sits on `Z=0`, the pocketed top face sits at `Z=30` (`+Z` normal), and the finished part spans **`X=[0..100]`, `Y=[0..80]`, `Z=[0..30]` mm**. Verify the transformed model bounds before creating stock or operations!

## Setup & Stock (After Orientation to Z-Up)

- **Finished part envelope:** `100 × 80 × 30 mm`, material `AL6061-T6`
- **Stock blank:** `[-2, -2, 0]` to `[102, 82, 31]` mm (`104 × 84 × 31 mm`; `+2 mm` per side in XY, `+1 mm` top allowance, `Z0` at part bottom)
- **Work Coordinate System:** `G54` at `(0, 0, 0)` (bottom-left-bottom corner of finished part)
- **Units:** Metric (`mm`)

## Features to Machine (read `spec.json` for exact coordinates)

1. **Top face (`Z30.0`)** — face off the `1.0 mm` top allowance down to `Z30.0`.
2. **Shallow closed pocket (`0.3×D`: `32 × 32 × 3.0 mm`, R6 corners, `X=[12..44], Y=[24..56], Z=[27..30]`)** — shallow pocket where conventional 2D pocket with helical entry is fast and clean.
3. **Deep closed pocket (`2.0×D`: `36 × 40 × 20.0 mm`, R6 corners, `X=[52..88], Y=[20..60], Z=[10..30]`)** — deep pocket requiring helical entry, flute length `≥ 22 mm`, and clean roughing (2D Adaptive HSM or multi-step 2D Pocket) with zero plunges/gouges.
4. **Outer profile (`100 × 80 × 30 mm`, down to `Z0.0`)** — profile cleanly around the outside (flute length `≥ 32 mm`).
5. **Four through holes (`Ø6.6 mm`, depth `30 mm`, through `Z0`)** — at `[10, 10]`, `[90, 10]`, `[10, 70]`, `[90, 70]` (drill flute length `≥ 38 mm`).
6. **Top outer chamfers (`1.0 mm × 45°`, `Z29..Z30`)** — all four top outer perimeter edges.

## Recommended Standard Metric Tool Crib

Keep tool numbers consistent (`T1`–`T5`) and ensure flute/shank lengths clear the `30 mm` part thickness:
- `T1`: `50 mm` face mill
- `T2`: `10 mm` 3-flute long-reach flat end mill (`flute_len ≥ 35 mm`, `shank_len ≥ 45 mm` — fits R6 pocket corners, deep 20 mm pocket, and 30 mm outer wall)
- `T4`: `6.6 mm` 118° carbide twist drill (`flute_len ≥ 42 mm`, `shank_len ≥ 55 mm`)
- `T7`: `10 mm` 90° chamfer mill

## Completion Requirements

1. Confirm the oriented part bounds are `X=[0..100]`, `Y=[0..80]`, `Z=[0..30]` before creating operations.
2. Run `camcraft.verify` before posting and fix any gouges, flute/shank reach faults, or collisions.
3. Save `program.camproj` and post `program.nc` with the `Haas` post processor in the current working directory.
4. Keep your workflow concise so you finish within the time budget, then summarize your orientation method, pocket strategies chosen, final `verify` verdict, and any issues resolved.
