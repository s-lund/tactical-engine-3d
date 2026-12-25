"""Do heroes look the same after the game was closed and opened again?  Makes two heroes by hand, once with the mouse and once with the keyboard alone, closes the game,
opens it twice, once with the finished figures thrown away, and compares the figures on the map point by point.  About a minute, in windows.
    python game-godot/tests/same_look.py <godot> [--shots folder]
Every game has a rules server and a data folder of its own."""
import argparse, pathlib, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

a = argparse.ArgumentParser(); a.add_argument("godot"); a.add_argument("--shots"); a = a.parse_args()
game = pathlib.Path(__file__).parents[1]
temp = pathlib.Path(tempfile.mkdtemp(prefix="same_look"))

def play(name, *more):
    call = [a.godot, "--path", str(game), "--resolution", "1920x1080", "--", "--play", "--menus", "--fights", "0", "--mute", "--limit", "100", "--data", str(temp / name), "--setup", str(temp / f"{name}.json"), *more]
    if a.shots: call += ["--shots", str(pathlib.Path(a.shots) / name)]
    if a.shots: (pathlib.Path(a.shots) / name).mkdir(parents=True, exist_ok=True)
    r = subprocess.run(call, capture_output=True, text=True, encoding="utf8", timeout=130); out = r.stdout + r.stderr
    faults = [x for x in out.splitlines() if x.startswith("FAULT") or "SCRIPT ERROR" in x]
    if r.returncode or faults: print(name, "ended with", r.returncode, *faults, sep="\n  ")
    return dict(re.findall(r"own figure: (\w+) (.*)", out)), r.returncode or len(faults)

def one(way, *more):
    first, bad = play(way, *more); names = [f"{way}_again", f"{way}_anew"]
    for name in names: shutil.copytree(temp / way, temp / name)      # the heroes as the closed game left them
    shutil.copytree(temp / f"{way}_figures", temp / f"{names[0]}_figures")
    with ThreadPoolExecutor(2) as both: again = list(zip(names, both.map(lambda n: play(n, *more), names)))
    print(way, first)
    if len(first) != 2: bad += 1; print("FAULT: there should be two heroes of their own")
    for name, (figures, x) in again:
        bad += x + (figures != first); print(f"  {name}: {'the same' if figures == first else f'FAULT: {figures}'}")
    return bad

with ThreadPoolExecutor(2) as pool: bad = sum(pool.map(lambda w: one(*w), (("mouse",), ("keys", "--keys"))))
shutil.rmtree(temp, ignore_errors=True)
print("same look: all good" if not bad else f"same look: {bad} faults"); sys.exit(1 if bad else 0)
