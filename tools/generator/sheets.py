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
draw.PROJ_SYMLIB = os.path.join(REPO, "Libs", "pas2throttle.kicad_sym")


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
    rows = [("PAS_A", "J3", "D401", "R401", "R402", "R403", "C401", "D402", "IO18  PAS signal (3-wire) / PAS channel A (4-wire)"),
            ("PAS_B", None, "D403", "R404", "R405", "R406", "C402", "D404", "IO19  PAS channel B (4-wire only, open on 3-wire PAS)"),
            ("BRK_L", "J6", "D405", "R407", "R408", "R409", "C403", "D406", "IO20  brake lever L (switch to GND or 3-wire hall)"),
            ("BRK_R", "J7", "D407", "R410", "R411", "R412", "C404", "D408", "IO21  brake lever R (switch to GND or 3-wire hall)"),
            ("AN1", "J4", "D409", None, "R413", "R414", "C405", "D410", "IO0   throttle A / joystick X / potentiometer"),
            ("AN2", "J5", "D411", None, "R415", "R416", "C406", "D412", "IO1   throttle B / joystick Y / potentiometer")]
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
            if j != "J3":   # raw terminal signal also goes to the splitter matrix
                sh.w(P(17, yc), P(17, yc + 2))
                sh.hl(sig + "_IN", P(17, yc + 2), 180, "passive")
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
         "+5V_SENS is the fused sensor supply (1.1 A PTC on the Power sheet): >= 500 mA for PAS + hall brakes + throttles.\n"
         "JP1..JP6 (0R, fitted): unsolder one to free its ESP32 pin from that input (e.g. to reuse the pin on the EXP header).",
         5, 67)
    sh.write(5)
    return sh


