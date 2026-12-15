"""Footprints / 3D models that KiCad does not ship: written from the manufacturer drawings."""


def step_box(name, x0, y0, z0, x1, y1, z1):
    """Minimal AP214 STEP file with one rectangular solid (mm)."""
    ents = []

    def e(s):
        ents.append(s)
        return "#%d" % len(ents)

    P = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]  # 0..7
    cp = [e("CARTESIAN_POINT('',(%g,%g,%g))" % p) for p in P]
    vx = [e("VERTEX_POINT('',%s)" % c) for c in cp]
    edges = {}

    def edge(a, b):
        key = (min(a, b), max(a, b))
        if key not in edges:
            pa, pb = P[key[0]], P[key[1]]
            d = [pb[i] - pa[i] for i in range(3)]
            ln = sum(v * v for v in d) ** 0.5
            dr = e("DIRECTION('',(%g,%g,%g))" % tuple(v / ln for v in d))
            vec = e("VECTOR('',%s,%g)" % (dr, ln))
            line = e("LINE('',%s,%s)" % (cp[key[0]], vec))
            edges[key] = e("EDGE_CURVE('',%s,%s,%s,.T.)" % (vx[key[0]], vx[key[1]], line))
        return edges[key], (a, b) == key

    def face(loop, normal, ref):
        oes = []
        for a, b in zip(loop, loop[1:] + loop[:1]):
            ec, same = edge(a, b)
            oes.append(e("ORIENTED_EDGE('',*,*,%s,%s)" % (ec, ".T." if same else ".F.")))
        el = e("EDGE_LOOP('',(%s))" % ",".join(oes))
        fb = e("FACE_OUTER_BOUND('',%s,.T.)" % el)
        n = e("DIRECTION('',(%g,%g,%g))" % normal)
        rd = e("DIRECTION('',(%g,%g,%g))" % ref)
        ax = e("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (cp[loop[0]], n, rd))
        pl = e("PLANE('',%s)" % ax)
        return e("ADVANCED_FACE('',(%s),%s,.T.)" % (fb, pl))

    faces = [face([0, 2, 3, 1], (0, 0, -1), (1, 0, 0)), face([4, 5, 7, 6], (0, 0, 1), (1, 0, 0)),
             face([0, 1, 5, 4], (0, -1, 0), (1, 0, 0)), face([2, 6, 7, 3], (0, 1, 0), (1, 0, 0)),
             face([0, 4, 6, 2], (-1, 0, 0), (0, 1, 0)), face([1, 3, 7, 5], (1, 0, 0), (0, 1, 0))]
    shell = e("CLOSED_SHELL('',(%s))" % ",".join(faces))
    brep = e("MANIFOLD_SOLID_BREP('%s',%s)" % (name, shell))
    o = e("CARTESIAN_POINT('',(0,0,0))")
    z = e("DIRECTION('',(0,0,1))")
    xd = e("DIRECTION('',(1,0,0))")
    ax0 = e("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (o, z, xd))
    lu = e("( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) )")
    au = e("( NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.) )")
    su = e("( NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT() )")
    unc = e("UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-07),%s,'distance_accuracy_value','')" % lu)
    ctx = e("( GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((%s)) "
            "GLOBAL_UNIT_ASSIGNED_CONTEXT((%s,%s,%s)) REPRESENTATION_CONTEXT('Context3D','3D') )" % (unc, lu, au, su))
    rep = e("ADVANCED_BREP_SHAPE_REPRESENTATION('',(%s,%s),%s)" % (brep, ax0, ctx))
    appctx = e("APPLICATION_CONTEXT('core data for automotive mechanical design processes')")
    e("APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,%s)" % appctx)
    pctx = e("PRODUCT_CONTEXT('',%s,'mechanical')" % appctx)
    prod = e("PRODUCT('%s','%s','',(%s))" % (name, name, pctx))
    pdf = e("PRODUCT_DEFINITION_FORMATION('','',%s)" % prod)
    pdctx = e("PRODUCT_DEFINITION_CONTEXT('part definition',%s,'design')" % appctx)
    pd = e("PRODUCT_DEFINITION('design','',%s,%s)" % (pdf, pdctx))
    pds = e("PRODUCT_DEFINITION_SHAPE('','',%s)" % pd)
    e("SHAPE_DEFINITION_REPRESENTATION(%s,%s)" % (pds, rep))
    body = "\n".join("#%d=%s;" % (i + 1, s) for i, s in enumerate(ents))
    return ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('simple box model'),'2;1');\n"
            "FILE_NAME('%s.step','2026-12-15T00:00:00',(''),(''),'pas2throttle','pas2throttle','');\n"
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n%s\nENDSEC;\nEND-ISO-10303-21;\n"
            % (name, body))


