#!/usr/bin/env python3
"""afero_cmd.py: the driving side of control mode. Appends one command to the newest capture's commands.jsonl
(read by afero_dump.py --control, which the account owner started and logged into), waits for the result and prints the
raw attribute changes the strip pushed back.

    python3 afero_cmd.py "note" '[{"functionClass":"power","value":"off"}]'
    python3 afero_cmd.py "note" @states.json          # states from a file

Only the light's own functions are accepted by the tool (power, brightness, colour, mode, sequences).
"""
import glob, json, os, subprocess, sys, time

d = sorted(glob.glob(os.path.expanduser("~/afero-capture/*/")))[-1]
note, arg = sys.argv[1], sys.argv[2]
states = json.load(open(arg[1:])) if arg.startswith("@") else json.loads(arg)
cpath, rpath, fpath = (os.path.join(d, n) for n in ("commands.jsonl", "results.jsonl", "conclave.ndjson"))
if not os.path.exists(cpath):
    sys.exit(f"no commands.jsonl in {d}: the tool is not running with --control")
r0 = sum(1 for _ in open(rpath)) if os.path.exists(rpath) else 0
f0 = sum(1 for _ in open(fpath))
with open(cpath, "a") as f:
    f.write(json.dumps({"note": note, "states": states}) + "\n")
t0 = time.time(); res = None
while time.time() - t0 < 20:
    time.sleep(0.5)
    if os.path.exists(rpath):
        lines = open(rpath).read().splitlines()
        if len(lines) > r0:
            res = json.loads(lines[-1]); break
if not res:
    sys.exit("no result in 20 s: is afero_dump.py --control still running?")
body = res.get("body", "")
print("RESULT", res.get("status"), res.get("error", ""), ("| " + body[:160]) if res.get("status") != 200 else "")
time.sleep(float(sys.argv[3]) if len(sys.argv) > 3 else 4)
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "afero_decode.py"), d, "--from-line", str(f0)])
