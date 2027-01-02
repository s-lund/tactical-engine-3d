class_name HeroShape extends RefCounted
## Works out the points of one hero: body with its two dials, clothes, head (hero_head.gd).  Figure in workshop-3d/character-creator/figure.js, without its files and pictures.
## It may run in a thread of its own.  Whoever keeps it and calls work() again gets only what has changed worked out anew.
const HEROES := "res://heroes/"
const FORM := 8      ## one more whenever the same look comes out differently: finished heroes in user:// are then made anew
const KEEP := 36      ## finished heroes that are kept
static var folder := "user://heroes"      ## where finished figures are kept; tests have their own
var threads := 1
var bare_test := false      ## only what figure.js does: tests/same_body.gd
var joints := PackedVector3Array()      ## places of all bones
var body: ArrayMesh
var head: ArrayMesh
var parts := []      ## everything worn, and the skin first: {name, paint, arrays}
var head_parts := []
var _drape: Drape
var _for := ""      # what body and clothes were worked out for

static func _norm_slots(slots: Dictionary) -> Dictionary:
	if slots.is_empty(): return {}
	var r := {}
	var hp: Variant = slots.get("head_piece")
	if hp is String and hp != "":
		r.head_piece = hp
		if bool(slots.get("hide_hair", false)): r.hide_hair = true
	var cp: Variant = slots.get("cloak_piece")
	if cp is String and cp != "": r.cloak_piece = cp
	for k: String in ["armor_fx", "head_fx", "cloak_fx"]:
		var fx: Variant = slots.get(k)
		if fx is Dictionary and str(fx.get("preset", "none")) not in ["", "none"]: r[k] = fx
	for k: String in ["armor_non_metallic", "head_non_metallic", "cloak_non_metallic"]:
		if bool(slots.get(k, false)): r[k] = true
	return r

## Everything that decides about the points, as text.
static func form(l: Dictionary, outfit: String, species := "human", size := "medium", slots: Dictionary = {}) -> String:
	return JSON.stringify([FORM, HeroLook.card().version, outfit, species, size, l.body, l.face, l.height, l.build, l.sliders, l.hair, l.beard, l.get("tusks"), l.get("horns"), _norm_slots(slots)], "", true)

func work(l: Dictionary, outfit: String, species := "human", size := "medium", slots: Dictionary = {}) -> void:
	var ns := _norm_slots(slots)
	var now := JSON.stringify([l.body, l.face, l.height, l.build, outfit, ns], "", true)
	if now != _for:
		_for = now
		_dress(l, outfit, ns)
		body = mesh_of(parts)
	var named := {}
	var bones: Array = HeroLook.card().bones
	for i in bones.size(): named[bones[i]] = joints[i]
	var hs := 1.0 if bare_test else HeroLook.head_scale_of(species, size)
	var hide_hair := false
	if not bare_test:
		if ns.has("head_piece"): hide_hair = bool(ns.get("hide_hair", false))
		elif HeroLook.card().outfits.has(outfit): hide_hair = bool(HeroLook.card().outfits[outfit][l.body].get("hide_hair", false))
	var h := HeroHead.new(l, {joints = named, bones = bones, drape = _drape.twin(), outfit = null if bare_test else outfit if HeroLook.card().outfits.has(outfit) else "", hide_hair = hide_hair}, threads, hs)
	head_parts = h.parts
	head = mesh_of(head_parts)

static func _marks(bits: String, n: int) -> PackedByteArray:
	var b := Marshalls.base64_to_raw(bits)
	var r := PackedByteArray()
	r.resize(n)
	for i in mini(n, 8 * b.size()): if b[i >> 3] & (128 >> (i & 7)): r[i] = 1
	return r
