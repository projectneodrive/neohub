"""pas2throttle: single source of truth for the v0.1 netlist (used to bootstrap the KiCad files)."""

PROJECT = "pas2throttle"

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
    USBC="pas2throttle:USB_C_Receptacle_HRO_TYPE-C-31-D-06_Vertical",
    WLP4="Package_BGA:WLP-4_0.83x0.83mm_P0.4mm",
    ESP="RF_Module:ESP32-C6-MINI-1",
    LGA14="Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y",
    BMP581="pas2throttle:BMP581",
    SW="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
    TB3="TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal",
    TB4="TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-4-3.5-H_1x04_P3.50mm_Horizontal",
    TB6="TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-6-3.5-H_1x06_P3.50mm_Horizontal",
    TB10="TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-10-3.5-H_1x10_P3.50mm_Horizontal",
    R0603HS="Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder",
    SJ="pas2throttle:SolderJumper_0603_HandSolder_Open",
    HDR5="Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
    MH="MountingHole:MountingHole_3.2mm_M3",
)

# value -> (LCSC, MPN)
RLCSC = {"10k": "C25804", "22k": "C31850", "20k": "C4184", "15k": "C22809", "5k1": "C23186",
         "4k7": "C23162", "2k2": "C4190", "1k": "C21190", "220R": "C22962", "100k": "C25803"}
RMPN = {"10k": "0603WAF1002T5E", "22k": "0603WAF2202T5E", "20k": "0603WAF2002T5E", "15k": "0603WAF1502T5E",
        "5k1": "0603WAF5101T5E", "4k7": "0603WAF4701T5E", "2k2": "0603WAF2201T5E", "1k": "0603WAF1001T5E",
        "220R": "0603WAF2200T5E", "100k": "0603WAF1003T5E"}
CLCSC = {"100n": ("C14663", "CC0603KRX7R9BB104", "C"), "1u": ("C15849", "CL10A105KB8NNNC", "C"),
         "10u": ("C19702", "CL10A106KP8NNNC", "C"), "22u": ("C45783", "CL21A226MAQNNNE", "C0805"),
         "10n": ("C57112", "0603B103K500NT", "C"), "2u2": ("C23630", "CL10A225KO8NNNC", "C"), "100u": ("C15008", "CL31A107MQHNNNE", "C1206")}

