#!/usr/bin/env python3
"""afero_decode.py: decode a capture made by afero_dump.py. Offline, no login, read-only.

    python3 afero_decode.py                      # newest folder in ~/afero-capture, everything so far
    python3 afero_decode.py --wait               # block until new changes arrive, print them once they go quiet
    python3 afero_decode.py DIR --from-line 143  # only frames after line 143

It reads discovery-raw.json for the cloud's own map (named function -> raw attribute number) and
conclave.ndjson for the live push frames, and prints one decoded line per attribute change.
Private values (Wi-Fi name, addresses, location, device ids) are never printed.
"""
import argparse, glob, json, os, sys, time
from datetime import datetime

PRIVATE_ATTRS = {65001, 65004, 65066}          # ids, Wi-Fi name
SYSTEM_NAMES = {65005: "wifi-rssi", 65006: "wifi-setup-state", 65007: "wifi-steady-state", 65013: "link-state",
                65019: "ota-info", 65002: "ota-offset", 65003: "sys-65003", 65076: "sys-65076",
                2001: "version-2001", 2003: "version-2003", 2004: "version-2004"}
REASONS = {0: "sync", 1: "device", 2: "app", 9: "boot", 10: "resync"}


def load_map(d):
    raw = json.load(open(os.path.join(d, "discovery-raw.json")))
    amap = {}
    for e in raw:
        if e.get("typeId") != "metadevice.device":
            continue
        for f in e["description"].get("functions", []):
            for v in f.get("values", []):
                for dv in v.get("deviceValues") or []:
                    if dv.get("type") != "attribute":
                        continue
                    a = amap.setdefault(int(dv["key"]), {"fc": f["functionClass"], "fi": f.get("functionInstance"), "enum": {}})
                    if dv.get("value") is not None:
                        a["enum"][str(dv["value"]).upper()] = v.get("name")
    return amap


def seq_v2(b):
    """color-sequence-v2: 12-byte header + N x 7-byte frames. Field order of the header is PROPOSED
    (one sample: 00 80 00 01 00 32 00 32 64 00 00 14); frames are r g b colorBrightness + 3 bytes."""
    if len(b) < 12 or (len(b) - 12) % 7:
        return None
    n = (len(b) - 12) // 7
    frames = [b[12 + i * 7: 19 + i * 7] for i in range(n)]
    runs, prev, cnt = [], None, 0
    for fr in frames:
        key = fr.hex()
        if key == prev:
            cnt += 1
        else:
            if prev is not None:
                runs.append((prev, cnt))
            prev, cnt = key, 1
    runs.append((prev, cnt))
    txt = " ".join(f"{c}x[{k[:6].upper()} b{int(k[6:8], 16)} +{k[8:].upper()}]" for k, c in runs)
    return f"hdr {b[:12].hex(' ')} | {n} segments: {txt}"


def decode(aid, hexdata, amap):
    b = bytes.fromhex(hexdata)
    if aid in PRIVATE_ATTRS:
        return "system", "(private, not shown)"
    if aid in SYSTEM_NAMES:
        if aid == 65019:
            return SYSTEM_NAMES[aid], b.decode("ascii", "replace")
        return SYSTEM_NAMES[aid], str(int.from_bytes(b[:4], "little", signed=(aid == 65005 and len(b) == 1)) if aid != 65005 else int.from_bytes(b, "little", signed=True))
    m = amap.get(aid)
    name = f'{m["fc"]}' + (f'/{m["fi"]}' if m and m["fi"] else "") if m else f"UNNAMED-{aid}"
    if m and m["fc"] == "color-sequence-v2":
        return name, seq_v2(b) or hexdata
    if m and m["fc"] == "color-rgb" and len(b) == 3:
        return name, f"#{hexdata.upper()}"
    if m and m["enum"]:
        n = str(int.from_bytes(b, "little")) if len(b) <= 4 else None
        label = m["enum"].get(n) or m["enum"].get(hexdata.upper())
        return name, f"{label or '?'} ({n if n is not None else hexdata})"
    if len(b) <= 4:
        return name, str(int.from_bytes(b, "little"))
    return name, b.hex(" ") if len(b) <= 60 else b[:60].hex(" ") + f" ... ({len(b)} bytes)"


def lines(d, start):
    out = []
    with open(os.path.join(d, "conclave.ndjson")) as f:
        for i, l in enumerate(f, 1):
            if i > start and l.strip():
                out.append((i, json.loads(l).get("private", {})))
    return out


def show(d, start, amap, only_app=False):
    n = start
    for i, fr in lines(d, start):
        n = i
        if fr.get("event") != "attr_change":
            continue
        at = fr["data"]["attribute"]; reason = fr["data"].get("reason")
        if only_app and reason != 2:
            continue
        ts = at.get("updatedTimestamp")
        t = datetime.fromtimestamp(ts / 1000).strftime("%H:%M:%S") if ts else "?"
        name, val = decode(at["id"], at.get("data") or "", amap)
        print(f'{t} {REASONS.get(reason, reason):6} attr {at["id"]:<5} {name}: {val}')
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", nargs="?")
    ap.add_argument("--from-line", type=int, default=0)
    ap.add_argument("--wait", action="store_true", help="wait for new frames, print after 25 s of quiet (max 30 min)")
    ap.add_argument("--app-only", action="store_true", help="only changes made from the app (reason 2)")
    a = ap.parse_args()
    d = a.dir or sorted(glob.glob(os.path.expanduser("~/afero-capture/*/")))[-1]
    amap = load_map(d)
    start = a.from_line
    if a.wait:
        if not start:
            start = sum(1 for _ in open(os.path.join(d, "conclave.ndjson")))
        t0 = time.time(); size = os.path.getsize(os.path.join(d, "conclave.ndjson")); last_change = None
        while time.time() - t0 < 1800:
            time.sleep(3)
            s = os.path.getsize(os.path.join(d, "conclave.ndjson"))
            if s != size:
                size = s
                if any(fr.get("event") == "attr_change" and fr["data"].get("reason") == 2 for _, fr in lines(d, start)):
                    last_change = time.time()
            if last_change and time.time() - last_change > 25:
                break
        print(f"capture {d} from line {start}:")
    n = show(d, start, amap, a.app_only)
    print(f"(read through line {n})")


if __name__ == "__main__":
    main()
