# CamCraft guided run · threaded bracket

This is the CamCraft job used to write the December 3 Mastercam shop plan. It uses the original STEP, eight standard inch tools and 16 operations. The pictures below come from reopening that saved job in the pinned CamCraft fork. All 16 operations regenerated, native verification returned zero findings, and the Haas G20 repost matched the archived NC byte for byte. [Native project](program.camproj.gz) · [Posted NC](program.nc) · [Verification](native-verification.json) · [Render receipt and hashes](render.json)

![Full bracket with all 16 operation paths over the CamCraft stock](guided-toolpaths.png)

## What the post cuts

![Posted cutter-center paths for pocket rough and finish, open-slot wear and corner rest, edge breaks and both M6 threads](guided-features.png)

The pocket panels separate the helical roughing and floor/wall finishing operations. The pocket has vertical walls with R5 plan-view corners. In the open slot, T3 sizes the straight walls with D3 wear. T8 rest-roughs the square roots at three depths and finishes with D8 wear. The dotted line marks the open side of the part. The 1/8″ end mill leaves its own .0625″ radius in each square root. [Tool crib and 18-step shop route](../../../../docs/camcraft-process-plan.md) · [D3 and D8 checks](slot-comp.json)

The edge view shows three modeled 1 mm bevels, the two separate .010″ breaks on the fourth side, and the hole-mouth paths. The lower semicircular rim at the slot floor stayed on hold because the full-edge chamfer trial reached the adjacent walls. In the thread view each curve shows the front projection of one bore’s final-radius tool-tip motion. Each bore has ten ascending turns at 0.999998 mm mean pitch. At X95 the slot interrupts the upper part of the thread. Fit still requires a gauge. [Thread measurements](thread-motion.json)

## Stock after all 16 operations

![Isometric CamCraft stock after the finishing and thread operations](guided-stock.png)

CamCraft’s stock renderer colors material remaining above the reference in amber. At a 0.19844 mm grid and 0.01 mm tolerance it reported 1,026 cells with excess stock and zero gouge cells. Its heightfield gives a top-down stock height at each XY cell. The thread view above comes from the posted helix, which the heightfield cannot show. [Full-resolution top view](guided-stock-top.png) · [Native render measurements](render.json)

MillBill independently scored the posted NC at **99.47% of surface area within ±0.1 mm**, 0.299 cm³ excess and 0.013 cm³ raw gouge. The estimated cycle is **14.25 min** including thread motion. The standard surface score excludes the thread-mill sweep. Both remaining-stock replays recorded zero endmill plunges, zero rapids into stock and five intended T7 axial contacts. [Geometry score](score.json) · [0.10 mm replay](entry-0.1.json) · [0.05 mm replay](entry-0.05.json)

## What went to Mastercam

The shop received this CamCraft post and an 18-step Mastercam route. The route moves six countersinks ahead of the slot, calls for a 60° tangent lead on the D3 open chain, and splits the fourth-side break across the slot mouth. The posted CamCraft D3 guide closes in air with straight leads. The shop’s corrected Mastercam repost has its own result record. [Source operations, cutting parameters and destination route](process-plan.json) · [Mastercam shop handback](../../mastercam_shop_2026-12-03/README.md)

## Reproducing the views

Decompress `program.camproj.gz` beside the archive as `program.camproj`, keeping the repository’s [STEP](../../../../parts/demo_bracket/demo_bracket.step) in place. Open it in the [pinned CamCraft fork](https://github.com/dylanoliverdo-coder/Camcraft/commit/34c077d19e1d83165aec33e2d901a9b2be208104), generate, verify, and post with the saved Haas setup. Compare the repost and uncompressed project SHA-256 values with the render receipt. Use `render_stock` at 1440 × 920 with `view=iso` and the toolpath overlay on and off. The third native image uses `view=top` with the overlay off.

The [feature plotting script](../../../../harnesses/render_camcraft_process_plan.py) reads the archived NC with MillBill and checks the plotted finishing turns against the thread-motion receipt. Run it with `python harnesses/render_camcraft_process_plan.py --millbill-src <millbill>/src`. The [plan JSON](process-plan.json) preserves the handoff’s native data and ZIP-relative filenames. The public checkout stores the native project compressed.
