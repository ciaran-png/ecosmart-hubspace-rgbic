#!/usr/bin/env python3
"""uart_detect.py: listen-only. Reports the moment a probed line starts toggling, at any speed.

A receiver set to the wrong speed still turns a toggling line into (garbage) bytes, so one speed is enough
to tell a live line from a quiet one. Prints a line per second with bytes seen; exits 0 once --need bytes
arrive inside --window seconds, or 1 after --timeout.
"""
import argparse, glob, sys, time
import serial
ap = argparse.ArgumentParser()
ap.add_argument("--port", default="/dev/cu.usbmodem*"); ap.add_argument("--baud", type=int, default=115200)
ap.add_argument("--need", type=int, default=40); ap.add_argument("--window", type=float, default=4); ap.add_argument("--timeout", type=float, default=240)
ap.add_argument("--save", default="")
A = ap.parse_args()
hits = sorted(glob.glob(A.port))
if not hits: sys.exit("no adapter")
ser = serial.Serial(); ser.port = hits[0]; ser.baudrate = A.baud; ser.timeout = 0.25; ser.dtr = False; ser.rts = False; ser.open(); ser.reset_input_buffer()
t0 = time.time(); recent = []; allb = bytearray()
while time.time() - t0 < A.timeout:
    c = ser.read(4096); now = time.time()
    if c:
        allb += c; recent.append((now, len(c)))
        print(f"{time.strftime('%H:%M:%S')} +{len(c)} bytes: {c[:24].hex(' ')}", flush=True)
    recent = [(t, n) for t, n in recent if now - t <= A.window]
    if sum(n for _, n in recent) >= A.need:
        print(f"LIVE LINE at {time.strftime('%H:%M:%S')}: {sum(n for _, n in recent)} bytes in {A.window:.0f} s", flush=True)
        if A.save: open(A.save, "wb").write(allb)
        ser.close(); sys.exit(0)
if A.save: open(A.save, "wb").write(allb)
print("QUIET: no live line in the time allowed"); ser.close(); sys.exit(1)
