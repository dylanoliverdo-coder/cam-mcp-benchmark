#!/usr/bin/env bash
# Lab replay of the December 3 shop handback: the corrected G20 repost and the held first lab post.
# Run from the benchmark repository root with MILLBILL_SRC set to a MillBill checkout at a7c55e0
# and FreeCADCmd on PATH or in FREECADCMD (see the repo README, "Reproduce the scores").
# Usage: bash results/demo_bracket/mastercam_shop_2026-12-03/lab-replay/run_replay.sh [out-dir]
set -u
here=results/demo_bracket/mastercam_shop_2026-12-03/lab-replay
out=${1:-out/shop-2026-12-03-replay}
setup=$here/setup.json
fc=()
[ -n "${FREECADCMD:-}" ] && fc=(--freecad-cmd "$FREECADCMD")
rc_all=0
for run in shop held-first; do
  nc=$here/$run/$run.nc
  mkdir -p "$out/$run"
  python harnesses/score_nc_millbill_exact.py --nc "$nc" --setup "$setup" "${fc[@]}" \
    --cache-dir out/brep-samples --out-dir "$out/$run/score" || rc_all=1
  for cell in 0.1 0.05; do
    # Exit 1 is expected here: the replay reports the six intended T7 countersink descents.
    python harnesses/check_demo_bracket_entries.py --nc "$nc" --setup "$setup" \
      --cell-mm "$cell" --threaded --out "$out/$run/entry-$cell.json"
    echo "$run entry $cell exit $?"
  done
done
exit $rc_all
