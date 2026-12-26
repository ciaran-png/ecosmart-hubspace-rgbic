# library/: per-segment support for `aioafero`

`color-sequence-v2.patch` adds reading and writing of the strip's three per-segment pattern slots to
[`aioafero`](https://github.com/Expl0dingBanana/aioafero), the Python library under the Hubspace Home Assistant
integration. It applies to `aioafero` at commit `359ecc0` (two commits after release 9.5.0).

Status: this patch was submitted upstream as
[`Expl0dingBanana/aioafero` PR #125](https://github.com/Expl0dingBanana/aioafero/pull/125). As asked in its review,
that pull request was closed and the work was split into three smaller ones:

| Pull request | Part | State |
|---|---|---|
| [#126](https://github.com/Expl0dingBanana/aioafero/pull/126) | Switching between the slots (`Light.color_individual`, `activate_color_sequence_v2`) and the device fixture | Merged 12/15/2026 |
| [#127](https://github.com/Expl0dingBanana/aioafero/pull/127) | Reading and writing slot contents over REST (`Light.color_sequence_v2`, `set_color_sequence_v2`) | Merged 12/15/2026 |
| [#128](https://github.com/Expl0dingBanana/aioafero/pull/128) | Decoding pushed (Conclave) slot updates from the raw 152-byte form | Merged 12/24/2026 |

All three are in `aioafero` 9.6.0, released 12/24/2026. The Hubspace integration for Home Assistant (8.5.0) still
requires 9.5.0, so they are not in Home Assistant yet. The patch in this folder is the original single-PR form, kept as the record of what was tested
here. The upstream version differs where the review asked for it: `build_color_sequence_v2_frames` and
`encode_color_sequence_v2` were dropped, and `set_color_sequence_v2` takes the colour tuples directly. On an
`aioafero` that already has these parts, use it as it is and do not apply this patch.

## What this patch adds

| Name | What it does |
|---|---|
| `Light.color_sequence_v2` | dict of slot name to `ColorSequenceV2Feature`: 20 `ColorSequenceFrame`s, motion and brightness effect, speeds, depth, `trail`, `remix`, and `frame_flags` passed through untouched |
| `Light.color_individual` | the active slot |
| `bridge.lights.set_color_sequence_v2(id, slot, frames=..., motion_effect=..., trail=..., remix=..., activate=True)` | writes a slot and shows it in one update |
| `bridge.lights.activate_color_sequence_v2(id, slot)` | switches slots |
| `bridge.lights.build_color_sequence_v2_frames(id, slot, colors)` | builds frames from `(r, g, b)` or `(r, g, b, brightness)` tuples, one per segment |
| `decode_color_sequence_v2` / `encode_color_sequence_v2` | the 152-byte codec (doc 03), also used to decode raw push-channel frames |

Lights without these functions behave as before.

## Files

13 changed, 3 new: the codec `src/aioafero/v1/conclave/color_sequence.py`, its tests, and a scrubbed device
fixture `tests/v1/device_dumps/light-rgbic-strip.json`; changes to the conclave semantics and events, the light
model, features and controller, their tests, the user docs and the changelog.

## Checks

- The patch applies cleanly to a fresh clone at that commit (`git apply --check`).
- Full test suite on the patched clone: 1129 passed, 100 percent coverage.
- Live test on a real `AL-TP-RGBICTW-1` (`../tools/live_test.py`): 14 checks passed, 0 failed (frames, Rotate
  Right, speed, active slot, mode, model parse, Trail, Remix, `frameBuffer.flags` untouched, and four restore
  checks).
- The fixture was scrubbed by hand and checked against the owner's real ids, addresses, coordinates and
  network name: none present.

## Apply

```bash
git clone https://github.com/Expl0dingBanana/aioafero && cd aioafero
git checkout 359ecc0
git apply ../color-sequence-v2.patch
uv sync --extra test && uv run pytest -q
```

## Relation to the earlier attempt

`aioafero` pull request 61 (closed unmerged) listed the slots and colour modes as selectable effects. Its review
asked for tests that show real values, for the logic to live where Home Assistant calls (`set_state`), and for
no hard-coded list of modes. This patch covers a different layer: the content of a slot. Whether and how Home
Assistant should expose it (an effect per slot, or a service call) is a separate design choice, left open.

## Example

```python
colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255)] * 6 + [(255, 255, 255)] * 2   # 20 segments
frames = bridge.lights.build_color_sequence_v2_frames(light_id, "custom-2", colors)
await bridge.lights.set_color_sequence_v2(
    light_id, "custom-2", frames=frames,
    motion_effect=1,      # Rotate Right (doc 03); the ColorSequenceMotionEffect enum is accepted too
    motion_speed=30, trail=True,
)
```

Fields left out keep the slot's current value. `activate=True` (the default) also shows the slot.
