"""Hand-placed, wired schematic sheets (VELION style). Coordinates in grid units (1 = 2.54 mm)."""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw
from draw import G, Sheet, sheet_symbol, uid, Q, font
import design as D

REPO = sys.argv[1]
draw.OUT = REPO
draw.PROJ_SYMLIB = os.path.join(REPO, "Libs", "neohub.kicad_sym")


def P(x, y):
    return (round(x * G, 3), round(y * G, 3))


class S(Sheet):
    """Sheet with grid-unit helpers."""

    def pl(self, ref, x, y, r=0, **kw):
        if "ref_xy" in kw and kw["ref_xy"]:
            kw["ref_xy"] = P(*kw["ref_xy"])
        if "val_xy" in kw and kw["val_xy"]:
            kw["val_xy"] = P(*kw["val_xy"])
        return self.place(ref, x * G, y * G, r, **kw)

    def W(self, *pts):
        return self.w(*[p if isinstance(p[0], float) and False else p for p in pts])

    def T(self, s, x, y, size=1.27, bold=False):
        self.text(s, x * G, y * G, size, bold)

    def title(self, s, x, y):
        self.text(s, x * G, y * G, 1.524, True)

    # vertical 2-pin part between a node on a horizontal line and GND / a rail
    def shunt(self, ref, x, y_top, bottom="GND", top=None, hide_gnd=False):
        p = self.pl(ref, x, y_top + 1.5)
        if bottom == "GND":
            self.gnd(p.p(2), hide_gnd)
        if top:
            self.pwr(top, p.p(1))
        return p


def gnd_g(sh, x, y, hide=False, r=0):
    sh.gnd(P(x, y), hide, r)


# =============================================================================== INPUTS
def inputs():
    sh = S("Inputs", "inputs.kicad_sch", "A4", D.SHEETS[3][2])
    sh.title("PROTECTED INPUTS  (5V sensors -> 3.3V ESP32 pins)", 5, 4.5)
    rows = [("PAS_A", "J3", "D401", "R401", "R402", "R403", "C401", "D402", "IO11  PAS signal (3-wire) / PAS channel A (4-wire)"),
            ("PAS_B", None, "D403", "R404", "R405", "R406", "C402", "D404", "IO12  PAS channel B (4-wire only, open on 3-wire PAS)"),
            ("BRK_L", "J6", "D405", "R407", "R408", "R409", "C403", "D406", "IO13  brake lever L (switch to GND or 3-wire hall)"),
            ("BRK_R", "J7", "D407", "R410", "R411", "R412", "C404", "D408", "IO14  brake lever R (switch to GND or 3-wire hall)"),
            ("AN1", "J4", "D409", None, "R413", "R414", "C405", "D410", "IO1   throttle A / joystick X / potentiometer"),
            ("AN2", "J5", "D411", None, "R415", "R416", "C406", "D412", "IO2   throttle B / joystick Y / potentiometer")]
    y0, pitch = 12, 9
    for i, (sig, j, tvs, pu, rs, rd, c, cl, note) in enumerate(rows):
        yc = y0 + i * pitch
        if j:
            con = sh.pl(j, 12, yc - 1, mirror=True, fields="left")
            sh.w(con.p(1), P(15, yc - 2))
            sh.pwr("+5V_SENS", P(15, yc - 2))
            sh.w(con.p(2), P(16, yc - 1))
            gnd_g(sh, 16, yc - 1, r=90)
            start = con.p(3)
            if j in ("J6", "J7"):   # to the optional (DNP) hardware brake diodes on the Drivers sheet
                sh.w(P(17, yc), P(17, yc + 2))
                sh.hl(sig + "_IN", P(17, yc + 2), 180, "output")
            if j == "J3":
                sh.w(con.p(4), P(16, yc + 1), P(16, yc + pitch), P(18, yc + pitch))
        else:
            start = P(18, yc)
        t = sh.pl(tvs, 18, yc + 1.5, r=270)
        gnd_g(sh, 18, yc + 3)
        sh.w(start, t.p(1))
        x = 18
        if pu:
            r = sh.pl(pu, 22, yc - 1.5)
            sh.pwr("+5V_SENS", r.p(1))
            sh.w(t.p(1), r.p(2))
            x = 22
        rser = sh.pl(rs, 27, yc, r=90)
        sh.w(P(x, yc), rser.p(1))
        rdn = sh.pl(rd, 32, yc + 1.5)
        gnd_g(sh, 32, yc + 3)
        cc = sh.pl(c, 36, yc + 1.5)
        gnd_g(sh, 36, yc + 3)
        dc = sh.pl(cl, 40, yc - 1.5, r=270)
        sh.pwr("+3V3", dc.p(1))
        sh.w(rser.p(2), rdn.p(1), cc.p(1), dc.p(2), P(46, yc))
        jp = sh.pl(D.IOJP[sig], 48, yc, fields="above", hide_val=False)      # 0R: unsolder to free the ESP32 pin
        sh.hl(sig, jp.p(2), 0, "output")
        sh.T(note, 56, yc - 0.6)
    sh.title("Why this cell (same as the VELION mainboard inputs, adapted to 5V accessories)", 5, 65)
    sh.T("SMF6.0A TVS right at the screw terminal: clamps ESD / harness transients before anything else.\n"
         "Digital (PAS, brakes): 2k2 pull-up to fused +5V_SENS -> works with open-collector hall sensors and plain switches to GND.\n"
         "   10k / 20k divider: 5V -> 3.33V at the pin.  RC: Rth = 10k || 20k = 6k7, C = 10nF -> fc = 1/(2pi Rth C) = 2.4 kHz (PAS < 100 Hz).\n"
         "Analog (throttles, joystick, pot): 10k / 15k divider: 5V -> 3.0V full scale (hall throttle 0.8..4.2V -> 0.5..2.5V).\n"
         "   RC: Rth = 10k || 15k = 6k, C = 100nF -> fc = 265 Hz.  Open input reads 0 V (pull-down) = throttle closed.\n"
         "1N4148W to +3V3: last-resort clamp, the 10k series resistor limits the fault current to < 2 mA even at 24 V.\n"
         "+5V_SENS is the fused sensor supply (300 mA PTC on the Power sheet) for PAS + hall brakes + throttles.\n"
         "JP1..JP6 (0R, fitted): unsolder one to free its ESP32 pin from that input (e.g. to reuse the pin with a wire on its pad).",
         5, 67)
    sh.write(5)
    return sh


