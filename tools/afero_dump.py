#!/usr/bin/env python3
"""afero_dump.py: read how the Hubspace (Afero) cloud describes your devices, then log every change live.

READ-ONLY by default. It logs in as you, reads, and listens.
With --control it ALSO runs commands that a second terminal writes into commands.jsonl in the capture folder, on the ONE matched
light only, and only for the light's own functions (power, brightness, colour, mode, sequences). Results go to
results.jsonl. Without --control it never sends a command to a device.
YOU type the email and password (and the code if Hubspace texts one); nothing is saved to disk except the
captured device data. The password is not written anywhere and is dropped from memory after login.

    ~/afero-tools/bin/python ~/afero-tools/afero_dump.py            # all devices
    ~/afero-tools/bin/python ~/afero-tools/afero_dump.py --match strip

While it runs: change things in the Hubspace app (colour, one segment, a gradient, white temperature, effects).
Every change prints one line and is saved. Ctrl-C to stop.

Output folder ~/afero-capture/<time>/ (chmod 700):
  discovery-raw.json   what the cloud returns for every device: functions, capabilities, states (has device ids)
  discovery-anon.json  the same through aioafero's own anonymiser (safe to share after a read)
  changes.jsonl        one line per state change: time, device, functionClass, functionInstance, old, new
  conclave.ndjson      the raw push frames from Hubspace's live channel
"""
import argparse, asyncio, getpass, json, os, sys, time
from datetime import datetime

import aiohttp
from aioafero import anonymize_devices
from aioafero.errors import OTPRequired
from aioafero.v1 import AferoBridgeV1
from aioafero.v1.auth import AferoAuth
from aioafero.v1.conclave.frame_capture import attach_frame_capture


def now():
    return datetime.now().strftime("%H:%M:%S")


def short(v, n=90):
    s = json.dumps(v, default=str)
    return s if len(s) <= n else s[: n - 3] + "..."


ALLOWED = {"power", "brightness", "color-temperature", "color-rgb", "color-mode", "color-sequence",
           "color-sequence-v2", "color-individual", "speed"}


async def run_commands(bridge, dev, out, offset):
    """Run new lines of commands.jsonl against the one matched light. Returns the new file offset."""
    path = os.path.join(out, "commands.jsonl")
    if not os.path.exists(path):
        return offset
    with open(path) as f:
        f.seek(offset)
        new = f.read()
        offset = f.tell()
    for line in [l for l in new.splitlines() if l.strip()]:
        res = {"t": datetime.now().isoformat(timespec="milliseconds")}
        try:
            cmd = json.loads(line)
            res["note"] = cmd.get("note", "")
            states = cmd["states"]
            bad = [s.get("functionClass") for s in states if s.get("functionClass") not in ALLOWED]
            if bad:
                raise ValueError(f"function not allowed: {bad}")
            stamp = int(time.time() * 1000)
            payload = [{"functionClass": s["functionClass"], "functionInstance": s.get("functionInstance"),
                        "lastUpdateTime": stamp, "value": s["value"]} for s in states]
            ctrl = bridge.get_device_controller(dev.id)
            r = await ctrl.update_afero_api(dev.id, payload)
            if r is False:
                res.update(status="refused (400 or retries)")
            else:
                body = await r.text()
                res.update(status=r.status, body=body[:400])
        except Exception as e:
            res.update(status="error", error=str(e)[:300])
        with open(os.path.join(out, "results.jsonl"), "a") as f:
            f.write(json.dumps(res) + "\n")
        print(f"{now()} COMMAND {res.get('note', '')[:50]!r} -> {res.get('status')}")
    return offset


async def login(session):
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


async def main(match, interval, control=False):
    out = os.path.expanduser(f"~/afero-capture/{datetime.now():%Y%m%d-%H%M%S}")
    os.makedirs(out, exist_ok=True)
    os.chmod(out, 0o700)
    async with aiohttp.ClientSession() as session:
        user, tok = await login(session)
        print(f"{now()} logged in; reading devices (this takes a few seconds)")
        frames = attach_frame_capture(os.path.join(out, "conclave.ndjson"), buffer_size=1)
        bridge = await AferoBridgeV1.open(
            user, tok.refresh_token, session, token=tok.token, token_expiration=tok.expiration,
            polling_interval=interval, enable_conclave=True, hide_secrets=True)
        try:
            raw = await bridge.fetch_discovery_data()
            json.dump(raw, open(os.path.join(out, "discovery-raw.json"), "w"), indent=1, default=str)
            devs = [bridge.get_afero_device(i) for i in sorted(bridge.known_afero_device_ids)]
            devs = [d for d in devs if d]
            try:
                anon = anonymize_devices([d for d in devs], anon_name=False)
                json.dump(anon, open(os.path.join(out, "discovery-anon.json"), "w"), indent=1, default=str)
            except Exception as e:
                print(f"{now()} anonymiser failed ({e}); raw file still saved")
            watch = [d for d in devs if not match or match.lower() in f"{d.friendly_name} {d.model} {d.device_class}".lower()]
            print(f"{now()} {len(devs)} devices on the account; watching {len(watch)}:")
            for d in watch:
                fns = sorted({f'{s.functionClass}' + (f'/{s.functionInstance}' if s.functionInstance else '') for s in d.states})
                print(f"   {d.friendly_name!r}  model={d.model}  class={d.device_class}  states={len(d.states)}")
                print(f"      functions: {', '.join(fns)[:400]}")
            last = {d.id: {(s.functionClass, s.functionInstance): s.value for s in d.states} for d in watch}
            names = {d.id: d.friendly_name for d in watch}
            log = open(os.path.join(out, "changes.jsonl"), "a")
            cmd_offset = 0
            if control:
                if len(watch) != 1:
                    print(f"{now()} --control needs exactly one matched device (got {len(watch)}); staying read-only")
                    control = False
                else:
                    open(os.path.join(out, "commands.jsonl"), "a").close()
                    print(f"{now()} CONTROL ON for {watch[0].friendly_name!r}: a second terminal can now drive this light through {out}/commands.jsonl")
            print(f"{now()} listening. Change things in the Hubspace app now. Ctrl-C to stop.\nfiles: {out}")
            while True:
                await asyncio.sleep(1.0)
                if control:
                    cmd_offset = await run_commands(bridge, watch[0], out, cmd_offset)
                for d in [bridge.get_afero_device(i) for i in list(last)]:
                    if not d:
                        continue
                    cur = {(s.functionClass, s.functionInstance): s.value for s in d.states}
                    for k, v in cur.items():
                        if last[d.id].get(k) != v:
                            rec = {"t": datetime.now().isoformat(timespec="milliseconds"), "device": names[d.id],
                                   "functionClass": k[0], "functionInstance": k[1], "old": last[d.id].get(k), "new": v}
                            log.write(json.dumps(rec, default=str) + "\n"); log.flush()
                            print(f"{now()} {names[d.id][:18]:18} {k[0]}{'/' + k[1] if k[1] else ''}: {short(last[d.id].get(k), 40)} -> {short(v)}")
                    last[d.id] = cur
        finally:
            frames.flush()
            await bridge.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--match", default="", help="only watch devices whose name or model contains this")
    ap.add_argument("--interval", type=int, default=10, help="seconds between REST polls (push updates arrive faster)")
    ap.add_argument("--control", action="store_true", help="also run commands from commands.jsonl on the one matched light")
    a = ap.parse_args()
    try:
        asyncio.run(main(a.match, a.interval, a.control))
    except KeyboardInterrupt:
        print("\nstopped; files kept")
