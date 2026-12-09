#!/usr/bin/env python3
"""live_test.py: try the new aioafero color-sequence-v2 API on the real strip, then put it back.

    python live_test.py --match tape

Uses the WORKING-TREE aioafero in ~/Projects/aioafero (branch feat/color-sequence-v2).
You type the Hubspace email, password (hidden) and, if asked, the texted code. Nothing is saved to disk;
the password and tokens are never printed or stored.

What it does to the ONE light that matches --match (name, model, default name or icon name):
  0. saves power, color-mode, the active slot and the full value of slot custom-1 (fresh from the cloud)
  1. writes a 20-frame rainbow to custom-1 with motion Rotate Right at speed 30 and makes it active,
     waits, re-reads from the cloud, prints PASS/FAIL per field
  2. turns Trail on, then Remix on (separately) and checks sequenceFlags (and that frameBuffer.flags is untouched)
  3. PROBE: writes one frame with non-zero cct / whiteBrightness and prints what reads back
  4. ALWAYS (even after a failure or Ctrl-C) restores, as separate writes in this order: slot custom-1
     (writing a slot activates it on the strip), the active slot, the mode, then power; and confirms all.
Output names the model only: no device ids, names, Wi-Fi or location.
"""

import argparse
import asyncio
import copy
import getpass
import logging
import os
import sys
import traceback

REPO_SRC = os.path.expanduser("~/Projects/aioafero/src")
sys.path.insert(0, REPO_SRC)

import aiohttp  # noqa: E402

import aioafero  # noqa: E402
from aioafero.errors import OTPRequired  # noqa: E402
from aioafero.v1 import AferoBridgeV1  # noqa: E402
from aioafero.v1.auth import AferoAuth  # noqa: E402
from aioafero.v1.conclave import events as conclave_events  # noqa: E402
from aioafero.v1.models import features  # noqa: E402

SLOT = "custom-1"
WAIT = 6.0
RESULTS: list[tuple[str, str, str]] = []  # (step, field, PASS/FAIL/INFO + detail)


def record(step, field, ok, detail=""):
    verdict = "PASS" if ok else "FAIL"
    RESULTS.append((step, field, verdict))
    print(f"   {verdict}  {field}{(': ' + detail) if detail else ''}")


SESSION_FILE = os.path.expanduser("~/.config/afero/session.json")


async def login(session):
    """Use the saved session (afero_session.py login) when there is one; otherwise ask, as afero_dump.py does."""
    if os.path.exists(SESSION_FILE):
        import json
        from aioafero.v1.auth import TokenData
        user, tok = TokenData.from_session_dict(json.load(open(SESSION_FILE)))
        print("using the saved Hubspace session")
        return user, tok
    user = input("Hubspace email: ").strip()
    pw = getpass.getpass("Hubspace password (not shown, not saved): ")
    auth = AferoAuth.for_login(session, user, pw)
    del pw
    try:
        tok = await auth.login()
    except OTPRequired:
        code = input("Hubspace sent you a code; type it: ").strip()
        tok = await auth.perform_otp_login(code)
    return user, tok


async def fresh_states(bridge, device_id):
    """Read the light's states straight from the cloud (not from the library cache)."""
    raw = await bridge.fetch_discovery_data()
    for dev in raw:
        if dev.get("id") == device_id:
            return {
                (s.get("functionClass"), s.get("functionInstance")): s.get("value")
                for s in (dev.get("state") or {}).get("values", [])
            }
    raise RuntimeError("light not found in a fresh cloud read")


def slot_body(states):
    value = states.get(("color-sequence-v2", SLOT))
    return (value or {}).get("color-sequence-v2") or {}


def frames_rgbb(body):
    return [
        (f.get("r"), f.get("g"), f.get("b"), f.get("colorBrightness"))
        for f in (body.get("frameBuffer") or {}).get("framebuffer", [])
    ]


def rainbow(count):
    out = []
    for i in range(count):
        h = i * 6.0 / count
        x = int(255 * (1 - abs(h % 2 - 1)))
        r, g, b = [(255, x, 0), (x, 255, 0), (0, 255, x), (0, x, 255), (x, 0, 255), (255, 0, x)][int(h) % 6]
        out.append((r, g, b))
    return out


def install_push_tap(seen):
    """Keep the raw hex of color-sequence-v2 pushes (colour bytes only; nothing private) for the probe."""
    original = conclave_events.coerce_rest_state_value

    def tap(binding, value, data=None):
        if binding.function_class == "color-sequence-v2" and binding.function_instance == SLOT:
            seen.append(value if isinstance(value, str) else data)
        return original(binding, value, data)

    conclave_events.coerce_rest_state_value = tap


