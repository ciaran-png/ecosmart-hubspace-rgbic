#!/usr/bin/env python3
"""uart_scan.py: listen-only baud scan through a USB-UART bridge. Never writes to the port.

    uart_scan.py LABEL [--port GLOB] [--out DIR] [--secs 7] [--bauds 9600,19200,...]

Saves <stamp>-<LABEL>-<baud>.bin per baud and prints, per baud: byte count, share of the afLib marker bytes
0x30/0x31/0x32, framing-plausibility hints and the first bytes in hex.
"""
import argparse, glob, sys, time
from collections import Counter
from datetime import datetime
from pathlib import Path
import serial

ap = argparse.ArgumentParser()
ap.add_argument("label"); ap.add_argument("--port", default="/dev/cu.usbmodem*"); ap.add_argument("--out", default="uart-capture")
ap.add_argument("--secs", type=float, default=7); ap.add_argument("--bauds", default="9600,19200,38400,57600,115200,4800,230400")
A = ap.parse_args()
hits = sorted(glob.glob(A.port))
if not hits: sys.exit(f"no adapter matches {A.port}")
out = Path(A.out).expanduser(); out.mkdir(parents=True, exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
for baud in [int(b) for b in A.bauds.split(",")]:
    ser = serial.Serial(); ser.port = hits[0]; ser.baudrate = baud; ser.timeout = 0.2; ser.dtr = False; ser.rts = False
    ser.open(); time.sleep(0.3); ser.reset_input_buffer()
    buf = bytearray(); bursts = []; t0 = time.time(); last = None
    while time.time() - t0 < A.secs:
        c = ser.read(4096)
        if c:
            now = time.time() - t0
            if last is None or now - last > 0.05: bursts.append([now, 0])
            bursts[-1][1] += len(c); last = now; buf += c
    ser.close()
    (out / f"{stamp}-{A.label}-{baud}.bin").write_bytes(buf)
    cnt = Counter(buf); n = len(buf) or 1
    marks = sum(cnt[x] for x in (0x30, 0x31, 0x32)) / n
    zeros_ff = (cnt[0x00] + cnt[0xFF]) / n
    top = " ".join(f"{b:02x}x{c}" for b, c in cnt.most_common(6))
    blens = ",".join(str(b[1]) for b in bursts[:14])
    print(f"{baud:>7} baud: {len(buf):5d} bytes, {len(bursts):3d} bursts [{blens}] | 30/31/32 share {marks:.2f} | 00/ff share {zeros_ff:.2f} | top {top}")
    print(f"          first: {bytes(buf[:48]).hex(' ')}", flush=True)
