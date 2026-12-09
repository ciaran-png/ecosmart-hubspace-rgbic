<h1 align="center">EcoSmart Hubspace RGBIC LED Strip</h1>

<p align="center">
  <b>Teardown, cloud format, library support and a local ESPHome takeover</b><br>
  <sub><code>AL-TP-RGBICTW-1</code> / <code>AL-HSTL-RGBICTW</code>, the 16.4 ft Smart RGBWIC strip sold at Home Depot</sub>
</p>

<p align="center">
  <img alt="ESPHome" src="https://img.shields.io/badge/ESPHome-local%20control-18BCF2">
  <img alt="Home Assistant" src="https://img.shields.io/badge/Home%20Assistant-zero%20cloud-41BDF5">
  <img alt="Status: verified on hardware" src="https://img.shields.io/badge/status-verified%20on%20hardware-2ea44f">
</p>

<p align="center">
  <a href="photos/board-top.jpg"><img src="photos/board-top.jpg" width="860" alt="Top of the controller board: the ESP32 radio module (setup code painted over), the U5 LED driver and the 24 V step-down supply"></a>
  <br>
  <sub>The controller board, top side. Setup QR code and code painted over.</sub>
</p>

## What this is

One package for the EcoSmart 16.4 ft Smart RGBWIC LED strip sold at Home Depot under the Hubspace brand.
It covers what is inside the controller, how the Hubspace cloud describes it, the byte format of its
per-segment patterns, working library code for those patterns, and a verified route to local control.

