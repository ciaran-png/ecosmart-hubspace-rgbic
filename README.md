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
  <a href="media/strip-demo.mp4"><img src="media/strip-demo.gif" width="860" alt="Demo: the strip on the bench next to the Home Assistant app on a phone. Home Assistant drives it with no cloud: solid colours, effects, four zones and both whites"></a>
  <br>
  <sub>Home Assistant driving the strip locally, no cloud: colours, effects, four zones, warm and cool white (2.5x speed). <a href="media/strip-demo.mp4">Full 66-second video</a>.</sub>
</p>

<p align="center">
  <a href="photos/board-top.jpg"><img src="photos/board-top.jpg" width="860" alt="Top of the controller board: the ESP32 radio module (setup code painted over), the U5 LED driver and the 24 V step-down supply"></a>
  <br>
  <sub>The controller board, top side. Setup QR code and code painted over.</sub>
</p>

## Quick start

You need any plain ESP32 dev board, a 1 kΩ resistor, a 470 to 1000 µF capacitor, jumper wires and ESPHome (the Home Assistant add-on or the CLI). The ESP32 runs off the controller's own power, so no USB cable stays plugged in.

<p align="center">
  <a href="photos/bench-board-power.jpg"><img src="photos/bench-board-power.jpg" width="620" alt="The strip running an effect from Home Assistant, with the ESP32 powered from the controller board through a capacitor and no USB cable plugged in"></a>
  <br>
  <sub>Running on the controller's own power: no USB cable on the ESP32, the 1000 µF capacitor on the breadboard. Setup code painted over.</sub>
</p>

