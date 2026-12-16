"""neohub: single source of truth for the v0.1 netlist (dual-driver variant, used to generate the KiCad files)."""

PROJECT = "neohub"

# ------------------------------------------------------------------ footprints
FP = dict(
    R="Resistor_SMD:R_0603_1608Metric",
    C="Capacitor_SMD:C_0603_1608Metric",
    C0805="Capacitor_SMD:C_0805_2012Metric",
    C1206="Capacitor_SMD:C_1206_3216Metric",
    SMA="Diode_SMD:D_SMA",
    SOD123="Diode_SMD:D_SOD-123",
    SMF="Diode_SMD:D_SMF",
    PTC="Fuse:Fuse_1206_3216Metric",
    LED="LED_SMD:LED_0603_1608Metric",
    SOT235="Package_TO_SOT_SMD:SOT-23-5",
    SOT236="Package_TO_SOT_SMD:SOT-23-6",
    SOIC8="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    USBC="neohub:USB_C_Receptacle_HRO_TYPE-C-31-D-06_Vertical",
    WLP4="Package_BGA:WLP-4_0.83x0.83mm_P0.4mm",
    ESP="RF_Module:ESP32-S3-MINI-1",
    SOT23="Package_TO_SOT_SMD:SOT-23",
    TSOT8="Package_TO_SOT_SMD:TSOT-23-8",
    LGA14="Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y",
    BMP581="neohub:BMP581",
    SW="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
    TB3="TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal",
    TB4="TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-4-3.5-H_1x04_P3.50mm_Horizontal",
    TB6="TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-6-3.5-H_1x06_P3.50mm_Horizontal",
    TB10="TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-10-3.5-H_1x10_P3.50mm_Horizontal",
    R0603HS="Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder",
    SJ="neohub:SolderJumper_0603_HandSolder_Open",
    MH="MountingHole:MountingHole_3.2mm_M3",
)

# value -> (LCSC, MPN)
RLCSC = {"10k": "C25804", "22k": "C31850", "20k": "C4184", "15k": "C22809", "5k1": "C23186",
         "4k7": "C23162", "2k2": "C4190", "1k": "C21190", "220R": "C22962", "120R": "C22787", "100k": "C25803", "330k": "C23137"}
RMPN = {"10k": "0603WAF1002T5E", "22k": "0603WAF2202T5E", "20k": "0603WAF2002T5E", "15k": "0603WAF1502T5E",
        "5k1": "0603WAF5101T5E", "4k7": "0603WAF4701T5E", "2k2": "0603WAF2201T5E", "1k": "0603WAF1001T5E",
        "220R": "0603WAF2200T5E", "120R": "0603WAF1200T5E", "100k": "0603WAF1003T5E", "330k": "0603WAF3303T5E"}
CLCSC = {"100n": ("C14663", "CC0603KRX7R9BB104", "C"), "1u": ("C15849", "CL10A105KB8NNNC", "C"),
         "10u": ("C19702", "CL10A106KP8NNNC", "C"), "22u": ("C45783", "CL21A226MAQNNNE", "C0805"),
         "10n": ("C57112", "0603B103K500NT", "C"), "2u2": ("C23630", "CL10A225KO8NNNC", "C"), "100u": ("C15008", "CL31A107MQHNNNE", "C1206")}

PARTS = []   # list of dicts
SHEETS = [
    ("Power", "power.kicad_sch", "Power: USB-C, diode-OR of the two driver 5V rails, 3.3V LDO, sensor 5V"),
    ("MCU", "mcu.kicad_sch", "ESP32-S3-MINI-1, USB, buttons, LEDs, CAN bus"),
    ("Drivers", "drivers.kicad_sch", "Motor drivers L / R (10-wire cables) + display: 5V in, throttle out, brake out, battery sense, serial lines"),
    ("Inputs", "inputs.kicad_sch", "Protected inputs: PAS (3/4 wire), 2x brake, 2x analog (throttle / joystick / pot)"),
    ("Sensors", "sensors.kicad_sch", "IMU (LSM6DS3TR-C), barometer (BMP581) and magnetometer (MMC5603NJ) on I2C"),
]

_group = None
_sheet = None


def sheet(name):
    global _sheet
    _sheet = name


def group(title):
    global _group
    _group = title


