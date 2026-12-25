class_name HeroModel extends Model
## A hero with a body, a face and hair of its own, in the clothes of its class, moving like every other figure.
## The movements come from heroes/moves, recorded for three heights of each type of body.  Here the bones get the places of this body, and the hips move by as much more or less as its legs are longer or shorter.
const EYES := preload("res://shaders/figure_eyes.gdshader")
const ROOTS := preload("res://shaders/figure_roots.gdshader")
static var _clothes := {}      ## surface of clothes or weapons -> material, shared by all heroes
static var _weapons := {}
var look: Dictionary
var _mine := {}      ## the materials that carry this hero's colours
var _skin: MeshInstance3D
var _head: MeshInstance3D

## made: {body, head, joints} from HeroShape; dress: a class, or "" for shirt and hose with empty hands.
func _init(look_: Dictionary, dress: String, made: Dictionary, kind_ := "") -> void:
	look = look_
	var way := HeroModel.moves_of(look, dress)
	super(kind_, HeroModel._card(look, way), HeroModel._put_together(look, dress, way, made))
	for m in meshes: if m.name == "Body": _skin = m
	for m in meshes: if m.name == "Head": _head = m
	colour(look)

static func outfit_of(dress: String) -> String: return HeroLook.card().classes[dress].outfit if HeroLook.card().classes.has(dress) else ""
static func moves_of(l: Dictionary, dress: String) -> String:
	var c: Dictionary = HeroLook.card().classes
	return "res://heroes/moves/%s_%s_%s/%s_%s_%s" % [l.body, HeroLook.hold(l.height), c[dress if c.has(dress) else "fighter"].weapons, l.body, HeroLook.hold(l.height), c[dress if c.has(dress) else "fighter"].weapons]

static func _legs(at: Callable) -> float: return at.call("thigh_r").distance_to(at.call("calf_r")) + at.call("calf_r").distance_to(at.call("foot_r"))

static func _card(l: Dictionary, way: String) -> Dictionary:
	var c: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(way + ".json"))
	var bones: Array = HeroLook.card().bones
	var joints := HeroShape.joints_of(l)
	var longer: float = _legs(func(n: String) -> Vector3: return joints[bones.find(n)]) / c.legs
	c.longer = longer
	if c.animations.walk.has("metres"): c.animations.walk.metres *= longer
	c.height_m = HeroLook.centimetres(l) / 100.0
	return c

static func _put_together(l: Dictionary, dress: String, way: String, made: Dictionary) -> Node3D:
	var body: Node3D = load(way + ".glb").instantiate()
	var c := _card(l, way)
	var card_ := HeroLook.card()
	var s: Skeleton3D = body.find_children("*", "Skeleton3D", true, false)[0]
	var p: AnimationPlayer = body.find_children("*", "AnimationPlayer", true, false)[0]
	# the bones of this body
	var turns: Array = card_.types[l.body].turns
	var joints: PackedVector3Array = made.joints
	var world: Array[Quaternion] = []
	var skin := Skin.new()
	for i in card_.bones.size():
		var up := int(card_.parent[i])
		var q := Quaternion(turns[i][0], turns[i][1], turns[i][2], turns[i][3]).normalized()
		world.append(q if up < 0 else world[up] * q)
		var b := s.find_bone(card_.bones[i])
		var at := joints[i] if up < 0 else world[up].inverse() * (joints[i] - joints[up])
		s.set_bone_rest(b, Transform3D(Basis(q), at))
		s.set_bone_pose_position(b, at)
		skin.add_named_bind(card_.bones[i], Transform3D(Basis(world[i]), joints[i]).affine_inverse())
	var library := AnimationLibrary.new()
	if dress == "": library.add_animation("idle", _breathing(_way_to(p, s), world))
	else: _move(p, library, s, joints, world, c)
	p.remove_animation_library("")
	p.add_animation_library("", library)
	# weapons in the hands, or empty hands
	for h: Dictionary in c.held:
		var m: MeshInstance3D = body.find_child(h.item, true, false)
		if dress == "":
			m.get_parent().remove_child(m)
			m.free()
		else: m.mesh = _weapon(h.item, h.shape)
	var grain: MeshInstance3D = s.find_children("*", "MeshInstance3D", false, false)[0]
	s.remove_child(grain)
	grain.free()
	for part: String in ["Body", "Head"]:
		var m := MeshInstance3D.new()
		m.name = part
		m.mesh = made[part.to_lower()]
		m.skin = skin
		s.add_child(m)
		m.skeleton = NodePath("..")
	return body

