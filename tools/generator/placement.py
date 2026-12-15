"""Board outline + component placement (board coordinates in mm, origin top-left, y down).

Board 70 x 75 mm, compact splitter version, every part on the top side:
  top edge    (y=0)  : J4 THROTTLE_A, J5 THROTTLE_B, J6 BRAKE_L, J7 BRAKE_R (butted), their input cells below
  bottom edge (y=75) : J1 DRV_L, J3 PAS, J2 DRV_R (butted)
  right edge  (x=70) : J11 DISPLAY (top), J10 MAIN cable (bottom)
  left               : ESP32-C6 (antenna on the left edge), USB-C right in front of it, sensors below it
  right half         : 13 x 10 jumper matrix (0603 hand-solder pads), rows = main cable lines M1..M10 at the
                       J10 pin height, columns = output lines
Connectors, MCU, USB and matrix are placed by hand; the other parts get a target point and are packed by a
small greedy legaliser (nearest free spot on a 0.5 mm grid, courtyards kept MARGIN apart).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

W, H = 70.0, 75.0
OX, OY = 50.0, 40.0          # board origin on the KiCad page
CORNER_R = 3.0
HOLES = [(4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)]
MARGIN = 0.35                # min. gap between courtyards of legalised parts

P = {}   # ref -> (x, y, rot)


def put(ref, x, y, rot=0):
    P[ref] = (x, y, rot)


# ---------------------------------------------------------------- courtyard extents at rot 0 (x0, x1, y0, y1)
CY = {
    "BMP581": (-2.10, 2.10, -2.10, 2.10), "C_0603_1608Metric": (-1.52, 1.52, -0.78, 0.78),
    "C_0805_2012Metric": (-1.75, 1.75, -1.02, 1.02), "C_1206_3216Metric": (-2.35, 2.35, -1.20, 1.20),
    "D_SMA": (-3.54, 3.54, -1.79, 1.79), "D_SMF": (-2.40, 2.40, -1.20, 1.20), "D_SOD-123": (-2.40, 2.40, -1.20, 1.20),
    "ESP32-C6-MINI-1": (-6.84, 6.84, -8.54, 8.54), "Fuse_1206_3216Metric": (-2.33, 2.33, -1.18, 1.18),
    "LED_0603_1608Metric": (-1.52, 1.52, -0.78, 0.78), "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y": (-1.79, 1.79, -1.54, 1.54),
    "MountingHole_3.2mm_M3": (-3.49, 3.49, -3.50, 3.50), "PinHeader_1x05_P2.54mm_Vertical": (-1.81, 1.81, -1.81, 11.97),
    "R_0603_1608Metric": (-1.52, 1.52, -0.78, 0.78), "SOIC-8_3.9x4.9mm_P1.27mm": (-3.75, 3.75, -2.75, 2.75),
    "SOT-23-5": (-2.10, 2.10, -1.75, 1.75), "SOT-23-6": (-2.10, 2.10, -1.75, 1.75),
    "SW_Push_1P1T_XKB_TS-1187A": (-3.79, 3.79, -2.85, 2.85),
    "R_0603_1608Metric_Pad0.98x0.95mm_HandSolder": (-1.65, 1.65, -0.73, 0.73),
    "SolderJumper_0603_HandSolder_Open": (-1.65, 1.65, -0.73, 0.73),
    "TerminalBlock_Phoenix_PT-1,5-10-3.5-H_1x10_P3.50mm_Horizontal": (-2.29, 33.80, -3.65, 5.04),
    "TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal": (-2.29, 9.29, -3.65, 5.04),
    "TerminalBlock_Phoenix_PT-1,5-4-3.5-H_1x04_P3.50mm_Horizontal": (-2.29, 12.79, -3.65, 5.04),
    "TerminalBlock_Phoenix_PT-1,5-6-3.5-H_1x06_P3.50mm_Horizontal": (-2.29, 19.80, -3.65, 5.04),
    "USB_C_Receptacle_HRO_TYPE-C-31-D-06_Vertical": (-4.79, 4.79, -3.04, 3.04),
    "WLP-4_0.83x0.83mm_P0.4mm": (-1.47, 1.47, -1.47, 1.47),
}
FPN = {p["ref"]: p["fp"].split(":")[1] for p in D.PARTS if p["fp"]}


def extent(ref, x, y, rot):
    """courtyard bbox on the board.  KiCad rotation is CCW on screen (y down): rot 90 maps (lx, ly) -> (ly, -lx)."""
    x0, x1, y0, y1 = CY[FPN[ref]]
    pts = []
    for lx, ly in ((x0, y0), (x1, y1)):
        sx, sy = {0: (lx, ly), 90: (ly, -lx), 180: (-lx, -ly), 270: (-ly, lx)}[rot % 360]
        pts.append((x + sx, y + sy))
    return (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts))


# ---------------------------------------------------------------- connectors (butted, 0.4 mm between courtyards)
for ref, x0 in (("J4", 22.25), ("J5", 34.25), ("J6", 46.25), ("J7", 58.25)):
    put(ref, x0, 5.5, 180)                   # wire entry towards the top wall, pin 1 on the right
for ref, x0 in (("J1", 9.75), ("J3", 22.0), ("J2", 37.25)):
    put(ref, x0, H - 5.5, 0)                 # wire entry towards the bottom wall
put("J11", W - 5.5, 28.0, 90)                # display: pins y 28 (pin 1) .. 10.5, entry -> right wall
put("J10", W - 5.5, 65.0, 90)                # main cable: pins y 65 (pin 1) .. 33.5
for i, (x, y) in enumerate(HOLES):
    put("H%d" % (i + 1), x, y, 0)

# ---------------------------------------------------------------- MCU + USB (hand placed)
put("U2", 8.75, 28.5, 90)                    # antenna (footprint -y) -> board left edge
put("J8", 23.75, 25.5, 0)                    # vertical USB-C right in front of the module (pads on the 0.5 grid)
put("R101", 23.0, 20.5, 90)                  # pad 1 (CC1) towards the USB-C
put("R102", 25.0, 30.5, 270)                 # pad 1 (CC2) towards the USB-C
put("U3", 21.5, 32.5, 0)


# ---------------------------------------------------------------- top input cells (TVS | resistor stack | clamp)
def top_cell(cx, tvs, clamp, stack):
    put(tvs, cx - 4, 12.5, 90)
    put(clamp, cx + 4, 13.0, 90)
    for k, ref in enumerate(stack):
        put(ref, cx, 11.5 + 2.0 * k, 0)


top_cell(18.75, "D409", "D410", ["R413", "R414", "C405"])                 # AN1  / J4
top_cell(30.75, "D411", "D412", ["R415", "R416", "C406"])                 # AN2  / J5
top_cell(42.75, "D405", "D406", ["R407", "R408", "R409", "C403"])         # BRK_L / J6
top_cell(54.75, "D407", "D408", ["R410", "R411", "R412", "C404"])         # BRK_R / J7

# ---------------------------------------------------------------- splitter jumper matrix (top side)
# main line M_k: In1 (X) at the J10 pin height; output line j: In2 (Y) at x = MX0 + 2 j.  Cell (j, k), above M_k:
#   via on M_k at (xo + 1, ym); 0603 pads at (xo + 1, ym - 0.7375) [pin 1, M] / (xo + 1, ym - 2.5625) [pin 2, out];
#   via on the output line at (xo, ym - 2.5).  F.Cu stubs: M via -> pad 1 (up), pad 2 -> output via (left).
MX0, MPITCH = 34.5, 2.0
M_Y = [P["J10"][1] - 3.5 * k for k in range(10)]           # M1 (bottom) .. M10 (top) = J10 pins
O_X = [MX0 + MPITCH * j for j in range(len(D.SPLIT_OUT))]
BOTTOM = set()
MATRIX_STUBS, MATRIX_VIAS = [], []          # (net, width, pts) on F.Cu ; (net, x, y)
for j, (onet, _) in enumerate(D.SPLIT_OUT):
    xo = O_X[j]
    for k, m in enumerate(D.SPLIT_MAIN):
        ym = M_Y[k]
        put("JP%d%02d" % (j + 1, k + 1), xo + 1.0, ym - 1.65, 90)       # rot 90: pad 1 below (towards M_k)
        MATRIX_VIAS += [(m, xo + 1.0, ym), (onet, xo, ym - 2.5)]
        MATRIX_STUBS += [(m, 0.5, [(xo + 1.0, ym), (xo + 1.0, ym - 0.7375)]),
                         (onet, 0.5, [(xo + 1.0, ym - 2.5), (xo, ym - 2.5)])]
M_LABEL_X = 34.15                             # right edge of the M1..M10 row labels (F.SilkS)
O_LABEL_Y = 29.25                             # centre of the column labels (F.SilkS, 2-character codes)
RESERVED = [(32.3, 34.4, M_Y[-1] - 3.6, M_Y[0] + 0.8),      # row labels
            (MX0 - 0.3, MX0 + 26.2, O_LABEL_Y - 0.8, O_LABEL_Y + 0.8)]   # column labels

# ---------------------------------------------------------------- legalised parts: (ref, target x, target y, rot)
SOFT = [
    # MCU support, left top corner + under the module
    ("SW1", 4.5, 11.0, 0), ("SW2", 4.5, 17.3, 0), ("R201", 10.5, 9.5, 0), ("C203", 10.5, 11.5, 0),
    ("R202", 10.5, 15.5, 0), ("C201", 3.5, 37.5, 0), ("C202", 7.5, 37.5, 0),
    # sensors close to the MCU
    ("U6", 14.0, 39.5, 0), ("C503", 14.0, 43.0, 0), ("C504", 17.5, 43.0, 0),
    ("U5", 3.5, 41.5, 0), ("C501", 3.5, 44.5, 0), ("C502", 7.0, 44.5, 0),
    ("U7", 9.0, 41.5, 0), ("C505", 10.5, 44.5, 0), ("C506", 10.5, 46.5, 0),
    ("R501", 17.5, 45.0, 0), ("R502", 17.5, 47.0, 0),
    # 0R jumpers on the MCU I/O lines
] + [("JP%d" % i, 29.5, 29.0 + i * 1.8, 0) for i in range(1, 9)] + [
    # power: diode-OR, bulk caps, LDO, sensor 5V fuse (strip above the matrix + right of the USB)
    ("D101", 32.5, 20.5, 0), ("D102", 40.5, 20.5, 0), ("D103", 48.5, 20.5, 0), ("C102", 55.5, 20.5, 0),
    ("C103", 55.5, 23.5, 0), ("C104", 51.0, 23.5, 0), ("C105", 47.0, 23.5, 0),
    ("U1", 31.0, 24.0, 0), ("C106", 31.0, 27.5, 0), ("C107", 36.0, 23.5, 0), ("F101", 41.5, 23.5, 0),
    ("C108", 31.0, 29.5, 0), ("D104", 31.0, 32.0, 0), ("C101", 28.0, 32.5, 0),
    # LEDs + expansion header (not fitted) on the left edge
    ("D201", 2.5, 48.5, 0), ("R203", 6.0, 48.5, 0), ("D202", 2.5, 50.5, 0), ("R204", 6.0, 50.5, 0),
    ("J9", 2.5, 53.0, 0),
    # op-amp + throttle filters
    ("U4", 22.5, 49.0, 0), ("C305", 22.5, 53.0, 0),
] + [(r, 16.5, 47.0 + 1.9 * k, 0) for k, r in enumerate(["R301", "R302", "C301", "R303", "C302", "R304", "R305"])] \
  + [(r, 28.5, 47.0 + 1.9 * k, 0) for k, r in enumerate(["R307", "R308", "C303", "R309", "C304", "R310", "R311"])] + [
    # driver L protection above J1, driver R protection right of J2 (under the matrix)
    ("D301", 9.75, 61.0, 90), ("D302", 13.0, 61.0, 90), ("F301", 16.5, 61.0, 90), ("R306", 13.0, 57.0, 0),
    ("D303", 50.5, 69.0, 90), ("D304", 53.5, 69.0, 90), ("F302", 56.5, 69.0, 90), ("R312", 59.5, 69.0, 90),
    # PAS cells above J3
    ("D401", 21.0, 61.0, 90), ("D403", 24.0, 61.0, 90), ("D402", 27.0, 61.0, 90), ("D404", 30.0, 61.0, 90),
    ("R401", 22.0, 57.5, 0), ("R402", 26.0, 57.5, 0), ("R403", 22.0, 55.5, 0), ("C401", 26.0, 55.5, 0),
    ("R404", 30.0, 57.5, 0), ("R405", 30.0, 55.5, 0), ("R406", 22.0, 59.0, 0), ("C402", 26.0, 59.0, 0),
    # supply monitors
] + [(r, 6.0 + 3.4 * (k % 3), 58.0 + 1.9 * (k // 3), 0) for k, r in
     enumerate(["R103", "R104", "C109", "R105", "R106", "C110", "R107", "R108", "C111", "R109", "R110", "C112"])]


def _legalise():
    boxes = [extent(ref, x, y, rot) for ref, (x, y, rot) in P.items() if ref in FPN] + list(RESERVED)
    offs = sorted(((dx * 0.5, dy * 0.5) for dx in range(-60, 61) for dy in range(-60, 61)),
                  key=lambda d: (d[0] ** 2 + d[1] ** 2, d[1], d[0]))
    for ref, tx, ty, rot in SOFT:
        tx, ty = round(tx * 2) / 2, round(ty * 2) / 2
        bx = np.array(boxes)
        m = MARGIN
        for dx, dy in offs:
            x, y = tx + dx, ty + dy
            x0, x1, y0, y1 = extent(ref, x, y, rot)
            if x0 < 0.4 or y0 < 0.4 or x1 > W - 0.4 or y1 > H - 0.4:
                continue
            if any((hx - min(max(hx, x0), x1)) ** 2 + (hy - min(max(hy, y0), y1)) ** 2 < 3.6 ** 2 for hx, hy in HOLES):
                continue
            hit = (bx[:, 0] < x1 + m) & (bx[:, 1] > x0 - m) & (bx[:, 2] < y1 + m) & (bx[:, 3] > y0 - m)
            if not hit.any():
                put(ref, x, y, rot)
                boxes.append((x0, x1, y0, y1))
                break
        else:
            if os.environ.get("PLACE_DEBUG"):
                print("cannot place", ref)
                continue
            raise RuntimeError("cannot place " + ref)


_legalise()
_missing = [r for r in FPN if r not in P and not os.environ.get("PLACE_DEBUG")]
assert not _missing, _missing

# nets that carry supply current: 0.8 mm (up to ~1 A) and 0.5 mm (<= 0.5 A) tracks on the 0.5 oz inner layers
POWER_NETS = ("+5V", "5V_DRV1", "5V_DRV2", "GND_DRV1", "GND_DRV2") + tuple(D.SPLIT_MAIN) + \
    tuple("DISP%d" % i for i in range(1, 7))
MEDIUM_NETS = ("+3V3", "VBUS", "+5V_SENS")
# no supply-current track within this radius of the magnetometer (+3V3 branch to the sensors is allowed)
MAG_KEEPOUT = (P["U7"][0], P["U7"][1], 3.5, ("+5V", "VBUS", "+5V_SENS") + POWER_NETS[1:])

# silkscreen (bottom side, next to the pins): terminal names and pin names in pin order
TERM_LABELS = {
    "J1": ("DRIVER L", ("5V", "GND", "THR")),
    "J2": ("DRIVER R", ("5V", "GND", "THR")),
    "J3": ("PAS", ("5V", "GND", "A", "B")),
    "J4": ("THROTTLE A", ("5V", "GND", "SIG")),
    "J5": ("THROTTLE B", ("5V", "GND", "SIG")),
    "J6": ("BRAKE L", ("5V", "GND", "SW")),
    "J7": ("BRAKE R", ("5V", "GND", "SW")),
    "J11": ("DISPLAY", ("D1", "D2", "D3", "D4", "D5", "D6")),
    "J10": ("MAIN CABLE", tuple(D.SPLIT_MAIN)),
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
