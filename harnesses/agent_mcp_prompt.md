# Autonomous CamCraft MCP Programming Task (`demo_bracket.step`)

You are an autonomous CNC programmer driving a live headless **CamCraft 0.29** MCP server (`camcraft.*` tools). Your workspace contains `demo_bracket.step` and `spec.json`.

## Objective

Program `demo_bracket.step` from scratch in one top-side (`+Z`) 3-axis setup using CamCraft MCP tools, verify the program with CamCraft's native `verify` tool, save `program.camproj`, and post `program.nc` using the `Haas` post processor.

## Setup & Stock

- **Model:** `demo_bracket.step` (`120 × 80 × 20 mm`, material `AL6061-T6`)
- **Stock blank:** `[-2, -2, 0]` to `[122, 82, 21]` mm (`124 × 84 × 21 mm`; `+2 mm` per side in XY, `+1 mm` top allowance, `Z0` at part bottom)
- **Work Coordinate System:** `G54` at `(0, 0, 0)` (bottom-left-bottom corner of finished part)
- **Units:** Metric (`mm`)

## Features to Machine (read `spec.json` for exact coordinates)

1. **Top face (`Z20.0`)** — face off the `1 mm` top stock allowance.
2. **Closed pocket (`50 × 30 × 8 mm`, R5 corners, floor `Z12.0`)** — use a **helical entry** (no vertical plunge into solid stock) and clear the R5 corners cleanly.
3. **Open slot (`25 × 8 × 6 mm`, floor `Z14.0`, open at `X=120`)** — enter from the **open air side** (no vertical plunge into solid stock).
4. **Outer profile (`120 × 80 × 20 mm`, down to `Z0.0`)** — profile cleanly around the outside of the bracket.
5. **Four through holes (`Ø6.6 mm`, depth `20 mm`, through `Z0`)** — drill all four corner holes.
6. **Two blind tap-drill holes (`Ø5.0 mm`, depth `12 mm`, floor `Z8.0`)** — drill both blind bores (`[25, 40]` and `[95, 40]`).
7. **Three top outer chamfers (`1.0 mm × 45°`, `Z19..Z20`)** — cut all three modeled top bevels (`X=0`, `Y=0`, `Y=80`).

## Recommended Standard Metric Tool Crib

Keep tool numbers consistent (`T1`–`T7`) so independent swept-volume scoring matches your tool definitions cleanly:
- `T1`: `50 mm` face mill
- `T2`: `10 mm` 3-flute flat end mill
- `T3`: `6 mm` 3-flute flat end mill (fits the `R5` pocket corners and `8 mm` open slot)
- `T4`: `6.6 mm` 118° carbide twist drill
- `T5`: `5.0 mm` 118° carbide twist drill
- `T7`: `10 mm` 90° chamfer mill

*(Focus on a clean, verified, zero-plunge, zero-rapid-crash program covering all seven modeled geometry features above. You may omit M6 thread milling against the unthreaded Ø5 mm CAD holes unless you explicitly verify it cleanly.)*

## Completion Requirements

1. Run `camcraft.verify` before posting and fix any gouges, shank/holder collisions, or axial plunges into stock.
2. Save the CamCraft project to `program.camproj` in the current working directory.
3. Post the G-code to `program.nc` in the current working directory using the `Haas` post processor.
4. Keep your workflow concise so you finish well within the time budget: verify, save `program.camproj`, and post `program.nc` once all features pass cleanly.
5. Reply with a short summary listing the operations you created, your final `verify` status, and any issues you had to fix.
