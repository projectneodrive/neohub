"""Board outline + component placement (board coordinates in mm, origin top-left, y down).

Board 152 x 54 mm (splitter variant; the plain board is 110 x 54) for an IP65 box with >= 170 x 90 mm inside:
  top edge    (y=0)  : handlebar side glands  -> J4 THROTTLE_A, J5 THROTTLE_B, J6 BRAKE_L, J7 BRAKE_R
  bottom edge (y=54) : frame / motor side      -> J1 DRV_L, J3 PAS, J2 DRV_R (+ breather vent in the wall)
  left end           : ESP32-C6 module, antenna on the board edge (short wall, no gland)
  centre             : vertical USB-C
  right of the USB   : IMU, barometer, magnetometer (away from the supply-current paths)
  right end          : cable splitter: J11 DISPLAY (top edge), J10 MAIN cable (right wall), solder-jumper matrix
                       on the bottom side between them
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

W, H = 152.0, 54.0
OX, OY = 50.0, 40.0          # board origin on the KiCad page
CORNER_R = 3.0
HOLES = [(4, 4), (W - 4, 4), (4, 50), (W - 4, 50)]
GLAND_TOP = {"J4": 22, "J5": 46, "J6": 70, "J7": 94}        # gland centre x = terminal centre x
GLAND_BOTTOM = {"J1": 34, "J3": 57.75, "J2": 82}
GLAND_TOP["J11"] = 132.0                                     # display cable
GLAND_RIGHT = {"J10": 27.25}                                 # main cable, right wall: gland centre y

P = {}   # ref -> (x, y, rot)


def put(ref, x, y, rot=0):
    P[ref] = (x, y, rot)


# ---------------------------------------------------------------- connectors
for ref, cx in GLAND_TOP.items():            # rot 180: wire entry towards the top wall, pin 1 on the right
    put(ref, cx + 3.5, 5.5, 180)
put("J1", 30.5, 48.5, 0)                     # wire entry towards the bottom wall
put("J3", 52.5, 48.5, 0)
put("J2", 78.5, 48.5, 0)
put("J11", 140.75, 5.5, 180)                 # 6 pins 140.75 .. 123.25, pin 1 on the right
put("J10", W - 5.5, 43.0, 90)                # 10 pins, pin 1 at the bottom (y 43) .. pin 10 at y 11.5, entry -> right wall
put("J8", 55.25, 24.0, 0)                    # vertical USB-C (pads land on the 0.5 mm grid)
put("J9", 20.0, 41.0, 0)                     # UART / EXP header (not fitted)
for i, (x, y) in enumerate(HOLES):
    put("H%d" % (i + 1), x, y, 0)

# ---------------------------------------------------------------- MCU
put("U2", 8.75, 27.0, 90)                    # antenna (footprint -y) -> board left edge
put("SW1", 4.0, 11.5, 0)
put("SW2", 12.0, 11.5, 0)
put("R201", 3.0, 16.5, 0)
put("C203", 6.5, 16.5, 0)
put("R202", 12.0, 16.5, 0)
put("C201", 6.0, 37.0, 0)
put("C202", 9.5, 37.0, 0)
put("D201", 13.5, 37.0, 0)
put("R203", 17.0, 37.0, 0)
put("D202", 20.5, 37.0, 0)
put("R204", 24.0, 37.0, 0)

# ---------------------------------------------------------------- supply monitors (2:1 dividers)
for col, refs in enumerate((("R103", "R104", "C109"), ("R105", "R106", "C110"),
                            ("R107", "R108", "C111"), ("R109", "R110", "C112"))):
    for row, ref in enumerate(refs):
        put(ref, 3.0 + 4.0 * col, 40.0 + 2.0 * row, 0)


# ---------------------------------------------------------------- top input cells (TVS | resistor stack | clamp)
def top_cell(cx, tvs, clamp, stack):
    put(tvs, cx - 4, 12.5, 90)
    put(clamp, cx + 4, 13.0, 90)
    for k, ref in enumerate(stack):
        put(ref, cx, 11.5 + 2.0 * k, 0)


top_cell(22, "D409", "D410", ["R413", "R414", "C405"])                 # AN1  / J4
top_cell(46, "D411", "D412", ["R415", "R416", "C406"])                 # AN2  / J5
top_cell(70, "D405", "D406", ["R407", "R408", "R409", "C403"])         # BRK_L / J6
top_cell(94, "D407", "D408", ["R410", "R411", "R412", "C404"])         # BRK_R / J7

# ---------------------------------------------------------------- PAS cells above J3
for tvs, x0, stack, clamp in (("D401", 50.0, ("R401", "R402", "R403", "C401"), "D402"),
                              ("D403", 60.5, ("R404", "R405", "R406", "C402"), "D404")):
    put(tvs, x0, 41.5, 90)
    for k, ref in enumerate(stack):
        put(ref, x0 + 3.5, 43.0 - 2.0 * k, 0)
    put(clamp, x0 + 7.0, 40.5, 90)

# ---------------------------------------------------------------- driver connectors: TVS 5V, TVS throttle, GND PTC, 220R
for cx, d5, dt, f, ro in ((34, "D301", "D302", "F301", "R306"), (82, "D303", "D304", "F302", "R312")):
    put(d5, cx - 3.5, 41.5, 90)
    put(dt, cx, 41.5, 90)
    put(f, cx + 3.5, 41.5, 90)
    put(ro, cx, 37.5, 0)

# ---------------------------------------------------------------- power
put("D101", 24.5, 21.0, 0)
put("D102", 24.5, 25.0, 0)
put("D103", 24.5, 29.0, 0)
put("C102", 32.0, 21.0, 0)
put("C103", 32.0, 24.0, 0)
put("C104", 32.0, 26.5, 0)
put("C105", 32.0, 28.5, 0)
put("U1", 38.5, 21.5, 0)
put("C106", 38.5, 25.0, 0)
put("C107", 38.5, 28.0, 0)
put("F101", 44.5, 21.0, 0)
put("C108", 44.5, 24.0, 0)
put("D104", 44.5, 27.0, 0)
put("R101", 54.5, 19.0, 90)                  # pad 1 (CC1) towards the USB-C
put("R102", 56.5, 29.0, 270)                 # pad 1 (CC2) towards the USB-C
put("U3", 53.0, 31.0, 0)
put("C101", 49.0, 31.0, 0)

# ---------------------------------------------------------------- throttle filters + op-amp
put("U4", 70.0, 26.0, 0)
for k, ref in enumerate(["R301", "R302", "C301", "R303", "C302", "R304", "R305"]):
    put(ref, 62.5, 18.0 + 2.0 * k, 0)
for k, ref in enumerate(["R307", "R308", "C303", "R309", "C304", "R310", "R311"]):
    put(ref, 77.5, 18.0 + 2.0 * k, 0)
put("C305", 70.0, 31.0, 0)

# ---------------------------------------------------------------- sensors
put("U5", 96.0, 24.0, 0)
put("C501", 99.5, 23.0, 0)
put("C502", 99.5, 25.0, 0)
put("U6", 96.0, 31.0, 0)
put("C503", 99.5, 30.0, 0)
put("C504", 99.5, 32.0, 0)
put("U7", 106.0, 27.0, 0)
put("C505", 106.0, 30.5, 0)
put("C506", 106.0, 32.5, 0)
put("R501", 96.0, 36.0, 0)
put("R502", 96.0, 38.0, 0)

# ---------------------------------------------------------------- splitter jumper matrix (bottom side)
# main line M_k: In1 (X) at the J10 pin height; output line j: In2 (Y) at x = MX0 + 2 j.  Cell (j, k):
#   via on M_k at (xo + 1, ym), jumper pads at (xo + 1, ym + 1.2) [pin 1, M] / (xo + 1, ym + 2.5) [pin 2, output],
#   via on the output line at (xo, ym + 2.5).  B.Cu stubs: M via -> pad 1 (down), pad 2 -> output via (left).
MX0, MPITCH = 116.0, 2.0
M_Y = [P["J10"][1] - 3.5 * k for k in range(10)]           # M1 .. M10
O_X = [MX0 + MPITCH * j for j in range(len(D.SPLIT_OUT))]
BOTTOM = set()
MATRIX_STUBS, MATRIX_VIAS = [], []          # (net, width, pts) on B.Cu ; (net, x, y)
for j, (onet, _) in enumerate(D.SPLIT_OUT):
    xo = O_X[j]
    for k, m in enumerate(D.SPLIT_MAIN):
        ym = M_Y[k]
        ref = "JP%d%02d" % (j + 1, k + 1)
        put(ref, xo + 1.0, ym + 1.85, 180)       # flipped to B.Cu: 180 puts pad 1 on top
        BOTTOM.add(ref)
        MATRIX_VIAS += [(m, xo + 1.0, ym), (onet, xo, ym + 2.5)]
        MATRIX_STUBS += [(m, 0.5, [(xo + 1.0, ym), (xo + 1.0, ym + 1.2)]),
                         (onet, 0.5, [(xo + 1.0, ym + 2.5), (xo, ym + 2.5)])]

# nets that carry supply current: 0.8 mm (up to ~1 A) and 0.5 mm (<= 0.5 A) tracks on the 0.5 oz inner layers
POWER_NETS = ("+5V", "5V_DRV1", "5V_DRV2", "GND_DRV1", "GND_DRV2") + tuple(D.SPLIT_MAIN) + \
    tuple("DISP%d" % i for i in range(1, 7))
MEDIUM_NETS = ("+3V3", "VBUS", "+5V_SENS")
# no supply-current track within this radius of the magnetometer (+3V3 branch to the sensors is allowed)
MAG_KEEPOUT = (106.0, 27.0, 8.0, ("+5V", "VBUS", "+5V_SENS") + POWER_NETS[1:])

# silkscreen: terminal pin names, in pin order
TERM_LABELS = {
    "J1": ("DRIVER L", ("5V", "GND", "THR")),
    "J2": ("DRIVER R", ("5V", "GND", "THR")),
    "J3": ("PAS", ("5V", "GND", "A", "B")),
    "J4": ("THROTTLE A", ("5V", "GND", "SIG")),
    "J5": ("THROTTLE B", ("5V", "GND", "SIG")),
    "J6": ("BRAKE L", ("5V", "GND", "SW")),
    "J7": ("BRAKE R", ("5V", "GND", "SW")),
    "J11": ("DISPLAY", ("D1", "D2", "D3", "D4", "D5", "D6")),
}

# hand-made fanout of the vertical USB-C (0.5 mm pitch: the generic fanout cannot fit 0.6 mm vias there)
# F.Cu polylines relative to the J8 centre; the router takes over at the vias
USB_STUBS = [
    ("VBUS", 0.3, [(-1.25, -0.865), (-1.25, 0.865)]),              # A4 - B9
    ("VBUS", 0.3, [(1.25, -0.865), (1.25, 0.865)]),                # A9 - B4
    ("GND", 0.3, [(-2.75, -0.865), (-2.75, 0.865)]),               # A1 - B12
    ("GND", 0.3, [(2.75, -0.865), (2.75, 0.865)]),                 # A12 - B1
    ("USB_DP", 0.2, [(-0.25, -0.865), (-0.25, 0.0), (0.25, 0.0), (0.25, 0.865)]),   # A6 - B6 in the row gap
    ("USB_DN", 0.2, [(0.25, -0.865), (0.25, -2.0)]),               # A7 -> via top
    ("USB_DN", 0.2, [(-0.25, 0.865), (-0.25, 1.9), (-0.75, 1.9), (-0.75, 2.5)]),   # B7 -> via bottom-left
    ("USB_DP", 0.2, [(0.25, 0.865), (0.25, 2.5)]),                 # B6 -> via bottom
    ("CC1", 0.2, [(-0.75, -0.865), (-0.75, -4.175)]),              # A5 -> R101 pad 1
    ("CC2", 0.2, [(0.75, 0.865), (0.75, 1.8), (1.25, 1.8), (1.25, 4.175)]),       # B5 -> R102 pad 1
]
USB_VIAS = [("VBUS", -1.25, 0.0), ("VBUS", 1.25, 0.0), ("GND", -2.75, 0.0), ("GND", 2.75, 0.0),
            ("USB_DN", 0.25, -2.0), ("USB_DN", -0.75, 2.5), ("USB_DP", 0.25, 2.5)]
