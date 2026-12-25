class_name HeroHead extends RefCounted
## A face with sliders, hair and beard, put on the neck of a dressed body.  Everything is worked out from the points of the face and the four face points that every ring of a strand is glued to.
## Heads.shape() and lay() of workshop-3d/dressing-room/heads.js for heads without hood or helmet; tests/same_body.gd compares the results point by point.
var look: Dictionary
var place: Transform3D      ## from the face as it was made to its place on this body
var chin: float      ## height of the chin there
var drape: Drape
var parts := []      ## what came out: [{name, paint, arrays}]
var threads := 1
var _low: float      # the chin on the face as it was made
var _moved: PackedVector3Array      # how far sliders and neck move every point of the face
var _skin: PackedVector3Array
var _light: PackedVector3Array
var _head_bone: int
var _chest_bone: int
var _collar := ""

## body: {joints: {name: Vector3}, bones, drape} from HeroShape; the map of the clothes is added to, so it should be a twin.
func _init(look_: Dictionary, body: Dictionary, threads_ := 1) -> void:
	look = look_
	threads = threads_
	drape = body.drape
	if body.get("outfit") is String: _collar = "%s/%s" % [look.body, body.outfit]
	_head_bone = body.bones.find("head")
	_chest_bone = body.bones.find("spine_03")
	var face := Shelf.at("res://heroes/heads/%s.bin" % look.face)
	place = neck_of(face, look)
	var about: Dictionary = HeroLook.card().faces[look.face]
	chin = (place * _vec(about.chin)).y
	_low = about.chin[1]
	_face(face)
	_strands("Brows", face, "brows", face.meta.brows, false)
	for s: Array in [["hair", "Hair"], ["beards", "Beard"]]:
		var name_: Variant = look.hair if s[0] == "hair" else look.beard
		if name_ == null: continue
		var f := Shelf.at("res://heroes/heads/%s_%s_%s.bin" % [s[0], name_, look.face])
		if f.meta.has("roots"): _roots(s[1], f)
		if f.meta.has("strands"): _strands(s[1], f, "strands", f.meta.strands, s[0] == "beards")

static func _vec(a: Array) -> Vector3: return Vector3(a[0], a[1], a[2])

## Where the head sits: between the nine measured bodies of this type.
static func neck_of(face: Shelf, l: Dictionary) -> Transform3D:
	var e := PackedFloat64Array()
	e.resize(16)
	var n := HeroLook.nine(l.height, l.build)
	for k: String in n:
		var x: Array = face.meta.necks[l.body + "_" + k]
		for i in 16: e[i] += n[k] * x[i]
	return Transform3D(Vector3(e[0], e[1], e[2]), Vector3(e[4], e[5], e[6]), Vector3(e[8], e[9], e[10]), Vector3(e[12], e[13], e[14]))

## The sum of the sliders for every point.
func _slid(f: Shelf, part: String, n: int) -> PackedVector3Array:
	var u := PackedVector3Array()
	u.resize(n)
	for k: String in look.sliders:
		if not f.has(part + "/" + k): continue
		var d := f.points(part + "/" + k)
		var v: float = look.sliders[k]
		for i in n: u[i] += d[i] * v
	return u

## Points and light of face or eyes.  The made light is kept: only what the sliders change of it is worked out.
func _solid(f: Shelf, part: String, u: PackedVector3Array) -> Array:
	var V := f.points(part + "/v").duplicate()
	var ix := f.ints(part + "/ix")
	var weld := f.ints(part + "/weld")
	for i in V.size(): V[i] += u[i]
	var spot := PackedVector3Array()
	spot.resize(int(f.meta[part].spots))
	for t in range(0, ix.size(), 3):
		var i := ix[t]
		var j := ix[t + 1]
		var k := ix[t + 2]
		var a := V[i]
		var c := (V[k] - a).cross(V[j] - a)
		spot[weld[i]] += c
		spot[weld[j]] += c
		spot[weld[k]] += c
	for i in spot.size(): spot[i] = spot[i].normalized()
	var N := f.points(part + "/n0").duplicate()
	for i in N.size(): N[i] = (N[i] + spot[weld[i]]).normalized()
	return [place * V, Transform3D(place.basis.orthonormalized(), Vector3.ZERO) * N]