_BASE = {"Power": 100, "MCU": 200, "Drivers": 300, "Inputs": 400, "Sensors": 500}
_count = {}


def part(ref, lib_id, value, fp, pins, lcsc="", mpn="", unit=1, rot=0, dnp=False, **kw):
    if ref in ("R", "C", "D", "F"):
        k = (_sheet, ref)
        _count[k] = _count.get(k, 0) + 1
        ref = "%s%d" % (ref, _BASE[_sheet] + _count[k])
    PARTS.append(dict(ref=ref, lib_id=lib_id, value=value, fp=fp, pins=pins, lcsc=lcsc, mpn=mpn, unit=unit,
                      rot=rot, dnp=dnp, sheet=_sheet, group=_group, **kw))
    return ref


def R(ref, val, a, b, **kw):
    return part(ref, "Device:R", val, FP["R"], {"1": a, "2": b}, RLCSC[val], RMPN[val], rot=90, **kw)


def C(ref, val, a, b="GND", **kw):
    l, m, f = CLCSC[val]
    return part(ref, "Device:C", val, FP[f], {"1": a, "2": b}, l, m, rot=90, **kw)


def TVS(ref, net, gnd="GND"):  # unidirectional TVS, K on the line
    return part(ref, "Device:D_Zener", "SMF6.0A", FP["SMF"], {"1": net, "2": gnd}, "C2857264", "SMF6.0A")


def CLAMP(ref, net):  # 1N4148W from the MCU node to +3V3
    part(ref, "Diode:1N4148W", "1N4148W", FP["SOD123"], {"1": "+3V3", "2": net}, "C81598", "1N4148W")


def SCHOTTKY(ref, a, k):
    part(ref, "Device:D_Schottky", "SS34", FP["SMA"], {"1": k, "2": a}, "C8678", "SS34")


def PTC(ref, a, b):  # resettable, 300 mA hold / 650 mA trip, 24 V: accessory 5V only
    part(ref, "Device:Polyfuse_Small", "300mA", FP["PTC"], {"1": a, "2": b}, "C19193041", "1206L030/24NR", rot=90)


def FUSE(ref, a, b):  # one-time, 1 A very fast, 63 V: survives the full battery voltage once it has blown
    part(ref, "Device:Fuse_Small", "1A 63V", FP["PTC"], {"1": a, "2": b}, "C151135", "0466001.NRHF", rot=90)


def JP0R(ref, a, b, **kw):
    """0R in 0603 hand-solder pads, fitted: remove it (or cut it) to disconnect a line."""
    return part(ref, "Jumper:SolderJumper_2_Bridged", "0R", FP["R0603HS"], {"1": a, "2": b}, "C21189",
                "0603WAF0000T5E", jumper="bridged", **kw)


def JPOPEN(ref, a, b, **kw):
    """open jumper on the same 0603 hand-solder pads: bridge with solder or fit a 0R to connect"""
    return part(ref, "Jumper:SolderJumper_2_Open", "OPEN", FP["SJ"], {"1": a, "2": b}, jumper="open", **kw)


def NMOS(ref, g, s, d):
    return part(ref, "Transistor_FET:2N7002", "2N7002", FP["SOT23"], {"1": g, "2": s, "3": d}, "C8545", "2N7002")


def FLAG(ref, net):
    part(ref, "power:PWR_FLAG", "PWR_FLAG", "", {"1": net}, virtual=True, rot=0 if net == "GND" else 180)


# ======================================================================= POWER
sheet("Power")
group("USB-C (power + native USB of the ESP32-S3)")
part("J8", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", FP["USBC"],
     {"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
      "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
      "A8": None, "B8": None, "SH": "GND"}, "C2689964", "TYPE-C-31-D-06")
R("R", "5k1", "CC1", "GND")
R("R", "5k1", "CC2", "GND")
part("U3", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", FP["SOT236"],
     {"1": "USB_DN", "6": "USB_DN", "3": "USB_DP", "4": "USB_DP", "2": "GND", "5": "VBUS"}, "C2827654", "USBLC6-2SC6")
C("C", "1u", "VBUS")
FLAG("#FLG01", "VBUS")

