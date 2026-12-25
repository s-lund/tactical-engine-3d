"""The movements of the workshop's figures as arrays, one row for each moment.

Fights lie in the workshop as recordings (JSON).  Standing and walking exist there only as a calculation that runs while the map is shown (workshop-3d/battle-map/hero.js).  Here the same calculation is done once
and becomes two loops: `idle`, a quarter of a minute of breathing and looking about, and `walk`, two steps."""
import base64
import numpy as np

X, Y = np.array([1., 0, 0]), np.array([0, 1., 0]); FPS = 60


# ---------------------------------------------------------------- turns as quaternions x y z w, any number at a time
def mul(a, b):
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)
def inv(q): return q * np.array([-1, -1, -1, 1.])
def rot(q, v): u, w = q[..., :3], q[..., 3:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
def about(axis, deg): h = np.radians(np.asarray(deg, float)) / 2; return np.concatenate([np.sin(h)[..., None] * axis, np.cos(h)[..., None]], -1)
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def between(a, b): a, b = unit(a), unit(b); return unit(np.concatenate([np.cross(a, b), 1 + (a * b).sum(-1, keepdims=True)], -1))
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t
def raw(s, kind): return np.frombuffer(base64.b64decode(s), kind)


class Pose:
    """The skeleton at many moments at once: rot[bone] and pos[bone] are rows of local turns and places."""
    def __init__(self, nodes, n):
        self.n = n; self.up_of = {}; self.rot = {}; self.pos = {}
        for i, x in enumerate(nodes):
            self.rot[i] = np.tile(np.array(x.get("rotation", [0, 0, 0, 1.]), float), (n, 1)); self.pos[i] = np.tile(np.array(x.get("translation", [0, 0, 0.]), float), (n, 1))
            for c in x.get("children", []): self.up_of[c] = i
    def frame(self, i):
        """Turn of everything above a bone."""
        q = np.tile([0, 0, 0, 1.], (self.n, 1)); p = self.up_of.get(i)
        while p is not None: q = mul(self.rot[p], q); p = self.up_of.get(p)
        return q
    def at(self, i, v=(0, 0, 0)):
        """Where a bone is, or a point that belongs to it."""
        v = np.broadcast_to(np.asarray(v, float), (self.n, 3))
        while i is not None: v = rot(self.rot[i], v) + self.pos[i]; i = self.up_of.get(i)
        return v
    def turn(self, i, axis, deg): u = self.frame(i); self.rot[i] = mul(mul(mul(inv(u), about(axis, np.broadcast_to(deg, self.n))), u), self.rot[i])
    def aim(self, i, a, b): u = self.frame(i); self.rot[i] = mul(mul(mul(inv(u), between(a, b)), u), self.rot[i])


class Figure:
    """One figure of the workshop: its skeleton and its recordings.  clip(name) gives a Pose and what the things in its hands do."""
    def __init__(self, nodes, card):
        self.nodes, self.card, self.beast = nodes, card, bool(card.get("beast")); self.ix = {x.get("name"): i for i, x in enumerate(nodes)}; ix = self.ix
        self.clips = {k: self.decode(c, card["fps"]) for k, c in card["clips"].items()}; self.first = self.clips[card["attacks"][0]]; self.lift = 0.; self.rest = {}; self.hold = {}
        if self.beast:
            self.top = ix["hips"]; self.legs = 1.; self.speed = card["pace"]; return
        p = Pose(nodes, 1); floor = min(p.at(ix["ball_l"])[0, 1], p.at(ix["ball_r"])[0, 1]); self.top = ix["pelvis"]
        self.rest = {ix[n]: np.array(q, float) for n, q in (card.get("rest") or {}).items() if n in ix}      # the library figures rest as drawn, the recordings expect the plain stance
        for i, q in self.rest.items(): p.rot[i][:] = q
        d = lambda a, b: float(np.linalg.norm(p.at(ix[a]) - p.at(ix[b]))); self.legs = d("thigh_r", "calf_r") + d("calf_r", "foot_r")
        p, _ = self.moment(0); self.lift = float(floor - min(p.at(ix["ball_l"])[0, 1], p.at(ix["ball_r"])[0, 1])); self.hold = {i: p.rot[i][0].copy() for i in p.rot}; self.speed = card.get("pace") or 1.45 * np.sqrt(self.legs / .9)

    @staticmethod
    def decode(c, fps):
        n = len(c["bones"]); F = c["frames"]; q = raw(c["turns"], "<i2").reshape(F, n, 4) / 32767.; items = []
        for e in c["items"]: items.append(e and dict(item=e["item"], bone=e["bone"], place=raw(e["place"], "<f4").reshape(F, 7).astype(float), seen=e.get("seen"), shape={k: raw(v, "<f4") for k, v in e.get("shape", {}).items()}))
        return dict(c, fps=fps, turns=unit(q), hips=raw(c["hips"], "<f4").reshape(F, 3).astype(float), items=items)

    def pose(self, c, rows):
        """The recording at the given rows (whole frames)."""
        p = Pose(self.nodes, len(rows))
        for i, q in (self.hold or self.rest).items(): p.rot[i][:] = q      # a bone that a recording does not name stays as in the hold
        for j, b in enumerate(c["bones"]): p.rot[self.ix[b]] = c["turns"][rows, j]
        up = p.frame(self.top) if self.beast else p.rot[self.ix["Root"]]; p.pos[self.top] = p.pos[self.top] + rot(inv(up), c["hips"][rows] * self.legs); return p, c

    def moment(self, row, c=None): return self.pose(c or self.first, np.array([row]))

    def still(self, n):
        """The hold, n times."""
        p, _ = self.pose(self.first, np.zeros(n, int))
        for i, q in self.hold.items(): p.rot[i][:] = q
        return p

    # ---------------------------------------------------------------- standing
    def idle(self, fps=15):
        """Every movement is a whole number of times in the loop, so that end and beginning meet."""
        w = .4 if self.beast else .41; T = 2 * np.pi / w; n = round(T * fps) + 1; t = np.linspace(0, T, n); p = self.still(n); ix = self.ix
        if self.beast:
            b = np.sin(5 * w * t); look = np.sin(w * t) + .5 * np.sin(2 * w * t); flick = np.maximum(0, np.sin(2 * w * t) * np.sin(14 * w * t) - .72) * 60
            for bone, axis, deg in (("neck_1", X, 1.1 * b), ("neck_1", Y, 6 * look), ("head", Y, 6 * look), ("head", X, -.8 * b), ("jaw", X, 3 + 1.5 * b), *((f"tail_{i + 1}", Y, 3 * np.sin(3 * w * t - i * .5)) for i in range(4)), ("ear_l", X, -flick), ("ear_r", X, -flick * .4)): p.turn(ix[bone], axis, deg)
        else:
            b = np.sin(4 * w * t); s = np.sin(w * t)
            for bone, axis, deg in (("spine_03", X, -.8 * b), ("spine_02", X, -.4 * b), ("head", X, .9 * b), ("neck_01", Y, 5 * s), ("head", Y, 5 * s)): p.turn(ix[bone], axis, deg)
        return p, T

    # ---------------------------------------------------------------- walking: the feet are told where to be, the legs follow.  Upper body and weapons stay in their hold
    def walk(self):
        """Returns the pose, the length of the loop and how far it goes in that time."""
        if self.beast:
            c = self.clips["trot"]; F = c["frames"]; rows = np.arange(F); p, _ = self.pose(c, rows); T = (F - 1) / c["fps"]
            for i in p.rot: p.rot[i][-1] = p.rot[i][0]
            p.pos[self.top][-1] = p.pos[self.top][0]; return p, T, self.speed * T
        ix, L, HOLD, card = self.ix, self.legs, .62, self.card; long = .8 * L; T = 2 * long / self.speed; n = round(T * FPS) + 1; ph = np.linspace(0, 1, n); turn = 2 * np.pi * ph; p = self.still(n); sin, cos = np.sin, np.cos
        leg = {}
        for s in "lr":
            foot = ix["foot_" + s]; ball, ankle, hip = p.at(ix["ball_" + s]), p.at(foot), p.at(ix["thigh_" + s]); q = mul(p.frame(foot), p.rot[foot]); d = ball - ankle
            leg[s] = dict(x=mix(hip[:, 0], 0, .3), ankle=ankle[:, 1], ball=ball[:, 1], reach=np.hypot(d[:, 0], d[:, 2]), q=mul(about(Y, -np.degrees(np.arctan2(d[:, 0], d[:, 2])) * .75), q))
        top = self.top; p.pos[top] = p.pos[top] + rot(inv(p.frame(top)), np.stack([sin(turn + .9) * .018 * L, (-.045 + .016 * cos(2 * turn - .9)) * L, np.full(n, .02 * L)], -1))
        yaw = 7 * cos(turn); p.turn(top, Y, yaw); p.turn(ix["spine_01"], Y, -yaw * .8); p.turn(ix["spine_03"], Y, -yaw * .7); p.turn(ix["spine_01"], X, 3.5)
        if card.get("swing"):
            l, r = card["swing"]["l"], card["swing"]["r"]; p.turn(ix["upperarm_l"], X, l * cos(turn)); p.turn(ix["upperarm_r"], X, -r * cos(turn))
            if l: p.turn(ix["lowerarm_l"], X, -l * .4 * (1 - cos(turn)))
        elif len(card["held"]) > 1 or card["weapons"] == "bow": p.turn(ix["upperarm_l"], X, 7 * cos(turn)); p.turn(ix["upperarm_r"], X, -7 * cos(turn))
        for s, off in (("l", 0), ("r", .5)):
            g = leg[s]; q = (ph + off) % 1; half = HOLD * long; u = q / HOLD; w = (q - HOLD) / (1 - HOLD); down = q < HOLD; e = w * w * (3 - 2 * w)
            z = np.where(down, mix(half, -half, u), mix(-half, half, e)); high = np.where(down, 0, sin(np.pi * np.clip(w, 0, 1)) * .075 * L)
            pitch = np.where(down, np.where(u < .16, mix(-16, 0, u / .16), np.where(u > .62, 34 * smooth(u, .62, 1), 0)), np.where(w < .35, mix(34, 14, w / .35), mix(14, -16, (w - .35) / .65)))      # toes down is positive
            a, c = np.radians(np.maximum(pitch, 0)), np.radians(np.minimum(pitch, 0)); y0 = g["ankle"] - g["ball"]; back = g["reach"] * (1 - cos(a)) + y0 * sin(a)
            goal = np.stack([g["x"], g["ball"] + y0 * cos(a) + g["reach"] * sin(a) - c * .035 + high, z + back], -1); want = mul(about(X, pitch), g["q"]); self.bend(p, s, goal); foot = ix["foot_" + s]; p.rot[foot] = mul(inv(p.frame(foot)), want)
        for i in p.rot: p.rot[i][-1] = p.rot[i][0]
        p.pos[top][-1] = p.pos[top][0]; return p, T, 2 * long

    def bend(self, p, s, goal):
        """Bends hip and knee so that the ankle lands on the goal."""
        th, ca, fo = (self.ix[f"{b}_{s}"] for b in ("thigh", "calf", "foot")); H, K, F = p.at(th), p.at(ca), p.at(fo); n = lambda v: np.linalg.norm(v, axis=-1, keepdims=True); l1, l2 = n(K - H), n(F - K); d = goal - H; far = np.minimum(n(d), (l1 + l2) * .9985); d = unit(d); T = H + d * far
        along = (l1 * l1 - l2 * l2 + far * far) / (2 * far); out = np.sqrt(np.maximum(0, l1 * l1 - along * along)); f = np.tile([.12 if s == "l" else -.12, 0, 1.], (p.n, 1)); f = unit(f - d * (f * d).sum(-1, keepdims=True)); knee = H + d * along + f * out
        p.aim(th, K - H, knee - H); K2, F2 = p.at(ca), p.at(fo); p.aim(ca, F2 - K2, T - K2)
