"""Board outline + component placement (board coordinates in mm, origin top-left, y down).

Board 70 x 80 mm, dual-driver version, every part on the top side:
  top edge    (y=0)  : J4 THROTTLE_A, J5 THROTTLE_B, J6 BRAKE_L, J7 BRAKE_R (butted), their input cells below
  bottom edge (y=80) : J1 DRIVER L (10 wires), J3 PAS
  left edge          : J12 CAN (below the antenna)
  right edge  (x=70) : J11 DISPLAY (top), J2 DRIVER R (10 wires, bottom)
  left               : ESP32-S3-MINI-1 (antenna on the left edge), USB-C right in front of it, sensors below it
  every driver / display pin has its cell (TVS, level shifter, brake or sense parts) in line with the pin.
Connectors, MCU and USB are placed by hand; the other parts get a target point and are packed by a small greedy
legaliser (nearest free spot on a 0.5 mm grid, courtyards kept MARGIN apart).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

W, H = 70.0, 80.0
DY = H - 75.0               # bottom-edge connectors and their cells follow the bottom edge (board grown 5 mm for CAN)
OX, OY = 50.0, 40.0          # board origin on the KiCad page
CORNER_R = 3.0
CAN_Y = float(os.environ.get("CAN_Y", 56.0 + DY))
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
    "ESP32-S3-MINI-1": (-8.0, 8.0, -13.1, 8.0), "SOT-23": (-1.93, 1.93, -1.70, 1.70),
    "Fuse_1206_3216Metric": (-2.33, 2.33, -1.18, 1.18),
    "LED_0603_1608Metric": (-1.52, 1.52, -0.78, 0.78), "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y": (-1.79, 1.79, -1.54, 1.54),
    "MountingHole_3.2mm_M3": (-3.49, 3.49, -3.50, 3.50), "PinHeader_1x05_P2.54mm_Vertical": (-1.81, 1.81, -1.81, 11.97),
    "R_0603_1608Metric": (-1.52, 1.52, -0.78, 0.78), "SOIC-8_3.9x4.9mm_P1.27mm": (-3.75, 3.75, -2.75, 2.75),
    "SOT-23-5": (-2.10, 2.10, -1.75, 1.75), "TSOT-23-8": (-2.05, 2.05, -1.70, 1.70), "SOT-23-6": (-2.10, 2.10, -1.75, 1.75),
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
put("J1", 9.75, H - 5.5, 0)                  # driver L: pins x 9.75 (pin 1) .. 41.25, entry -> bottom wall
put("J3", 46.25, H - 5.5, 0)                 # PAS
put("J11", W - 5.5, 28.0, 90)                # display: pins y 28 (pin 1) .. 10.5, entry -> right wall
put("J2", W - 5.5, 65.0 + DY, 90)               # driver R: pins y 65 (pin 1) .. 33.5
put("J12", 5.5, CAN_Y, 270)                  # CAN: pins y CAN_Y (pin 1, CANH) .. +7, entry -> left wall
for i, (x, y) in enumerate(HOLES):
    put("H%d" % (i + 1), x, y, 0)

# ---------------------------------------------------------------- MCU + USB (hand placed)
put("U2", 13.5, 29.0, 90)                    # antenna (footprint -y) -> board left edge
put("J8", 27.25, 25.5, 0)                    # vertical USB-C right in front of the module (pads on the 0.5 grid)
put("R101", 26.5, 20.5, 90)                  # pad 1 (CC1) towards the USB-C
put("R102", 28.5, 30.5, 270)                 # pad 1 (CC2) towards the USB-C
put("U3", 25.0, 32.5, 0)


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

BOTTOM = set()
MATRIX_STUBS, MATRIX_VIAS = [], []          # (no jumper matrix in this variant)
RESERVED = []

# ---------------------------------------------------------------- driver / display cells, in line with their pin
J1_X = {fn: P["J1"][0] + 3.5 * i for i, fn in enumerate(D.DRV_PINS)}          # bottom edge, columns going up
J2_Y = {fn: P["J2"][1] - 3.5 * i for i, fn in enumerate(D.DRV_PINS)}          # right edge, rows going left
J11_Y = {fn: P["J11"][1] - 3.5 * i for i, fn in enumerate(D.DISP_PINS)}
SC, BC, AC, JP = D.S_CELL, D.BRK_CELL, D.BAT_CELL, D.DISP_JP
CELLS = []
for k in range(1, 5):                        # driver L S lines: columns above J1 (TVS at the pin, shifter above)
    c, x = SC["DRV1_S%d" % k], J1_X["S%d" % k]
    CELLS += [(c["tvs"], x, 62.5 + DY, 90), (c["rpu"], x, 58.5 + DY, 90), (c["q"], x, 55.0 + DY, 90),
              (c["rio"], x, 51.5 + DY, 90)]
for k in range(1, 5):                        # driver R S lines: rows left of J2
    c, y = SC["DRV2_S%d" % k], J2_Y["S%d" % k]
    CELLS += [(c["tvs"], 57.5, y, 0), (c["rpu"], 53.5, y, 0), (c["q"], 50.0, y, 0), (c["rio"], 46.0, y, 0)]
CELLS += [  # brake out: TVS at the pin, BAT54A, 2N7002 + gate pull-down
    (BC[1]["tvs"], J1_X["BRK"], 62.5 + DY, 90), (BC[1]["dio"], J1_X["BRK"], 58.5 + DY, 0),
    (BC[1]["q"], J1_X["BRK"], 55.0 + DY, 90), (BC[1]["rg"], J1_X["BRK"], 51.5 + DY, 90),
    (BC[2]["tvs"], 57.5, J2_Y["BRK"], 0), (BC[2]["dio"], 53.5, J2_Y["BRK"], 90), (BC[2]["q"], 50.0, J2_Y["BRK"], 0),
    (BC[2]["rg"], 46.0, J2_Y["BRK"], 0),
    # 5V / throttle TVS, throttle series resistor, ground fuse
    ("D301", J1_X["5V"], 62.5 + DY, 90), ("D302", J1_X["THR"], 62.5 + DY, 90), ("R306", J1_X["THR"], 58.5 + DY, 90),
    ("F301", J1_X["GND"], 62.0 + DY, 90),
    ("D303", 57.5, J2_Y["5V"], 0), ("D304", 57.5, J2_Y["THR"], 0), ("R312", 53.5, J2_Y["THR"], 0),
    ("F302", 57.5, J2_Y["GND"], 0),
    # battery: display power jumpers, key jumpers, battery-voltage dividers
    (JP["bat_l"], J1_X["BAT"], 62.5 + DY, 90), (JP["key_l"], J1_X["KEY"], 62.5 + DY, 90),
    (AC[1]["ra"], J1_X["BAT"], 58.5 + DY, 90), (AC[1]["rb"], J1_X["BAT"], 55.5 + DY, 90),
    (AC[1]["c"], J1_X["KEY"], 55.5 + DY, 90),
    (JP["bat_r"], 57.5, J2_Y["BAT"], 0), (JP["key_r"], 57.5, J2_Y["KEY"], 0),
    (AC[2]["ra"], 53.5, J2_Y["BAT"], 0), (AC[2]["rb"], 53.5, J2_Y["KEY"], 0), (AC[2]["c"], 53.5, J2_Y["GND"], 0),
]
for k in range(1, 4):                        # display S lines: rows under the BRAKE R input cell, left of J11
    c, y = SC["DISP_S%d" % k], 21.5 + 3.7 * (k - 1)
    CELLS += [(c["tvs"], 57.5, y, 0), (c["rpu"], 53.5, y, 0), (c["q"], 50.0, y, 0), (c["rio"], 46.5, y, 0)]

# ---------------------------------------------------------------- legalised parts: (ref, target x, target y, rot)
SOFT = [
    # MCU support: EN / BOOT in the top-left corner, decoupling at the 3V3 pin (module bottom edge)
    ("SW1", 4.5, 11.0, 0), ("SW2", 4.5, 17.5, 0), ("R201", 10.5, 9.5, 0), ("C203", 10.5, 11.5, 0),
    ("R202", 10.5, 15.5, 0), ("C201", 6.0, 38.5, 0), ("C202", 10.0, 38.5, 0),
] + CELLS + [
    # sensors close to the MCU
    ("U5", 3.5, 42.0, 0), ("U7", 8.5, 42.0, 0), ("U6", 14.0, 42.0, 0),
    ("C501", 3.5, 45.5, 0), ("C502", 7.0, 45.5, 0), ("C505", 10.5, 45.5, 0), ("C506", 14.0, 45.5, 0),
    ("C503", 18.5, 40.0, 0), ("C504", 18.5, 42.0, 0), ("R501", 18.5, 44.0, 0), ("R502", 18.5, 46.0, 0),
    # power: diode-OR, bulk caps, LDO, sensor 5V fuse (strip right of the USB)
    ("C101", 31.5, 22.0, 0), ("D103", 35.5, 21.0, 0), ("D101", 43.0, 21.0, 0), ("D102", 35.5, 25.0, 0),
    ("C102", 43.0, 25.0, 0), ("C103", 47.5, 21.0, 0), ("C104", 47.5, 24.5, 0), ("C105", 47.5, 27.5, 0),
    ("U1", 36.0, 29.0, 0), ("C106", 40.0, 29.0, 0), ("C107", 44.0, 29.0, 0),
    ("F101", 36.0, 32.5, 0), ("C108", 40.0, 32.5, 0), ("D104", 44.0, 32.5, 0),
] + [("JP%d" % i, 29.5, 33.5 + i * 1.8, 0) for i in range(1, 9)] + [
    # op-amp + throttle filters
    ("U4", 35.0, 43.0, 0), ("C305", 35.0, 47.5, 0),
] + [(r, 25.0, 37.0 + 1.9 * k, 0) for k, r in enumerate(["R301", "R302", "C301", "R303", "C302", "R304", "R305"])] \
  + [(r, 41.0, 37.0 + 1.9 * k, 0) for k, r in enumerate(["R307", "R308", "C303", "R309", "C304", "R310", "R311"])] + [
    # PAS: TVS + pull-ups at J3, divider / filter / clamp next to the ESP32-side jumpers
    ("D401", 45.5, 61.5 + DY, 90), ("D403", 48.5, 61.5 + DY, 90), ("R401", 51.0, 61.0 + DY, 90),
    ("R404", 53.0, 61.0 + DY, 90),
    ("R402", 31.0, 49.5, 0), ("R403", 31.0, 51.5, 0), ("C401", 34.5, 49.5, 0), ("D402", 38.5, 49.5, 0),
    ("R405", 31.0, 53.5, 0), ("R406", 34.5, 51.5, 0), ("C402", 34.5, 53.5, 0), ("D404", 38.5, 52.0, 0),
    # LEDs
    ("D201", 16.0, 48.5, 0), ("R203", 19.5, 48.5, 0), ("D202", 16.0, 50.5, 0), ("R204", 19.5, 50.5, 0),
    # CAN transceiver + termination next to J12
    ("U8", 12.0, CAN_Y + 1.0, 0), ("C204", 12.0, CAN_Y - 2.0, 0), ("C205", 12.0, CAN_Y + 4.0, 0),
    ("JP13", 12.0, CAN_Y + 6.0, 0), ("R205", 12.0, CAN_Y + 8.0, 0),
    # supply monitors
] + [(r, 5.5 + 3.4 * (k % 3), 48.5 + 1.9 * (k // 3), 0) for k, r in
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

# nets that carry supply current: 0.8 mm (up to ~1 A) and 0.5 mm (<= 0.5 A) tracks on the 0.5 oz inner layers.
# Battery / key lines carry little current; their clearance is HV_NETS below.
POWER_NETS = ("+5V", "5V_DRV1", "5V_DRV2", "GND_DRV1", "GND_DRV2",
              "DRV1_BAT", "DRV2_BAT", "DISP_BAT", "DRV1_KEY", "DRV2_KEY", "DISP_KEY")
MEDIUM_NETS = ("+3V3", "VBUS", "+5V_SENS")
# battery-voltage nets (up to 60 V): >= 0.6 mm from any other copper on the outer layers (IPC-2221B B2, 51-100 V,
# uncoated), so the board is safe before potting.  Inner layers keep the 0.15 mm rule (B1 needs 0.1 mm).
HV_NETS = ("DRV1_BAT", "DRV2_BAT", "DISP_BAT", "DRV1_KEY", "DRV2_KEY", "DISP_KEY")
CLR_HV = 0.6
# board dimensions on User.1: (start, end, height, vertical)
DIMENSIONS = [((W, H), (W, 0), 5, True), ((0, H), (4, H), 3, False), ((0, H), (W, H), 6, False),
              ((0, H), (0, H - 4), -2.5, True)]
# no supply-current track within this radius of the magnetometer (+3V3 branch to the sensors is allowed)
# antenna: no copper on any layer from the board edge to the module's antenna block, 1.1 mm past each end of it
# (the footprint's own keep-out covers the antenna block only: it left a GND strip along the edge and pour at its ends)
ANT_KEEPOUT = (0.0, P["U2"][1] - 7.7 - 1.1, P["U2"][0] - 7.7, P["U2"][1] + 7.7 + 1.1)     # x0, y0, x1, y1
MAG_KEEPOUT = (P["U7"][0], P["U7"][1], 3.5, ("+5V", "VBUS", "+5V_SENS") + POWER_NETS[1:])

# silkscreen (bottom side, next to the pins): terminal names and pin names in pin order
TERM_LABELS = {
    "J1": ("DRIVER L", D.DRV_PINS),
    "J2": ("DRIVER R", D.DRV_PINS),
    "J3": ("PAS", ("5V", "GND", "A", "B")),
    "J4": ("THROTTLE A", ("5V", "GND", "SIG")),
    "J5": ("THROTTLE B", ("5V", "GND", "SIG")),
    "J6": ("BRAKE L", ("5V", "GND", "SW")),
    "J7": ("BRAKE R", ("5V", "GND", "SW")),
    "J11": ("DISPLAY", D.DISP_PINS),
    "J12": ("CAN", ("H", "L", "GND")),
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
