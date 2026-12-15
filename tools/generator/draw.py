"""Tiny schematic drawing engine: place symbols, draw wires, write KiCad .kicad_sch files."""
import math
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
import design as D
from sexp import Q, dump, findall, flatten, load_lib, pins_of, bbox_of

G = 2.54
KICAD_SYM = os.environ.get("KICAD_SHARE", "C:/Program Files/KiCad/10.0/share/kicad") + "/symbols/"
NS = uuid.UUID("0b1f4c1e-7a54-4c39-9d53-2b2f1d6a9e11")
OUT = None  # set by caller
PROJ_SYMLIB = None


def uid(*k):
    return str(uuid.uuid5(NS, "/".join(map(str, k))))


ROOT_UUID = uid("root")
SHEET_UUID = {name: uid("sheet", name) for name, _, _ in D.SHEETS}
PART = {(p["ref"], p["unit"]): p for p in D.PARTS}
POWER_LIB = {"GND": "power:GND", "+3V3": "power:+3V3", "+5V": "power:+5V", "+5V_SENS": "power:+5V",
             "VBUS": "power:VBUS"}


def libsym(lib_id):
    lib, name = lib_id.split(":")
    path = PROJ_SYMLIB if lib == "neohub" else KICAD_SYM + lib + ".kicad_sym"
    return flatten(load_lib(path), name)


def R3(v):
    return round(v, 3)


def xform(px, py, r, mirror):
    """lib coords (y up) -> screen offset (y down)."""
    if mirror:
        px = -px
    sx, sy = px, -py
    c, s = round(math.cos(math.radians(r))), round(math.sin(math.radians(r)))
    return (sx * c + sy * s, -sx * s + sy * c)


def font(size=1.27, bold=False, italic=False):
    f = ["font", ["size", size, size]]
    if bold:
        f.append(["bold", "yes"])
    if italic:
        f.append(["italic", "yes"])
    return f


def prop(name, value, x, y, a=0, hide=False, justify=None):
    eff = ["effects", font()]
    if justify:
        eff.append(["justify"] + justify)
    if hide:
        eff.append(["hide", "yes"])
    return ["property", Q(name), Q(value), ["at", R3(x), R3(y), a], eff]


class Placed:
    def __init__(self, pins):
        self.pins = pins

    def p(self, n):
        return self.pins[str(n)]


