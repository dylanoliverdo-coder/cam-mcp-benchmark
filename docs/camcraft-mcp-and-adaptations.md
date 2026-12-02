# CamCraft Built-in Rust MCP Architecture & Adaptations

## 1. Built-in MCP Server Overview (`camcraft-cli 0.28.0`)

`NeoTech/Camcraft` ships a headless JSON-RPC 2.0 Model Context Protocol server directly inside its Rust CLI (`camcraft-cli mcp`), exposing **158 live tools**, **50 operation kinds**, **88 catalog tools**, **62 built-in machines**, and **27 shipped post processors** (`Fanuc`, `Haas`, `Siemens 840D`, `Heidenhain`, `Mazak`, `LinuxCNC`, `Tormach PathPilot`, Wire/Sinker EDM, Lathe, Plasma/Waterjet/Laser).

### Tool Inventory by Category (158 Tools)

Exact counts matching [`results/demo_bracket/camcraft_0.28/camcraft_mcp_inventory.json`](../results/demo_bracket/camcraft_0.28/camcraft_mcp_inventory.json):

| Category (`inventory` key) | Count | Representative Tools |
|---|---:|---|
| Tools, Holders & Assemblies (`tools_and_holders`) | 36 | `add_tool`, `edit_tool`, `set_tool`, `set_tool_number`, `set_tool_holder`, `set_tool_cutter_params`, `set_tool_assembly`, `convert_tool_step_to_profile` |
| Operations, Patterns & Recipes (`operations_and_recipes`) | 30 | `list_operation_types`, `add_operation`, `edit_operation`, `set_operation_geometry`, `set_operation_do_not_touch`, `create_pattern_folder`, `add_sketch_recipe`, `add_quick_op`, `save_cut_recipe` |
| Workholding & Fixtures (`workholding_and_fixtures`) | 23 | `add_builtin_vise`, `add_fixture_plate`, `place_on_plate`, `locate_part`, `get_fixture_findings`, `add_accessory`, `add_mod_vise_pair` |
| Stock, Setups & WCS (`stock_and_wcs`) | 19 | `fit_stock`, `set_stock`, `render_stock`, `set_wcs`, `set_work_offset`, `add_setup`, `place_setup_origin` |
| CAD Import & Feature Discovery (`cad_and_features`) | 17 | `import_model`, `detect_pockets`, `detect_holes`, `list_features`, `pick_in_box`, `lay_part_on_face`, `set_wcs_from_features`, `repair_model` |
| Project, Material & Cutting Data (`project_and_doc`) | 13 | `open_project`, `save_project`, `get_job`, `undo`, `redo`, `set_units`, `set_work_material`, `suggest_cutting_data`, `apply_cutting_data` |
| Posting & Machine Definitions (`posting_and_machines`) | 9 | `post`, `list_posts`, `select_post`, `preview_post`, `get_post_options`, `set_post_options`, `load_machine`, `edit_machine`, `save_post_script` |
| DXF / SVG / Sketch Profiles (`dxf_svg_sketch`) | 7 | `import_dxf`, `import_svg`, `move_dxf_profile`, `move_profile_chains`, `split_profile`, `insert_text`, `insert_outline_text` |
| Simulation & Verification (`simulation_verify_render`) | 2 | `generate`, `verify` |
| Other Specialized Tools (`other`) | 2 | `set_lathe_insert_zone`, `set_mod_jaw` |

### Built-in Safety Gates

1. **`--allow-post-save` opt-in:** `save_post_script` is refused by default so an agent cannot modify `.cps` post-processor scripts without explicit operator permission.
2. **Mandatory `verify` post gate:** `post` refuses to emit G-code whenever `verify` reports blocking gouge, shank/holder collision, or fixture findings.
3. **Stock-aware generation:** Thread milling checks the simulated stock left by prior operations and refuses to plunge into undrilled material; shank/holder envelopes are checked against the remaining stock and part model.
4. **Protected geometry (`set_operation_do_not_touch`):** Marks faces or edge chains with an explicit standoff clearance across flutes, shank, and holder.
5. **Transactional undo:** Every document mutation is a single undoable step (`undo` / `redo`), and `open_project(read_only=true)` supports read-only inspection.

## 2. Upstream Contributions & Open PRs Tracked

- **Merged upstream:** `#5110`, `#4646` (verification and toolpath generation hardening).
- **Open upstream PRs tracked:**
  - `#5118`: Signed `floor_stock` handling for 2D/3D operations.
  - `#5217`: Pocket retract feed control to prevent unintended rapid plunges between cleared levels (directly relevant to the `nc_check` zero-clearance `G0` finding observed in this benchmark!).

## 3. Fork Stock-Simulation Driver (`journeyman_job`)

Four commits on our local Apache-2.0 fork (`75d935f1b..eca344d98` atop `0.26.0`) add a standalone stock-simulation evaluation example (`crates/sim/examples/journeyman_job.rs`) for independent verification bake-offs:

- **`75d935f1b`:** Initial `journeyman_job` bake-off driver ingesting CAMotics projects or posed move rows into `stock_sim` for column-top comparison and deviation reporting.
- **`bb94d9191`:** X-axis tiling past 4096 cells, `--max-seg` move subdivision, `--shank` finite tool length enforcement on the field arm, and lattice-nudged reference sampling.
- **`6df27dbb7`:** `--out-closed-stl` closed column-stock mesh exporter (walls split at corner heights, saddles raised, `f32` heights) plus `--matrix` setup-to-part transformation.
- **`eca344d98`:** `--strike` per-tool move-by-move diagnostic reporting material contact above `tip + flute_length` on the column arm.

## 4. Practical Integration Tips

- **Stderr handling over stdio MCP:** `camcraft-cli mcp` writes `INFO` logs (e.g., post/machine discovery) to `stderr`. Always redirect `stderr` to a file or drain it asynchronously — leaving an unread `subprocess.PIPE` on `stderr` can fill the OS pipe buffer and stall `list_posts` or long `generate` calls.
- **Height references:** `HeightWire` accepts numeric values or `{"reference": "top_of_model" | "bottom_of_model" | "top_of_stock" | "bottom_of_stock", "offset": <mm>}` (not `"reference": "absolute"`).
- **Modelled chamfers:** On parts where chamfers are already modelled in the STEP solid, pick the outer chamfer edge chains at `Z = top - width` with `top_z = top_of_model` rather than the inclined chamfer faces themselves (picking the inclined faces shifts the chamfer inward by an extra `width` and causes an intentional gouge).
