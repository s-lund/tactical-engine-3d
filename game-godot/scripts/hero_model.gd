class_name HeroModel extends Model
## A hero with a body, a face and hair of its own, in the clothes of its class, moving like every other figure.
## The movements come from heroes/moves, recorded for three heights of each type of body.  Here the bones get the places of this body, and the hips move by as much more or less as its legs are longer or shorter.
const EYES := preload("res://shaders/figure_eyes.gdshader")
const ROOTS := preload("res://shaders/figure_roots.gdshader")
const SKIN_SHADER := preload("res://shaders/figure_skin.gdshader")
const SKIN_THIN := preload("res://shaders/figure_skin_thin.gdshader")
static var _clothes := {}      ## surface of clothes or weapons -> material, shared by all heroes
static var _weapons := {}
var look: Dictionary
var species := "human"
var size := "medium"
var gear_key := ""      ## HeroGear spec key this rig was put together for
var outfit_name := ""      ## outfit baked into made.body
var _mine := {}      ## the materials that carry this hero's colours
var _skin: MeshInstance3D
var _head: MeshInstance3D
var _light_at: BoneAttachment3D
var _light_orb: MeshInstance3D
var _light_lamp: OmniLight3D
var _light_hooded := false
var _light_t := 0.0
var _held_light_bones := []      ## bones currently holding a sculpted 3D light mesh (torch/lantern/lamp)
var _aura_nodes := {}      ## bone -> {at: BoneAttachment3D, light: OmniLight3D, energy: float, pulse: float}
var _aura_t := 0.0

## made: {body, head, joints} from HeroShape; dress: HeroGear spec Dictionary, a class String, or "" for shirt and hose with empty hands.
func _init(look_: Dictionary, dress: Variant, made: Dictionary, kind_ := "", species_ := "human", size_ := "medium") -> void:
	look = look_
	species = species_
	size = size_
	var spec := HeroModel._spec(dress)
	gear_key = spec.get("key", "")
	outfit_name = spec.get("outfit", outfit_of(dress) if dress is String else "")
	if str(spec.get("right", "")) in HeroGear.LIGHT_MESHES: _held_light_bones.append("hand_r")
	if str(spec.get("left", "")) in HeroGear.LIGHT_MESHES: _held_light_bones.append("hand_l")
	var way := HeroModel.moves_of(look, spec.hold)
	super(kind_, HeroModel._card(look, way, species, size), HeroModel._put_together(look, spec, way, made, species, size))
	for m in meshes: if m.name == "Body": _skin = m
	for m in meshes: if m.name == "Head": _head = m
	colour(look)
	if spec.has("light_bone"): set_hand_light(spec.light_bone, spec.get("hooded", false))
	set_magic_aura("hand_r", spec.get("right_fx", {}) if spec.get("right_fx") is Dictionary else {}, str(spec.get("right", "")) != "")
	set_magic_aura("hand_l", spec.get("left_fx", {}) if spec.get("left_fx") is Dictionary else {}, str(spec.get("left", "")) != "")

static func outfit_of(dress: String) -> String: return HeroLook.card().classes[dress].outfit if HeroLook.card().classes.has(dress) else ""
static func moves_of(l: Dictionary, hold_: String) -> String:
	var h := hold_ if HeroLook.card().get("holds", []).is_empty() or hold_ in HeroLook.card().holds else "sword_shield"
	return "res://heroes/moves/%s_%s_%s/%s_%s_%s" % [l.body, HeroLook.hold(l.height), h, l.body, HeroLook.hold(l.height), h]

static func _spec(dress: Variant) -> Dictionary:
	if dress is Dictionary: return dress
	if dress is String and dress == "": return {plain = true, hold = "sword_shield", right = "", left = "", flip_l = false, shift_r = 0.0, shift_l = 0.0, key = ""}
	var c: Dictionary = HeroLook.card().classes
	var w: String = c[dress if c.has(dress) else "fighter"].weapons
	return {use_default = true, hold = w, right = "", left = "", flip_l = false, shift_r = 0.0, shift_l = 0.0, key = w}

static func _legs(at: Callable) -> float: return at.call("thigh_r").distance_to(at.call("calf_r")) + at.call("calf_r").distance_to(at.call("foot_r"))

static func _card(l: Dictionary, way: String, species_ := "human", size_ := "medium") -> Dictionary:
	var c: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(way + ".json"))
	var bones: Array = HeroLook.card().bones
	var joints := HeroShape.joints_of(l)
	var longer: float = _legs(func(n: String) -> Vector3: return joints[bones.find(n)]) / c.legs
	var s := HeroLook.scale_of(species_, size_)
	c.longer = longer
	if c.animations.walk.has("metres"): c.animations.walk.metres *= longer * s
	c.height_m = HeroLook.centimetres(l, species_, size_) / 100.0
	return c