class Sheet:
    pwr_counter = [0]

    def __init__(self, name, fname, paper, desc):
        self.name, self.fname, self.paper, self.desc = name, fname, paper, desc
        self.path = "/%s/%s" % (ROOT_UUID, SHEET_UUID[name]) if name != "Root" else "/" + ROOT_UUID
        self.syms = []
        self.segs = []
        self.conn = []      # connection points of pins / labels / power symbols
        self.labels = []
        self.ncs = []
        self.texts = []
        self.libs = {}
        self.placed_refs = set()

    # ------------------------------------------------------------------ parts
    def place(self, ref, x, y, r=0, unit=1, mirror=False, fields="auto", ref_xy=None, val_xy=None, hide_val=False):
        p = PART[(ref, unit)]
        self.placed_refs.add((ref, unit))
        sym = libsym(p["lib_id"])
        self.libs[p["lib_id"]] = sym
        pins = {}
        nums = []
        for q in pins_of(sym):
            if q["unit"] not in (0, unit):
                continue
            ox, oy = xform(q["x"], q["y"], r, mirror)
            pt = (R3(x + ox), R3(y + oy))
            pins[q["number"]] = pt
            nums.append(q["number"])
            if pt not in self.conn:
                self.conn.append(pt)
        # field placement
        bx0, by0, bx1, by1 = bbox_of(sym, unit)
        c1, c2 = xform(bx0, by0, r, mirror), xform(bx1, by1, r, mirror)
        X0, X1 = sorted((c1[0], c2[0]))
        Y0, Y1 = sorted((c1[1], c2[1]))
        two = len(set(pins.values())) == 2
        vertical = two and len({pt[0] for pt in pins.values()}) == 1
        ta = (360 - r) % 360
        lr = ["left"]
        if fields == "auto":
            fields = "right" if vertical else ("above" if two else "ic")
        if fields == "right":
            rx, ry, vx, vy, j = x + X1 + 0.8, y - 1.27, x + X1 + 0.8, y + 1.27, lr
        elif fields == "left":
            rx, ry, vx, vy, j = x + X0 - 0.8, y - 1.27, x + X0 - 0.8, y + 1.27, ["right"]
        elif fields == "above":
            rx, ry, vx, vy, j = x, y + Y0 - 1.0, x, y + Y1 + 2.0, None
        else:  # ic: reference above the body, value below
            rx, ry, vx, vy, j = x + (X0 + X1) / 2, y + Y0 - 1.5, x + (X0 + X1) / 2, y + Y1 + 2.0, None
        if mirror and j:  # KiCad mirrors the field justification of a mirrored symbol
            j = [{"left": "right", "right": "left"}[j[0]]]
        if ref_xy:
            rx, ry = x + ref_xy[0], y + ref_xy[1]
        if val_xy:
            vx, vy = x + val_xy[0], y + val_xy[1]
        lp = {str(z[1]): z for z in findall(sym, "property")}
        virtual = p.get("virtual")
        ref_text = p["ref"] if unit == 1 or "U4" not in ref else p["ref"]
        props = [prop("Reference", ref_text, rx, ry, ta, hide=virtual, justify=j),
                 prop("Value", p["value"], vx, vy, ta, hide=hide_val, justify=j),
                 prop("Footprint", p["fp"], x, y, hide=True),
                 prop("Datasheet", str(lp["Datasheet"][2]) if "Datasheet" in lp else "", x, y, hide=True),
                 prop("Description", str(lp["Description"][2]) if "Description" in lp else "", x, y, hide=True)]
        if p["lcsc"]:
            props.append(prop("LCSC", p["lcsc"], x, y, hide=True))
        if p["mpn"]:
            props.append(prop("MPN", p["mpn"], x, y, hide=True))
        blk = ["symbol", ["lib_id", Q(p["lib_id"])], ["at", R3(x), R3(y), r]]
        if mirror:
            blk.append(["mirror", "y"])
        blk += [["unit", unit], ["exclude_from_sim", "no"],
                ["in_bom", "no" if virtual or "MountingHole" in p["lib_id"] or p.get("jumper") == "open" else "yes"],
                ["on_board", "no" if virtual else "yes"]] + ([["in_pos_files", "no"]] if p.get("jumper") == "open" else []) + [
                ["dnp", "yes" if p["dnp"] else "no"],
                ["uuid", Q(uid("sym", ref, unit))]] + props
        for n in nums:
            blk.append(["pin", Q(n), ["uuid", Q(uid("pin", ref, unit, n))]])
        blk.append(["instances", ["project", Q(D.PROJECT), ["path", Q(self.path), ["reference", Q(ref)],
                                                            ["unit", unit]]]])
        self.syms.append(blk)
        return Placed(pins)

    # ------------------------------------------------------------------ wires
    def w(self, *pts):
        pts = [(R3(a), R3(b)) for a, b in pts]
        for a, b in zip(pts, pts[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                c = (b[0], a[1])
                self.segs += [(a, c), (c, b)]
            elif a != b:
                self.segs.append((a, b))
        return pts[-1]

    def wv(self, a, b):
        """vertical first, then horizontal"""
        return self.w(a, (a[0], b[1]), b)

    # ------------------------------------------------------------------ power
    def pwr(self, net, pt, hide_val=False, r=0):
        Sheet.pwr_counter[0] += 1
        ref = "#PWR%03d" % Sheet.pwr_counter[0]
        lib_id = POWER_LIB[net]
        self.libs[lib_id] = libsym(lib_id)
        x, y = R3(pt[0]), R3(pt[1])
        vy = y + 4.2 if net == "GND" else y - 3.6
        hide_val = hide_val or r != 0
        props = [prop("Reference", ref, x, y, hide=True), prop("Value", net, x, vy, hide=hide_val),
                 prop("Footprint", "", x, y, hide=True), prop("Datasheet", "", x, y, hide=True),
                 prop("Description", "", x, y, hide=True)]
        blk = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, r], ["unit", 1], ["exclude_from_sim", "no"],
               ["in_bom", "yes"], ["on_board", "yes"], ["dnp", "no"], ["uuid", Q(uid("pwr", self.name, ref))]]
        blk += props + [["pin", Q("1"), ["uuid", Q(uid("pwrpin", self.name, ref))]],
                        ["instances", ["project", Q(D.PROJECT), ["path", Q(self.path), ["reference", Q(ref)],
                                                                  ["unit", 1]]]]]
        self.syms.append(blk)
        self.conn.append((x, y))

    def gnd(self, pt, hide=False, r=0):
        self.pwr("GND", pt, hide, r)

    # ------------------------------------------------------------------ labels
    def label(self, name, pt, a=0):
        x, y = R3(pt[0]), R3(pt[1])
        just = ["left"] if a in (0, 90) else ["right"]
        self.labels.append(["label", Q(name), ["at", x, y, a], ["effects", font(), ["justify"] + just + ["bottom"]],
                            ["uuid", Q(uid("lab", self.name, name, x, y))]])
        self.conn.append((x, y))

    def hl(self, name, pt, a=0, shape="bidirectional"):
        x, y = R3(pt[0]), R3(pt[1])
        just = ["left"] if a in (0, 90) else ["right"]
        self.labels.append(["hierarchical_label", Q(name), ["shape", shape], ["at", x, y, a],
                            ["effects", font(), ["justify"] + just], ["uuid", Q(uid("hl", self.name, name, x, y))]])
        self.conn.append((x, y))

    def nc(self, pt):
        x, y = R3(pt[0]), R3(pt[1])
        self.ncs.append(["no_connect", ["at", x, y], ["uuid", Q(uid("nc", self.name, x, y))]])

    def text(self, s, x, y, size=1.27, bold=False, color=None):
        eff = ["effects", font(size, bold), ["justify", "left", "top"]]
        self.texts.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", R3(x), R3(y), 0], eff,
                           ["uuid", Q(uid("txt", self.name, s[:40], x, y))]])

    def box(self, x0, y0, x1, y1, title=None):
        self.texts.append(["rectangle", ["start", R3(x0), R3(y0)], ["end", R3(x1), R3(y1)],
                           ["stroke", ["width", 0], ["type", "dash"]], ["fill", ["type", "none"]],
                           ["uuid", Q(uid("box", self.name, x0, y0))]])
        if title:
            self.text(title, x0 + 1.27, y0 + 1.0, 1.524, True)

    # ------------------------------------------------------------------ output
    def _finalize_wires(self):
        segs = list(dict.fromkeys(tuple(sorted(s)) for s in self.segs))
        pts = set(self.conn)
        for s in segs:
            pts.update(s)
        changed = True
        while changed:
            changed = False
            out = []
            for (a, b) in segs:
                inner = [p for p in pts if p not in (a, b) and _on_seg(p, a, b)]
                if inner:
                    inner.sort(key=lambda p: abs(p[0] - a[0]) + abs(p[1] - a[1]))
                    chain = [a] + inner + [b]
                    out += [tuple(sorted(z)) for z in zip(chain, chain[1:])]
                    changed = True
                else:
                    out.append((a, b))
            segs = list(dict.fromkeys(out))
        count = {}
        for a, b in segs:
            count[a] = count.get(a, 0) + 1
            count[b] = count.get(b, 0) + 1
        for p in self.conn:
            if p in count:
                count[p] += 1
        junctions = [p for p, c in count.items() if c >= 3]
        dangling = [p for p, c in count.items() if c == 1 and p not in self.conn]
        if dangling:
            print("  WARNING dangling wire ends on", self.name, dangling[:8])
        return segs, junctions

    def write(self, page_no, extra_items=()):
        segs, junctions = self._finalize_wires()
        wires = [["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]], ["stroke", ["width", 0], ["type", "default"]],
                  ["uuid", Q(uid("w", self.name, a, b))]] for a, b in segs]
        juncs = [["junction", ["at", p[0], p[1]], ["diameter", 0], ["color", 0, 0, 0, 0],
                  ["uuid", Q(uid("j", self.name, p))]] for p in junctions]
        libsyms = ["lib_symbols"]
        for lib_id in sorted(self.libs):
            s = list(self.libs[lib_id])
            s[1] = Q(lib_id)
            libsyms.append(s)
        file_uuid = ROOT_UUID if self.name == "Root" else uid("file", self.name)
        tree = ["kicad_sch", ["version", 20250114], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
                ["uuid", Q(file_uuid)], ["paper", Q(self.paper)], title_block(self.desc), libsyms] + \
            self.texts + list(extra_items) + juncs + self.ncs + wires + self.labels + self.syms
        if self.name == "Root":
            tree.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
        tree.append(["embedded_fonts", "no"])
        with open(os.path.join(OUT, self.fname), "w", encoding="utf-8", newline="\n") as f:
            f.write(dump(tree) + "\n")


