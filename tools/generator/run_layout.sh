#!/bin/bash
# full layout pipeline: netlist -> board -> fanout/route -> apply -> DRC
set -e
cd "$(dirname "$0")"
R=$(cd ../.. && pwd)
KP=${KICAD_PYTHON:-"/c/Program Files/KiCad/10.0/bin/python.exe"}   # python with pcbnew + shapely
KC=${KICAD_CLI:-"/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"}
L=build
export SEED=${SEED:-4} ITERS=${ITERS:-300} NEIGH=${NEIGH:-6} PF_MAX=${PF_MAX:-3000}   # PathFinder settings that route the 70 x 80 mm board
mkdir -p $L
"$KC" sch export netlist --format kicadsexpr -o $L/net.net "$R/neohub.kicad_sch" >/dev/null
"$KP" -I pcb_build.py "$R" $L/net.net $L/geo.json
"$KP" -I xyroute.py $L/geo.json $L/routes.json $L/route.png | grep -v "^iter [1-9]"
"$KP" -I pcb_apply.py "$R" $L/routes.json
"$KC" pcb drc --schematic-parity --severity-all --refill-zones -o $L/drc.rpt "$R/neohub.kicad_pcb" | grep Found || true
grep -E "^\[" $L/drc.rpt | sed 's/:.*//' | sort | uniq -c
