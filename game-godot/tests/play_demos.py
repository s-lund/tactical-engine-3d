#!/usr/bin/env python3
"""Plays every demonstration in SPECIAL_DEMOS of the server with the controls of the Godot version, without a window, ten at a time:
    python game-godot/tests/play_demos.py <Godot program> [--keys] [--wishes 10] [--only troll,wight] [--log folder]
In each one the heroes try what they can do, each thing once: open lists, choose slots, aim, confirm, answer questions, walk, fly, end turns (scripts/autoplay.gd).
--keys: with the keyboard alone.  Every process has a rules server and a data folder of its own.  Ends with 0 if nothing went wrong."""
import argparse, pathlib, re, subprocess, sys, tempfile, time

p = argparse.ArgumentParser()
p.add_argument("godot")
p.add_argument("--keys", action="store_true")
p.add_argument("--wishes", default="10")
p.add_argument("--only", default="")
p.add_argument("--log", default="")
p.add_argument("--at-once", type=int, default=10)
a = p.parse_args()
game = pathlib.Path(__file__).resolve().parent.parent
text = (game.parent / "engine-backend/demo_catalog.py").read_text("utf8").split("SPECIAL_DEMOS = {")[1].split("}")[0]
names = a.only.split(",") if a.only else re.findall(r"'(\w+)': '", text)
temp = pathlib.Path(a.log or tempfile.mkdtemp(prefix="godot-demos-")).resolve()
temp.mkdir(parents=True, exist_ok=True)
begun, running = time.time(), []
for i in range(min(a.at_once, len(names))):
    log = open(temp / f"{i}.txt", "w", encoding="utf8")
    call = [a.godot, "--headless", "--path", str(game), "--", "--play", "--demos", ",".join(names[i::a.at_once]), "--wishes", a.wishes, "--pace", "6", "--limit", "400", "--size", "1920x1080", "--data", str(temp / f"data{i}")] + (["--keys"] if a.keys else [])
    running.append((log, subprocess.Popen(call, stdout=log, stderr=subprocess.STDOUT)))
bad, played, tried, sums = 0, [], set(), [0, 0, 0, 0]
for log, r in running:
    bad += r.wait() != 0
    log.close()
    if r.returncode: print(f"{log.name}: the program ended with {r.returncode} ({r.returncode & 0xFFFFFFFF:#x})")
    lines = pathlib.Path(log.name).read_text("utf8").splitlines()
    demo = ""
    for line in lines:
        if line.startswith("demo "): demo = line[5:]
        if line.startswith("FAULT") or line.startswith("refused") or "SCRIPT ERROR" in line or "Parse Error" in line: print(f"{demo}: {line}")
        if line.startswith("demonstrations"): played += re.findall(r"(\w+) \((\d+)\)", line)
        if line.startswith("tried: "): tried |= set(line[7:].split())
        if m := re.match(r"mouse clicks (\d+), keys (\d+), faults (\d+), blows (\d+)", line): sums = [x + int(y) for x, y in zip(sums, m.groups())]
missing = sorted(set(names) - {n for n, _ in played})
print(f"{len(played)} of {len(names)} demonstrations played in {time.time() - begun:.0f} s; mouse clicks {sums[0]}, keys {sums[1]}, blows {sums[3]}, faults {sums[2]}")
print("nothing could be tried in:", " ".join(n for n, k in played if k == "0") or "none")
print(f"{len(tried)} different actions, spells and weapons:", " ".join(sorted(tried)))
if missing: print("NOT PLAYED:", " ".join(missing))
print("logs:", temp)
sys.exit(1 if bad or missing else 0)
