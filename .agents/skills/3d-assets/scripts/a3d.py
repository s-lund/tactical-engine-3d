#!/usr/bin/env python3
"""The tool of the skill 3d-assets.  One line for each step, results and faults only; full logs lie in tmp/a3d/.

    a3d.py doctor                     is everything there that the work needs?
    a3d.py status  KIND...            drawings, builder, model in the workshop and in the game, movements against drawn poses
    a3d.py start   KIND...            keeps what is there now (model, card, builder): "before" in all pictures, and the way back
    a3d.py build   KIND...            runs the builders side by side
    a3d.py slim    KIND... [--err mm] for builders that do not end in slim_glb.finish(): full-size master to work/, small file in its place
    a3d.py check   KIND...            triangles, normals, seams, loose parts, ground contact, size
    a3d.py through KIND BONES BONES   does one part go through another in any movement?   e.g.  through wyvern "head*" "wing*"
    a3d.py look    KIND... [--clips attack,attack_2] [--zoom 420]     game light, before delivery: drawing beside model, brightness, before/now, film strips
    a3d.py deliver KIND...            into game and sandbox, old pictures aside, Godot reads them in, movement test and demonstrations
    a3d.py present KIND...            official sheets, viewer, QA pictures and the table for the final message
    a3d.py restore KIND [STAMP]       puts back what "start" kept

poses.py (beside this file) tries and searches arm and body poses on the finished skin.
Run from anywhere.  Set GODOT or A3D_PYTHON if a program is not found."""
import argparse, concurrent.futures as cf, datetime, fnmatch, glob, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SHOP = ROOT / "workshop-3d"; LIB = SHOP / "library"; GAME = ROOT / "game-godot"; COMPARE = LIB / "compare"
TEMP = Path(tempfile.gettempdir()); SANDBOX = TEMP / "tactical-godot-sandbox"; STUDIO = TEMP / "tactical-3d-look"; LOGS = ROOT / "tmp" / "a3d"
VIEWER = "http://127.0.0.1:8155/workshop-3d/library/compare/viewer.html"
POSES = ("idle", "attack", "defend", "hit"); CLIPS = ("idle", "walk", "attack", "defend", "hit", "down", "rise")
CLOSEST = 420.0      # pixels for a metre at the closest zoom of the game (stage.gd)


def python():
    """A Python with everything the workshop needs."""
    need = "import numpy, scipy, PIL, numba, skimage"
    for p in (os.environ.get("A3D_PYTHON"), sys.executable, *(str(Path.home() / d / "python.exe") for d in ("anaconda3", "miniconda3", "miniforge3")), shutil.which("python3"), shutil.which("python")):
        if p and os.path.exists(p) and subprocess.run([p, "-c", need], capture_output=True).returncode == 0: return p


if __name__ == "__main__" and not os.environ.get("A3D_CHILD"):
    try: import numba, numpy, PIL, scipy, skimage  # noqa: F401
    except ImportError:
        other = python()
        if not other: raise SystemExit("No Python with numpy, scipy, Pillow, numba and scikit-image was found. Set A3D_PYTHON to one.")
        raise SystemExit(subprocess.run([other, *sys.argv], env={**os.environ, "A3D_CHILD": "1"}).returncode)

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

sys.path.insert(0, str(HERE))
PY = sys.executable