**Teardown, decoding, library patch and local takeover by Ciarán Trevino ([@ciaran-png](https://github.com/ciaran-png)).**

> **Privacy notice.** Nothing here contains a firmware image, a device id, a radio address, a setup code,
> account data or image metadata. Every photo has the setup QR code and code painted over. All findings come
> from the owner's own hardware and own account. `scripts/audit_no_secrets.py` checks the whole folder against
> generic patterns and against a private-values file that you keep outside it.

## Highlights

- **Local control with zero cloud.** An ESPHome ESP32 soldered to `U2` Pad 6, with the Afero radio held in
  reset, drives all 20 RGB segments plus the warm and cool white channels from Home Assistant at a steady
  39 frames/s. Verified on live hardware.
- **The per-segment format, decoded.** Each pattern slot is 152 bytes: a 12-byte header and 20 frames of 7 bytes,
  one per segment. Decoded and verified on a real strip; doc 03 lists what is still open.
- **The radio-to-LED link, decoded.** The ESP32 radio computes every effect and streams checksummed frames of
  per-segment `R G B` plus two white values to a second chip, `U5`, at 115200 baud (measured).
- **Library support submitted upstream.** A patch for `aioafero`, the library under the Hubspace Home Assistant
  integration, is open as [`Expl0dingBanana/aioafero` PR #125](https://github.com/Expl0dingBanana/aioafero/pull/125):
  1129 tests pass on the patched clone, and 14 of 14 live checks pass on a real strip.
- **The radio chip, identified.** An Espressif ESP32 running Afero's firmware with flash encryption enabled,
  read from its own boot log on an unpopulated 7-hole debug header.

## Inside the controller

<table>
  <tr>
    <td align="center" width="33%">
      <a href="photos/closeup-lighting-mcu-u5.jpg"><img src="photos/closeup-lighting-mcu-u5.jpg" width="260" alt="Close-up of U5, the 20-pin LED driver chip, with the QW and QC white-channel transistors"></a><br>
      <sub><b>U5</b>, the pixel driver. It turns the radio's frames into the <code>DI</code> data line and the two white channels.</sub>
    </td>
    <td align="center" width="33%">
      <a href="photos/board-bottom.jpg"><img src="photos/board-bottom.jpg" width="260" alt="Bottom of the controller board with the ON/OFF, MODE and COLOR buttons"></a><br>
      <sub><b>Bottom side.</b> Three buttons, the <code>LM358</code> microphone amplifier and the <code>RX</code>/<code>TX</code> test pads, which stay silent.</sub>
    </td>
    <td align="center" width="33%">
      <a href="photos/board-top-angled.jpg"><img src="photos/board-top-angled.jpg" width="260" alt="Controller board at an angle, showing the radio module overhanging the board edge"></a><br>
      <sub><b>The radio module, <code>U2</code>.</b> An ESP32 under a metal shield, antenna overhanging the board edge.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="33%">
      <a href="photos/strip-pads.jpg"><img src="photos/strip-pads.jpg" width="260" alt="End of the LED strip with its five pads Y, W, GND, DI, VCC"></a><br>
      <sub><b>The strip.</b> Five pads: <code>Y</code>, <code>W</code>, <code>GND</code>, <code>DI</code>, <code>VCC</code>. Each segment has one RGB LED and one warm and one cool white LED.</sub>
    </td>
    <td align="center" width="33%">
      <a href="photos/power-adapter-label.jpg"><img src="photos/power-adapter-label.jpg" width="260" alt="Label of the 24 V DC power adapter"></a><br>
      <sub><b>Power.</b> A separate 24 V DC, 1.0 A adapter. No mains voltage inside the controller.</sub>
    </td>
    <td align="center" width="33%">
      <a href="photos/closeup-buttons-and-pads.jpg"><img src="photos/closeup-buttons-and-pads.jpg" width="200" alt="Close-up of the three buttons and the RX and TX test pads"></a><br>
      <sub><b>Buttons and test pads.</b> <code>ON/OFF</code>, <code>MODE</code>, <code>COLOR</code>, with the bare <code>RX</code>/<code>TX</code> pads between them.</sub>
    </td>
  </tr>
</table>

## Local control

The soldered takeover: the header's `RST` hole tied to `GND` holds the Afero radio in reset, and an Inland
38-pin ESP32 running ESPHome sends the pixel stream into `U2` Pad 6 through a 1 kΩ series resistor. Config in
[`esphome/`](esphome/), full write-up in [doc 04](docs/04-LOCAL-CONTROL-PATHS.md).

<p align="center">
  <a href="photos/closeup-serial-header.jpg"><img src="photos/closeup-serial-header.jpg" width="860" alt="The 7-hole debug header RST GPIO5 FAC RX0 TX0 GND 3.3V below the radio module's pads"></a>
  <br>
  <sub>The 7-hole header (<code>RST GPIO5 FAC RX0 TX0 GND 3.3V</code>) and the radio module's pads above it.</sub>
</p>

<p align="center">
  <a href="photos/wiring-inland-esp32-solder-guide.png"><img src="photos/web/wiring-inland-esp32-solder-guide.jpg" width="860" alt="Wiring and solder guide: Inland 38-pin ESP32, breadboard and controller PCB solder points"></a>
  <br>
  <sub>Wiring and solder map. Click for the full-size image.</sub>
</p>

## Findings at a glance

| Question | Answer | Where |
|---|---|---|
| What runs the radio? | An Espressif **ESP32** (revision 3, 4 MB flash) with Afero's radio firmware 2.6.1, build `lightbulb_release_gke-thd_aflib` | doc 01 |
| Can that chip be reflashed? | Not with plain firmware: **flash encryption is enabled** and the boot log reports no plaintext flash left (download-mode fuses not read) | doc 01 |
| What runs the LEDs? | A second chip, `U5`, as a dumb pixel driver. The ESP32 radio computes every effect and streams per-segment `R G B` plus two white-channel records to it at 115200 baud (measured and decoded) | doc 01 |
| Is there a debug header? | Yes: 7 unpopulated holes `RST GPIO5 FAC RX0 TX0 GND 3.3V`. `TX0` prints the full boot log at 115200 baud | doc 01 |
| Is mains inside the box? | No. 24 V DC from a separate adapter | doc 01 |
| How many segments? | 20, each with RGB plus warm and cool white | doc 03 |
| Per-segment format? | 152 bytes per pattern slot: 12-byte header (effects, speeds, Trail, Remix) + 20 frames of `R G B brightness cct_lo cct_hi whiteBrightness`. Fully decoded and verified | doc 03 |
| Does Home Assistant's library support it? | Not in `aioafero` 9.5.0. Submitted upstream in [`Expl0dingBanana/aioafero` PR #125](https://github.com/Expl0dingBanana/aioafero/pull/125) (`library/`): 1129 tests pass, 14 of 14 live checks on a real strip | `library/` |
| Are the `RX`/`TX` pads the link? | No. They are silent at power-on and during writes (measured) | doc 01 |
| Local control? | **Verified end-to-end (soldered):** an ESPHome ESP32 on `U2` Pad 6 (`TX1`), with the Afero radio held in reset (`RST` → `GND`), drives all 20 RGB segments plus both Warm and Cool White channels cleanly at ~39 fps from Home Assistant with zero cloud | doc 04, `esphome/` |

## Layout

- [`docs/01-HARDWARE-TEARDOWN.md`](docs/01-HARDWARE-TEARDOWN.md): the controller board, part by part, with
  the radio's boot log and the evidence level of every claim.
- [`docs/02-CLOUD-ATTRIBUTES.md`](docs/02-CLOUD-ATTRIBUTES.md): the raw attribute numbers the device reports,
  the app's names for them, and what the cloud's own function list leaves out.
- [`docs/03-COLOR-SEQUENCE-V2-FORMAT.md`](docs/03-COLOR-SEQUENCE-V2-FORMAT.md): the per-segment slot, byte by
  byte, with the experiments that prove each field.
- [`docs/04-LOCAL-CONTROL-PATHS.md`](docs/04-LOCAL-CONTROL-PATHS.md): routes to control without the cloud.
- [`esphome/`](esphome/): the ESPHome config for the soldered local takeover.
- [`library/`](library/): a patch for `aioafero` that reads and writes the slots, with tests and a scrubbed
  device fixture.
- [`tools/`](tools/): the capture, decode, live-test and listen-only serial scripts used here.
- [`photos/`](photos/): board photos and close-ups, metadata stripped, setup code painted over.
- [`scripts/audit_no_secrets.py`](scripts/audit_no_secrets.py): pre-publish check for addresses, ids, setup
  codes, coordinates, home paths, image metadata and raw binaries. It stores none of your values, hashed or not.

## Safety

The controller is low voltage, but 24 V sits on the input pads, the electrolytic capacitor and the strip's
`VCC` pad. A 3.3 V serial adapter that touches it is destroyed. Every measurement in this package is
listen-only: nothing was written to either chip.

## Status

Hardware teardown, `color-sequence-v2` 152-byte codec, factory CCT mixing table (`Attr 501`), and soldered
ESPHome local takeover (`U2` Pad 6 + `RST` → `GND`) verified on live hardware, December 2026. Upstream
library support submitted in [`Expl0dingBanana/aioafero` PR #125](https://github.com/Expl0dingBanana/aioafero/pull/125).

## Credits

Teardown, decoding, library patch and local takeover by Ciarán Trevino ([@ciaran-png](https://github.com/ciaran-png)).

Library support builds on [`aioafero`](https://github.com/Expl0dingBanana/aioafero) by Expl0dingBanana.