# ============================================================================== DRIVERS
def drivers():
    sh = S("Drivers", "drivers.kicad_sch", "A4", D.SHEETS[2][2])
    chans = [(1, 14, "THR1_PWM", "5V_DRV1", "GND_DRV1", "J1", "D301", "D302", "F301",
              ("R301", "R302", "C301", "R303", "C302", "R304", "R305", "R306"), 1, "LEFT"),
             (2, 41, "THR2_PWM", "5V_DRV2", "GND_DRV2", "J2", "D303", "D304", "F302",
              ("R307", "R308", "C303", "R309", "C304", "R310", "R311", "R312"), 2, "RIGHT")]
    for ch, yc, pwm, v5, gd, j, dv, dt, f, (rpd, rs1, c1, rs2, c2, rf, rg, ro), unit, side in chans:
        sh.title("MOTOR DRIVER %s  -  powered by the driver's 5V throttle supply, throttle signal out" % side, 5, yc - 9.5)
        y5 = yc - 5
        sh.hl(pwm, P(10, yc), 180, "input")
        a = sh.pl(rpd, 14, yc + 1.5)
        gnd_g(sh, 14, yc + 3)
        b = sh.pl(rs1, 18, yc, r=90)
        cA = sh.pl(c1, 22, yc + 1.5, fields="left")
        gnd_g(sh, 22, yc + 3)
        d = sh.pl(rs2, 25, yc, r=90)
        cB = sh.pl(c2, 29, yc + 1.5, fields="left")
        gnd_g(sh, 29, yc + 3)
        u = sh.pl("U4", 35, yc + 1, unit=unit)
        sh.pl("JP%d" % (6 + ch), 12, yc, fields="above")      # 0R: unsolder to free the ESP32 pin
        sh.w(a.p(1), b.p(1))
        sh.w(b.p(2), cA.p(1), d.p(1))
        sh.w(d.p(2), cB.p(1), u.p({1: 3, 2: 5}[unit]))
        minus = u.p({1: 2, 2: 6}[unit])
        out = u.p({1: 1, 2: 7}[unit])
        sh.w(minus, P(31, yc + 2), P(31, yc + 6))
        g = sh.pl(rg, 31, yc + 7.5)
        gnd_g(sh, 31, yc + 9)
        fb = sh.pl(rf, 35, yc + 6, r=90)
        sh.w(P(31, yc + 6), fb.p(1))
        sh.w(fb.p(2), P(40, yc + 6), P(40, yc + 1))
        o = sh.pl(ro, 43, yc + 1, r=90)
        sh.w(out, P(40, yc + 1), o.p(1))
        t = sh.pl(dt, 47, yc + 2.5, r=270)
        sh.w(t.p(2), P(47, yc + 5))
        sh.label(gd, P(47, yc + 5), 0)
        con = sh.pl(j, 54, yc, fields="right")
        sh.w(o.p(2), t.p(1), con.p(3))
        # 5V from the driver
        sh.w(con.p(1), P(51, yc - 1), P(51, y5), P(40, y5))
        sh.hl(v5, P(40, y5), 180, "output")
        tv = sh.pl(dv, 45, y5 + 1.5, r=270)
        sh.w(tv.p(2), P(45, yc - 1.5))
        sh.label(gd, P(45, yc - 1.5), 0)
        # driver ground
        sh.w(con.p(2), P(50, yc))
        if ch == 2:   # driver R lines are also reachable from the splitter matrix
            sh.hl(gd, P(50, yc), 180, "passive")
            sh.w(P(50, yc + 1), P(50, yc + 3))
            sh.hl("THR2_OUT", P(50, yc + 3), 0, "passive")
        else:
            sh.label(gd, P(50, yc), 180)
        fu = sh.pl(f, 59, yc + 1)
        sh.w(fu.p(1), P(59, yc - 1))
        sh.label(gd, P(59, yc - 1), 0)
        gnd_g(sh, 59, yc + 2)
        sh.T("ground-loop\nbreaker", 62.5, yc + 0.2)
    sh.title("OP-AMP SUPPLY", 5, 57)
    u = sh.pl("U4", 14, 64, unit=3, fields="right", ref_xy=(0.3, -0.5), val_xy=(0.3, 0.5))
    sh.w(u.p(8), P(13, 60), P(22, 60))
    sh.pwr("+5V", P(13, 60))
    c = sh.pl("C305", 22, 61.5)
    sh.w(P(22, 60), c.p(1))
    gnd_g(sh, 22, 63)
    gnd_g(sh, 13, 67)
    sh.title("HOW THE THROTTLE OUTPUT WORKS", 72, 5)
    sh.T("ESP32 LEDC PWM 20 kHz, 0..3.3 V\n"
         "-> 10k pull-down: output stays at 0 V while the ESP32 boots / resets\n"
         "-> 2nd-order RC 10k/100nF + 10k/100nF:\n"
         "     fc = 1/(2pi 10k 100n) = 159 Hz per stage\n"
         "     ripple at 20 kHz < 1 mV, step response ~5 ms\n"
         "-> LMV358 non-inverting, gain = 1 + 10k/20k = 1.5\n"
         "     0..3.3 V -> 0..4.5 V (rail-to-rail out, 5V supply)\n"
         "-> 220R + SMF6.0A: survives a short to GND or 5V,\n"
         "     ESD and harness transients on the throttle wire\n\n"
         "Goal 1 (on/off drivers): PAS cadence -> fixed\n"
         "  throttle voltage, brake -> 0 V instantly.\n"
         "Goal 2 (torque vectoring): joystick X/Y ->\n"
         "  left/right throttle difference.\n\n"
         "Each driver supplies its own 5V (diode-OR'ed on\n"
         "the Power sheet). The driver grounds meet board GND\n"
         "through a 1.1 A PTC each: a ground loop between the\n"
         "two controllers cannot use this board as a path.", 72, 7)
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
         "+5V_SENS: 1.1 A hold / 2.2 A trip PTC -> >= 500 mA for the accessories (PAS ~10-30 mA, hall throttles / brakes ~10 mA each).\n"
         "   A shorted accessory cable trips the PTC; the ESP32 keeps running and reports it (V5_SENSE / DRV_SENSE stay valid).\n"
         "ESP32-C6 draw: ~25-35 mA radio off, BLE ~10-20 mA avg, Wi-Fi TX 350 mA peak -> firmware enables Wi-Fi only when VBUS_SENSE sees USB.\n"
         "   Typical e-bike controller 5V throttle supply: 50-200 mA -> BLE on driver power is fine, Wi-Fi only on USB.\n"
         "Sense dividers 22k/10k: 5 V -> 1.56 V at the ADC (full scale 3.3 V <-> 10.6 V), 100 nF -> fc = 230 Hz.", 5, 53)
    sh.write(2)
    return sh


