"""Build the third, animal-specific sculpt from each finished study."""

import argparse
import concurrent.futures
import json
import subprocess
import sys
import time
from build import Model, ROOT, ROWS, CHECK
import numpy as np
from scipy.spatial.transform import Rotation
from anatomy import ANIMALS, HORSE, BEAR, BRINDLE, LEAN, shape
from groom import comb, pelt, animal_details
from library import original_model
from sculpt import bell, ramp, sculpt


def features(kind, idx, p):
    x, y, z = p.T
    s, a = np.sign(x), abs(x)
    if kind == HORSE:
        if idx in (11, 12):
            t = ramp(y, 90, 96.8)
            x = x + s * (0.36 * (a - 3.5) + 1.4 * t)
            y = y + 5.9 * t
            z = z + 1.5 * t
        elif idx == 13:
            brow = bell(y, 80.5, 2.1) * ramp(a, 2.1, 4.7)
            x = x - s * 1.52 * brow
            y = y + 1.6 * bell(y, 80.6, 3.8) * ramp(a, 3, 5)
            # Cover the poll above the eyes. Pull the bottom edge back
            # from the nostrils, with a shorter bridge like the drawing.
            up = ramp(y, 81, 89)
            y = y + 3.1 * up + 1.9 * ramp(y, 73, 64)
            z = z + 2.05 * bell(y, 86, 6) - 1.1 * ramp(y, 73, 64)
        elif idx in (5, 6):
            snout = ramp(z, 47, 54) * ramp(y, 69, 63)
            y = y - 1.6 * snout
            x = x * (1 + 0.11 * snout)
        elif idx in (14, 15):
            cheek = bell(y, 81, 5) * ramp(a, 3.6, 5)
            x = x + s * 1.25 * cheek
            z = z - 0.9 * cheek
        elif idx in (1, 2, 3, 4):
            y = y - 0.36 * ramp(y, 0, 6)
        elif idx == 29:
            x = x * 1.22
            y = y - 1.6 * ramp(y, 73, 86)
    elif kind == BEAR and idx < 4:
        z0 = 42 if idx <= 1 else -21.4
        z = z0 + 0.69 * (z - z0)
        if idx <= 1:
            y = 1.6 + (y - 1.6) * 0.57
        else:
            y = y + 0.3
    elif kind == BEAR and idx in (6, 7, 8, 9):
        y = y + 1.29 * ramp(z, 60, 74)
    elif kind == BEAR and idx in (16, 17):
        crest = ramp(y, 82, 92)
        x = x + s * ((a - 12) * 0.19 + 1.75 * crest)
        z = z + 1.5 * crest + 0.26 * (z - 49)
        y = y + 3.1 * crest
    elif kind in (LEAN, BRINDLE) and idx in (17, 19):
        heavy = kind == BRINDLE
        t = ramp(y, 91 if heavy else 95, 74 if heavy else 81)
        u = ramp(a, 10, 16)
        # Tip forward and fold inwards. Asymmetry leaves a listening ear.
        mid = 68 if heavy else 77
        x = (
            x
            + s * u * (1.6 if heavy else 0.83)
            - s * t * (1.63 if heavy else 1.65)
            - s * u * (z - mid) * 0.23
        )
        y = y + 2.4 * u - (3.55 + 1.25 * s) * t - (z - mid) * u * 0.27
        z = z + u * 2.5 + (z - mid) * 0.23 + 2.1 * t
    elif kind in (LEAN, BRINDLE) and idx < 4:
        z0 = (47 if idx < 2 else -36.8) if kind == BRINDLE else (52 if idx < 2 else -47)
        z = z0 + 0.72 * (z - z0)
    if kind != HORSE:
        # Clear the upper palate and bring the submerged tongue and teeth
        # above the skin of the lower jaw. Preserve the hanging outer lip.
        index = idx + (1 if kind == BEAR and idx >= 5 else 0)
        height, front, half = {BEAR: (53, 69, 5), BRINDLE: (62, 88, 7), LEAN: (69, 102, 5)}[kind]
        if index == 6:
            recess = (
                ramp(y, height + 5, height)
                * ramp(z, front - 5, front)
                * ramp(a, half + 1, half - 1)
            )
            y = y + 1.6 * recess
        if index == 9:
            x = x * 0.67
            y = y + 2.34
            z = z - 1.6 * ramp(z, front - 4, front + 4)
        if index == 10:
            y = y + 2.3
            z = z - 1.85 * ramp(z, front, front + 6)
        if index == 11:
            y = height + 1.4 + (y - height - 1) * 1.46
    # Keep lids, iris, corneal highlight and rim in one coordinate system.
    iris, u, v, w, amount, rise, push = {
        HORSE: (7, 4.51, 80.46, 46.1, 1.48, 0.85, 0.58),
        BEAR: (12, 6.72, 66.77, 62.83, 1.61, 0.12, 0.76),
        BRINDLE: (13, 8.2, 77.54, 81.97, 1.11, 0.21, 1.06),
        LEAN: (13, 6.42, 83.43, 92.21, 1.03, 0.08, 0.55),
    }[kind]
    if iris <= idx <= iris + 3:
        x = s * (u + (a - u) * amount + rise)
        y = v + (y - v) * (amount + (0.41 if kind != HORSE else 0.13))
        z = w + (z - w) * amount + push
    if kind in (LEAN, BRINDLE):
        # Lift the inner brow and relax the outer corner of each eye.
        fold = bell(y, v + 1, 6.5) * bell(abs(x), u, 5) * bell(z, w, 6)
        y = y + (1.05 - 0.33 * (abs(x) - u)) * fold
        z = z + 0.26 * bell(y, v + 4, 2) * fold
        if idx == 6:
            y = y + 0.75 * bell(y, v + 2, 1.8) * fold
            # At the stop the planes break over the root of the nose.
            z = z + 0.85 * bell(abs(x), u, 3.8) * bell(y, v - 3, 2.4) * ramp(z, w - 6, w)
    elif kind == BEAR and idx == 5:
        eye = bell(abs(x), 6.7, 3.25) * bell(z, 63, 5)
        y = y + 0.88 * bell(y, 68.4, 1.9) * eye
        z = z - 0.67 * bell(y, 67, 2.3) * eye
    return shape(kind, np.column_stack((x, y, z)))


