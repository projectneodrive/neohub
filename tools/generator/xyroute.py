"""Strict XY router for neohub (4 layers).

  F.Cu  : components, short orthogonal fanout stubs pad -> via, GND pour
  In1.Cu: horizontal tracks only
  In2.Cu: vertical tracks only
  B.Cu  : GND pour
Every non-GND SMD pad gets a via (fanout), every GND pad gets a stitching via; the inner layers are routed
on a 0.5 mm grid with negotiated congestion (PathFinder).  Usage:
    python -I xyroute.py geo.json routes.json [preview.png]
"""
import sys, os, json, math, heapq, time, random
random.seed(int(os.environ.get('SEED', '1')))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.strtree import STRtree
import placement as PL

GEO, OUT = sys.argv[1], sys.argv[2]
PNG = sys.argv[3] if len(sys.argv) > 3 else None
g = json.load(open(GEO))

STEP = 0.5
NX, NY = int(PL.W / STEP) + 1, int(PL.H / STEP) + 1
NN = NX * NY
CLR = 0.15            # board rule
M = 0.01              # margin for polygon approximations (pads); centre-line geometry is exact
EDGE = 0.3            # copper to board edge
HOLE = 0.3            # copper to NPTH hole (= board edge clearance, holes count as edges)
VIA_D, VIA_DRILL = 0.5, 0.3
W_SIG, W_PWR, W_MED = 0.2, 0.8, 0.5
W_STUB_PWR = 0.5
R = {0: W_SIG / 2, 1: W_PWR / 2, 2: VIA_D / 2, 3: W_MED / 2, 4: VIA_D / 2}
# element classes: 0 signal, 1 power, 2 via, 3 medium, 4 via of a battery-voltage net
CLR_HV = PL.CLR_HV    # battery-voltage copper on the outer layers: vias, F.Cu stubs and pads, THT pads
VIAS = (2, 4)
QS = (0, 1, 2, 3, 4)


def gapc(e, q):
    """copper gap between elements of class e and q: 0.6 mm between a battery-voltage via and any other via
    (both reach F.Cu and B.Cu), else the board rule (tracks are inner-layer only)"""
    return CLR_HV if e in VIAS and q in VIAS and 4 in (e, q) else CLR


def gaps(q, hv):
    """gap between an element of class q and a static outer-layer object (pad, stub, fanout via); hv: object on a
    battery-voltage net"""
    return CLR_HV if q in VIAS and (hv or q == 4) else CLR


def short(n):
    return n.rsplit("/", 1)[-1]


POWER = set(PL.POWER_NETS)
netnames = sorted({p["net"] for p in g["pads"] if p["net"]})
NID = {n: i for i, n in enumerate(netnames)}
HVID = {NID[n] for n in netnames if short(n) in PL.HV_NETS}
GND = NID["GND"]
ROUTABLE = {n for n in netnames if not n.startswith("unconnected")}
ncls = {n: (1 if short(n) in POWER else 3 if short(n) in PL.MEDIUM_NETS else 0) for n in netnames}
WIDTH = {0: W_SIG, 1: W_PWR, 3: W_MED}