def usb_c_vertical():
    """HRO TYPE-C-31-D-06 (LCSC C2689964), recommended layout (top view) from the HRO drawing."""
    name = "USB_C_Receptacle_HRO_TYPE-C-31-D-06_Vertical"
    xs = [-2.75, -1.25, -0.75, -0.25, 0.25, 0.75, 1.25, 2.75]
    arow = ["A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12"]
    brow = ["B12", "B9", "B8", "B7", "B6", "B5", "B4", "B1"]
    L = []
    for row, y in ((arow, -0.865), (brow, 0.865)):
        for n, x in zip(row, xs):
            L.append('\t(pad "%s" smd roundrect (at %g %g) (size 0.3 0.87) (layers "F.Cu" "F.Paste" "F.Mask") '
                     '(roundrect_rratio 0.25))' % (n, x, y))
    for x in (-2.4, 2.4):
        for y in (-2.15, 2.15):
            L.append('\t(pad "SH" thru_hole oval (at %g %g) (size 1.35 1.1) (drill oval 0.85 0.6) '
                     '(layers "*.Cu" "*.Mask") (zone_connect 2))' % (x, y))   # solid to the GND pour
    L.append('\t(pad "" np_thru_hole circle (at -3.75 0) (size 0.52 0.52) (drill 0.52) (layers "*.Cu" "*.Mask") (clearance 0.35))')
    L.append('\t(pad "" np_thru_hole oval (at 3.75 0) (size 0.72 0.52) (drill oval 0.72 0.52) (layers "*.Cu" "*.Mask") (clearance 0.35))')

    def rect(layer, w, x0, y0, x1, y1):
        return '\t(fp_rect (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (fill no) (layer "%s"))' % (
            x0, y0, x1, y1, w, layer)
    gfx = [rect("F.Fab", 0.1, -4.47, -1.58, 4.47, 1.58), rect("F.CrtYd", 0.05, -4.75, -3.0, 4.75, 3.0),
           '\t(fp_line (start -4.6 -1.75) (end -3.3 -1.75) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
           '\t(fp_line (start 3.3 -1.75) (end 4.6 -1.75) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
           '\t(fp_line (start -4.6 1.75) (end -3.3 1.75) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
           '\t(fp_line (start 3.3 1.75) (end 4.6 1.75) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))',
           '\t(fp_circle (center -3.3 -1.4) (end -3.2 -1.4) (stroke (width 0.2) (type solid)) (fill yes) (layer "F.SilkS"))']
    txt = ('(footprint "%s"\n\t(version 20241229)\n\t(generator "pcbnew")\n\t(generator_version "9.0")\n\t(layer "F.Cu")\n'
           '\t(descr "USB-C 2.0 receptacle, vertical, 16 pin, HRO TYPE-C-31-D-06, https://www.lcsc.com/product-detail/C2689964.html")\n'
           '\t(tags "USB C Type-C receptacle vertical")\n'
           '\t(property "Reference" "REF**" (at 0 -3.8 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))\n'
           '\t(property "Value" "%s" (at 0 3.8 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
           '\t(attr through_hole)\n%s\n%s\n'
           '\t(model "${KIPRJMOD}/Libs/3dshapes/%s.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n)\n'
           % (name, name, "\n".join(gfx), "\n".join(L), name))
    # 3D: body 8.94 x 3.16 x 6.4 mm standing on the board (KiCad model frame: y up)
    step = step_box(name, -4.47, -1.58, 0, 4.47, 1.58, 6.4)
    return name, txt, step


def solder_jumper():
    """Open jumper with exactly the pads of KiCad's R_0603_1608Metric_Pad0.98x0.95mm_HandSolder (0.85 mm gap): bridge it
    with solder, or fit a 0603 0R.  No 3D model, excluded from BOM and placement files (nothing is fitted)."""
    import os, re
    ki = os.environ.get("KICAD_SHARE", "C:/Program Files/KiCad/10.0/share/kicad")
    src = open(ki + "/footprints/Resistor_SMD.pretty/R_0603_1608Metric_Pad0.98x0.95mm_HandSolder.kicad_mod",
               encoding="utf-8").read()
    name = "SolderJumper_0603_HandSolder_Open"
    txt = src.replace('(footprint "R_0603_1608Metric_Pad0.98x0.95mm_HandSolder"', '(footprint "%s"' % name, 1)
    txt = re.sub(r'\(descr "[^"]*"\)', '(descr "Open solder jumper on 0603 hand-solder resistor pads (0.85 mm gap): '
                 'bridge with solder or fit a 0603 0R")', txt, 1)
    txt = re.sub(r'\(property "Value" "[^"]*"', '(property "Value" "%s"' % name, txt, 1)
    txt = re.sub(r'\(attr smd\)', '(attr smd exclude_from_pos_files exclude_from_bom)', txt, 1)
    k = txt.index("\t(model ")
    depth, e = 0, k + 1
    while True:
        c = txt[e]
        depth += c == "("
        depth -= c == ")"
        e += 1
        if depth == 0:
            break
    txt = txt[:k] + txt[e:].lstrip("\n")
    txt = txt.replace('(layers "F.Cu" "F.Mask" "F.Paste")', '(layers "F.Cu" "F.Mask")')   # no paste: nothing fitted
    assert "exclude_from_bom" in txt and "(model" not in txt
    return name, txt, None


CUSTOM = {"USB_C_Receptacle_HRO_TYPE-C-31-D-06_Vertical": usb_c_vertical,
          "SolderJumper_0603_HandSolder_Open": solder_jumper}