## The recorded movements, with the hips where the legs of this body put them.
static func _move(p: AnimationPlayer, library: AnimationLibrary, s: Skeleton3D, joints: PackedVector3Array, world: Array[Quaternion], c: Dictionary) -> void:
	var bones: Array = HeroLook.card().bones
	var hips := s.find_bone("pelvis")
	var was := HeroHead._vec(c.pelvis)
	var now := s.get_bone_rest(hips).origin
	for n in p.get_animation_library("").get_animation_list(): library.add_animation(n, p.get_animation_library("").get_animation(n).duplicate())
	for n in library.get_animation_list():
		var a := library.get_animation(n)
		var t := _track(a, "pelvis", Animation.TYPE_POSITION_3D)
		for k in a.track_get_key_count(t): a.track_set_key_value(t, k, now + (a.track_get_key_value(t, k) - was) * c.longer)
	# standing still, its feet are as high above the ground as in the body as it was made
	var stand_ := library.get_animation("idle")
	var low := INF
	for foot: String in ["ball_l", "ball_r"]: low = minf(low, _place(stand_, joints, world, foot).y)
	var lift := minf(joints[bones.find("ball_l")].y, joints[bones.find("ball_r")].y) - low
	var up := world[bones.find("Root")].inverse() * Vector3(0, lift, 0)
	for n in library.get_animation_list():
		var a := library.get_animation(n)
		var t := _track(a, "pelvis", Animation.TYPE_POSITION_3D)
		for k in a.track_get_key_count(t): a.track_set_key_value(t, k, a.track_get_key_value(t, k) + up)

## Where the bones are for an animation: the path every track of the file begins with.
static func _way_to(p: AnimationPlayer, s: Skeleton3D) -> NodePath:
	var a := p.get_animation(p.get_animation_list()[0])
	for t in a.get_track_count(): if a.track_get_type(t) == Animation.TYPE_ROTATION_3D and s.find_bone(a.track_get_path(t).get_concatenated_subnames()) >= 0: return NodePath(a.track_get_path(t).get_concatenated_names())
	return NodePath()