# ============================================================================== DRIVERS
def s_cell(sh, net, x, y, rail):
    """bidirectional level shifter: ESP32 side (hierarchical label) at x, 5 V line label at x + 19 (grid units)"""
    c = D.S_CELL[net]
    sh.hl(net + "_IO", P(x, y), 180, "bidirectional")
    rio = sh.pl(c["rio"], x + 3, y - 1.5)
    sh.pwr("+3V3", rio.p(1))
    q = sh.pl(c["q"], x + 8, y - 1, r=270, fields="above", ref_xy=(0, 2.0), val_xy=(0, 2.6))
    sh.pwr("+3V3", q.p(1))
    rpu = sh.pl(c["rpu"], x + 14, y - 1.5)
    if rail == "+5V":
        sh.pwr("+5V", rpu.p(1))
    else:
        sh.label(rail, rpu.p(1), 0)
    t = sh.pl(c["tvs"], x + 18, y + 1.5, r=270)
    gnd_g(sh, x + 18, y + 3)
    sh.w(P(x, y), rio.p(2), q.p(2))
    sh.w(q.p(3), rpu.p(2), t.p(1), P(x + 22, y))
    sh.label(net, P(x + 22, y))


def brk_cell(sh, ch, x, y):
    c = D.BRK_CELL[ch]
    n = "DRV%d_BRK" % ch
    sh.hl(n + "_CMD", P(x - 1, y + 2), 180, "input")
    rg = sh.pl(c["rg"], x + 1, y + 3.5)
    gnd_g(sh, x + 1, y + 5)
    q = sh.pl(c["q"], x + 4, y + 2, fields="right")
    gnd_g(sh, x + 5, y + 4)
    sh.w(P(x - 1, y + 2), rg.p(1), q.p(1))
    d = sh.pl(c["dio"], x + 9, y - 2, ref_xy=(0, -3.0), val_xy=(0, -1.9))
    sh.hl("BRK_L_IN", d.p(1), 180, "input")
    sh.hl("BRK_R_IN", d.p(2), 0, "input")
    t = sh.pl(c["tvs"], x + 18, y + 1.5, r=270)
    gnd_g(sh, x + 18, y + 3)
    sh.w(q.p(3), d.p(3), t.p(1), P(x + 22, y))
    sh.label(n, P(x + 22, y))