func _face(f: Shelf) -> void:
	_moved = _slid(f, "head", f.points("head/v").size())
	var ring := f.ints("neck/points")
	var n := HeroLook.nine(look.height, look.build)
	for k: String in n:
		var shift := f.points("neck/%s_%s" % [look.body, k])
		for j in ring.size(): _moved[ring[j]] += shift[j] * n[k]
	var a := _solid(f, "head", _moved)
	_skin = a[0]
	_light = a[1]
	for i in _skin.size():      # the neck stays under collar and mail
		var p := _skin[i]
		if p.y > chin + .02: continue
		drape.find(p)
		var spine := drape.tw > .5
		var l := (drape.inner[roundi(drape.tu) * Drape.A + int(drape.tv) % Drape.A] if spine else drape.inner[drape.sfrom + roundi(drape.su) * Drape.A + int(drape.sv) % Drape.A]) - .003
		var d := (drape.tr if spine else drape.sr) - l
		if d > 0 and d < .02: _skin[i] = p - (drape.td if spine else drape.sd) * d
	var ix := f.ints("head/ix")
	if _collar:      # the map of the clothes is coarse, and a bent neck would come through a thin tunic: what lies under cloth goes further in, and what nobody can see is left out
		var under := Shelf.at("res://heroes/heads/collars_%s.bin" % look.face).bytes(_collar)
		var deep := PackedByteArray()
		deep.resize(under.size())
		for i in under.size(): if under[i]:
			_skin[i] -= _light[i] * .008
			deep[i] = int(under[i] > 1)
		ix = HeroShape._without(ix, deep)
	for i in ring: if _skin[i].y < chin - .01: drape.add(_skin[i], false)
	_part("Head", {kind = "skin", look = f.meta.head.look}, f, "head", _skin, _light, ix, f.ints("head/j"), f.floats("head/w"))
	a = _solid(f, "eyes", _slid(f, "eyes", f.points("eyes/v").size()))
	_part("Eyes", {kind = "eyes", look = f.meta.eyes.look, iris = f.meta.iris}, f, "eyes", a[0], a[1], f.ints("eyes/ix"), f.ints("eyes/j"), f.floats("eyes/w"))

func _part(name_: String, paint: Dictionary, f: Shelf, k: String, V: PackedVector3Array, N: PackedVector3Array, ix: PackedInt32Array, j: PackedInt32Array, w: PackedFloat32Array) -> void:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = V
	a[Mesh.ARRAY_NORMAL] = N
	a[Mesh.ARRAY_INDEX] = ix
	a[Mesh.ARRAY_BONES] = j
	a[Mesh.ARRAY_WEIGHTS] = w
	if f.has(k + "/uv"): a[Mesh.ARRAY_TEX_UV] = f.spots(k + "/uv")
	if f.has(k + "/t"): a[Mesh.ARRAY_TANGENT] = f.floats(k + "/t")
	if paint.kind in ["roots", "tie"] and f.has(k + "/c"): a[Mesh.ARRAY_COLOR] = f.colours(k + "/c")      # of a strand, c are the middles of its rings
	parts.append({name = name_, paint = paint, arrays = a})

## The shadow of the hair on the skin: a second skin just above the first.
func _roots(name_: String, f: Shelf) -> void:
	var of := f.ints("roots/of")
	var n := of.size()
	var V := PackedVector3Array()
	var N := PackedVector3Array()
	var j := PackedInt32Array()
	var w := PackedFloat32Array()
	V.resize(n)
	N.resize(n)
	j.resize(4 * n)
	w.resize(4 * n)
	var J: PackedInt32Array = parts[0].arrays[Mesh.ARRAY_BONES]
	var W: PackedFloat32Array = parts[0].arrays[Mesh.ARRAY_WEIGHTS]
	var up := .0003 * place.basis.get_scale().x
	for i in n:
		var o := of[i]
		V[i] = _skin[o] + _light[o] * up
		N[i] = _light[o]
		for c in 4:
			j[4 * i + c] = J[4 * o + c]
			w[4 * i + c] = W[4 * o + c]
	_part(name_ + " roots", {kind = "roots", look = f.meta.roots.look}, f, "roots", V, N, f.ints("roots/ix"), j, w)