[![Open your Home Assistant instance and show the ESPHome add-on.](https://my.home-assistant.io/badges/supervisor_addon.svg)](https://my.home-assistant.io/redirect/supervisor_addon/?addon=5c53de3b_esphome)

> [!CAUTION]
> Unplug the 24 V adapter **and** USB before you touch the board. 24 V sits on the input pads, the large capacitor and
> the strip's `VCC` pad, and it destroys 3.3 V parts. **Never plug USB into the ESP32 while the header's `3.3V` wire is
> on it**: two supplies would feed the same rail. See [Safety](#safety).

1. In ESPHome, add a new device and paste this. It pulls the whole config and the light component from this repo:

   ```yaml
   substitutions:
     device_name: ecosmart-strip
     friendly_name: EcoSmart Strip

   packages:
     ecosmart: github://ciaran-png/ecosmart-hubspace-rgbic/esphome/ecosmart-rgbic-takeover.yaml@main
   ```

   Put `wifi_ssid`, `wifi_password`, `api_encryption_key` and `ota_password` in your ESPHome `secrets.yaml`
   ([`esphome/secrets.example.yaml`](esphome/secrets.example.yaml) lists them with placeholder values).
2. Install it to the ESP32 over USB **with nothing wired to it**, then unplug USB. Later updates go over Wi-Fi.
3. With the 24 V adapter unplugged, wire it as in the [wiring map](#local-control): header `RST` (#1) to `GND`, ESP32 `GND`
   to header `GND` (#6), ESP32 `GPIO25` through the 1 kΩ resistor to `U2` Pad 6. For power, header `3.3V` (#7, the square
   hole) to the ESP32 `3V3` pin, with the capacitor across `3V3` and `GND` (stripe on `GND`). See [Board power](#board-power-no-usb).
4. Check that USB is unplugged, then plug the 24 V adapter back in. Home Assistant finds the new device by itself and shows it under
   **Settings > Devices & services > Discovered**; click **Add**. You can also start it yourself:

   [![Open your Home Assistant instance and start setting up ESPHome.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=esphome)

5. Turn on the **Drive strip** switch. Nothing is sent to the strip until it is on.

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

- **Local control with zero cloud.** An ESPHome ESP32 wired to `U2` Pad 6, with the Afero radio held in
  reset, drives all 20 RGB segments plus the warm and cool white channels from Home Assistant at a steady
  39 frames/s. Verified on live hardware.
- **The per-segment format, decoded.** Each pattern slot is 152 bytes: a 12-byte header and 20 frames of 7 bytes,
  one per segment. Decoded and verified on a real strip; doc 03 lists what is still open.
- **The radio-to-LED link, decoded.** The ESP32 radio computes every effect and streams checksummed frames of
  per-segment `R G B` plus two white values to a second chip, `U5`, at 115200 baud (measured).
- **Library support, merged upstream.** The patch for `aioafero`, the library under the Hubspace
  Home Assistant integration, went upstream in three pull requests. Switching between the pattern slots
  ([PR #126](https://github.com/Expl0dingBanana/aioafero/pull/126)) and reading and writing their per-segment contents
  over REST ([PR #127](https://github.com/Expl0dingBanana/aioafero/pull/127)) were merged on 12/15/2026, decoding
  pushed slot updates ([PR #128](https://github.com/Expl0dingBanana/aioafero/pull/128)) on 12/24/2026. All three are in
  `aioafero` 9.6.0. The single patch in `library/` passed 1129 tests on the patched clone and 14 of 14 live checks on a real strip.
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

The wired takeover: the header's `RST` hole tied to `GND` holds the Afero radio in reset, and an Inland
38-pin ESP32 running ESPHome sends the pixel stream into `U2` Pad 6 through a 1 kΩ series resistor. Config in
[`esphome/`](esphome/), full write-up in [doc 04](docs/04-LOCAL-CONTROL-PATHS.md). On the test bench the lead to Pad 6
was a DuPont jumper wire held against the copper pad, nothing was soldered; for a permanent build, soldering
the three connections is recommended.

<p align="center">
  <a href="photos/closeup-serial-header.jpg"><img src="photos/closeup-serial-header.jpg" width="860" alt="The 7-hole debug header RST GPIO5 FAC RX0 TX0 GND 3.3V below the radio module's pads"></a>
  <br>
  <sub>The 7-hole header (<code>RST GPIO5 FAC RX0 TX0 GND 3.3V</code>) and the radio module's pads above it.</sub>
</p>

<p align="center">
  <a href="photos/wiring-inland-esp32-solder-guide.png"><img src="photos/web/wiring-inland-esp32-solder-guide.jpg" width="860" alt="Wiring guide: Inland 38-pin ESP32, breadboard and the controller PCB connection points"></a>
  <br>
  <sub>Wiring map. Click for the full-size image. Soldering the connection points is recommended for a permanent build.</sub>
</p>

### Board power (no USB)

The ESP32 runs entirely off the controller's own power: the header's square `3.3V` hole (#7) feeds the ESP32's `3V3`
pin. That rail was built to run the Afero ESP32 with Wi-Fi on, and that chip is held in reset, so its budget is free.
Verified on the bench on 12/10/2026: the strip ran its effects from Home Assistant with no USB cable, and the ESP32
ran with no reboots (Wi-Fi at -36 dBm).

<p align="center">
  <a href="photos/bench-board-power.jpg"><img src="photos/bench-board-power.jpg" width="860" alt="The strip running an effect from Home Assistant, with the ESP32 powered from the controller board through a capacitor and no USB cable plugged in"></a>
  <br>
  <sub>The bench on 12/10/2026: strip effect running from Home Assistant, ESP32 on board power, USB unplugged.</sub>
</p>

- Header `3.3V` (#7) to breadboard `E21`; ESP32 `3V3` (pin 1) to `A21`.
- A 470 to 1000 µF electrolytic capacitor across `3V3` and `GND` at the ESP32 (`D21` and `D22`, stripe on `D22`,
  the ground row). It rides out the Wi-Fi current spikes. The bench used 1000 µF.
- Never plug USB in while the `3.3V` wire is in: two supplies would feed the same rail. Flash over USB with the wire
  out, then use Wi-Fi updates.
- If the ESP32 ever resets when Wi-Fi is busy, power it from a small 24 V to 5 V buck module on the `VD`/`GND` input
  pads into the ESP32's `5V` pin instead (set the buck to 5 V before connecting it).

### 3D-printed enclosure (permanent minimal-solder build)

[`enclosure/`](enclosure/) holds a support-free, snap-fit 3D-printable enclosure (`84.4 × 133.8 × 32.5 mm` closed, single-plate print on a `256 × 256 mm` Bambu Lab P2S bed) that houses the bare EcoSmart controller PCB, a Pins-UP Inland 38-pin ESP32 DevKit, the `1000 µF` decoupling capacitor, and both factory molded cable strain-relief boots inside internal pull-stop vestibules. Using two separate `GND` pins on the 38-pin ESP32 eliminates all ground Y-splices (4 solder joints on the EcoSmart PCB; female DuPont jumpers straight onto the ESP32 header pins, secured with tape over the inline `1 kΩ` resistor and a small dab of hot glue on the `3V3`/`GND` and `RST` seats).

<table>
  <tr>
    <td align="center" width="50%">
      <a href="photos/enclosure-open-wired.jpg"><img src="photos/enclosure-open-wired.jpg" width="420" alt="Open 3D-printed 3-bay enclosure with the EcoSmart PCB in Bay 1 (setup code painted over), 1000 uF capacitor in Bay 2, and Pins-UP Inland 38-pin ESP32 in Bay 3"></a><br>
      <sub><b>Inside the 3-bay print.</b> Both factory white strain-relief boots sit trapped inside the end vestibules; setup QR code painted over.</sub>
    </td>
    <td align="center" width="50%">
      <a href="photos/enclosure-closed-running.jpg"><img src="photos/enclosure-closed-running.jpg" width="420" alt="Closed vented snap-fit 3D-printed enclosure driving the 20-segment RGBIC strip on board power with no USB cable"></a><br>
      <sub><b>Snapped shut and running.</b> Vented lid closed, running off the controller's own 24 V → 3.3 V supply with no USB cable.</sub>
    </td>
  </tr>
</table>

<p align="center">
  <a href="photos/minimal-solder-wiring-guide.png"><img src="photos/web/minimal-solder-wiring-guide.jpg" width="860" alt="Minimal-solder permanent wiring guide for the 3D-printed enclosure: four solder connections on the EcoSmart PCB and direct female DuPont pin connections on the Inland 38-pin ESP32"></a>
  <br>
  <sub>Minimal-solder enclosure hookup and pin map. STL files, print settings and the parametric <code>manifold3d</code> generator live in <a href="enclosure/"><code>enclosure/</code></a>.</sub>
</p>

<p align="center">
  <a href="photos/wiring-board-power-3v3.png"><img src="photos/web/wiring-board-power-3v3.jpg" width="860" alt="Wiring map with board power marked in red: header 3.3V hole 7 to E21, ESP32 3V3 pin 1 to A21, capacitor across D21 and D22"></a>
  <br>
  <sub>Board power, marked in red. Click for the full-size image.</sub>
</p>

### Home Assistant entities

The ESPHome config ([`esphome/ecosmart-rgbic-takeover.yaml`](esphome/ecosmart-rgbic-takeover.yaml)) uses a small
local component ([`esphome/components/ecosmart_rgbic/`](esphome/components/ecosmart_rgbic/)) that makes the 20
segments one ESPHome addressable light. It sends the full 126-byte frame every 25 ms, only while "Drive strip" is on,
and never waits for an answer. Status: this full-control config was flashed to the strip on 12/9/2026 with ESPHome 2026.7.3 and runs
on it: colours, the effects, the four zones and both whites are in the demo video at the top. An unused "TX open-drain" switch
has been removed since; that edit was checked with `esphome config` only. CI validates the file with ESPHome 2026.10.0, which
checks the configuration and does not build or flash it. With the device named `ecosmart-strip`, Home Assistant shows:

| Entity | What it does |
|---|---|
| `light.ecosmart_strip_strip_local` "Strip (local)" | All 20 segments: colour, brightness and 10 effects (Rainbow, Random Wipe, Scan, Twinkle, Random Twinkle, Fireworks, Flicker, Gradient, Comet, Breathe) |
| `light.ecosmart_strip_strip_white` "Strip white" | Both white rails, colour temperature 2700 to 6500 K, constant total brightness |
| `light.ecosmart_strip_strip_zone_1` to `_4` | Segments 0-4, 5-9, 10-14 and 15-19, each its own colour |
| `number.ecosmart_strip_effect_speed` | 1 to 100, default 50; each 25 steps doubles or halves every effect's speed |
| `switch.ecosmart_strip_drive_strip` | Frames go out only while this is on |
| `switch.ecosmart_strip_segment_rainbow` | Shortcut: on runs the Rainbow effect on "Strip (local)" at 60 % brightness |
| `switch.ecosmart_strip_mix_white_with_colour` | Config. Off (default): turning on colour turns white off, and the reverse |
| `sensor.ecosmart_strip_frames_sent_per_second` | About 39 to 40 while driving |
| `sensor.ecosmart_strip_link_sniff_bytes_per_second`, `sensor.ecosmart_strip_link_acks_per_second` | The optional GPIO26 listener |

Notes:

- Colour and white were verified on the bench one at a time, never together, so they are kept apart by default.
  The frame carries both, so the mix switch exists for trying it.
- The zones and the whole-strip light share one buffer. Turning a zone on turns "Strip (local)" off first, and
  turning "Strip (local)" on turns the zones off. An effect on "Strip (local)" repaints all 20 segments every frame.
- On boot the lights come back as they were (off if never saved). Zones and "Drive strip" always start off, so
  nothing is sent after a reboot or power cut until "Drive strip" is turned on.
- Turning "Drive strip" off stops the frames. What the driver chip shows once frames stop is not pinned down here
  (it is expected to hold the last frame), so turn the lights off first if you want the strip dark.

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
| Does Home Assistant's library support it? | Yes, from `aioafero` 9.6.0 (12/24/2026): slot switching ([PR #126](https://github.com/Expl0dingBanana/aioafero/pull/126)), per-segment read and write over REST ([PR #127](https://github.com/Expl0dingBanana/aioafero/pull/127)) and decoding pushed slot updates ([PR #128](https://github.com/Expl0dingBanana/aioafero/pull/128)). The Hubspace integration 8.5.0 still uses 9.5.0, so Home Assistant does not have it yet. The original single patch (`library/`): 1129 tests pass, 14 of 14 live checks on a real strip | `library/` |
| Are the `RX`/`TX` pads the link? | No. They are silent at power-on and during writes (measured) | doc 01 |
| Can it be controlled locally over Bluetooth? | No. The radio advertises (`0x02D2`) only during the ~6 s boot window before Wi-Fi connects and exposes one GATT service (`7a5a0068-...`). Bluetooth control needs a session ticket issued by the cloud and an encrypted session, so it is not a local-control route | doc 04 |
| Local control? | **Verified end-to-end (jumper wires on the bench):** an ESPHome ESP32 on `U2` Pad 6 (`TX1`), with the Afero radio held in reset (`RST` → `GND`), drives all 20 RGB segments plus both Warm and Cool White channels cleanly at ~39 fps from Home Assistant with zero cloud | doc 04, `esphome/` |

## Layout

- [`docs/01-HARDWARE-TEARDOWN.md`](docs/01-HARDWARE-TEARDOWN.md): the controller board, part by part, with
  the radio's boot log and the evidence level of every claim.
- [`docs/02-CLOUD-ATTRIBUTES.md`](docs/02-CLOUD-ATTRIBUTES.md): the raw attribute numbers the device reports,
  the app's names for them, and what the cloud's own function list leaves out.
- [`docs/03-COLOR-SEQUENCE-V2-FORMAT.md`](docs/03-COLOR-SEQUENCE-V2-FORMAT.md): the per-segment slot, byte by
  byte, with the experiments that prove each field.
- [`docs/04-LOCAL-CONTROL-PATHS.md`](docs/04-LOCAL-CONTROL-PATHS.md): routes to control without the cloud.
- [`esphome/`](esphome/): the ESPHome config for the wired local takeover, and the `ecosmart_rgbic` light
  component it uses.
- [`enclosure/`](enclosure/): support-free snap-fit 3D-printable case STLs (single-plate and split body/lid) and
  the parametric `manifold3d` generator for the EcoSmart PCB + Inland 38-pin ESP32 + 1000 µF capacitor.
- [`library/`](library/): a patch for `aioafero` that reads and writes the slots, with tests and a scrubbed
  device fixture.
- [`tools/`](tools/): the capture, decode, live-test and listen-only serial scripts used here.
- [`photos/`](photos/): board photos and close-ups, metadata stripped, setup code painted over.
- [`scripts/audit_no_secrets.py`](scripts/audit_no_secrets.py): pre-publish check for addresses, ids, setup
  codes, coordinates, home paths, image metadata and raw binaries. It stores none of your values, hashed or not.
- [`tests/`](tests/): tests for the audit, which also run it on this repository. They need only the standard
  library (Python 3.11 or newer): `python -m unittest discover -s tests -p "test_*.py"`.

## Safety

The controller is low voltage, but 24 V sits on the input pads, the electrolytic capacitor and the strip's
`VCC` pad. A 3.3 V serial adapter that touches it is destroyed. The teardown measurements were listen-only.
The takeover sends pixel frames to `U5`; it does not write to either chip's flash.

## Status

Hardware teardown, `color-sequence-v2` 152-byte codec, factory CCT mixing table (`Attr 501`), and wired
ESPHome local takeover (`U2` Pad 6 + `RST` → `GND`) verified on live hardware, December 2026. Upstream
library support is in [`Expl0dingBanana/aioafero`](https://github.com/Expl0dingBanana/aioafero) 9.6.0: slot switching
(PR #126), per-segment read and write over REST (PR #127) and decoding of pushed slot updates (PR #128). See [`library/`](library/).

## Trademarks

This project is not affiliated with or endorsed by The Home Depot, EcoSmart, Hubspace or Afero. Names are used
only to identify the hardware.

## Credits

Teardown, decoding, library patch and local takeover by Ciarán Trevino ([@ciaran-png](https://github.com/ciaran-png)).

Library support builds on [`aioafero`](https://github.com/Expl0dingBanana/aioafero) by Expl0dingBanana.

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Ciarán Trevino. The patches under `library/` are for [`aioafero`](https://github.com/Expl0dingBanana/aioafero), which is MIT licensed as well.
