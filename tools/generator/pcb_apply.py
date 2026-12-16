"""Apply routes.json to neohub.kicad_pcb: F.Cu stubs, vias, In1/In2 tracks, GND pours on F.Cu + B.Cu,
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
PCB = os.path.join(REPO, "neohub.kicad_pcb")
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


for key, layer in (("stubs", "F.Cu"), ("bstubs", "B.Cu")):
    for net, w, pts in r.get(key, []):
        for a, b in zip(pts, pts[1:]):
            track(layer, net, w, a, b)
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
        g = to_poly(pad, pcbnew.F_Cu) if pad.IsOnLayer(pcbnew.F_Cu) else None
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


obst_b = []
for fp in board.GetFootprints():
    for pad in fp.Pads():
        if pad.IsOnLayer(pcbnew.B_Cu):
            g = to_poly(pad, pcbnew.B_Cu)
            if g is not None:
                obst_b.append(g.buffer(0.2))
obst_b = unary_union(obst_b)
placed_b = []


def add_btext(s, x, y, size=0.8, angle=0, bold=False, just=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(pcbnew.B_SilkS)
    t.SetMirrored(True)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(0.2 if bold else 0.15))
    t.SetTextAngleDegrees(angle)
    t.SetPosition(pt(x, y))
    if just:    # as read from the bottom: -1 = text grows to the left of x on the top view, +1 = to the right
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if just > 0 else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    board.Add(t)
    g = to_poly(t, pcbnew.B_SilkS)
    if not inner.contains(g) or g.intersects(obst_b) or any(g.intersects(p) for p in placed_b):
        print("WARNING bottom label collides:", s)
    placed_b.append(g.envelope.buffer(0.15))     # whole text box: thin logo strokes must not slip between glyphs


# ---- terminals (bottom side, the butted terminals leave no room on top): pin names next to each pin + name
for ref, (name, pins) in PL.TERM_LABELS.items():
    fp = board.FindFootprintByReference(ref)
    pp = {int(p.GetNumber()): (pcbnew.ToMM(p.GetPosition().x) - PL.OX, pcbnew.ToMM(p.GetPosition().y) - PL.OY)
          for p in fp.Pads()}
    rot = PL.P[ref][2]
    ux, uy = {0: (0, -1), 180: (0, 1), 90: (-1, 0), 270: (1, 0)}[rot]          # towards the board inside
    for n, nm in enumerate(pins, 1):
        x, y = pp[n]
        if rot in (90, 270):
            add_btext(nm, x + ux * 2.6, y, 0.8, 0, just=0)
        else:
            add_btext(nm, x, y + uy * 2.2, 0.8)
    xs = [v[0] for v in pp.values()]
    ys = [v[1] for v in pp.values()]
    cx, cyy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    if rot in (90, 270):
        add_btext(name, cx + ux * 4.6, cyy, 1.0, 90, True)
    else:
        add_btext(name, cx, cyy + uy * 3.5, 1.0, 0, True)

NOTES = ("neohub v0.1   In1 = X  In2 = Y", "github.com/projectneodrive/neohub", "",
         "DRIVER L / R: 10 wires, Bafang main-cable order",
         "S1..S4 / S1..S3: serial or aux, set in firmware",
         "BAT, KEY: BATTERY VOLTAGE - pot or coat",
         "JP9 0R: display BAT from L, JP10: from R",
         "JP11 / JP12 0R: display KEY to driver L / R",
         "JP13 bridged: CAN 120R termination",
         "CHECK VOLTAGES BEFORE CONNECTING")
for k, line in enumerate(NOTES):
    if line:
        add_btext(line, 43.0, 37.0 + 1.5 * k, 0.8, 0, k in (0, len(NOTES) - 1))


# ---- logos (bottom silkscreen, mirrored so they read from the bottom): nearest free spot to the wanted centre
def add_blogo(name, geom, want):
    from shapely import affinity
    g0 = affinity.scale(geom, -1, 1, origin=(0, 0))
    cands = sorted(((x * 0.5, y * 0.5) for x in range(0, 2 * int(PL.W)) for y in range(0, 2 * int(PL.H))),
                   key=lambda c: math.hypot(c[0] - want[0], c[1] - want[1]))
    for cx, cy in cands:
        g = affinity.translate(g0, cx, cy)
        if inner.contains(g) and not g.intersects(obst_b) and not any(g.intersects(p) for p in placed_b):
            break
    else:
        print("WARNING no room for logo", name)
        return
    for p in getattr(g, "geoms", [g]):
        sps = pcbnew.SHAPE_POLY_SET()
        o = sps.NewOutline()
        for x, y in list(p.exterior.coords)[:-1]:
            sps.Append(MM(PL.OX + x), MM(PL.OY + y), o)
        for ring in p.interiors:
            h = sps.NewHole(o)
            for x, y in list(ring.coords)[:-1]:
                sps.Append(MM(PL.OX + x), MM(PL.OY + y), o, h)
        sps.Fracture()
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
        s.SetPolyShape(sps)
        s.SetFilled(True)
        s.SetWidth(0)
        s.SetLayer(pcbnew.B_SilkS)
        board.Add(s)
    placed_b.append(g.buffer(0.3))
    print("logo %s at (%.1f, %.1f)" % (name, cx, cy))


import logos
add_blogo("Project Neodrive", logos.neodrive(22.0), (14.0, 42.0))
add_blogo("OSHW", logos.oshw("OSHW-Logo2_9.8x8mm_SilkScreen"), (15.5, 56.5))

# reference designators: keep where they fit, else move around the part, else hide (they stay on F.Fab)
hidden = []
for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
    ref = fp.Reference()
    ref.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
    ref.SetTextThickness(MM(0.12))
    ref.SetKeepUpright(True)
    if fp.GetReference().startswith("H") or (fp.GetReference().startswith("JP") and len(fp.GetReference()) > 4):
        # holes; matrix jumpers are named by the row / column silkscreen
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

# ------------------------------------------------------------------ board dimensions (User.1)
for a, b, height, vertical in PL.DIMENSIONS:
    dm = pcbnew.PCB_DIM_ORTHOGONAL(board)
    dm.SetLayer(pcbnew.User_1)
    dm.SetStart(pt(*a)); dm.SetEnd(pt(*b))
    dm.SetOrientation(pcbnew.PCB_DIM_ORTHOGONAL.DIR_VERTICAL if vertical else pcbnew.PCB_DIM_ORTHOGONAL.DIR_HORIZONTAL)
    dm.SetHeight(MM(height))
    dm.SetUnitsMode(pcbnew.DIM_UNITS_MODE_AUTOMATIC)
    dm.SetUnitsFormat(pcbnew.DIM_UNITS_FORMAT_NO_SUFFIX)
    dm.SetSuppressZeroes(True)
    dm.SetLineThickness(MM(0.1))
    dm.Update()
    board.Add(dm)

filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
pcbnew.SaveBoard(PCB, board)
print("tracks", len(board.GetTracks()), "zones", len(board.Zones()))