group("5V diode-OR: driver L, driver R, USB (no back-feed between sources)")
SCHOTTKY("D", "5V_DRV1", "+5V")
SCHOTTKY("D", "5V_DRV2", "+5V")
SCHOTTKY("D", "VBUS", "+5V")
C("C", "100u", "+5V")
C("C", "22u", "+5V")
C("C", "22u", "+5V")
C("C", "100n", "+5V")
FLAG("#FLG02", "+5V")
FLAG("#FLG03", "GND")

group("3.3V LDO (ME6211, 500mA, 120mV dropout @100mA)")
part("U1", "Regulator_Linear:ME6211C33M5", "ME6211C33M5G", FP["SOT235"],
     {"1": "+5V", "2": "GND", "3": "+5V", "4": None, "5": "+3V3"}, "C82942", "ME6211C33M5G-N")
C("C", "22u", "+3V3")
C("C", "100u", "+3V3")

group("Sensor 5V (PAS, brakes, throttles) - 300 mA resettable fuse + TVS")
PTC("F", "+5V", "+5V_SENS")
C("C", "1u", "+5V_SENS")
TVS("D", "+5V_SENS")
FLAG("#FLG04", "+5V_SENS")

group("Supply monitoring (22k/10k -> 5V reads 1.56V on the ADC)")
R("R", "22k", "+5V", "V5_SENSE")
R("R", "10k", "V5_SENSE", "GND")
C("C", "100n", "V5_SENSE")
R("R", "22k", "5V_DRV1", "DRV1_SENSE")
R("R", "10k", "DRV1_SENSE", "GND")
C("C", "100n", "DRV1_SENSE")
R("R", "22k", "5V_DRV2", "DRV2_SENSE")
R("R", "10k", "DRV2_SENSE", "GND")
C("C", "100n", "DRV2_SENSE")
R("R", "22k", "VBUS", "VBUS_SENSE")
R("R", "10k", "VBUS_SENSE", "GND")
C("C", "100n", "VBUS_SENSE")

# ========================================================================= MCU
sheet("MCU")
group("ESP32-S3")
# GPIO -> net (ADC1 = IO1..IO10).  Strapping: IO0 BOOT (pull-up), IO3 JTAG source (ignored, eFuse not burnt),
# IO45 VDD_SPI + IO46 boot mode: both must be low at reset -> they drive the throttle PWM (10k pull-down).
GPIO = {0: "BOOT", 1: "AN1", 2: "AN2", 3: "V5_SENSE", 4: "DRV1_SENSE", 5: "DRV2_SENSE", 6: "VBUS_SENSE",
        7: "DRV1_BAT_SENSE", 8: "DRV2_BAT_SENSE", 9: "IMU_INT", 10: "LED_STAT", 11: "PAS_A", 12: "PAS_B",
        13: "BRK_L", 14: "BRK_R", 15: "I2C_SDA", 16: "I2C_SCL", 17: "DRV1_BRK_CMD", 18: "DRV2_BRK_CMD",
        21: None, 26: "CAN_TX", 47: "DISP_S3_IO", 33: "DRV1_S1_IO", 34: "DRV1_S2_IO", 48: "CAN_RX", 35: "DRV1_S3_IO",
        36: "DRV1_S4_IO", 37: "DRV2_S1_IO", 38: "DRV2_S2_IO", 39: "DRV2_S3_IO", 40: "DRV2_S4_IO",
        41: "DISP_S1_IO", 42: "DISP_S2_IO", 43: None, 44: None, 45: "THR1_PWM", 46: "THR2_PWM"}
# module pad of each GPIO (ESP32-S3-MINI-1): IO0..IO18 = 4..22, USB D-/D+ = 23/24, then the list below
_PAD = {n: n + 4 for n in range(19)}
_PAD.update({21: 25, 26: 26, 47: 27, 33: 28, 34: 29, 48: 30, 35: 31, 36: 32, 37: 33, 38: 34, 39: 35, 40: 36,
             41: 37, 42: 38, 43: 39, 44: 40, 45: 41, 46: 44})
part("U2", "RF_Module:ESP32-S3-MINI-1", "ESP32-S3-MINI-1-N8", FP["ESP"],
     dict({str(_PAD[g]): net for g, net in GPIO.items()},
          **{"3": "+3V3", "45": "EN", "23": "USB_DN", "24": "USB_DP"},
          **{str(n): "GND" for n in [1, 2, 42, 43] + list(range(46, 66))}),
     "C2913206", "ESP32-S3-MINI-1-N8")