static func _put_together(l: Dictionary, spec: Dictionary, way: String, made: Dictionary, species_ := "human", size_ := "medium") -> Node3D:
	var body: Node3D = load(way + ".glb").instantiate()
	var c := _card(l, way, species_, size_)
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
	if spec.get("plain", false): library.add_animation("idle", _breathing(_way_to(p, s), world))
	else: _move(p, library, s, joints, world, c)
	p.remove_animation_library("")
	p.add_animation_library("", library)
	# weapons in the hands, clip extras (arrow, bolt, lever, flail ball), or empty hands
	var fit: Dictionary = card_.get("fit", {}).get("%s_%s" % [l.body, HeroLook.hold(l.height)], {})
	for h: Dictionary in c.held:
		var m: MeshInstance3D = body.find_child(h.get("node", h.item), true, false)
		if m == null: continue
		if spec.get("plain", false):
			m.get_parent().remove_child(m)
			m.free()
			continue
		if h.get("extra", false):
			m.mesh = _weapon(h.item, {}, h.get("moving", []))
			continue
		var bone: String = h.get("bone", "hand_r")
		var want: String = h.item if spec.get("use_default", false) else (spec.right if bone == "hand_r" else spec.left)
		if want == "":
			m.get_parent().remove_child(m)
			m.free()
			continue
		var shape_: Dictionary = h.shape if want == h.item and not h.shape.is_empty() else fit.get(want, {})
		m.mesh = _weapon(want, shape_, h.get("moving", []))
		var hand_fx: Variant = spec.get("right_fx") if bone == "hand_r" else spec.get("left_fx")
		if hand_fx is Dictionary and str(hand_fx.get("preset", "none")) not in ["", "none"]:
			m.set_meta("magic_fx", hand_fx)
			m.set_meta("held_mesh", want)
			m.set_meta("non_metallic", bool(spec.get("right_non_metallic" if bone == "hand_r" else "left_non_metallic", false)))
		if bone == "hand_r":
			var roll_r: float = float(spec.get("roll_r", 0.0))
			if roll_r != 0.0: m.rotation.z = roll_r
		elif bone == "hand_l":
			if spec.get("flip_l", false): m.rotation.y = PI
			var roll_l: float = float(spec.get("roll_l", 0.0))
			if roll_l != 0.0: m.rotation.z = roll_l
		var shift: float = spec.get("shift_r", 0.0) if bone == "hand_r" else spec.get("shift_l", 0.0)
		if shift != 0.0: m.position.y = shift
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
	# Apply species height scale on the inner body node so actor.scale stays free for Figure.size (enlarged/Large Form/reduced).
	var s_scale := HeroLook.scale_of(species_, size_)
	if not is_equal_approx(s_scale, 1.0): body.scale = Vector3.ONE * s_scale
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

static func _weapon(item: String, shape: Dictionary, moving: Array = []) -> ArrayMesh:
	var key := "%s|%s|%s" % [item, JSON.stringify(shape), ",".join(moving)]
	if _weapons.has(key): return _weapons[key]
	var f := Shelf.at("res://heroes/held/%s.bin" % item)
	var r := ArrayMesh.new()
	r.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_RELATIVE
	var keep: Array[String] = []
	for bn: String in moving:
		for m: Dictionary in f.meta.meshes:
			if bn in m.shapes:
				keep.append(bn)
				r.add_blend_shape(bn)      # bow/crossbow drawn, flail loose: moved by the animation
				break
	var paints := []
	for i in f.meta.meshes.size():
		var m: Dictionary = f.meta.meshes[i]
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		var V := f.points("%d/v" % i).duplicate()
		for s: String in m.shapes: if not s in keep and shape.get(s):
			var d := f.points("%d/%s" % [i, s])
			for k in V.size(): V[k] += d[k] * shape[s]
		a[Mesh.ARRAY_VERTEX] = V
		a[Mesh.ARRAY_NORMAL] = f.points("%d/n" % i)
		if f.has("%d/uv" % i): a[Mesh.ARRAY_TEX_UV] = f.spots("%d/uv" % i)
		if f.has("%d/t" % i): a[Mesh.ARRAY_TANGENT] = f.floats("%d/t" % i)
		if f.has("%d/c" % i): a[Mesh.ARRAY_COLOR] = f.colours("%d/c" % i)
		a[Mesh.ARRAY_INDEX] = f.ints("%d/ix" % i)
		var moved := []
		for bn: String in keep:
			var b := []
			b.resize(3)
			var none := PackedVector3Array()
			none.resize(V.size())
			b[0] = f.points("%d/%s" % [i, bn]) if bn in m.shapes else none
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

