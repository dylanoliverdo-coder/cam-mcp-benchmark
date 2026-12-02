# Mastercam 2027 `.NET 10` (`NETHook3_0`) & C++20 SDK Developer Notes

Practical, public-safe implementation notes learned while building an MCP bridge and verification pipeline targeting **Mastercam 2027** (`.NET 10` managed add-in + C++20 native SDK helper). Zero proprietary SDK headers, binaries, or customer files are included.

## 1. Drill R-Plane Linking Requires `SaveLinkingParams()`

On `DrillOperation`, mutating linking height fields (such as `FeedPlane` / `Retract` / `TopOfStock` and their `*Incremental` flags) without calling the linking commit/save helper leaves the post processor emitting a stale `R` value even though the in-memory property appears updated. Always persist linking changes through the operation's linking-save path and verify via post-commit parameter read-back before marking an operation clean.

## 2. `Operation.Linking` Is a Field / Struct Copy, Not Only a Property

When snapshotting height modes (`DepthIncremental`, `TopStockIncremental`, `ClearanceIncremental`, `RetractIncremental`, `FeedPlaneIncremental`) via reflection, inspecting `Type.GetProperties()` alone misses value-type fields on some operation classes. Check both fields and properties (and write modified value-type structs back onto the owning operation before calling `Commit()`) so height-mode flips cannot silently drop or bypass read-back verification.

## 3. Parasolid Solid Queries Return Metres Regardless of Part Units

Solid-body B-rep queries bridged from Parasolid (such as solid face/edge extents and hole manager measurements) can return coordinates in **metres** even when the active Mastercam document is configured in inches or millimetres. Normalize explicitly against the active document unit system (`SettingsManager.Metric` -> `* 1000.0` for mm, `* 1000.0 / 25.4` for inch) and cross-check against `get_part_info` extents before exposing coordinates to downstream CAM tools.

## 4. Zero-Dialog World-Top Bounding Boxes

Avoid interactive view-dependent selection or modal dialog helpers when computing solid bounding boxes from a headless/MCP tool call. Preserve and restore the user's current entity selection around non-interactive bounding-box calculation in the World Top frame so read-only inspection tools (`inspect_solids`) remain safe under `HARD_READ_ONLY` without disturbing the active Mastercam session.

## 5. Native C++20 SDK Bridges: `JobSetupCore`, `DbId*`, `IFSweep` Tool Lengths, and `RangeCheck_CH.h`

- **Stock setup access:** Read active machine-group stock definitions through the 2027 job-setup core APIs rather than legacy `ogi.pg3` offsets, which can be unset or out of sync on freshly created machine groups.
- **Operation handles:** Use typed `DbId*` / operation-ID lookups cleanly across the managed/native boundary, and lazily load the native helper DLL (`NativeLibrary.TryLoad`) so the managed add-in degrades gracefully on seats without the native binary.
- **`IFSweep` Stock Model tool validation:** Mastercam's native Stock Model sweep engine (`IFSweep`) rejects tools with zero/null `flute_length`, `shoulder_length`, or overall `length` (`"unsupported tool or bad tool definition"`). Always populate physically valid `flute_length < shoulder_length < length` (plus `tip_angle` for drills and chamfer mills) when creating tools programmatically.
- **Single-TU header hygiene:** Certain C++ SDK utility headers (such as `RangeCheck_CH.h`) define non-inline symbols or global state that cause duplicate-symbol linker errors if included across multiple translation units; isolate SDK header includes into a single dedicated bridge `.cpp` translation unit behind a narrow `extern "C"` JSON ABI.
