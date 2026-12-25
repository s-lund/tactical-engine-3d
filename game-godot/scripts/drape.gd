class_name Drape extends RefCounted
## Neck, shoulders, chest and back with all that is worn there: how far out the outermost layer lies around the spine and around each shoulder.  Loose hair and beards are laid on top of it.
## The class of the same name in workshop-3d/dressing-room/heads.js, without hoods and helmets.  tests/same_body.gd compares the results.
const A := 40
const S := 16
var spine: PackedVector3Array
var y0: float
var top: float
var H: int
var arm_a: PackedVector3Array
var arm_u: PackedVector3Array
var arm_e: PackedVector3Array
var arm_f: PackedVector3Array
var arm_len: PackedFloat64Array
var half: float
var all: PackedFloat32Array
var cloth: PackedFloat32Array
var inner: PackedFloat32Array
# the last place looked up: around the spine (t) and around the nearer shoulder (s)
var tr: float
var td: Vector3
var tu: float
var tv: float
var tw: float
var sr: float
var sd: Vector3
var su: float
var sv: float
var sw: float
var sfrom: int

func _init(joints := {}, top_ := 0.0) -> void:
	if joints.is_empty(): return
	var j := func(b: String) -> Vector3: return Vector3(joints[b][0], joints[b][1], joints[b][2])
	var p: Array = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"].map(j)
	p.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.y < b.y)
	spine = PackedVector3Array(p)
	y0 = spine[0].y - .1
	top = top_
	H = ceili((top + .12 - y0) / .02) + 1
	for s: String in ["l", "r"]:
		var b: Vector3 = j.call("upperarm_" + s)
		var a := Vector3(0, b.y + .01, b.z)
		var u := (b - a)
		arm_len.append(u.length())
		u = u.normalized()
		var e := (Vector3.UP - u * u.y).normalized()
		arm_a.append(a); arm_u.append(u); arm_e.append(e); arm_f.append(u.cross(e))
	half = arm_len[0]
	var n := H * A + 2 * S * A
	all.resize(n); cloth.resize(n); inner.resize(n); inner.fill(9)

## A copy of its own, for another thread or to add to.
func twin() -> Drape:
	var d := Drape.new()
	for k: String in ["spine", "y0", "top", "H", "arm_a", "arm_u", "arm_e", "arm_f", "arm_len", "half", "all", "cloth", "inner"]: d.set(k, get(k))
	return d

## Looks up where a point lies.
func find(p: Vector3) -> void:
	var k := 0
	while k < 4 and p.y > spine[k + 1].y: k += 1
	var a := spine[k]
	var c := spine[k + 1] - a
	var v := p - a - c * clampf((p.y - a.y) / (c.y if c.y else 1.0), 0, 1)
	v.y = 0
	tr = v.length()
	if tr == 0: tr = 1e-6
	td = v / tr
	tu = clampf((p.y - y0) / .02, 0, H - 1.001)
	tv = (atan2(v.x, v.z) / TAU + .5) * A
	var m := 0 if (p.x < 0) == (arm_u[0].x < 0) else 1
	var u := arm_u[m]
	v = p - arm_a[m]
	var l := v.dot(u)
	v -= u * l
	sr = v.length()
	if sr == 0: sr = 1e-6
	sd = v / sr
	su = clampf(l / arm_len[m] * 10, 0, S - 1.001)
	sv = (atan2(v.dot(arm_f[m]), v.dot(arm_e[m])) / TAU + .5) * A
	sfrom = H * A + m * S * A
	sw = smoothstep(-.18, .18, tr / half / .75 - sr / half / .42)
	tw = 1 - sw

## One more point of skin or, worn, of clothes.
func add(p: Vector3, worn: bool) -> void:
	if p.y < y0 or absf(p.x) > half * 1.5: return
	find(p)
	if tw >= .1 and absf(p.x) <= half + .02: _put(roundi(tu) * A + int(tv) % A, tr, worn)
	if sw >= .1: _put(sfrom + roundi(su) * A + int(sv) % A, sr, worn)

func _put(i: int, r: float, worn: bool) -> void:
	if r > all[i]: all[i] = r
	if worn:
		if r > cloth[i]: cloth[i] = r
		if r < inner[i]: inner[i] = r

func _look(map: PackedFloat32Array, from: int, qu: float, qv: float) -> float:
	var u := int(qu)
	var f := qu - u
	var v := qv - .5 + A
	var k := int(v)
	var g := v - k
	var a := k % A
	var b := (k + 1) % A
	var o := from + u * A
	return (map[o + a] * (1 - g) + map[o + b] * g) * (1 - f) + (map[o + A + a] * (1 - g) + map[o + A + b] * g) * f

## How deep below the clothes a point is.
func under(p: Vector3) -> float:
	find(p)
	return _look(cloth, 0, tu, tv) - tr if tw > .5 else _look(cloth, sfrom, su, sv) - sr

var sum: float
## How far a point has to go outwards to lie above everything with this much room; sum: the same as one number.
func push(p: Vector3, room: float) -> Vector3:
	sum = 0
	var fade := 1 - smoothstep(top + .015, top + .05, p.y)
	if fade == 0 or p.y < y0 + .02: return Vector3.ZERO
	find(p)
	var out := Vector3.ZERO
	if tw >= .01:
		var R := _look(all, 0, tu, tv)
		var d := R + room - tr
		if R != 0 and d >= -.02:
			var k := minf(.14, .004 * log(1 + exp(minf(d / .004, 60)))) * tw * fade
			out = td * k
			sum = k
	if sw >= .01:
		var R := _look(all, sfrom, su, sv)
		var d := R + room - sr
		if R != 0 and d >= -.02:
			var k := minf(.14, .004 * log(1 + exp(minf(d / .004, 60)))) * sw * fade
			var l := 1.0
			if sd.y < 0:
				var h := sqrt(sd.x * sd.x + sd.z * sd.z)
				l = 1 / (h if h else 1.0)
			out += Vector3(k * sd.x * l, k * maxf(0, sd.y), k * sd.z * l)
			sum += k
	return out

## Points all over a mesh, close to each other.
func spread(P: PackedVector3Array, ix: PackedInt32Array, reach: float, worn: bool, below := INF) -> void:
	var done := PackedByteArray()
	done.resize(P.size())
	var near := reach * reach
	for t in range(0, ix.size(), 3):
		var i := ix[t]
		var j := ix[t + 1]
		var k := ix[t + 2]
		var a := P[i]
		var b := P[j]
		var c := P[k]
		if a.y < y0 and b.y < y0 and c.y < y0: continue
		var e := maxf(maxf(a.distance_squared_to(b), c.distance_squared_to(b)), a.distance_squared_to(c))
		if e <= near:
			if not done[i]:
				done[i] = 1
				if a.y < below: add(a, worn)
			if not done[j]:
				done[j] = 1
				if b.y < below: add(b, worn)
			if not done[k]:
				done[k] = 1
				if c.y < below: add(c, worn)
			continue
		var m := mini(ceili(sqrt(e) / reach), 24)
		for x in m + 1: for y in m - x + 1:
			var p := a * (1 - float(x) / m - float(y) / m) + b * (float(x) / m) + c * (float(y) / m)
			if p.y < below: add(p, worn)
