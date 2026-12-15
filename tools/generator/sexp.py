"""Minimal KiCad S-expression parser / writer."""
import re


class Q(str):
    """A quoted string atom."""


_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


def parse(text):
    stack = [[]]
    pos = 0
    n = len(text)
    while pos < n:
        m = _tok.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError("parse error at %d: %r" % (pos, text[pos:pos + 40]))
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            lst = stack.pop()
            stack[-1].append(lst)
        elif m.group(3) is not None:
            s = m.group(3).replace('\\"', '"').replace("\\\\", "\\").replace("\\n", "\n")
            stack[-1].append(Q(s))
        else:
            stack[-1].append(m.group(4))
    return stack[0][0] if len(stack[0]) == 1 else stack[0]


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def dump(node, indent=0):
    """Serialize a node (list / Q / str / number)."""
    if isinstance(node, Q):
        return q(node)
    if isinstance(node, (int, float)):
        return fmt(node)
    if isinstance(node, str):
        return node
    # list
    simple = all(not isinstance(x, list) for x in node)
    if simple:
        return "(" + " ".join(dump(x) for x in node) + ")"
    pad = "\t" * (indent + 1)
    parts = []
    head = []
    i = 0
    while i < len(node) and not isinstance(node[i], list):
        head.append(dump(node[i]))
        i += 1
    out = "(" + " ".join(head)
    for x in node[i:]:
        out += "\n" + pad + dump(x, indent + 1)
    out += "\n" + "\t" * indent + ")"
    return out


def fmt(v):
    if isinstance(v, int):
        return str(v)
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    if s in ("-0", ""):
        s = "0"
    return s


def find(node, key):
    for x in node:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def findall(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


# ---------------------------------------------------------------- symbol libs
_libcache = {}


def load_lib(path):
    if path not in _libcache:
        tree = parse(open(path, encoding="utf-8").read())
        syms = {}
        for s in findall(tree, "symbol"):
            syms[str(s[1])] = s
        _libcache[path] = syms
    return _libcache[path]


def flatten(libsyms, name):
    """Return a deep-copied symbol with 'extends' resolved."""
    import copy
    s = copy.deepcopy(libsyms[name])
    ext = find(s, "extends")
    if not ext:
        return s
    parent = flatten(libsyms, str(ext[1]))
    pname = str(parent[1])
    out = copy.deepcopy(parent)
    out[1] = Q(name)
    # child properties override parent ones
    cprops = {str(p[1]): p for p in findall(s, "property")}
    newbody = []
    for x in out:
        if isinstance(x, list) and x and x[0] == "property" and str(x[1]) in cprops:
            newbody.append(cprops.pop(str(x[1])))
        else:
            newbody.append(x)
    # remaining child-only properties go right after the last property
    idx = max(i for i, x in enumerate(newbody) if isinstance(x, list) and x and x[0] == "property")
    for p in cprops.values():
        idx += 1
        newbody.insert(idx, p)
    out[:] = newbody
    for sub in findall(out, "symbol"):
        sub[1] = Q(str(sub[1]).replace(pname + "_", name + "_", 1))
    return out


def pins_of(sym):
    """List of dict(number,name,x,y,angle,type,unit) from a flattened symbol."""
    pins = []
    for sub in findall(sym, "symbol"):
        sname = str(sub[1])
        m = re.search(r"_(\d+)_(\d+)$", sname)
        unit = int(m.group(1)) if m else 0
        for p in findall(sub, "pin"):
            at = find(p, "at")
            nm = find(p, "name")
            nb = find(p, "number")
            pins.append(dict(number=str(nb[1]), name=str(nm[1]), x=float(at[1]), y=float(at[2]),
                             angle=float(at[3]) if len(at) > 3 else 0.0, type=str(p[1]),
                             length=float(find(p, "length")[1]), unit=unit,
                             hidden=any(isinstance(z, str) and z == "hide" for z in p) or bool(find(p, "hide"))))
    return pins


def bbox_of(sym, unit):
    xs, ys = [], []
    for sub in findall(sym, "symbol"):
        m = re.search(r"_(\d+)_(\d+)$", str(sub[1]))
        u = int(m.group(1)) if m else 0
        if u not in (0, unit):
            continue
        for g in sub:
            if not isinstance(g, list):
                continue
            if g[0] == "rectangle":
                for k in ("start", "end"):
                    e = find(g, k)
                    xs.append(float(e[1])); ys.append(float(e[2]))
            elif g[0] == "polyline":
                for xy in findall(find(g, "pts"), "xy"):
                    xs.append(float(xy[1])); ys.append(float(xy[2]))
            elif g[0] == "circle":
                c = find(g, "center"); r = float(find(g, "radius")[1])
                xs += [float(c[1]) - r, float(c[1]) + r]; ys += [float(c[2]) - r, float(c[2]) + r]
            elif g[0] == "pin":
                at = find(g, "at")
                xs.append(float(at[1])); ys.append(float(at[2]))
    if not xs:
        return (-2.54, -2.54, 2.54, 2.54)
    return (min(xs), min(ys), max(xs), max(ys))
