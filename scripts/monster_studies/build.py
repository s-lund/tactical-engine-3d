"""Make both rigged revisions beside the 16 Workshop originals. Run with NumPy + SciPy."""

import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

for thread_var in ("MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[thread_var] = "1"

import numpy as np
from scipy.sparse import csr_matrix
from scipy.spatial.transform import Rotation
from sculpt import reshape, sculpt
from library import original_model

ROOT = Path(__file__).resolve().parents[2]
SHOP = ROOT / "workshop-3d"
LIB = SHOP / "library"
INDEX = LIB / "compare/viewer_data/models.json"
ROWS = {
    a["kind"]: a
    for a in json.loads(INDEX.read_text(encoding="utf8"))
    if a["group"] == "Workshop (monsters)"
}
CHECK = SHOP / "monsters/shared/check_creature.py"


class Model:
    """The workshop's uncompressed GLB format. Keep the original skins, clips and extras."""

    def __init__(self, path):
        data = path.read_bytes()
        length = struct.unpack_from("<I", data, 12)[0]
        self.doc = json.loads(data[20 : 20 + length])
        self.blob = bytearray(data[28 + length :])
        self.appended = []
        self.primitives = [p for m in self.doc["meshes"] for p in m["primitives"]]

    def array(self, index):
        a = self.doc["accessors"][index]
        view = self.doc["bufferViews"][a["bufferView"]]
        cols = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        dtype = {5126: "<f4", 5121: "u1", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
        assert "byteStride" not in view and not a.get("normalized")
        return np.frombuffer(
            self.blob, dtype, a["count"] * cols, view.get("byteOffset", 0) + a.get("byteOffset", 0)
        ).reshape(-1, cols)

    def mesh(self, primitive):
        return {key: self.array(i) for key, i in primitive["attributes"].items()}

    def add_view(self, payload):
        views = self.doc["bufferViews"]
        views.append(
            dict(
                buffer=0,
                byteOffset=len(self.blob) + sum(map(len, self.appended)),
                byteLength=len(payload),
            )
        )
        self.appended.append(payload + bytes(-len(payload) % 4))
        return len(views) - 1

    def add_accessor(self, array, dtype="<f4"):
        a = np.asarray(array, dtype=dtype)
        attr = dict(
            bufferView=self.add_view(a.tobytes()),
            componentType={"<f4": 5126, "<u4": 5125, "u1": 5121}[dtype],
            type={1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"}[a.shape[1]],
            count=len(a),
        )
        if a.shape[1] == 3:
            attr.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        self.doc["accessors"].append(attr)
        return len(self.doc["accessors"]) - 1

    def write(self, path):
        for i, a in enumerate(self.doc["accessors"]):
            if "min" in a and self.doc["bufferViews"][a["bufferView"]].get("byteOffset", 0) < len(
                self.blob
            ):
                x = self.array(i)
                a.update(min=x.min(0).tolist(), max=x.max(0).tolist())
        binary = bytes(self.blob) + b"".join(self.appended)
        self.doc["buffers"][0]["byteLength"] = len(binary)
        meta = json.dumps(self.doc, separators=(",", ":"), allow_nan=False).encode()
        meta += b" " * (-len(meta) % 4)
        head = struct.pack("<4sIII4s", b"glTF", 2, 28 + len(meta) + len(binary), len(meta), b"JSON")
        path.write_bytes(head + meta + struct.pack("<I4s", len(binary), b"BIN\0") + binary)

    def joints(self):
        sk = self.doc["skins"][0]
        assert sk["joints"] == list(range(len(sk["joints"])))
        return self.array(sk["inverseBindMatrices"]).reshape(-1, 4, 4)[:, 3, :3]

    def refit(self, kind, height):
        # The same field moves every overlapping part as well as each joint pivot.
        for prim in self.primitives:
            attrs = self.mesh(prim)
            p = attrs["POSITION"]
            p[:] = height * sculpt(
                kind, p.astype(float) / height, attrs["NORMAL"], attrs.get("TANGENT")
            )
        j = self.joints()
        j[:] = -height * reshape(kind, -j.astype(float) / height)

    def finish_shape(self, height):
        nodes = self.doc["nodes"]
        parents = {c: p for p, node in enumerate(nodes) for c in node.get("children", [])}
        shift = np.array(nodes[0]["translation"])
        pieces = [self.mesh(prim)["POSITION"] for prim in self.primitives]
        y = np.concatenate([p[:, 1] for p in pieces])
        scale = height / np.ptp(y)
        j = self.joints()
        j[:] *= scale
        for p in pieces:
            p[:] *= scale
        shift = -j[0] - shift
        for i in range(len(j)):
            nodes[i]["translation"] = ((j[parents[i]] if i else 0) - j[i]).tolist()
        for clip in self.doc["animations"]:
            self.tracks(clip)[0, "translation"][:] += shift

    def tracks(self, clip):
        return {
            (c["target"]["node"], c["target"]["path"]): self.array(
                clip["samplers"][c["sampler"]]["output"]
            )
            for c in clip["channels"]
        }

    def floor(self, correct=None):
        # Exact weighted Y at every baked key. Preserve existing flight and jumps.
        parts = [self.mesh(p) for p in self.primitives]
        count = len(self.joints())
        pos = np.concatenate([m["POSITION"] for m in parts])
        j = np.concatenate([m["JOINTS_0"] for m in parts]).astype(int)
        w = np.concatenate([m["WEIGHTS_0"] for m in parts])
        vi, wi = np.nonzero(w)
        hom = np.column_stack((pos, np.ones(len(pos), dtype="f")))
        weighted = csr_matrix(
            (
                (hom[vi] * w[vi, wi, None]).ravel(),
                (np.repeat(vi, 4), (j[vi, wi, None] * 4 + np.arange(4)).ravel()),
            ),
            shape=(len(pos), count * 4),
        )
        nodes = self.doc["nodes"]
        parents = {c: p for p, node in enumerate(nodes) for c in node.get("children", [])}
        ibm = (
            self.array(self.doc["skins"][0]["inverseBindMatrices"])
            .reshape(-1, 4, 4)
            .transpose(0, 2, 1)
        )
        result = {}
        for clip in self.doc["animations"]:
            tracks = self.tracks(clip)
            tr = tracks[0, "translation"]
            world = np.broadcast_to(np.eye(4), (count, len(tr), 4, 4)).copy()
            for i in range(count):
                world[i, :, :3, 3] = tracks.get((i, "translation"), nodes[i]["translation"])
                if (i, "rotation") in tracks:
                    world[i, :, :3, :3] = Rotation.from_quat(tracks[i, "rotation"]).as_matrix()
                if i:
                    assert parents[i] < i
                    world[i] = world[parents[i]] @ world[i]
            rows = (world[:, :, 1, :] @ ibm).transpose(1, 0, 2).reshape(len(tr), -1).astype("f")
            low = np.concatenate(
                [(weighted @ rows[i : i + 32].T).min(0) for i in range(0, len(tr), 32)]
            )
            name = clip["name"]
            if correct is not None:
                tr[:, 1] += correct[name] - low
            result[name] = np.maximum(0, low)
        return result


def build(item):
    kind, passes, check = item
    game_file = ROOT / ROWS[kind]["glb"].lstrip("/")
    path = original_model(game_file)
    card = json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
    height = card["height_m"]
    model = Model(path)
    original_floor = model.floor()
    model.refit(kind, height)
    base = game_file.parents[1] / "studies"
    model.finish_shape(height)
    model.floor(original_floor)
    for n in passes:
        if n == 2:
            from finish import finish

            finish(model, kind, height)
        dest = base / f"pass{n}" / path.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        model.write(dest)
        new_card = dict(card, version=n + 1, source=dest.parent.relative_to(ROOT).as_posix())
        if n == 2:
            model = Model(dest)
            new_card["triangles"] = sum(
                len(model.array(p["indices"])) // 3 for p in model.primitives
            )
            model.finish_shape(height)
            model.floor(original_floor)
            model.write(dest)
        dest.with_suffix(".json").write_text(
            json.dumps(new_card, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
        )
        print(f"{kind} pass {n} saved", flush=True)
        if check:
            res = subprocess.run(
                [sys.executable, str(CHECK), str(dest), "--source-glb", str(path), "--joins"],
                capture_output=True,
                text=True,
            )
            log = ROOT / "tmp/monster-study-checks" / f"{kind}-{n}.log"
            log.parent.mkdir(exist_ok=True, parents=True)
            log.write_text(res.stdout + res.stderr, encoding="utf8")
            print(f'{kind} pass {n} {"FAIL" if res.returncode else "PASS"}', flush=True)
            if res.returncode:
                return False
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kinds", nargs="*")
    ap.add_argument("--stage", type=int, choices=[1, 2])
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    with concurrent.futures.ProcessPoolExecutor(args.jobs) as pool:
        results = list(
            pool.map(
                build,
                [
                    (k, [args.stage] if args.stage else [1, 2], args.check)
                    for k in args.kinds or ROWS
                ],
            )
        )
    sys.exit(0 if all(results) else 1)
