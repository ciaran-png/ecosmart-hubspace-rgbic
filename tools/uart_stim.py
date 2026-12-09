#!/usr/bin/env python3
"""uart_stim.py: makes the strip's two chips talk while a serial sniff is running.

Uses the saved session. For --seconds it nudges brightness down by one and back every --every seconds,
and every third step re-writes pattern slot custom-2 with the value it already holds (152 known bytes).
Restores the starting brightness at the end. Prints no ids.

    uart_stim.py [--match tape] [--seconds 60] [--every 2.5]
"""
import argparse, asyncio, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import aiohttp
from afero_session import open_bridge

ap = argparse.ArgumentParser()
ap.add_argument("--match", default="tape"); ap.add_argument("--seconds", type=float, default=60); ap.add_argument("--every", type=float, default=2.5)
A = ap.parse_args()

async def states(bridge, dev_id):
    out = {}
    for s in await bridge.fetch_device_states(dev_id):
        fc, fi, v = (s.get("functionClass"), s.get("functionInstance"), s.get("value")) if isinstance(s, dict) else (s.functionClass, s.functionInstance, s.value)
        out[(fc, fi)] = v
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
                if d and A.match.lower() in f"{d.friendly_name} {d.model} {d.default_name} {d.default_image}".lower() and d.device_class == "light":
                    dev = d
            if not dev:
                sys.exit("no matching light")
            st = await states(bridge, dev.id)
            b0 = st.get(("brightness", None)); slot = st.get(("color-sequence-v2", "custom-2"))
            print(f"start {time.strftime('%H:%M:%S')} brightness {b0} power {st.get(('power', None))} mode {st.get(('color-mode', None))}", flush=True)
            b0 = int(b0 or 50); alt = b0 - 1 if b0 > 1 else b0 + 1
            t0 = time.time(); n = 0
            try:
                while time.time() - t0 < A.seconds:
                    n += 1
                    code = await put(bridge, dev.id, "brightness", None, alt if n % 2 else b0)
                    extra = ""
                    if n % 3 == 0 and slot:
                        extra = f" slot custom-2 rewrite http {await put(bridge, dev.id, 'color-sequence-v2', 'custom-2', slot)}"
                    print(f"{time.time() - t0:6.1f}s brightness -> {alt if n % 2 else b0} http {code}{extra}", flush=True)
                    await asyncio.sleep(A.every)
            finally:
                code = await put(bridge, dev.id, "brightness", None, b0)
                print(f"restore brightness {b0}: http {code}", flush=True)
        finally:
            await bridge.close()

asyncio.run(main())
