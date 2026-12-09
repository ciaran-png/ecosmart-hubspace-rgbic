#!/usr/bin/env python3
"""link_decode.py: decode a raw capture of the radio-to-LED-chip serial link (115200 8N1).

    link_decode.py capture.bin [--all]

Frame: AF | type | len (16-bit big-endian) | one byte | payload (len) | XOR of all previous bytes.
Type 0x01 payload = records of 6 bytes: segment, R, G, B, white_a, white_b. Type 0x02 = acknowledgement.
Prints one line per frame that changes something (or every frame with --all) and a summary.
"""
import sys
from collections import Counter
from functools import reduce

def frames(b):
    i = 0
    while i < len(b) - 5:
        if b[i] != 0xAF:
            i += 1; continue
        n = 4 + ((b[i + 2] << 8) | b[i + 3]) + 2
        f = b[i:i + n]
        if len(f) < n:
            return
        if reduce(lambda a, c: a ^ c, f, 0) != 0:
            i += 1; continue
        yield f
        i += n

def main():
    b = open(sys.argv[1], "rb").read()
    show_all = "--all" in sys.argv
    kinds = Counter(); state = {}
    for f in frames(b):
        kinds[f[1]] += 1
        if f[1] != 0x01:
            continue
        p = f[5:-1]
        recs = [tuple(p[k:k + 6]) for k in range(0, len(p) - len(p) % 6, 6)]
        changed = [r for r in recs if state.get(r[0]) != r[1:]]
        for r in recs:
            state[r[0]] = r[1:]
        if show_all or changed:
            print(" ".join(f"{r[0]:02d}:#{r[1]:02x}{r[2]:02x}{r[3]:02x}/w{r[4]:02x}{r[5]:02x}" for r in (recs if show_all else changed)))
    print("frames by type:", {f"0x{k:02x}": v for k, v in kinds.items()}, file=sys.stderr)

if __name__ == "__main__":
    main()
