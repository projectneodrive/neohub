"""Generate the KiCad schematic (root + sub-sheets) from design.py."""
import math
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
import design as D
from sexp import Q, dump, find, findall, flatten, load_lib, pins_of, bbox_of, fmt

KICAD_SYM = os.environ.get("KICAD_SHARE", "C:/Program Files/KiCad/10.0/share/kicad") + "/symbols/"
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
PROJ_SYMLIB = os.path.join(OUT, "Libs", "pas2throttle.kicad_sym")
NS = uuid.UUID("0b1f4c1e-7a54-4c39-9d53-2b2f1d6a9e11")
GRID = 1.27


def uid(*k):
    return str(uuid.uuid5(NS, "/".join(map(str, k))))


ROOT_UUID = uid("root")
SHEET_UUID = {name: uid("sheet", name) for name, _, _ in D.SHEETS}
POWER = {"GND": "power:GND", "+3V3": "power:+3V3", "+5V": "power:+5V", "VBUS": "power:VBUS"}


def libsym(lib_id):
    lib, name = lib_id.split(":")
    path = PROJ_SYMLIB if lib == "pas2throttle" else KICAD_SYM + lib + ".kicad_sym"
    return flatten(load_lib(path), name)


def snap(v, g=2.54):
    return round(v / g) * g


def rot_pt(x, y, r):
    """lib coords (y up) -> screen offset (y down) for a symbol rotated r deg (CCW as displayed)."""
    sx, sy = x, -y
    c, s = round(math.cos(math.radians(r))), round(math.sin(math.radians(r)))
    return (sx * c + sy * s, -sx * s + sy * c)


def dirvec(a):
    a %= 360
    return {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}[int(a)]


# ------------------------------------------------------------- per-net scoping
net_sheets = {}
for p in D.PARTS:
    for n in p["pins"].values():
        if n:
            net_sheets.setdefault(n, set()).add(p["sheet"])


def label_len(text, kind):
    if kind == "power":
        return 4.6 + len(text) * 1.27 * 0.7
    base = len(text) * 1.27 * 0.62 + 1.0
    return base + (3.0 if kind == "global" else 0.5)


def net_kind(net):
    if net in POWER:
        return "power"
    return "global" if len(net_sheets[net]) > 1 else "local"


# ------------------------------------------------------------- build instances
class Inst:
    pass


def build_inst(p):
    it = Inst()
    it.p = p
    it.sym = libsym(p["lib_id"])
    it.r = p["rot"]
    allpins = [q for q in pins_of(it.sym) if q["unit"] in (0, p["unit"])]
    it.pins = allpins
    # group stacked pins
    pos = {}
    for q in allpins:
        if q["number"] not in p["pins"]:
            raise SystemExit("%s: pin %s (%s) not assigned" % (p["ref"], q["number"], q["name"]))
        ox, oy = rot_pt(q["x"], q["y"], it.r)
        key = (round(ox, 3), round(oy, 3))
        net = p["pins"][q["number"]]
        out_a = (q["angle"] + it.r + 180) % 360
        if key in pos:
            if pos[key]["net"] != net:
                raise SystemExit("%s: stacked pins with different nets %s" % (p["ref"], q["number"]))
            continue
        pos[key] = dict(net=net, ox=ox, oy=oy, out=out_a, number=q["number"])
    extra = set(p["pins"]) - {q["number"] for q in allpins}
    if extra:
        raise SystemExit("%s unit %d: unknown pins %s" % (p["ref"], p["unit"], extra))
    it.ends = list(pos.values())
    # extents relative to origin
    bx0, by0, bx1, by1 = bbox_of(it.sym, p["unit"])
    corners = [rot_pt(bx0, by0, it.r), rot_pt(bx1, by1, it.r)]
    xs = [c[0] for c in corners]
    ys = [c[1] for c in corners]
    body = (min(xs), min(ys), max(xs), max(ys))
    it.body = body
    ex = [body[0], body[2]]
    ey = [body[1] - 3.0, body[3] + 3.0]  # room for ref/value text
    for e in it.ends:
        dx, dy = dirvec(e["out"])
        L = 0
        if e["net"]:
            L = 2.54 + label_len(e["net"], net_kind(e["net"]))
        ex.append(e["ox"] + dx * L)
        ey.append(e["oy"] + dy * L)
        if dx == 0:  # vertical label text is long
            ex += [e["ox"] - 1.5, e["ox"] + 1.5]
        else:
            ey += [e["oy"] - 1.5, e["oy"] + 1.5]
    it.ext = (min(ex), min(ey), max(ex), max(ey))
    return it


