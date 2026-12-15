"""Build the self-contained project library: symbols, footprints, 3D models, datasheets."""
import json
import os
import re
import shutil
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
import design as D
from sexp import Q, dump, find, findall, flatten, load_lib, parse
from custom_parts import CUSTOM

KI = os.environ.get("KICAD_SHARE", "C:/Program Files/KiCad/10.0/share/kicad") + "/"
REPO = sys.argv[1]
LIBDIR = os.path.join(REPO, "Libs")
PRETTY = os.path.join(LIBDIR, "pas2throttle.pretty")
SHAPES = os.path.join(LIBDIR, "3dshapes")
DSDIR = os.path.join(REPO, "Datasheets")
SYMFILE = os.path.join(LIBDIR, "pas2throttle.kicad_sym")
for d in (PRETTY, SHAPES, DSDIR):
    os.makedirs(d, exist_ok=True)


_CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jlc_cache.json")
_cache = json.load(open(_CACHE)) if os.path.exists(_CACHE) else {}


def jlc(code):
    if code in _cache:
        return _cache[code]
    c = _jlc(code)
    _cache[code] = {k: c.get(k) for k in ("dataManualUrl", "componentBrandEn")} if c else None
    json.dump(_cache, open(_CACHE, "w"))
    return c


def _jlc(code):
    body = json.dumps({"keyword": code, "currentPage": 1, "pageSize": 5}).encode()
    r = urllib.request.Request(
        "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList",
        data=body, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    d = json.load(urllib.request.urlopen(r, timeout=60))
    for c in d["data"]["componentPageInfo"]["list"] or []:
        if c["componentCode"] == code:
            return c
    return None


# ---------------------------------------------------------------- datasheets
ds_rows = []
ds_url = {}
refs_of = {}
for p in D.PARTS:
    refs_of.setdefault(p["lib_id"].split(":")[1], set()).add(p["ref"])
for name, (src, fpn, lcsc, mpn, desc) in D.LIBSPEC.items():
    if not lcsc:
        continue
    c = jlc(lcsc)
    url = (c or {}).get("dataManualUrl") or ""
    dl = (c or {}).get("dataManualFileAccessIdUrl") or ""
    brand = ((c or {}).get("componentBrandEn") or "").split("(")[0].strip().replace(" ", "_")
    fname = re.sub(r"[^A-Za-z0-9_.+-]", "_", "%s_%s_%s.pdf" % (brand or "mfr", mpn, lcsc))
    ok = False
    if os.path.exists(os.path.join(DSDIR, fname)):
        ok = True
    for u in (() if ok else (dl, url)):
        if not u:
            continue
        try:
            data = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}),
                                          timeout=120).read()
            if data[:4] == b"%PDF":
                open(os.path.join(DSDIR, fname), "wb").write(data)
                ok = True
                break
        except Exception as e:
            print("  dl fail", lcsc, e)
    ds_url[name] = url
    refs = sorted(refs_of.get(name, []), key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0)))
    ds_rows.append((mpn, brand, lcsc, fname if ok else "", url, refs))
    print("%-22s %-10s %s %s" % (mpn, lcsc, "OK " if ok else "MISSING", fname))

# ---------------------------------------------------------------- symbols
proj = load_lib(SYMFILE)  # contains BMP581 from the VELION library
out_syms = []
for name, (src, fpn, lcsc, mpn, desc) in D.LIBSPEC.items():
    lib, sname = src.split(":")
    path = SYMFILE if lib == "pas2throttle" else KI + "symbols/" + lib + ".kicad_sym"
    s = flatten(load_lib(path), sname)
    s[1] = Q(name)
    for sub in findall(s, "symbol"):
        sub[1] = Q(str(sub[1]).replace(sname + "_", name + "_", 1))
    props = {str(x[1]): x for x in findall(s, "property")}
    if name not in ("R", "C", "Conn_01x05", "MountingHole", "SolderJumper_2_Open"):
        props["Value"][2] = Q(name)
    props["Footprint"][2] = Q("pas2throttle:" + fpn)
    if ds_url.get(name):
        props["Datasheet"][2] = Q(ds_url[name])
    if desc:
        props["Description"][2] = Q(desc)
    last = max(i for i, x in enumerate(s) if isinstance(x, list) and x and x[0] == "property")
    for k, v in (("LCSC", lcsc), ("MPN", mpn)):
        if v and k not in props:
            last += 1
            s.insert(last, ["property", Q(k), Q(v), ["at", 0, 0, 0],
                            ["effects", ["font", ["size", 1.27, 1.27]], ["hide", "yes"]]])
    if name == "LSM6DS3TR-C":
        # SA0 / SDX / SCX are tied to GND as straps here: passive pins (no ERC bidirectional-vs-power conflict)
        def walk(node):
            for x in node:
                if isinstance(x, list) and x:
                    if x[0] == "pin":
                        nm = [y for y in x if isinstance(y, list) and y and y[0] == "name"]
                        if nm and str(nm[0][1]) in ("SDO/SA0", "SDX", "SCX"):
                            x[1] = "passive"
                    else:
                        walk(x)
        walk(s)
    # drop ki_fp_filters: footprint is fixed
    s[:] = [x for x in s if not (isinstance(x, list) and x and x[0] == "property" and str(x[1]) == "ki_fp_filters")]
    out_syms.append(s)
tree = ["kicad_symbol_lib", ["version", 20241209], ["generator", Q("kicad_symbol_editor")],
        ["generator_version", Q("9.0")]] + out_syms
open(SYMFILE, "w", encoding="utf-8", newline="\n").write(dump(tree) + "\n")
print("symbols:", len(out_syms))