C("C", "22u", "+3V3")
C("C", "100n", "+3V3")

group("Reset (EN RC delay) and BOOT (IO0 low at reset = download mode)")
R("R", "10k", "+3V3", "EN")
C("C", "1u", "EN")
part("SW1", "Switch:SW_Push", "RESET", FP["SW"], {"1": "EN", "2": "GND"}, "C318884", "TS-1187A-B-A-B")
R("R", "10k", "+3V3", "BOOT")
part("SW2", "Switch:SW_Push", "BOOT", FP["SW"], {"1": "BOOT", "2": "GND"}, "C318884", "TS-1187A-B-A-B")

group("LEDs: status (IO10) and power")
R("R", "1k", "LED_STAT", "LED_STAT_A")
part("D", "Device:LED", "STATUS", FP["LED"], {"1": "GND", "2": "LED_STAT_A"}, "C2286", "KT-0603R")
R("R", "10k", "+3V3", "LED_PWR_A")
part("D", "Device:LED", "POWER", FP["LED"], {"1": "GND", "2": "LED_PWR_A"}, "C2286", "KT-0603R")

# CAN bus, not isolated (the board shares the battery negative anyway).  The TCAN3403 alone is the protection: its
# bus pins take +-58 V DC (a CAN wire on a <= 13S / 54.6 V battery), +-30 V common mode, ISO 10605 +-8 kV contact /
# +-15 kV air ESD and the ISO 7637 transients without external parts, plus TXD dominant time-out and thermal shutdown.
# No bus TVS on purpose: any TVS that clamps below 58 V would conduct (and burn) on a battery short, the one fault
# the transceiver survives by itself.  STB to GND = always in normal mode.  TXD has an internal pull-up: recessive
# while the ESP32 boots.
group("CAN bus (TWAI, IO26 TX / IO48 RX): TCAN3403 3.3 V transceiver, +-58 V bus fault, 120R termination by jumper")
part("U8", "Interface_CAN_LIN:TJA1051T-3", "TCAN3403DDFRQ1", FP["TSOT8"],
     {"1": "CAN_TX", "2": "GND", "3": "+3V3", "4": "CAN_RX", "5": "+3V3", "6": "CANL", "7": "CANH", "8": "GND"},
     "C35926232", "TCAN3403DDFRQ1")
C("C", "100n", "+3V3")   # VCC (pin 3)
C("C", "100n", "+3V3")   # VIO (pin 5)
JPOPEN("JP13", "CANH", "CAN_TERM")
R("R", "120R", "CAN_TERM", "CANL")
part("J12", "Connector:Screw_Terminal_01x03", "CAN", FP["TB3"], {"1": "CANH", "2": "CANL", "3": "GND"},
     "C466971", "DB125-3.5-3P-GN-S")
group("Mounting")
for i in range(1, 5):
    part("H%d" % i, "Mechanical:MountingHole", "M3", FP["MH"], {}, )

# ===================================================================== DRIVERS
# Each motor driver cable (Bafang 10-wire main cable, or the separate plugs of a generic controller) lands on a
# 10-pin terminal in Bafang main-cable order; the display on a 6-pin terminal.  The board sits in the middle:
# the ESP32 talks to the display and to both drivers on its own UARTs (S lines), drives throttle and brake.
sheet("Drivers")
DRV_PINS = ("BAT", "KEY", "GND", "S1", "S2", "S3", "5V", "THR", "BRK", "S4")      # terminal pin 1..10
DISP_PINS = ("BAT", "KEY", "GND", "S1", "S2", "S3")


def drv_net(ch, fn):
    return {"GND": "GND_DRV%d" % ch, "5V": "5V_DRV%d" % ch, "THR": "THR%d_OUT" % ch}.get(fn, "DRV%d_%s" % (ch, fn))


