"""Convert a KiCad position file (kicad-cli pcb export pos --format csv) to the JLCPCB CPL format.

usage: python3 scripts/jlc_cpl.py pos.csv out_cpl.csv

JLCPCB expects: Designator, Mid X, Mid Y, Layer (Top/Bottom), Rotation.
Some footprints have a different zero-rotation than the JLC library: check the placement preview
on the JLCPCB order page and add per-footprint corrections to ROT_FIX if a part shows up rotated.
"""
import csv
import sys

# footprint name -> degrees added to the KiCad rotation
ROT_FIX = {}


def main(src, dst):
    with open(src, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in rows:
            ref = r["Ref"]
            if ref.startswith(("H", "#")):  # mounting holes, virtual symbols
                continue
            fp = r["Package"].split(":")[-1]
            rot = (float(r["Rot"]) + ROT_FIX.get(fp, 0)) % 360
            layer = "Top" if r["Side"].lower().startswith("top") else "Bottom"
            w.writerow([ref, "%.3fmm" % float(r["PosX"]), "%.3fmm" % float(r["PosY"]), layer, "%g" % rot])
    print("CPL: %d parts -> %s" % (len(rows), dst))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
