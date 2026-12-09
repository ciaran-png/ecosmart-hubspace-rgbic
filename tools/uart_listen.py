#!/usr/bin/env python3
"""Listen-only serial capture through a USB-UART bridge (Flipper Zero "USB-UART Bridge" or any adapter).

Never writes a byte to the port. Waits for the adapter to appear, then records everything it hears.

    uart_listen.py [--baud 115200] [--glob '/dev/cu.usbmodem*'] [--out DIR]
                   [--wait 900] [--listen 600] [--quiet-exit 4] [--min-bytes 200]

Files in DIR (default ./uart-capture): <stamp>-<baud>.bin (raw bytes) and <stamp>-<baud>.log
(one line per burst: seconds since start, hex, printable text).

Exits when: at least --min-bytes arrived and the line then stayed silent for --quiet-exit seconds,
or --listen seconds passed. The exit is what tells the operator a capture is ready.
"""
import argparse
import glob
import sys
import time
from datetime import datetime
from pathlib import Path

import serial  # pyserial


def printable(b: bytes) -> str:
    return "".join(chr(c) if 32 <= c < 127 else ("\\n" if c == 10 else "\\r" if c == 13 else ".") for c in b)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--glob", default="/dev/cu.usbmodem*")
    ap.add_argument("--out", default="uart-capture")
    ap.add_argument("--wait", type=float, default=900, help="seconds to wait for the adapter to appear")
    ap.add_argument("--listen", type=float, default=600, help="longest capture, seconds")
    ap.add_argument("--quiet-exit", type=float, default=4, help="silence after data that ends the capture")
    ap.add_argument("--min-bytes", type=int, default=200)
    a = ap.parse_args()

    t0 = time.time()
    port = None
    while time.time() - t0 < a.wait:
        hits = sorted(glob.glob(a.glob))
        if hits:
            port = hits[0]
            break
        time.sleep(1)
    if not port:
        print(f"NO ADAPTER: nothing matched {a.glob} in {a.wait:.0f} s")
        return 2

    out = Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    raw_path = out / f"{stamp}-{a.baud}.bin"
    log_path = out / f"{stamp}-{a.baud}.log"
    print(f"ADAPTER {port} at {a.baud} baud, listening (read-only). Raw: {raw_path}", flush=True)

    ser = serial.Serial()
    ser.port = port
    ser.baudrate = a.baud
    ser.timeout = 0.2
    ser.dtr = False   # do not toggle the adapter's control lines
    ser.rts = False
    ser.open()

    total = 0
    last = None
    start = time.time()
    with raw_path.open("wb") as raw, log_path.open("w") as log:
        while time.time() - start < a.listen:
            try:
                chunk = ser.read(4096)
            except serial.SerialException as exc:
                print(f"ADAPTER GONE: {exc}")
                break
            now = time.time()
            if chunk:
                raw.write(chunk); raw.flush()
                log.write(f"{now - start:9.3f}  {chunk.hex(' ')}  |{printable(chunk)}|\n"); log.flush()
                total += len(chunk)
                last = now
            elif last and total >= a.min_bytes and now - last >= a.quiet_exit:
                break
    ser.close()
    print(f"CAPTURED {total} bytes in {time.time() - start:.1f} s -> {log_path}")
    data = raw_path.read_bytes()
    print("--- text view (first 3000 chars) ---")
    print(printable(data[:3000]).replace("\\n", "\n").replace("\\r", ""))
    return 0 if total else 1


if __name__ == "__main__":
    sys.exit(main())