# ================================================================================== MCU
def mcu():
    sh = S("MCU", "mcu.kicad_sch", "A4", D.SHEETS[1][2])
    ux, uy = 58, 40
    u = sh.pl("U2", ux, uy, ref_xy=(-4, -10.6), val_xy=(0, 7.5))
    local = {"EN", "BOOT", "LED_STAT", "EXP_IO2", "U0TXD", "U0RXD"}
    pins = D.PARTS[[p["ref"] for p in D.PARTS].index("U2")]["pins"]
    for num, net in pins.items():
        if net in (None, "GND", "+3V3"):
            continue
        pt = u.p(num)
        left = pt[0] < ux * G
        end = (pt[0] - 3 * G, pt[1]) if left else (pt[0] + 3 * G, pt[1])
        sh.w(pt, end)
        if net in local:
            sh.label(net, end, 180 if left else 0)
        else:
            sh.hl(net, end, 180 if left else 0)
    sh.w(u.p(3), P(ux, 26), P(66, 26))
    sh.pwr("+3V3", P(ux, 26))
    for ref, x in (("C201", 62), ("C202", 66)):
        sh.pl(ref, x, 27.5)
        gnd_g(sh, x, 29)
    gnd_g(sh, ux, uy + 10)
    sh.title("ESP32-C6-MINI-1 (Wi-Fi 6 / BLE 5, native USB)", 5, 4.5)
    sh.T("PROGRAMMING: plug USB-C, Arduino IDE -> board \"ESP32C6 Dev Module\", \"USB CDC On Boot: Enabled\", Upload.\n"
         "  The C6 has a built-in USB Serial/JTAG on IO12 (D-) / IO13 (D+): no USB-UART chip, no driver to install.\n"
         "  If a sketch crashes the USB: hold BOOT, tap RESET, release BOOT -> ROM download mode, upload again.\n"
         "STRAPPING: IO9 (BOOT) and IO8 (I2C SCL) must be high at reset -> 10k / 4k7 pull-ups. IO15 (IMU INT1) is low\n"
         "  at reset = normal; it only selects the JTAG source.  EN: 10k x 1uF = 10 ms reset delay (Espressif >= 1uF).\n"
         "Antenna: module on the board edge, no copper / ground under the antenna area (see module datasheet).\n"
         "C201 22uF + C202 100nF right at the 3V3 pin: the Wi-Fi TX current comes from here first.", 5, 6.5)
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
    sh.title("UART0 / EXP (not fitted)", 55, 54.5)
    jj = sh.pl("J9", 66, 63, fields="right")
    sh.w(jj.p(1), P(62, 61))
    sh.pwr("+3V3", P(62, 61))
    for n, net in ((2, "U0TXD"), (3, "U0RXD"), (4, "EXP_IO2")):
        sh.w(jj.p(n), P(59, jj.p(n)[1] / G))
        sh.label(net, P(59, jj.p(n)[1] / G), 180)
    sh.w(jj.p(5), P(62, 65))
    gnd_g(sh, 62, 65)
    sh.title("MOUNTING", 75, 54.5)
    for i in range(4):
        sh.pl("H%d" % (i + 1), 77 + 5 * i, 59)
    sh.write(3)
    return sh


# ============================================================================== SENSORS
def sensors():
    sh = S("Sensors", "sensors.kicad_sch", "A4", D.SHEETS[4][2])
    sh.title("IMU  LSM6DS3TR-C  (I2C 0x6A, INT1 -> IO15)", 5, 12)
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
    sh.T("4k7: 400 kHz fast mode with ~50 pF bus.\nSCL = IO8 is a strapping pin: the pull-up\nkeeps it high at reset (normal SPI boot).", 52, 27)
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