for ch, side in ((1, "L"), (2, "R")):
    group("Driver %s connector (10 wires, Bafang main-cable order): BAT KEY GND S1 S2 S3 5V THR BRK S4" % side)
    part("J%d" % ch, "Connector:Screw_Terminal_01x10", "DRV_" + side, FP["TB10"],
         {str(i + 1): drv_net(ch, fn) for i, fn in enumerate(DRV_PINS)}, "C5184956", "DB125-3.5-10P-GN-S")
    TVS("D", "5V_DRV%d" % ch, "GND_DRV%d" % ch)
    TVS("D", "THR%d_OUT" % ch, "GND_DRV%d" % ch)
    FUSE("F", "GND_DRV%d" % ch, "GND")

for ch, pwm, u, pins in ((1, "THR1_PWM", 1, ("3", "2", "1")), (2, "THR2_PWM", 2, ("5", "6", "7"))):
    group("Throttle %d: 20kHz PWM -> 2x RC (fc 160Hz) -> gain 1.5 -> 0..4.5V" % ch)

    JP0R("JP%d" % (6 + ch), pwm, pwm + "_C")
    R("R", "10k", pwm + "_C", "GND")
    R("R", "10k", pwm + "_C", "THR%d_F1" % ch)
    C("C", "100n", "THR%d_F1" % ch)
    R("R", "10k", "THR%d_F1" % ch, "THR%d_F2" % ch)
    C("C", "100n", "THR%d_F2" % ch)
    part("U4", "Amplifier_Operational:LMV358", "LMV358IDR", FP["SOIC8"],
         {pins[0]: "THR%d_F2" % ch, pins[1]: "THR%d_FB" % ch, pins[2]: "THR%d_OA" % ch},
         "C63813", "LMV358IDR", unit=u)
    R("R", "10k", "THR%d_FB" % ch, "THR%d_OA" % ch)
    R("R", "20k", "THR%d_FB" % ch, "GND")
    R("R", "220R", "THR%d_OA" % ch, "THR%d_OUT" % ch)
group("Op-amp supply")
part("U4", "Amplifier_Operational:LMV358", "LMV358IDR", FP["SOIC8"], {"8": "+5V", "4": "GND"},
     "C63813", "LMV358IDR", unit=3)
C("C", "100n", "+5V")

# brake output: the ESP32 pulls each driver's brake wire low through its own 2N7002, so the firmware decides which
# lever (J6 / J7, read on IO13 / IO14) brakes which driver.  The BAT54A (common anode on the brake wire, one cathode
# per lever) is a not-fitted option: fitted, either lever brakes that driver in hardware, without the firmware.
BRK_CELL = {}
for ch, side in ((1, "L"), (2, "R")):
    group("Brake out to driver %s: ESP32 (2N7002) -> low-level brake;  BAT54A not fitted (hardware lever path)" % side)
    n = "DRV%d_BRK" % ch
    BRK_CELL[ch] = dict(
        tvs=TVS("D", n),
        dio=part("D", "Diode:BAT54A", "BAT54A", FP["SOT23"], {"1": "BRK_L_IN", "2": "BRK_R_IN", "3": n},
                 "C12743", "LBAT54ALT1G", dnp=True),
        q=NMOS("Q3%02d" % ch, "DRV%d_BRK_CMD" % ch, "GND", n),
        rg=R("R", "100k", "DRV%d_BRK_CMD" % ch, "GND"))

BAT_CELL = {}
for ch, side in ((1, "L"), (2, "R")):
    group("Battery voltage of driver %s: 330k / 10k (100 V -> 2.94 V), 100nF" % side)
    BAT_CELL[ch] = dict(ra=R("R", "330k", "DRV%d_BAT" % ch, "DRV%d_BAT_SENSE" % ch),
                        rb=R("R", "10k", "DRV%d_BAT_SENSE" % ch, "GND"),
                        c=C("C", "100n", "DRV%d_BAT_SENSE" % ch))

# S line: universal 5 V signal (UART TX or RX, input, open-drain output), bidirectional MOSFET level shifter:
# line - SMF6.0A - 4k7 pull-up to the 5V of that cable  |  2N7002 gate +3V3  |  10k pull-up to +3V3 - ESP32 pin
S_CELL = {}
_q = [2]


def s_line(net, rail):
    _q[0] += 1
    S_CELL[net] = dict(tvs=TVS("D", net), rpu=R("R", "4k7", rail, net),
                       q=NMOS("Q3%02d" % _q[0], "+3V3", net + "_IO", net), rio=R("R", "10k", "+3V3", net + "_IO"))