def drivers():
    sh = S("Drivers", "drivers.kicad_sch", "A3", D.SHEETS[2][2])
    chans = [(1, 5, "THR1_PWM", "J1", "D301", "D302", "F301",
              ("R301", "R302", "C301", "R303", "C302", "R304", "R305", "R306"), 1, "L"),
             (2, 60, "THR2_PWM", "J2", "D303", "D304", "F302",
              ("R307", "R308", "C303", "R309", "C304", "R310", "R311", "R312"), 2, "R")]
    for ch, x0, pwm, j, dv, dt, f, (rpd, rs1, c1, rs2, c2, rf, rg, ro), unit, side in chans:
        v5, gd = "5V_DRV%d" % ch, "GND_DRV%d" % ch
        sh.title("MOTOR DRIVER %s  (10-wire cable, Bafang main-cable order)" % side, x0, 4.5)
        # connector: one label per pin
        con = sh.pl(j, x0 + 3, 13, mirror=True, fields="left")
        for i, fn in enumerate(D.DRV_PINS):
            a = con.p(i + 1)
            sh.w(a, (a[0] + 2 * G, a[1]))
            sh.label(D.drv_net(ch, fn), (a[0] + 2 * G, a[1]))
        # 5V in (to the diode-OR on the Power sheet) + TVS
        sh.label(v5, P(x0 + 18, 9))
        sh.w(P(x0 + 18, 9), P(x0 + 26, 9))
        sh.hl(v5, P(x0 + 26, 9), 0, "output")
        tv = sh.pl(dv, x0 + 22, 10.5, r=270)
        sh.w(tv.p(2), P(x0 + 22, 13))
        sh.label(gd, P(x0 + 22, 13), 0)
        # driver ground -> 1 A / 63 V fuse -> board GND
        sh.T("cable-ground fuse", x0 + 37, 8)
        fu = sh.pl(f, x0 + 40, 12, r=270)          # Fuse_Small: horizontal pins, turned so pin 2 is at the bottom
        sh.label(gd, fu.p(1), 0)
        sh.gnd(fu.p(2), False, 0)
        # battery voltage sense
        bc = D.BAT_CELL[ch]
        sh.label("DRV%d_BAT" % ch, P(x0 + 14, 18))
        ra = sh.pl(bc["ra"], x0 + 22, 18, r=90)
        rb = sh.pl(bc["rb"], x0 + 26, 19.5)
        gnd_g(sh, x0 + 26, 21)
        cc = sh.pl(bc["c"], x0 + 30, 19.5)
        gnd_g(sh, x0 + 30, 21)
        sh.w(P(x0 + 14, 18), ra.p(1))
        sh.w(ra.p(2), rb.p(1), cc.p(1), P(x0 + 34, 18))
        sh.hl("DRV%d_BAT_SENSE" % ch, P(x0 + 34, 18), 0, "output")
        sh.T("battery voltage: 330k / 10k\n100 V -> 2.94 V at the ADC", x0 + 34, 19.5)
        # throttle out
        yc = 30
        sh.T("THROTTLE OUT", x0, 25.5)
        sh.hl(pwm, P(x0 + 5, yc), 180, "input")
        sh.pl("JP%d" % (6 + ch), x0 + 7, yc, fields="above")      # 0R: unsolder to free the ESP32 pin
        a = sh.pl(rpd, x0 + 9, yc + 1.5)
        gnd_g(sh, x0 + 9, yc + 3)
        b = sh.pl(rs1, x0 + 13, yc, r=90)
        cA = sh.pl(c1, x0 + 17, yc + 1.5, fields="left")
        gnd_g(sh, x0 + 17, yc + 3)
        d = sh.pl(rs2, x0 + 20, yc, r=90)
        cB = sh.pl(c2, x0 + 24, yc + 1.5, fields="left")
        gnd_g(sh, x0 + 24, yc + 3)
        u = sh.pl("U4", x0 + 30, yc + 1, unit=unit)
        sh.w(a.p(1), b.p(1))
        sh.w(b.p(2), cA.p(1), d.p(1))
        sh.w(d.p(2), cB.p(1), u.p({1: 3, 2: 5}[unit]))
        minus = u.p({1: 2, 2: 6}[unit])
        out = u.p({1: 1, 2: 7}[unit])
        sh.w(minus, P(x0 + 26, yc + 2), P(x0 + 26, yc + 6))
        g = sh.pl(rg, x0 + 26, yc + 7.5)
        gnd_g(sh, x0 + 26, yc + 9)
        fb = sh.pl(rf, x0 + 30, yc + 6, r=90)
        sh.w(P(x0 + 26, yc + 6), fb.p(1))
        sh.w(fb.p(2), P(x0 + 35, yc + 6), P(x0 + 35, yc + 1))
        o = sh.pl(ro, x0 + 38, yc + 1, r=90)
        sh.w(out, P(x0 + 35, yc + 1), o.p(1))
        t = sh.pl(dt, x0 + 42, yc + 2.5, r=270)
        sh.w(t.p(2), P(x0 + 42, yc + 5))
        sh.label(gd, P(x0 + 42, yc + 5), 0)
        sh.w(o.p(2), t.p(1), P(x0 + 46, yc + 1))
        sh.label("THR%d_OUT" % ch, P(x0 + 46, yc + 1))
        # brake out
        sh.T("BRAKE OUT  (ESP32 -> brake wire low;  BAT54A DNP: lever path option)", x0, 41)
        brk_cell(sh, ch, x0 + 6, 48)
        # serial / aux lines
        sh.T("S1..S4: serial / aux lines (any function, set in firmware)", x0, 56.5)
        for k in range(4):
            s_cell(sh, "DRV%d_S%d" % (ch, k + 1), x0 + 6, 62 + 9 * k, v5)
    # ---- display
    x0 = 115
    sh.title("DISPLAY  (6 wires, Bafang display order)", x0, 4.5)
    con = sh.pl("J11", x0 + 3, 11, mirror=True, fields="left")
    for i, fn in enumerate(D.DISP_PINS):
        a = con.p(i + 1)
        if fn == "GND":
            sh.w(a, (a[0] + 2 * G, a[1]))
            sh.gnd((a[0] + 2 * G, a[1]), r=90, hide=True)
            continue
        sh.w(a, (a[0] + 2 * G, a[1]))
        sh.label({"BAT": "DISP_BAT", "KEY": "DISP_KEY"}.get(fn, "DISP_" + fn), (a[0] + 2 * G, a[1]))
    jp = D.DISP_JP
    for k, (ref, l, r_) in enumerate(((jp["bat_l"], "DRV1_BAT", "DISP_BAT"), (jp["bat_r"], "DRV2_BAT", "DISP_BAT"),
                                       (jp["key_l"], "DISP_KEY", "DRV1_KEY"), (jp["key_r"], "DISP_KEY", "DRV2_KEY"))):
        y = 18 + 3 * k
        z = sh.pl(ref, x0 + 12, y, fields="above", hide_val=False)
        sh.label(l, z.p(1), 180)
        sh.label(r_, z.p(2), 0)
    sh.T("JP9 (0R) display battery from driver L, JP10 (open) from driver R.\n"
         "JP11 / JP12 (0R): the display key (power lock) switches both drivers on.\n"
         "Two separate batteries: remove JP12 and wire driver R's key to its own switch.", x0, 29.5)
    sh.T("S1..S3: serial / aux lines", x0, 35.5)
    for k in range(3):
        s_cell(sh, "DISP_S%d" % (k + 1), x0 + 6, 42 + 9 * k, "+5V")
    # op-amp supply
    sh.title("OP-AMP SUPPLY", x0, 68)
    u = sh.pl("U4", x0 + 9, 75, unit=3, fields="right", ref_xy=(0.3, -0.5), val_xy=(0.3, 0.5))
    sh.w(u.p(8), P(x0 + 8, 71), P(x0 + 17, 71))
    sh.pwr("+5V", P(x0 + 8, 71))
    c = sh.pl("C305", x0 + 17, 72.5)
    gnd_g(sh, x0 + 17, 74)
    gnd_g(sh, x0 + 8, 78)
    sh.title("HOW IT WORKS", x0, 81)
    sh.T("The rider's controls (PAS, brakes, throttles, joystick) stay on their own terminals.\n"
         "The ESP32 sits between the display and the two drivers:\n"
         "  - display <-> ESP32 <-> driver L / driver R on three UARTs (any S line,\n"
         "    TX / RX order set in firmware: no cable has to be re-pinned),\n"
         "  - throttle: PWM -> 2nd-order RC 159 Hz -> LMV358 x1.5 -> 0..4.5 V,\n"
         "    10k pull-down: 0 V while the ESP32 boots,\n"
         "  - brake: the ESP32 reads both levers and pulls each driver's brake wire\n"
         "    low through its own 2N7002 (any lever -> any driver, set in firmware).\n"
         "    Fit the BAT54A (DNP) for a hardware path: either lever -> that driver.\n"
         "S line: 2N7002 with the gate on +3V3 = bidirectional 3.3 V <-> 5 V shifter.\n"
         "  4k7 pull-up to the 5 V of that cable, 10k to +3V3 on the ESP32 side,\n"
         "  SMF6.0A at the terminal.  TX, RX (up to ~50 kbaud), input, or open-drain\n"
         "  pull-low (speed limit, reverse, cruise ...).\n"
         "!! BAT and KEY carry battery voltage (up to 100 V): never wire them to\n"
         "!! another pin.  Pot or coat the board (60 V clearance on the outer layers).", x0, 83)
    sh.write(4)
    return sh