def remodel(m, k, h):
    if k == HORSE:
        from barding import finish_horse, fittings
    unit = h / 100
    meshes = [m.mesh(prim) for prim in m.primitives]
    old = [a["POSITION"].astype(float) / unit for a in meshes]
    rng = np.random.default_rng(413)
    fur = (
        {18: 4, 19: 5, 20: 16, 21: 17, 22: 6}
        if k == BEAR
        else {20: 4, 21: 6, 22: 17, 23: 19, 24: 5, 25: 7}
    )
    for i, (a, p) in enumerate(zip(meshes, old)):
        mat = m.doc["materials"][m.primitives[i]["material"]]
        if mat["name"].startswith("fur_"):
            base = fur[i]
            triangles = m.array(m.primitives[base]["indices"]).reshape(-1, 3)
            roots = p.reshape(-1, 3, 3)[:, :2].mean(1)
            comb(k, base, meshes[base], triangles, a, old[base], roots, h, rng)
        else:
            if k == HORSE:
                finish_horse(i, a, p, mat)
            else:
                pelt(k, i, a, p)
                if mat["name"].startswith("teeth_"):
                    a["COLOR_0"] *= 4.75
                if mat["name"].startswith("tongue_"):
                    depth = ramp(p[:, 2], p[:, 2].min(), p[:, 2].max())
                    crease = bell(p[:, 0], 0, 1.3)
                    a["COLOR_0"] *= (0.24 + 1.62 * depth**2)[:, None] * (1 - 0.29 * crease[:, None])
            a["POSITION"][:] = unit * sculpt(
                (k, i), p, a["NORMAL"], a.get("TANGENT"), field=lambda key, v: features(*key, v)
            )
        np.clip(a["COLOR_0"], 0, 1, out=a["COLOR_0"])
    j = m.joints()
    j[:] = -unit * shape(k, -j.astype(float) / unit)
    if k == HORSE:
        fittings(m, meshes, unit)
    else:
        animal_details(m, k, meshes, unit)