# Copy of the KiCad power symbols the schematic uses, listed as "power" in the project sym-lib-table: the CI
# KiCad (no stock libraries, no global library table) then resolves power:GND etc. without lib_symbol_issues.
POWER_SYMS = sorted({"GND", "+3V3", "+5V", "VBUS", "PWR_FLAG"} |
                    {p["lib_id"].split(":")[1] for p in D.PARTS if p["lib_id"].startswith("power:")})
stock_power = load_lib(KI + "symbols/power.kicad_sym")
tree = ["kicad_symbol_lib", ["version", 20241209], ["generator", Q("kicad_symbol_editor")],
        ["generator_version", Q("9.0")]] + [flatten(stock_power, n) for n in POWER_SYMS]
open(os.path.join(LIBDIR, "power.kicad_sym"), "w", encoding="utf-8", newline="\n").write(dump(tree) + "\n")
print("power symbols:", POWER_SYMS)

# ---------------------------------------------------------------- footprints + 3D
src_fp = {v.split(":")[1]: v.split(":")[0] for v in D.FP.values()}
models = []
# Espressif's official ESP32-C6-MINI-1 footprint + STEP (github.com/espressif/kicad-libraries), if downloaded to
# $ESPRESSIF_DIR; otherwise the copy already in Libs/ is kept as is.
DL = os.environ.get("ESPRESSIF_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "dl"))
OVERRIDE_FP = {"ESP32-C6-MINI-1": os.path.join(DL, "ESP32-C6-MINI-1.kicad_mod")}
OVERRIDE_STEP = {"ESP32-C6-MINI-1": os.path.join(DL, "ESP32-C6-MINI-1.step")}
KEEP = {"BMP581"} | {k for k, v in OVERRIDE_FP.items() if not os.path.exists(v)}
STANDIN = {"SW_Push_1P1T_XKB_TS-1187A": "Button_Switch_SMD.3dshapes/SW_SPST_TL3342.step"}
for f in os.listdir(PRETTY):
    if os.path.splitext(f)[0] not in KEEP:
        os.remove(os.path.join(PRETTY, f))
for f in os.listdir(SHAPES):
    if os.path.splitext(f)[0] not in KEEP:
        os.remove(os.path.join(SHAPES, f))
used_fp = sorted({p["fp"].split(":")[1] for p in D.PARTS if p["fp"]})
for fpn in used_fp:
    lib = src_fp[fpn]
    if fpn in KEEP and lib != "pas2throttle":
        continue
    if lib == "pas2throttle":
        if fpn in CUSTOM:  # drawn from the manufacturer drawing (custom_parts.py)
            _, txt, step = CUSTOM[fpn]()
            open(os.path.join(PRETTY, fpn + ".kicad_mod"), "w", encoding="utf-8", newline="\n").write(txt)
            if step:
                open(os.path.join(SHAPES, fpn + ".step"), "w", encoding="utf-8", newline="\n").write(step)
        continue  # BMP581 already in place
    srcf = OVERRIDE_FP.get(fpn) or KI + "footprints/" + lib + ".pretty/" + fpn + ".kicad_mod"
    txt = open(srcf, encoding="utf-8").read()
    if fpn in OVERRIDE_FP:  # Espressif official footprint + STEP
        shutil.copy(OVERRIDE_STEP[fpn], os.path.join(SHAPES, fpn + ".step"))
        txt = re.sub(r'\(model "[^"]+"', '(model "${KIPRJMOD}/Libs/3dshapes/%s.step"' % fpn, txt)
        open(os.path.join(PRETTY, fpn + ".kicad_mod"), "w", encoding="utf-8", newline="\n").write(txt)
        continue
    if fpn in STANDIN:  # KiCad has no model for this footprint: use a look-alike
        txt = re.sub(r'\(model "[^"]+"', '(model "${KICAD10_3DMODEL_DIR}/%s"' % STANDIN[fpn], txt)

    def repl(m):
        rel = m.group(1)
        base = os.path.splitext(os.path.basename(rel))[0]
        step = KI + "3dmodels/" + os.path.dirname(rel) + "/" + base + ".step"
        if os.path.exists(step):
            shutil.copy(step, os.path.join(SHAPES, base + ".step"))
            models.append(base)
        else:
            print("  no model", step)
        return '(model "${KIPRJMOD}/Libs/3dshapes/%s.step"' % base

    txt = re.sub(r'\(model "\$\{KICAD\d*_3DMODEL_DIR\}/([^"]+)"', repl, txt)
    open(os.path.join(PRETTY, fpn + ".kicad_mod"), "w", encoding="utf-8", newline="\n").write(txt)
print("footprints:", len(os.listdir(PRETTY)), "models:", len(os.listdir(SHAPES)))

# ---------------------------------------------------------------- datasheet index
with open(os.path.join(DSDIR, "README.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write("# Datasheets\n\nDatasheets of every non-generic part, downloaded from LCSC (the JLCPCB assembly source).\n"
            "Generic 0603 resistors/capacitors are JLC basic parts; their LCSC numbers are in the BOM.\n\n"
            "| Part | Manufacturer | LCSC | Used as | File |\n|---|---|---|---|---|\n")
    for mpn, brand, lcsc, fname, url, refs in ds_rows:
        f.write("| %s | %s | [%s](https://www.lcsc.com/product-detail/%s.html) | %s | %s |\n" % (
            mpn, brand.replace("_", " "), lcsc, lcsc, ", ".join(refs),
            "[%s](%s)" % (fname, fname) if fname else "[online](%s)" % url))