# ============================================================================= SPLITTER
def splitter():
    sh = S("Splitter", "splitter.kicad_sch", "A3", D.SHEETS[5][2])
    sh.title("CABLE SPLITTER  -  10-wire main cable to any output, one 0603 jumper per connection (top side)", 5, 4.5)
    # main cable terminal + display terminal: labels
    j10 = sh.pl("J10", 8, 18, mirror=True, fields="left")
    for i, m in enumerate(D.SPLIT_MAIN):
        a = j10.p(i + 1)
        sh.w(a, (a[0] + 2 * G, a[1]))
        sh.label(m, (a[0] + 2 * G, a[1]), 0)
    sh.T("MAIN CABLE\n(controller side)", 3, 26)
    j11 = sh.pl("J11", 8, 40, mirror=True, fields="left")
    for i in range(6):
        a = j11.p(i + 1)
        sh.w(a, (a[0] + 2 * G, a[1]))
        sh.label("DISP%d" % (i + 1), (a[0] + 2 * G, a[1]), 0)
    sh.T("DISPLAY\n(or any 6-wire\naccessory)", 3, 45)
    # crossbar: main conductors = columns, outputs = rows
    X0, Y0 = 30, 14
    XS = [X0 + 5 * i for i in range(10)]
    YS = [Y0 + 4 * j for j in range(13)]
    for i, m in enumerate(D.SPLIT_MAIN):
        sh.label(m, P(XS[i], Y0 - 3), 90)
        sh.w(P(XS[i], Y0 - 3), P(XS[i], YS[-1] + 2))
    for j, (o, nm) in enumerate(D.SPLIT_OUT):
        y = YS[j]
        if o.startswith("DISP"):
            sh.label(o, P(X0 - 3, y), 180)
        else:
            sh.hl(o, P(X0 - 3, y), 180, "passive")
        sh.w(P(X0 - 3, y), P(XS[-1] + 4, y))
        for i in range(10):
            ref = "JP%d%02d" % (j + 1, i + 1)
            jp = sh.pl(ref, XS[i] + 2, y + 2, fields="above", hide_val=True)
            sh.w(jp.p(2), P(XS[i] + 4, y))
    sh.title("HOW TO USE", 86, 9)
    sh.T("Replaces a Bafang-style 1T4 cable splitter.  The main cable from the controller lands on J10 (any wire order),\n"
         "each output line is a row above.  Close ONE jumper per used output: JP<row><main pin>, e.g. JP1301 = D1 <- M1.\n"
         "Every position is a 0603 footprint with hand-solder pads (0.85 mm gap): bridge it with solder or fit a 0R.\n"
         "A main conductor may feed several outputs (close several jumpers in its column), never close two main\n"
         "conductors onto the same output.  As delivered, the 11 jumpers of the example below are fitted (0R),\n"
         "all others are open: unsolder / add 0R to match another harness.\n\n"
         "Outputs (rows):\n"
         "  D1..D6         J11 display terminal (pure pass-through, nothing else on these nets)\n"
         "  5V R / GND R   driver R supply input (J2 pins 1-2): the main cable can power the board\n"
         "  THR R          driver R throttle output (J2 pin 3): the board drives the controller's throttle wire\n"
         "  BRK L / BRK R  brake inputs (J6 / J7 SW pin): lever on J6/J7 brakes the controller AND is seen by the ESP32\n"
         "  AN1 / AN2      analog inputs (J4 / J5 SIG pin): read a main-cable signal, or pass a throttle through\n\n"
         "!! The main cable carries battery voltage (up to 60 V on the display power wire).  A jumper from a battery\n"
         "!! wire to 5V R, THR R, BRK or AN destroys the 5 V / 3.3 V parts.  Check each wire with a meter first.\n"
         "Each matrix line is rated 1 A (0.8 mm inner-layer track): lamp / display power only, never motor current.", 86, 11)
    sh.title("FITTED AT THE FACTORY: BAFANG 1T4 MAIN CABLE, wired to J10 in pin order", 86, 41)
    sh.T("M1 RD power   M2 BL key   M3 BK GND   M4 GR display   M5 YL display\n"
         "M6 BR lamp    M7 PL +5V   M8 GY throttle   M9 WH brake   M10 OR reverse\n\n"
         "Display 6-pin (RD BL BK GR YL WH):  JP1301 JP1202 JP1103 JP1004 JP905 JP809\n"
         "Board power from the controller:     JP707 (5V R <- PL +5V)   JP603 (GND R <- BK GND)\n"
         "Board drives the throttle wire:      JP508 (THR R -> GY throttle)\n"
         "Brake levers on J6 / J7 (SW - GND):  JP309 JP409 (both -> WH brake, like the 2 e-brake plugs)\n"
         "Handlebar throttle on J4 (5V GND SIG) is read by the ESP32 only: leave row AN1 open.\n"
         "M6 lamp and M10 reverse are not used by this board: leave them open (or bridge to a D row for an accessory).", 86, 43)
    sh.write(7)
    return sh