# ================================================================================ POWER
def power():
    sh = S("Power", "power.kicad_sch", "A4", D.SHEETS[0][2])
    # ---- USB-C
    sh.title("USB-C: 5V + native USB programming", 5, 17)
    j = sh.pl("J8", 14, 30, ref_xy=(-1.5, -9.8), val_xy=(1.5, -9.8))
    sh.nc(j.p("A8"))
    sh.nc(j.p("B8"))
    sh.w(j.p("SH"), P(11, 40), P(14, 40))
    sh.w(j.p("A1"), P(14, 40))
    gnd_g(sh, 14, 40)
    sh.w(j.p("A5"), P(21, 26))
    sh.label("CC1", P(21, 26))
    sh.w(j.p("B5"), P(21, 27))
    sh.label("CC2", P(21, 27))
    sh.w(j.p("A7"), P(22, 29))
    sh.w(j.p("B7"), P(22, 30), P(22, 29))
    sh.w(j.p("A6"), P(23, 31))
    sh.w(j.p("B6"), P(23, 32), P(23, 31))
    u3 = sh.pl("U3", 30, 29, ref_xy=(-2.5, -2.6), val_xy=(4, 4))
    sh.w(P(22, 29), u3.p(1))
    sh.label("USB_DN", P(24, 29))
    sh.label("USB_DP", P(24, 31))
    sh.w(P(23, 31), P(26, 31), P(26, 30), u3.p(3))
    sh.w(u3.p(6), P(36, 29))
    sh.hl("USB_DN", P(36, 29), 0)
    sh.w(u3.p(4), P(36, 30))
    sh.hl("USB_DP", P(36, 30), 0)
    sh.w(u3.p(5), P(30, 24))
    gnd_g(sh, 30, 32, hide=True)
    # VBUS rail
    sh.w(j.p("A4"), P(46, 24))
    sh.pl("#FLG01", 27, 24, val_xy=(0, -1.6))
    sh.pwr("VBUS", P(40, 24))
    c = sh.pl("C101", 34, 25.5)
    gnd_g(sh, 34, 27, hide=True)
    for ref, x in (("R101", 20), ("R102", 24)):
        r = sh.pl(ref, x, 45.5)
        sh.w(r.p(1), P(x, 43.5))
        sh.label("CC1" if ref == "R101" else "CC2", P(x, 43.5))
        gnd_g(sh, x, 47)
    sh.T("5k1 on CC1/CC2 = USB-C sink:\nany C charger / PC gives 5V", 27, 43)
    # ---- diode OR
    sh.title("5V DIODE-OR  (driver L, driver R, USB: no back-feed)", 37, 4.5)
    for ref, y, src in (("D101", 10, "5V_DRV1"), ("D102", 14, "5V_DRV2"), ("D103", 18, "VBUS")):
        dd = sh.pl(ref, 50, y, mirror=True, fields="above", ref_xy=(0, -1.3), val_xy=(0, 1.4))
        if src != "VBUS":
            sh.w(P(45, y), dd.p(2))
            sh.hl(src, P(45, y), 180, "input")
        else:
            sh.w(P(46, 24), P(46, 18), dd.p(2))
        sh.w(dd.p(1), P(54, y))
    sh.w(P(54, 18), P(54, 10))
    sh.w(P(54, 10), P(77, 10))
    sh.pwr("+5V", P(56, 10))
    for ref, x in (("C102", 58), ("C103", 62), ("C104", 66), ("C105", 70)):
        sh.pl(ref, x, 11.5)
        gnd_g(sh, x, 13)
    sh.pl("#FLG02", 73, 10, val_xy=(0, -1.6))
    # ---- LDO
    sh.title("3.3V LDO", 77, 4.5)
    u1 = sh.pl("U1", 80, 11, ref_xy=(0, -2.4), val_xy=(0, -3.4))
    sh.w(u1.p(3), P(75, 11), P(75, 10))
    gnd_g(sh, 80, 14)
    sh.w(u1.p(5), P(95, 10))
    for ref, x in (("C106", 87), ("C107", 91)):
        sh.pl(ref, x, 11.5)
        gnd_g(sh, x, 13)
    sh.pwr("+3V3", P(95, 10))
    sh.pl("#FLG03", 99, 17, val_xy=(0, -1.6))
    sh.w(P(99, 17), P(99, 18))
    gnd_g(sh, 99, 18)
    # ---- sensor 5V
    sh.title("SENSOR 5V (PAS, brakes, throttles)", 56, 18)
    sh.pwr("+5V", P(56, 22))
    f = sh.pl("F101", 60, 22, r=90, ref_xy=(0, -1.4), val_xy=(0, 1.4))
    sh.w(P(56, 22), f.p(1))
    sh.w(f.p(2), P(76, 22))
    sh.pl("C108", 64, 23.5)
    gnd_g(sh, 64, 25)
    sh.pl("D104", 68, 23.5, r=270)
    gnd_g(sh, 68, 25)
    sh.pl("#FLG04", 72, 22, val_xy=(0, -1.6))
    sh.pwr("+5V_SENS", P(76, 22))
    # ---- sense dividers
    sh.title("SUPPLY MONITORING (ADC)", 44, 27)
    divs = [("R103", "R104", "C109", "+5V", "V5_SENSE"), ("R105", "R106", "C110", "5V_DRV1", "DRV1_SENSE"),
            ("R107", "R108", "C111", "5V_DRV2", "DRV2_SENSE"), ("R109", "R110", "C112", "VBUS", "VBUS_SENSE")]
    for k, (ra, rb, cc, src, out) in enumerate(divs):
        x = 52 + 14 * k
        r1 = sh.pl(ra, x, 32.5)
        if src in ("+5V", "VBUS"):
            sh.pwr(src, r1.p(1))
        else:
            sh.w(r1.p(1), P(x, 30), P(x - 2, 30))
            sh.hl(src, P(x - 2, 30), 180, "input")
        r2 = sh.pl(rb, x, 35.5)
        gnd_g(sh, x, 37)
        c = sh.pl(cc, x + 4, 35.5)
        gnd_g(sh, x + 4, 37)
        sh.w(r1.p(2), c.p(1), P(x + 7, 34))
        sh.hl(out, P(x + 7, 34), 0, "output")
    # ---- notes
    sh.title("POWER BUDGET / NOTES", 5, 51)
    sh.T("Sources: 5V throttle supply of driver L and/or driver R and/or USB-C, OR'ed by SS34 Schottky diodes (3 A, Vf ~0.45 V @ 0.5 A).\n"
         "  -> plug the USB cable while the drivers are powered: nothing back-feeds the drivers or the PC.\n"
         "+5V rail (~4.5 V): 100uF + 2x 22uF + 100nF bulk. Absorbs the Wi-Fi TX bursts (~350 mA peaks) and the cable inductance of the drivers' 5V.\n"
         "+3V3: ME6211 500 mA LDO (dropout ~0.25 V @ 400 mA, fine from 4.5 V). 22uF + 100uF at the output + 22uF at the module.\n"
         "+5V_SENS: 300 mA hold / 650 mA trip PTC for the accessories (PAS ~10-30 mA, hall throttles / brakes ~10 mA each).\n"
         "   It limits a shorted accessory cable; a weak driver 5V may still sag (and reset the ESP32) before the PTC trips.\n"
         "ESP32-S3 draw: ~30-60 mA radio off (CPU clock dependent: run at 80 MHz), BLE adds ~20 mA avg, Wi-Fi TX 350 mA peak -> Wi-Fi only on USB.\n"
         "   Typical e-bike controller 5V throttle supply: 50-200 mA -> BLE on driver power is fine, Wi-Fi only on USB.\n"
         "Sense dividers 22k/10k: 5 V -> 1.56 V at the ADC (full scale 3.3 V <-> 10.6 V), 100 nF -> fc = 230 Hz.", 5, 53)
    sh.write(2)
    return sh


