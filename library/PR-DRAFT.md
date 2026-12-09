# Pull request draft (NOT opened)

- **To:** `Expl0dingBanana/aioafero`, base `main` (the patch applies at `359ecc0`).
- **From:** a fork under `ciaran-png` (not created yet), branch `feat/color-sequence-v2`.
- **Commit author (proposed):** `ciaran-png <245427234+ciaran-png@users.noreply.github.com>`. This is GitHub's
  private no-reply address, so no real email goes public.
- **Size:** 16 files (13 changed, 3 new), about 1,390 lines added to existing files plus 3 new files (codec,
  its tests, a scrubbed device fixture).
- **Checks run locally:** full test suite 1,129 passed at 100 percent coverage; `ruff check` and `ruff format`
  (the project's pinned 0.17.6) clean; codespell and bandit clean; Sphinx docs build with `-W` succeeds; a live
  test on a real `AL-TP-RGBICTW-1` passes 14 of 14 checks and restores the strip.

---

## Title

Read and write per-segment pattern slots (`color-sequence-v2`) on RGBIC strips

## Body

Adds support for the per-segment pattern slots (`color-sequence-v2`, instances `custom-1` to `custom-3`) that
segmented strips such as the EcoSmart `AL-TP-RGBICTW-1` expose, which addresses the per-segment request in
jdeath/Hubspace-Homeassistant#224.

**What it adds**

- `Light.color_sequence_v2`: each slot as a `ColorSequenceV2Feature` (20 `ColorSequenceFrame`s with RGB,
  colour brightness, colour temperature and white brightness; motion and brightness effect; speeds; depth;
  Trail and Remix). `frameBuffer.flags` is carried through untouched because its meaning is unknown.
- `Light.color_individual`: the active slot.
- `LightController.set_color_sequence_v2(...)`: writes a slot and, by default, shows it in the same update
  (`color-individual` and `color-mode: individual`). Fields left as `None` keep their current value.
- `LightController.activate_color_sequence_v2(...)` and `build_color_sequence_v2_frames(...)`.
- `set_state(...)` accepts `color_sequence_v2` and `color_individual`, so Home Assistant can use the same path
  it already calls.
- A codec for the raw 152-byte form (12-byte header plus 20 frames of 7 bytes), so Conclave pushes of the raw
  slot attributes (351 to 353) decode into the same model.

**How the format was established**

On a real strip, one change at a time in the Hubspace app while reading the raw attribute from Conclave, then
writes through the API for the fields the app cannot reach, reading the raw bytes back. Two fields were
corrected by that live test: Trail and Remix are `sequenceFlags` (bits 1 and 0, raw header byte 9), and the
last three frame bytes are colour temperature (16-bit little-endian kelvin) then white brightness.

**Not covered / unknown**

- Header byte 2 is always `00` in every capture and maps to no API field; the codec refuses a non-zero value
  instead of guessing.
- What `frameBuffer.flags` does on the device.
- Exposing slots as Home Assistant effects is left to the integration; this PR provides the data model and
  controller methods it would use.

**Tests**

Unit tests for the codec, the model, the controller methods, `set_state` and the Conclave decoding, plus a
device dump of the strip (`tests/v1/device_dumps/light-rgbic-strip.json`) scrubbed of ids, addresses,
coordinates and network names. Lights without these functions behave as before.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