for ch, side in ((1, "L"), (2, "R")):
    group("Driver %s serial / aux lines S1..S4: 5 V <-> 3.3 V bidirectional (TX, RX, input or pull-low)" % side)
    for k in range(1, 5):
        s_line("DRV%d_S%d" % (ch, k), "5V_DRV%d" % ch)

group("Display connector (6 wires, Bafang display order): BAT KEY GND S1 S2 S3")
part("J11", "Connector:Screw_Terminal_01x06", "DISPLAY", FP["TB6"],
     {str(i + 1): {"BAT": "DISP_BAT", "KEY": "DISP_KEY", "GND": "GND"}.get(fn, "DISP_" + fn)
      for i, fn in enumerate(DISP_PINS)}, "C5290323", "DB125-3.5-6P-GN-S")
group("Display power: battery from driver L (0R fitted) or driver R (bridge JP10); key / power lock to both drivers")
DISP_JP = dict(bat_l=JP0R("JP9", "DRV1_BAT", "DISP_BAT"), bat_r=JPOPEN("JP10", "DRV2_BAT", "DISP_BAT"),
               key_l=JP0R("JP11", "DISP_KEY", "DRV1_KEY"), key_r=JP0R("JP12", "DISP_KEY", "DRV2_KEY"))
group("Display serial / aux lines S1..S3")
for k in range(1, 4):
    s_line("DISP_S%d" % k, "+5V")

# ====================================================================== INPUTS
sheet("Inputs")
group("Connectors (all accessories powered from the fused sensor 5V)")
part("J3", "Connector:Screw_Terminal_01x04", "PAS", FP["TB4"],
     {"1": "+5V_SENS", "2": "GND", "3": "PAS_A_IN", "4": "PAS_B_IN"}, "C2757925", "DB125-3.5-4P-GN-S")
part("J4", "Connector:Screw_Terminal_01x03", "THROTTLE_A", FP["TB3"],
     {"1": "+5V_SENS", "2": "GND", "3": "AN1_IN"}, "C466971", "DB125-3.5-3P-GN-S")
part("J5", "Connector:Screw_Terminal_01x03", "THROTTLE_B", FP["TB3"],
     {"1": "+5V_SENS", "2": "GND", "3": "AN2_IN"}, "C466971", "DB125-3.5-3P-GN-S")
part("J6", "Connector:Screw_Terminal_01x03", "BRAKE_L", FP["TB3"],
     {"1": "+5V_SENS", "2": "GND", "3": "BRK_L_IN"}, "C466971", "DB125-3.5-3P-GN-S")
part("J7", "Connector:Screw_Terminal_01x03", "BRAKE_R", FP["TB3"],
     {"1": "+5V_SENS", "2": "GND", "3": "BRK_R_IN"}, "C466971", "DB125-3.5-3P-GN-S")




# 0R per MCU input (fitted): unsolder it to free the ESP32 pin from that function
IOJP = {"PAS_A": "JP1", "PAS_B": "JP2", "BRK_L": "JP3", "BRK_R": "JP4", "AN1": "JP5", "AN2": "JP6"}
for sig, title in (("PAS_A", "PAS A (3-wire PAS signal / 4-wire PAS channel A)"), ("PAS_B", "PAS B (4-wire PAS channel B, leave open on 3-wire PAS)"),
                   ("BRK_L", "Brake L (switch to GND or 3-wire hall brake)"), ("BRK_R", "Brake R (switch to GND or 3-wire hall brake)")):
    group("Digital input %s: TVS, 2k2 pull-up to 5V, 10k/20k divider (5V -> 3.33V), 10nF, clamp to 3V3" % title)
    TVS("D", sig + "_IN")
    R("R", "2k2", "+5V_SENS", sig + "_IN")
    R("R", "10k", sig + "_IN", sig + "_C")
    R("R", "20k", sig + "_C", "GND")
    C("C", "10n", sig + "_C")
    CLAMP("D", sig + "_C")
    JP0R(IOJP[sig], sig + "_C", sig)