# ================================================================================== MCU
def mcu():
    sh = S("MCU", "mcu.kicad_sch", "A4", D.SHEETS[1][2])
    ux, uy = 58, 36
    u = sh.pl("U2", ux, uy, ref_xy=(-4, -10.6), val_xy=(0, 7.5))
    local = {"EN", "BOOT", "LED_STAT", "CAN_TX", "CAN_RX"}
    pins = D.PARTS[[p["ref"] for p in D.PARTS].index("U2")]["pins"]
    for num, net in pins.items():
        if net is None:
            sh.nc(u.p(num))
            continue
        if net in ("GND", "+3V3"):
            continue
        pt = u.p(num)
        left = pt[0] < ux * G
        end = (pt[0] - 3 * G, pt[1]) if left else (pt[0] + 3 * G, pt[1])
        sh.w(pt, end)
        if net in local:
            sh.label(net, end, 180 if left else 0)
        else:
            sh.hl(net, end, 180 if left else 0)
    sh.w(u.p(3), P(ux, 20), P(66, 20))
    sh.pwr("+3V3", P(ux, 20))
    for ref, x in (("C201", 62), ("C202", 66)):
        sh.pl(ref, x, 21.5)
        gnd_g(sh, x, 23)
    gnd_g(sh, ux, uy + 12)
    sh.title("ESP32-S3-MINI-1-N8 (Wi-Fi / BLE 5, native USB, 3 UARTs)", 5, 4.5)
    sh.T("PROGRAMMING: plug USB-C, Arduino IDE -> board \"ESP32S3 Dev Module\", \"USB CDC On Boot: Enabled\", Upload.\n"
         "  The S3 has a built-in USB Serial/JTAG on IO19 (D-) / IO20 (D+): no USB-UART chip, no driver to install.\n"
         "  If a sketch crashes the USB: hold BOOT, tap RESET, release BOOT -> ROM download mode, upload again.\n"
         "STRAPPING: IO0 (BOOT) high at reset (10k pull-up).  IO45 (VDD_SPI) and IO46 must be low at reset: they drive\n"
         "  the throttle PWM, which has a 10k pull-down.  IO3 (V5_SENSE) only matters if the JTAG eFuse is burnt.\n"
         "UARTs: display, driver L and driver R each get a hardware UART, routed by the GPIO matrix to any S line.\n"
         "Antenna on the board edge, no copper under it.  C201 22uF + C202 100nF right at the 3V3 pin.", 5, 6.5)
    # reset / boot
    sh.title("RESET", 5, 54.5)
    sh.pwr("+3V3", P(10, 58))
    sh.pl("R201", 10, 59.5)
    sh.pl("C203", 14, 62.5)
    gnd_g(sh, 14, 64)
    sw = sh.pl("SW1", 18, 63, r=270, fields="right")
    gnd_g(sh, 18, 65)
    sh.w(P(7, 61), P(18, 61))
    sh.label("EN", P(7, 61), 180)
    sh.title("BOOT", 22, 54.5)
    sh.pwr("+3V3", P(26, 58))
    sh.pl("R202", 26, 59.5)
    sh.pl("SW2", 30, 63, r=270, fields="right")
    gnd_g(sh, 30, 65)
    sh.w(P(24, 61), P(30, 61))
    sh.label("BOOT", P(24, 61), 180)
    sh.title("LEDs", 35, 54.5)
    sh.w(P(36, 61), P(39, 61))
    sh.label("LED_STAT", P(36, 61), 180)
    r = sh.pl("R203", 40.5, 61, r=90)
    dl = sh.pl("D201", 44, 62.5, r=90)
    sh.w(r.p(2), dl.p(2))
    gnd_g(sh, 44, 64)
    sh.pwr("+3V3", P(49, 58))
    sh.pl("R204", 49, 59.5)
    sh.pl("D202", 49, 62.5, r=90)
    gnd_g(sh, 49, 64)
    # CAN bus
    cx, cy = 90, 21
    sh.title("CAN BUS  (not isolated: shares the battery negative)", 74, 9)
    u8 = sh.pl("U8", cx, cy, ref_xy=(-8, -5), val_xy=(-8, -4))
    for num, net in (("1", "CAN_TX"), ("4", "CAN_RX")):
        pt = u8.p(num)
        sh.w(pt, P(76, pt[1] / G))
        sh.label(net, P(76, pt[1] / G), 180)
    sh.w(u8.p("5"), P(79, u8.p("5")[1] / G))                 # VIO
    sh.pwr("+3V3", P(79, u8.p("5")[1] / G))
    sh.shunt("C205", 79, u8.p("5")[1] / G)
    sh.w(u8.p("8"), P(84, u8.p("8")[1] / G), P(84, cy + 4))     # STB low = normal mode
    gnd_g(sh, 84, cy + 4)
    sh.w(u8.p("3"), P(cx, cy - 7), P(93, cy - 7))               # VCC
    sh.pwr("+3V3", P(cx, cy - 7))
    sh.shunt("C204", 93, cy - 7)
    sh.w(u8.p("2"), P(cx, cy + 5))
    gnd_g(sh, cx, cy + 5)
    jcan = sh.pl("J12", 109, cy, fields="right")
    sh.w(u8.p("7"), jcan.p(1))                                   # CANH
    jp = sh.pl("JP13", 100, cy + 1, r=270)
    rt = sh.pl("R205", 100, cy + 4.5)
    sh.w(P(100, u8.p("7")[1] / G), jp.p(1))
    sh.w(jp.p(2), rt.p(1))
    sh.w(rt.p(2), P(100, cy + 7))
    sh.w(u8.p("6"), P(97, cy + 1), P(97, cy + 7), P(104, cy + 7), P(104, cy), jcan.p(2))   # CANL
    sh.w(jcan.p(3), P(106, cy + 1), P(106, cy + 3))
    gnd_g(sh, 106, cy + 3)
    sh.T("TCAN3403-Q1 alone is the protection (no external parts needed):\n"
         "  bus pins +-58 V DC: survives CANH / CANL shorted to a <= 13S (54.6 V) battery,\n"
         "  +-30 V common mode, ISO 10605 ESD +-8 kV contact / +-15 kV air, ISO 7637 pulses,\n"
         "  TXD dominant time-out, thermal shutdown, undervoltage lock-out.\n"
         "No bus TVS on purpose: a TVS clamping below 58 V would burn on a battery short.\n"
         "14S (58.8 V full) is above the 58 V rating: keep CAN wires away from BAT+ there.\n"
         "JP13 (open): bridge to fit the 120R termination, only at the two ends of the bus.\n"
         "STB tied low = always in normal mode.  TXD internal pull-up = recessive during boot.\n"
         "Firmware: TWAI driver, TX = IO26, RX = IO48.  VCC and VIO from +3V3 (60 mA dominant).", 74, 32)
    sh.title("MOUNTING", 75, 54.5)
    for i in range(4):
        sh.pl("H%d" % (i + 1), 77 + 5 * i, 59)
    sh.write(3)
    return sh