static func chance(k: float) -> float:
	var x := sin(k * 127.1 + 11.7) * 43758.5453
	return x - floorf(x)

func _strands(name_: String, f: Shelf, key: String, about: Dictionary, beard: bool) -> void:
	var C := f.points(key + "/c")
	var rings := f.bytes(key + "/rings")
	var glue := f.ints(key + "/glue")
	var much := f.floats(key + "/much")
	var n := C.size()
	var first := PackedInt32Array()
	first.resize(rings.size() + 1)
	for k in rings.size(): first[k + 1] = first[k] + rings[k]
	# Every ring goes where its four face points go.  Below the chin that changes only gradually along the strand: chin and neck can move very differently, and a long beard would break there.
	var B := PackedVector3Array()
	B.resize(n)
	for k in rings.size():
		var a := Vector3.ZERO
		for r in range(first[k], first[k + 1]):
			var q := 4 * r
			var x := _moved[glue[q]] * much[q] + _moved[glue[q + 1]] * much[q + 1] + _moved[glue[q + 2]] * much[q + 2] + _moved[glue[q + 3]] * much[q + 3]
			if r > first[k] and C[r].y < _low + .03: x += (a - x) * exp(-C[r].distance_to(C[r - 1]) / .15) * smoothstep(_low + .03, _low - .01, C[r].y)
			a = x
			B[r] = C[r] + x
	B = place * B
	var A := B.duplicate()
	var keep := PackedByteArray()
	keep.resize(rings.size())
	keep.fill(1)
	var plait := f.bytes(key + "/plait") if about.plait else PackedByteArray()
	if plait:      # a plait moves as one rope
		var ropes := {}
		for q in rings.size(): if plait[q]: ropes.get_or_add(plait[q], []).append(q)
		for rope: int in ropes:
			var of: Array = ropes[rope]
			var count := 0
			for q: int in of: count = maxi(count, rings[q])
			var mid := PackedVector3Array()
			mid.resize(count)
			var many := PackedInt32Array()
			many.resize(count)
			for q: int in of: for i in rings[q]:
				mid[i] += B[first[q] + i]
				many[i] += 1
			for i in count: mid[i] /= many[i]
			var wide := 0.0
			var number := 0
			for q: int in of: for i in rings[q]:
				wide += B[first[q] + i].distance_to(mid[i])
				number += 1
			wide /= number
			var go := mid.duplicate()
			var stays := _settle(drape, go, .002 + 1.25 * wide, 24, beard)
			for q: int in of:
				keep[q] = int(stays)
				for i in rings[q]: A[first[q] + i] += go[i] - mid[i]
	var free := PackedInt32Array()
	for q in rings.size(): if not plait or not plait[q]: free.append(q)
	var results: Array = []
	results.resize(threads)
	var work := func(p: int) -> void:
		var d := drape.twin() if threads > 1 else drape
		var out: Array = []
		for x in range(p * free.size() / threads, (p + 1) * free.size() / threads):
			var q := free[x]
			var line := B.slice(first[q], first[q + 1])
			out.append([q, _settle(d, line, .003 + .007 * chance(q + .5), 3, beard), line])
		results[p] = out
	if threads == 1: work.call(0)
	else: WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(work, threads, -1, true))
	for out: Array in results: for x: Array in out:
		keep[x[0]] = int(x[1])
		var at := first[x[0]]
		var line: PackedVector3Array = x[2]
		for i in line.size(): A[at + i] = line[i]
	# the four points around the middle of every ring; what hangs on the chest stays there when the head turns
	var turn := Transform3D(place.basis, Vector3.ZERO)
	var V := turn * f.points(key + "/o")
	var w := PackedVector4Array()
	w.resize(4 * n)
	for r in n:
		var c := A[r]
		var hang := .85 * smoothstep(chin - .01, chin - .13, B[r].y)
		var W := Vector4(1 - hang, hang, 0, 0)
		for i in range(4 * r, 4 * r + 4):
			V[i] += c
			w[i] = W
	var ix := f.ints(key + "/ix")
	if keep.has(0):
		var left := PackedInt32Array()
		var from := 0
		for q in rings.size():
			var many := 24 * (rings[q] - 1)
			if keep[q]: left.append_array(ix.slice(from, from + many))
			from += many
		ix = left
	if ix: _part(name_, {kind = "brows" if name_ == "Brows" else "hair", look = about.look}, f, key, V, Transform3D(place.basis.orthonormalized(), Vector3.ZERO) * f.points(key + "/n"), ix, _bones(4 * n), w.to_byte_array().to_float32_array())
	var ties: Array = f.meta.get("ties", [])
	if ties:
		var gone := PackedByteArray()
		gone.resize(n)
		for q in rings.size(): if not keep[q]: for r in range(first[q], first[q + 1]): gone[r] = 1
		for t in ties.size(): _tie("%s tie" % name_, f, "tie%d" % t, ties[t], A, place * C, gone)