board = Polygon(box(0, 0, PL.W, PL.H)).buffer(-PL.CORNER_R).buffer(PL.CORNER_R, resolution=32)
keepouts = [Polygon(k[0]) for k in g["keepouts"]]
xs = (np.arange(NN) % NX) * STEP
ys = (np.arange(NN) // NX) * STEP


def nid(ix, iy):
    return iy * NX + ix


def node_of(x, y):
    return nid(int(round(x / STEP)), int(round(y / STEP)))


def nxy(n):
    return ((n % NX) * STEP, (n // NX) * STEP)


# ------------------------------------------------------------------ pads
pads = []
for p in g["pads"]:
    poly = Polygon(p["poly"][0]) if p["poly"] and len(p["poly"][0]) >= 3 else Point(p["pos"]).buffer(p["size"][0] / 2)
    if p["npth"]:
        poly = Point(p["pos"]).buffer(p["drill"] / 2, resolution=16)
    pads.append(dict(p, geom=poly, nid=NID.get(p["net"], -1) if p["net"] else -1))

# ------------------------------------------------------------------ static masks (through-all items: THT pads, NPTH, edge, keepout, vias)
# stat[q][n]: -1 free, -2 blocked for every net, k>=0 usable by net k only
stat = {q: np.full(NN, -1, np.int32) for q in QS}
statF = np.full(NN, -1, np.int32)        # F.Cu obstacles, for via placement
statF4 = np.full(NN, -1, np.int32)       # the same for a battery-voltage via (0.6 mm from everything)


def mark(arr, geom, net, dist):
    minx, miny, maxx, maxy = geom.bounds
    ix0, ix1 = max(0, int((minx - dist) / STEP) - 1), min(NX - 1, int((maxx + dist) / STEP) + 1)
    iy0, iy1 = max(0, int((miny - dist) / STEP) - 1), min(NY - 1, int((maxy + dist) / STEP) + 1)
    ii = np.array([nid(ix, iy) for iy in range(iy0, iy1 + 1) for ix in range(ix0, ix1 + 1)])
    if len(ii) == 0:
        return
    d = shapely.distance(geom, shapely.points(xs[ii], ys[ii]))
    hit = ii[d < dist]
    if net < 0:
        arr[hit] = -2
    else:
        cur = arr[hit]
        arr[hit] = np.where((cur == -1) | (cur == net), net, -2)


# board edge + antenna keepout
inside = {q: shapely.contains_xy(board.buffer(-(EDGE + R[q] + M)), xs, ys) for q in QS}
for q in QS:
    stat[q][~inside[q]] = -2
    for k in keepouts:
        mark(stat[q], k, -2, R[q] + M)
for sf in (statF, statF4):
    sf[~inside[2]] = -2
    for k in keepouts:
        mark(sf, k, -2, R[2] + M)

for p in pads:
    if p["tht"]:
        drill = Point(p["pos"]).buffer(p["drill"] / 2, resolution=16)
        for arr in (stat[2], stat[4], statF, statF4):
            mark(arr, drill, -2, VIA_DRILL / 2 + 0.25 + M)
        for sf in (statF, statF4):
            mark(sf, p["geom"], -2, R[2] + 0.02)
    elif not (p["nid"] == GND and min(p["size"]) >= 1.0):
        for sf in (statF, statF4):
            mark(sf, p["geom"], -2, R[2] + 0.02)
for p in pads:
    hv = p["nid"] in HVID
    if p["tht"]:
        for q in QS:
            mark(stat[q], p["geom"], -2 if p["npth"] else p["nid"], R[q] + (HOLE if p["npth"] else gaps(q, hv)) + M)
    for sf, q in ((statF, 2), (statF4, 4)):
        mark(sf, p["geom"], -2 if p["npth"] else p["nid"], R[2] + (HOLE if p["npth"] else gaps(q, hv)) + M)

# ------------------------------------------------------------------ F.Cu objects for fanout checks
fitems = []          # (core geometry, net, inflate radius): copper = core buffered by inflate
for p in pads:
    if not p["npth"]:
        fitems.append((p["geom"], p["nid"], M))
holes = [p["geom"] for p in pads if p["npth"]]
stubs, vias = [], []          # stubs: (net, width, pts) ; vias: (net, x, y)
via_nodes = {}                # node -> net


def add_via(net, x, y):
    vias.append((net, x, y))
    n = node_of(x, y)
    via_nodes[n] = net
    fitems.append((Point(x, y), net, VIA_D / 2))
    e = 4 if net in HVID else 2
    for q in QS:
        mark(stat[q], Point(x, y), net, R[e] + R[q] + gapc(e, q) - 1e-9)     # on-grid: exact
    mark(statF, Point(x, y), net, R[e] + R[2] + gapc(e, 2) - 1e-9)
    mark(statF4, Point(x, y), net, R[e] + R[4] + gapc(e, 4) - 1e-9)
    for q in VIAS:
        mark(stat[q], Point(x, y), -2, VIA_DRILL + 0.25 - 1e-9)     # hole to hole, any net


def add_stub(net, w, pts):
    stubs.append((net, w, pts))
    for v in pts:       # no router via may swallow a stub corner/end off-centre
        for sf in (statF, statF4):
            mark(sf, Point(v), -2, VIA_D / 2 + 0.01)
    ls = LineString(pts) if len(pts) > 1 else Point(pts[0])
    fitems.append((ls, net, w / 2))
    mark(statF, ls, net, R[2] + w / 2 + gaps(2, net in HVID) - 1e-9)
    mark(statF4, ls, net, R[4] + w / 2 + gaps(4, net in HVID) - 1e-9)


handled = set()
# ---- hand-made USB-C fanout
ux, uy, _ = PL.P["J8"]
usbnet = {short(p["net"]): p["net"] for p in pads if p["ref"] in ("J8", "R101", "R102") and p["net"]}
for net, w, pts in PL.USB_STUBS:
    add_stub(NID[usbnet[net]], w, [(ux + a, uy + b) for a, b in pts])
for net, a, b in PL.USB_VIAS:
    add_via(NID[usbnet[net]], ux + a, uy + b)
for p in pads:
    if p["ref"] == "J8" or (p["ref"], p["num"]) in (("R101", "1"), ("R102", "1")):
        handled.add((p["ref"], p["num"]))
fixed_terms = [(NID[usbnet[a]], ux + b, uy + c) for a, b, c in PL.USB_VIAS]
# ---- hand-made splitter matrix: 0603 jumper pads on F.Cu, one via per pad
fullnet = {short(p["net"]): p["net"] for p in pads if p["net"]}
bstubs = []
for net, w, pts in PL.MATRIX_STUBS:
    add_stub(NID[fullnet[net]], w, pts)
for net, x, y in PL.MATRIX_VIAS:
    add_via(NID[fullnet[net]], x, y)
    fixed_terms.append((NID[fullnet[net]], x, y))
for p in pads:
    if p["ref"] in PL.BOTTOM or (p["ref"].startswith("JP") and len(p["ref"]) > 4):
        handled.add((p["ref"], p["num"]))

# ------------------------------------------------------------------ fanout
tree_cache = None


EDGEPOLY = board.buffer(-EDGE - M)


def legal(core, inflate, net, clr=CLR):
    """copper = core buffered by inflate; keeps clr from every other-net F.Cu object, holes and the board edge"""
    hv = net in HVID
    for gm, n, inf in fitems:
        if n != net and gm.distance(core) - inf - inflate < (CLR_HV if hv or n in HVID else clr) - 1e-9:
            return False
    for h in holes:
        if h.distance(core) - inflate < HOLE + M:
            return False
    if not EDGEPOLY.buffer(-inflate).contains(core):
        return False
    for k in keepouts:
        if k.distance(core) < inflate + 1e-6:
            return False
    return True


fp_center = {r: tuple(v["pos"]) for r, v in g["fps"].items()}


def fanout(p, radius):
    net = p["nid"]
    px, py = p["pos"]
    pw = min(p["size"])
    if pw < 0.55:                  # fine pitch (TSOT-23-8: 0.5 mm pads at 0.65 mm): signal-width stub
        w = W_SIG
    elif net == GND:
        w = min(0.4, pw)
    elif ncls[p["net"]] in (1, 3):
        w = min(W_STUB_PWR, pw)
    else:
        w = W_SIG
    big = min(p["size"]) >= 1.0 and net == GND
    cx, cy = fp_center[p["ref"]]
    ox, oy = px - cx, py - cy
    cands = []
    ix0, ix1 = int((px - radius) / STEP), int((px + radius) / STEP) + 1
    iy0, iy1 = int((py - radius) / STEP), int((py + radius) / STEP) + 1
    for iy in range(max(0, iy0), min(NY, iy1 + 1)):
        for ix in range(max(0, ix0), min(NX, ix1 + 1)):
            n = nid(ix, iy)
            vx, vy = ix * STEP, iy * STEP
            share = via_nodes.get(n) == net
            if not share:
                hv = net in HVID
                if (stat[4] if hv else stat[2])[n] not in (-1, net) or (statF4 if hv else statF)[n] not in (-1, net):
                    continue
                if any(abs(vx - x2) < 1.2 and abs(vy - y2) < 1.2 and
                       math.hypot(vx - x2, vy - y2) < VIA_D + (CLR_HV if (hv or n2 in HVID) and n2 != net else CLR) + M
                       for n2, x2, y2 in vias):
                    continue
            elif via_nodes.get(n) not in (None, net):
                continue
            dpad = p["geom"].distance(Point(vx, vy))
            if dpad < VIA_D / 2 + 0.05 and not big and not share:
                continue
            L = abs(vx - px) + abs(vy - py)
            out = (vx - px) * ox + (vy - py) * oy
            cost = L + (2.0 if out < -1e-6 else 0) - (0.6 if share else 0)
            # exits on the inner layers
            if net != GND and not share:
                okx = any(0 <= ix + d < NX and stat[ncls[p["net"]]][nid(ix + d, iy)] in (-1, net) for d in (-1, 1))
                oky = any(0 <= iy + d < NY and stat[ncls[p["net"]]][nid(ix, iy + d)] in (-1, net) for d in (-1, 1))
                if not (okx and oky):
                    continue
            for route in (((px, py), (px, vy), (vx, vy)), ((px, py), (vx, py), (vx, vy))):
                pts = [route[0]]
                for q in route[1:]:
                    if math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 1e-6:
                        pts.append(q)
                bends = len(pts) - 2
                cands.append((cost + 0.3 * max(0, bends), vx, vy, n, share, tuple(pts)))
    cands.sort(key=lambda c: c[0])
    seen = set()
    for cost, vx, vy, n, share, pts in cands:
        if pts in seen:
            continue
        seen.add(pts)
        core = LineString(pts) if len(pts) > 1 else Point(pts[0])
        if not legal(core, w / 2, net):
            continue
        if not share and not legal(Point(vx, vy), VIA_D / 2, net):
            continue
        if len(pts) > 1:
            add_stub(net, w, list(pts))
        if not share:
            add_via(net, vx, vy)
        return n
    return None


prio = {"U2": 0, "U5": 1, "U6": 1, "U7": 1, "U3": 2, "U1": 2, "U4": 2}
todo = [p for p in pads if not p["tht"] and p["net"] in ROUTABLE and (p["ref"], p["num"]) not in handled]
todo.sort(key=lambda p: (p["nid"] == GND, prio.get(p["ref"], 5), p["ref"], ncls[p["net"]] == 0, p["num"]))
terminals = {}     # net -> list of nodes
failed = []
t0 = time.time()
for p in todo:
    n = fanout(p, 3.0) or fanout(p, 5.0)
    if n is None:
        failed.append((p["ref"], p["num"], short(p["net"])))
        continue
    terminals.setdefault(p["nid"], [])
    if n not in terminals[p["nid"]]:
        terminals[p["nid"]].append(n)
# THT pads: a grid node inside the pad
for p in pads:
    if p["tht"] and not p["npth"] and p["net"] in ROUTABLE and p["nid"] != GND:
        px, py = p["pos"]
        best = None
        for iy in range(int((py - 1.5) / STEP), int((py + 1.5) / STEP) + 2):
            for ix in range(int((px - 1.5) / STEP), int((px + 1.5) / STEP) + 2):
                if 0 <= ix < NX and 0 <= iy < NY:
                    x, y = ix * STEP, iy * STEP
                    if p["geom"].buffer(-0.15).contains(Point(x, y)):
                        d = math.hypot(x - px, y - py)
                        if best is None or d < best[0]:
                            best = (d, nid(ix, iy))
        assert best, (p["ref"], p["num"])
        terminals.setdefault(p["nid"], []).append(best[1])
# usb + matrix vias are terminals
for net, x, y in fixed_terms:
    if net != GND:
        terminals.setdefault(net, [])
        if node_of(x, y) not in terminals[net]:
            terminals[net].append(node_of(x, y))
print("fanout: %d stubs, %d vias, %d failed %s (%.1fs)" % (len(stubs), len(vias), len(failed), failed, time.time() - t0))
assert not [f for f in failed if f[2] != "GND"], "signal fanout failed"

# ------------------------------------------------------------------ router
OFF = {}
for e in QS:
    for q in QS:
        lim = R[e] + R[q] + gapc(e, q)   # grid geometry is exact: equality is legal
        k = int(lim / STEP) + 1
        OFF[e, q] = [(dx, dy) for dx in range(-k, k + 1) for dy in range(-k, k + 1) if math.hypot(dx, dy) * STEP < lim - 1e-9]

occ = {(q, L): np.zeros(NN, np.int32) for q in QS for L in (0, 1)}
hist = [np.zeros(NN, np.float64), np.zeros(NN, np.float64)]
mag_x, mag_y, mag_r, mag_nets = PL.MAG_KEEPOUT
magmask = (xs - mag_x) ** 2 + (ys - mag_y) ** 2 < mag_r ** 2
VIA_COST = 2.0


def footprint_idx(n, offs):
    x, y = n % NX, n // NX
    out = []
    for dx, dy in offs:
        if 0 <= x + dx < NX and 0 <= y + dy < NY:
            out.append((y + dy) * NX + x + dx)
    return out


class Route:
    def __init__(self, net):
        self.net = net
        self.nodes = [set(), set()]     # per layer
        self.edges = [set(), set()]     # (a, b) a<b per layer
        self.vias = set()               # new vias placed by the router
        self.narrow = [set(), set()]    # power-net nodes necked down to signal width near a tight terminal

    def elements(self):
        c = ncls[netnames[self.net]]
        for L in (0, 1):
            for n in self.nodes[L]:
                yield (0 if n in self.narrow[L] else c, L, n)
        v = 4 if self.net in HVID else 2
        for n in self.vias:
            yield (v, 0, n)
            yield (v, 1, n)


def apply(route, sign):
    for e, L, n in route.elements():
        for q in QS:
            idx = footprint_idx(n, OFF[e, q])
            np.add.at(occ[q, L], idx, sign)


# A* state = code*2NN + L*NN + n.  code: 0 just placed a new via | 1/2 one step after it (+/-) |
# 3 free (source or existing via) | 4/5 two+ steps after a new via, moving +/-.
# A new via needs code 3/4/5 (hole-to-hole spacing); a directed state may not reverse (no spurs/loops).
MOVE = {0: (1, 2), 1: (4, None), 2: (None, 5), 3: (4, 5), 4: (4, None), 5: (None, 5)}


def astar(sources, targets, cost, vcost, ownvia, bbox):
    ix0, iy0, ix1, iy1 = bbox
    tl = {(t % NN % NX, t % NN // NX) for t in targets}
    tx = [a for a, _ in tl]
    ty = [b for _, b in tl]
    N2 = 2 * NN

    def h(n):
        x, y = n % NX, n // NX
        return min(abs(x - a) + abs(y - b) for a, b in zip(tx, ty))
    gbest = {}
    prev = {}
    heap = []
    for s, g0 in sources.items():
        s2 = 3 * N2 + s
        gbest[s2] = g0
        prev[s2] = None
        heapq.heappush(heap, (g0 + h(s % NN), g0, s2))
    INF = float("inf")
    pops = 0
    while heap:
        f, gc, s2 = heapq.heappop(heap)
        if gc > gbest.get(s2, INF):
            continue
        pops += 1
        if pops > 4000000:
            print("  astar gave up", len(targets), bbox)
            return None
        code, s = divmod(s2, N2)
        if s in targets:
            path = []
            while s2 is not None:
                path.append(s2 % N2)
                s2 = prev[s2]
            return path[::-1]
        L, n = divmod(s, NN)
        x, y = n % NX, n // NX
        cp, cm = MOVE[code]
        nbrs = []
        if L == 0:
            if cm is not None and x > ix0: nbrs.append((cm * N2 + s - 1, cost[0][n - 1]))
            if cp is not None and x < ix1: nbrs.append((cp * N2 + s + 1, cost[0][n + 1]))
        else:
            if cm is not None and y > iy0: nbrs.append((cm * N2 + s - NX, cost[1][n - NX]))
            if cp is not None and y < iy1: nbrs.append((cp * N2 + s + NX, cost[1][n + NX]))
        o = (1 - L) * NN + n
        if n in ownvia:
            nbrs.append((3 * N2 + o, cost[1 - L][n]))
        elif code >= 3:
            vc = vcost[n]
            if vc < INF and not ((n - 1) in ownvia or (n + 1) in ownvia or (n - NX) in ownvia or (n + NX) in ownvia):
                nbrs.append((o, vc + cost[1 - L][n]))
        for t, c in nbrs:
            if c == INF:
                continue
            ng = gc + c
            if ng < gbest.get(t, INF):
                gbest[t] = ng
                prev[t] = s2
                heapq.heappush(heap, (ng + h(t % NN), ng, t))
    return None


def route_net(net, pf):
    name = netnames[net]
    c = ncls[name]
    INF = float("inf")
    blocked = (stat[c] == -2) | ((stat[c] >= 0) & (stat[c] != net))
    if short(name) in mag_nets:
        blocked = blocked | magmask
    cost = []
    narrowable = [set(), set()]
    if c in (1, 3):
        # neck-down: within 2 mm of a terminal a power track may shrink to signal width
        blocked_s = (stat[0] == -2) | ((stat[0] >= 0) & (stat[0] != net))
        neck = np.zeros(NN, bool)
        for t in terminals[net]:
            tx_, ty_ = t % NX, t // NX
            for yy in range(max(0, ty_ - 4), min(NY, ty_ + 5)):
                neck[yy * NX + max(0, tx_ - 4): yy * NX + min(NX, tx_ + 5)] = True
        nk = blocked & ~blocked_s & neck
    for L in (0, 1):
        a = (1.0 + hist[L]) * (1.0 + pf * occ[c, L])
        a[blocked] = INF
        if c in (1, 3):
            a[nk] = ((1.0 + hist[L]) * (1.0 + pf * occ[0, L]))[nk] + 1.0
            narrowable[L] = set(np.nonzero(nk)[0].tolist())
        cost.append(a.tolist())
    vq, sf = (4, statF4) if net in HVID else (2, statF)
    vblocked = (stat[vq] == -2) | ((stat[vq] >= 0) & (stat[vq] != net)) | (sf == -2) | ((sf >= 0) & (sf != net))
    va = VIA_COST * (1.0 + hist[0] + hist[1]) * (1.0 + pf * (occ[vq, 0] + occ[vq, 1]))
    va[vblocked] = INF
    vcost = va.tolist()
    terms = terminals[net]
    rt = Route(net)
    ownvia = set(terms) | {n for n, k in via_nodes.items() if k == net}
    tree = {terms[0] + L * NN for L in (0, 1)}
    left = list(terms[1:])
    while left:
        targets = {t + L * NN for t in left for L in (0, 1)}
        allx = [n % NX for n in list(left) + [s % NN for s in tree]]
        ally = [n // NX for n in list(left) + [s % NN for s in tree]]
        path = None
        for mg in (12, 40, 400):
            bbox = (max(0, min(allx) - mg), max(0, min(ally) - mg), min(NX - 1, max(allx) + mg), min(NY - 1, max(ally) + mg))
            for _ in range(20):
                path = astar({s: 0.0 for s in tree}, targets, cost, vcost, ownvia, bbox)
                if not path:
                    break
                # a path may loop back past itself: a new via next to one it placed earlier breaks the
                # hole-to-hole rule (the A* guard only sees vias of earlier paths). Forbid that spot, search again.
                pv, clash = set(), None
                for a, b in zip(path, path[1:]):
                    if a // NN != b // NN and a % NN not in ownvia:
                        na = a % NN
                        if {na - 1, na + 1, na - NX, na + NX} & pv:
                            clash = na
                            break
                        pv.add(na)
                if clash is None:
                    break
                vcost[clash] = INF
                path = None
            if path:
                break
        if not path:
            print("  %s: cannot reach %s from the tree" % (name, [nxy(t) for t in left]))
            print("    terms", [nxy(t) for t in terms], "tree size", len(tree))
            seen = {left[0], left[0] + NN}; stack = list(seen)
            while stack:
                st = stack.pop(); L_, n_ = divmod(st, NN)
                cand = [st - 1, st + 1] if L_ == 0 else [st - NX, st + NX]
                if vcost[n_] < float("inf") or n_ in ownvia: cand.append((1 - L_) * NN + n_)
                for t2 in cand:
                    L2, n2 = divmod(t2, NN)
                    if 0 <= n2 < NN and t2 not in seen and cost[L2][n2] < float("inf"):
                        seen.add(t2); stack.append(t2)
            print("    reachable from target:", len(seen), sorted({nxy(x % NN) for x in seen})[:40], "tree hit", len(seen & tree))
            for t in left + [terms[0]]:
                for d in (-1, 1, -NX, NX):
                    print("    nb", nxy(t + d), "c0", cost[0][t + d], "c1", cost[1][t + d], "v", vcost[t + d], "hist", hist[0][t + d], hist[1][t + d])
            return None
        for a, b in zip(path, path[1:]):
            La, na = divmod(a, NN)
            Lb, nb = divmod(b, NN)
            if La != Lb:
                if na not in ownvia:
                    rt.vias.add(na)
                    ownvia.add(na)
            else:
                rt.edges[La].add((min(na, nb), max(na, nb)))
        for s in path:
            L, n = divmod(s, NN)
            rt.nodes[L].add(n)
            if n in narrowable[L]:
                rt.narrow[L].add(n)
            tree.add(s)
            if n in ownvia:
                tree.add(n + (1 - L) * NN)
        hit = path[-1] % NN
        left = [t for t in left if t != hit]
        tree.add(hit)
        tree.add(hit + NN)
    return rt


def conflicts(routes):
    bad = []
    for net, rt in routes.items():
        apply(rt, -1)
        for e, L, n in rt.elements():
            q = e
            if occ[q, L][n] > 0:
                bad.append((net, L, n))
        apply(rt, +1)
    return bad


nets_to_route = [n for n in terminals if len(terminals[n]) > 1 and n != GND]
span = {n: (max(t % NX for t in terminals[n]) - min(t % NX for t in terminals[n]) +
            max(t // NX for t in terminals[n]) - min(t // NX for t in terminals[n])) for n in nets_to_route}
order = sorted(nets_to_route, key=lambda n: ({1: 0, 3: 1, 0: 2}[ncls[netnames[n]]], span[n]))
routes = {}
NEIGH = int(os.environ.get('NEIGH', '0'))               # rip-up radius (grid cells) around late conflicts, 0 = off
PF_MAX = float(os.environ.get('PF_MAX', 'inf'))         # cap of the present-congestion factor, inf = uncapped
pf = 0.5
t0 = time.time()


def adjacent_vias(net, rt):
    """(node, node) pairs of same-net vias 0.5 mm apart where at least one is a router via (hole-to-hole)."""
    allv = {n: "new" for n in rt.vias}
    allv.update({n: "fanout" for n, k in via_nodes.items() if k == net})
    allv.update({n: "term" for n in terminals[net] if n not in allv})
    return [(n, m) for n, kind in allv.items() for m in (n + 1, n + NX) if m in allv and "new" in (kind, allv[m])]


WARM = os.environ.get('WARM')       # start from an earlier routes.json: only its conflicts are rerouted
bad = []
if WARM:
    old = json.load(open(WARM))
    for Ln, name, w, a, b in old["tracks"]:
        net = NID[name]
        rt = routes.setdefault(net, Route(net))
        L = 0 if Ln == "In1.Cu" else 1
        na, nb_ = sorted((node_of(*a), node_of(*b)))
        d = 1 if L == 0 else NX
        run = list(range(na, nb_ + d, d))
        for p, q in zip(run, run[1:]):
            rt.edges[L].add((p, q))
        rt.nodes[L].update(run)
        if w == W_SIG and ncls[name] in (1, 3):
            rt.narrow[L].update(run)
    for v in old["vias"]:
        net, n = NID[v[0]], node_of(v[1], v[2])
        if net in routes and via_nodes.get(n) != net:
            routes[net].vias.add(n)
    for rt in routes.values():
        apply(rt, +1)
    bad = conflicts(routes)
    for net, rt in routes.items():
        for n, m in adjacent_vias(net, rt):
            bad += [(net, 0, n), (net, 0, m)]
    print("warm start from %s: %d nets, %d conflicting elements" % (WARM, len(routes), len(bad)))
for it in range(int(os.environ.get('ITERS', '60'))):
    redo = order if it == 0 and not WARM else sorted({b[0] for b in bad} | (set(nets_to_route) - set(routes)), key=lambda n: random.random())
    if (it > 0 or WARM) and NEIGH and 0 < len(bad) <= 40:
        # few conflicts left: also rip up every net with copper within NEIGH cells, so the clash can be untangled
        near = set()
        for _, _, n in bad:
            x, y = n % NX, n // NX
            for dy in range(-NEIGH, NEIGH + 1):
                for dx in range(-NEIGH, NEIGH + 1):
                    near.add((y + dy) * NX + x + dx)
        extra = {net for net, rt in routes.items()
                 if (rt.nodes[0] | rt.nodes[1] | rt.vias) & near}
        redo = sorted(set(redo) | extra, key=lambda n: random.random())
    for net in redo:
        if net in routes:
            apply(routes[net], -1)
        rt = route_net(net, pf)
        if rt is None:
            print("unroutable", netnames[net])
            continue
        routes[net] = rt
        apply(rt, +1)
    bad = conflicts(routes)
    nb = len(bad)
    print("iter %d: rerouted %d nets, %d conflicting elements, pf %.2f (%.0fs)" % (it, len(redo), nb, pf, time.time() - t0))
    sys.stdout.flush()
    if nb == 0 and len(routes) == len(nets_to_route):
        break
    for net, L, n in bad:
        hist[L][n] += 0.6
        for dx, dy in OFF[2, 2]:
            m = n + dy * NX + dx
            if 0 <= m < NN:
                hist[L][m] += 0.15
    pf = min(pf * 1.6, PF_MAX)

for net, rt in routes.items():     # same-net vias 0.5 mm apart violate the hole-to-hole rule
    for n, m in adjacent_vias(net, rt):
        print("ADJ VIAS", netnames[net], nxy(n), nxy(m))

from collections import Counter
print("conflicts:", sorted(Counter((netnames[a], "In%d" % (L + 1), nxy(n)) for a, L, n in bad)))
# ------------------------------------------------------------------ GND stitching vias in free space
allvias = [(x, y) for _, x, y in vias] + [nxy(n) for rt in routes.values() for n in rt.vias]
stitch = []
for iy in (range(2, NY - 2, 5) if os.environ.get("STITCH") else ()):     # no F.Cu <-> B.Cu stitching vias
    for ix in range(2, NX - 2, 5):
        n = nid(ix, iy)
        if stat[2][n] not in (-1, GND) or statF[n] not in (-1, GND) or occ[2, 0][n] or occ[2, 1][n]:
            continue
        x, y = ix * STEP, iy * STEP
        if any(math.hypot(x - a, y - b) < VIA_D + CLR + M for a, b in allvias + stitch):
            continue
        if not legal(Point(x, y), VIA_D / 2, GND):
            continue
        stitch.append((x, y))


# ------------------------------------------------------------------ output
def segments(rt):
    out = []
    for L, grp in ((0, 0), (0, 1), (1, 0), (1, 1)):
        nar = rt.narrow[L]
        edges = {e for e in rt.edges[L] if ((e[0] in nar or e[1] in nar) == bool(grp))}
        adj = {}
        for a, b in edges:
            adj.setdefault(a, set()).add(b)
            adj.setdefault(b, set()).add(a)
        stops = set(rt.vias) | set(terminals[rt.net]) | {n for n, k in via_nodes.items() if k == rt.net}
        stops |= {n for n, s in adj.items() if len(s) != 2}
        done = set()
        for a, b in sorted(edges):
            if (a, b) in done:
                continue
            # extend run in both directions
            run = [a, b]
            done.add((a, b))
            d = b - a
            while run[-1] not in stops and (run[-1] + d) in adj.get(run[-1], ()):
                e = (run[-1], run[-1] + d)
                if e in done: break
                done.add(e); run.append(run[-1] + d)
            while run[0] not in stops and (run[0] - d) in adj.get(run[0], ()):
                e = (run[0] - d, run[0])
                if e in done: break
                done.add(e); run.insert(0, run[0] - d)
            out.append((L, nxy(run[0]), nxy(run[-1]), grp))
    return out


res = {"stubs": [(netnames[n], w, pts) for n, w, pts in stubs],
       "bstubs": [(netnames[n], w, pts) for n, w, pts in bstubs],
       "vias": [(netnames[n], x, y) for n, x, y in vias] + [(netnames[rt.net],) + nxy(n) for rt in routes.values() for n in rt.vias]
       + [("GND", x, y) for x, y in stitch],
       "tracks": [], "via": [VIA_D, VIA_DRILL]}
for rt in routes.values():
    for L, a, b, narrow in segments(rt):
        w = W_SIG if narrow else WIDTH[ncls[netnames[rt.net]]]
        res["tracks"].append((["In1.Cu", "In2.Cu"][L], netnames[rt.net], w, a, b))
json.dump(res, open(OUT, "w"), indent=0)
print("routes: %d nets, %d tracks, %d vias (%d router, %d stitching), conflicts %d" % (
    len(routes), len(res["tracks"]), len(res["vias"]), sum(len(r.vias) for r in routes.values()), len(stitch), len(bad)))

# ------------------------------------------------------------------ preview
if PNG:
    from PIL import Image, ImageDraw
    S = 12
    im = Image.new("RGB", (int(PL.W * S) + 1, int(PL.H * S) + 1), (20, 30, 25))
    dr = ImageDraw.Draw(im)
    for p in pads:
        pts = [(x * S, y * S) for x, y in p["geom"].exterior.coords]
        dr.polygon(pts, fill=(120, 120, 60) if not p["npth"] else (0, 0, 0))
    for n, w, pts in stubs:
        dr.line([(x * S, y * S) for x, y in pts], fill=(200, 180, 60), width=max(1, int(w * S)))
    for L, net, w, a, b in res["tracks"]:
        dr.line([(a[0] * S, a[1] * S), (b[0] * S, b[1] * S)], fill=(220, 60, 60) if L == "In1.Cu" else (60, 140, 240), width=max(1, int(w * S)))
    for net, x, y in res["vias"]:
        r = VIA_D / 2 * S
        dr.ellipse([x * S - r, y * S - r, x * S + r, y * S + r], fill=(230, 230, 230) if net != "GND" else (90, 200, 90))
    im.save(PNG)