for sig, title in (("AN1", "Analog 1 (throttle A / joystick X / pot)"), ("AN2", "Analog 2 (throttle B / joystick Y / pot)")):
    group("%s: TVS, 10k/15k divider (5V -> 3.0V), 100nF, clamp to 3V3" % title)
    TVS("D", sig + "_IN")
    R("R", "10k", sig + "_IN", sig + "_C")
    R("R", "15k", sig + "_C", "GND")
    C("C", "100n", sig + "_C")
    CLAMP("D", sig + "_C")
    JP0R(IOJP[sig], sig + "_C", sig)


# ===================================================================== SENSORS
sheet("Sensors")
group("I2C pull-ups (IO16 = SCL, IO15 = SDA)")
R("R", "4k7", "+3V3", "I2C_SCL")
R("R", "4k7", "+3V3", "I2C_SDA")
group("IMU LSM6DS3TR-C, I2C address 0x6A, INT1 -> IO9")
part("U5", "Sensor_Motion:LSM6DS3", "LSM6DS3TR-C", FP["LGA14"],
     {"1": "GND", "2": "GND", "3": "GND", "4": "IMU_INT", "5": "+3V3", "6": "GND", "7": "GND", "8": "+3V3",
      "9": None, "10": None, "11": None, "12": "+3V3", "13": "I2C_SCL", "14": "I2C_SDA"}, "C967633", "LSM6DS3TR-C")
C("C", "100n", "+3V3")
C("C", "100n", "+3V3")
group("Barometer BMP581, I2C address 0x46")
part("U6", "neohub:BMP581", "BMP581", FP["BMP581"],
     {"1": "+3V3", "2": "I2C_SCL", "3": "GND", "4": "I2C_SDA", "5": "GND", "6": "+3V3", "7": None, "8": "GND",
      "9": "GND", "10": "+3V3"}, "C5362283", "BMP581")
C("C", "100n", "+3V3")
C("C", "100n", "+3V3")
group("Magnetometer MMC5603NJ, I2C address 0x30")
part("U7", "Sensor_Magnetic:MMC5633NJL", "MMC5603NJ", FP["WLP4"],
     {"A1": "GND", "A2": "I2C_SCL", "B1": "+3V3", "B2": "I2C_SDA"}, "C404328", "MMC5603NJ")
C("C", "2u2", "+3V3")
C("C", "100n", "+3V3")

