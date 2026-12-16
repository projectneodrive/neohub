# neohub

Part of [Project Neodrive](https://github.com/projectneodrive).

Board that sits between an e-bike's rider controls, its display and one or two motor controllers ("drivers"). Each
driver's main cable lands on its own 10-pin terminal. The board runs from the drivers' 5 V supply, drives their
throttle and brake wires, and talks to both drivers and to the display over serial lines. Which wire is which is set
in firmware: there is no jumper matrix.

| Top | Bottom |
|---|---|
| ![3D render, top side](exports/neohub_3d_top.png) | ![3D render, bottom side](exports/neohub_3d_bottom.png) |

## Features

- **PAS to throttle:** reads a 3-wire or 4-wire (quadrature) pedal-assist sensor and outputs a throttle voltage that
  follows the cadence. Two brake inputs.
- **Two drivers (torque vectoring):** one per hub motor. An analog joystick, two throttles or a potentiometer sets
  the left/right speed difference.
- **Driver and display wiring:** each driver connects with all 10 wires of a Bafang-style main cable (or the separate
  plugs of a generic controller). The board outputs throttle and brake to each driver, reads each driver's battery
  voltage, and has 4 serial/aux lines per driver and 3 for the display. The ESP32 can sniff the display ↔ driver
  UART, or stand in between as a gateway.
- **CAN bus:** TCAN3403 transceiver on its own terminal, survives a bus wire shorted to the battery (±58 V).
- **Sensors:** LSM6DS3TR-C IMU, BMP581 barometer, MMC5603NJ magnetometer.
- **MCU:** ESP32-S3-MINI-1-N8, programmed from the Arduino IDE over USB-C.
- **Assembly:** every part has an LCSC number, for JLCPCB assembly. About $14 per assembled board at 100 pieces.
- **Board:** 70 × 80 mm, 4 layers, all parts on the top side.

Status: v0.1, schematic and layout done, not built yet. ERC and DRC: 0 errors, 0 warnings, schematic parity clean,
no check ignored.

## Repository

| Path | Content |
|---|---|
| `neohub.kicad_pro` / `.kicad_sch` / `.kicad_pcb` / `.kicad_dru` | KiCad 10 project. The root sheet holds the design notes and pin map. |
| `power`, `mcu`, `drivers`, `inputs`, `sensors` `.kicad_sch` | Sub-sheets |
| `Libs/` | Self-contained project library: symbols, footprints, 3D models |
| `Datasheets/` | Datasheet of every non-generic part |
| `tools/generator/` | Python scripts that generate the schematic, library and layout (see its README) |
| `scripts/export.sh` | Builds everything in `exports/` |
| `exports/` | Generated: schematic PDF, ERC/DRC reports, netlist, layout PDF, JLCPCB files, STEP, renders |

The KiCad files are generated: `tools/generator/design.py` is the netlist source and `placement.py` the layout
source. Change those and regenerate. If you edit the KiCad files by hand instead, stop using the scripts, because
they overwrite the files.

**CI** (`.github/workflows/export.yml`): on every push that touches the design, KiCad 10 runs `scripts/export.sh`.
The job fails on ERC or DRC errors and commits the exports back to the branch. To run it locally on Windows (Git
Bash): `KICAD_CLI="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe" PYTHON=python scripts/export.sh`.

## Connectors

All connectors are 3.5 mm screw terminals (DORABO DB125-3.5), so the board can go in a case filled with potting
resin. The pin names are printed on the bottom silkscreen.

| Ref | Name | Pins | Note |
|---|---|---|---|
| J1 | DRV_L | BAT, KEY, GND, S1, S2, S3, 5V, THR, BRK, S4 | Left driver, Bafang main-cable order. Powers the board. |
| J2 | DRV_R | BAT, KEY, GND, S1, S2, S3, 5V, THR, BRK, S4 | Right driver, same pinout (optional) |
| J11 | DISPLAY | BAT, KEY, GND, S1, S2, S3 | Display, Bafang display order |
| J3 | PAS | 5V, GND, A, B | 3-wire PAS: leave B open. 4-wire (quadrature) PAS: A + B. |
| J4 / J5 | THROTTLE_A / _B | 5V, GND, SIG | Hall throttle, joystick X / Y or potentiometer, 0–5 V |
| J6 / J7 | BRAKE_L / _R | 5V, GND, SIG | Brake switch to GND or 3-wire hall brake sensor |
| J8 | USB-C (vertical) | – | Programming, debug, 5 V from a charger or PC |
| J12 | CAN | CANH, CANL, GND | Not isolated. 120 Ω termination: bridge JP13. |

The 5V on the accessory terminals (J3–J7) is **+5V_SENS**: the board's +5V through a 300 mA PTC, plus a TVS. It
limits a shorted accessory cable. On a driver's weak 5 V supply the ESP32 may still reset before the PTC trips.

### I/O jumpers JP1–JP8

Each input and throttle output reaches its ESP32 pin through a fitted 0R (0603, hand-solder pads). Remove it to free
the ESP32 pin; the protection stays on the connector side.

| Jumper | Function | Jumper | Function |
|---|---|---|---|
| JP1 | PAS_A (IO11) | JP5 | AN1 (IO1) |
| JP2 | PAS_B (IO12) | JP6 | AN2 (IO2) |
| JP3 | BRAKE_L (IO13) | JP7 | THROTTLE_L PWM (IO45) |
| JP4 | BRAKE_R (IO14) | JP8 | THROTTLE_R PWM (IO46) |

## Driver and display connections

| Pin | J1 / J2 driver | Bafang 1T4 wire | J11 display | Bafang display wire |
|---|---|---|---|---|
| 1 | BAT | RD power | BAT | RD |
| 2 | KEY | BL key (power lock) | KEY | BL |
| 3 | GND | BK | GND | BK |
| 4 | S1 | GR display | S1 | GR |
| 5 | S2 | YL display | S2 | YL |
| 6 | S3 | BR lamp | S3 | WH |
| 7 | 5V | PL +5V | | |
| 8 | THR | GY throttle | | |
| 9 | BRK | WH brake | | |
| 10 | S4 | OR reverse | | |

A Bafang main cable is wired straight in, pin 1 to 10. For a generic controller, wire each plug's conductors to the
matching pin names. The fixed pins are BAT, KEY, GND, 5V, THR and BRK; anything else (TX, RX, speed signal,
cruise, reverse, …) goes on any free S line.

- **5V:** the driver's throttle supply powers the board through a diode-OR (SS34).
- **GND:** each driver's ground reaches board ground through a 1 A / 63 V fuse (F301 / F302). It blows if a driver
  loses its own battery negative and its current tries to return through the cable and the board. **Use one battery
  for both drivers, or join the negatives of both packs with a real cable.**
- **THR:** throttle output, 0 to about 4.5 V (PWM → 2nd-order RC → op-amp with gain 1.5).
- **BRK:** low-level brake output: a 2N7002 pulls the driver's brake wire to GND.
- **BAT:** battery voltage of that driver, read through a 330k / 10k divider (100 V → 2.94 V). It also feeds the
  display.
- **S1 … S4 (driver), S1 … S3 (display):** universal 5 V lines. Each has an SMF6.0A TVS, a 4k7 pull-up to that
  cable's 5V and a 2N7002 bidirectional level shifter. The ESP32 pin can be a UART TX or RX, an input, or an
  open-drain output.

### Display, sniffing and gateway

Bafang displays are UART masters (1200 baud on most models). The display's S lines and each driver's S lines are
separate nets: every byte goes through the ESP32. The firmware either copies display ↔ driver L bytes unchanged
(transparent relay, with logging) or talks to each driver itself and merges both drivers' replies into one display
frame (gateway). Either way, the display only works while the firmware runs.

The ESP32-S3 has 3 hardware UARTs, and the GPIO matrix can put any of them on any S line.

### Brake logic

```
 lever L (J6) ── protection ── IO13 ─┐                ┌─ IO17 ── 2N7002 Q301 ── BRK driver L (J1 pin 9)
                                     ├─ firmware ─────┤
 lever R (J7) ── protection ── IO14 ─┘                └─ IO18 ── 2N7002 Q302 ── BRK driver R (J2 pin 9)

 option (not fitted): D306 / D308 BAT54A, lever L or lever R ──|<── BRK of that driver
```

- The firmware decides which lever brakes which driver: both levers both motors, or one lever per motor.
- A 100k pull-down holds each 2N7002 off while the ESP32 boots. In reset, the throttle outputs fall to 0 V.
- D306 / D308 (not fitted): fitted, either lever pulls that driver's BRK low directly, without the firmware.

### Display power jumpers JP9–JP12

| Jumper | Factory | Connects |
|---|---|---|
| JP9 | 0R fitted | display BAT ← driver L BAT |
| JP10 | open | display BAT ← driver R BAT (bridge it and remove JP9 to power the display from R) |
| JP11 | 0R fitted | display KEY → driver L KEY |
| JP12 | 0R fitted | display KEY → driver R KEY: one power button switches both drivers on |

BAT and KEY carry battery voltage (36–60 V). They only reach the 0R jumpers, the 330k dividers and the display
terminal, never a 5 V part.

### Wiring cautions

- **Check every wire with a meter before connecting.** A battery-voltage wire on an S, THR or BRK pin destroys the
  parts behind it.
- **Lamp wire (Bafang BR on pin 6)** carries 6 V or 12 V and can source current: leave it disconnected unless it is
  a 5 V signal.

## CAN bus

```
 IO26 (TWAI TX) ── TXD ┐                 ┌ CANH ──┬───────────── J12 pin 1 CANH
 IO48 (TWAI RX) ── RXD ┤  TCAN3403-Q1    │        JP13 (open) + 120R
 +3V3 ─ VCC, VIO ──────┤  TSOT-23-8      │        │
 GND ── STB (normal) ──┘                 └ CANL ──┴───────────── J12 pin 2 CANL
                                                    GND ──────── J12 pin 3 GND
```

- **Not isolated:** the board's GND is already the battery negative, through the driver cables.
- **Protection is the transceiver:** bus pins rated ±58 V DC, ±30 V common mode, ISO 10605 ±8 kV ESD, TXD dominant
  time-out. There is no bus TVS on purpose: a TVS that clamps below 58 V would burn on a battery short, the one fault
  the transceiver survives alone. On 14S packs (58.8 V full) keep CAN wires away from BAT+.
- **Termination:** bridge JP13 only when this board is at one end of the bus. Use a twisted pair and run GND with it.
- **Firmware:** ESP32 TWAI driver, TX = IO26, RX = IO48, classic CAN up to 1 Mbit/s. IO26 is free only on the N8
  module (no PSRAM).

## Power

```
5V driver L ──SS34──┐
5V driver R ──SS34──┼── +5V ──ME6211── +3V3 ── ESP32-S3, sensors, CAN
USB VBUS    ──SS34──┘    │
                         └── PTC 300 mA ── +5V_SENS ── PAS, brakes, throttles
```

- No source back-feeds another: plugging USB in while the drivers are powered is safe.
- Consumption: about 30–45 mA with the radio off; BLE adds 10–20 mA on average. Wi-Fi TX peaks reach about 350 mA,
  more than a driver's 5V throttle supply (often 50–200 mA) can give: use BLE on driver power and Wi-Fi only on USB
  (`VBUS_SENSE`).
- ADC dividers report +5V, both driver 5V supplies, VBUS and both battery voltages, so the firmware can tell which
  sources are present.

## PCB layout

| Layer | Use |
|---|---|
| F.Cu | Components, short fanout stubs (pad → via), GND pour |
| In1.Cu | Signals and supplies, horizontal tracks only |
| In2.Cu | Signals and supplies, vertical tracks only |
| B.Cu | GND pour, silkscreen with pin names, notes and logos |

- **Placement:** terminals edge to edge on all four sides (J4–J7 top, J1 + J3 bottom, J11 + J2 right, J12 left).
  ESP32-S3 module on the left edge, antenna on the edge, with no copper on any layer between the antenna block and
  the board edge. USB-C next to the module. Sensors below it.
- **Battery-voltage clearance:** BAT and KEY copper keeps 0.6 mm from every other net on the outer layers (IPC-2221B,
  51–100 V, uncoated), so the board is safe before potting. Inner layers use the 0.15 mm board rule. The rule lives in
  `neohub.kicad_dru`, so DRC and the zone fill follow it.
- **Strict XY routing:** every SMD pad gets a via, every change of direction is a via (about 1 200 vias). The two
  GND pours are tied by the GND pad vias; there are no separate stitching vias.
- **Track widths:** 0.8 mm for +5V, driver 5V / GND and BAT / KEY; 0.5 mm for +3V3, VBUS, +5V_SENS; 0.2 mm for
  signals.
- **Magnetometer:** no supply track within 3.5 mm.

### Case

- Fits a generic IP65 ABS box of the **120 × 120 mm class** (at least about 100 × 115 mm inside, 75 mm deep for
  potting), with 9 M12 cable glands spread along the walls at 20 mm pitch.
- **Mounting:** 4 × M3 holes at (4, 4), (66, 4), (4, 76) and (66, 76) mm.
- **Breather vent:** fit an M12 ePTFE vent, otherwise the sealed box turns the barometer into a thermometer. When
  potting, mask the BMP581, the USB-C connector, the buttons and the antenna.

## Signal chains

- **Digital inputs** (PAS, brakes): SMF6.0A TVS → 2k2 pull-up to +5V_SENS → 10k / 20k divider (5 V → 3.33 V) +
  10 nF (fc = 2.4 kHz) → 1N4148W clamp to 3V3 → ESP32. Works with open-collector hall sensors and plain switches.
- **Analog inputs:** TVS → 10k / 15k divider (5 V → 3.0 V) → 100 nF (fc = 265 Hz) → clamp → ESP32 ADC. An open
  input reads 0 V.
- **Throttle outputs:** 20 kHz PWM → 10k pull-down (0 V during boot) → 2× RC 10k / 100 nF → LMV358, gain 1.5 →
  220R → TVS → connector.

## ESP32-S3 pin map

| GPIO | Function | GPIO | Function |
|---|---|---|---|
| IO0 | BOOT button (strapping, pulled up) | IO19 / IO20 | USB D- / D+ |
| IO1 | AN1 (throttle A / joystick X) | IO26 / IO48 | CAN TX / RX (TWAI) |
| IO2 | AN2 (throttle B / joystick Y) | IO33 … IO36 | Driver L S1 … S4 |
| IO3 | V5_SENSE | IO37 … IO40 | Driver R S1 … S4 |
| IO4 / IO5 | DRV1_SENSE / DRV2_SENSE (driver 5V) | IO41 / IO42 / IO47 | Display S1 / S2 / S3 |
| IO6 | VBUS_SENSE | IO21, IO43, IO44 | Not connected |
| IO7 / IO8 | Battery voltage driver L / R | IO45 / IO46 | THROTTLE_L / THROTTLE_R PWM (strapping, 10k pull-down) |
| IO9 | IMU INT1 | IO17 / IO18 | Brake out L / R (2N7002) |
| IO10 | Status LED | | |
| IO11 / IO12 | PAS_A / PAS_B | | |
| IO13 / IO14 | BRAKE lever L / R | | |
| IO15 / IO16 | I2C SDA / SCL | | |

All analog inputs (IO1–IO8) are on ADC1, which keeps working while the radio is on. IO45 and IO46 must be low at
reset: the throttle PWM pull-downs hold them there.

I2C addresses: LSM6DS3TR-C at `0x6A`, BMP581 at `0x46`, MMC5603NJ at `0x30`. Calibrate the magnetometer on the bike:
hub motors and battery cables disturb it.

## Programming (Arduino IDE)

1. Install the **esp32** board package by Espressif (Boards Manager).
2. Select **ESP32S3 Dev Module** and set **USB CDC On Boot: Enabled** (and **USB Mode: Hardware CDC and JTAG**).
3. Plug in USB-C, select the port, and click Upload.
4. If a sketch has broken USB: hold **BOOT**, tap **RESET**, release BOOT, then upload again.

## Manufacturing (JLCPCB)

- Order as a **4-layer** board, 1.6 mm, JLC04161H-7628 stack-up, 1 oz outer / 0.5 oz inner copper. Rules used:
  0.15 mm clearance, 0.2 mm tracks, 0.5 / 0.3 mm tented vias: no extra fee.
- Upload `exports/fabrication/neohub_gerbers.zip`, `neohub_bom_jlc.csv` and `neohub_cpl_jlc.csv`. Check part
  rotations in the JLC preview; add corrections to `ROT_FIX` in `scripts/jlc_cpl.py` if needed.
- 16 parts are JLC *extended* parts (a loading fee per order each). The screw terminals and USB-C are through-hole
  and need JLC's THT assembly option.
- Check the stock of the ESP32-S3-MINI-1-N8 (C2913206) and of the 10-pin terminal (C5184956) before ordering.

## Cost

Per board in USD, approximate (live JLC prices of December 2026, including minimum quantities and attrition; PCB and
shipping to Europe are estimates). VAT, duty, potting resin and the drivers are not included.

| Item | 5 pcs | 10 pcs | 20 pcs | 50 pcs | 100 pcs | 1000 pcs |
|---|---:|---:|---:|---:|---:|---:|
| Parts | 14.84 | 13.10 | 12.94 | 11.34 | 10.13 | 8.72 |
| JLC assembly fees ($62 per order) | 12.47 | 6.23 | 3.12 | 1.25 | 0.62 | 0.06 |
| Solder joints | 1.71 | 1.71 | 1.71 | 1.71 | 1.71 | 1.71 |
| Bare 4-layer PCB | 3.00 | 2.00 | 1.50 | 1.10 | 0.90 | 0.60 |
| Shipping to Europe | 4.00 | 2.20 | 1.25 | 0.70 | 0.55 | 0.30 |
| **Assembled board, delivered** | **36.02** | **25.24** | **20.52** | **16.10** | **13.91** | **11.39** |
| Enclosure kit (box, glands, vent, 5 pigtails) | 15.85 | 14.55 | 13.45 | 12.05 | 11.03 | 8.65 |
| **Board + kit** | **51.87** | **39.79** | **33.97** | **28.15** | **24.94** | **20.04** |

Small runs pay mostly for fixed fees. Leaving the three sensors unfitted saves $2.3–3.9 per board plus $9.21 per
order.

## Library notes

- ESP32-S3-MINI-1 footprint and 3D model: Espressif's official ones. BMP581: from the VELION library. Vertical USB-C:
  drawn from the HRO drawing (box 3D model).
- `Libs/power.kicad_sym` copies the KiCad power symbols, so ERC is clean on a KiCad without the stock libraries.
- Board-mount Higo / Julet connectors are not in the LCSC catalogue, so v0.1 uses screw terminals in a potted case.

## License

See [LICENSE](LICENSE).