## Standing with empty hands and breathing: idle() of workshop-3d/character-creator/figure.js, without looking around.  Degrees about the wearer's left, back and up.
static func _breathing(way: NodePath, world: Array[Quaternion]) -> Animation:
	const LOOP := 15.2
	var bones: Array = HeroLook.card().bones
	var parent: Array = HeroLook.card().parent
	var a := Animation.new()
	a.length = LOOP
	var turned := []
	for n: String in ["spine_02", "spine_03", "neck_01", "head", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r"]: turned.append([bones.find(n), n, a.add_track(Animation.TYPE_ROTATION_3D)])
	turned.sort()
	for x: Array in turned: a.track_set_path(x[2], NodePath("%s:%s" % [way, x[1]]))
	for k in 62:
		var t := LOOP * k / 61
		var b := sin(t / LOOP * 8 * PI)
		var by := {spine_02 = Vector3(-.35 * b, 0, 0), spine_03 = Vector3(-.75 * b, 0, 0), neck_01 = Vector3(.6 * b, 0, 0), head = Vector3(.45 * b, 0, 0), clavicle_l = Vector3(0, -.55 * b, 0), clavicle_r = Vector3(0, .55 * b, 0), upperarm_l = Vector3(0, 9, 0), upperarm_r = Vector3(0, -9, 0)}
		var now := {}      # what is turned already, in the world
		for x: Array in turned:
			var up := int(parent[x[0]])
			var above := up
			while above >= 0 and not now.has(above): above = int(parent[above])
			var over: Quaternion = world[up] if above < 0 else now[above] * world[above].inverse() * world[up]
			var d: Vector3 = by[x[1]] * PI / 180
			var q := over.inverse() * Quaternion(Vector3.UP, d.z) * Quaternion(Vector3.FORWARD, d.y) * Quaternion(Vector3.RIGHT, d.x) * over * world[up].inverse() * world[x[0]]
			now[x[0]] = over * q
			a.rotation_track_insert_key(x[2], t, q)
	return a

static func _track(a: Animation, bone: String, type: int) -> int:
	for t in a.get_track_count(): if a.track_get_type(t) == type and a.track_get_path(t).get_concatenated_subnames() == bone: return t
	return -1

## Where a bone is in the first moment of a movement.
static func _place(a: Animation, joints: PackedVector3Array, world: Array[Quaternion], bone: String) -> Vector3:
	var c := HeroLook.card()
	var line := []
	var i: int = c.bones.find(bone)
	while i >= 0:
		line.push_front(i)
		i = int(c.parent[i])
	var x := Transform3D.IDENTITY
	for k: int in line:
		var up := int(c.parent[k])
		var at := joints[k] if up < 0 else world[up].inverse() * (joints[k] - joints[up])
		var q := world[k] if up < 0 else world[up].inverse() * world[k]
		var t := _track(a, c.bones[k], Animation.TYPE_POSITION_3D)
		if t >= 0: at = a.position_track_interpolate(t, 0)
		t = _track(a, c.bones[k], Animation.TYPE_ROTATION_3D)
		if t >= 0: q = a.rotation_track_interpolate(t, 0)
		x = x * Transform3D(Basis(q), at)
	return x.origin

static func _weapon(item: String, shape: Dictionary) -> ArrayMesh:
	var key := item + JSON.stringify(shape)
	if _weapons.has(key): return _weapons[key]
	var f := Shelf.at("res://heroes/held/%s.bin" % item)
	var r := ArrayMesh.new()
	r.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_RELATIVE
	var bends := false
	for m: Dictionary in f.meta.meshes: bends = bends or "drawn" in m.shapes
	if bends: r.add_blend_shape("drawn")      # a bow: moved by the animation
	var paints := []
	for i in f.meta.meshes.size():
		var m: Dictionary = f.meta.meshes[i]
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		var V := f.points("%d/v" % i).duplicate()
		for s: String in m.shapes: if shape.get(s):
			var d := f.points("%d/%s" % [i, s])
			for k in V.size(): V[k] += d[k] * shape[s]
		a[Mesh.ARRAY_VERTEX] = V
		a[Mesh.ARRAY_NORMAL] = f.points("%d/n" % i)
		if f.has("%d/uv" % i): a[Mesh.ARRAY_TEX_UV] = f.spots("%d/uv" % i)
		if f.has("%d/t" % i): a[Mesh.ARRAY_TANGENT] = f.floats("%d/t" % i)
		if f.has("%d/c" % i): a[Mesh.ARRAY_COLOR] = f.colours("%d/c" % i)
		a[Mesh.ARRAY_INDEX] = f.ints("%d/ix" % i)
		var moved := []
		if bends:
			var b := []
			b.resize(3)
			var none := PackedVector3Array()
			none.resize(V.size())
			b[0] = f.points("%d/drawn" % i) if "drawn" in m.shapes else none
			b[1] = none
			if a[Mesh.ARRAY_TANGENT]:
				var flat := PackedFloat32Array()
				flat.resize(4 * V.size())
				b[2] = flat
			moved.append(b)
		r.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, moved)
		paints.append({kind = "cloth", look = m.look})
	r.set_meta("paints", paints)
	_weapons[key] = r
	return r