# ============================================================ project library
# new symbol name -> (source lib_id, footprint name, LCSC, MPN, manufacturer)
LIBSPEC = {
    "R": ("Device:R", "R_0603_1608Metric", "", "", ""),
    "C": ("Device:C", "C_0603_1608Metric", "", "", ""),
    "SMF6.0A": ("Device:D_Zener", "D_SMF", "C2857264", "SMF6.0A", "TVS 200W 6V unidirectional"),
    "SS34": ("Device:D_Schottky", "D_SMA", "C8678", "SS34", "Schottky 40V 3A"),
    "1N4148W": ("Diode:1N4148W", "D_SOD-123", "C81598", "1N4148W", ""),
    "1206L030-24NR": ("Device:Polyfuse_Small", "Fuse_1206_3216Metric", "C19193041", "1206L030/24NR",
                      "PTC resettable fuse 300mA hold / 650mA trip, 24V, 1206"),
    "0466001.NRHF": ("Device:Fuse_Small", "Fuse_1206_3216Metric", "C151135", "0466001.NRHF",
                     "Fuse 1A very fast acting, 63V, 1206"),
    "LED_Red_0603": ("Device:LED", "LED_0603_1608Metric", "C2286", "KT-0603R", "Red LED 0603"),
    "TS-1187A": ("Switch:SW_Push", "SW_Push_1P1T_XKB_TS-1187A", "C318884", "TS-1187A-B-A-B", "Tactile switch 5.1x5.1mm"),
    "LMV358IDR": ("Amplifier_Operational:LMV358", "SOIC-8_3.9x4.9mm_P1.27mm", "C63813", "LMV358IDR", ""),
    "ME6211C33M5G": ("Regulator_Linear:ME6211C33M5", "SOT-23-5", "C82942", "ME6211C33M5G-N", ""),
    "USBLC6-2SC6": ("Power_Protection:USBLC6-2SC6", "SOT-23-6", "C2827654", "USBLC6-2SC6", ""),
    "TYPE-C-31-D-06": ("Connector:USB_C_Receptacle_USB2.0_16P", "USB_C_Receptacle_HRO_TYPE-C-31-D-06_Vertical",
                       "C2689964", "TYPE-C-31-D-06", "USB-C 2.0 receptacle, 16 pin, vertical (board-perpendicular), SMD"),
    "MMC5603NJ": ("Sensor_Magnetic:MMC5633NJL", "WLP-4_0.83x0.83mm_P0.4mm", "C404328", "MMC5603NJ",
                  "3-axis AMR magnetometer, +-30 G, I2C (0x30), WLP-4 0.8x0.8mm"),
    "ESP32-S3-MINI-1-N8": ("RF_Module:ESP32-S3-MINI-1", "ESP32-S3-MINI-1", "C2913206", "ESP32-S3-MINI-1-N8", ""),
    "2N7002": ("Transistor_FET:2N7002", "SOT-23", "C8545", "2N7002", "N-MOSFET 60V 115mA, SOT-23"),
    "BAT54A": ("Diode:BAT54A", "SOT-23", "C12743", "LBAT54ALT1G", "Dual Schottky 30V 200mA, common anode, SOT-23"),
    "LSM6DS3TR-C": ("Sensor_Motion:LSM6DS3", "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y", "C967633", "LSM6DS3TR-C",
                    "6-axis IMU (accelerometer + gyroscope), I2C/SPI"),
    "BMP581": ("neohub:BMP581", "BMP581", "C5362283", "BMP581", ""),
    "DB125-3.5-3P": ("Connector:Screw_Terminal_01x03", "TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal",
                     "C466971", "DB125-3.5-3P-GN-S", "Screw terminal 3 pin, 3.5mm pitch, horizontal wire entry"),
    "DB125-3.5-4P": ("Connector:Screw_Terminal_01x04", "TerminalBlock_Phoenix_PT-1,5-4-3.5-H_1x04_P3.50mm_Horizontal",
                     "C2757925", "DB125-3.5-4P-GN-S", "Screw terminal 4 pin, 3.5mm pitch, horizontal wire entry"),
    "DB125-3.5-6P": ("Connector:Screw_Terminal_01x06", "TerminalBlock_Phoenix_PT-1,5-6-3.5-H_1x06_P3.50mm_Horizontal",
                     "C5290323", "DB125-3.5-6P-GN-S", "Screw terminal 6 pin, 3.5mm pitch, horizontal wire entry"),
    "DB125-3.5-10P": ("Connector:Screw_Terminal_01x10", "TerminalBlock_Phoenix_PT-1,5-10-3.5-H_1x10_P3.50mm_Horizontal",
                      "C5184956", "DB125-3.5-10P-GN-S", "Screw terminal 10 pin, 3.5mm pitch, horizontal wire entry"),
    "SolderJumper_2_Open": ("Jumper:SolderJumper_2_Open", "SolderJumper_0603_HandSolder_Open", "", "",
                            "Open jumper on 0603 hand-solder pads: bridge with solder or fit a 0R 0603"),
    "SolderJumper_2_Bridged": ("Jumper:SolderJumper_2_Bridged", "R_0603_1608Metric_Pad0.98x0.95mm_HandSolder", "C21189",
                               "0603WAF0000T5E", "0R 0603 jumper on hand-solder pads: unsolder to disconnect"),
    "TCAN3403DDFRQ1": ("Interface_CAN_LIN:TJA1051T-3", "TSOT-23-8", "C35926232", "TCAN3403DDFRQ1",
                       "CAN FD transceiver, 3.3 V, I/O 1.7-3.6 V, +-58 V bus fault, ISO 10605 +-8 kV, TSOT-23-8"),
    "MountingHole": ("Mechanical:MountingHole", "MountingHole_3.2mm_M3", "", "", ""),
}
_SRC2NEW = {v[0]: k for k, v in LIBSPEC.items()}
for _p in PARTS:
    if _p["lib_id"].startswith("power:"):
        continue
    _p["src_lib_id"] = _p["lib_id"] if _p["lib_id"] != "neohub:BMP581" else None
    _p["lib_id"] = "neohub:" + _SRC2NEW[_p["lib_id"]]
    if _p["fp"]:
        _p["fp"] = "neohub:" + _p["fp"].split(":")[1]
