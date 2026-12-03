---
name: mastercam-cutter-comp
description: Orient Mastercam contour chains from the finished STEP before first generation, check native chain arrows and wear settings, and verify posted slot and rest-finishing motion.
---

# Mastercam cutter compensation

Use this before generating a contour where the cutter must stay on one side of a wall. Work in the operation's construction/tool plane, viewed from positive tool Z. A section through the vertical wall below its top bevel gives a reliable material witness. Keep the nominal wall, travel direction, comp mode and compensation side as four separate inputs.

1. **Plan the first chain.** Run `scripts/chain_side.py` on the original STEP, its material section and the nominal wall chain. It probes both sides of the directed wall. Use the returned travel order for the selected comp side. For left compensation, cleared space is left of travel. On a simple closed profile this gives clockwise travel around exterior material or an island, and counterclockwise travel inside a pocket. For open or interrupted walls use the individual side probes.
2. **Compare Mastercam's resolved chain before generation.** In Chain Manager inspect each chain arrow and first entity in the operation plane. For an open chain read its first and last endpoint and the ordered intervening geometry. For a closed chain read the winding and ordered geometry. Capture the actual selection into a separate file in the example schema. Record the native comp direction, type, D number and actual tool diameter. Run the same command with `--resolved native-chains.json`. A reversal or mismatched setting returns HOLD. Reverse the chain in Mastercam, keep the intended comp side, and read it again. The argument order passed to `create_geometry` can differ from the travel the kernel gives `create_contour`. The inspected bridge forces multi-curve closed chains clockwise. When the installed bridge generates immediately and cannot preview the resolved chain, use native Chain Manager to select and confirm it before accepting the operation.
3. **Set offset ownership.** With Wear, chain the nominal wall, let CAM include the nominal radius once and initialize signed machine wear at zero. With Computer, CAM owns the radius. With Control, the programmed contour is nominal and the control supplies the nominal offset. A roughing centerline intentionally programmed with comp Off is a distinct geometry source. Reverse Wear has its own control sign convention and needs a separately established reference. Read back the saved operation's `CutterComp.Type`, `CutterComp.Direction` and `DiameterOffset`.
4. **Verify the first post.** On the demo bracket run `scripts/posted_comp.py` against the fresh Mastercam post and actual setup map. It compares all lead, wall, arc and cancellation blocks in the two named finishes and their inherited state against the archived, independently checked Mastercam geometry. A changed path returns HOLD with the first differing line. Review intended path changes in native verify and the ordered stock replay. For another part, a previously verified post and exact operation labels can be supplied using `--reference` and repeated `--operation`. The comparator covers the supported G17/G20 Mastercam dialect. Machine simulation, actual nonzero D values and the surrounding cuts need their own evidence.

## Shop commands for the public bracket

From the extracted process-package root, set `$k` to the installed skill directory. Both checks run with standard Python. The bracket's CAD section was exported from the supplied STEP. Keep the hash check enabled.

~~~powershell
$k = Join-Path $HOME '.codex/skills/mastercam-cutter-comp'
$part = 'parts/demo_bracket/demo_bracket.step'
$inputs = @('--step', $part, '--section', "$k/references/bracket-section.json", '--chains', "$k/references/bracket-chains.json")
New-Item -ItemType Directory -Force return | Out-Null
python "$k/scripts/chain_side.py" @inputs --write-plan return/required-travel.json
# To check a proposed first selection, pass it as --chains with --require-oriented.
# After selecting geometry in Mastercam, use the measured native chain and settings.
python "$k/scripts/chain_side.py" @inputs --resolved return/native-chains.json
python "$k/scripts/posted_comp.py" return/shop.nc --setup return/setup.json
~~~

The archive's open wire starts south first. For **both D3 and D8**, the desired *cut* starts north, goes west, runs south along the root and returns east on the south wall. D3 engages and cancels outside the blank including cutter radius. D8 engages and cancels within the already cleared slot. The first D3 turn is a 60° tangent arc. The 90° entry belongs to the outside profile. Use the process plan for the independent outside lead check and the two-resolution stock replay.

For the readback, record the observed arrow and settings in the chain-file format with the top-level field `"observed_via": "chain_manager"` or `"native_api"`. Keep the plane basis, STEP hash and section height with the observation. Preserve the screenshot or raw API response so the observation can be traced back to the seat. The calculated `required-travel.json` is marked as a derived plan and the native check rejects it as a readback.

## Another part or plane

`scripts/step_section.py` uses CadQuery to export a section from a single finished solid. Supply the plane origin, local X direction and positive tool Z in STEP/world coordinates, and the section height in local mm. The bundled section was generated at Z16 mm. The exported loops and SHA bind subsequent checks to the input model. Install CadQuery in the geometry environment only if creating a new section.

Use `references/bracket-chains.json` as the input schema. Supply ordered vertices in local mm, a closed flag, and the nominal wall contour. Sample curves to the section's chord tolerance and preserve their endpoints. Use the same sampling for a native readback. Where section topology changes with height, check each relevant cut height. An ambiguous span, a wire inside material or a change of material side requires a different section, a corrected selection or separate chains. A planned result records the desired travel. Only native evidence can establish what the particular Mastercam selection resolved to.

~~~powershell
python "$k/scripts/step_section.py" part.step section.json --origin 0 0 0 --x-dir 1 0 0 --normal 0 0 1 --height 16
python "$k/scripts/chain_side.py" --step part.step --section section.json --chains wall-chains.json
~~~

For a designed extension or interruption, record only the permitted open spans in `clear_gaps_uv_mm` as pairs of endpoints. The check partitions each segment at intersections with the section boundary and holds penetrations and undeclared gaps. It checks orientation of the nominal wall wire. The cutter envelope, depth, and remaining stock belong in the subsequent verification.
