"""Build neohub.kicad_pcb (footprints, nets, outline) from the schematic netlist + placement.py,
then dump the pad geometry to JSON for the XY router.  Run with KiCad's python:
    python -I pcb_build.py <repo> <netlist.net> <geometry.json>
"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import sexp
import placement as PL

REPO, NETFILE, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
LIB = os.path.join(REPO, "Libs", "neohub.pretty")
PCB = os.path.join(REPO, "neohub.kicad_pcb")
MM = pcbnew.FromMM


def find(n, key):
    return [c for c in n if isinstance(c, list) and c and c[0] == key]


def one(n, key, default=None):
    r = find(n, key)
    return r[0][1] if r and len(r[0]) > 1 else default


def pt(x, y):
    return pcbnew.VECTOR2I(MM(PL.OX + x), MM(PL.OY + y))


# ------------------------------------------------------------------ netlist
tree = sexp.parse(open(NETFILE, encoding="utf-8").read())
comps = []
for c in find(find(tree, "components")[0], "comp"):
    props = {one(p, "name"): one(p, "value") for p in find(c, "property")}
    fields = {one(f, "name"): (f[2] if len(f) > 2 else "") for f in find(find(c, "fields")[0], "field")} if find(c, "fields") else {}
    sp = find(c, "sheetpath")[0]
    comps.append(dict(ref=one(c, "ref"), value=one(c, "value"), fp=one(c, "footprint"),
                      sheet_tstamps=one(sp, "tstamps"), tstamp=find(c, "tstamps")[0][1],
                      sheetname=props.get("Sheetname", ""), sheetfile=props.get("Sheetfile", ""),
                      dnp="dnp" in props, exclude_bom="exclude_from_bom" in props,
                      exclude_pos="exclude_from_pos_files" in props,
                      fields={k: v for k, v in fields.items() if k in ("LCSC", "MPN", "Datasheet", "Description")}))
padnet = {}
netnames = []
for n in find(find(tree, "nets")[0], "net"):
    name = one(n, "name")
    netnames.append(name)
    for nd in find(n, "node"):
        padnet[(one(nd, "ref"), one(nd, "pin"))] = name

# ------------------------------------------------------------------ board
if os.path.exists(PCB):
    os.remove(PCB)
board = pcbnew.NewBoard(PCB)
board.SetCopperLayerCount(4)
board.SetEnabledLayers(board.GetEnabledLayers())
nets = {}
for name in netnames:
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    nets[name] = ni

tb = board.GetTitleBlock()
tb.SetTitle("neohub")
tb.SetRevision("0.1")
tb.SetCompany("PAS / joystick to e-bike throttle adapter")
tb.SetComment(0, "4 layers: F.Cu GND + fanout | In1.Cu X only | In2.Cu Y only | B.Cu GND")

missing = [c["ref"] for c in comps if c["ref"] not in PL.P]
assert not missing, "not placed: %s" % missing
for c in comps:
    lib, name = c["fp"].split(":")
    assert lib == "neohub", c["fp"]
    fp = pcbnew.FootprintLoad(LIB, name)
    fp.SetFPIDAsString(c["fp"])
    fp.SetReference(c["ref"])
    fp.SetValue(c["value"])
    fp.SetPath(pcbnew.KIID_PATH(c["sheet_tstamps"] + c["tstamp"]))
    fp.SetSheetname(c["sheetname"])
    fp.SetSheetfile(c["sheetfile"])
    for k, v in c["fields"].items():
        fp.SetField(k, v)
        fld = fp.GetField(k)
        fld.SetVisible(False)
        fld.SetLayer(pcbnew.F_Fab)
    fp.SetDNP(c["dnp"])
    fp.SetExcludedFromBOM(c["exclude_bom"])
    fp.SetExcludedFromPosFiles(c["exclude_pos"])
    board.Add(fp)
    x, y, rot = PL.P[c["ref"]]
    fp.SetPosition(pt(x, y))
    if c["ref"] in PL.BOTTOM:
        fp.Flip(pt(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    for pad in fp.Pads():
        key = (c["ref"], pad.GetNumber())
        if key in padnet:
            pad.SetNet(nets[padnet[key]])

# ------------------------------------------------------------------ outline: rounded rectangle
r = PL.CORNER_R
W, H = PL.W, PL.H


def seg(a, b):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(*a)); s.SetEnd(pt(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
    board.Add(s)


def arc(c, start, mid, end):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(pt(*start), pt(*mid), pt(*end)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
    board.Add(s)


k = r * (1 - math.sqrt(0.5))
seg((r, 0), (W - r, 0)); seg((W, r), (W, H - r)); seg((W - r, H), (r, H)); seg((0, H - r), (0, r))
arc(None, (W - r, 0), (W - k, k), (W, r))
arc(None, (W, H - r), (W - k, H - k), (W - r, H))
arc(None, (r, H), (k, H - k), (0, H - r))
arc(None, (0, r), (k, k), (r, 0))

# ------------------------------------------------------------------ antenna keep-out (all copper layers)
ka = pcbnew.ZONE(board)
ka.SetIsRuleArea(True)
ka.SetLayerSet(pcbnew.LSET.AllCuMask(4))
for f in (ka.SetDoNotAllowTracks, ka.SetDoNotAllowVias, ka.SetDoNotAllowPads, ka.SetDoNotAllowZoneFills):
    f(True)
ka.SetDoNotAllowFootprints(False)
ka.SetZoneName("antenna keepout (board)")
ax0, ay0, ax1, ay1 = PL.ANT_KEEPOUT
ka.Outline().NewOutline()
# the router keeps out of the full rectangle; the DRC rule area is 0.1 mm smaller on its three inner sides, so
# copper the router puts right at the boundary is never judged as touching (DRC versions differ on contact)
for x, y in ((ax0, ay0 + 0.1), (ax1 - 0.1, ay0 + 0.1), (ax1 - 0.1, ay1 - 0.1), (ax0, ay1 - 0.1)):
    ka.Outline().Append(pt(x, y))
board.Add(ka)

pcbnew.SaveBoard(PCB, board)

# ------------------------------------------------------------------ geometry dump for the router
def bxy(v):
    return (round(pcbnew.ToMM(v.x) - PL.OX, 4), round(pcbnew.ToMM(v.y) - PL.OY, 4))


def poly_of(sps):
    out = []
    for i in range(sps.OutlineCount()):
        o = sps.Outline(i)
        out.append([bxy(o.CPoint(j)) for j in range(o.PointCount())])
    return out


geo = {"pads": [], "courtyards": {}, "keepouts": [], "fps": {}}
for fp in board.GetFootprints():
    ref = fp.GetReference()
    geo["fps"][ref] = dict(pos=bxy(fp.GetPosition()), rot=fp.GetOrientationDegrees(), fpid=fp.GetFPIDAsString())
    fp.BuildCourtyardCaches()
    cy = fp.GetCourtyard(pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd)
    geo["courtyards"][ref] = poly_of(cy) if cy.OutlineCount() else []
    for pad in fp.Pads():
        sps = pcbnew.SHAPE_POLY_SET()
        side = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        pad.TransformShapeToPolygon(sps, side, 0, MM(0.005), pcbnew.ERROR_INSIDE)
        attr = pad.GetAttribute()
        geo["pads"].append(dict(
            ref=ref, num=pad.GetNumber(), net=pad.GetNetname(), bottom=side == pcbnew.B_Cu,
            pos=bxy(pad.GetPosition()), poly=poly_of(sps),
            size=(round(pcbnew.ToMM(pad.GetBoundingBox().GetWidth()), 4), round(pcbnew.ToMM(pad.GetBoundingBox().GetHeight()), 4)),
            tht=attr in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH), npth=attr == pcbnew.PAD_ATTRIB_NPTH,
            drill=round(pcbnew.ToMM(max(pad.GetDrillSize().x, pad.GetDrillSize().y)), 3)))
    for z in fp.Zones():
        if z.GetIsRuleArea():
            geo["keepouts"].append(poly_of(z.Outline()))
geo["keepouts"].append([[(ax0, ay0), (ax1, ay0), (ax1, ay1), (ax0, ay1)]])
json.dump(geo, open(OUT, "w"), indent=0)
print("footprints", len(board.GetFootprints()), "nets", len(nets), "pads", len(geo["pads"]))
