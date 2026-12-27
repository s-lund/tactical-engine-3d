"""Loopback-only viewer. Only registered study assets are accessible."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
from urllib.parse import urlsplit
import webbrowser
from library import original_model

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIB = ROOT / "workshop-3d/library"
THREE = ROOT / "map-visualizer/node_modules/three"
TYPES = {
    ".js": "text/javascript",
    ".html": "text/html",
    ".css": "text/css",
    ".glb": "model/gltf-binary",
    ".png": "image/png",
    ".json": "application/json",
    ".webp": "image/webp",
}
FILES = {
    "/": HERE / "index.html",
    "/viewer.js": HERE / "viewer.js",
    "/style.css": HERE / "style.css",
    "/notes.json": HERE / "notes.json",
}
for js in [
    "build/three.module.js",
    "build/three.core.js",
    "examples/jsm/loaders/GLTFLoader.js",
    "examples/jsm/utils/BufferGeometryUtils.js",
    "examples/jsm/utils/SkeletonUtils.js",
    "examples/jsm/environments/RoomEnvironment.js",
]:
    FILES["/three/" + js] = THREE / js


def catalog():
    rows = json.loads((LIB / "compare/viewer_data/models.json").read_text(encoding="utf8"))
    sheets = json.loads(
        (LIB / "compare/viewer_data/sprites/sprites.json").read_text(encoding="utf8")
    )
    subjects = []
    for row in rows:
        kind = row["kind"]
        if row["group"] != "Workshop (monsters)":
            continue
        model = ROOT / row["glb"].lstrip("/")
        original = original_model(model)
        card = json.loads(original.with_suffix(".json").read_text(encoding="utf8"))
        assert card["kind"] == kind
        prefix = "/art/" + kind + "/"
        FILES[prefix + "before.glb"] = original
        for n in [1, 2, 3]:
            FILES[prefix + f"pass{n}.glb"] = model.parents[1] / "studies" / f"pass{n}" / model.name
        folder = ROOT / "assets/sprites" / card["sprite"]
        if not (folder / "source_renders").is_dir():
            folder = folder.parent
        poses = {}
        for pose in sheets[kind]["poses"]:
            frames = []
            for index, face in enumerate(["S", "SW", "W", "NW", "N", "NE", "E", "SE"]):
                stem = kind + ("" if pose == "idle" else "_" + pose)
                name = f"{stem}_{index}_{face}.png"
                file = folder / "source_renders" / name
                if file.exists():
                    FILES[prefix + name] = file
                    frames.append(prefix + name)
            if len(frames) == 8:
                poses[pose] = frames
        assert "idle" in poses
        # The small existing cutouts are only used in the filmstrip.
        thumb = sheets[kind]["poses"]["idle"]
        FILES[prefix + "thumb.webp"] = ROOT / thumb["file"].lstrip("/")
        subjects.append(
            dict(
                kind=kind,
                title=row["title"],
                height=card["height_m"],
                tris=card["triangles"],
                clips=card["animations"],
                poses=poses,
                base=prefix,
                animal=FILES[prefix + "pass3.glb"].is_file(),
                thumb=thumb["w"] / thumb["h"],
            )
        )
    return subjects


class Request(BaseHTTPRequestHandler):
    def do_GET(self):
        key = urlsplit(self.path).path
        if key == "/catalog.json":
            data = CATALOG
            size = len(data)
            mime = TYPES[".json"]
        else:
            path = FILES.get(key)
            if not path or not path.is_file():
                return self.send_error(404)
            mime = TYPES[path.suffix]
            size = path.stat().st_size
            data = None
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            if data is not None:
                self.wfile.write(data)
            else:
                with path.open("rb") as f:
                    shutil.copyfileobj(f, self.wfile)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

    def log_message(self, fmt, *args):
        if args and str(args[1]) != "200":
            super().log_message(fmt, *args)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8166)
    ap.add_argument("--open", action="store_true")
    args = ap.parse_args()
    CATALOG = json.dumps(catalog()).encode()
    url = f"http://127.0.0.1:{args.port}/"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Request)
    except OSError:
        if not args.open:
            raise
        from urllib.request import urlopen

        if urlopen(url + "catalog.json", timeout=2).read() != CATALOG:
            raise
        webbrowser.open(url)
    else:
        print(url, flush=True)
        if args.open:
            webbrowser.open(url)
        with server:
            server.serve_forever()