# ============================================================================== SENSORS
def sensors():
    sh = S("Sensors", "sensors.kicad_sch", "A4", D.SHEETS[4][2])
    sh.title("IMU  LSM6DS3TR-C  (I2C 0x6A, INT1 -> IO9)", 5, 12)
    u = sh.pl("U5", 30, 30, ref_xy=(-4, -7), val_xy=(5, 7))
    for n in ("1", "2", "3"):
        sh.w(u.p(n), P(22, u.p(n)[1] / G))
    sh.w(P(22, 27), P(22, 29), P(20, 29))
    gnd_g(sh, 20, 29, hide=True)
    sh.w(u.p(14), P(16, 31))
    sh.hl("I2C_SDA", P(16, 31), 180)
    sh.w(u.p(13), P(16, 32))
    sh.hl("I2C_SCL", P(16, 32), 180)
    sh.w(u.p(12), P(22, 33))
    sh.pwr("+3V3", P(22, 33), r=90)
    sh.T("+3V3", 18.2, 32.5)
    sh.w(u.p(5), P(30, 20))
    sh.w(u.p(8), P(31, 20))
    sh.w(P(30, 20), P(39, 20))
    sh.pwr("+3V3", P(30, 20))
    for ref, x in (("C501", 35), ("C502", 39)):
        sh.pl(ref, x, 21.5)
        gnd_g(sh, x, 23)
    sh.w(u.p(4), P(40, 27))
    sh.hl("IMU_INT", P(40, 27), 0, "output")
    sh.nc(u.p(9))
    gnd_g(sh, 30, 36)
    sh.T("SA0 = GND -> address 0x6A\nCS = 3V3 -> I2C mode\nSDx/SCx (aux bus) unused -> GND", 5, 35)
    # BMP581
    sh.title("BAROMETER  BMP581  (I2C 0x46)", 5, 44)
    b = sh.pl("U6", 24, 50, ref_xy=(3, -3), val_xy=(9, -3))
    sh.w(b.p(2), P(18, 50))
    sh.hl("I2C_SCL", P(18, 50), 180)
    sh.w(b.p(4), P(18, 51))
    sh.hl("I2C_SDA", P(18, 51), 180)
    sh.w(b.p(5), P(21, 52))
    gnd_g(sh, 21, 52, hide=True)
    sh.nc(b.p(7))
    sh.w(b.p(10), P(38, 50))
    sh.w(b.p(1), P(38, 52))
    sh.w(b.p(6), P(38, 54))
    sh.w(P(38, 54), P(38, 48), P(46, 48))
    sh.pwr("+3V3", P(38, 48))
    for ref, x in (("C503", 42), ("C504", 46)):
        sh.pl(ref, x, 49.5)
        gnd_g(sh, x, 51)
    sh.w(b.p(8), P(29, 61), P(31, 61), b.p(3))
    gnd_g(sh, 31, 61, hide=True)
    sh.w(b.p(9), P(30, 60))
    gnd_g(sh, 30, 60)
    sh.T("SDO = GND -> address 0x46\nCSB = 3V3 -> I2C mode\nINT unused", 5, 56)
    # pull-ups
    sh.title("I2C PULL-UPS", 52, 12)
    sh.pwr("+3V3", P(56, 18))
    sh.w(P(56, 18), P(60, 18))
    r1 = sh.pl("R501", 56, 19.5)
    r2 = sh.pl("R502", 60, 19.5)
    sh.w(r1.p(2), P(56, 23), P(52, 23))
    sh.hl("I2C_SCL", P(52, 23), 180)
    sh.w(r2.p(2), P(60, 24), P(52, 24))
    sh.hl("I2C_SDA", P(52, 24), 180)
    sh.T("4k7: 400 kHz fast mode with ~50 pF bus.\nSCL = IO16, SDA = IO15.", 52, 27)
    # magnetometer
    sh.title("MAGNETOMETER  MMC5603NJ  (I2C 0x30)", 52, 40)
    m = sh.pl("U7", 62, 52, ref_xy=(2.5, 1.5), val_xy=(5.5, 2.5))
    sh.w(m.p("A2"), P(54, 51))
    sh.hl("I2C_SCL", P(54, 51), 180)
    sh.w(m.p("B2"), P(54, 52))
    sh.hl("I2C_SDA", P(54, 52), 180)
    sh.w(m.p("B1"), P(62, 46), P(70, 46))
    sh.pwr("+3V3", P(62, 46))
    for ref, x in (("C505", 66), ("C506", 70)):
        sh.pl(ref, x, 47.5)
        gnd_g(sh, x, 49)
    gnd_g(sh, 62, 55)
    sh.T("2.2uF minimum at VDD (MEMSIC).\nLayout: no current-carrying track\nunder or near the sensor.", 52, 58)
    sh.write(6)
    return sh