func _bones(n: int) -> PackedInt32Array:
	var one := PackedInt32Array([_head_bone, _chest_bone, 0, 0])
	var r := one.duplicate()
	while r.size() < 4 * n: r.append_array(r)
	return r.slice(0, 4 * n)

## Cords and rings go along with the strands next to them, and vanish with them.
func _tie(name_: String, f: Shelf, key: String, about: Dictionary, now: PackedVector3Array, made: PackedVector3Array, gone: PackedByteArray) -> void:
	var V := place * f.points(key + "/v")
	var near := f.ints(key + "/near")
	var many := int(about.many)
	var w := PackedVector4Array()
	w.resize(V.size())
	for g in V.size() / many:
		var d := Vector3.ZERO
		var there := 0
		var all := 0
		for x in range(24 * g, 24 * g + 24):
			var r := near[x]
			if r < 0: break
			all += 1
			if gone[r]: continue
			there += 1
			d += now[r] - made[r]
		var stays := there > 0 and there > all / 3.0
		var y := 0.0
		for i in range(many * g, many * g + many):
			V[i] = V[i] + d / there if stays else Vector3.ZERO
			y += V[i].y / many
		var hang := .85 * smoothstep(chin - .01, chin - .13, y)
		for i in range(many * g, many * g + many): w[i] = Vector4(1 - hang, hang, 0, 0)
	_part(name_, {kind = "tie", look = about.look}, f, key, V, Transform3D(place.basis.orthonormalized(), Vector3.ZERO) * f.points(key + "/n"), f.ints(key + "/ix"), _bones(V.size()), w.to_byte_array().to_float32_array())

## One line of rings: moves it on top of the clothes, or says that nobody would see it.
func _settle(d: Drape, A: PackedVector3Array, room: float, soft: int, beard: bool) -> bool:
	if A[0].y < chin + .03 and d.under(A[0]) > .006: return false      # grows under a collar
	var count := A.size()
	var least := INF
	for p in A: least = minf(least, p.y)
	if least >= chin + .05: return true
	var long := PackedFloat64Array()      # along the line from its root
	long.resize(count)
	var free := PackedFloat64Array()      # how freely a ring moves: at the root not at all
	free.resize(count)
	for i in range(1, count):
		long[i] = long[i - 1] + A[i].distance_to(A[i - 1])
		free[i] = smoothstep(0, .035, long[i])
	var T := PackedVector3Array()
	T.resize(count)
	var Q := PackedVector3Array()
	Q.resize(count)
	for pass_ in 3:
		var most := 0.0
		for i in count:
			T[i] = d.push(A[i], room) * free[i]
			most = maxf(most, d.sum)
		if most < .0004: break
		if pass_ < 2: for w in soft:
			for i in count: Q[i] = (T[maxi(0, i - 1)] + 2 * T[i] + T[mini(count - 1, i + 1)]) / 4 * free[i]
			var x := T
			T = Q
			Q = x
		for i in range(count - 2, 0, -1):      # hangs taut: what lies further out below draws the strand above along, a beard from the chin on, hair only near by
			var k := long[i] / long[i + 1] if beard else exp(-(long[i + 1] - long[i]) / .07)
			if k * T[i + 1].length() > T[i].length(): T[i] = k * T[i + 1]
		for i in count: A[i] += T[i]
	return true
