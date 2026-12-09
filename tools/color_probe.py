#!/usr/bin/env python3
"""color_probe.py: solid red, green, blue, then (10,20,30) through the cloud, 4 s each, with timestamps;
restores mode, colour, temperature and brightness. Saved session; prints no ids."""
import asyncio, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import aiohttp
from afero_session import open_bridge

async def states(bridge, dev_id):
    out = {}
    for s in await bridge.fetch_device_states(dev_id):
        fc, fi, v = (s.get("functionClass"), s.get("functionInstance"), s.get("value")) if isinstance(s, dict) else (s.functionClass, s.functionInstance, s.value)
        out[(fc, fi)] = v
    return out

async def put(bridge, dev_id, items):
    ctrl = bridge.get_device_controller(dev_id)
    now = int(time.time() * 1000)
    r = await ctrl.update_afero_api(dev_id, [{"functionClass": fc, "functionInstance": fi, "lastUpdateTime": now, "value": v} for fc, fi, v in items])
    return getattr(r, "status", r)

async def main():
    async with aiohttp.ClientSession() as session:
        bridge = await open_bridge(session)
        try:
            dev = None
            for i in sorted(bridge.known_afero_device_ids):
                d = bridge.get_afero_device(i)
                if d and "tape" in f"{d.friendly_name} {d.model} {d.default_name} {d.default_image}".lower() and d.device_class == "light":
                    dev = d
            st = await states(bridge, dev.id)
            keep = {k: st.get(k) for k in (("color-mode", None), ("color-rgb", None), ("color-temperature", None), ("brightness", None), ("power", None))}
            print("start", {k[0]: v for k, v in keep.items()}, flush=True)
            try:
                for name, rgb in (("red", (255, 0, 0)), ("green", (0, 255, 0)), ("blue", (0, 0, 255)), ("10-20-30", (10, 20, 30))):
                    code = await put(bridge, dev.id, [("color-mode", None, "color"), ("color-rgb", None, {"color-rgb": {"r": rgb[0], "g": rgb[1], "b": rgb[2]}}), ("brightness", None, 100)])
                    print(time.strftime("%H:%M:%S"), name, "http", code, flush=True)
                    await asyncio.sleep(4)
            finally:
                items = [(k[0], k[1], v) for k, v in keep.items() if v is not None and k[0] != "color-mode"]
                items.append(("color-mode", None, keep[("color-mode", None)]))
                print(time.strftime("%H:%M:%S"), "restore http", await put(bridge, dev.id, items), flush=True)
        finally:
            await bridge.close()

asyncio.run(main())