## A standalone held mesh (weapon or shield) with its shared PBR materials, for laying dropped gear on a tile.
static func weapon_prop(item: String, fx: Dictionary = {}, non_metallic := false) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = _weapon(item, {}, [])
	var paints: Array = m.mesh.get_meta("paints")
	var has_fx := not fx.is_empty() and str(fx.get("preset", "none")) not in ["", "none"]
	var metal_only := 0.0 if (non_metallic or HeroGear.mesh_non_metallic("held", item)) else 1.0
	for i in paints.size():
		var key := JSON.stringify([paints[i].look, fx, metal_only], "", true) if has_fx else JSON.stringify(paints[i].look)
		if not _clothes.has(key): _clothes[key] = _paint(paints[i].look, FIGURE, fx if has_fx else {}, metal_only)
		m.set_surface_override_material(i, _clothes[key])
	return m

## Subtle colored magic aura on a weapon hand bone when shader_fx declares aura_light (separate from set_hand_light).
func set_magic_aura(bone: String, fx: Dictionary, active := true) -> void:
	var hex: Variant = fx.get("aura_light") if active and fx is Dictionary else null
	var valid: bool = hex is String and str(hex) != "" and Color.html_is_valid(str(hex))
	if not valid or skeleton == null or skeleton.find_bone(bone) < 0:
		if _aura_nodes.has(bone): (_aura_nodes[bone].at as BoneAttachment3D).visible = false
		return
	var entry: Dictionary
	if not _aura_nodes.has(bone):
		var at := BoneAttachment3D.new()
		at.name = "MagicAura_" + bone
		at.bone_name = bone
		skeleton.add_child(at)
		var omni := OmniLight3D.new()
		omni.omni_range = 1.4
		omni.omni_attenuation = 1.75
		omni.shadow_enabled = false
		omni.position = Vector3(0, .18, 0)
		at.add_child(omni)
		entry = {at = at, light = omni, energy = 0.55, pulse = 0.0}
		_aura_nodes[bone] = entry
	else:
		entry = _aura_nodes[bone]
	var col := Color(str(hex))
	entry.at.bone_name = bone
	entry.at.visible = true
	entry.energy = clampf(0.35 + float(fx.get("strength", 0.5)) * 0.35, 0.35, 0.78)
	entry.pulse = float(fx.get("pulse", 0.0))
	(entry.light as OmniLight3D).light_color = col
	(entry.light as OmniLight3D).light_energy = entry.energy

## Warm firelight at the hand holding a lit torch, lantern, or lamp.
## Uses a flickering OmniLight3D when the sculpted 3D light mesh is in that hand (its flame mesh already glows), and keeps the fallback orb otherwise.
func set_hand_light(bone: String, hooded := false) -> void:
	if bone == "" or skeleton == null or skeleton.find_bone(bone) < 0:
		if _light_at: _light_at.visible = false
		return
	if _light_at == null:
		_light_at = BoneAttachment3D.new()
		_light_at.name = "HandLight"
		skeleton.add_child(_light_at)
		_light_orb = MeshInstance3D.new()
		var sp := SphereMesh.new()
		sp.radius = .045
		sp.height = .09
		sp.radial_segments = 12
		sp.rings = 6
		_light_orb.mesh = sp
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_light_orb.material_override = mat
		_light_orb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_light_orb.position = Vector3(0, .14, 0)
		_light_at.add_child(_light_orb)
		_light_lamp = OmniLight3D.new()
		_light_lamp.omni_range = 1.65
		_light_lamp.omni_attenuation = 1.6
		_light_lamp.shadow_enabled = false
		_light_lamp.position = Vector3(0, .26, 0)
		_light_at.add_child(_light_lamp)
	_light_at.bone_name = bone
	_light_at.visible = true
	_light_hooded = hooded
	var has_3d := bone in _held_light_bones
	_light_orb.visible = not has_3d
	(_light_orb.material_override as StandardMaterial3D).albedo_color = Color(1.0, .62, .24, .45) if hooded else Color(1.0, .72, .32, .92)
	_light_orb.scale = Vector3.ONE * (.58 if hooded else 1.0)
	_light_lamp.light_color = Color(1.0, .68, .28)
	_light_lamp.light_energy = .32 if hooded else .75

