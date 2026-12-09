# 03. The per-segment slot: `color-sequence-v2`, byte by byte

The strip keeps three editable patterns: `custom-1`, `custom-2`, `custom-3` (raw attributes 351, 352, 353).
Each is 152 bytes: a 12-byte header and 20 frames of 7 bytes, one frame per segment. Frame 1 is "bulb 1" in
the app.

Method: one change at a time in the Hubspace app's "Edit Pattern" and "Effects" screens, reading the raw
attribute from the push channel after each; then writes through the cloud's REST API for the fields the app
cannot reach, reading the raw bytes back. Verified on a real `AL-TP-RGBICTW-1` in December 2026.

## Header, 12 bytes

| Byte | Cloud field | Meaning | Values seen |
|---|---|---|---|
| 0 | `id` | | `00` |
| 1 | `headerFlags` | | `80` |
| 2 | (none) | unknown, tied to no cloud field | `00` always |
| 3 | `version` | | `01` |
| 4 | `motionEffect` | 0 Steady, 1 Rotate Right, 2 Rotate Left, 3 Shuffle, 4 Middle Out, 5 Middle In, 6 Bounce | |
| 5 | `motionSpeed` | 1 to 100 | `4D` when the app showed 77 |
| 6 | `brightnessEffect` | 0 Steady, 1 Lightning, 2 Outer Phase, 3 Inner Phase, 4 Alter Phase, 5 Breathing, 6 Impulse, 7 Twinkle | |
| 7 | `brightnessSpeed` | 1 to 100 | `18` when the app showed 24 |
| 8 | `brightnessDepth` | 0 to 100 | `37` when the app showed 55 |
| 9 | `sequenceFlags` | bit 1 (`02`) = Trail, bit 0 (`01`) = Remix | `00` to `03` |
| 10 | `frameBuffer.flags` | unknown. Writable, the strip stores it | `00`; `02` after a test write |
| 11 | frame count | | `14` (20) |

Factory header: `00 80 00 01 00 32 00 32 64 00 00 14`.

Proof for bytes 9 and 10: the slot the app set to Trail + Remix reads `sequenceFlags: 3`. Writing
`sequenceFlags: 2` gives a raw header ending `64 02 00 14`, writing 1 gives `64 01 00 14`. Writing
`frameBuffer.flags: 2` gives `64 00 02 14`.

## Frame, 7 bytes

`R  G  B  colorBrightness  cct_lo  cct_hi  whiteBrightness`

- `R G B`: the segment's colour.
- `colorBrightness`: 0 to 100. The app's per-bulb "Turn Off" writes 0 and keeps the colour.
- `cct`: 16-bit little-endian kelvin. `whiteBrightness`: 0 to 100.
- The app's pattern editor never writes the last three bytes (they stay `00 00 00`). They were proven by a
  write through the cloud: a frame of white at 2700 K, white brightness 50 read back as
  `ff ff ff 64 8c 0a 32` (`0A8C` = 2700, `32` = 50).

Factory slots: `custom-1` all red, `custom-2` all green, `custom-3` all blue.

## The same slot as the cloud's JSON

The REST API hands the slot back already parsed:

```json
{
  "color-sequence-v2": {
    "id": 0, "headerFlags": 128, "version": 1,
    "motionEffect": 1, "motionSpeed": 30,
    "brightnessEffect": 0, "brightnessSpeed": 50, "brightnessDepth": 100,
    "sequenceFlags": 2,
    "frameBuffer": {
      "flags": 0,
      "framebuffer": [
        {"r": 255, "g": 0, "b": 0, "colorBrightness": 100, "cct": 0, "whiteBrightness": 0}
      ]
    }
  }
}
```

(20 entries in `framebuffer`; one shown. This is the `value` of the state whose function class is
`color-sequence-v2` and whose instance is `custom-1`, `custom-2` or `custom-3`.)

## Showing a slot

1. Write the slot (`color-sequence-v2`, instance `custom-N`).
2. Set `color-individual` / `custom` to the slot (raw attribute 12 = 351, 352 or 353).
3. Set `color-mode` to `individual` (4).

The app sends all three, plus brightness, on every edit.

## Still unknown

- Header byte 2.
- What `frameBuffer.flags` (byte 10) does on the strip.
- Whether a slot can hold fewer or more than 20 frames on the longer strip models.
