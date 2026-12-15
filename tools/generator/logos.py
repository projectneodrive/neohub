"""Silkscreen logos as shapely geometry (mm, centred on 0,0, y down).
    neodrive(width)   Project Neodrive logo, traced from assets/neodrive_logo.jpg (projectneodrive.ch/img/logo.jpg)
    oshw(name)        Open Source Hardware logo from KiCad's stock Symbol.pretty footprints
Used by pcb_apply.py (KiCad python: PIL, numpy, shapely, pcbnew).
"""
import os
import numpy as np
from PIL import Image
from shapely.geometry import box, Polygon
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD_FP = os.environ.get("KICAD10_FOOTPRINT_DIR",
                          os.environ.get("KICAD_FOOTPRINT_DIR", r"C:\Program Files\KiCad\10.0\share\kicad\footprints"))


def _trace(mask, mm_per_px):
    """binary mask -> polygons: union of horizontal pixel runs, then drop the staircase points"""
    rects = []
    for y in range(mask.shape[0]):
        row = np.concatenate(([0], mask[y].astype(np.int8), [0]))
        d = np.diff(row)
        for x0, x1 in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]):
            rects.append(box(x0, y, x1, y + 1))
    g = unary_union(rects).simplify(0.6)
    return affinity.scale(g, mm_per_px, mm_per_px, origin=(0, 0))


def neodrive(width=22.0):
    im = np.asarray(Image.open(os.path.join(HERE, "assets", "neodrive_logo.jpg")).convert("RGB")).astype(int)
    lum = (im[..., 0] * 299 + im[..., 1] * 587 + im[..., 2] * 114) // 1000
    sat = im.max(-1) - im.min(-1)
    m = (lum < 170) | (sat > 60)            # dark leaf + text, and the four coloured speed lines
    ys, xs = np.nonzero(m)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    g = _trace(m, width / m.shape[1])
    g = unary_union([p for p in getattr(g, "geoms", [g]) if p.area > 0.05])     # drop JPEG specks
    b = g.bounds
    return affinity.translate(g, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)


def oshw(name="OSHW-Logo2_9.8x8mm_SilkScreen"):
    import pcbnew
    fp = pcbnew.FootprintLoad(os.path.join(KICAD_FP, "Symbol.pretty"), name)
    polys = []
    for it in fp.GraphicalItems():
        if it.GetLayer() != pcbnew.F_SilkS or it.GetClass() == "PCB_TEXT":
            continue
        sps = pcbnew.SHAPE_POLY_SET()
        it.TransformShapeToPolygon(sps, pcbnew.F_SilkS, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
        for i in range(sps.OutlineCount()):
            ring = lambda c: [(pcbnew.ToMM(c.CPoint(j).x), pcbnew.ToMM(c.CPoint(j).y)) for j in range(c.PointCount())]
            holes = [ring(sps.CHole(i, h)) for h in range(sps.HoleCount(i))]
            polys.append(Polygon(ring(sps.Outline(i)), holes).buffer(0))
    g = unary_union(polys)
    b = g.bounds
    return affinity.translate(g, -(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2)