## Leaves out every triangle whose three corners are all marked.
static func _without(ix: PackedInt32Array, gone: PackedByteArray) -> PackedInt32Array:
	var r := PackedInt32Array()
	for i in range(0, ix.size(), 3): if not (gone[ix[i]] and gone[ix[i + 1]] and gone[ix[i + 2]]):
		r.append(ix[i])
		r.append(ix[i + 1])
		r.append(ix[i + 2])
	return r

static func _bent(f: Shelf, k: String, of: String, shapes: Array, w: Dictionary, unit := false) -> PackedVector3Array:
	var V := f.points(k + "/" + of)
	var own := false
	for s: String in shapes:
		var key := "%s/%s" % [k, s] + (".n" if unit else "")
		if w[s] == 0 or not f.has(key): continue
		var d := f.points(key)
		var by: float = w[s]
		if not own: V = V.duplicate()      # what the shelf hands out stays as it is
		own = true
		for i in V.size(): V[i] += d[i] * by
	return V

static func joints_of(l: Dictionary) -> PackedVector3Array:
	var t: Dictionary = HeroLook.card().types[l.body]
	var w := HeroLook.weights(l.height, l.build)
	var r := PackedVector3Array()
	for i in t.joints.size():
		var p := HeroHead._vec(t.joints[i])
		for k: String in t.shapes: if w[k]: p += w[k] * HeroHead._vec(t.shapes[k][i])
		r.append(p)
	return r

