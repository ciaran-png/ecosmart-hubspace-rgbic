# 04. Routes to local control

Where things stand, and what each route would take. Evidence levels as in doc 01.

## What is settled

- The radio is an ESP32 running Afero's firmware with flash encryption on (doc 01 section 7, measured).
  A plain replacement firmware will not run on it.
- The lighting itself is run by a second chip, `U5`, which the radio feeds over a serial line (doc 01
  section 4, derived; the firmware's `aflib` build name supports it).
- The cloud format for every lighting function, including the per-segment slots, is decoded (docs 02, 03).

## Route A: speak to `U5` in place of the radio (VERIFIED on the bench with jumper wires)

The link is found and decoded (doc 01 section 9): the radio's TX pin (`Pad 6` / `TX1`) carries frames at 115200 baud,
each `AF 01 len16 00 payload xor`, with 6-byte records `segment R G B warm_white cool_white`. The radio computes all
effects; `U5` draws both the 20 addressable RGB segments and the two white PWM channels (`QW` and `QC`).

**Verified result, Tue 12/8/2026.** With `RST` (#1) and `GND` (#6) wired on the 7-hole header (`RST` tied to `GND`
to hold the Afero ESP32 silent at `0.0 B/s`) and `U2` Pad 6 reached through a `1 kΩ` series protection resistor to an
Inland 38-pin ESP32 (`IO25`, `../esphome/ecosmart-rgbic-takeover.yaml`, wiring map in
`../photos/wiring-inland-esp32-solder-guide.png`), Home Assistant drove the strip locally at a steady **39 frames/s**:
- Full 20-segment moving rainbow (`wa=0, wb=0`) with both Warm and Cool white LEDs **completely off**.
- Tunable white step test (`2700 K` → `5000 K` → back to rainbow) confirmed **`white_a` (`p[4]`) = Warm White** and
  **`white_b` (`p[5]`) = Cool White**, with clean cold-start operation while the Afero radio never boots.

Hookup (verified on the bench; the Pad 6 lead was a DuPont jumper wire held against the copper pad, not soldered.
Soldering all three connections is recommended for a permanent build):

| From | To | Why |
|---|---|---|
| Controller header hole `RST` (#1) | common `GND` | holds the Afero radio in reset (`0.0 B/s`), tri-stating its pins |
| ESP32 `GND` (pin 14) | controller header hole `GND` (#6) | common ground |
| ESP32 `IO25` (TX, via `1 kΩ` series resistor) | module `Pad 6` (`TX1`, 6th gold pad from `GND`-marked left end) | drives the 115200 8N1 pixel stream into `U5` |
| ESP32 `IO26` (RX), optional | `Pad 6` side of `1 kΩ` resistor | reads live TX loopback rate in Home Assistant |

Lessons from getting there:

- Use `IO25`/`IO26`, not `IO16`/`IO17`: on some ESP32 dev boards 16/17 are not wired out.
- Do not call `gpio_set_direction()` on a UART TX pin from a lambda: it re-routes the pad to plain GPIO and the
  UART signal never leaves the chip. The UART driver's own push-pull output is right here.
- Connect to module `Pad 6` + header holes `RST` and `GND`; solder them for a permanent build (not the tiny 0402/0603 resistors between the chips).
- Always unplug **both** the 24 V barrel adapter and the ESP32 USB cable while connecting or soldering, then plug USB in first
  and the 24 V adapter last.

## Route B: drive the strip directly

An ESP32 with WLED or ESPHome drives `DI` plus two transistor channels for the whites, from the same 24 V
through a step-down. The stock controller is unplugged and kept.

- Needs: the addressable protocol and colour order on `DI`, and which pad is warm and which is cool.
- Cost: the stock effects, music sync and button behaviour are gone (the new firmware has its own).
- This is the fallback that cannot fail: the strip's five pads are plain.

## Route C: Bluetooth

The strip advertises over Bluetooth even while it is on Wi-Fi, and the advert is connectable (record).

- Advert: no name, no service UUIDs, manufacturer data under company id 722 (`0x02D2`, Afero), 13 bytes:
  `09`, then the 8-byte Afero device id (which ends in the Bluetooth address), then `01 01 82 10` (not decoded).
- The product manual says the app can reach the device over Bluetooth, through a phone that has an internet
  connection, where there is no Wi-Fi. Whether that traffic is readable is not known. One user report about
  another Hubspace product says the session is encrypted.
- Lowest priority.

## Route D: stay on the cloud, with full per-segment control

This already works: [`../library/`](../library/) reads and writes the slots through the Hubspace cloud, tested
on the real strip. It needs the internet and a Hubspace account, which is what routes A and B remove.

## Order of work

1. Done: the live line is found and its pixel format decoded (doc 01 section 9).
2. Done: the radio's start-up traffic is only the same pixel frames.
3. Done & verified (jumper wires on the bench): ESPHome drives all 20 RGB segments + Warm (`p[4]`) and Cool (`p[5]`) white channels cleanly at ~39 fps with the radio held in reset.
4. Route B stays an optional standalone fallback if you ever discard the controller box.
5. Route D (`aioafero` PR #125) ships per-segment cloud control for stock strips.
