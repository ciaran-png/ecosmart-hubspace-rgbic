# 01. Hardware teardown: the inline controller

Device: EcoSmart 16.4 ft Smart RGBWIC LED strip light, "Powered by Hubspace".
Retail box model `AL-HSTL-RGBICTW`; the Hubspace cloud reports the same unit as `AL-TP-RGBICTW-1`.
Bought at a Home Depot store in December 2026.

Every line below carries its evidence level:

- **photo**: read directly off a photo in [`../photos/`](../photos/).
- **record**: read from the device's own cloud record or radio advert.
- **measured**: read from the live board with a listen-only serial adapter.
- **derived**: a conclusion from the lines above it, not yet measured.
- **not known**: looked for and not settled.

## 1. Safety

The controller runs on 24 V DC from a separate wall adapter. There is no mains voltage inside the controller
box (photo: adapter label). 24 V is still enough to destroy a 3.3 V serial adapter: the input pads `VD`/`GND`,
the electrolytic capacitor and the strip's `VCC` pad all carry it.

## 2. What is in the box

| Part | Finding | Evidence |
|---|---|---|
| Power adapter | American Lighting Inc. "LVLE Power Supply", model `HS0024Z-240100-AU`. Input 120 V AC 50/60 Hz 0.8 A max, output 24.0 V DC 1.0 A, centre positive, efficiency level VI | photo `power-adapter-label.jpg` |
| Controller box | White inline plastic box with two mounting ears, three buttons, label "16.4FT Tape Light" with the Hubspace logo, a QR code and a 24-character code in three rows | photo (not published: it shows the code) |
| Strip | 24 V tape. Five pads at the connector, in order `Y`, `W`, `GND`, `DI`, `VCC`. Each segment has one 5050 RGB LED, one warm and one cool white LED, and a `271` (270 ohm) resistor on each white line. Arrows on the tape show the data direction, away from the controller | photo `strip-pads.jpg` |
| Segments | 20 individually addressable segments | record (the cloud's frame buffer has 20 frames, see doc 03) |

The enclosure opened without cutting. How the two halves separate was not recorded.

## 3. The board

One green PCB, silkscreen `EFE22527` (photo). Photos: `board-top.jpg`, `board-top-angled.jpg`, `board-bottom.jpg`.

### Top side

| Ref | Part | Finding | Evidence |
|---|---|---|---|
| `U2` | Radio module | Castellated module on a black PCB, metal shield, printed antenna under a white coating that overhangs the board edge. A sticker on the shield repeats the enclosure's QR code and 24-character code. Pin names are printed along the module's edge in very small text; only `GND` on the first pad is legible. No maker's mark or FCC ID is visible (the sticker covers the shield) | photo |
| `U2` | Castellated bottom row (9 pads, left to right) | Contrast-enhanced read of `closeup-serial-header.jpg` shows the 9 bottom pads mirror the 7-hole header below them: `Pad 1 = GND`, `Pad 2 = RST`, `Pad 3 = GPIO5`, `Pad 4 = FAC/GPIO4`, **`Pad 5 = RX1`** (from `U5` via `Q4`/`R13`), **`Pad 6 = TX1`** (to `U5` via `Q5`/`R10`), `Pad 7 = RX0`, `Pad 8 = TX0`, `Pad 9 = 3.3V` | photo + measured |
| `U2` | Chip | **Espressif ESP32** (the original ESP32, chip revision 3), 4 MB flash, running Afero's radio firmware in single-core mode. Read from its own boot text on `TX0` (section 7). The radio addresses agree: both carry a prefix registered to Espressif Inc., and the Bluetooth address is the Wi-Fi address plus 2, Espressif's standard layout | measured + record |
| `U2` | Lock state | **Flash encryption is enabled**; the boot log reports "0 plaintext flashes left". A plain firmware image cannot be flashed and the stored firmware is not readable in clear. The download-mode fuses were not read, so nothing more is claimed | measured |
| `U2` | Module maker | Not known: the sticker covers the shield | not known |
| `U5` | Lighting controller | 20-pin TSSOP with a pin-1 dot, between the radio module and the strip pads. Its marking is not legible in any photo | photo |
| `QW`, `QC` | Transistors | Two SOT-23 low-side N-MOSFETs beside the strip pads switching the Warm (`QW`) and Cool (`QC`) white channels; gates are driven by `U5` (`QC` via `R19` 1 kΩ + `R20` 10 kΩ pull-down to `U5` pin 20; `QW` via `R16` 10 kΩ pull-down and bottom-edge trace to `U5`) | photo + measured |
| `Q1`, `Q4`, `Q5` | Transistors | `Q1` level-shifts `U5` pin 10 (`R14`) onto the `DI` RGB data line; `Q4` and `Q5` (with `10 kΩ` pull-ups `R8, R9, R11, R12`) are the 3.3 V ↔ 5 V UART level shifters between `U2` and `U5` | photo + derived |
| `M1` | Microphone | Electret capsule (music sync) | photo |
| `U1`, `L1`, `EC1` | Step-down supply | SOT-23-6 converter, inductor marked `560`, electrolytic 100 uF 35 V on the 24 V input. Output voltage not measured | photo, not known |
| `U4` | 3.3 V regulator | SOT-89 style linear regulator, marking ends in `33` | photo + derived |
| Header | 7 unpopulated holes | Printed, in order: `RST`, `GPIO5`, `FAC`, `RX0`, `TX0`, `GND`, `3.3V` (square pad = `3.3V`) | photo `closeup-serial-header.jpg` |
| `AD` | Test pad | Gold pad printed `AD` between `U5` and the microphone amplifier parts | photo |

Resistor markings read upside down in the photos: `E01` is `103` (10 k), `Z01` is `102` (1 k).

### Bottom side

| Ref | Part | Finding | Evidence |
|---|---|---|---|
| Buttons | Three tactile switches | Printed `ON/OFF`, `MODE`, `COLOR`, with resistors `RS1` to `RS3` (10 k) | photo `closeup-buttons-and-pads.jpg` |
| `U3` | Op-amp | SOIC-8, TI logo, `LM358` (dual op-amp). With `M1` this is the microphone amplifier | photo `closeup-opamp-u3.jpg` + derived |
| `Q6`, `R18` | Transistor and 150 ohm resistor | Beside the strip pads. Function not traced | photo, not known |
| `RX`, `TX` | Two bare test pads | Between the `MODE` and `COLOR` buttons. **Silent in normal operation** (section 8) | photo + measured |
| `VCC`, `GND` | Test pads | Near the strip end | photo |
| `VD`, `GND` | Input pads | 24 V from the adapter | photo |

### Strip connection

Five solder pads at one end, wires blue, white, red, green, black (photo). Which colour carries which of
`Y`, `W`, `GND`, `DI`, `VCC` was not traced (not known).

### Looked for and not seen

- An infrared receiver. The retail listing mentions a handheld remote. How it reaches the controller is not known.
- Any second radio.

## 4. Two chips, two jobs (derived)

The radio module is not the chip that runs the LEDs. Three things point the same way:

1. **The attribute numbers.** Every lighting attribute this strip reports (power 1, brightness 2, colour
   temperature 3, RGB 4, mode 5, preset 6, speed 11, the per-segment slots 351 to 353, see doc 02) falls in
   1 to 1023. Afero's own documentation reserves that range for "MCU attributes": values that are not tied to a
   pin on the Afero radio and are handed to a separate microcontroller over UART or SPI
   ([Afero docs, "Define the Device Attributes"](https://afero-docs.readthedocs.io/en/latest/AttrDef/)).
2. **The layout.** A 20-pin chip sits between the radio and the strip pads, next to the microphone amplifier,
   the `AD` pad and the transistors for the white channels.
3. **The firmware name.** The radio's own boot text names its build `..._aflib` (section 7). `afLib` is Afero's
   library for the serial link between its radio and a product's microcontroller.

So the working picture is: `U2` runs Afero's radio firmware and speaks to the cloud and to phones; `U5` is the
product's microcontroller, which generates the LED data and the two white channels and reads the microphone;
the two talk over a serial line. Where that line runs on the board is not found yet: the labelled `RX`/`TX`
pads are not it (section 8). Which chip reads the three buttons is not traced either: the radio's boot log
configures three inputs with pull-ups and interrupts (GPIO 18, 21, 23), which would fit three buttons.

## 5. The setup code is half public

The enclosure label and the module sticker carry the same 24-character code. Its last 12 characters are the
device's Bluetooth address (record), which the strip broadcasts to anyone in range (doc 04). Only the first 12
characters are secret. Blur the whole label and the QR code in any photo you share: every photo in this package
has them painted over.

## 6. Measurements still to make

All listen-only, low voltage, nothing written to either chip.

| Step | What it settles |
|---|---|
| Read the boot text on `TX0` (GND + one wire, 115200 baud) | **Done, section 7.** |
| Listen on the `RX` and `TX` test pads while changing a colour from the app | **Done, section 8: both pads are silent.** |
| Find the live link: continuity from `U5`'s pins to the module's pads, then listen there | Whether the radio-to-`U5` link is Afero's UART protocol, its speed, and whether the 152-byte per-segment slot (doc 03) crosses it unchanged |
| Continuity from each strip pad to `QW`, `QC`, `Q1` and `U5` | Which chip drives `DI` and the two white channels |
| Voltage at `U1`'s output | The logic and data-line supply |

Results are added below as they come in.

## 7. Result: the radio's boot text (`TX0`, 115200 baud 8N1, listen only)

Two wires: the header's `GND` and `TX0` holes to a 3.3 V USB serial adapter's ground and receive pin. Nothing
was connected to the adapter's transmit pin or to the `3.3V` hole. The controller was powered from its own
24 V adapter. The text below is from a power-on; lines that print the unit's ids and radio addresses are left out
(the firmware prints them in clear on this pin, so redact your own capture before sharing it).

```text
ets Jul 29 2019 12:21:46
rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)
I (32) boot: ESP-IDF  2nd stage bootloader
I (32) boot: chip revision: 3
I (47) boot.esp32: SPI Speed      : 80MHz
I (51) boot.esp32: SPI Mode       : QIO
I (56) boot.esp32: SPI Flash Size : 4MB
I (66) boot: Partition Table:
I (69) boot: ## Label            Usage          Type ST Offset   Length
I (77) boot:  0 app1_header      unknown          50 00 0000f000 00001000
I (84) boot:  1 app1             factory app      00 00 00010000 001d0000
I (92) boot:  2 phy_init         RF data          01 01 001e0000 00001000
I (99) boot:  3 nvs              WiFi data        01 02 001e1000 00003000
I (107) boot:  4 vhsm             unknown          52 00 001e4000 00004000
I (114) boot:  5 coredump         Unknown data     01 03 001e8000 00006000
I (122) boot:  6 app2_header      unknown          50 00 001ef000 00001000
I (129) boot:  7 app2             factory app      00 00 001f0000 001d0000
I (137) boot:  8 profiles         unknown          51 00 003c0000 00040000
I (622) boot: Loaded app from partition at offset 0x1f0000
I (622) boot: Checking flash encryption...
I (622) flash_encrypt: flash encryption is enabled (0 plaintext flashes left)
I (647) cpu_start: Single core mode
I (831) cpu_start: cpu freq: 160000000
I (834) cpu_start: Project name:     lightbulb_release_gke-thd_aflib
I (845) cpu_start: Compile time:     Mar 14 2026 19:08:53
I (857) cpu_start: ESP-IDF:          6c3e8aad
Copyright 2016-2025 Afero, Inc.
2.6.1.27009,2.6.1.27009,2.6.1.27009 6c3e8aad
Platform: esp32
App slot 2, Profile slot 2
Provisioned: thd
```

What it settles:

- **The chip**: the `ets Jul 29 2019` ROM banner and `boot.esp32` are the original ESP32, revision 3.
- **The lock**: flash encryption is on and the log reports no plaintext flash left. The bootloader prints no
  secure-boot line. The download-mode fuses were not read. A plain firmware image will not run on this chip.
- **The firmware**: Afero's radio firmware 2.6.1, built March 2026, project `lightbulb_release_gke-thd_aflib`.
  Two app slots (`app1`, `app2`) for over-the-air updates, a `profiles` partition (Afero's device profile) and a
  `vhsm` partition.
- **The job split**: `aflib` in the project name is Afero's library for the serial link between its radio and
  a product's own microcontroller. That matches section 4.
- **Console**: 115200 baud. After boot the same pin logs DNS lookups for Afero's servers and a time server.
- The log also reports GPIO 14 set as an output and GPIO 18, 21 and 23 as inputs with pull-ups and interrupts.
  Which of them carry the link to `U5` is not traced.

## 8. Result: the `RX` and `TX` test pads are silent (listen only)

Same adapter and ground as section 7, the receive wire resting on the `TX` pad, then on the `RX` pad. The
adapter was read at 9600, 19200, 38400, 57600 and 115200 baud in turn.

- `TX` pad through a power-on of the controller: 0 bytes at every speed.
- `TX` pad, then `RX` pad, while brightness was changed from the cloud every two seconds and a 152-byte pattern
  slot was re-written every six (the cloud accepted each write): 0 bytes at every speed.
- The only bytes in the whole capture were a few noise values at the moment the wire was moved, which shows the
  adapter was live.

A serial receiver set to the wrong speed still produces garbage bytes when a line toggles. Zero bytes means the
pads did not toggle. So these pads are not the live link between the radio and `U5`. With the `VCC` and `GND`
pads beside them they are most likely a factory programming or test port (derived). The header's `FAC` hole may
be what switches it on (not known, not tried).

A first try at one of the parts between the two chips (the 1 k resistor `R15`) was also quiet for about a minute
of writes, but contact on a part that small was not verified, so it rules nothing out.

One more pointer from the boot text: the firmware resets a long list of GPIOs at start (2, 5, 12 to 15, 18, 19,
21 to 23, 25 to 27, 32, 33, 35 to 39) and leaves out 4, 16 and 17. GPIO 16 and 17 are the ESP32's default pins
for its third serial port, so the link to `U5` is probably there (derived). Finding which module pads carry
GPIO 16 and 17 needs the module's pin names, which are printed on its edge but too small to read in these photos.

## 9. Result: the live link between the radio and `U5`, decoded (115200 baud 8N1, listen only)

A listen-only probe walked across the small resistors between the radio module and `U5` while the cloud changed
the light. Two of them carry a busy serial line at **115200 baud**:

| Resistor | Direction (derived) | Traffic |
|---|---|---|
| `R10` | radio to `U5` | type `0x01` frames with pixel data, about 40 a second while anything animates |
| `R13` | `U5` to radio | type `0x02` frames with no payload, one per data frame: an acknowledgement |

### Frame

| Byte(s) | Meaning |
|---|---|
| 0 | start byte `0xAF` |
| 1 | type: `0x01` pixel data, `0x02` acknowledgement |
| 2 to 3 | payload length, 16-bit big-endian |
| 4 | one byte, `00` in every frame seen |
| 5 to 5+len-1 | payload |
| last | checksum: XOR of every byte before it (the XOR of the whole frame is 0) |

Proof: across both captures, every complete frame passes the checksum (2,680 of 2,681 in the first 30 s; the
one failure was cut off at the start of the capture). The acknowledgement is always `af 02 00 00 00 ad`.

### Pixel data (type `0x01`)

The payload is a list of 6-byte records, one per segment that changes:

`segment  R  G  B  white_a  white_b`

- `segment` is 0 to 19 (20 segments).
- A frame carries only the segments that changed: 6 bytes for one segment, 120 bytes for all 20.

The record layout was pinned by setting solid colours through the cloud while recording:

| Set through the cloud | Records on `R10` |
|---|---|
| solid blue (0, 0, 255) | `00 00 00 ff 00 00`, `01 00 00 ff 00 00` ... `13 00 00 ff 00 00` |
| green to blue fade | `nn 00 f4 0a 00 00` ... `nn 00 0a f4 00 00` in steps, then `nn 00 00 ff 00 00` |
| white mode, 5000 K, brightness 98 | `nn 00 00 00 51 ad` for every segment |

So `U2` computes every colour, fade and effect frame by frame, and `U5` turns records into LED output: the
addressable data on `DI` and the two global 24 V white PWM channels (`QW` and `QC`). Live bench injection with
Pad 6 soldered (doc 04) confirmed both white bytes end-to-end: `white_a` (`p[4]`) drives **Warm White** (`2700 K`),
`white_b` (`p[5]`) drives **Cool White** (`5000 K`), and `00 00` turns both white rails completely off.

### What it means

`U5` is a dumb pixel driver behind a simple, checksummed serial protocol. An ESP32 that sends these frames on
the `R10` line gets per-segment RGB plus warm and cool white, at up to about 40 frames a second, with no cloud.
See doc 04, route A.

One side observation: after a 152-byte pattern slot was re-written through the cloud (no mode change sent), the
strip reported `color-mode` individual. A slot write may switch the strip to that slot (proposed; not isolated).
