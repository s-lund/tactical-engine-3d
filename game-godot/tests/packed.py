"""Does the packed game run as a stranger would have it?

    python game-godot/tests/packed.py <folder made by tools/pack.py> [--pace 4] [--limit 90] [--start encounter=attacking&approach=S]
    python game-godot/tests/packed.py <folder> --adventure hollowbeck:bargain [--stop-at 13] [--pace 6] [--limit 1500]

Started from another folder, with nothing but Windows in PATH.  A script plays a whole fight with the mouse; or an adventure: it makes four heroes and a party, saves after
some choices and closes the game, opens it again, loads, finds everything as it was, and plays to the end.  Meanwhile:
  * the server writes down every file it opens (GAME_SERVER_RECORD, complete),
  * the open files and loaded libraries of both programs are looked at about ten times a second (needs psutil; a file that is open for a moment only can slip through),
  * afterwards no process may be left, no file of the project may have been opened, and the package may not contain the path of the project.
"""
import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil

PROJECT = str(Path(__file__).resolve().parents[2])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("--pace", default="4")
    p.add_argument("--limit", default="90")
    p.add_argument("--start", default="encounter=attacking&approach=S")
    p.add_argument("--shots", default="")
    p.add_argument("--adventure", default="")
    p.add_argument("--stop-at", default="13")
    a = p.parse_args()
    folder = Path(a.folder).resolve()
    exe = next(f for f in folder.glob("*.exe"))
    bad = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        record = Path(temp, "record.txt")
        win = os.environ["SystemRoot"]
        keep = ("SystemRoot", "SystemDrive", "windir", "TEMP", "TMP", "APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "ProgramData", "ComSpec", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE")
        env = {k: os.environ[k] for k in keep if k in os.environ} | {"PATH": f"{win}\\System32;{win}", "GAME_SERVER_RECORD": str(record)}
        seen, family, looks = set(), {}, 0

        def play(name, *args):
            nonlocal looks
            began = time.time()
            log = open(Path(temp, name), "w+", encoding="utf-8", errors="replace")
            game = subprocess.Popen([str(exe), "--", "--play", "--pace", a.pace, "--limit", a.limit, "--data", str(Path(temp, "data")), *args, *(["--shots", a.shots] if a.shots else [])], cwd=temp, env=env, stdout=log, stderr=log)
            me = psutil.Process(game.pid)
            while game.poll() is None:
                try:
                    for q in [me, *me.children(recursive=True)]:
                        family[q.pid] = q.exe()
                        seen.update(f.path for f in q.open_files())
                        seen.update(m.path for m in q.memory_maps())
                    looks += 1
                except (psutil.Error, OSError):
                    pass
                time.sleep(.1)
            time.sleep(3)
            log.seek(0)
            text = log.read()
            log.close()
            said = [line for line in text.splitlines() if any(w in line for w in ("fight", "story", "FAULT", "ERROR", "refused", "mouse", "graphics card"))]
            print(f"{name}:", *said[-12:], sep="\n")
            print(f"{time.time() - began:.0f} s, exit code {game.returncode}, programs: {sorted(set(family.values()))}", flush=True)
            if game.returncode or "FAULT" in text or "SCRIPT ERROR" in text:
                bad.append(f"{name}: the scripted game had a fault or did not come to its end")

        if a.adventure:
            story = ["--menus", "--adventure", a.adventure, "--heroes", "4"]
            play("saves", *story, "--stop-at", a.stop_at)
            play("loads", *story, "--resume")
        else:
            play("fight", "--start", a.start)
        opened = {line.split(" ", 1)[1] for line in record.read_text(encoding="utf-8").splitlines() if " " in line and not line.startswith("import ")} if record.exists() else set()
        if not opened:
            bad.append("the server recorded nothing")
        inside = lambda f: os.path.normcase(f).startswith(os.path.normcase(PROJECT) + os.sep)
        strange = sorted(f for f in opened | seen if inside(f))
        print(f"{len(opened)} files and folders recorded by the server, {len(seen)} seen open in {looks} looks, {len(strange)} of them in the project")
        elsewhere = sorted({f for f in opened | seen if not inside(f) and not os.path.normcase(f).startswith((os.path.normcase(str(folder)), os.path.normcase(win), os.path.normcase(temp), os.path.normcase(str(Path(temp).resolve()))))})
        print("outside the package, Windows and the test folder:", *elsewhere[:25], sep="\n  ")
        bad += [f"opened: {f}" for f in strange[:20]]
        bad += [f"still running: {pid} {name}" for pid, name in family.items() if psutil.pid_exists(pid) and psutil.Process(pid).exe() == name]
    names = [os.path.basename(PROJECT).encode(), PROJECT.encode(), PROJECT.replace("\\", "/").encode()]
    for f in folder.rglob("*"):
        if f.is_file() and f.suffix in (".pck", ".json", ".yaml", ".cfg", ".py", ".pyc", ".txt", ".md"):
            with open(f, "rb") as h:
                tail = b""
                while part := h.read(1 << 24):
                    for n in names[1:]:
                        if n.lower() in (tail + part).lower():
                            bad.append(f"names the project folder: {f.relative_to(folder)}")
                    tail = part[-200:]
    print("\n".join("FAULT " + b for b in bad) if bad else "all good")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
