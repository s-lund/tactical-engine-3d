"""Which files does the rules server open?  Recorded while its own tests run, so that the package gets what is needed and nothing is guessed.

    uv run --project engine-backend --locked python game-godot/tools/record_files.py [what scripts/verify.py understands]

Runs scripts/verify.py with a plug-in for pytest, so it takes as long as the whole check (about 11 minutes); a hook sees every "open", and the stack says who asked.
Writes game-godot/tools/server_files.json: every file of the project that was opened or looked for by the server's own code (not by a test), without the .py files.
"""
import functools
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
BACKEND = PROJECT / "engine-backend"


def pytest_configure(config):
    import atexit
    out, seen, root, back = os.path.join(os.environ["RECORD_FILES"], f"{os.getpid()}.json"), {}, str(PROJECT).lower() + os.sep, str(BACKEND).lower() + os.sep
    skip = tuple(back + d + os.sep for d in ("tests", ".venv", "data"))

    @functools.lru_cache(None)
    def wanted(path):      # its name in the project, or "" for what does not count
        path = os.path.abspath(os.fsdecode(path))
        low = path.lower()
        if not low.startswith(root) or low.startswith(skip) or "__pycache__" in low or low.endswith((".py", ".pyc")):
            return ""
        return os.path.relpath(path, PROJECT).replace(os.sep, "/")

    @functools.lru_cache(None)
    def asker(file):      # code of the server: its name; other code of the project: ""; everything else: None
        if file.startswith("<"):
            return None
        name = os.path.abspath(file).lower()
        if not name.startswith(root) or name == __file__.lower() or "site-packages" in name:
            return None
        return os.path.relpath(name, BACKEND).replace(os.sep, "/") if name.startswith(back) and not name.startswith(skip) else ""

    def note(path, how):
        if isinstance(path, int) or not path:
            return
        name = wanted(path if isinstance(path, (str, bytes)) else os.fspath(path))
        if not name:
            return
        f = sys._getframe(2)
        while f:      # the nearest code of the project decides
            who = asker(f.f_code.co_filename)
            if who is not None:
                if who:
                    seen.setdefault(name, set()).add(how + " " + who)
                return
            f = f.f_back

    sys.addaudithook(lambda event, args: note(args[0], "open") if event == "open" else note(args[0], "list") if event in ("os.listdir", "os.scandir") else None)
    is_file, exists = Path.is_file, Path.exists
    Path.is_file = lambda self, **k: (note(self, "look"), is_file(self, **k))[1]
    Path.exists = lambda self, **k: (note(self, "look"), exists(self, **k))[1]
    atexit.register(lambda: Path(out).write_text(json.dumps({k: sorted(v) for k, v in seen.items()}), encoding="utf-8"))


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        env = os.environ | {"RECORD_FILES": temp, "PYTHONPATH": str(Path(__file__).parent), "PYTEST_ADDOPTS": "-p record_files"}
        good = subprocess.run([sys.executable, str(PROJECT / "scripts/verify.py"), *sys.argv[1:]], cwd=PROJECT, env=env).returncode == 0
        found = {}
        for f in Path(temp).glob("*.json"):
            for k, v in json.loads(f.read_text(encoding="utf-8")).items():
                found.setdefault(k, set()).update(v)
    out = Path(__file__).with_name("server_files.json")
    out.write_text(json.dumps({k: sorted(v) for k, v in sorted(found.items())}, indent=1), encoding="utf-8", newline="\n")
    print(f"{len(found)} files and folders in {out.name}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
