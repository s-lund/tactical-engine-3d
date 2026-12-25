"""Starts the rules server for the Godot game and ends it with the game.

    python serve.py --backend ../../engine-backend --data <folder for saves> --tell <file> --parent <process id>

The server gets a free port on 127.0.0.1 only.  As soon as it answers, <file> says {"port": ..., "pid": ...}.
When the process --parent ends, by itself or by a crash, the server finishes what it is doing and ends too, so that none is left behind.
engine-backend itself is not changed and does not know about this file.
"""
import argparse
import json
import os
import socket
import sys
import threading
import time
from pathlib import Path


def wait_for_end(pid: int) -> None:
    if os.name == "nt":
        import ctypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = ctypes.c_void_p
        kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        handle = kernel.OpenProcess(0x00100000, False, pid)      # SYNCHRONIZE
        if handle:
            kernel.WaitForSingleObject(handle, 0xFFFFFFFF)
        return
    while True:
        try:
            os.kill(pid, 0)
        except OSError:
            return
        time.sleep(.5)


def record(file: str) -> None:
    """For tests: writes down every file the server opens and every program or library it loads (environment variable GAME_SERVER_RECORD)."""
    out, seen = open(file, "a", encoding="utf-8", buffering=1), set()

    def hook(event, args):
        if event in ("open", "os.listdir", "os.scandir", "import", "ctypes.dlopen", "subprocess.Popen", "sqlite3.connect"):
            name = args[1] if event == "import" else args[0]
            if isinstance(name, (str, bytes, os.PathLike)) and name and name not in seen:
                seen.add(name)
                out.write(f"{event} {os.path.abspath(os.fsdecode(name))}\n")
    sys.addaudithook(hook)


def main() -> None:
    if os.environ.get("GAME_SERVER_RECORD"):
        record(os.environ["GAME_SERVER_RECORD"])
    p = argparse.ArgumentParser()
    p.add_argument("--backend", required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--tell", required=True)
    p.add_argument("--parent", type=int, default=0)
    p.add_argument("--log", default="")
    a = p.parse_args()
    backend, data, tell = Path(a.backend).resolve(), Path(a.data).resolve(), Path(a.tell).resolve()
    data.mkdir(parents=True, exist_ok=True)
    if a.log:
        out = open(a.log, "w", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = out
    os.environ["ENGINE_DATA_DIR"] = str(data)
    os.chdir(backend)
    sys.path.insert(0, str(backend))
    import uvicorn

    s = socket.socket()
    s.bind(("127.0.0.1", 0))

    class Server(uvicorn.Server):
        async def startup(self, sockets=None):
            await super().startup(sockets)
            if self.started:
                part = tell.with_suffix(".part")
                part.write_text(json.dumps({"port": s.getsockname()[1], "pid": os.getpid()}))
                part.replace(tell)

    server = Server(uvicorn.Config("main:app", log_level="warning", timeout_graceful_shutdown=2))

    def follow() -> None:
        wait_for_end(a.parent)
        server.should_exit = True
        time.sleep(5)
        os._exit(0)

    if a.parent:
        threading.Thread(target=follow, daemon=True).start()
    server.run(sockets=[s])


if __name__ == "__main__":
    main()