def _on_seg(p, a, b):
    if a[0] == b[0] == p[0]:
        return min(a[1], b[1]) < p[1] < max(a[1], b[1])
    if a[1] == b[1] == p[1]:
        return min(a[0], b[0]) < p[0] < max(a[0], b[0])
    return False


def title_block(desc):
    return ["title_block", ["title", Q("neohub")], ["date", Q("2026-12-15")], ["rev", Q("0.1")],
            ["company", Q("e-bike hub: rider controls, display, two motor drivers")], ["comment", 1, Q(desc)]]


def sheet_symbol(name, fname, x, y, w, h, pins, page):
    """pins: list of (net, side 'L'/'R', shape, y_offset)"""
    blk = ["sheet", ["at", x, y], ["size", w, h], ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
           ["dnp", "no"], ["fields_autoplaced", "yes"], ["stroke", ["width", 0.1524], ["type", "solid"]],
           ["fill", ["color", 255, 255, 225, 1.0]], ["uuid", Q(SHEET_UUID[name])],
           ["property", Q("Sheetname"), Q(name), ["at", x, R3(y - 0.7116), 0],
            ["effects", font(1.524, True), ["justify", "left", "bottom"]]],
           ["property", Q("Sheetfile"), Q(fname), ["at", x, R3(y + h + 0.5846), 0],
            ["effects", font(), ["justify", "left", "top"]]]]
    pts = []
    for net, side, shape, yo in pins:
        px = x if side == "L" else x + w
        a = 180 if side == "L" else 0
        blk.append(["pin", Q(net), shape, ["at", R3(px), R3(y + yo), a], ["uuid", Q(uid("spin", name, net))],
                    ["effects", font(), ["justify", "left" if side == "L" else "right"]]])
        pts.append((net, side, (R3(px), R3(y + yo))))
    blk.append(["instances", ["project", Q(D.PROJECT), ["path", Q("/" + ROOT_UUID), ["page", Q(str(page))]]]])
    return blk, pts