def godot():
    found = [os.environ.get("GODOT"), *sorted(glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft/WinGet/Packages/GodotEngine*/Godot*console.exe")), reverse=True), shutil.which("godot_console"), shutil.which("godot")]
    return next((f for f in found if f and os.path.exists(f)), None)


def run(cmd, log, limit=300, cwd=ROOT, env=None):
    """Runs a program with a time limit, keeps all it says in tmp/a3d/<log>.txt, returns (exit code, text)."""
    LOGS.mkdir(parents=True, exist_ok=True); f = LOGS / f"{log}.txt"; t = time.time()
    try: r = subprocess.run([str(c) for c in cmd], cwd=cwd, env={**os.environ, "PYTHONIOENCODING": "utf8", **(env or {})}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limit); code, text = r.returncode, r.stdout.decode("utf8", "replace")
    except subprocess.TimeoutExpired as e: code, text = 124, (e.stdout or b"").decode("utf8", "replace") + f"\nstopped after {limit} s"
    f.write_text(text, encoding="utf8"); return code, text, time.time() - t


def side_by_side(f, kinds, most=None):
    with cf.ThreadPoolExecutor(most or max(2, min(6, (os.cpu_count() or 4) // 4))) as ex: return list(ex.map(f, kinds))


# ---------------------------------------------------------------- where things are
def card_of(kind, where="game"):
    p = {"game": GAME / "models" / kind / f"{kind}.json", "shop": home(kind) / f"{kind}.json"}[where]; return json.loads(p.read_text(encoding="utf8")) if p.exists() else {}


def home(kind):
    """Folder of the finished model in the workshop.  A new kind goes to library/monsters."""
    for g in ("monsters", "people", "props", "scenery", "characters"):
        for p in (LIB / g / kind / "game", LIB / g / kind):
            if (p / f"{kind}.glb").exists(): return p
    return LIB / "monsters" / kind / "game"


def builder(kind):
    for p in (SHOP / "monsters" / kind / "build.py", LIB / "people" / kind / "build.py", LIB / "props" / kind / "build.py", SHOP / kind / "character.py", SHOP / "monsters" / kind / "character.py"):
        if p.exists(): return p
    for p in sorted((LIB / "people").glob("*.py")) + sorted((SHOP / "battle-map" / "tools").rglob("*.py")):
        if f'"{kind}"' in p.read_text(encoding="utf8", errors="ignore"): return p


def drawings(kind):
    """{pose: sheet} of the sprites this kind is measured against, and the folder with the large single views."""
    sys.path.insert(0, str(GAME / "tools"))
    try: import import_models as IM; sheets = {p: ROOT / "assets" / s for p, s in IM.bindings().get(kind, {}).items()}
    except Exception: sheets = {}
    if not sheets:
        for f in (ROOT / "assets" / "sprites").rglob(f"{kind}*_spritesheet_2048x256.png"): rest = f.name[len(kind):].split("_spritesheet")[0].strip("_"); sheets[rest or "idle"] = f
    folder = next((d for f in sheets.values() for d in (f.parent / "source_renders", f.parent.parent / "source_renders") if d.is_dir()), None); return sheets, folder


def kept(kind):
    return sorted((COMPARE / kind / "before").glob("2*")) if (COMPARE / kind / "before").is_dir() else []


def master(kind): return SHOP / "monsters" / kind / "work" / f"{kind}_full.glb"


# ---------------------------------------------------------------- steps
def doctor(a):
    good = True
    def say(ok, what, how=""):
        nonlocal good; good &= bool(ok); print(("ok       " if ok else "MISSING  ") + what + ("" if ok else "   " + how))
    say(PY, f"Python {sys.version.split()[0]} with numpy, scipy, Pillow, numba, scikit-image: {PY}"); g = godot(); say(g, f"Godot: {g}", "winget install GodotEngine.GodotEngine, or set GODOT")
    say(shutil.which("node"), "Node"); import slim_glb; say(slim_glb.SIMPLIFIER.exists(), "three.js with its simplifier", "npm ci in map-visualizer"); say(SHOP.is_dir(), "workshop-3d/ (local only, not in Git)", "without it nothing can be built")
    b = sorted(glob.glob(os.path.join(os.environ.get("ProgramFiles", ""), "Blender Foundation/Blender*/blender.exe"))); say(b or shutil.which("blender"), f"Blender: {(b or [''])[-1]}", "only the shade bake and check --joins need it"); say((SANDBOX / "project.godot").exists(), f"sandbox copy of the game: {SANDBOX}", "a3d.py deliver makes it"); up = alive(); print(("ok       " if up else "off      ") + f"viewer {VIEWER}" + ("" if up else "   python workshop-3d/library/compare/serve_viewer.py 8155")); return not good


def alive():
    try: return urllib.request.urlopen(VIEWER, timeout=4).status == 200
    except Exception: return False


def status(a):
    from glb import Glb
    for k in a.kinds:
        sheets, big = drawings(k); b = builder(k); h = home(k) / f"{k}.glb"; g = GAME / "models" / k / f"{k}.glb"; print(f"== {k}")
        print("  drawings   " + (", ".join(p for p in sheets) if sheets else "NONE: there is nothing to measure a model against. Make the sprite first (skill asset-creation) or ask for a picture") + (f"   large views: {big.relative_to(ROOT).as_posix()}" if big else ""))
        print(f"  builder    {b.relative_to(ROOT).as_posix() if b else 'none: new, see references/builders.md'}")
        for name, f in (("workshop", h), ("game", g)):
            if f.exists(): x = Glb(f); print(f"  {name:10s} {x.size / 1e6:.2f} MB, {x.triangles():,} triangles, {len(x.doc.get('images', []))} pictures, {len(x.parts())} materials")
            else: print(f"  {name:10s} no model yet")
        c = card_of(k) or card_of(k, "shop"); moves = c.get("animations", {})
        if moves:
            print(f"  card       {c.get('height_m')} m, {'x'.join(map(str, c.get('footprint', [])))} tiles; " + ", ".join(f"{n} {m['seconds']:.1f} s" + (f" hit {m['hit']}" if "attack" in n else "") for n, m in moves.items()))
            weak = [f"no {n}" for n in CLIPS if n not in moves] + [f"{n} is short ({m['seconds']:.1f} s, {len(m.get('hit', []))} blow)" for n, m in moves.items() if "attack" in n and (m["seconds"] < 1.5 or len(m.get("hit", [])) < 2)] + [f"drawn pose {p} has no movement" for p in sheets if p not in moves and p in POSES]
            if weak: print("  to look at " + "; ".join(weak))
        if kept(k): print(f"  kept       {', '.join(p.name for p in kept(k))}")


def start(a):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    for k in a.kinds:
        d = COMPARE / k / "before" / stamp; g = GAME / "models" / k; h = home(k); src = g if (g / f"{k}.glb").exists() else h
        if not (src / f"{k}.glb").exists(): print(f"{k}: new, nothing to keep"); continue
        d.mkdir(parents=True, exist_ok=True)
        for e in ("glb", "json"): (src / f"{k}.{e}").exists() and shutil.copy2(src / f"{k}.{e}", d)
        b = builder(k)
        for f in (b.parent.glob("*.py") if b and b.parent.name == k else [b] if b else []): (d / "source").mkdir(exist_ok=True); shutil.copy2(f, d / "source")
        if master(k).exists(): shutil.copy2(master(k), d)
        print(f"{k}: kept in {d.relative_to(ROOT).as_posix()}")


def restore(a):
    k = a.kinds[0]; all_ = kept(k); d = next((p for p in all_ if p.name == a.kinds[1]), None) if len(a.kinds) > 1 else all_[-1] if all_ else None
    if not d: raise SystemExit(f"{k}: nothing kept" + (f" under that name, there is {[p.name for p in all_]}" if all_ else ""))
    h = home(k); b = builder(k); h.mkdir(parents=True, exist_ok=True)
    for e in ("glb", "json"): shutil.copy2(d / f"{k}.{e}", h)
    if (h.parent / f"{k}.glb").exists(): shutil.copy2(d / f"{k}.glb", h.parent)
    if (d / f"{k}_full.glb").exists(): shutil.copy2(d / f"{k}_full.glb", master(k))
    for f in (d / "source").glob("*.py") if b and b.parent.name == k else []: shutil.copy2(f, b.parent)
    print(f"{k}: {d.name} is back in the workshop. Now: a3d.py deliver {k}")


def build(a):
    def one(k):
        b = builder(k)
        if not b: return f"{k}: no builder", 1
        code, text, t = run([PY, b], f"build_{k}", 900); lines = [l.strip()[:200] for l in text.splitlines() if any(w in l for w in ("rror", "loose", "FAIL", "  slim ", "WARN"))]; return f"{k}: exit {code}, {t:.0f} s\n" + "\n".join("    " + l for l in (lines or text.splitlines()[-3:])[-12:]), code
    r = side_by_side(one, a.kinds); print("\n".join(x for x, _ in r)); return any(c for _, c in r)


def slim(a):
    import slim_glb
    from glb import Glb
    def one(k):
        h = home(k); f = master(k); has = f.exists() and Glb(f).triangles() > Glb(h / f"{k}.glb").triangles() and f.stat().st_mtime >= (h / f"{k}.glb").stat().st_mtime - 3600
        if not has: f.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(h / f"{k}.glb", f)
        code, text, _ = run([PY, "-c", f"import sys; sys.path.insert(0, {str(HERE)!r}); import slim_glb; slim_glb.again({k!r}, {str(f)!r}, {[str(p) for p in (h / f'{k}.glb', h.parent / f'{k}.glb') if p.exists()]!r}, {str(h / f'{k}.json')!r}, err={a.err!r}, thin={tuple(a.thin.split(','))!r})"], f"slim_{k}", 400); return text.strip()[-600:] if code else "\n".join(l for l in text.splitlines() if "slim" in l or "keep" in l), code
    r = side_by_side(one, a.kinds); print("\n".join(x for x, _ in r)); return any(c for _, c in r)


def check(a):
    from glb import Glb, health
    shared = SHOP / "monsters" / "shared" / "check_creature.py"; normals = SHOP / "monsters" / "black_dragon" / "scan_normals.py"
    def one(k):
        f = home(k) / f"{k}.glb"; g = Glb(f); bad, note = [], []; V, F, J, _ = g.whole(); h = health(V, F); note.append(f"{g.size / 1e6:.2f} MB, {len(F):,} triangles, {h['by_place']} pieces")
        if h["open_edges"]: bad.append(f"{h['open_edges']} open edges")
        if h["by_number"] != h["by_place"]: bad.append(f"seams not linked: {h['by_number']} pieces by number, {h['by_place']} by place")
        full = [x for x in (SHOP / "monsters" / k / "work" / f"{k}_full.glb", f.parent.parent / "work" / f"{k}_full.glb") if x.exists()]
        if g.size > 5e6 and not any(x.stat().st_size > 2 * g.size for x in full): bad.append("larger than 5 MB and no full-size master: was it shrunk?")
        if g.size > 8e6: bad.append("larger than 8 MB")
        code, text, _ = run([PY, normals, f], f"normals_{k}", 120)
        if code or "[FAIL]" in text: bad.append("normals: " + next((l.strip()[:150] for l in text.splitlines() if "FAIL" in l or "INSIDE" in l), "see log"))
        if g.doc.get("skins"):
            torn = stretched(g); bad += torn
            dressed = "people" in f.parts      # clothes lie loose on a body: there nothing may float, a creature has to be one piece
            code, text, _ = run([PY, shared, f, "--card", home(k) / f"{k}.json"] + ([] if dressed else ["--joins", "--max-islands", "1"]), f"creature_{k}", 240); clips = sum("[OK]" in l for l in text.splitlines()); note.append(f"{clips} movements on the ground")
            bad += whirled(g)
            if dressed: bad += floating(g)
            if code or "RESULT: PASS" not in text: bad += [l.strip()[:170] for l in text.splitlines() if "FAIL" in l or "!!" in l or "island:" in l][:8] or ["check_creature: see log"]
            missing = [c for c in CLIPS if c not in card_of(k, "shop").get("animations", {})]
            if missing: bad.append("movements missing: " + ", ".join(missing))
        return f"{'FAIL' if bad else 'PASS'} {k}: " + ", ".join(note) + "".join("\n     " + b for b in bad), bool(bad)
    r = side_by_side(one, a.kinds); print("\n".join(x for x, _ in r)); return any(c for _, c in r)


def stretched(g):
    """Skin that is pulled out like chewing gum in a movement: two parts that touch at rest were melted into one (a hand on a thigh, say)."""
    from glb import Moving
    m = Moving(g); stiff = np.concatenate([np.full(g.doc["accessors"][p["attributes"]["POSITION"]]["count"], not g.doc["materials"][p["material"]].get("name", "").startswith(("membrane", "hair", "cloth")) if "material" in p else True) for p in g.parts()])
    E = np.unique(np.sort(np.vstack([m.F[:, :2], m.F[:, 1:], m.F[:, ::2]]), 1), axis=0); E = E[stiff[E].all(1)]; rest = np.linalg.norm(m.V[E[:, 0]] - m.V[E[:, 1]], axis=1); own = m.J[np.arange(len(m.J)), m.W.argmax(1)]; out = {}
    def line(j): i = m.joints[j]; r = [i]; return (lambda: [r.append(m.up[r[-1]]) for _ in iter(lambda: r[-1] in m.up, False)])() and r or r
    L = [line(j) for j in range(len(m.joints))]; far = np.array([[len(set(a) ^ set(b)) for b in L] for a in L])      # steps from bone to bone: a shoulder may stretch, a hand may not hang on a thigh
    for c in m.clips:
        for t in np.linspace(0, m.length(c), 14):
            P = m.at(c, t); d = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); k = (d > 4 * rest) & (d - rest > .05)
            k &= far[own[E[:, 0]], own[E[:, 1]]] > 2
            for a, b in own[E[k]].tolist(): q = tuple(sorted((m.names[a], m.names[b]))); n, w = out.get(q, (0, "")); out[q] = (n + 1, w or f"{c} {t:.2f} s")
    return [f"skin is pulled out between {a} and {b} ({w}): they are melted together at rest" for (a, b), (n, w) in sorted(out.items(), key=lambda x: -x[1][0])[:4] if n > 3]


def whirled(g, deep=60, turn=32):
    """Sixty looks a second, so also between two stored pictures: nothing deeper than `deep` mm in the floor, no long thing in a hand that turns more than `turn` degrees from one look to the next (five turns a second).
    A wrist that takes the long way round between two poses whirls its weapon through the ground within a fifth of a second: no film shows it."""
    from glb import Moving
    m = Moving(g); own = m.J[np.arange(len(m.J)), m.W.argmax(1)]; rest = m.at(next(iter(m.clips)), 0); long = []
    for j in np.unique(own):
        i = np.flatnonzero(own == j); d = rest[i] - rest[i].mean(0); a, b = i[(d @ np.linalg.svd(d[:: max(1, len(d) // 400)], full_matrices=False)[2][0]).argsort()[[0, -1]]]
        if np.linalg.norm(rest[a] - rest[b]) > .7 and ("hand" in m.names[j].lower() or m.names[j].startswith("held")): long.append((m.names[j], a, b))
    keep = np.unique(np.r_[np.arange(0, len(m.V), 4), [x for _, a, b in long for x in (a, b)]]).astype(int); at = {v: i for i, v in enumerate(keep.tolist())}; names = np.array(m.names)[own[keep]]; m.V, m.J, m.W = m.V[keep], m.J[keep], m.W[keep]; bad = []
    def one(c):
        out, last, low, fast = [], {}, (0, 0, ""), (0, 0, "")
        for t in np.arange(0, m.length(c) + 1e-6, 1 / 60):
            V = m.at(c, t); i = V[:, 1].argmin(); low = min(low, (V[i, 1] * 1000, t, str(names[i])))
            for n, a, b in long:
                d = V[at[b]] - V[at[a]]; d /= np.linalg.norm(d)
                if n in last: fast = max(fast, (float(np.degrees(np.arccos(np.clip(d @ last[n], -1, 1)))), t, n))
                last[n] = d
        if low[0] < -deep: out.append(f"{c}: {low[2]} is {-low[0]:.0f} mm in the floor at {low[1]:.2f} s")
        if fast[0] > turn: out.append(f"{c}: what {fast[2]} holds whirls, {fast[0]:.0f} degrees within a sixtieth of a second at {fast[1]:.2f} s")
        return out
    with cf.ThreadPoolExecutor(6) as ex:
        for x in ex.map(one, m.clips): bad += x
    return bad


def floating(g, rest=12, moving=40):
    """Parts of a dressed figure that hang in the air: farther than so many mm from everything that leads back to the body.
    What was dropped in `down` may lie on the floor."""
    from glb import Moving
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    m = Moving(g); names = np.array(m.names); F = m.F; w = np.unique(np.c_[m.V.round(5), m.J[:, 0] * (m.J[:, 0] >= len(g.doc["skins"][0]["joints"]))], axis=0, return_inverse=True)[1].ravel(); n = int(w.max()) + 1
    e = w[np.vstack([F[:, :2], F[:, 1:]])]; lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1]; piece = np.unique(lab[w], return_inverse=True)[1].ravel(); nc = piece.max() + 1
    main = names[m.J[np.arange(len(m.J)), m.W.argmax(1)]]; own = [""] * nc; o = np.argsort(piece, kind="stable"); cut = np.searchsorted(piece[o], np.arange(nc + 1))
    for k in range(nc): a, b = np.unique(main[o[cut[k]:cut[k + 1]]], return_counts=True); own[k] = str(a[b.argmax()])
    tri = np.bincount(piece[F[:, 0]], minlength=nc); small = np.linalg.norm(m.V[F] - m.V[F].mean(1, keepdims=True), axis=2).max(1) * 1000 < 8; big = F[~small]; worst = {}      # large triangles are also felt between their corners
    share = np.array([(a, b, c) for a in range(5) for b in range(5 - a) for c in [4 - a - b]], float) / 4; of = np.r_[piece, np.repeat(piece[big[:, 0]], len(share))]
    def one(ct):
        c, t = ct; V = m.at(c, t) * 1000; Q = np.vstack([V, np.einsum("sk,nkd->nsd", share, V[big]).reshape(-1, 3)]); cell = np.unique((np.c_[np.clip(Q // 5 + 512, 0, 1023), of].astype(np.int64) << np.array([53, 43, 33, 0])).sum(1), return_index=True)[1]; q, own_q = Q[cell], of[cell]; limit = rest if t == 0 else moving
        d, near = cKDTree(q).query(q, k=12, distance_upper_bound=limit + 5, workers=2); a = np.repeat(np.arange(len(q)), 12)[np.isfinite(d).ravel()]; b = near[np.isfinite(d)]; a, b = own_q[a], own_q[b]; k = a != b
        isle = connected_components(coo_matrix((np.ones(k.sum()), (a[k], b[k])), shape=(nc, nc)), directed=False)[1]; size = np.bincount(isle, tri); body = np.zeros(len(size), bool); body[size.argmax()] = True
        while not body.all():      # one at a time, the nearest first: a foot that hangs on a loose leg is not loose itself
            i = np.flatnonzero(~body[isle[own_q]]); d = cKDTree(q[body[isle[own_q]]]).query(q[i], workers=2)[0]; gap = np.full(len(body), np.inf); np.minimum.at(gap, isle[own_q[i]], d); near = ~body & (gap < limit + 1)
            if near.any(): body |= near; continue
            x = int(gap.argmin()); body[x] = True; name = own[max(np.flatnonzero(isle == x), key=lambda p: tri[p])]
            if not (name.startswith("held") and c in ("down", "rise")) and gap[x] > worst.get(name, (0,))[0]: worst[name] = (gap[x], c, t, int(size[x]))
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, [(next(iter(m.clips)), 0.0)] + [(c, m.length(c) * x) for c in m.clips for x in (0.3, 0.55, 0.8)]))
    return [f"{k} floats: {d:.0f} mm from the rest ({c} {t:.2f} s, {q} triangles)" for k, (d, c, t, q) in sorted(worst.items(), key=lambda x: -x[1][0])[:6]]


def sunk(P, Fa, Fb, own):
    """How deep the points of one part lie under the skin of the other: (mm, bone, bone)."""
    from scipy.spatial import cKDTree
    n = np.zeros_like(P); cr = np.cross(P[Fb[:, 1]] - P[Fb[:, 0]], P[Fb[:, 2]] - P[Fb[:, 0]])
    for i in range(3): np.add.at(n, Fb[:, i], cr)
    _, one = np.unique(P.round(2), axis=0, return_inverse=True); one = one.ravel(); w = np.stack([np.bincount(one, n[:, c]) for c in range(3)], 1)[one]; w /= np.maximum(np.linalg.norm(w, axis=1), 1e-9)[:, None]
    ib, ia = np.unique(Fb), np.unique(Fa); d, j = cKDTree(P[ib]).query(P[ia], k=3, distance_upper_bound=90); ok = np.isfinite(d).all(1); ia, j = ia[ok], j[ok]
    if not len(ia): return 0.0, "", ""
    q = ib[j]; h = -((P[ia][:, None] - P[q]) * w[q]).sum(2); h = h.min(1); i = h.argmax(); return float(max(h[i], 0)), str(own[ia[i]]), str(own[q[i, 0]])


def through(a):
    """Edges of one part against the triangles of another, in every movement."""
    from glb import Glb, Moving
    from slim_glb import islands
    k, one, two = a.kinds; m = Moving(Glb(home(k) / f"{k}.glb")); names = np.array(m.names); own = names[m.J[np.arange(len(m.J)), m.W.argmax(1)]]; fits = lambda p: np.array([any(fnmatch.fnmatch(n, q) for q in p.split(",")) for n in own]); A, B = fits(one), fits(two); strong = m.W.max(1) > .6
    if not A.any() or not B.any(): raise SystemExit(f"bones: {', '.join(m.names)}")
    Fa, Fb = m.F[(A & strong)[m.F].all(1)], m.F[(B & strong)[m.F].all(1)]; F = np.vstack([Fa, Fb]); T = np.r_[np.zeros(len(Fa), int), np.ones(len(Fb), int)]; free = True
    for c in m.clips:
        hits, worst = [], (0, "", "")
        for t in np.arange(0, min(m.length(c), 4), 1 / 12):
            P = m.at(c, t) * 1000
            if len(set(islands(P, F, T, 2).tolist())) > 1: continue
            d = max(sunk(P, Fa, Fb, own), sunk(P, Fb, Fa, own)); worst = max(worst, d); hits.append(f"{t:.2f}")
        if hits: deep = worst[0] >= 15; free &= not deep; print(f"{k} {c}: {one} {'GOES THROUGH' if deep else 'touches'} {two}, {worst[0]:.0f} mm deep ({worst[1]} in {worst[2]}), at {', '.join(hits)} s")
    if free: print(f"{k}: {one} never goes through {two} by 15 mm or more (12 looks a second, {len(m.clips)} movements)")
    return not free


# ---------------------------------------------------------------- pictures in the light of the game
def font(n):
    for p in (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"):
        if os.path.exists(p): return ImageFont.truetype(p, n)
    return ImageFont.load_default()


def sheet(rows, file, size=18):
    """rows: [[(picture, text), ...], ...] -> one picture."""
    h = [max(im.height for im, _ in r) + size + 10 for r in rows]; w = max(sum(im.width + 6 for im, _ in r) for r in rows); out = Image.new("RGB", (w, sum(h)), (22, 20, 17)); d = ImageDraw.Draw(out); y = 0
    for r, t in zip(rows, h):
        x = 0
        for im, text in r: out.paste(im, (x, y + size + 8)); d.text((x + 6, y + 2), text, fill=(240, 222, 170), font=font(size)); x += im.width + 6
        y += t
    file.parent.mkdir(parents=True, exist_ok=True); out.save(file); return file


def studio(kinds, before):
    """A copy of the game with only these models in it: as they are in the workshop now, and as they were."""
    for d in ("scripts", "shaders", "scenes", "fonts", "art/ground"):
        if (GAME / d).is_dir(): shutil.copytree(GAME / d, STUDIO / d, dirs_exist_ok=True)
    shutil.copy2(GAME / "project.godot", STUDIO); shutil.copy2(HERE / "view.gd", STUDIO / "scripts" / "a3d_view.gd")
    (STUDIO / "scenes" / "a3d_view.tscn").write_text('[gd_scene format=3]\n\n[ext_resource type="Script" path="res://scripts/a3d_view.gd" id="1"]\n\n[node name="Main" type="Node"]\nscript = ExtResource("1")\n', encoding="utf8")
    for n in ("models", "sprites"): (STUDIO / n).mkdir(exist_ok=True)
    def put(name, src, kind):
        d = STUDIO / "models" / name; d.mkdir(exist_ok=True)
        for e in ("glb", "json"):
            s, t = src / f"{kind}.{e}", d / f"{name}.{e}"
            if s.exists() and (not t.exists() or s.read_bytes() != t.read_bytes()): shutil.copy2(s, t); i = t.with_name(t.name + ".import"); e == "glb" and i.exists() and i.unlink()
    for k in kinds:
        put(k, home(k), k)
        if k in before: put(k + "__before", before[k], k)
        if (GAME / "sprites" / k).is_dir(): shutil.copytree(GAME / "sprites" / k, STUDIO / "sprites" / k, dirs_exist_ok=True)
    code, text, _ = run([godot(), "--headless", "--path", STUDIO, "--import"], "studio_import", 200)
    if code: raise SystemExit("Godot could not read the models in, see tmp/a3d/studio_import.txt")


def shoot(jobs, name, windows=3):
    """Takes the pictures in a few windows at once."""
    LOGS.mkdir(parents=True, exist_ok=True); lots = [jobs[i::windows] for i in range(windows) if jobs[i::windows]]
    def one(i): f = LOGS / f"jobs_{name}_{i}.json"; f.write_text(json.dumps(lots[i]), encoding="utf8"); return run([godot(), "--path", STUDIO, "res://scenes/a3d_view.tscn", "--", "--jobs", f.as_posix()], f"shoot_{name}_{i}", 240)
    with cf.ThreadPoolExecutor(windows) as ex: r = list(ex.map(one, range(len(lots))))
    lost = [j["file"] for j in jobs if "times" not in j and not Path(j["file"]).exists()]
    if any(c for c, _, _ in r) or lost: raise SystemExit(f"pictures are missing, see tmp/a3d/shoot_{name}_*.txt")


def linear(c): c = c / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def look(a):
    kinds = a.kinds; before = {k: kept(k)[-1] for k in kinds if kept(k)}; studio(kinds, before); raw = LOGS / "shots"; shutil.rmtree(raw, ignore_errors=True); raw.mkdir(parents=True); jobs = []; clips = {}
    front, side, back, slant = math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 0.0
    for k in kinds:
        c = card_of(k, "shop"); tall = c.get("height_m", 1.8); moves = c.get("animations", {}); span = max(tall * 1.45, c.get("footprint", [1])[0] * 1.5 * 1.1); fit = 620 / span; drawn = (GAME / "sprites" / k).is_dir()
        for n, t in (("front", front), ("side", side), ("back", back), ("slant", slant)):
            for form in ("sprite", "3d") if drawn else ("3d",):
                for ghost in (False, True): jobs.append(dict(file=(raw / f"{k}_{n}_{form}{'_g' if ghost else ''}.png").as_posix(), kind=k, form=form, turn=t, zoom=fit, w=620, h=620, high=.45, tall=tall, shadow_only=ghost))
        for p in POSES[1:]:
            if p not in moves or not drawn: continue
            for form in ("sprite", "3d"): jobs.append(dict(file=(raw / f"{k}_{p}_{form}.png").as_posix(), kind=k, form=form, clip=p, time=-1, turn=slant, zoom=fit, w=620, h=620, high=.45, tall=tall))
        for n, t, high, clip in (("face", front, .8, "idle"), ("body", slant, .5, "idle"), ("blow", side, .6, "attack")):
            for v in ("", "__before") if k in before else ("",): jobs.append(dict(file=(raw / f"{k}_near_{n}{v}.png").as_posix(), kind=k + v, turn=t, zoom=a.zoom, w=900, h=640, high=high, tall=tall, clip=clip if clip in moves else "idle", time=-1 if clip == "attack" else 0))
        for n, t in (("front", front), ("side", side), ("back", back)): jobs.append(dict(file=(raw / f"{k}_straight_{n}.png").as_posix(), kind=k, turn=t, zoom=700 / (span * .95), w=700, h=700, high=.5, tall=tall, lean=39))
        jobs.append(dict(file=(raw / f"{k}_straight_face.png").as_posix(), kind=k, turn=front, zoom=a.zoom * 2.2, w=700, h=700, high=a.face, tall=tall, lean=39)); jobs.append(dict(file=(raw / f"{k}_straight_face2.png").as_posix(), kind=k, turn=slant, zoom=a.zoom * 2.2, w=700, h=700, high=a.face, tall=tall, lean=39))
        clips[k] = [x for x in (a.clips.split(",") if a.clips else [m for m in moves if m not in ("idle", "walk")]) if x in moves]
        for x in clips[k]:
            T = [moves[x]["seconds"] * i / 11 for i in range(12)]
            for n, t in (("side", side), ("slant", slant)): jobs.append(dict(file=(raw / f"{k}_film_{x}_{n}_%d.png").as_posix(), kind=k, clip=x, times=T, turn=t, zoom=330 / (span * 1.25), w=330, h=330, high=.45, tall=tall))
    shoot(jobs, "look"); I = lambda n: Image.open(raw / f"{n}.png").convert("RGB")
    for k in kinds:
        out = COMPARE / k / "look"; c = card_of(k, "shop"); moves = c.get("animations", {}); drawn = (raw / f"{k}_front_sprite.png").exists(); made = []
        if drawn:
            rows = [[(I(f"{k}_{n}_{f}"), f"{n}: {'drawing' if f == 'sprite' else 'model'}") for n in pair for f in ("sprite", "3d")] for pair in (("front", "side"), ("back", "slant"))]; poses = [p for p in POSES[1:] if (raw / f"{k}_{p}_sprite.png").exists()]
            rows += [[(I(f"{k}_{p}_{f}"), f"{p}: {'drawing' if f == 'sprite' else 'model at the blow'}") for p in poses[i:i + 2] for f in ("sprite", "3d")] for i in range(0, len(poses), 2)]; made.append(sheet(rows, out / "1_beside_the_drawing.png")); px = {}
            for f in ("sprite", "3d"):
                px[f] = np.vstack([(lambda x, y: x[np.abs(x - y).max(2) > 7])(np.asarray(I(f"{k}_{n}_{f}"), float), np.asarray(I(f"{k}_{n}_{f}_g"), float)) for n in ("front", "side", "back", "slant")])
            L = {f: np.percentile(v @ [.2126, .7152, .0722], [25, 50, 75]) for f, v in px.items()}; gain = linear(L["sprite"]) / linear(L["3d"]); tint = linear(px["sprite"]).mean(0) / linear(px["3d"]).mean(0); off = np.abs(L["sprite"] - L["3d"]).max(); area = len(px["3d"]) / len(px["sprite"])
            print(f"{k}: brightness of dark, middle and light parts: drawing {L['sprite'].round().astype(int)}, model {L['3d'].round().astype(int)}" + ("  good" if off <= 10 else f"  OFF by up to {off:.0f}: multiply the linear paint by {gain.round(2)}; red, green, blue by {tint.round(2)}")); print(f"{k}: the model covers {100 * area:.0f} % of the area of its drawing" + ("" if .85 < area < 1.18 else "  LOOK at size and bulk"))
        v = ["__before", ""] if (raw / f"{k}_near_face__before.png").exists() else [""]; made.append(sheet([[(I(f"{k}_near_{n}{x}"), f"{n}, {a.zoom:.0f} pixels a metre: {'before' if x else 'now'}") for x in v] for n in ("face", "body", "blow")], out / "2_close.png"))
        big = drawings(k)[1]
        if big:
            def own(tag):      # the drawing itself, cut to the figure
                f = next((p for p in sorted(big.glob(f"{k}*_{tag}.png")) if not any(q in p.stem[len(k):] for q in ("attack", "defend", "hit", "portrait", "cast", "walk"))), None)
                if not f: return Image.new("RGB", (700, 700), (40, 40, 40))
                im = Image.open(f).convert("RGBA"); bg = Image.new("RGBA", im.size, (70, 66, 52, 255)); bg.alpha_composite(im); im = bg.convert("RGB"); x = np.asarray(im, int); m = np.abs(x - x[2, 2]).max(2) > 24; ys, xs = np.nonzero(m); im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)) if len(ys) else im; s = 660 / max(im.size); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS); o = Image.new("RGB", (700, 700), (0, 0, 0)); o.paste(im, ((700 - im.width) // 2, (700 - im.height) // 2)); return o
            f = own("0_S"); made.append(sheet([[(f, "front: drawing"), (I(f"{k}_straight_front"), "front: model, straight on"), (own("2_W"), "side: drawing (three quarters or side)"), (I(f"{k}_straight_side"), "side: model")], [(own("4_N"), "back: drawing"), (I(f"{k}_straight_back"), "back: model"), (I(f"{k}_straight_face"), "face"), (I(f"{k}_straight_face2"), "face, slanted")]], out / "3_straight_on.png"))
        for x in clips[k]:
            hit = moves[x].get("hit", []); hit = hit if isinstance(hit, list) else [hit]; T = [moves[x]["seconds"] * i / 11 for i in range(12)]; near = {min(range(12), key=lambda i: abs(T[i] - h)) for h in hit}
            made.append(sheet([[(Image.open(raw / f"{k}_film_{x}_{n}_{i}.png").convert("RGB"), f"{T[i]:.2f} s" + (" BLOW" if i in near else "")) for i in part] for n in ("side", "slant") for part in (range(6), range(6, 12))], out / f"film_{x}.png", 16))
        print(f"{k}: open and look at: " + ", ".join(p.relative_to(ROOT).as_posix() for p in made))


# ---------------------------------------------------------------- into the game
def taken(d):
    """Pictures that Godot itself took out of a model (it marks them); pictures without that mark are never touched."""
    return [m.with_suffix("") for m in d.glob("*.import") if m.with_suffix("").suffix in (".png", ".jpg", ".webp") and "generator_parameters" in m.read_text(encoding="utf8")]


def aside(kind, base):
    """Clears the way for a fresh import: all pictures that Godot took out of earlier versions are moved away (not deleted) and its note "already read in" is removed, so that it takes out exactly those of this version."""
    d = base / kind; to = TEMP / "tactical-3d-aside" / datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S") / base.parent.name / kind; old = taken(d)
    for f in old:
        to.mkdir(parents=True, exist_ok=True)
        for x in (f, f.with_name(f.name + ".import")): x.exists() and shutil.move(str(x), str(to / x.name))
    for m in d.glob(f"{kind}_*.import"):      # a note without its picture is left over from an import that failed, and it would make the next one fail too
        if m.with_suffix("").suffix in (".png", ".jpg", ".webp") and not m.with_suffix("").exists(): to.mkdir(parents=True, exist_ok=True); shutil.move(str(m), str(to / m.name))
    for note in (base.parent / ".godot" / "imported").glob(f"{kind}.glb-*.md5"): note.unlink()
    os.utime(d / f"{kind}.glb")      # Godot only looks at files whose time has changed
    n = len(old)
    i = d / f"{kind}.glb.import"
    if i.exists() and "valid=false" in i.read_text(encoding="utf8"): i.write_text("".join(l for l in i.read_text(encoding="utf8").splitlines(True) if not l.startswith("valid=false")), encoding="utf8", newline="\n")
    return n


def find(x, key):
    """All dictionaries in x that have this key."""
    if isinstance(x, dict): return ([x] if key in x else []) + [q for v in x.values() for q in find(v, key)]
    return [q for v in x for q in find(v, key)] if isinstance(x, list) else []


def deliver(a):
    g = godot(); from glb import Glb
    if not (SANDBOX / "project.godot").exists(): print("making the sandbox copy of the game once ..."); shutil.copytree(GAME, SANDBOX, ignore=shutil.ignore_patterns(".godot", "pictures", "models"))
    for k in a.kinds:
        h = home(k); source = card_of(k).get("source", "")
        if source and not source.startswith(h.relative_to(ROOT).as_posix().removesuffix("/game")): raise SystemExit(f"{k} in the game comes from {source}, not from {h}. Look before you overwrite.")
        for base in (GAME / "models", SANDBOX / "models"):
            (base / k).mkdir(parents=True, exist_ok=True)
            for e in ("glb", "json"): shutil.copy2(h / f"{k}.{e}", base / k)
            n = aside(k, base); n and print(f"{k}: {n} old pictures moved out of {base.parent.name}")
    fault = False
    with cf.ThreadPoolExecutor(2) as ex:
        for name, (code, text, t) in zip(("game", "sandbox"), ex.map(lambda p: run([g, "--headless", "--path", p[0], "--import"], p[1], 400), ((GAME, "import_game"), (SANDBOX, "import_sandbox")))): print(f"{name}: read in, exit {code}, {t:.0f} s"); fault |= bool(code)
    for k in a.kinds:
        g_ = Glb(home(k) / f"{k}.glb"); used = {m_["index"] for m_ in find(g_.doc.get("materials", []), "index")}; need = len({g_.doc["textures"][i].get("source", next(iter(g_.doc["textures"][i].get("extensions", {}).values()), {}).get("source")) for i in used})
        for base in (GAME / "models", SANDBOX / "models"):
            if len(taken(base / k)) < need: fault = True; print(f"{k}: only {len(taken(base / k))} of {need} pictures were read in, in {base.parent.name}")
    dead = [k for k in a.kinds if "valid=false" in (GAME / "models" / k / f"{k}.glb.import").read_text(encoding="utf8")]
    if dead: print("Godot could NOT read:", ", ".join(dead)); return 1
    figures = [k for k in a.kinds if card_of(k).get("animations")]
    with cf.ThreadPoolExecutor(2) as ex:
        m = ex.submit(run, [g, "--headless", "--path", GAME, "--script", "res://tests/movements.gd", "--", *figures], "movements", 60 + 30 * len(figures)) if figures else None; d = ex.submit(run, [g, "--headless", "--path", GAME, "--script", "res://tests/demos.gd"], "demos", 300)
        for name, f, good in (("movements", m, "all fine"), ("demonstrations", d, "all good")):
            if f: code, text, t = f.result(); ok = not code and good in text and "SCRIPT ERROR" not in text; fault |= not ok; print(f"{name}: " + (next(l.strip() for l in text.splitlines() if good in l) if ok else f"FAULT, exit {code}: " + " | ".join(l.strip()[:200] for l in text.splitlines() if "SCRIPT ERROR" in l or "!" in l or "MISSING" in l)[:800]))
    same = all((home(k) / f"{k}.{e}").read_bytes() == (b / "models" / k / f"{k}.{e}").read_bytes() for k in a.kinds for e in ("glb", "json") for b in (GAME, SANDBOX)); print("copies are the same as in the workshop" if same else "COPIES DIFFER"); return fault or not same


def present(a):
    from glb import Glb
    if not alive(): print("the viewer is off. Start it in the background: python workshop-3d/library/compare/serve_viewer.py 8155"); return 1
    t = time.time(); uv = shutil.which("uv")
    with cf.ThreadPoolExecutor(3) as ex:
        s = ex.submit(run, [PY, COMPARE / "make_sheet.py", "--version", "1", "--fresh", *a.kinds], "sheets", 120 + 40 * len(a.kinds)); code, text, _ = run([PY, "build_viewer.py", *a.kinds], "viewer", 200, COMPARE); print(f"viewer data: exit {code}")
        q = run([uv, "run", "--project", "engine-backend", "python", COMPARE / "qa_check.py", *a.kinds], "qa", 90 + 60 * len(a.kinds)); print(f"QA pictures: exit {q[0]}"); print(f"sheets: exit {s.result()[0]}, all in {time.time() - t:.0f} s"); fault = code or q[0] or s.result()[0]
    print("\nopen and look at:"); fresh = [COMPARE / k / "v1.png" for k in a.kinds] + [p for k in a.kinds for p in sorted((COMPARE / "qa" / k).glob("*.png"))]
    for p in fresh: print("  " + p.relative_to(ROOT).as_posix() + ("" if p.exists() and p.stat().st_mtime > t else "   OLD OR MISSING")); fault = fault or not p.exists()
    print("\n| Model | Before | Now | Triangles | Attacks | Look at it |\n|---|---|---|---|---|---|")
    for k in a.kinds: b = kept(k); g = Glb(home(k) / f"{k}.glb"); m = card_of(k, "shop").get("animations", {}); print(f"| {card_of(k, 'shop').get('title', k)} | {f'{(b[-1] / (k + chr(46) + chr(103) + chr(108) + chr(98))).stat().st_size / 1e6:.1f} MB' if b else 'new'} | {g.size / 1e6:.1f} MB | {g.triangles():,} | " + ", ".join(f"{x['title']} ({x['seconds']:.1f} s, {len(x.get('hit', []))} blows)" for n, x in m.items() if "attack" in n) + f" | {VIEWER}#{k} |")
    return bool(fault)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("step", choices="doctor status start build slim check through look deliver present restore".split()); p.add_argument("kinds", nargs="*"); p.add_argument("--clips"); p.add_argument("--zoom", type=float, default=CLOSEST); p.add_argument("--err", type=float); p.add_argument("--thin", default="membrane"); p.add_argument("--face", type=float, default=.82, help="height of the face, as a part of the figure"); a = p.parse_args()
    if a.step != "doctor" and not a.kinds: p.error("which kinds?")
    if a.step == "through" and len(a.kinds) != 3: p.error('through KIND "head*" "wing*"')
    raise SystemExit(int(bool(globals()[a.step](a))))