# ================================================================================= ROOT
def root():
    sh = S("Root", D.PROJECT + ".kicad_sch", "A3", "Overview, design notes and pin map")
    items = []
    names = {n: (f, desc) for n, f, desc in D.SHEETS}
    to_power = ["USB_DN", "USB_DP", "V5_SENSE", "DRV1_SENSE", "DRV2_SENSE", "VBUS_SENSE"]
    to_inputs = ["PAS_A", "PAS_B", "BRK_L", "BRK_R", "AN1", "AN2"]
    to_drivers = ["THR1_PWM", "THR2_PWM", "DRV1_BRK_CMD", "DRV2_BRK_CMD", "DRV1_BAT_SENSE", "DRV2_BAT_SENSE"] + \
        ["DRV%d_S%d_IO" % (c, k) for c in (1, 2) for k in range(1, 5)] + ["DISP_S%d_IO" % k for k in range(1, 4)]
    to_sensors = ["I2C_SCL", "I2C_SDA", "IMU_INT"]
    Y0 = 20

    def box(name, x, y, w, h, pins, page):
        blk, pts = sheet_symbol(name, names[name][0], x * G, y * G, w * G, h * G,
                                [(n, s_, sh_, yo * G) for n, s_, sh_, yo in pins], page)
        items.append(blk)
        return {n: pt for n, s_, pt in pts}

    # MCU pins on the right are at the same height as the pins of the sheet they go to: straight wires
    yi, yd, ys = Y0, Y0 + 10, Y0 + 10 + len(to_drivers) + 6
    mr = [(n, yi + 2 + k) for k, n in enumerate(to_inputs)] + [(n, yd + 2 + k) for k, n in enumerate(to_drivers)] + \
         [(n, ys + 2 + k) for k, n in enumerate(to_sensors)]
    pm = box("MCU", 60, Y0, 22, ys + 6 - Y0, [(n, "L", "bidirectional", 2 + k) for k, n in enumerate(to_power)] +
             [(n, "R", "bidirectional", y - Y0) for n, y in mr], 3)
    pp = box("Power", 20, Y0, 20, 12, [(n, "R", "bidirectional", 2 + k) for k, n in enumerate(to_power)] +
             [("5V_DRV1", "L", "bidirectional", 2), ("5V_DRV2", "L", "bidirectional", 3)], 2)
    pi = box("Inputs", 102, yi, 22, 8, [(n, "L", "output", 2 + k) for k, n in enumerate(to_inputs)] +
             [("BRK_L_IN", "R", "output", 2), ("BRK_R_IN", "R", "output", 3)], 5)
    pd = box("Drivers", 102, yd, 22, len(to_drivers) + 3,
             [(n, "L", "bidirectional", 2 + k) for k, n in enumerate(to_drivers)] +
             [("BRK_L_IN", "R", "input", 2), ("BRK_R_IN", "R", "input", 3),
              ("5V_DRV1", "R", "output", 5), ("5V_DRV2", "R", "output", 6)], 4)
    ps = box("Sensors", 102, ys, 22, 6, [(n, "L", "bidirectional", 2 + k) for k, n in enumerate(to_sensors)], 6)
    for n in to_power:
        sh.w(pp[n], pm[n])
    for n in to_inputs + to_drivers + to_sensors:
        sh.w(pm[n], (pi.get(n) or pd.get(n) or ps.get(n)))
    for n, xx in (("BRK_L_IN", 128), ("BRK_R_IN", 130)):
        sh.w(pi[n], P(xx, pi[n][1] / G), P(xx, pd[n][1] / G), pd[n])
    for n, xx, yt, xl in (("5V_DRV1", 135, 15, 18), ("5V_DRV2", 137, 14, 16)):
        sh.w(pd[n], P(xx, pd[n][1] / G), P(xx, yt), P(xl, yt), P(xl, pp[n][1] / G), pp[n])
    sh.T("5V from motor driver L / R (pin 7 of their 10-wire terminal) -> diode-OR on the Power sheet", 40, 12.6)
    for blkpts in (pm, pp, pi, pd, ps):
        for n in blkpts.values():
            if n not in sh.conn:
                sh.conn.append(n)
    sh.title("neohub v0.1  -  e-bike hub between rider controls, display and two motor drivers, ESP32-S3", 10, 6)
    notes = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "root_notes.txt"), encoding="utf-8").read().strip()
    sh.T(notes, 10, ys + 10)
    sh.write(1, items)
    return sh


if __name__ == "__main__":
    for f in (power, mcu, drivers, inputs, sensors, root):
        s = f()
        missing = [k for k, p in draw.PART.items() if p["sheet"] == s.name and k not in s.placed_refs
                   and not p.get("virtual")]
        missing += [k for k, p in draw.PART.items() if p["sheet"] == s.name and p.get("virtual")
                    and k not in s.placed_refs]
        if missing:
            print("  NOT PLACED on", s.name, missing)
    print("done")