# ================================================================================= ROOT
def root():
    sh = S("Root", D.PROJECT + ".kicad_sch", "A3", "Overview, design notes and pin map")
    items = []
    names = {n: (f, desc) for n, f, desc in D.SHEETS}
    mcu_l = [("USB_DN", 2), ("USB_DP", 3), ("V5_SENSE", 5), ("DRV1_SENSE", 6), ("DRV2_SENSE", 7), ("VBUS_SENSE", 8)]
    mcu_r = [("PAS_A", 2), ("PAS_B", 3), ("BRK_L", 4), ("BRK_R", 5), ("AN1", 6), ("AN2", 7),
             ("THR1_PWM", 12), ("THR2_PWM", 13), ("I2C_SCL", 20), ("I2C_SDA", 21), ("IMU_INT", 22)]

    def box(name, x, y, w, h, pins, page):
        blk, pts = sheet_symbol(name, names[name][0], x * G, y * G, w * G, h * G,
                                [(n, s, sh_, yo * G) for n, s, sh_, yo in pins], page)
        items.append(blk)
        return {n: pt for n, s, pt in pts}

    pm = box("MCU", 60, 20, 22, 25,
             [(n, "L", "bidirectional", o) for n, o in mcu_l] + [(n, "R", "bidirectional", o) for n, o in mcu_r], 3)
    pp = box("Power", 20, 20, 20, 12,
             [(n, "R", "bidirectional", o) for n, o in mcu_l] + [("5V_DRV1", "L", "bidirectional", 2),
                                                                 ("5V_DRV2", "L", "bidirectional", 3)], 2)
    split_in = [("AN1_IN", 2), ("AN2_IN", 3), ("BRK_L_IN", 4), ("BRK_R_IN", 5)]
    pi = box("Inputs", 102, 20, 22, 8, [(n, "L", "output", o) for n, o in mcu_r[:6]] +
             [(n, "R", "passive", o) for n, o in split_in], 5)
    pd = box("Drivers", 102, 30, 22, 6, [("THR1_PWM", "L", "input", 2), ("THR2_PWM", "L", "input", 3),
                                        ("5V_DRV1", "R", "output", 2), ("5V_DRV2", "R", "output", 3),
                                        ("GND_DRV2", "R", "passive", 4), ("THR2_OUT", "R", "passive", 5)], 4)
    px = box("Splitter", 134, 20, 22, 17, [(n, "L", "passive", o) for n, o in split_in] +
             [("5V_DRV2", "L", "passive", 13), ("GND_DRV2", "L", "passive", 14), ("THR2_OUT", "L", "passive", 15)], 7)
    ps = box("Sensors", 102, 38, 22, 7, [("I2C_SCL", "L", "bidirectional", 2), ("I2C_SDA", "L", "bidirectional", 3),
                                        ("IMU_INT", "L", "output", 4)], 6)
    for n, _ in mcu_l:
        sh.w(pp[n], pm[n])
    for n, _ in mcu_r:
        dst = pi.get(n) or pd.get(n) or ps.get(n)
        sh.w(pm[n], dst)
    sh.w(pp["5V_DRV1"], P(18, 22), P(18, 16), P(127, 16), P(127, 32), pd["5V_DRV1"])
    sh.w(pp["5V_DRV2"], P(16, 23), P(16, 15), P(128, 15), P(128, 33), pd["5V_DRV2"])
    sh.T("5V from motor driver L / R (throttle supply) -> diode-OR on the Power sheet", 40, 13.6)
    for n, _ in split_in:
        sh.w(pi[n], px[n])
    sh.w(P(128, 33), px["5V_DRV2"])
    sh.w(pd["GND_DRV2"], px["GND_DRV2"])
    sh.w(pd["THR2_OUT"], px["THR2_OUT"])
    for n in list(pm.values()) + list(pp.values()) + list(pi.values()) + list(pd.values()) + list(ps.values()) + list(px.values()):
        if n not in sh.conn:
            sh.conn.append(n)
    for name, x, y in (("Power", 20, 33.5), ("MCU", 60, 46.5), ("Inputs", 126, 22), ("Drivers", 126, 32),
                       ("Sensors", 126, 40)):
        pass
    sh.title("pas2throttle v0.1  -  PAS / joystick to e-bike throttle adapter, ESP32-C6", 10, 6)
    notes = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "root_notes.txt"), encoding="utf-8").read().strip()
    sh.T(notes, 10, 52)
    sh.write(1, items)
    return sh


if __name__ == "__main__":
    for f in (power, mcu, drivers, inputs, sensors, splitter, root):
        s = f()
        missing = [k for k, p in draw.PART.items() if p["sheet"] == s.name and k not in s.placed_refs
                   and not p.get("virtual")]
        missing += [k for k, p in draw.PART.items() if p["sheet"] == s.name and p.get("virtual")
                    and k not in s.placed_refs]
        if missing:
            print("  NOT PLACED on", s.name, missing)
    print("done")