func _dress(l: Dictionary, outfit: String, slots: Dictionary = {}) -> void:
	var c := HeroLook.card()
	var t: String = l.body
	var w := HeroLook.weights(l.height, l.build)
	w.tucked = 0.0 if bare_test else 1.0      # the shirt in the hose
	joints = joints_of(l)
	var on: Dictionary = c.outfits[outfit if c.outfits.has(outfit) else ""][t]
	var piece_list: Array = on.pieces.duplicate()
	var head_piece: String = str(slots.get("head_piece", ""))
	var cloak_piece: String = str(slots.get("cloak_piece", ""))
	if head_piece != "" and c.pieces.has(head_piece) and c.pieces[head_piece].types.has(t):
		piece_list = piece_list.filter(func(pk: String) -> bool: return not (c.pieces[pk].slot in ["head", "head_under"]))
		piece_list.append(head_piece)
	else: head_piece = ""
	if cloak_piece != "" and c.pieces.has(cloak_piece) and c.pieces[cloak_piece].types.has(t):
		piece_list = piece_list.filter(func(pk: String) -> bool: return c.pieces[pk].slot != "cloak")
		piece_list.append(cloak_piece)
	else: cloak_piece = ""
	# the skin, without what clothes hide for good
	var f := Shelf.at(HEROES + "shapes/%s/body.bin" % t)
	var at := f.ints("0/at")
	var hidden := _marks(f.meta.under, 19200)      # underclothes: everybody wears something above them
	var under := hidden.duplicate()
	for i in hidden.size(): hidden[i] = 0
	for k: String in piece_list: _join(hidden, _marks(c.pieces[k].types[t].hides, hidden.size()))
	if not bare_test and on.has("skin"): _join(hidden, _marks(on.skin, hidden.size()))      # would come through the sleeves in a wide swing
	var gone := PackedByteArray()
	gone.resize(at.size())
	for i in at.size(): gone[i] = hidden[at[i]]
	var ix := _without(f.ints("0/ix"), gone)
	for i in at.size(): gone[i] = under[at[i]]
	ix = _without(ix, gone)
	var shade := f.floats("0/shade")
	var edge := f.bytes("edge/" + l.face)      # how the neck of this face passes into the skin of the body
	var col := PackedColorArray()
	col.resize(at.size())
	for i in at.size():
		var p := 3 * at[i]
		var s := shade[i] / 128
		col[i] = Color(s * edge[p], s * edge[p + 1], s * edge[p + 2])
	var shapes: Array = f.meta.meshes[0].shapes
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = _bent(f, "0", "v", shapes, w)
	a[Mesh.ARRAY_NORMAL] = _bent(f, "0", "n", shapes, w, true)
	if f.has("0/uv"): a[Mesh.ARRAY_TEX_UV] = f.spots("0/uv")
	if f.has("0/t"): a[Mesh.ARRAY_TANGENT] = f.floats("0/t")
	a[Mesh.ARRAY_COLOR] = col
	a[Mesh.ARRAY_INDEX] = ix
	a[Mesh.ARRAY_BONES] = f.ints("0/j")
	a[Mesh.ARRAY_WEIGHTS] = f.floats("0/w")
	if not bare_test and on.has("press"):      # under cloth it lies a little further in, or a bent back would come through a thin tunic
		var press := _marks(on.press, hidden.size())
		var V: PackedVector3Array = a[Mesh.ARRAY_VERTEX].duplicate()
		var N: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		for i in at.size(): if press[at[i]]: V[i] -= N[i] * .009
		a[Mesh.ARRAY_VERTEX] = V
	parts = [{name = "Body", paint = {kind = "body", mean = f.meta.mean[l.face]}, arrays = a, slot = ""}]
	var armor_fx: Dictionary = slots.get("armor_fx", {}) if slots.get("armor_fx") is Dictionary else {}
	var head_fx: Dictionary = slots.get("head_fx", {}) if slots.get("head_fx") is Dictionary else {}
	var cloak_fx: Dictionary = slots.get("cloak_fx", {}) if slots.get("cloak_fx") is Dictionary else {}
	var armor_nm := bool(slots.get("armor_non_metallic", false))
	var head_nm := bool(slots.get("head_non_metallic", false))
	var cloak_nm := bool(slots.get("cloak_non_metallic", false))
	# the clothes, inner first
	for k: String in piece_list:
		f = Shelf.at(HEROES + "shapes/%s/%s.bin" % [t, k])
		var below := PackedByteArray()      # what lies in the armpit of a garment worn above it would fold through that one
		if not bare_test: for o: String in piece_list: if c.pieces[o].types[t].covers.has(k):
			var m := _marks(c.pieces[o].types[t].covers[k], 8 * Marshalls.base64_to_raw(c.pieces[o].types[t].covers[k]).size())
			if below: _join(below, m)
			else: below = m
		var p_slot: String = c.pieces[k].slot
		var is_head_p := head_piece != "" and k == head_piece
		var is_cloak_p := cloak_piece != "" and k == cloak_piece
		var p_fx: Dictionary = head_fx if is_head_p else (cloak_fx if is_cloak_p else armor_fx)
		var p_nm := head_nm if is_head_p else (cloak_nm if is_cloak_p else armor_nm)
		var from := 0
		for i in f.meta.meshes.size():
			var m: Dictionary = f.meta.meshes[i]
			var n := str(i)
			a = []
			a.resize(Mesh.ARRAY_MAX)
			a[Mesh.ARRAY_VERTEX] = _bent(f, n, "v", m.shapes, w)
			a[Mesh.ARRAY_NORMAL] = f.points(n + "/n")
			if f.has(n + "/uv"): a[Mesh.ARRAY_TEX_UV] = f.spots(n + "/uv")
			if f.has(n + "/t"): a[Mesh.ARRAY_TANGENT] = f.floats(n + "/t")
			if f.has(n + "/c"): a[Mesh.ARRAY_COLOR] = f.colours(n + "/c")
			a[Mesh.ARRAY_INDEX] = f.ints(n + "/ix")
			var many: int = a[Mesh.ARRAY_VERTEX].size()
			if below: a[Mesh.ARRAY_INDEX] = _without(a[Mesh.ARRAY_INDEX], below.slice(from, from + many))
			from += many
			a[Mesh.ARRAY_BONES] = f.ints(n + "/j")
			a[Mesh.ARRAY_WEIGHTS] = f.floats(n + "/w")
			var paint := {kind = "cloth", look = m.look}
			if not p_fx.is_empty():
				paint.fx = p_fx
				paint.slot = p_slot
				paint.piece = k
				if p_nm: paint.non_metallic = true
			parts.append({name = m.name, paint = paint, arrays = a, slot = p_slot})
	# where hair will lie
	var named := {}
	for i in c.bones.size(): named[c.bones[i]] = joints[i]
	var neck := HeroHead.neck_of(Shelf.at(HEROES + "heads/%s.bin" % l.face), l)
	var chin := (neck * HeroHead._vec(c.faces[l.face].chin)).y
	_drape = Drape.new(named, chin)
	for p: Dictionary in parts:
		if p.slot in ["back", "head"]: continue      # a quiver or open crown/circlet: hair hangs naturally without drape distortion
		var worn: bool = p.slot != ""
		_drape.spread(p.arrays[Mesh.ARRAY_VERTEX], p.arrays[Mesh.ARRAY_INDEX], .012, worn, INF if worn else chin)

