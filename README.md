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

- PAS to throttle: reads a 3-wire or 4-wire (quadrature) pedal-assist sensor and outputs a throttle voltage that
  follows the cadence. Intended for drivers that treat the throttle as on/off. Two brake inputs cut the throttle.
- Torque vectoring: two drivers, one per hub motor. An analog joystick, two throttles or a potentiometer sets the
  left/right speed difference.
- Dual driver + display (branch `dual-driver`): each driver connects with all 10 wires of a Bafang-style main cable
  (or the separate plugs of a generic controller). The board outputs throttle and brake to each driver, reads each
  driver's battery voltage, and has 4 serial/aux lines per driver and 3 for the display. The ESP32 can sniff the
  display ↔ driver UART, or stand in between and talk to the display and to both drivers. See
  [Driver and display connections](#driver-and-display-connections).
- CAN bus: non-isolated TCAN3403 transceiver (CAN FD capable) on its own 3-pin terminal. It survives a bus wire
  shorted to the battery (±58 V), and the 120 Ω termination is enabled by a solder jumper. See [CAN bus](#can-bus).
- Sensors: LSM6DS3TR-C 6-axis IMU, BMP581 barometer, MMC5603NJ 3-axis magnetometer.
- MCU: ESP32-S3-MINI-1-N8, programmed from the Arduino IDE over USB-C (built-in USB Serial/JTAG). The S3 replaces
  the C6 of `main` because it has enough GPIOs: 35 are used here, plus USB.
- Assembly: every part has an LCSC number, for JLCPCB assembly. About $14 per assembled board at 100 pieces, see
  [Cost](#cost).
- Board size: 70 × 80 mm.

Status: v0.1, schematic and 4-layer layout done, not built yet. ERC and DRC: 0 errors, 0 warnings, 0 unconnected,
schematic parity clean, no check set to ignore.

## Repository

| Path | Content |
|---|---|
| `neohub.kicad_pro` / `.kicad_sch` | KiCad 10 project. The root sheet holds the block diagram, design notes and pin map. |
| `neohub.kicad_pcb` | 70 × 80 mm, 4-layer board (see [PCB layout](#pcb-layout)) |
| `power.kicad_sch` | USB-C, the 5V diode-OR of the drivers and USB, the 3.3V LDO, the fused sensor 5V and supply monitoring |
| `mcu.kicad_sch` | ESP32-S3-MINI-1, RESET/BOOT buttons, LEDs, CAN transceiver, mounting holes |
| `drivers.kicad_sch` | The two 10-pin driver terminals and the 6-pin display terminal: throttle out (PWM → 2nd-order RC → x1.5 op-amp), brake out, battery sense, 11 level-shifted S lines, display power jumpers |
| `inputs.kicad_sch` | Protected inputs: PAS A/B, brake L/R, analog 1/2 |
| `sensors.kicad_sch` | IMU + barometer + magnetometer on I2C |
| `Libs/` | Self-contained project library: `neohub.kicad_sym`, `neohub.pretty/`, `3dshapes/` |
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
| J1 | DRV_L | BAT, KEY, GND, S1, S2, S3, 5V, THR, BRK, S4 | Left driver, 10 wires in Bafang main-cable order. The board takes its 5V from here. |
| J2 | DRV_R | BAT, KEY, GND, S1, S2, S3, 5V, THR, BRK, S4 | Right driver, same pinout (optional) |
| J11 | DISPLAY | BAT, KEY, GND, S1, S2, S3 | Display, 6 wires in Bafang display order |
| J3 | PAS | 5V, GND, A, B | 3-wire PAS: leave B open. 4-wire (quadrature) PAS: A + B. |
| J4 / J5 | THROTTLE_A / _B | 5V, GND, SIG | Hall throttle, joystick X / Y or potentiometer, 0–5 V |
| J6 / J7 | BRAKE_L / _R | 5V, GND, SIG | Brake switch to GND or 3-wire hall brake sensor. Read by the ESP32; the firmware decides which driver(s) each lever brakes. |
| J8 | USB-C (vertical) | – | Programming, debug and 5V from a charger or PC. Plugged from above, lid open. |
| J12 | CAN | CANH, CANL, GND | CAN bus, not isolated. Left edge, below the antenna. 120 Ω termination: bridge JP13. |

The 5V on the accessory terminals is **+5V_SENS**: a 1.1 A PTC plus TVS after the diode-OR. It provides
**≥ 500 mA** for the PAS, brakes and throttles. A shorted accessory cable trips the PTC without resetting the ESP32.

The pin names of every terminal are printed on the **bottom** silkscreen (the terminals sit edge to edge, so there is
no room between them on the top side).

### I/O jumpers JP1–JP8

Each input and throttle output reaches its ESP32 pin through a **0R resistor** (0603, hand-solder pads, fitted by
JLC). Remove it to disconnect the ESP32 from that function, or to re-use the GPIO through a wire soldered on the
ESP32-side pad.

| Jumper | Function | Jumper | Function |
|---|---|---|---|
| JP1 | PAS_A (IO11) | JP5 | AN1 (IO1) |
| JP2 | PAS_B (IO12) | JP6 | AN2 (IO2) |
| JP3 | BRAKE_L (IO13) | JP7 | THROTTLE_L PWM (IO45) |
| JP4 | BRAKE_R (IO14) | JP8 | THROTTLE_R PWM (IO46) |

They sit in a column at x = 29.5 mm, next to the USB-C connector. The protection cell (divider, filter, clamp) stays
on the connector side, so a removed 0R leaves the terminal protected.

## Driver and display connections

### Pinout

Both driver terminals use the **Bafang main-cable order** and the display terminal the **Bafang display order**:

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

A Bafang main cable is wired straight in, pin 1 to 10. For a generic controller (separate display, throttle, brake
and power-lock plugs, as on the Winxu-type wiring diagrams), wire each plug's conductors to the matching pin names.
The only fixed pins are BAT, KEY, GND, 5V, THR and BRK; anything else (TX, RX, speed signal, cruise, reverse, …) goes
on any free S line, and the firmware decides what it is.

### What each pin does

- **5V / GND:** the driver's throttle supply powers the board through the 5V diode-OR. GND reaches board ground
  through a 1.1 A PTC per driver, so a ground loop between the two controllers cannot flow through the board.
- **THR:** throttle output, 0 to about 4.5 V from the PWM → RC → op-amp chain.
- **BRK:** low-level brake output, see [Brake logic](#brake-logic).
- **BAT:** battery voltage of that driver. A 330k / 10k divider feeds the ADC (100 V → 2.94 V), so the firmware sees
  each pack. It also feeds the display (see below).
- **S1 … S4 (driver), S1 … S3 (display): universal 5 V lines.** Each has an SMF6.0A TVS, a 4k7 pull-up to that
  cable's 5V, and a 2N7002 bidirectional level shifter (gate at 3.3 V, 10k pull-up on the ESP32 side). The ESP32 pin
  can be a UART TX or RX, an input, or an open-drain output. The 5 V side sits at 5 V when idle, which is what Bafang
  UART lines expect.

### Display, sniffing and gateway

Bafang displays are UART masters (1200 baud on most models). The display's S lines and each driver's S lines are
separate nets: **every byte goes through the ESP32**, there is no direct path. Typical uses:

- **Transparent relay:** the firmware copies display ↔ driver L bytes unchanged in both directions and logs them.
  The bike behaves as with a plain cable, and the ESP32 sees all the traffic.
- **Gateway:** the display talks only to the ESP32; the ESP32 talks to each driver on its own S lines and merges
  both drivers' replies (speed, current, errors) into one display frame.

The display therefore only works while the firmware runs.

### Brake logic

```
 lever L (J6) ── protection ── IO13 ─┐                ┌─ IO17 ── 2N7002 Q301 ── BRK driver L (J1 pin 9)
                                     ├─ firmware ─────┤
 lever R (J7) ── protection ── IO14 ─┘                └─ IO18 ── 2N7002 Q302 ── BRK driver R (J2 pin 9)

 option (not fitted): D306 / D308 BAT54A, lever L or lever R ──|<── BRK of that driver
```

- **Input:** each lever (switch to GND or 3-wire hall sensor) is pulled up to 5V by 2k2 and reaches the ESP32 through
  the 10k / 20k divider and filter: IO13 reads lever L, IO14 lever R. Low = braking.
- **Output:** a driver's brake input is a low-level brake: the controller pulls its BRK wire up (to 5 V) and brakes
  when it is pulled to GND. The board pulls it low with one 2N7002 per driver: IO17 high brakes driver L, IO18 high
  brakes driver R. A 100k pull-down holds each gate low, so a driver is not braked while the ESP32 boots.
- **Mapping in firmware:** any lever can brake any driver. For example: both levers brake both motors (safest),
  lever L brakes motor L only (differential braking, torque vectoring), or braking also cuts the throttle output
  and a regen request over the serial lines.
- **Firmware must run.** With the diodes not fitted, a lever only brakes a driver through the ESP32. If the ESP32 is
  in reset or unpowered, the throttle outputs fall to 0 V (10k pull-downs), so the motors coast, but no brake signal
  reaches the drivers. If the firmware hangs, the throttle PWM may keep its last value: enable the task watchdog,
  and read the levers in a fast loop or interrupt.
- **Hardware option, D306 / D308 (BAT54A, not fitted):** each is a dual Schottky with the common anode on that
  driver's BRK wire and one cathode on each lever line. Fitted, either lever pulls that driver's BRK low directly
  (about 0.4 V), whatever the firmware does. Fit both for the old "any lever brakes both drivers" behaviour; the
  firmware can still add braking but can no longer hold off a lever. To give one lever to one driver in hardware,
  fit the diode with the other lever's cathode pin lifted (pin 1 = lever L, pin 2 = lever R).

The ESP32-S3 has 3 hardware UARTs, and the GPIO matrix can put any of them on any S line. A third bus (two drivers +
display = 3 RX/TX pairs) uses UART0, moved to S lines by the GPIO matrix like the others. At 1200 baud a software UART or the RMT
peripheral also works.

### Display power jumpers JP9–JP12

| Jumper | Factory | Connects |
|---|---|---|
| JP9 | 0R fitted | display BAT ← driver L BAT |
| JP10 | open | display BAT ← driver R BAT (bridge it and remove JP9 to power the display from R) |
| JP11 | 0R fitted | display KEY → driver L KEY |
| JP12 | 0R fitted | display KEY → driver R KEY: one power button switches both drivers on |

BAT and KEY carry **battery voltage** (36–60 V) on 0.8 mm inner tracks. They only reach the 0R jumpers, the
330k dividers and the display terminal, never a 5 V part.

### Wiring cautions

- **Check every wire with a meter before connecting.** A battery-voltage wire on an S, THR or BRK pin destroys the
  5 V and 3.3 V parts behind it.
- **Lamp wire (Bafang BR on pin 6):** it carries the lamp supply (6 V or 12 V) and can source current. An S line
  clamps at about 6.7 V, so leave the lamp wire disconnected (insulate it) unless it is a 5 V signal.
- **Potting:** the BAT / KEY tracks and the 0R jumpers are only rated for 60 V once the board is potted or
  conformal-coated.

## CAN bus

```
 IO26 (TWAI TX) ── TXD ┐                 ┌ CANH ──┬───────────── J12 pin 1 CANH
 IO48 (TWAI RX) ── RXD ┤  TCAN3403-Q1    │        JP13 (open) + 120R
 +3V3 ─ VCC, VIO ──────┤  TSOT-23-8      │        │
 GND ── STB (normal) ──┘                 └ CANL ──┴───────────── J12 pin 2 CANL
                                                    GND ──────── J12 pin 3 GND
```

- **Not isolated.** The board's GND is the battery negative already: it comes in through the driver cables.
  Isolation would add about $2 and need a bigger board for no gain here.
- **The transceiver is the protection.** Robustness check against TI's datasheet (TCAN3403-Q1, SLLSFQ6A):

  | Threat | What handles it |
  |---|---|
  | CANH or CANL shorted to battery + (up to 13S, 54.6 V full) or to GND | Bus pins rated ±58 V DC, indefinitely |
  | Ground offset between nodes, motor noise | ±30 V receiver common-mode range |
  | ESD on the wires | ISO 10605 ±8 kV contact / ±15 kV air, on the bus pins with no external parts |
  | Harness transients | ISO 7637-2 pulses 1, 2a, 3a, 3b (−100 / +75 / −150 / +100 V) |
  | Firmware stuck with TXD low | TXD dominant time-out releases the bus |
  | Bus shorted while transmitting | Current-limited driver (±115 mA) plus thermal shutdown |
  | 3.3 V brown-out | Undervoltage lock-out: the bus goes recessive |
  | ESP32 in reset or booting | TXD has an internal pull-up: recessive |

- **No bus TVS, on purpose.** A CAN TVS (for example PESD2CAN, 24 V) conducts at about 27 V. A battery short
  would then burn the TVS and keep the bus shorted, which is the one fault the transceiver survives by itself. A TVS
  rated above the battery voltage clamps above the transceiver's 58 V, so it adds nothing.
- **14S packs (58.8 V full) are above the 58 V rating.** On those, keep CAN wires away from BAT+ and do not
  hot-plug the CAN connector.
- **Termination:** JP13 is open. Bridge it (solder blob or 0603 0R) only when this board is at one end of the bus.
- **Wiring:** use a twisted pair for CANH / CANL, and run the GND wire with it.
- **Supply:** VCC and VIO come from +3V3. The transceiver is always in normal mode (STB to GND): 7 mA recessive,
  up to 60 mA while it drives a dominant bit.
- **Firmware:** ESP32 TWAI driver, TX = IO26, RX = IO48, classic CAN up to 1 Mbit/s. The transceiver also handles
  CAN FD timing, but the ESP32-S3's controller does not do FD. IO26 is free only on the N8 module (no PSRAM): an R2
  / R8 module uses it for PSRAM.

## Power

```
5V driver L ──SS34──┐
5V driver R ──SS34──┼── +5V (100µF + 2×22µF) ──ME6211── +3V3 (22µF + 100µF, 22µF at the module) ── ESP32-S3, IMU, baro
USB VBUS    ──SS34──┘          │
                               └── PTC 1.1 A ── +5V_SENS ── PAS, brakes, throttles
```

- The diode-OR means no source ever back-feeds another. Plugging USB in while the drivers are powered is safe.
- Consumption: about 30–45 mA with the radio off, and BLE adds about 10–20 mA on average.
  - Wi-Fi TX draws up to about 350 mA for the whole length of a frame (2–12 ms at 802.11b rates). The bulk caps only
    bridge about 0.2–0.5 ms of that, and a driver's 5V throttle supply is often only 50–200 mA.
  - BLE at 0 dBm peaks at about 100–130 mA, and each packet is far shorter.
  - **Recommendation:** use BLE at 0 dBm when running on driver power, and enable Wi-Fi only when `VBUS_SENSE` sees
    USB.
- The four ADC dividers (22k/10k) report the +5V rail, both driver 5V supplies and VBUS. Two more (330k/10k) report
  each driver's battery voltage. The firmware can tell which sources are present and detect a missing driver.
- The S-line pull-ups (4k7 to 5V, 11 lines) draw up to 1 mA each while a line is held low.

## PCB layout

70 × 80 mm, 4 layers. Every part is on the top side: JLC assembles one side only.

| Layer | Use |
|---|---|
| F.Cu | Components, short orthogonal fanout stubs (pad → via), **GND pour** |
| In1.Cu | Signals and supplies, **horizontal (X) tracks only** |
| In2.Cu | Signals and supplies, **vertical (Y) tracks only** |
| B.Cu | **GND pour**; the silkscreen carries the pin names, notes, the repository URL, the Project Neodrive logo and the open hardware logo |

```
 H1  [J4 THR A][J5 THR B][J6 BRK L][J7 BRK R]          H2      top edge
 RESET  ── input protection cells ──                │ J11 DISPLAY
 BOOT                                  display S    │ (pin 1 BAT at the bottom)
 ┌──────┐ USB-C  JP1   power strip     cells        ┘
 │ESP32 │ (J8)   …                                  ┐
 │  S3  │        JP8   op-amp, PAS     driver R S   │ J2 DRV_R
 └──────┘                              cells, brake │ (pin 1 BAT at the bottom,
  IMU baro mag                         out, BAT     │  pin 10 S4 at the top)
  LEDs, CAN     driver L S cells, brake out, BAT    ┘
 H3  [J1 DRV_L  BAT … S4             ][J3 PAS]        H4      bottom edge
```

- **Compact placement.**
  - The terminals sit edge to edge. Top edge: J4–J7, centres at x = 18.75, 30.75, 42.75 and 54.75 mm (12 mm
    pitch). Bottom edge: J1 DRV_L (pins at x = 9.75–41.25 mm, pin 1 on the left) and J3 PAS. Right edge: J11 DISPLAY
    (pins at y = 10.5–28 mm) and J2 DRV_R (pins at y = 38.5–70 mm). Left edge: J12 CAN (pins at y = 61–68 mm),
    below the antenna.
  - Each driver and display pin has its protection and level shifter in line with it: TVS at the pin, then the
    pull-up, the 2N7002 and the ESP32-side pull-up.
  - ESP32-S3 module on the left edge, antenna towards the edge. No copper or via on any layer from the board edge
    to the module's antenna block (x = 0–5.8 mm), extended 1.1 mm past each end of the antenna (y = 20.2–37.8 mm):
    no GND pour beside or under the antenna. The DRC rule area covers exactly that rectangle, so the GND pours stop
    at its edge. The router keeps tracks and vias another 0.1 mm away. Inner-layer copper is ≥ 0.45 mm from the
    antenna block. Espressif's preferred placement has the antenna overhanging the board edge; this board uses the
    other option they allow, antenna on the edge with a keep-out. Keep metal (screws, cables, glands) away from
    that end of the case too.
  - USB-C (vertical) just right of the module, away from every terminal, so no cable lies over it.
  - IMU, barometer and magnetometer just below the module.
- **Strict XY routing.**
  - Every SMD pad gets a via, every GND pad gets its own via to the planes, and every change of direction is a via.
  - About 1 190 vias in total. There are **no GND stitching vias**: the two GND pours are tied only by the GND
    pad vias.
  - In1 sits against the F.Cu GND and In2 against the B.Cu GND, so every track has a reference plane next to it.
- **Track widths.**
  - 0.8 mm (about 1 A on 0.5 oz inner copper): +5V, 5V_DRV1/2, GND_DRV1/2, and the battery-voltage BAT / KEY lines.
  - 0.5 mm: +3V3, VBUS, +5V_SENS.
  - 0.2 mm: signals.
  - Supply tracks narrow to 0.2 mm only in the last 2 mm before a fine-pitch pad.
- **Magnetometer:** no supply or battery track within 3.5 mm.
- The layout is generated by scripts in the design notes. To change it by hand, edit it in KiCad as usual: DRC and
  parity checks run in CI.

### Case, glands and cable routing

The 70 × 80 mm board fits a generic IP65 ABS box of the **120 × 120 mm class** (at least about 100 × 115 mm inside,
75 mm deep for potting). It needs **9 M12 cable glands** plus the vent, and 10 cm Higo / Julet extension stubs.

- **Glands do not sit in front of their terminal.** The terminals are 12 mm apart and an M12 gland nut needs about
  18–20 mm. Spread the glands along the wall at 20 mm pitch and let the wires fan in to the terminals:
  - top wall: 4 glands for J4–J7 (throttles and brakes);
  - bottom wall: 2 glands for J1 DRV_L and J3 PAS;
  - right wall: 2 glands for J11 DISPLAY and J2 DRV_R;
  - left wall: 1 gland for J12 CAN.
- **Leave 15–20 mm** between each terminal edge and its wall, for the gland nut and the wire bend. The left wall has only
  the CAN gland: put the vent there too.
- A 10-wire main cable is about 7–8 mm thick: use an M12 gland rated for 4–8 mm (or M16 if the cable is thicker).
- **USB-C** is in front of the ESP32, on the left half where no cable lies. Open the lid to program.
- **Mounting:** 4 × M3 holes at (4, 4), (66, 4), (4, 76) and (66, 76) mm, a 62 × 72 mm pattern. These positions
  are provisional: move them to match the bosses of the actual box, or use stick-on standoffs.
- **Breather vent (10th hole).** It changes nothing on the PCB, so it needs no position on the board.
  - Fit an M12 ePTFE vent in any wall, facing sideways or down, away from direct spray (for example the left wall).
  - Without it, a sealed box turns the barometer into a thermometer: 10 °C ≈ 34 hPa ≈ 280 m of fake altitude.
  - If the box is potted, do not cover the BMP581: mask it before pouring.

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

All analog inputs (IO1–IO8) are on ADC1, which keeps working while the radio is on. IO45 and IO46 are strapping pins
that must be low at reset: the throttle PWM pull-downs hold them there. The N8 module has no PSRAM, so IO33–IO37 are
free.

I2C addresses: LSM6DS3TR-C at `0x6A`, BMP581 at `0x46`, MMC5603NJ at `0x30`.

The magnetometer sits just below the ESP32, with no supply-current track within 3.5 mm. Hub motors, the battery
cables and the frame still disturb it: calibrate it on the bike, and treat heading as a hint, not a compass.

## Programming (Arduino IDE)

1. Install the **esp32** board package by Espressif (Boards Manager).
2. Select **ESP32S3 Dev Module** and set **USB CDC On Boot: Enabled** (and **USB Mode: Hardware CDC and JTAG**).
3. Plug in USB-C, select the port, and click Upload. The S3's built-in USB Serial/JTAG handles everything.
4. If a sketch has broken USB: hold **BOOT**, tap **RESET**, release BOOT, then upload again (ROM download mode).

## Manufacturing (JLCPCB)

- Every part has an `LCSC` field. `exports/fabrication/neohub_bom_jlc.csv` is ready to upload.
- 15 parts are JLC *extended* parts, which cost a loading fee per order. The rest are basic parts (the 2N7002
  level shifters and all resistors included).
- The screw terminals are through-hole, so they need JLC's THT assembly option or hand soldering.
- The ESP32-S3-MINI-1-N8 (C2913206) is the most expensive part (~$4.70) and the one with the lowest stock: check it
  before ordering.
- Order as a **4-layer** board, 1.6 mm, standard JLC stack-up (JLC04161H-7628), 1 oz outer / 0.5 oz inner copper.
  - Rules used: 0.15 mm clearance, 0.2 mm signal tracks, vias 0.5 mm / 0.3 mm drill, tented.
  - All of these are within JLC's standard 4-layer capabilities, with no extra fee.
- Upload `neohub_gerbers.zip`, then `neohub_bom_jlc.csv` and `neohub_cpl_jlc.csv`. Check part
  rotations in the JLC preview and add corrections to `ROT_FIX` in `scripts/jlc_cpl.py` if needed.

## Cost

Per board, in USD, December 2026. € is about 10–15 % lower.

- **Parts:** live JLC prices and stock (parts API), at the price break each order size reaches. Each line includes
  JLC's minimum placement quantity and attrition. The two not-fitted BAT54A are excluded.
- **Assembly:** JLC Economic PCBA: $8.18 setup, $1.53 stencil, $3.07 per extended part (15), $3.50 through-hole
  labour per order; $0.0017 per SMD joint (509) and $0.0173 per through-hole joint (49: terminals and USB-C).
- **PCB and shipping:** estimates for a 4-layer 70 × 80 mm board, 1.6 mm, HASL, and JLC shipping to Europe. Get
  the exact figures from JLC's instant quote before ordering.

### Assembled board, delivered

| Item | 5 pcs | 10 pcs | 20 pcs | 50 pcs | 100 pcs | 1000 pcs |
|---|---:|---:|---:|---:|---:|---:|
| ESP32-S3-MINI-1-N8 | 4.69 | 4.13 | 4.13 | 3.84 | 3.32 | 3.19 |
| Sensors: IMU, barometer, magnetometer | 3.92 | 3.42 | 3.39 | 2.97 | 2.52 | 2.27 |
| CAN transceiver TCAN3403 | 1.16 | 1.03 | 1.03 | 0.90 | 0.81 | 0.75 |
| 9 screw terminals (2× 10-pin, 6-pin, 4-pin, 5× 3-pin) | 2.12 | 1.85 | 1.85 | 1.60 | 1.54 | 1.11 |
| Protection: 24 TVS, 3 PTC, SS34 diode-OR, clamps, USB ESD | 0.98 | 0.89 | 0.84 | 0.69 | 0.62 | 0.44 |
| 13× 2N7002 (level shifters, brake out) | 0.22 | 0.21 | 0.20 | 0.15 | 0.15 | 0.11 |
| LDO, op-amp, vertical USB-C, buttons, LEDs | 0.65 | 0.61 | 0.59 | 0.47 | 0.46 | 0.33 |
| Resistors, capacitors, 0R jumpers | 1.04 | 0.91 | 0.85 | 0.68 | 0.66 | 0.49 |
| **Parts** | **14.78** | **13.04** | **12.88** | **11.29** | **10.08** | **8.69** |
| JLC assembly fees, $59 per order | 11.85 | 5.93 | 2.96 | 1.19 | 0.59 | 0.06 |
| Solder joints | 1.71 | 1.71 | 1.71 | 1.71 | 1.71 | 1.71 |
| Bare 4-layer PCB (estimate) | 3.00 | 2.00 | 1.50 | 1.10 | 0.90 | 0.60 |
| Shipping to Europe (estimate) | 4.00 | 2.20 | 1.25 | 0.70 | 0.55 | 0.30 |
| **Assembled board, delivered** | **35.34** | **24.88** | **20.31** | **15.99** | **13.83** | **11.36** |
| Order total | 177 | 249 | 406 | 799 | 1 383 | 11 359 |

### Enclosure kit (estimate, AliExpress, ±30 %)

| Item | 5 pcs | 10 pcs | 20 pcs | 50 pcs | 100 pcs | 1000 pcs |
|---|---:|---:|---:|---:|---:|---:|
| IP65 ABS box, 120 × 120 mm class | 5.00 | 4.50 | 4.00 | 3.50 | 3.00 | 2.20 |
| 9 M12 cable glands + M12 ePTFE vent | 1.95 | 1.85 | 1.75 | 1.55 | 1.33 | 1.00 |
| 5 Higo / Julet pigtails: 2 throttles, 2 brakes, PAS | 8.00 | 7.50 | 7.00 | 6.25 | 5.50 | 4.50 |
| Screws, wire ferrules, heat-shrink | 0.30 | 0.30 | 0.30 | 0.25 | 0.20 | 0.15 |
| AliExpress shipping | 0.60 | 0.40 | 0.40 | 0.50 | 1.00 | 0.80 |
| **Kit** | **15.85** | **14.55** | **13.45** | **12.05** | **11.03** | **8.65** |
| **Board + kit, per unit** | **51.19** | **39.43** | **33.76** | **28.04** | **24.86** | **20.01** |

The two driver cables and the display cable usually come with the drivers and the display: they go straight
through their glands to the terminals, so the kit has no pigtail for them.

### Notes

- **Not included:** VAT and import duty (about 20 % in the EU, 8.1 % in Switzerland; the EU also charges customs on
  low-value parcels since July 2026), potting resin, assembly labour, and the drivers and display.
- **Small runs pay for fixed fees.** At 5–10 boards, JLC's per-order fees and shipping are a third of the board cost.
  Above 50 boards the parts dominate.
- **Stock limits at 1000 boards.**
  - The 10-pin terminal (C5184956) has only 791 in stock, enough for 395 boards. For more, ask JLC to pre-order it
    or pick another 3.5 mm 10-pin terminal.
  - The vertical USB-C (C2689964, 1 486 in stock) and the CAN transceiver (C35926232, 1 279 in stock) are just
    enough.
  - The ESP32-S3 (17 571) and the sensors (≥ 17 900) are fine. Check all of them the day you order.
- **Cheaper first batches:** leave the IMU, barometer and magnetometer unfitted (DNP). That saves $2.3–3.9 per board
  plus $9.21 per order (3 fewer extended parts).
- **Prices change:** these are live JLC prices from mid-December 2026. Re-check before each order.

## Library notes

- The ESP32-S3-MINI-1 footprint and 3D model are Espressif's official ones (`espressif/kicad-libraries`).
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
