"""Reading, joining and writing GLB files, as much of it as import_models.py needs."""
import io, json, os, struct
import numpy as np
from PIL import Image

KIND = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
CODE = {np.dtype(v).char: k for k, v in KIND.items()}
WIDTH = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)


class Glb:
    def __init__(self, path):
        b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]
        self.g = json.loads(b[20:20 + n]); self.b = bytearray(b[28 + n:])
        for k in ("nodes", "meshes", "materials", "textures", "images", "samplers", "accessors", "bufferViews", "animations"): self.g.setdefault(k, [])

    # ---------------------------------------------------------------- numbers
    def read(self, i):
        """An accessor as an array; whole numbers that stand for 0..1 come back as such."""
        a = self.g["accessors"][i]; v = self.g["bufferViews"][a["bufferView"]]; t = np.dtype(KIND[a["componentType"]]); w = WIDTH[a["type"]]
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0); step = v.get("byteStride") or t.itemsize * w
        raw = np.frombuffer(self.b, np.uint8, count=(a["count"] - 1) * step + t.itemsize * w, offset=at)
        x = np.lib.stride_tricks.as_strided(raw, (a["count"], t.itemsize * w), (step, 1)).copy().view(t).reshape(a["count"], w)
        return x.astype(np.float32) / np.iinfo(t).max if a.get("normalized") else x

    def bytes(self, data, **more):
        self.b.extend(b"\0" * (-len(self.b) % 4)); self.g["bufferViews"].append(dict(buffer=0, byteOffset=len(self.b), byteLength=len(data), **more)); self.b.extend(data)
        return len(self.g["bufferViews"]) - 1

    def write(self, a, kind, normalized=False, bounds=False):
        a = np.ascontiguousarray(a); more = dict(normalized=True) if normalized else {}
        if bounds: more |= dict(min=np.atleast_1d(a.min(0)).tolist(), max=np.atleast_1d(a.max(0)).tolist())
        self.g["accessors"].append(dict(bufferView=self.bytes(a.tobytes()), componentType=CODE[a.dtype.char], count=len(a), type=kind, **more))
        return len(self.g["accessors"]) - 1

    # ---------------------------------------------------------------- pictures
    def picture(self, i):
        v = self.g["bufferViews"][self.g["images"][i]["bufferView"]]; at = v.get("byteOffset", 0)
        return Image.open(io.BytesIO(bytes(self.b[at:at + v["byteLength"]])))

    def set_picture(self, i, im):
        f = io.BytesIO(); alpha = im.mode == "RGBA"; im.save(f, "PNG" if alpha else "JPEG", **({} if alpha else dict(quality=93, subsampling=0)))
        self.g["images"][i] |= dict(bufferView=self.bytes(f.getvalue()), mimeType="image/png" if alpha else "image/jpeg")

    # ---------------------------------------------------------------- joining
    def take(self, other, mesh):
        """Copies one mesh of another file with everything it needs.  Returns its number here."""
        g, o = self.g, other.g; done = {}

        def accessor(i):
            if ("a", i) not in done: a = o["accessors"][i]; done["a", i] = self.write(other.read(i) if not a.get("normalized") else self._raw(other, i), a["type"], a.get("normalized", False), "min" in a)
            return done["a", i]

        def texture(i):
            if ("t", i) not in done:
                t = dict(o["textures"][i]); s = o["images"][t["source"]]; v = o["bufferViews"][s["bufferView"]]; at = v.get("byteOffset", 0)
                g["images"].append(dict(s, bufferView=self.bytes(bytes(other.b[at:at + v["byteLength"]])))); t["source"] = len(g["images"]) - 1
                if "sampler" in t: g["samplers"].append(o["samplers"][t["sampler"]]); t["sampler"] = len(g["samplers"]) - 1
                g["textures"].append(t); done["t", i] = len(g["textures"]) - 1
            return done["t", i]

        def material(i):
            if ("m", i) not in done:
                m = json.loads(json.dumps(o["materials"][i]))
                for x in textures(m): x["index"] = texture(x["index"])
                g["materials"].append(m); done["m", i] = len(g["materials"]) - 1
            return done["m", i]
        m = json.loads(json.dumps(o["meshes"][mesh]))
        for p in m["primitives"]:
            p["attributes"] = {k: accessor(i) for k, i in p["attributes"].items()}
            if "indices" in p: p["indices"] = accessor(p["indices"])
            if "material" in p: p["material"] = material(p["material"])
            for t in p.get("targets", []): t.update({k: accessor(i) for k, i in t.items()})
        g["meshes"].append(m); g["extensionsUsed"] = sorted({*g.get("extensionsUsed", []), *o.get("extensionsUsed", [])}) or g.pop("extensionsUsed", None) or []
        return len(g["meshes"]) - 1

    @staticmethod
    def _raw(other, i):
        a = other.g["accessors"][i]; t = KIND[a["componentType"]]; return np.round(other.read(i) * np.iinfo(t).max).astype(t)

    # ---------------------------------------------------------------- saving
    def save(self, path):
        """Writes the file with only what is still used."""
        g = self.g; used = set(); pics = set()
        for m in g["materials"]: pics |= {g["textures"][x["index"]]["source"] for x in textures(m)}
        def walk(x):
            for p in x["primitives"]: used.update(p["attributes"].values()); used.update([p["indices"]] if "indices" in p else []); [used.update(t.values()) for t in p.get("targets", [])]
        for m in g["meshes"]: walk(m)
        for s in g.get("skins", []): used.add(s["inverseBindMatrices"])
        for a in g["animations"]: [used.update((s["input"], s["output"])) for s in a["samplers"]]
        views, out, new = {}, bytearray(), []
        def view(i):
            if i not in views:
                v = dict(g["bufferViews"][i]); at = v.get("byteOffset", 0); out.extend(b"\0" * (-len(out) % 4)); data = self.b[at:at + v["byteLength"]]; v["byteOffset"] = len(out); out.extend(data); new.append(v); views[i] = len(new) - 1
            return views[i]
        for i, a in enumerate(g["accessors"]):
            if i in used: a["bufferView"] = view(a["bufferView"])
            else: a.clear(); a.update(componentType=5121, count=1, type="SCALAR")      # keeps the numbering; an accessor without a buffer is all zero
        for i, im in enumerate(g["images"]):
            if i in pics: im["bufferView"] = view(im["bufferView"])
        if len(pics) < len(g["images"]):
            keep = sorted(pics); g["images"] = [g["images"][i] for i in keep]; g["textures"] = [dict(t, source=keep.index(t["source"]) if t["source"] in pics else 0) for t in g["textures"]]
        g["bufferViews"] = new; out.extend(b"\0" * (-len(out) % 4)); g["buffers"] = [dict(byteLength=len(out))]
        for k in [k for k, v in g.items() if v == [] or v is None]: del g[k]
        h = json.dumps(g, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4); os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".part", "wb") as f: f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(h) + len(out)) + struct.pack("<I4s", len(h), b"JSON") + h + struct.pack("<I4s", len(out), b"BIN\0") + out)
        os.replace(path + ".part", path); return os.path.getsize(path)


def textures(m):
    """Every place in a material that names a picture."""
    p = m.get("pbrMetallicRoughness", {}); return [x for x in (p.get("baseColorTexture"), p.get("metallicRoughnessTexture"), m.get("normalTexture"), m.get("occlusionTexture"), m.get("emissiveTexture")) if x]
