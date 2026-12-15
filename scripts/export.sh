#!/usr/bin/env bash
# Export everything needed to review and order the board into exports/.
# Used by .github/workflows/export.yml; also runs locally:
#   scripts/export.sh
#   KICAD_CLI="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe" PYTHON=python scripts/export.sh   (Windows, Git Bash)
#
# Always (schematic):   schematic PDF, ERC report, netlist, JLCPCB BOM
# Once the board exists (neohub.kicad_pcb):
#                       DRC report, layout PDF, 4-layer gerbers + drill zip, JLCPCB CPL (placement), STEP, 3D renders
set -euo pipefail
cd "$(dirname "$0")/.."

KICAD_CLI=${KICAD_CLI:-kicad-cli}
PYTHON=${PYTHON:-python3}
NAME=neohub
OUT=exports
FAB="$OUT/fabrication"

mkdir -p "$OUT"

echo "== Schematic PDF (root sheet + all sub-sheets)"
"$KICAD_CLI" sch export pdf "$NAME.kicad_sch" --output "$OUT/${NAME}_schematic.pdf"

echo "== ERC (fails the job on errors, warnings are only reported)"
"$KICAD_CLI" sch erc "$NAME.kicad_sch" --output "$OUT/${NAME}_erc.rpt" --severity-all
"$KICAD_CLI" sch erc "$NAME.kicad_sch" --output "$OUT/.erc_errors.rpt" --severity-error --exit-code-violations \
  || { rc=$?; cat "$OUT/.erc_errors.rpt"; exit $rc; }   # show what failed in the CI log
rm -f "$OUT/.erc_errors.rpt"

echo "== Netlist"
"$KICAD_CLI" sch export netlist "$NAME.kicad_sch" --format kicadsexpr --output "$OUT/$NAME.net"

echo "== BOM (JLCPCB format: Comment, Designator, Footprint, LCSC)"
mkdir -p "$FAB"
"$KICAD_CLI" sch export bom "$NAME.kicad_sch" --output "$FAB/${NAME}_bom_jlc.csv" \
  --fields 'Value,Reference,${FOOTPRINT_NAME},LCSC,MPN,${QUANTITY}' \
  --labels 'Comment,Designator,Footprint,LCSC,MPN,Qty' \
  --group-by 'Value,Footprint,LCSC' --exclude-dnp --ref-range-delimiter ''

if [ ! -f "$NAME.kicad_pcb" ]; then
  echo "== No $NAME.kicad_pcb yet: skipping layout PDF, gerbers, CPL, STEP and renders"
  ls -la "$OUT" "$FAB"
  exit 0
fi

echo "== DRC with schematic parity (fails the job on errors, warnings are only reported)"
"$KICAD_CLI" pcb drc "$NAME.kicad_pcb" --output "$OUT/${NAME}_drc.rpt" --severity-all --schematic-parity
"$KICAD_CLI" pcb drc "$NAME.kicad_pcb" --output "$OUT/.drc_errors.rpt" --severity-error --schematic-parity --exit-code-violations \
  || { rc=$?; cat "$OUT/.drc_errors.rpt"; exit $rc; }   # show what failed in the CI log
rm -f "$OUT/.drc_errors.rpt"

echo "== Layout PDF (one page per layer)"
"$KICAD_CLI" pcb export pdf "$NAME.kicad_pcb" --output "$OUT/${NAME}_layout.pdf" \
  --mode-multipage \
  --layers F.SilkS,F.Cu,In1.Cu,In2.Cu,B.Cu,B.SilkS,F.Fab,B.Fab \
  --common-layers Edge.Cuts \
  --include-border-title

echo "== Gerbers + drill (JLCPCB, 4 layers: F.Cu / In1.Cu / In2.Cu / B.Cu)"
GERB=$(mktemp -d)
trap 'rm -rf "$GERB"' EXIT
"$KICAD_CLI" pcb export gerbers "$NAME.kicad_pcb" --output "$GERB/" \
  --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
  --subtract-soldermask --no-netlist
"$KICAD_CLI" pcb export drill "$NAME.kicad_pcb" --output "$GERB/" \
  --format excellon --drill-origin absolute --excellon-units mm \
  --excellon-separate-th --generate-map --map-format gerberx2
rm -f "$FAB/${NAME}_gerbers.zip"
"$PYTHON" -c 'import sys, os, zipfile
src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(src)):
        z.write(os.path.join(src, f), f)' "$GERB" "$FAB/${NAME}_gerbers.zip"

echo "== CPL / placement (JLCPCB format)"
"$KICAD_CLI" pcb export pos "$NAME.kicad_pcb" --output "$GERB/pos.csv" \
  --format csv --units mm --side both --exclude-dnp
"$PYTHON" scripts/jlc_cpl.py "$GERB/pos.csv" "$FAB/${NAME}_cpl_jlc.csv"

echo "== 3D STEP"
"$KICAD_CLI" pcb export step "$NAME.kicad_pcb" --output "$OUT/$NAME.step" --force --subst-models

echo "== 3D renders"
for side in top bottom; do
  "$KICAD_CLI" pcb render "$NAME.kicad_pcb" --output "$OUT/${NAME}_3d_${side}.png" \
    --side "$side" --rotate '-35,0,25' --perspective --quality high \
    --background opaque --width 1600 --height 1000 --zoom 0.7
done

ls -la "$OUT" "$FAB"
