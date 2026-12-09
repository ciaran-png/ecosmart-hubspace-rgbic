# 02. What the Hubspace cloud says about this strip

Method: the owner signed in to his own Hubspace account with the capture tool in [`../tools/`](../tools/)
(built on the open-source `aioafero` library), which records how the cloud describes the device and then
listens to the account's live push channel ("Conclave") while settings are changed in the Hubspace phone app.
Read-only unless stated. Nothing here needed the controller to be opened.

## 1. Identity

- Cloud model `AL-TP-RGBICTW-1`, manufacturer "Ecosmart", device class light, default name "Strip Light".
- The retail box says `AL-HSTL-RGBICTW`. The newer retail number runs the older strip's cloud profile, so work
  done for `AL-TP-RGBICTW-1` applies to it (and probably to the 32.8 ft `AL-TP-RGBICTW-3`).
- The strip updated its own firmware within minutes of being paired (push events `device:ota_progress`, about
  1.48 MB).

## 2. The live channel carries raw attributes

The push channel sends `attr_change` frames with the device's raw attribute number and bytes. The cloud's
function list names these:

| Attribute | Cloud function | Bytes |
|---|---|---|
| 1 | `power` | `01` on, `00` off |
| 2 | `brightness` | one byte, 1 to 100 |
| 3 | `color-temperature` | uint16 little-endian, kelvin (`B8 0B` = 3000) |
| 4 | `color-rgb` | three bytes R G B |
| 5 | `color-mode` | 0 white, 1 color, 2 sequence, 4 individual, 6 music-sync |
| 6 | `color-sequence` / preset | uint16, one number per preset (10002 and up; "Snowfall" = 10042) |
| 11 | `speed` / color-sequence | one byte (the app's "5x" = 5) |
| 12 | `color-individual` / custom | uint16 = the active per-segment slot: 351, 352 or 353 |
| 100 | `restore-values` | 0, 1, 2 |
| 300 | `color-sequence` / custom | white scenes (moonlight, focus, sleep and so on), 9 bytes or more |
| 351 to 353 | `color-sequence-v2` / `custom-1` to `custom-3` | the per-segment frame buffer, 152 bytes (doc 03) |

Two things the cloud's own function list does not contain:

- **`color-mode` 10.** The app's sixth tab, "Circadian Rhythm Mode", writes mode 10.
- **Unnamed factory & mode attributes** pushed by the device on Conclave connect (decoded from live captures):
  - **`203` (`01 01 001E 001E 8C0A 8813`)**: Circadian Rhythm configuration (`enabled`, `submode`, two `30 min`
    `uint16_le` transition windows `0x001E`, `2700 K` min `0x0A8C`, `5000 K` max `0x1388`).
  - **`301` to `305`**: Legacy v1 sequence definitions (2-byte header + 6-byte `R G B brightness dur_lo dur_hi` steps).
  - **`501` (`02 | 8C0A 64 00 | B80B 58 0C | AC0D 45 1F | A00F 37 2D | 8813 20 44 | 6419 00 64`)**: **Constant-power
    CCT calibration LUT!** Six 4-byte entries `(kelvin_le16, warm_pct, cool_pct)` whose channel percentages always
    sum to `100%`: `2700 K = (100, 0)`, `3000 K = (88, 12)`, `3500 K = (69, 31)`, `4000 K = (55, 45)`,
    `5000 K = (32, 68)`, `6500 K = (0, 100)`. Multiplying the `5000 K` entry `(32%, 68%)` by `98%` brightness × `255`
    yields `(80, 170)` ≈ `(0x51, 0xAD)` — matching the exact bytes observed on the `R10` hardware UART wire in doc 01!
  - **`510` (`04 17 12 15`)**: Hardware GPIO table `[4, 23, 18, 21]` — matches the exact three button inputs
    (`GPIO 23, 18, 21`) configured with pull-ups and interrupts in the ESP32 boot log plus `GPIO 4`.
  - **`600` to `602`**: Button-cycle preset table (`2700 K`, `6500 K`, Red, Green, Blue) and factory test metadata (`601`).

All of these numbers sit in 1 to 1023, the range Afero reserves for attributes owned by a product's own
microcontroller. Doc 01 section 4 uses that.

## 3. The app's names

| App | Cloud |
|---|---|
| "String Lights" | `color-mode` individual (4) with a `color-sequence-v2` slot |
| "Edit Pattern" | writes the whole 152-byte slot on every single change, with a brightness write beside it |
| "Effects" | the motion and brightness effect bytes in the slot header |
| "Music Sync" | `color-mode` 6 |
| "Circadian Rhythm Mode" | `color-mode` 10 |

## 4. Where the community stood (GitHub, read December 2026)

- `aioafero` 9.5.0, the library under the Hubspace Home Assistant integration, has no code for
  `color-sequence-v2` or `color-individual`.
- `jdeath/Hubspace-Homeassistant` issue 224 asked for per-segment control on `AL-TP-RGBICTW-3`. `aioafero`
  pull request 61 added the slots and colour modes to the effect list (select a slot, not edit one) and was
  closed unmerged after review. Its review asked for tests that show real values, for the logic to live in
  `set_state` because Home Assistant always calls that, and for no hard-coded list of modes.
- So reading and writing the slot itself was open. [`../library/`](../library/) holds that work.

## 5. Privacy of a capture

A raw capture of your own account contains your home coordinates (`geo-coordinates`), Wi-Fi name, both radio
addresses and device ids, and some ids embed the Bluetooth address. Check any dump by hand before sharing it,
whatever tool produced it, and run [`../scripts/audit_no_secrets.py`](../scripts/audit_no_secrets.py) with a
file of your own private values over what you publish. The fixture in [`../library/`](../library/) was scrubbed
by hand and checked against the owner's real values.
