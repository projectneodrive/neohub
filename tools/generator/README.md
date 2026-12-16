# Generator scripts

These scripts bootstrapped the KiCad files of this repository. **They overwrite the KiCad files.** Once you edit the
schematic or the board by hand in KiCad, treat the KiCad files as the source and do not rerun the scripts that would
overwrite them.

Run them with KiCad's Python (it has `pcbnew`, `numpy`, `shapely` and `PIL`), from this folder, with `-I`.
Set `KICAD_SHARE` if KiCad 10 is not in `C:/Program Files/KiCad/10.0`.

| Script | Does |
|---|---|
| `design.py` | Netlist source of truth: parts, values, LCSC numbers, pin → net |
| `gen_lib.py <repo>` | Builds `Libs/` (symbols, footprints, 3D models) and downloads the datasheets from LCSC |
| `custom_parts.py` | Footprints drawn from manufacturer drawings (vertical USB-C) and their box STEP models |
| `sheets.py <repo>` | Draws the schematic sheets (uses `draw.py`, `gen_sch.py`, `root_notes.txt`) |
| `gen_pro.py <repo>` | Writes `neohub.kicad_pro` (design rules, net classes, no ignored check) and `neohub.kicad_dru` |
| `checknet.py <netlist.xml>` | Compares a KiCad netlist export with `design.py` |
| `placement.py` | Board outline, part positions, USB-C hand fanout, terminal labels |
| `run_layout.sh` | Whole layout: netlist → `pcb_build.py` → `xyroute.py` → `pcb_apply.py` → DRC |

## The XY router (`xyroute.py`)

- **Fanout.** Each SMD pad gets a short orthogonal F.Cu stub to a via on the 0.5 mm grid. GND pads get their own via
  to the planes.
- **Routing.** In1.Cu takes only horizontal moves and In2.Cu only vertical ones, so every turn is a via. Nets are routed
  as Steiner-like trees with A* and negotiated congestion (PathFinder).
- **Clearances.** They are exact on the grid. 0.2 mm tracks and 0.5 mm vias can sit side by side at 0.15 mm, and
  hole-to-hole spacing is enforced. Battery-voltage nets (`HV_NETS` in `placement.py`) keep 0.6 mm on the outer
  layers: their vias, F.Cu stubs and pads.
- **Widths.**
  - 0.8 mm power nets and 0.5 mm medium nets, set in `placement.py`.
  - These narrow to 0.2 mm only within 2 mm of a terminal that a wide track cannot reach.
- **GND stitching vias** on a 2.5 mm grid only with `STITCH=1` (off for this board).