func update(dt: float) -> void:
	super(dt)
	if _light_at and _light_at.visible:
		_light_t += dt
		var flicker := 1.0 + .09 * sin(_light_t * 11.0) + .05 * sin(_light_t * 27.0)
		if _light_orb.visible:
			var base := .58 if _light_hooded else 1.0
			_light_orb.scale = Vector3.ONE * (base * flicker)
		if _light_lamp:
			_light_lamp.light_energy = (.32 if _light_hooded else .75) * flicker
	if not _aura_nodes.is_empty():
		_aura_t += dt
		for entry: Dictionary in _aura_nodes.values():
			if not (entry.at as BoneAttachment3D).visible: continue
			var p: float = entry.pulse
			var fac := (0.84 + 0.16 * sin(_aura_t * p)) if p > 0.0 else 1.0
			(entry.light as OmniLight3D).light_energy = float(entry.energy) * fac

# ---------------------------------------------------------------- colours
static func picture(name_: Variant) -> Texture2D: return load("res://heroes/pictures/" + name_) if name_ is String else null
static func light(c: Vector3) -> Color: return Color(c.x, c.y, c.z).linear_to_srgb()

static func _metal_only_for(m: MeshInstance3D, p: Dictionary) -> float:
	if m.has_meta("non_metallic"):
		return 0.0 if bool(m.get_meta("non_metallic")) else 1.0
	if m.has_meta("held_mesh"):
		return 0.0 if HeroGear.mesh_non_metallic("held", str(m.get_meta("held_mesh"))) else 1.0
	if p.has("non_metallic") and bool(p.get("non_metallic")):
		return 0.0
	var sl := str(p.get("slot", ""))
	if sl == "cloak": return 0.0
	if sl == "head" and HeroGear.mesh_non_metallic("head", str(p.get("piece", ""))): return 0.0
	return 1.0

func _dress(m: MeshInstance3D, i: int) -> Material:
	var p: Dictionary = m.mesh.get_meta("paints")[i]
	if p.kind in ["cloth", "tie", "att"]:
		var fx: Dictionary = p.get("fx", {}) if p.get("fx") is Dictionary else {}
		if fx.is_empty() and m.has_meta("magic_fx") and m.get_meta("magic_fx") is Dictionary:
			fx = m.get_meta("magic_fx")
		var has_fx := not fx.is_empty() and str(fx.get("preset", "none")) not in ["", "none"]
		var metal_only := _metal_only_for(m, p) if has_fx else 1.0
		var key := JSON.stringify([p.look, fx, metal_only], "", true) if has_fx else JSON.stringify(p.look)
		if not _clothes.has(key): _clothes[key] = _paint(p.look, FIGURE, fx if has_fx else {}, metal_only)
		return _clothes[key]
	var key := "%s %s" % [p.kind, m.mesh.surface_get_name(i)]
	if not _mine.has(key):
		var shader: Shader = EYES if p.kind == "eyes" else ROOTS if p.kind == "roots" else SKIN_SHADER if p.kind in ["body", "skin"] else FIGURE
		var s := _paint(p.get("look", {rough = .6}), shader)
		if p.kind == "eyes": s.set_shader_parameter("made", Vector2(p.iris[0], p.iris[1]))
		s.set_meta("mean", HeroHead._vec(p.get("mean", [1, 1, 1])))
		_mine[key] = s
	return _mine[key]

func _thin(s: ShaderMaterial) -> Material:
	if not s.has_meta("thin"):
		var t: ShaderMaterial = s.duplicate()
		if s.shader == SKIN_SHADER: t.shader = SKIN_THIN
		elif s.shader == FIGURE: t.shader = FAINT
		t.next_pass = null
		s.set_meta("thin", t)
	return s.get_meta("thin")

static func _paint(l: Dictionary, shader: Shader, fx: Dictionary = {}, metal_only := 1.0) -> ShaderMaterial:
	var s := ShaderMaterial.new()
	s.shader = shader
	s.set_shader_parameter("albedo_map", picture(l.get("albedo")))
	s.set_shader_parameter("orm_map", picture(l.get("orm")))
	s.set_shader_parameter("normal_map", picture(l.get("normal")))
	s.set_shader_parameter("colour", light(HeroHead._vec(l.get("colour", [1, 1, 1]))))
	s.set_shader_parameter("roughness", l.get("rough", 1.0))
	s.set_shader_parameter("metallic", l.get("metal", 0.0))
	s.set_shader_parameter("bump", float(l.get("bump", 1.0)) if l.get("normal") else 0.0)
	if l.has("emissive") and l.emissive is Array and l.emissive.size() >= 3:
		s.set_shader_parameter("glow_emissive", Vector3(float(l.emissive[0]), float(l.emissive[1]), float(l.emissive[2])))
	if not fx.is_empty() and str(fx.get("preset", "none")) not in ["", "none"]:
		var mt: Array = fx.get("metal_tint", [1.0, 1.0, 1.0])
		var em: Array = fx.get("emissive", [0.0, 0.0, 0.0])
		s.set_shader_parameter("magic_tint", Vector3(float(mt[0]), float(mt[1]), float(mt[2])))
		s.set_shader_parameter("magic_emissive", Vector3(float(em[0]), float(em[1]), float(em[2])))
		s.set_shader_parameter("magic_strength", float(fx.get("strength", 0.0)))
		s.set_shader_parameter("magic_pulse", float(fx.get("pulse", 0.0)))
		s.set_shader_parameter("magic_metal_only", metal_only)
	if shader in [FIGURE, SKIN_SHADER]: s.next_pass = _outline()
	return s