# ------------------------------------------------------------- page layout
def layout(insts, width):
    """shelf-pack grouped instances, returns height used"""
    margin = 12.7
    x = margin
    y = margin + 5
    rowh = 0
    titles = []
    cur_group = None
    for it in insts:
        w = it.ext[2] - it.ext[0]
        h = it.ext[3] - it.ext[1]
        if it.p["group"] != cur_group:
            # new group -> new row, title
            y += rowh + (6 if cur_group is not None else 0)
            rowh = 0
            x = margin
            cur_group = it.p["group"]
            titles.append((cur_group, x, y + 2))
            y += 6
        if x + w > width - margin and x > margin:
            y += rowh + 4
            x = margin
            rowh = 0
        it.x = snap(x - it.ext[0])
        it.y = snap(y - it.ext[1])
        x += w + 6
        rowh = max(rowh, h)
    return y + rowh + margin, titles


# ------------------------------------------------------------- writers
def font(size=1.27, bold=False):
    f = ["font", ["size", size, size]]
    if bold:
        f.append(["bold", "yes"])
    return f


def prop(name, value, x, y, a=0, hide=False, justify=None):
    eff = ["effects", font()]
    if justify:
        eff.append(["justify"] + justify)
    if hide:
        eff.append(["hide", "yes"])
    return ["property", Q(name), Q(value), ["at", x, y, a], eff]


pwr_count = [0]


def sym_block(lib_id, ref, value, x, y, r, unit, sheet_path, props, pins, dnp=False, in_bom=True, on_board=True,
              key=None):
    u = uid("sym", key or ref, unit)
    blk = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, r], ["unit", unit],
           ["exclude_from_sim", "no"], ["in_bom", "yes" if in_bom else "no"],
           ["on_board", "yes" if on_board else "no"], ["dnp", "yes" if dnp else "no"],
           ["fields_autoplaced", "yes"], ["uuid", Q(u)]]
    blk += props
    for pn in pins:
        blk.append(["pin", Q(pn), ["uuid", Q(uid("pin", key or ref, unit, pn))]])
    blk.append(["instances", ["project", Q(D.PROJECT),
                              ["path", Q(sheet_path), ["reference", Q(ref)], ["unit", unit]]]])
    return blk, u