PARTS = []   # list of dicts
SHEETS = [
    ("Power", "power.kicad_sch", "Power: USB-C, diode-OR of the two driver 5V rails, 3.3V LDO, sensor 5V"),
    ("MCU", "mcu.kicad_sch", "ESP32-C6-MINI-1, USB, buttons, LEDs, expansion header"),
    ("Drivers", "drivers.kicad_sch", "Motor driver interface: 5V in, throttle out (PWM -> 2nd order RC -> x1.5 op-amp)"),
    ("Inputs", "inputs.kicad_sch", "Protected inputs: PAS (3/4 wire), 2x brake, 2x analog (throttle / joystick / pot)"),
    ("Sensors", "sensors.kicad_sch", "IMU (LSM6DS3TR-C), barometer (BMP581) and magnetometer (MMC5603NJ) on I2C"),
    ("Splitter", "splitter.kicad_sch", "Cable splitter: 10-wire main cable -> solder-jumper matrix -> display / driver / inputs"),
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


def R(ref, val, a, b, **kw):
    part(ref, "Device:R", val, FP["R"], {"1": a, "2": b}, RLCSC[val], RMPN[val], rot=90, **kw)


def C(ref, val, a, b="GND", **kw):
    l, m, f = CLCSC[val]
    part(ref, "Device:C", val, FP[f], {"1": a, "2": b}, l, m, rot=90, **kw)


def TVS(ref, net, gnd="GND"):  # unidirectional TVS, K on the line
    part(ref, "Device:D_Zener", "SMF6.0A", FP["SMF"], {"1": net, "2": gnd}, "C2857264", "SMF6.0A")


def CLAMP(ref, net):  # 1N4148W from the MCU node to +3V3
    part(ref, "Diode:1N4148W", "1N4148W", FP["SOD123"], {"1": "+3V3", "2": net}, "C81598", "1N4148W")


def SCHOTTKY(ref, a, k):
    part(ref, "Device:D_Schottky", "SS34", FP["SMA"], {"1": k, "2": a}, "C8678", "SS34")


def PTC(ref, a, b):
    part(ref, "Device:Polyfuse_Small", "1.1A", FP["PTC"], {"1": a, "2": b}, "C269119", "SMD1206B110TFT", rot=90)


def JP0R(ref, a, b, **kw):
    """0R in 0603 hand-solder pads, fitted: remove it (or cut it) to disconnect a line."""
    part(ref, "Jumper:SolderJumper_2_Bridged", "0R", FP["R0603HS"], {"1": a, "2": b}, "C21189", "0603WAF0000T5E",
         jumper="bridged", **kw)


def FLAG(ref, net):
    part(ref, "power:PWR_FLAG", "PWR_FLAG", "", {"1": net}, virtual=True, rot=0 if net == "GND" else 180)


# ======================================================================= POWER
sheet("Power")
group("USB-C (power + native USB of the ESP32-C6)")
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

group("Sensor 5V (PAS, brakes, throttles) - resettable fuse + TVS")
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
group("ESP32")
part("U2", "RF_Module:ESP32-C6-MINI-1", "ESP32-C6-MINI-1-N4", FP["ESP"],
     dict({"3": "+3V3", "8": "EN",
           "12": "AN1", "13": "AN2", "5": "EXP_IO2", "6": "V5_SENSE", "9": "DRV1_SENSE", "10": "DRV2_SENSE",
           "15": "VBUS_SENSE", "16": "LED_STAT", "22": "I2C_SCL", "23": "BOOT", "17": "USB_DN", "18": "USB_DP",
           "19": "I2C_SDA", "20": "IMU_INT", "30": "U0RXD", "31": "U0TXD",
           "24": "PAS_A", "25": "PAS_B", "26": "BRK_L", "27": "BRK_R", "28": "THR1_PWM", "29": "THR2_PWM",
           "4": None, "7": None, "21": None, "32": None, "33": None, "34": None, "35": None},
          **{str(n): "GND" for n in [1, 2, 11, 14] + list(range(36, 54))}),
     "C5736265", "ESP32-C6-MINI-1-N4")
C("C", "22u", "+3V3")
C("C", "100n", "+3V3")

group("Reset (EN RC delay) and BOOT (IO9 low at reset = download mode)")
R("R", "10k", "+3V3", "EN")
C("C", "1u", "EN")
part("SW1", "Switch:SW_Push", "RESET", FP["SW"], {"1": "EN", "2": "GND"}, "C318884", "TS-1187A-B-A-B")
R("R", "10k", "+3V3", "BOOT")
part("SW2", "Switch:SW_Push", "BOOT", FP["SW"], {"1": "BOOT", "2": "GND"}, "C318884", "TS-1187A-B-A-B")

group("LEDs: status (IO7) and power")
R("R", "1k", "LED_STAT", "LED_STAT_A")
part("D", "Device:LED", "STATUS", FP["LED"], {"1": "GND", "2": "LED_STAT_A"}, "C2286", "KT-0603R")
R("R", "10k", "+3V3", "LED_PWR_A")
part("D", "Device:LED", "POWER", FP["LED"], {"1": "GND", "2": "LED_PWR_A"}, "C2286", "KT-0603R")

group("Expansion / UART0 header (not fitted)")
part("J9", "Connector_Generic:Conn_01x05", "EXP", FP["HDR5"],
     {"1": "+3V3", "2": "U0TXD", "3": "U0RXD", "4": "EXP_IO2", "5": "GND"}, dnp=True)
group("Mounting")
for i in range(1, 5):
    part("H%d" % i, "Mechanical:MountingHole", "M3", FP["MH"], {}, )

# ===================================================================== DRIVERS
sheet("Drivers")
group("Driver L connector: 5V in / GND / throttle out")
part("J1", "Connector:Screw_Terminal_01x03", "DRV_L", FP["TB3"],
     {"1": "5V_DRV1", "2": "GND_DRV1", "3": "THR1_OUT"}, "C466971", "DB125-3.5-3P-GN-S")
TVS("D", "5V_DRV1", "GND_DRV1")
TVS("D", "THR1_OUT", "GND_DRV1")
PTC("F", "GND_DRV1", "GND")
group("Driver R connector: 5V in / GND / throttle out")
part("J2", "Connector:Screw_Terminal_01x03", "DRV_R", FP["TB3"],
     {"1": "5V_DRV2", "2": "GND_DRV2", "3": "THR2_OUT"}, "C466971", "DB125-3.5-3P-GN-S")
TVS("D", "5V_DRV2", "GND_DRV2")
TVS("D", "THR2_OUT", "GND_DRV2")
PTC("F", "GND_DRV2", "GND")

for ch, pwm, u, pins in ((1, "THR1_PWM", 1, ("3", "2", "1")), (2, "THR2_PWM", 2, ("5", "6", "7"))):
    group("Throttle %d: 20kHz PWM -> 2x RC (fc 160Hz) -> gain 1.5 -> 0..4.6V" % ch)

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
group("I2C pull-ups (IO8 = SCL keeps the strapping pin high, IO14 = SDA)")
R("R", "4k7", "+3V3", "I2C_SCL")
R("R", "4k7", "+3V3", "I2C_SDA")
group("IMU LSM6DS3TR-C, I2C address 0x6A, INT1 -> IO15")
part("U5", "Sensor_Motion:LSM6DS3", "LSM6DS3TR-C", FP["LGA14"],
     {"1": "GND", "2": "GND", "3": "GND", "4": "IMU_INT", "5": "+3V3", "6": "GND", "7": "GND", "8": "+3V3",
      "9": None, "10": None, "11": None, "12": "+3V3", "13": "I2C_SCL", "14": "I2C_SDA"}, "C967633", "LSM6DS3TR-C")
C("C", "100n", "+3V3")
C("C", "100n", "+3V3")
group("Barometer BMP581, I2C address 0x46")
part("U6", "pas2throttle:BMP581", "BMP581", FP["BMP581"],
     {"1": "+3V3", "2": "I2C_SCL", "3": "GND", "4": "I2C_SDA", "5": "GND", "6": "+3V3", "7": None, "8": "GND",
      "9": "GND", "10": "+3V3"}, "C5362283", "BMP581")
C("C", "100n", "+3V3")
C("C", "100n", "+3V3")
group("Magnetometer MMC5603NJ, I2C address 0x30")
part("U7", "Sensor_Magnetic:MMC5633NJL", "MMC5603NJ", FP["WLP4"],
     {"A1": "GND", "A2": "I2C_SCL", "B1": "+3V3", "B2": "I2C_SDA"}, "C404328", "MMC5603NJ")
C("C", "2u2", "+3V3")
C("C", "100n", "+3V3")

# ==================================================================== SPLITTER
# Bafang-style 1T4 splitter: every conductor of the 10-wire main cable (J10, M1..M10) can be bridged to every
# output line by one solder jumper (bottom side).  Outputs: the 6-pin display terminal (J11) and the board's own
# driver R / throttle / brake terminals.
sheet("Splitter")
SPLIT_MAIN = ["M%d" % i for i in range(1, 11)]
# (net, short silkscreen name) in matrix column order, left -> right on the board
# (net, 2-character silkscreen code) in matrix column order, left -> right on the board
SPLIT_OUT = [("AN1_IN", "A1"), ("AN2_IN", "A2"), ("BRK_L_IN", "BL"), ("BRK_R_IN", "BR"),
             ("THR2_OUT", "TH"), ("GND_DRV2", "GN"), ("5V_DRV2", "5V")] + \
            [("DISP%d" % i, "D%d" % i) for i in range(6, 0, -1)]
group("Main cable (controller side, 10 wires)")
part("J10", "Connector:Screw_Terminal_01x10", "MAIN", FP["TB10"], {str(i): SPLIT_MAIN[i - 1] for i in range(1, 11)},
     "C5184956", "DB125-3.5-10P-GN-S")
group("Display cable (6 wires)")
part("J11", "Connector:Screw_Terminal_01x06", "DISPLAY", FP["TB6"], {str(i): "DISP%d" % i for i in range(1, 7)},
     "C5290323", "DB125-3.5-6P-GN-S")
# fitted by JLC (0R): the Bafang 1T4 wiring, main cable wired to J10 in cable order
# (1 RD power, 2 BL key, 3 BK GND, 4 GR, 5 YL display, 6 BR lamp, 7 PL +5V, 8 GY throttle, 9 WH brake, 10 OR)
SPLIT_FITTED = {("DISP1", "M1"), ("DISP2", "M2"), ("DISP3", "M3"), ("DISP4", "M4"), ("DISP5", "M5"), ("DISP6", "M9"),
                ("5V_DRV2", "M7"), ("GND_DRV2", "M3"), ("THR2_OUT", "M8"), ("BRK_L_IN", "M9"), ("BRK_R_IN", "M9")}
group("Jumper matrix: JP<output><main pin>, pin 1 = main cable conductor, pin 2 = output line, 0603 hand-solder pads")
for j, (o, _) in enumerate(SPLIT_OUT):
    for i, m in enumerate(SPLIT_MAIN):
        ref = "JP%d%02d" % (j + 1, i + 1)
        if (o, m) in SPLIT_FITTED:
            JP0R(ref, m, o)
        else:
            part(ref, "Jumper:SolderJumper_2_Open", "OPEN", FP["SJ"], {"1": m, "2": o}, jumper="open")

# ============================================================ project library
# new symbol name -> (source lib_id, footprint name, LCSC, MPN, manufacturer)
LIBSPEC = {
    "R": ("Device:R", "R_0603_1608Metric", "", "", ""),
    "C": ("Device:C", "C_0603_1608Metric", "", "", ""),
    "SMF6.0A": ("Device:D_Zener", "D_SMF", "C2857264", "SMF6.0A", "TVS 200W 6V unidirectional"),
    "SS34": ("Device:D_Schottky", "D_SMA", "C8678", "SS34", "Schottky 40V 3A"),
    "1N4148W": ("Diode:1N4148W", "D_SOD-123", "C81598", "1N4148W", ""),
    "SMD1206B110TFT": ("Device:Polyfuse_Small", "Fuse_1206_3216Metric", "C269119", "SMD1206B110TFT", "PTC resettable fuse 1.1A hold / 2.2A trip"),
    "LED_Red_0603": ("Device:LED", "LED_0603_1608Metric", "C2286", "KT-0603R", "Red LED 0603"),
    "TS-1187A": ("Switch:SW_Push", "SW_Push_1P1T_XKB_TS-1187A", "C318884", "TS-1187A-B-A-B", "Tactile switch 5.1x5.1mm"),
    "LMV358IDR": ("Amplifier_Operational:LMV358", "SOIC-8_3.9x4.9mm_P1.27mm", "C63813", "LMV358IDR", ""),
    "ME6211C33M5G": ("Regulator_Linear:ME6211C33M5", "SOT-23-5", "C82942", "ME6211C33M5G-N", ""),
    "USBLC6-2SC6": ("Power_Protection:USBLC6-2SC6", "SOT-23-6", "C2827654", "USBLC6-2SC6", ""),
    "TYPE-C-31-D-06": ("Connector:USB_C_Receptacle_USB2.0_16P", "USB_C_Receptacle_HRO_TYPE-C-31-D-06_Vertical",
                       "C2689964", "TYPE-C-31-D-06", "USB-C 2.0 receptacle, 16 pin, vertical (board-perpendicular), SMD"),
    "MMC5603NJ": ("Sensor_Magnetic:MMC5633NJL", "WLP-4_0.83x0.83mm_P0.4mm", "C404328", "MMC5603NJ",
                  "3-axis AMR magnetometer, +-30 G, I2C (0x30), WLP-4 0.8x0.8mm"),
    "ESP32-C6-MINI-1-N4": ("RF_Module:ESP32-C6-MINI-1", "ESP32-C6-MINI-1", "C5736265", "ESP32-C6-MINI-1-N4", ""),
    "LSM6DS3TR-C": ("Sensor_Motion:LSM6DS3", "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y", "C967633", "LSM6DS3TR-C",
                    "6-axis IMU (accelerometer + gyroscope), I2C/SPI"),
    "BMP581": ("pas2throttle:BMP581", "BMP581", "C5362283", "BMP581", ""),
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
    "Conn_01x05": ("Connector_Generic:Conn_01x05", "PinHeader_1x05_P2.54mm_Vertical", "", "", ""),
    "MountingHole": ("Mechanical:MountingHole", "MountingHole_3.2mm_M3", "", "", ""),
}
_SRC2NEW = {v[0]: k for k, v in LIBSPEC.items()}
for _p in PARTS:
    if _p["lib_id"].startswith("power:"):
        continue
    _p["src_lib_id"] = _p["lib_id"] if _p["lib_id"] != "pas2throttle:BMP581" else None
    _p["lib_id"] = "pas2throttle:" + _SRC2NEW[_p["lib_id"]]
    if _p["fp"]:
        _p["fp"] = "pas2throttle:" + _p["fp"].split(":")[1]