## Other colours on the same figure.
func colour(l: Dictionary) -> void:
	look = l
	var face_info: Dictionary = HeroLook.card().faces.get(l.face, {})
	var mean: Vector3 = HeroHead._vec(face_info.mean) if face_info.has("mean") else (_mine["body Body"].get_meta("mean") if _mine.has("body Body") else Vector3(0.24, 0.13, 0.075))
	var desat := HeroLook.skin_desat(species)
	var tone := HeroLook.tone_for(l.skin, species, mean)
	var luma_mean := 0.2126 * mean.x + 0.7152 * mean.y + 0.0722 * mean.z
	var ref := Color(HeroLook.SKIN).srgb_to_linear()
	var luma_ref := 0.2126 * ref.r + 0.7152 * ref.g + 0.0722 * ref.b
	var base_head := mean.lerp(Vector3.ONE * luma_mean, desat)
	var c := Color(l.hair_colour).srgb_to_linear()
	var hair := Vector3(c.r, c.g, c.b)
	var mk: Dictionary = HeroLook.card().get("markings", {}).get(l.get("markings", ""), {}) if l.get("markings") is String else {}
	var m_col := Color.WHITE
	if not mk.is_empty():
		var mc := Color(l.get("marking_colour", "#2c2e32")).srgb_to_linear()
		m_col = light(Vector3(mc.r, mc.g, mc.b) * (luma_mean / maxf(luma_ref, 0.001)))
	var eye_mode := 1 if l.get("eye_style") == "solid" else 0
	var horn_c := Color(l.get("horn_colour", "#2c2a2e")).srgb_to_linear()
	var horn_v := Vector3(horn_c.r, horn_c.g, horn_c.b) * 1.05
	for key: String in _mine:
		var s: ShaderMaterial = _mine[key]
		var kind_s := key.get_slice(" ", 0)
		var to := tone
		match kind_s:
			"body":
				var b_mean: Vector3 = s.get_meta("mean")
				var b_luma := 0.2126 * b_mean.x + 0.7152 * b_mean.y + 0.0722 * b_mean.z
				to = (b_mean.lerp(Vector3.ONE * b_luma, desat) * tone).min(Vector3.ONE)
			"eyes": to = Vector3.ONE * (.55 + .45 * minf(1, (tone.x + tone.y + tone.z) / 3))      # in a dark face full white would glow
			"brows": to = hair * 1.1
			"hair": to = hair * 1.75
			"roots": to = hair.lerp(Vector3.ONE * .3 * (c.r + c.g + c.b), .45) * 1.1
			"horns": to = horn_v
		for x: ShaderMaterial in [s] + ([s.get_meta("thin")] if s.has_meta("thin") else []):
			x.set_shader_parameter("colour", light(to))
			if kind_s in ["body", "skin"]:
				x.set_shader_parameter("skin_desat", desat)
				x.set_shader_parameter("base_luma", 1.0 if kind_s == "body" else luma_mean)
				var tex_name: Variant = null
				if not mk.is_empty():
					if kind_s == "body": tex_name = mk.get("body")
					else:
						var h_mk: Variant = mk.get("head")
						tex_name = h_mk.get(l.face) if h_mk is Dictionary else h_mk
				x.set_shader_parameter("marking_map", picture(tex_name))
				x.set_shader_parameter("marking_colour", m_col)
				x.set_shader_parameter("marking_strength", float(mk.get("strength", 0.9)) if tex_name is String else 0.0)
				x.set_shader_parameter("marking_rough", float(mk.get("rough", 0.0)) if tex_name is String else 0.0)
			elif kind_s == "eyes":
				x.set_shader_parameter("iris", Color(l.eyes))
				x.set_shader_parameter("eye_mode", eye_mode)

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
