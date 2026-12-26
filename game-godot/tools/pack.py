"""Packs the game with its rules server into one folder that needs nothing else: no Python, no Godot, no project.

    python game-godot/tools/pack.py <new folder outside the project> --godot <Godot program> [--name battle-trial]

A first trial (step 2).  Two things are still makeshift, because nothing was downloaded for it:
  * the program is the Godot editor itself with the game beside it as .pck.  The export templates of the same version are made for this and are smaller.
  * the server runs in a trimmed copy of the Python that uv uses, instead of a program of its own.
What goes in is decided here and by tools/server_files.json (tools/record_files.py), never the player's characters and saves (engine-backend/data).
"""
import argparse
import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

GAME = Path(__file__).resolve().parents[1]
PROJECT = GAME.parent
VENV = PROJECT / "engine-backend/.venv"
BACKEND = Path(os.environ.get("BACKEND") or PROJECT / "engine-backend").resolve()      # the variable BACKEND: a clean copy of the project, while others work on the server
MARK = "packed-by-pack.py.txt"
PYTHON_WITHOUT = {"test", "tests", "idlelib", "tkinter", "turtledemo", "ensurepip", "venv", "lib2to3", "pydoc_data", "site-packages", "__pycache__", "_pytest", "msilib"}
DLL_WITHOUT = re.compile(r"_tkinter|tcl|tk8|tk9|_test|zlib1|\.pdb$|\.ico$", re.I)


def size(p: Path) -> float:
    return (p.stat().st_size if p.is_file() else sum(f.stat().st_size for f in p.rglob("*") if f.is_file())) / 1e6


def packages() -> list[importlib.metadata.Distribution]:
    """What engine-backend/pyproject.toml asks for, and what that needs in turn.  Nothing that is only for tests."""
    import tomllib
    have = {re.sub(r"[-_.]+", "-", d.metadata["Name"]).lower(): d for d in importlib.metadata.distributions(path=[str(VENV / "Lib/site-packages")])}
    todo = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    got = {}
    while todo:
        ask = todo.pop()
        name = re.sub(r"[-_.]+", "-", re.match(r"[\w.-]+", ask)[0]).lower()
        if name in got or "extra ==" in ask or ("sys_platform" in ask and "win32" not in ask) or re.search(r'python_version\s*<|python_full_version\s*<', ask):
            continue
        if name not in have:
            if ";" in ask:
                continue
            sys.exit(f"{name} is missing in {VENV}")
        got[name] = have[name]
        todo += have[name].requires or []
    return [got[k] for k in sorted(got)]


def copy_python(to: Path) -> list[str]:
    home = Path(next(l.split("=", 1)[1].strip() for l in (VENV / "pyvenv.cfg").read_text().splitlines() if l.startswith("home")))
    to.mkdir()
    for f in home.iterdir():
        if f.is_file() and f.suffix in (".exe", ".dll", ".txt"):
            shutil.copy2(f, to)
    shutil.copytree(home / "DLLs", to / "DLLs", ignore=lambda d, n: [x for x in n if DLL_WITHOUT.search(x)])
    shutil.copytree(home / "Lib", to / "Lib", ignore=lambda d, n: [x for x in n if x in PYTHON_WITHOUT])
    site, names = to / "Lib/site-packages", []
    for d in packages():
        names.append(f"{d.metadata['Name']} {d.version}")
        for f in d.files or []:
            a = Path(d.locate_file(f)).resolve()
            if ".." in f.parts or "__pycache__" in f.parts or "tests" in f.parts or not a.is_file():
                continue
            b = site / f
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(a, b)
    return names


def copy_server(to: Path) -> None:
    needed = json.loads((GAME / "tools/server_files.json").read_text(encoding="utf-8"))
    shutil.copy2(GAME / "server/serve.py", to)
    for f in BACKEND.rglob("*.py"):
        r = f.relative_to(BACKEND)
        if r.parts[0] not in ("tests", ".venv", "data") and "__pycache__" not in r.parts:
            (to / "engine-backend" / r).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, to / "engine-backend" / r)
    for name, how in needed.items():
        a, b = BACKEND.parent / name, to / name
        how = [h for h in how if "srd/spell_matrix/" not in h]      # a check of the project (is every spell covered?), not a part of the server
        if not how or name.startswith(("engine-backend/data", "engine-backend/tests", "scripts", "tmp")) or not a.exists():
            continue
        if a.is_dir():
            b.mkdir(parents=True, exist_ok=True)
            continue
        b.parent.mkdir(parents=True, exist_ok=True)
        if any(h.startswith("open") for h in how):
            shutil.copy2(a, b)
        elif not b.exists():
            b.write_bytes(b"")      # the server only looks whether the file is there (character_art.py); the picture itself is in the .pck


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--godot", required=True)
    p.add_argument("--name", default="battle-trial")
    a = p.parse_args()
    out = Path(a.out).resolve()
    if out == PROJECT or PROJECT in out.parents or out in PROJECT.parents:
        sys.exit("The folder has to lie outside the project.")
    if out.exists():
        if any(out.iterdir()) and not (out / MARK).exists():
            sys.exit(f"{out} is not empty and was not made by this script.")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / MARK).write_text("Made by game-godot/tools/pack.py, which may delete and fill this folder again.\n", encoding="utf-8")
    t = time.time()
    r = subprocess.run([a.godot, "--headless", "--path", str(GAME), "--export-pack", "Windows Desktop", str(out / f"{a.name}.pck")], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not (out / f"{a.name}.pck").exists():
        sys.exit(r.stdout[-3000:] + r.stderr[-3000:])
    shutil.copy2(a.godot.replace("_console.exe", ".exe"), out / f"{a.name}.exe")
    (out / "server").mkdir()
    names = copy_python(out / "server/python")
    copy_server(out / "server")
    subprocess.run([str(out / "server/python/python.exe"), "-I", "-m", "compileall", "-q", "-j", "4", "--invalidation-mode", "unchecked-hash", str(out / "server")], check=False)      # the folder may be write-protected later; engine_fingerprint now uses compiled COMBAT_RULES_VERSION rather than scanning .py files, and .py files remain only until bytecode-only packaging switches over
    (out / "licences").mkdir()
    for f in ("NOTICE", "ASSETS.md"):
        if (PROJECT / f).exists():
            shutil.copy2(PROJECT / f, out / "licences")
    print("Python packages:", ", ".join(names))
    for part in (f"{a.name}.exe", f"{a.name}.pck", "server/python", "server/engine-backend", "server/docs", "server/content", "server/assets"):
        if (out / part).exists():
            print(f"{size(out / part):8.1f} MB  {part}")
    print(f"{size(out):8.1f} MB  altogether, {sum(1 for _ in out.rglob('*'))} files, {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