def pose(m, kind, card):
    """Shape the look and the attack around the authored contact time."""
    for clip in m.doc["animations"]:
        name = clip["name"]
        tracks = m.tracks(clip)
        for channel in clip["channels"]:
            target = channel["target"]
            if target["path"] != "rotation":
                continue
            joint = target["node"]
            bone = m.doc["nodes"][joint]["name"]
            if bone not in ("head", "jaw", "neck", "nape"):
                continue
            sampler = clip["samplers"][channel["sampler"]]
            times = m.array(sampler["input"])[:, 0]
            rotations = tracks[joint, "rotation"]
            # Keep the old rest position at full collapse. Set a softer
            # resting expression wherever a clip meets the idle pose.
            at_rest = {
                "down": 1 - ramp(times, 0, times[-1]),
                "rise": ramp(times, 0, times[-1]),
            }.get(name, 1.0)
            pitch = (
                {HORSE: -2.0, BRINDLE: -5.5, LEAN: -2.1, BEAR: -4.6}[kind] if bone == "head" else 0
            )
            angle = np.ones(len(times)) * pitch * at_rest
            if name == "attack":
                hit = card["animations"][name]["hit"][0]
                accent = (
                    bell(times, hit, 0.195)
                    * ramp(times, 0, 0.26)
                    * ramp(times, times[-1], times[-1] - 0.28)
                )
                if kind in (BRINDLE, LEAN):
                    # The jaw leads the bite and snaps shut on the follow-through.
                    if bone == "jaw":
                        angle += (32 if kind == BRINDLE else 27) * accent
                    if bone == "nape":
                        angle -= 13 * accent
                    if bone == "head":
                        angle -= (23 if kind == BRINDLE else 17) * accent
                elif kind == BEAR and bone == "head":
                    angle -= 22 * accent
                elif kind == HORSE and bone == "head":
                    angle -= 12 * accent
            if np.any(angle):
                rotations[:] = (
                    Rotation.from_quat(rotations) * Rotation.from_euler("x", angle, degrees=True)
                ).as_quat()


def build(item):
    k, check = item
    source = ROOT / ROWS[k]["glb"].lstrip("/")
    base = source.parents[1] / "studies"
    before = base / "pass2" / source.name
    dest = base / "pass3" / source.name
    dest.parent.mkdir(exist_ok=True)
    card = json.loads(before.with_suffix(".json").read_text(encoding="utf8"))
    h = card["height_m"]
    m = Model(before)
    floor = m.floor()
    remodel(m, k, h)
    tmp = dest.with_suffix(".working")
    m.write(tmp)
    m = Model(tmp)
    if k == HORSE:
        from barding import final_profile

        scale = h / 100
        for prim in m.primitives:
            a = m.mesh(prim)
            a["POSITION"][:] = scale * sculpt(
                k,
                a["POSITION"].astype(float) / scale,
                a["NORMAL"],
                a.get("TANGENT"),
                field=final_profile,
            )
        j = m.joints()
        j[:] = -scale * final_profile(k, -j / scale)
    m.finish_shape(h)
    pose(m, k, card)
    m.floor(floor)
    m.write(tmp)
    # On Windows the viewer can hold a read handle for the duration of a
    # download. Keep serving the complete old file until the swap succeeds.
    for attempt in range(10):
        try:
            tmp.replace(dest)
            break
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.25)
    tris = sum(len(m.array(p["indices"])) // 3 for p in m.primitives)
    card.update(version=4, triangles=tris, source=dest.parent.relative_to(ROOT).as_posix())
    dest.with_suffix(".json").write_text(
        json.dumps(card, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )
    print(k, "saved", tris, flush=True)
    if check:
        r = subprocess.run(
            [sys.executable, str(CHECK), str(dest), "--source-glb", str(original_model(source)), "--joins"],
            capture_output=True,
            text=True,
        )
        log = ROOT / "tmp/monster-study-checks" / f"{k}-3.log"
        log.parent.mkdir(exist_ok=True, parents=True)
        log.write_text(r.stdout + r.stderr, encoding="utf8")
        print(k, "FAIL" if r.returncode else "PASS", flush=True)
        return not r.returncode
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kinds", nargs="*")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    todo = args.kinds or ANIMALS
    if set(todo) - set(ANIMALS):
        ap.error("Expected one of " + ", ".join(ANIMALS))
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        results = list(pool.map(build, [(k, args.check) for k in todo]))
    sys.exit(0 if all(results) else 1)
