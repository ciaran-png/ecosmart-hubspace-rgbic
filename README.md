# EcoSmart Hubspace RGBIC strip (`AL-TP-RGBICTW-1` / `AL-HSTL-RGBICTW`): teardown, cloud format, library support

One package for the EcoSmart 16.4 ft Smart RGBWIC LED strip sold at Home Depot under the Hubspace brand:
what is inside the controller, how the Hubspace cloud describes it, the byte format of its per-segment
patterns, working library code for those patterns, and the routes to local control.

> **Privacy notice.** Nothing here contains a firmware image, a device id, a radio address, a setup code,
> account data or image metadata. Every photo has the setup QR code and code painted over. All findings come
> from the owner's own hardware and own account. `scripts/audit_no_secrets.py` checks the whole folder against generic patterns and against a private-values
> file that you keep outside it.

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
