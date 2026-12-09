#!/usr/bin/env python3
"""uart_live_meter.py: listen-only. A big once-a-second readout of whether the probed line is carrying data.

    uart_live_meter.py [--baud 115200] [--log FILE]

Each second prints one line: QUIET, or LIVE with a bar sized by bytes. A wire bump makes a single short blip;
a real serial link shows LIVE second after second. Never writes to the port. Ctrl-C to stop.
"""
import argparse, glob, sys, time
import serial

ap = argparse.ArgumentParser()
ap.add_argument("--port", default="/dev/cu.usbmodem*"); ap.add_argument("--baud", type=int, default=115200)
ap.add_argument("--log", default=""); ap.add_argument("--raw", default="")
A = ap.parse_args()
hits = sorted(glob.glob(A.port))
if not hits:
    sys.exit("no Flipper found: is it plugged in and on GPIO > USB-UART Bridge?")
ser = serial.Serial(); ser.port = hits[0]; ser.baudrate = A.baud; ser.timeout = 0.1; ser.dtr = False; ser.rts = False
ser.open(); ser.reset_input_buffer()
log = open(A.log, "a") if A.log else None
raw = open(A.raw, "ab") if A.raw else None
G, Y, R, Z = "\033[1;32m", "\033[1;33m", "\033[2m", "\033[0m"
print("\n  Touch the pin tip to one gold pad, hold 5 seconds, then the next pad.")
print("  LIVE (hundreds of bytes a second) = that spot is the line.  'touch noise' = just the wire moving.\n", flush=True)
streak = 0
while True:
    t0 = time.time(); n = 0; first = b""
    while time.time() - t0 < 1.0:
        c = ser.read(4096)
        if c:
            n += len(c)
            if raw: raw.write(c); raw.flush()
            if not first: first = c[:12]
    if log and n:
        log.write(f"{time.strftime('%H:%M:%S')} {n} {first.hex(' ')}\n"); log.flush()
    streak = streak + 1 if n >= 150 else 0
    stamp = time.strftime("%H:%M:%S")
    if n >= 150 and streak >= 2:
        print(f"  {stamp}   {G}LIVE  LIVE  LIVE   {'#' * min(n // 4, 40)}  ({n} bytes)  << THIS PAD{Z}", flush=True)
    elif n >= 150:
        print(f"  {stamp}   {Y}data? {'#' * min(n // 4, 40)}  ({n} bytes), keep holding{Z}", flush=True)
    elif n:
        print(f"  {stamp}   {R}touch noise ({n}){Z}", flush=True)
    else:
        print(f"  {stamp}   {R}quiet{Z}", flush=True)