def write_sheet(name, fname, desc, parts, page_no):
    sheet_path = "/%s/%s" % (ROOT_UUID, SHEET_UUID[name])
    insts = [build_inst(p) for p in parts]
    for paper, W, H in (("A3", 420.0, 297.0), ("A2", 594.0, 420.0), ("A1", 841.0, 594.0)):
        used, titles = layout(insts, W)
        if used < H - 38:
            break
    items = []
    libs = {}
    wires = []
    labels = []
    ncs = []
    for it in insts:
        p = it.p
        libs[p["lib_id"]] = it.sym
        sym = it.sym
        lp = {str(x[1]): x for x in findall(sym, "property")}
        ds = str(lp["Datasheet"][2]) if "Datasheet" in lp else ""
        de = str(lp["Description"][2]) if "Description" in lp else ""
        bx0, by0, bx1, by1 = it.body
        cx = it.x + (bx0 + bx1) / 2
        shown = []
        virtual = p.get("virtual")
        ta = (360 - it.r) % 360
        if it.r in (90, 270):
            ry, vy = it.y + min(by0, bx0) - 1.27, it.y + max(by1, bx1) + 2.54
            ry, vy = it.y - 2.54, it.y + 3.3
        else:
            ry, vy = it.y + by0 - 1.27, it.y + by1 + 2.54
        props = [prop("Reference", p["ref"], snap(cx, GRID), ry, ta, hide=virtual),
                 prop("Value", p["value"], snap(cx, GRID), vy, ta),
                 prop("Footprint", p["fp"], it.x, it.y, hide=True),
                 prop("Datasheet", ds, it.x, it.y, hide=True),
                 prop("Description", de, it.x, it.y, hide=True)]
        if p["lcsc"]:
            props.append(prop("LCSC", p["lcsc"], it.x, it.y, hide=True))
        if p["mpn"]:
            props.append(prop("MPN", p["mpn"], it.x, it.y, hide=True))
        pinnums = [q["number"] for q in it.pins]
        blk, _ = sym_block(p["lib_id"], p["ref"], p["value"], it.x, it.y, it.r, p["unit"], sheet_path, props,
                           pinnums, dnp=p["dnp"], in_bom=not virtual and p["lib_id"] != "Mechanical:MountingHole",
                           on_board=not virtual)
        items.append(blk)
        # pins -> stubs + labels
        for e in it.ends:
            px, py = it.x + e["ox"], it.y + e["oy"]
            if not e["net"]:
                ncs.append(["no_connect", ["at", px, py], ["uuid", Q(uid("nc", p["ref"], p["unit"], e["number"]))]])
                continue
            dx, dy = dirvec(e["out"])
            sx, sy = px + dx * 2.54, py + dy * 2.54
            wires.append(["wire", ["pts", ["xy", px, py], ["xy", sx, sy]], ["stroke", ["width", 0], ["type", "default"]],
                          ["uuid", Q(uid("w", p["ref"], p["unit"], e["number"]))]])
            net = e["net"]
            kind = net_kind(net)
            a = int(e["out"])
            k = (p["ref"], p["unit"], e["number"])
            if kind == "power":
                pwr_count[0] += 1
                pref = "#PWR%03d" % pwr_count[0]
                lib_id = POWER[net]
                psym = libsym(lib_id)
                libs[lib_id] = psym
                if net == "GND":
                    r = {270: 0, 90: 180, 0: 90, 180: 270}[a]
                    vy = 5.0
                else:
                    r = {90: 0, 270: 180, 0: 270, 180: 90}[a]
                    vy = -3.81
                pa = (360 - r) % 360
                if a in (90, 270):
                    tx, ty, j = sx, sy + vy, None
                else:
                    tx, ty, j = sx + (3.6 if a == 0 else -3.6), sy, (["left"] if a == 0 else ["right"])
                dup = any(n2 == net and a2 == a and abs(x2 - sx) + abs(y2 - sy) <= 5.1 for n2, a2, x2, y2 in shown)
                shown.append((net, a, sx, sy))
                pprops = [prop("Reference", pref, sx, sy, hide=True),
                          prop("Value", net, tx, ty, pa, hide=dup, justify=j),
                          prop("Footprint", "", sx, sy, hide=True),
                          prop("Datasheet", "", sx, sy, hide=True),
                          prop("Description", "", sx, sy, hide=True)]
                blk, _ = sym_block(lib_id, pref, net, sx, sy, r, 1, sheet_path, pprops, ["1"], key="pwr-%s-%s-%s" % k)
                items.append(blk)
            else:
                just = {0: ["left"], 90: ["left"], 180: ["right"], 270: ["right"]}[a]
                if kind == "global":
                    labels.append(["global_label", Q(net), ["shape", "bidirectional"], ["at", sx, sy, a],
                                   ["fields_autoplaced", "yes"],
                                   ["effects", font(), ["justify"] + just],
                                   ["uuid", Q(uid("gl", *k))],
                                   ["property", Q("Intersheetrefs"), Q("${INTERSHEET_REFS}"), ["at", sx, sy, 0],
                                    ["effects", font(), ["justify"] + just, ["hide", "yes"]]]])
                else:
                    labels.append(["label", Q(net), ["at", sx, sy, a],
                                   ["effects", font(), ["justify"] + just + ["bottom"]],
                                   ["uuid", Q(uid("ll", *k))]])
    texts = []
    for i, (t, x, y) in enumerate(titles):
        texts.append(["text", Q(t), ["exclude_from_sim", "no"], ["at", snap(x, GRID), snap(y, GRID), 0],
                      ["effects", font(1.524, True), ["justify", "left", "bottom"]], ["uuid", Q(uid("t", name, i))]])
    libsyms = ["lib_symbols"]
    for lib_id in sorted(libs):
        s = libs[lib_id]
        s = list(s)
        s[1] = Q(lib_id)
        libsyms.append(s)
    tree = ["kicad_sch", ["version", 20250114], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
            ["uuid", Q(SHEET_UUID[name] + "")], ["paper", Q(paper)],
            title_block(name + " - " + desc, page_no), libsyms] + texts + wires + labels + ncs + items + \
           [["embedded_fonts", "no"]]
    # sub-sheet file uuid must differ from the sheet-symbol uuid
    tree[4] = ["uuid", Q(uid("file", name))]
    with open(os.path.join(OUT, fname), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump(tree) + "\n")
    return paper