# ---------------------------------------------------------------- colours
static func picture(name_: Variant) -> Texture2D: return load("res://heroes/pictures/" + name_) if name_ is String else null
static func light(c: Vector3) -> Color: return Color(c.x, c.y, c.z).linear_to_srgb()

func _dress(m: MeshInstance3D, i: int) -> Material:
	var p: Dictionary = m.mesh.get_meta("paints")[i]
	if p.kind in ["cloth", "tie"]:
		var key := JSON.stringify(p.look)
		if not _clothes.has(key): _clothes[key] = _paint(p.look, FIGURE)
		return _clothes[key]
	var key := "%s %s" % [p.kind, m.mesh.surface_get_name(i)]
	if not _mine.has(key):
		var s := _paint(p.get("look", {rough = .6}), EYES if p.kind == "eyes" else ROOTS if p.kind == "roots" else FIGURE)
		if p.kind == "eyes": s.set_shader_parameter("made", Vector2(p.iris[0], p.iris[1]))
		s.set_meta("mean", HeroHead._vec(p.get("mean", [1, 1, 1])))
		_mine[key] = s
	return _mine[key]

static func _paint(l: Dictionary, shader: Shader) -> ShaderMaterial:
	var s := ShaderMaterial.new()
	s.shader = shader
	s.set_shader_parameter("albedo_map", picture(l.get("albedo")))
	s.set_shader_parameter("orm_map", picture(l.get("orm")))
	s.set_shader_parameter("normal_map", picture(l.get("normal")))
	s.set_shader_parameter("colour", light(HeroHead._vec(l.get("colour", [1, 1, 1]))))
	s.set_shader_parameter("roughness", l.get("rough", 1.0))
	s.set_shader_parameter("metallic", l.get("metal", 0.0))
	s.set_shader_parameter("bump", float(l.get("bump", 1.0)) if l.get("normal") else 0.0)
	if shader == FIGURE: s.next_pass = _outline()
	return s

## Other colours on the same figure.
func colour(l: Dictionary) -> void:
	look = l
	var tone := HeroLook.tone(l.skin)
	var c := Color(l.hair_colour).srgb_to_linear()
	var hair := Vector3(c.r, c.g, c.b)
	for key: String in _mine:
		var s: ShaderMaterial = _mine[key]
		var to := tone
		match key.get_slice(" ", 0):
			"body": to = (s.get_meta("mean") * tone).min(Vector3.ONE)
			"eyes": to = Vector3.ONE * (.55 + .45 * minf(1, (tone.x + tone.y + tone.z) / 3))      # in a dark face full white would glow
			"brows": to = hair * 1.1
			"hair": to = hair * 1.75
			"roots": to = hair.lerp(Vector3.ONE * .3 * (c.r + c.g + c.b), .45) * 1.1
		for x: ShaderMaterial in [s] + ([s.get_meta("thin")] if s.has_meta("thin") else []):
			x.set_shader_parameter("colour", light(to))
			if key.begins_with("eyes"): x.set_shader_parameter("iris", Color(l.eyes))

## Another head on the same body: other sliders, hair or beard.
func new_head(mesh: ArrayMesh, l: Dictionary) -> void:
	_exchange(_head, mesh)
	colour(l)

func _exchange(m: MeshInstance3D, mesh: ArrayMesh) -> void:
	for i in m.mesh.get_surface_count(): m.set_surface_override_material(i, null)
	m.mesh = mesh
	_own[m] = []
	for i in mesh.get_surface_count():
		_own[m].append(_dress(m, i))
		m.set_surface_override_material(i, _own[m][i] if seen > .995 else _thin(_own[m][i]))
