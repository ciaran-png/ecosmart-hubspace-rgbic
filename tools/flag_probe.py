#!/usr/bin/env python3
"""flag_probe.py: uses the saved session. (1) prints the header fields the cloud reports for every pattern slot,
(2) writes sequenceFlags=2 then 1 to custom-1 and reports, (3) restores custom-1. Raw bytes land in the capture
if afero_dump.py is running. Prints no ids."""
import asyncio, copy, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import aiohttp
from afero_session import open_bridge

MATCH = sys.argv[1] if len(sys.argv) > 1 else "tape"
HDR = ("id", "version", "headerFlags", "sequenceFlags", "motionEffect", "motionSpeed", "brightnessEffect", "brightnessSpeed", "brightnessDepth")

async def states(bridge, dev_id):
    out = {}
    for s in await bridge.fetch_device_states(dev_id):
        if isinstance(s, dict):
            out[(s.get("functionClass"), s.get("functionInstance"))] = s.get("value")
        else:
            out[(s.functionClass, s.functionInstance)] = s.value
    return out

async def put(bridge, dev_id, fc, fi, value):
    ctrl = bridge.get_device_controller(dev_id)
    r = await ctrl.update_afero_api(dev_id, [{"functionClass": fc, "functionInstance": fi, "lastUpdateTime": int(time.time() * 1000), "value": value}])
    return getattr(r, "status", r)

async def main():
    async with aiohttp.ClientSession() as session:
        bridge = await open_bridge(session)
        try:
            dev = None
            for i in sorted(bridge.known_afero_device_ids):
                d = bridge.get_afero_device(i)
                if d and MATCH.lower() in f"{d.friendly_name} {d.model} {d.default_name} {d.default_image}".lower() and d.device_class == "light":
                    dev = d
            if not dev:
                sys.exit("no matching light")
            st = await states(bridge, dev.id)
            for slot in ("custom-1", "custom-2", "custom-3"):
                body = st[("color-sequence-v2", slot)]["color-sequence-v2"]
                print(slot, {k: body.get(k) for k in HDR}, "frameBuffer.flags", body["frameBuffer"].get("flags"), "frames", len(body["frameBuffer"]["framebuffer"]))
            print("mode", st.get(("color-mode", None)), "| active", st.get(("color-individual", "custom")))
            saved = copy.deepcopy(st[("color-sequence-v2", "custom-1")])
            try:
                for val in (2, 1):
                    v = copy.deepcopy(saved); v["color-sequence-v2"]["sequenceFlags"] = val
                    code = await put(bridge, dev.id, "color-sequence-v2", "custom-1", v)
                    await asyncio.sleep(5)
                    back = (await states(bridge, dev.id))[("color-sequence-v2", "custom-1")]["color-sequence-v2"]
                    print(f"wrote sequenceFlags={val}: http {code}; read back sequenceFlags={back.get('sequenceFlags')} frameBuffer.flags={back['frameBuffer'].get('flags')} at {time.strftime('%H:%M:%S')}")
            finally:
                code = await put(bridge, dev.id, "color-sequence-v2", "custom-1", saved)
                await asyncio.sleep(4)
                back = (await states(bridge, dev.id))[("color-sequence-v2", "custom-1")]
                print("restore custom-1: http", code, "| identical:", back == saved)
        finally:
            await bridge.close()

asyncio.run(main())