async def main(match, use_conclave):
    # Library log lines can carry device ids; keep them off the screen.
    logging.getLogger("aioafero").setLevel(logging.CRITICAL)
    print(f"aioafero under test: {os.path.dirname(aioafero.__file__)}")
    if not os.path.dirname(aioafero.__file__).startswith(REPO_SRC):
        print("WARNING: not the working-tree aioafero; results would not test the branch")
    pushes: list[str] = []
    if use_conclave:
        install_push_tap(pushes)
    async with aiohttp.ClientSession() as session:
        user, tok = await login(session)
        bridge = await AferoBridgeV1.open(
            user, tok.refresh_token, session, token=tok.token, token_expiration=tok.expiration,
            polling_interval=30, enable_conclave=use_conclave, hide_secrets=True)
        del tok
        saved = None
        light = None
        lights = bridge.lights
        try:
            m = match.lower()
            def haystack(lt):
                info = lt.device_information
                return f"{info.name} {info.model} {info.default_name} {info.default_image}".lower()

            found = [lt for lt in lights.items if m in haystack(lt)]
            if len(found) != 1:
                print(f"need exactly one light matching --match; found {len(found)}. Nothing changed.")
                return 2
            light = found[0]
            print(f"light: model {light.device_information.model}")
            if not light.supports_color_sequence_v2 or SLOT not in light.color_sequence_v2:
                print("this light has no color-sequence-v2 slots in the new model. Nothing changed.")
                return 2
            n = len(light.color_sequence_v2[SLOT].frames)
            print(f"slots: {sorted(light.color_sequence_v2)}; {n} segments; active {light.color_individual.slot if light.color_individual else None}")

            # 0. save
            st = await fresh_states(bridge, light.id)
            saved = {
                "power": st.get(("power", None)),
                "mode": st.get(("color-mode", None)),
                "active": st.get(("color-individual", "custom")),
                "slot": copy.deepcopy(st.get(("color-sequence-v2", SLOT))),
            }
            print(f"saved: power={saved['power']} mode={saved['mode']} active={saved['active']} "
                  f"slot {SLOT}: motion={slot_body(st).get('motionEffect')} frames={len(frames_rgbb(slot_body(st)))}")

            # 1. rainbow + Rotate Right 30, made active
            print("\nSTEP 1: rainbow on custom-1, Rotate Right at 30, make active")
            colors = rainbow(n)
            frames = lights.build_color_sequence_v2_frames(light.id, SLOT, colors)
            await lights.set_color_sequence_v2(
                light.id, SLOT, frames=frames,
                motion_effect=features.ColorSequenceMotionEffect.ROTATE_RIGHT, motion_speed=30)
            await asyncio.sleep(WAIT)
            st = await fresh_states(bridge, light.id)
            body = slot_body(st)
            got = frames_rgbb(body)
            want = [(r, g, b, 100) for r, g, b in colors]
            record("1", "frames", got == want, "" if got == want else f"first mismatch at segment "
                   f"{next((i + 1 for i, (a, b) in enumerate(zip(got, want, strict=False)) if a != b), len(got))}")
            record("1", "motion effect", body.get("motionEffect") == 1, f"read {body.get('motionEffect')}")
            record("1", "motion speed", body.get("motionSpeed") == 30, f"read {body.get('motionSpeed')}")
            record("1", "active slot", st.get(("color-individual", "custom")) == SLOT,
                   f"read {st.get(('color-individual', 'custom'))}")
            record("1", "mode", st.get(("color-mode", None)) == "individual", f"read {st.get(('color-mode', None))}")
            model_slot = lights[light.id].color_sequence_v2[SLOT]
            record("1", "library model parses the cloud value",
                   features.ColorSequenceV2Feature.from_api_value(st.get(("color-sequence-v2", SLOT)), SLOT) is not None)
            print(f"   INFO library cache now: motion={model_slot.motion_effect!r} speed={model_slot.motion_speed}")

            # 2. flags
            for label, kwargs in (("Trail on, Remix off", {"trail": True, "remix": False}),
                                  ("Trail off, Remix on", {"trail": False, "remix": True})):
                print(f"\nSTEP 2: {label} (Trail = sequenceFlags bit 1, Remix = bit 0)")
                before_fb = (slot_body(await fresh_states(bridge, light.id)).get("frameBuffer") or {}).get("flags")
                pushes.clear()
                await lights.set_color_sequence_v2(light.id, SLOT, **kwargs)
                await asyncio.sleep(WAIT)
                body = slot_body(await fresh_states(bridge, light.id))
                fb = body.get("frameBuffer") or {}
                print(f"   read headerFlags={body.get('headerFlags')} sequenceFlags={body.get('sequenceFlags')} "
                      f"frameBuffer.flags={fb.get('flags')}")
                want_flags = (2 if kwargs["trail"] else 0) | (1 if kwargs["remix"] else 0)
                record("2", f"{label}: sequenceFlags == {want_flags}", body.get("sequenceFlags") == want_flags)
                record("2", f"{label}: frameBuffer.flags unchanged ({before_fb})", fb.get("flags") == before_fb)
                if pushes:
                    h = pushes[-1]
                    print(f"   raw push header: {h[:24]}  (byte 9 sequenceFlags = {h[18:20]}, "
                          f"byte 10 frameBuffer.flags = {h[20:22]})")

            # 3. white probe
            print("\nSTEP 3: PROBE (not a pass/fail test): segment 1 white, cct 2700, whiteBrightness 50")
            cur = lights[light.id].color_sequence_v2[SLOT]
            probe = features.ColorSequenceFrame(red=255, green=255, blue=255, brightness=100,
                                                cct=2700, white_brightness=50)
            pushes.clear()
            await lights.set_color_sequence_v2(light.id, SLOT, frames=(probe, *cur.frames[1:]),
                                               remix=False, trail=False)
            await asyncio.sleep(WAIT)
            f0 = ((slot_body(await fresh_states(bridge, light.id)).get("frameBuffer") or {}).get("framebuffer") or [{}])[0]
            print(f"   PROBE read back segment 1: {f0}")
            if pushes:
                print(f"   PROBE raw push segment 1 bytes: {pushes[-1][24:38]}  (R G B bri, cct little-endian, whiteBrightness)")
            elif use_conclave:
                print("   PROBE no raw push seen for the slot")
            RESULTS.append(("3", "white probe", "INFO (see above)"))
            return 0
        except Exception as err:  # print no message: it could hold an id
            line = next((f.lineno for f in reversed(traceback.extract_tb(err.__traceback__))
                         if f.filename == __file__), "?")
            record("error", f"{type(err).__name__} at live_test.py line {line}", False)
            return 1
        finally:
            if saved is not None and light is not None:
                # Order matters: writing a slot makes the strip show (activate) it, so the
                # slot goes first and on its own; then the active slot, then the mode, then power.
                print("\nRESTORE (in order, one write each): slot custom-1, active slot, mode, power")
                steps = [("slot custom-1", "color-sequence-v2", SLOT, saved["slot"]),
                         ("active slot", "color-individual", "custom", saved["active"]),
                         ("mode", "color-mode", None, saved["mode"]),
                         ("power", "power", None, saved["power"])]
                for label, fclass, inst, value in steps:
                    if value is None:
                        continue
                    try:
                        await lights.update(light.id, states=[
                            {"functionClass": fclass, "functionInstance": inst, "value": value}])
                        await asyncio.sleep(WAIT)
                    except Exception as err:  # keep going: restore as much as possible
                        record("restore", f"write {label}", False, type(err).__name__)
                try:
                    st = await fresh_states(bridge, light.id)
                    record("restore", "slot custom-1", st.get(("color-sequence-v2", SLOT)) == saved["slot"])
                    record("restore", "active slot", st.get(("color-individual", "custom")) == saved["active"])
                    record("restore", "mode", st.get(("color-mode", None)) == saved["mode"], f"read {st.get(('color-mode', None))}")
                    record("restore", "power", st.get(("power", None)) == saved["power"])
                except Exception as err:  # still print the summary
                    record("restore", "restore ran", False, type(err).__name__)
            print("\nSUMMARY")
            for step, field, verdict in RESULTS:
                print(f"  [{step:>7}] {verdict:<16} {field}")
            fails = sum(1 for r in RESULTS if r[2] == "FAIL")
            print(f"  {fails} FAIL, {sum(1 for r in RESULTS if r[2] == 'PASS')} PASS")
            await bridge.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--match", required=True,
                    help="text in the light's name, model, default name or icon (e.g. tape)")
    ap.add_argument("--no-conclave", action="store_true",
                    help="do not open the push channel (skips the raw-byte lines of the probe)")
    a = ap.parse_args()
    try:
        sys.exit(asyncio.run(main(a.match, not a.no_conclave)))
    except KeyboardInterrupt:
        print("\nstopped (the restore step ran if the light had been changed)")