def title_block(title, page_no):
    return ["title_block", ["title", Q("pas2throttle")], ["date", Q("2026-12-15")], ["rev", Q("0.1")],
            ["company", Q("pas2throttle - PAS / joystick to e-bike throttle adapter")],
            ["comment", 1, Q(title)],
            ["comment", 2, Q("Generated v0.1 starting point - review before ordering")]]


def write_root():
    items = []
    y = 40
    for i, (name, fname, desc) in enumerate(D.SHEETS):
        x = 25.4
        w, h = 60.96, 12.7
        items.append(["sheet", ["at", x, y], ["size", w, h], ["exclude_from_sim", "no"], ["in_bom", "yes"],
                      ["on_board", "yes"], ["dnp", "no"], ["fields_autoplaced", "yes"],
                      ["stroke", ["width", 0.1524], ["type", "solid"]], ["fill", ["color", 0, 0, 0, 0.0]],
                      ["uuid", Q(SHEET_UUID[name])],
                      ["property", Q("Sheetname"), Q(name), ["at", x, y - 0.7116, 0],
                       ["effects", font(), ["justify", "left", "bottom"]]],
                      ["property", Q("Sheetfile"), Q(fname), ["at", x, y + h + 0.5846, 0],
                       ["effects", font(), ["justify", "left", "top"]]],
                      ["instances", ["project", Q(D.PROJECT), ["path", Q("/" + ROOT_UUID), ["page", Q(str(i + 2))]]]]])
        items.append(["text", Q(desc), ["exclude_from_sim", "no"], ["at", x + w + 5.08, y + 7.62, 0],
                      ["effects", font(), ["justify", "left", "bottom"]], ["uuid", Q(uid("rt", name))]])
        y += 25.4
    notes = open(os.path.join(os.path.dirname(__file__), "root_notes.txt"), encoding="utf-8").read().strip()
    items.append(["text", Q(notes), ["exclude_from_sim", "no"], ["at", 25.4, y + 5.08, 0],
                  ["effects", font(1.27), ["justify", "left", "top"]], ["uuid", Q(uid("notes"))]])
    tree = ["kicad_sch", ["version", 20250114], ["generator", Q("eeschema")], ["generator_version", Q("9.0")],
            ["uuid", Q(ROOT_UUID)], ["paper", Q("A3")], title_block("Overview, design notes and pin map", 1),
            ["lib_symbols"]] + items + [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]],
                                        ["embedded_fonts", "no"]]
    with open(os.path.join(OUT, D.PROJECT + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump(tree) + "\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, (name, fname, desc) in enumerate(D.SHEETS):
        parts = [p for p in D.PARTS if p["sheet"] == name]
        paper = write_sheet(name, fname, desc, parts, i + 2)
        print(name, fname, len(parts), paper)
    write_root()
