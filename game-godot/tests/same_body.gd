extends Node
## The second half of tests/same_body.mjs: makes the same heroes and compares them point by point with the workshop's.
## Below the chin the neck is pushed under the collar by a map with cells: a point on the border of two cells may fall into the other one, for a tenth of a millimetre of rounding.  There up to one in 200 may differ, and above it none.
const NEAR := .0005      ## metres: the files are rounded to steps of 1/8192 m
const HAIR := .002      ## what is laid on clothes may lie a little differently: a ring looks up the map of the clothes at rounded places
var _all: PackedByteArray
var _bad := 0

func _ready() -> void:
	var from := OS.get_cmdline_user_args()[0]
	_all = FileAccess.get_file_as_bytes(from + "/bodies.bin")
	for t: Dictionary in JSON.parse_string(FileAccess.get_file_as_string(from + "/bodies.json")):
		var l := HeroLook.clean(t.look)
		var s := HeroShape.new()
		s.bare_test = true
		s.threads = clampi(OS.get_processor_count() / 2, 1, 8)
		var start := Time.get_ticks_msec()
		s.work(l, t.outfit)
		print("%s: %d ms (workshop %d ms)" % [t.name, Time.get_ticks_msec() - start, t.ms])
		var far := 0.0
		for i in s.joints.size(): far = maxf(far, s.joints[i].distance_to(Vector3(t.joints[3 * i], t.joints[3 * i + 1], t.joints[3 * i + 2])))
		_say("bones", far <= NEAR, "%.2f mm" % (far * 1000))
		_same("body", [t.body], s.parts.slice(0, 1), NEAR)
		_same("clothes", t.worn, s.parts.slice(1), NEAR)
		var chin := (HeroHead.neck_of(Shelf.at("res://heroes/heads/%s.bin" % l.face), l) * HeroHead._vec(HeroLook.card().faces[l.face].chin)).y
		_same("face", [t.head], s.head_parts.filter(func(p: Dictionary) -> bool: return p.name == "Head"), NEAR, chin + .02)
		_same("eyes", [t.eyes], s.head_parts.filter(func(p: Dictionary) -> bool: return p.name == "Eyes"), NEAR)
		_same("strands", t.strands, s.head_parts.filter(func(p: Dictionary) -> bool: return p.paint.kind in ["hair", "brows"]), HAIR)
		_same("roots", t.roots, s.head_parts.filter(func(p: Dictionary) -> bool: return p.paint.kind == "roots"), NEAR)
		_same("ties", t.ties, s.head_parts.filter(func(p: Dictionary) -> bool: return p.paint.kind == "tie"), HAIR)
		_same("atts", t.get("atts", []), s.head_parts.filter(func(p: Dictionary) -> bool: return p.paint.kind in ["att", "horns"]), NEAR)
	print("same_body: " + ("all the same" if not _bad else "%d DIFFERENT" % _bad))
	get_tree().quit(mini(_bad, 1))

func _say(what: String, good: bool, how: String) -> void:
	if not good: _bad += 1
	print("    %s %s: %s" % ["good" if good else "FAULT", what, how])

func _same(what: String, theirs: Array, mine: Array, near: float, step := -INF) -> void:
	if theirs.size() != mine.size():
		_say(what, false, "%d parts, in the workshop %d" % [mine.size(), theirs.size()])
		return
	var most := 0.0
	var sum := 0.0
	var many := 0
	var beyond := 0
	var above := 0
	var light := 0.0
	var other := 0      # triangles only one of the two draws
	var drawn := 0
	for i in theirs.size():
		var V := _all.slice(theirs[i].v[0], theirs[i].v[0] + theirs[i].v[1]).to_vector3_array()
		var N := _all.slice(theirs[i].n[0], theirs[i].n[0] + theirs[i].n[1]).to_vector3_array()
		var X := _all.slice(theirs[i].ix[0], theirs[i].ix[0] + theirs[i].ix[1]).to_int32_array()
		var v: PackedVector3Array = mine[i].arrays[Mesh.ARRAY_VERTEX]
		var n: PackedVector3Array = mine[i].arrays[Mesh.ARRAY_NORMAL]
		var x: PackedInt32Array = mine[i].arrays[Mesh.ARRAY_INDEX]
		if V.size() != v.size():
			_say(what, false, "%s: %d points, in the workshop %d" % [mine[i].name, v.size(), V.size()])
			return
		var seen := {}
		for k in range(0, X.size(), 3): seen[_corner(X, k)] = true
		var used := PackedByteArray()      # only what is drawn counts
		used.resize(v.size())
		for k in range(0, x.size(), 3):
			if not seen.erase(_corner(x, k)): other += 1
			for c in 3: used[x[k + c]] = 1
		other += seen.size()
		drawn += x.size() / 3
		for k in v.size(): if used[k]:
			var d := v[k].distance_to(V[k])
			most = maxf(most, d)
			sum += d
			many += 1
			if d > near:
				beyond += 1
				if v[k].y > step: above += 1
			light += n[k].angle_to(N[k]) if N[k] else 0.0
	_say(what, (above == 0 and beyond <= many / 200 if step > -INF else beyond <= many / 1000) and other <= drawn / 1000, "%d points, middle %.3f mm, farthest %.2f mm, %d beyond %.1f mm; light %.2f degrees; %d triangles, %d other" % [many, sum / maxi(1, many) * 1000, most * 1000, beyond, near * 1000, rad_to_deg(light / maxi(1, many)), drawn, other])

## Without regard to which corner comes first and which way round it goes.
static func _corner(ix: PackedInt32Array, k: int) -> Vector3i:
	var a := [ix[k], ix[k + 1], ix[k + 2]]
	a.sort()
	return Vector3i(a[0], a[1], a[2])
