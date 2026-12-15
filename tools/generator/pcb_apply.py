"""Apply routes.json to pas2throttle.kicad_pcb: F.Cu stubs, vias, In1/In2 tracks, GND pours on F.Cu + B.Cu,
silkscreen labels and reference placement; fill zones and save.   KiCad python:
    python -I pcb_apply.py <repo> <routes.json>
"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union
import placement as PL

REPO, ROUTES = sys.argv[1], sys.argv[2]
PCB = os.path.join(REPO, "pas2throttle.kicad_pcb")
MM = pcbnew.FromMM
board = pcbnew.LoadBoard(PCB)
r = json.load(open(ROUTES))
nets = {n.GetNetname(): n for n in board.GetNetInfo().NetsByName().values()} if hasattr(board.GetNetInfo(), "NetsByName") else None
if nets is None or not nets:
    nets = {}
    for code in range(board.GetNetCount()):
        ni = board.FindNet(code)
        if ni:
            nets[ni.GetNetname()] = ni


def pt(x, y):
    return pcbnew.VECTOR2I(MM(PL.OX + x), MM(PL.OY + y))


LAYER = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "B.Cu": pcbnew.B_Cu}


def track(layer, net, w, a, b):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pt(*a)); t.SetEnd(pt(*b)); t.SetWidth(MM(w)); t.SetLayer(LAYER[layer]); t.SetNet(nets[net])
    board.Add(t)


for net, w, pts in r["stubs"]:
    for a, b in zip(pts, pts[1:]):
        track("F.Cu", net, w, a, b)
for layer, net, w, a, b in r["tracks"]:
    track(layer, net, w, a, b)
vd, vdrill = r["via"]
for net, x, y in r["vias"]:
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(x, y))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetWidth(MM(vd)); v.SetDrill(MM(vdrill)); v.SetNet(nets[net])
    board.Add(v)

# ------------------------------------------------------------------ GND pours, F.Cu and B.Cu
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(nets["GND"])
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((0, 0), (PL.W, 0), (PL.W, PL.H), (0, PL.H)):
        ol.Append(MM(PL.OX + x), MM(PL.OY + y))
    z.SetLocalClearance(MM(0.3))
    z.SetMinThickness(MM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefGap(MM(0.3))
    z.SetThermalReliefSpokeWidth(MM(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName("GND_" + ("TOP" if layer == pcbnew.F_Cu else "BOTTOM"))
    board.Add(z)

# ------------------------------------------------------------------ silkscreen
def to_poly(item, layer):
    sps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(sps, layer, 0, MM(0.01), pcbnew.ERROR_OUTSIDE)
    out = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        pts = [(pcbnew.ToMM(o.CPoint(j).x) - PL.OX, pcbnew.ToMM(o.CPoint(j).y) - PL.OY) for j in range(o.PointCount())]
        if len(pts) >= 3:
            out.append(Polygon(pts).buffer(0))
    return unary_union(out) if out else None


obst = []      # exposed copper (pads) + holes
silk = []      # existing silkscreen graphics
for fp in board.GetFootprints():
    for pad in fp.Pads():
        g = to_poly(pad, pcbnew.F_Cu)
        if g is not None:
            obst.append(g.buffer(0.2))
    for it in fp.GraphicalItems():
        if it.GetLayer() == pcbnew.F_SilkS and it.GetClass() != "PCB_TEXT":
            g = to_poly(it, pcbnew.F_SilkS)
            if g is not None:
                silk.append(g.buffer(0.15))
obst_u = unary_union(obst)
inner = box(0, 0, PL.W, PL.H).buffer(-PL.CORNER_R).buffer(PL.CORNER_R - 0.5)
placed = []


def free(geom):
    if not inner.contains(geom):
        return False
    if geom.intersects(obst_u):
        return False
    for s in silk + placed:
        if geom.intersects(s):
            return False
    return True


def add_text(s, x, y, size=1.0, bold=False, layer=pcbnew.F_SilkS, just=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(0.2 if bold else 0.15))
    t.SetPosition(pt(x, y))
    if just:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if just < 0 else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    board.Add(t)
    g = to_poly(t, layer)
    if layer == pcbnew.F_SilkS:
        if not free(g):
            print("WARNING label collides:", s)
        placed.append(g.buffer(0.15))
    return t


# terminal names + pin order (left -> right as seen from the top)
LABEL_AT = {"J4": (33.5, 11.0), "J5": (58.0, 11.0), "J6": (82.0, 11.0), "J7": (104.0, 11.0),
            "J1": (43.0, 39.5), "J3": (72.5, 39.5), "J2": (95.0, 42.5)}
for ref, (name, pins) in PL.TERM_LABELS.items():
    x0, rot = PL.P[ref][0], PL.P[ref][2]
    order = list(pins) if rot == 0 else list(reversed(pins))
    x, y = LABEL_AT[ref]
    add_text(name, x, y, 1.0, True)
    add_text(" ".join(order), x, y + 1.6, 0.8)
    add_text("<- " + ("wire entry: wall" if rot == 0 else "wire entry: wall"), x, y + 3.0, 0.8) if False else None
add_text("pas2throttle v0.1", 38.0, 32.0, 1.2, True)
add_text("In1 = X  In2 = Y", 38.0, 34.0, 0.8)

# reference designators: keep where they fit, else move around the part, else hide (they stay on F.Fab)
hidden = []
for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
    ref = fp.Reference()
    ref.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
    ref.SetTextThickness(MM(0.12))
    ref.SetKeepUpright(True)
    if fp.GetReference().startswith("H"):
        ref.SetVisible(False)
        continue
    fp.BuildCourtyardCaches()
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
    cx, cyy = pcbnew.ToMM(bb.Centre().x) - PL.OX, pcbnew.ToMM(bb.Centre().y) - PL.OY
    hw, hh = pcbnew.ToMM(bb.GetWidth()) / 2, pcbnew.ToMM(bb.GetHeight()) / 2
    cands = [(cx, cyy - hh - 0.55, 0), (cx, cyy + hh + 0.55, 0), (cx - hw - 1.3, cyy, 0), (cx + hw + 1.3, cyy, 0),
             (cx - hw - 0.55, cyy, 90), (cx + hw + 0.55, cyy, 90)]
    ok = False
    for x, y, a in cands:
        ref.SetTextAngleDegrees(a)
        ref.SetPosition(pt(x, y))
        g = to_poly(ref, pcbnew.F_SilkS)
        if g is not None and free(g):
            placed.append(g.buffer(0.15))
            ok = True
            break
    if not ok:
        ref.SetVisible(False)
        hidden.append(fp.GetReference())
print("hidden references:", len(hidden), hidden)

filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
pcbnew.SaveBoard(PCB, board)
print("tracks", len(board.GetTracks()), "zones", len(board.Zones()))