static func _join(a: PackedByteArray, b: PackedByteArray) -> void: for i in mini(a.size(), b.size()): if b[i]: a[i] = 1

static func mesh_of(all: Array) -> ArrayMesh:
	var m := ArrayMesh.new()
	var paints := []
	for p: Dictionary in all:
		if p.arrays[Mesh.ARRAY_INDEX].is_empty(): continue
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, p.arrays)
		m.surface_set_name(m.get_surface_count() - 1, p.name)
		paints.append(p.paint)
	m.set_meta("paints", paints)
	return m

# ---------------------------------------------------------------- finished heroes are kept, so that a fight need not work them out again
static func kept_at(l: Dictionary, outfit: String, species := "human", size := "medium", slots: Dictionary = {}) -> String: return folder.path_join(form(l, outfit, species, size, slots).md5_text() + ".res")

## Waits for a thread that builds figures.  It hands them to the graphics card through the main thread: that one must not simply stand still, or both would wait for each other.
static func wait_for(t: Thread) -> Variant:
	while t.is_alive():
		RenderingServer.force_sync()
		OS.delay_msec(1)
	return t.wait_to_finish()

## The finished hero: {body, head: ArrayMesh, joints}.  Takes a second or two when nobody has seen this hero before.
static func finished(l: Dictionary, outfit: String, threads_ := 1, species := "human", size := "medium", slots: Dictionary = {}) -> Dictionary:
	var path := kept_at(l, outfit, species, size, slots)
	if FileAccess.file_exists(path):
		var k: Resource = ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE)
		if k and k.get_meta("form", "") == form(l, outfit, species, size, slots):
			return {body = k.get_meta("body"), head = k.get_meta("head"), joints = k.get_meta("joints")}
	var s := HeroShape.new()
	s.threads = threads_
	s.work(l, outfit, species, size, slots)
	s.store(l, outfit, species, size, slots)
	return {body = s.body, head = s.head, joints = s.joints}

func store(l: Dictionary, outfit: String, species := "human", size := "medium", slots: Dictionary = {}) -> void:
	DirAccess.make_dir_recursive_absolute(folder)
	var k := Resource.new()
	k.set_meta("form", form(l, outfit, species, size, slots))
	k.set_meta("body", body)
	k.set_meta("head", head)
	k.set_meta("joints", joints)
	var path := kept_at(l, outfit, species, size, slots)
	var part := path.trim_suffix(".res") + ".%d.part.res" % OS.get_process_id()
	if ResourceSaver.save(k, part, ResourceSaver.FLAG_COMPRESS) == OK: DirAccess.rename_absolute(part, path)
	var all := Array(DirAccess.get_files_at(folder)).map(func(n: String) -> Array: return [FileAccess.get_modified_time(folder.path_join(n)), n])
	all.sort()
	for i in all.size() - KEEP: DirAccess.remove_absolute(folder.path_join(all[i][1]))
