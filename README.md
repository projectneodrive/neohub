# pas2throttle

Board that goes between the sensors of an e-bike and one or two motor controllers ("drivers"). It runs from the 5 V
throttle supply of the drivers and outputs their throttle signal.

| Top | Bottom |
|---|---|
| ![3D render, top side](exports/pas2throttle_3d_top.png) | ![3D render, bottom side](exports/pas2throttle_3d_bottom.png) |

## Features

- PAS to throttle: reads a 3-wire or 4-wire (quadrature) pedal-assist sensor and outputs a throttle voltage that
  follows the cadence. Intended for drivers that treat the throttle as on/off. Two brake inputs cut the throttle.
- Torque vectoring: two drivers, one per hub motor. An analog joystick, two throttles or a potentiometer sets the
  left/right speed difference.
- Sensors: LSM6DS3TR-C 6-axis IMU, BMP581 barometer, MMC5603NJ 3-axis magnetometer.
- MCU: ESP32-C6, programmed from the Arduino IDE over USB-C (built-in USB Serial/JTAG).
- Assembly: every part has an LCSC number, for JLCPCB assembly. Parts cost about $11 per board.
- Cable splitter (branch `splitter` only): replaces a Bafang-style 1T4 splitter cable, see
  [Cable splitter](#cable-splitter-branch-splitter). Board size is 70 × 75 mm on `splitter`, 110 × 54 mm on `main`.

Status: v0.1, schematic and 4-layer layout done, not built yet. ERC and DRC: 0 errors, 0 warnings, 0 unconnected,
schematic parity clean, no check set to ignore.

## Repository

| Path | Content |
|---|---|
| `pas2throttle.kicad_pro` / `.kicad_sch` | KiCad 10 project. The root sheet holds the block diagram, design notes and pin map. |
| `pas2throttle.kicad_pcb` | 70 × 75 mm, 4-layer board (see [PCB layout](#pcb-layout)) |
| `power.kicad_sch` | USB-C, the 5V diode-OR of the drivers and USB, the 3.3V LDO, the fused sensor 5V and supply monitoring |
| `mcu.kicad_sch` | ESP32-C6-MINI-1, RESET/BOOT buttons, LEDs, UART/expansion header (not fitted), mounting holes |
| `drivers.kicad_sch` | The two driver connectors: 5V in, throttle out (PWM → 2nd-order RC → x1.5 op-amp) |
| `inputs.kicad_sch` | Protected inputs: PAS A/B, brake L/R, analog 1/2 |
| `sensors.kicad_sch` | IMU + barometer + magnetometer on I2C |
| `splitter.kicad_sch` | Main cable (10 wires) → 130-position jumper matrix (11 fitted with 0R) → display terminal / driver R / brake / throttle inputs |
| `Libs/` | Self-contained project library: `pas2throttle.kicad_sym`, `pas2throttle.pretty/`, `3dshapes/` |
| `Datasheets/` | Datasheet of every non-generic part (see [Datasheets/README.md](Datasheets/README.md)) |
| `scripts/export.sh` | Builds everything in `exports/` (used by CI, also runs locally) |
| `scripts/jlc_cpl.py` | KiCad position file → JLCPCB CPL |
| `exports/` | Generated: schematic PDF, ERC + DRC reports, netlist, layout PDF, `fabrication/` (JLC BOM, gerbers, CPL), STEP, renders |

### CI (`.github/workflows/export.yml`)

On every push that touches the design, KiCad 10 runs on `ubuntu-24.04` and produces:

- **Always:** schematic PDF, ERC report (the job fails on ERC *errors*), netlist, and the JLCPCB BOM
  (`Comment, Designator, Footprint, LCSC`).
- **Board:** DRC with schematic parity (the job fails on DRC *errors*), layout PDF (one page per copper layer),
  4-layer gerbers + drill zip, JLCPCB CPL (placement), STEP, and top/bottom 3D renders.

The results are committed back to the branch and attached to the run as an artifact (on pull requests: artifact only).

To run it locally on Windows (Git Bash):
`KICAD_CLI="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe" PYTHON=python scripts/export.sh`.

## Connectors

All connectors are 3.5 mm screw terminals (DORABO DB125-3.5: C466971 / C2757925 / C5290323 / C5184956), so the
board can go in a case filled with potting resin.

| Ref | Name | Pins | Note |
|---|---|---|---|
| J1 | DRV_L | 5V, GND, THR | From/to the left driver's throttle connector. The board takes its 5V from here. |
| J2 | DRV_R | 5V, GND, THR | Same for the right driver (optional) |
| J3 | PAS | 5V, GND, A, B | 3-wire PAS: leave B open. 4-wire (quadrature) PAS: A + B. |
| J4 / J5 | THROTTLE_A / _B | 5V, GND, SIG | Hall throttle, joystick X / Y or potentiometer, 0–5 V |
| J6 / J7 | BRAKE_L / _R | 5V, GND, SIG | Brake switch to GND or 3-wire hall brake sensor |
| J8 | USB-C (vertical) | – | Programming, debug and 5V from a charger or PC. Plugged from above, lid open. |
| J9 | EXP (not fitted) | 3V3, U0TXD, U0RXD, IO2, GND | 2.54 mm header |
| J10 | MAIN | M1 … M10 | Splitter: the 10-wire main cable from the controller (any wire order) |
| J11 | DISPLAY | D1 … D6 | Splitter: 6-wire display cable (or any 6-wire accessory), pass-through |

The 5V on the accessory terminals is **+5V_SENS**: a 1.1 A PTC plus TVS after the diode-OR. It provides
**≥ 500 mA** for the PAS, brakes and throttles. A shorted accessory cable trips the PTC without resetting the ESP32.

The pin names of every terminal are printed on the **bottom** silkscreen (the terminals sit edge to edge, so there is
no room between them on the top side).

### I/O jumpers JP1–JP8

Each function reaches its ESP32 pin through a **0R resistor** (0603, hand-solder pads, fitted by JLC). Remove it to
disconnect the ESP32 from that function, for example to pass a signal through the splitter without the board loading
it, or to re-use the GPIO through a wire soldered on the ESP32 side pad.

| Jumper | Function | Jumper | Function |
|---|---|---|---|
| JP1 | PAS_A (IO18) | JP5 | AN1 (IO0) |
| JP2 | PAS_B (IO19) | JP6 | AN2 (IO1) |
| JP3 | BRAKE_L (IO20) | JP7 | THROTTLE_L PWM (IO22) |
| JP4 | BRAKE_R (IO21) | JP8 | THROTTLE_R PWM (IO23) |

They sit in a column at x = 29.5 mm, next to the USB-C connector. The protection cell (divider, filter, clamp) stays
on the connector side, so a removed 0R leaves the terminal protected.

## Power

```
5V driver L ──SS34──┐
5V driver R ──SS34──┼── +5V (100µF + 2×22µF) ──ME6211── +3V3 (22µF + 100µF, 22µF at the module) ── ESP32-C6, IMU, baro
USB VBUS    ──SS34──┘          │
                               └── PTC 1.1 A ── +5V_SENS ── PAS, brakes, throttles
```

- The diode-OR means no source ever back-feeds another. Plugging USB in while the drivers are powered is safe.
- Consumption: about 25–35 mA with the radio off, and BLE adds about 10–20 mA on average.
  - Wi-Fi TX draws up to about 380 mA for the whole length of a frame (2–12 ms at 802.11b rates). The bulk caps only
    bridge about 0.2–0.5 ms of that, and a driver's 5V throttle supply is often only 50–200 mA.
  - BLE at 0 dBm peaks at about 130 mA, and each packet is far shorter.
  - **Recommendation:** use BLE at 0 dBm when running on driver power, and enable Wi-Fi only when `VBUS_SENSE` sees
    USB.
- The four ADC dividers (22k/10k) report the +5V rail, both driver 5V supplies and VBUS. The firmware can tell which
  sources are present and detect a missing driver.
- Each driver's GND reaches board GND through a 1.1 A PTC. A ground-loop current between the two controllers
  therefore cannot flow through this board.

## PCB layout

70 × 75 mm, 4 layers. Every part, including the splitter jumper matrix, is on the top side: JLC assembles one side
only.

| Layer | Use |
|---|---|
| F.Cu | Components, short orthogonal fanout stubs (pad → via), **GND pour** |
| In1.Cu | Signals and supplies, **horizontal (X) tracks only** |
| In2.Cu | Signals and supplies, **vertical (Y) tracks only** |
| B.Cu | **GND pour**; the silkscreen carries the pin names, notes, the Project Neodrive logo and the open hardware logo |

```
 H1  [J4 THR A][J5 THR B][J6 BRK L][J7 BRK R]   J11 DISPLAY (D6 … D1)  H2      top edge
 RESET  ── input protection cells ──             │
 BOOT                                            │
 ┌──────┐ USB-C  JP1   power strip               ┘
 │ESP32 │ (J8)   …     ┌──────────────────────┐  ┐
 │  C6  │        JP8   │ jumper matrix        │  │ J10 MAIN
 └──────┘              │ 13 columns × 10 rows │  │ (M10 at the top,
  IMU baro mag         │ (0603 pads, top)     │  │  M1 at the bottom)
  LEDs, EXP     op-amp └──────────────────────┘  ┘
 H3  [J1 DRV L][J3  PAS  ][J2 DRV R]                       H4      bottom edge
```

- **Compact placement.**
  - The terminals sit edge to edge. Top edge: J4–J7, centres at x = 18.75, 30.75, 42.75 and 54.75 mm (12 mm
    pitch). Bottom edge: J1, J3 and J2, centres at x = 13.25, 27.25 and 40.75 mm. Right edge: J11 DISPLAY (pins
    at y = 10.5–28 mm) and J10 MAIN (pins at y = 33.5–65 mm).
  - ESP32-C6 module on the left edge, antenna towards the edge. Its keep-out (no copper, no via, on all layers) is
    respected.
  - USB-C (vertical) just right of the module, away from every terminal, so no cable lies over it.
  - IMU, barometer and magnetometer just below the module.
- **Strict XY routing.**
  - Every SMD pad gets a via, every GND pad gets its own via to the planes, and every change of direction is a via.
  - About 1 080 vias in total, 260 of them in the splitter matrix. There are **no GND stitching vias**: the two GND
    pours are tied only by the 98 GND pad vias.
  - In1 sits against the F.Cu GND and In2 against the B.Cu GND, so every track has a reference plane next to it.
- **Track widths.**
  - 0.8 mm (about 1 A on 0.5 oz inner copper): +5V, 5V_DRV1/2, GND_DRV1/2, splitter lines M1–M10 and D1–D6.
  - 0.5 mm: +3V3, VBUS, +5V_SENS.
  - 0.2 mm: signals.
  - Supply tracks narrow to 0.2 mm only in the last 2 mm before a fine-pitch pad.
- **Magnetometer:** no supply or splitter track within 3.5 mm, and the matrix starts 25 mm away.
- The layout is generated by scripts in the design notes. To change it by hand, edit it in KiCad as usual: DRC and
  parity checks run in CI.

### Case, glands and cable routing

The 70 × 75 mm board fits a generic IP65 ABS box of the **120 × 120 mm class** (at least about 100 × 115 mm inside,
75 mm deep for potting). It needs **9 M12 cable glands** plus the vent, and 10 cm Higo / Julet extension stubs.

- **Glands no longer sit in front of their terminal.** The terminals are 12 mm apart and an M12 gland nut needs about
  18–20 mm. Spread the glands along the wall at 20 mm pitch and let the wires fan in to the terminals:
  - top wall: 4 glands for J4–J7 (throttles and brakes);
  - bottom wall: 3 glands for J1, J3 and J2 (drivers and PAS);
  - right wall: 2 glands for J10 MAIN and J11 DISPLAY.
- **Leave 15–20 mm** between each terminal edge and its wall, for the gland nut and the wire bend. The left wall has no
  gland: put the vent there.
- **USB-C** is in front of the ESP32, on the left half where no cable lies. Open the lid to program.
- **Mounting:** 4 × M3 holes at (4, 4), (66, 4), (4, 71) and (66, 71) mm, a 62 × 67 mm pattern. These positions
  are provisional: move them to match the bosses of the actual box, or use stick-on standoffs.
- **Breather vent (10th hole).** It changes nothing on the PCB, so it needs no position on the board.
  - Fit an M12 ePTFE vent in any wall, facing sideways or down, away from direct spray (for example the left wall).
  - Without it, a sealed box turns the barometer into a thermometer: 10 °C ≈ 34 hPa ≈ 280 m of fake altitude.
  - If the box is potted, do not cover the BMP581: mask it before pouring.

## Cable splitter (branch `splitter`)

The board can replace a Bafang-style "1T4" splitter cable. In that cable, the controller's 10-wire main cable fans
out to the display, the throttle and two e-brake plugs. Here, the main cable lands on **J10** and the display on
**J11**. The board's own driver R / throttle / brake terminals are the other outputs. A **matrix of 130 jumper
positions** on the top side connects any of the 10 main conductors to any output line. You choose the pin order of
each cable when you wire the screw terminals.

Each position is a 0603 footprint with hand-solder pads (0.85 mm gap). Close it with a solder blob or a 0R resistor;
open it again with solder wick or by removing the 0R.

| Output column (top silkscreen) | Net | Goes to |
|---|---|---|
| D1 … D6 | DISP1–6 | J11 DISPLAY pins 1–6 (pure pass-through) |
| 5V R / GND R | 5V_DRV2 / GND_DRV2 | J2 DRV_R pins 1–2: the main cable can power the board (controller 5V) |
| THR R | THR2_OUT | J2 DRV_R pin 3: the board drives the controller's throttle wire |
| BRK L / BRK R | BRK_L_IN / BRK_R_IN | J6 / J7 SW pin: the brake lever there brakes the controller **and** is read by the ESP32 |
| AN1 / AN2 | AN1_IN / AN2_IN | J4 / J5 SIG pin: read a main-cable signal, or pass a throttle through |

- **Jumper names:** `JP<column><main pin>`, with columns numbered left to right: AN1 = 1 … 5V R = 7, D6 = 8 … D1 = 13.
  JP1301 = D1 ← M1. On the board the rows are labelled M1–M10 at the left of the matrix and the columns above it, with
  two-letter codes: A1, A2 (analog), BL, BR (brakes), TH (throttle R), GN (GND R), 5V (5V R), D6 … D1 (display). The
  legend is repeated on the bottom silkscreen.
- **Bridging:** bridge **one jumper per output you use**. A main conductor may feed several outputs (several jumpers in
  its row), but never bridge two main conductors onto the same output.
- **Factory fit: Bafang 1T4, J10 wired in cable order (1 RD power … 10 OR).** JLC fits a 0R at these 11 positions
  (all 19 0R of the board are C21189, a basic part):
  - display JP1301, JP1202, JP1103, JP1004, JP905, JP809;
  - board power JP707 (PL +5V) and JP603 (BK GND);
  - throttle out JP508 (GY);
  - both brake levers JP309 and JP409 (WH brake).
  - Lamp (M6) and reverse (M10) stay open.
- **Main cable voltage.** The main cable carries **battery voltage** on the display power wire (36–60 V). A jumper from
  a battery wire to 5V R, THR R, BRK or AN destroys the 5 V / 3.3 V parts. Check every main-cable wire with a meter
  before bridging. **The factory 0Rs assume the Bafang order above:** if your main cable is wired differently, remove
  them before the first power-up.
- **Clearance.** The open jumpers have 0.85 mm gaps and the matrix runs on inner layers. That is fine for 60 V only
  once the board is **potted or conformal-coated**: a bare, wet board would track across the gaps.
- **Current.** Matrix lines are 0.8 mm on 0.5 oz inner copper, about 1 A: display power, lamp and signals only,
  never motor current.
- **Magnetometer.** The matrix starts 25 mm from the magnetometer. A lamp current of 0.5 A in a matrix line shifts it
  by about 0.04 G at most (earth field ≈ 0.5 G); the wires in the box matter as much. Calibrate with the lamp in the state
  you ride in.
- **Manufacturing.** The 119 open positions are bare copper (no paste, no BOM line, no CPL line). The 11 factory
  positions are ordinary 0R lines in the BOM and CPL.
- **Driver R.** The splitter re-uses the driver R channel (J2). In firmware, driver R is then the controller on the
  main cable. For two motors, the second controller goes on J1 DRV_L.

## Signal chains

- **Digital inputs** (PAS, brakes): SMF6.0A TVS → 2k2 pull-up to +5V_SENS → 10k series → 20k pull-down + 10 nF →
  1N4148W clamp to 3V3 → ESP32.
  - The 10k/20k divider brings 5 V down to 3.33 V; the filter corner is fc = 2.4 kHz.
  - Works with open-collector hall sensors and with plain switches.
- **Analog inputs:** TVS → 10k / 15k divider (5 V → 3.0 V full scale) → 100 nF (fc = 265 Hz) → clamp → ESP32 ADC.
  - An open input reads 0 V, which counts as "throttle closed".
- **Throttle outputs:** 20 kHz PWM → 10k pull-down (0 V during boot) → 2× RC 10k/100nF (159 Hz per stage) →
  LMV358 with gain 1.5 → 220R → TVS → connector. Output range is 0 to about 4.5 V.

This is the input-protection cell of the VELION mainboard, adapted to 5V accessories.

## ESP32-C6 pin map

| GPIO | Function | GPIO | Function |
|---|---|---|---|
| IO0 | AN1 (throttle A / joystick X) | IO12 | USB D- |
| IO1 | AN2 (throttle B / joystick Y) | IO13 | USB D+ |
| IO2 | EXP header | IO14 | I2C SDA |
| IO3 | V5_SENSE | IO15 | IMU INT1 |
| IO4 | DRV1_SENSE | IO16 / IO17 | UART0 TX / RX (EXP header) |
| IO5 | DRV2_SENSE | IO18 | PAS_A |
| IO6 | VBUS_SENSE | IO19 | PAS_B |
| IO7 | Status LED | IO20 / IO21 | BRAKE_L / BRAKE_R |
| IO8 | I2C SCL (strapping, pulled up) | IO22 / IO23 | THROTTLE_L / THROTTLE_R PWM |
| IO9 | BOOT button | | |

I2C addresses: LSM6DS3TR-C at `0x6A`, BMP581 at `0x46`, MMC5603NJ at `0x30`.

The magnetometer sits just below the ESP32, with no supply-current track within 3.5 mm. Hub motors, the battery
cables and the frame still disturb it: calibrate it on the bike, and treat heading as a hint, not a compass.

## Programming (Arduino IDE)

1. Install the **esp32** board package by Espressif (Boards Manager).
2. Select **ESP32C6 Dev Module** and set **USB CDC On Boot: Enabled**.
3. Plug in USB-C, select the port, and click Upload. The C6's built-in USB Serial/JTAG handles everything.
4. If a sketch has broken USB: hold **BOOT**, tap **RESET**, release BOOT, then upload again (ROM download mode).

## Manufacturing (JLCPCB)

- Every part has an `LCSC` field. `exports/fabrication/pas2throttle_bom_jlc.csv` is ready to upload.
- 11 parts are JLC *extended* parts, which cost a feeder fee per order. The rest are basic parts.
- The screw terminals are through-hole, so they need JLC's THT assembly option or hand soldering.
- The ESP32-C6-MINI-1-N4 (C5736265) is the most expensive part (~$4) and the one with the lowest stock: check it
  before ordering.
- Order as a **4-layer** board, 1.6 mm, standard JLC stack-up (JLC04161H-7628), 1 oz outer / 0.5 oz inner copper.
  - Rules used: 0.15 mm clearance, 0.2 mm signal tracks, vias 0.5 mm / 0.3 mm drill, tented.
  - All of these are within JLC's standard 4-layer capabilities, with no extra fee.
- Upload `pas2throttle_gerbers.zip`, then `pas2throttle_bom_jlc.csv` and `pas2throttle_cpl_jlc.csv`. Check part
  rotations in the JLC preview and add corrections to `ROT_FIX` in `scripts/jlc_cpl.py` if needed.

## Library notes

- The ESP32-C6-MINI-1 footprint and 3D model are Espressif's official ones (`espressif/kicad-libraries`).
- The BMP581 symbol, footprint and model come from the VELION library.
- The vertical USB-C footprint (HRO TYPE-C-31-D-06) is drawn from the HRO drawing. Its 3D model is a simple box of
  the right size.
- **Stand-in 3D model** (same size, different brand): XKB TS-1187A button uses the TL3342 model.
- The MMC5603NJ (WLP-4) has no 3D model.
- `Libs/power.kicad_sym` is a copy of the KiCad power symbols used (GND, +3V3, +5V, VBUS, PWR_FLAG). It is listed as
  `power` in the project library table, so ERC is clean on a KiCad without the stock libraries (the CI runner).
- In the project's copy of the LSM6DS3 symbol, SA0, SDx and SCx are *passive*. They are straps tied to GND, so ERC is
  clean without ignoring anything.

## Higo / Julet connectors

The goal was board-mount Higo / Julet connectors that JLC can assemble. The search found:

- **Higo Mini B** exists in a **PCB-pin** version (`Z<n>09BM/BG C 04 00 0000`, e.g. Z209BM C 04, 2 to 6 pins).
  - It is sold B2B and quote-only, for example by A&C Solutions in Belgium.
  - Solder-cup panel versions (`C 02`) are sold one by one, for about €4–10, at shop.e-bike-technologies.de.
- **Julet:** no PCB-mount version found.
- **Neither brand is in the LCSC/JLC catalogue,** so JLC cannot assemble them.

v0.1 therefore uses screw terminals and a potted, waterproof case. A Higo variant would need the `C 04` footprints
drawn and the connectors hand-soldered. The VELION library already has the Z209BM–Z609BM symbols.

## License

See [LICENSE](LICENSE).
