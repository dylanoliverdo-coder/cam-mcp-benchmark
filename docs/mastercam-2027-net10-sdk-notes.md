# Mastercam 2027 `.NET 10` (`NETHook3_0`) & C++20 SDK Developer Notes

Practical, public-safe implementation notes learned while building an MCP bridge and verification pipeline targeting **Mastercam 2027** (`.NET 10` managed add-in + C++20 native SDK helper). Zero proprietary SDK headers, binaries, or customer files are included.

## 1. Drill linking and the posted R plane

On the Mastercam 2027 build we tested, the drill save path uses the retract incremental setting for the same stored mode used by the feed plane. The bridge keeps `FeedPlaneIncremental` and `RetractIncremental` aligned for `DrillOperation`, commits through the managed operation API, and reads the linking modes back from the saved operation. Check the posted canned-cycle R plane independently. `Operation.SaveLinkingParams()` is a private implementation method in the installed 2026 and 2027 assemblies.

## 2. `Operation.Linking` is a public field

In the installed 2026 and 2027 assemblies, the public `Operation.Linking` field holds a reference type. Inspect public fields and properties when discovering members. The bridge checks all five incremental modes on a fresh operation read after commit: depth, top stock, clearance, retract, and feed plane.

## 3. Parasolid Solid Queries Return Metres Regardless of Part Units

Solid-body B-rep queries bridged from Parasolid (such as solid face/edge extents and hole manager measurements) can return coordinates in **metres** even when the active Mastercam document is configured in inches or millimetres. Normalize explicitly against the active document unit system (`SettingsManager.Metric` -> `* 1000.0` for mm, `* 1000.0 / 25.4` for inch) and cross-check against `get_part_info` extents before exposing coordinates to downstream CAM tools.

## 4. Zero-Dialog World-Top Bounding Boxes

Avoid interactive view-dependent selection or modal dialog helpers when computing solid bounding boxes from a headless/MCP tool call. Preserve and restore the user's current entity selection around non-interactive bounding-box calculation in the World Top frame so read-only inspection tools (`inspect_solids`) remain safe under `HARD_READ_ONLY` without disturbing the active Mastercam session.

## 5. Native C++20 SDK Bridges: `JobSetupCore`, `DbId*`, `IFSweep` Tool Lengths, and `RangeCheck_CH.h`

- **Stock setup access:** Read active machine-group stock definitions through the 2027 job-setup core APIs rather than legacy `ogi.pg3` offsets, which can be unset or out of sync on freshly created machine groups.
- **Operation handles:** Use typed `DbId*` / operation-ID lookups cleanly across the managed/native boundary, and lazily load the native helper DLL (`NativeLibrary.TryLoad`) so the managed add-in degrades gracefully on seats without the native binary.
- **`IFSweep` Stock Model tool validation:** The native sweep reported a bad tool definition with incomplete tool geometry. The bridge validates `0 < flute_length < shoulder_length < length` before applying a typed edit.
- **Single-TU header hygiene:** Certain C++ SDK utility headers (such as `RangeCheck_CH.h`) define non-inline symbols or global state that cause duplicate-symbol linker errors if included across multiple translation units; isolate SDK header includes into a single dedicated bridge `.cpp` translation unit behind a narrow `extern "C"` JSON ABI.

## 6. Tool geometry, operation pitch, and dirty operations

Tool pitch is a length per turn in the tool's units at the bridge boundary. For the inch-mode M6×1 thread mill, the bridge accepts `1/25.4` inches per turn and Mastercam stores 25.4 TPI. The thread operation has its own pitch and must be set separately. The bridge takes a full included angle for the thread profile and writes the SDK half-angle. For chamfer mills, the native tip-angle field represents the flank angle.

Typed tool edits bind approval to the document revision and the original tool geometry. The managed add-in commits the edit, checks persisted geometry, and marks each referencing operation dirty. Regenerate those operations before posting. The default post gate refuses dirty operations. [Shop verification](../results/demo_bracket/mastercam_2027_operator_assisted/README.md#operator-assistance)

## 7. Export a saved Stock Model

The combined 2027 regeneration and export command produced zero bytes on the public bracket despite reporting regeneration success. A separate `OperationsManager.ExportStockModelToSTL(opId, path)` call on a clean Stock Model after reopening the saved project exported both meshes on the lab seat. The successful sequence follows the 2026 harness, which exports an existing Stock Model. In a later in-session rerun, the bridge reported successful regeneration while the new Stock Model stayed dirty. A second request and an explicit managed regeneration left it dirty, so the export was still held on that run. [Native exports and mesh checks](../results/demo_bracket/mastercam_2027_operator_assisted/README.md#lab-follow-up-native-stock-export)

On December 3 the shop checked the same question on op 38. After the first reopen, explicit regen included `OperationsManager.RefreshOperationsManager(true)` and still returned op 38 dirty. After the second reopen, the open-file summary counted one dirty operation and the subsequent per-op readback showed op 38 clean. A separate export wrote 490,184 bytes. The receipts establish that order. The internal transition to clean remains unexplained. [Timed shop sequence](../results/demo_bracket/mastercam_shop_2026-12-03/README.md#stock-model-export-sequence)

## 8. Check open-chain travelbefore choosing compensation

Mastercam can reverse an open chain assembled from wireframe, even when the input entities were drawn in the intended order. Assign the compensation side against the actual travel direction. Multiplane AutoContour uses tool-plane chain geometry and the clear side of the part for this decision. On the bracket, a correct G41 slot floor pass has cutter centers at Y39 and Y41 mm, with the lower wall traversed toward the opening and the upper wall traversed toward the root. The programmed center path already includes the nominal cutter radius. [Posted finish evidence](../results/demo_bracket/shop_finish/README.md#cutter-compensation)

An air-entry replay only checks the stock present during approach and rapid moves. The wrong-sided finish passed those checks and still cut deep into the walls. Verify the posted cutter sweep against the protected part surfaces as well.
