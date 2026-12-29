class_name Model extends Actor
## A 3D figure or piece of scenery: res://models/<kind>/<kind>.glb with its card.

const FIGURE := preload("res://shaders/figure.gdshader")
const OUTLINE := preload("res://shaders/outline.gdshader")
const SOLID := preload("res://shaders/scenery.gdshader")
const LEAVES := preload("res://shaders/leaves.gdshader")
const THIN := preload("res://shaders/scenery_thin.gdshader")
const FAINT := preload("res://shaders/figure_thin.gdshader")
static var _made := {}      ## material of the file -> ours, shared by all figures of a kind
var _own := {}      ## mesh -> the material of each of its surfaces, while it is solid
static var _line: ShaderMaterial

var card: Dictionary
var player: AnimationPlayer
var skeleton: Skeleton3D
var meshes: Array[MeshInstance3D] = []
var _scenery := false
var _flash := 0.0
var _name := ""
var stride := 1.0      ## how much faster than its own pace it walks

## body: a figure that is put together already (hero_model.gd) instead of the one in the file of this kind.
func _init(kind_: String, card_: Dictionary, body: Node3D = null) -> void:
	kind = kind_
	card = card_
	tall = card.get("height_m", 1.7)
	_scenery = Kinds.is_scenery(kind)
	if body == null: body = load("res://models/%s/%s.glb" % [kind, kind]).instantiate()
	add_child(body)
	for p in body.find_children("*", "AnimationPlayer", true, false): player = p
	for s in body.find_children("*", "Skeleton3D", true, false): skeleton = s
	for m: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false):
		meshes.append(m)
		_own[m] = []
		for i in m.mesh.get_surface_count():
			_own[m].append(_dress(m, i))
			if _own[m][i]: m.set_surface_override_material(i, _own[m][i])
		m.extra_cull_margin = 1.5
	if _scenery:
		var how: Dictionary = Kinds.drawings.get(kind, card)
		var phase := randf() * 40.0
		for m in meshes:
			m.set_instance_shader_parameter("tall", tall)
			m.set_instance_shader_parameter("sway", how.get("sway", 0.0))
			m.set_instance_shader_parameter("phase", phase)
	var box := AABB()
	for m in meshes: box = box.merge(m.get_aabb())
	wide = clampf(maxf(box.size.x, box.size.z) * body.scale.x, .5, 8.0)
	if player:
		player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		for loop: String in ["idle", "walk"]:
			if player.has_animation(loop): player.get_animation(loop).loop_mode = Animation.LOOP_LINEAR
		var w: Dictionary = card.animations.get("walk", {})
		if w.has("metres"): speed = w.metres / w.seconds
		stand()
		player.seek(randf() * player.current_animation_length, true)

## Our material for a surface.
func _dress(m: MeshInstance3D, i: int) -> Material:
	var src := m.mesh.surface_get_material(i) as BaseMaterial3D
	if src == null: return null
	if _scenery and src.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA:      # glass: a faint warm film, or the lamp inside would turn it white
		if not _made.has(src):
			var g := StandardMaterial3D.new()
			g.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			g.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			g.albedo_color = Color(.79, .54, .29, .13)
			g.cull_mode = BaseMaterial3D.CULL_DISABLED
			_made[src] = g
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		return _made[src]
	if not _made.has(src):
		var s := ShaderMaterial.new()
		var leafy := src.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED
		s.shader = (LEAVES if leafy else SOLID) if _scenery else FIGURE
		s.set_shader_parameter("albedo_map", src.albedo_texture)
		s.set_shader_parameter("colour", src.albedo_color)
		s.set_shader_parameter("roughness", src.roughness)
		s.set_shader_parameter("metallic", src.metallic)
		s.set_shader_parameter("orm_map", src.roughness_texture)
		s.set_shader_parameter("normal_map", src.normal_texture)
		s.set_shader_parameter("bump", src.normal_scale if src.normal_enabled else 0.0)
		if _scenery:
			s.set_shader_parameter("leaves", leafy)
			if src.emission_enabled: s.set_shader_parameter("glow", 3.0 if src.resource_name == "flame" else .6)
		else: s.next_pass = _outline()
		_made[src] = s
	if src.resource_name == "flame": m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return _made[src]

static func _outline() -> ShaderMaterial:
	if _line == null:
		_line = ShaderMaterial.new()
		_line.shader = OUTLINE
		_line.render_priority = 1
	return _line

func _tell(what: String, value: Variant) -> void:
	for m in meshes: m.set_instance_shader_parameter(what, value)

# ---------------------------------------------------------------- orders
func _has(n: String) -> bool: return player != null and player.has_animation(n)

func _start(n: String, blend := .1, from := 0.0) -> Dictionary:
	if not _has(n): return {blow = 0.0, end = 0.0}
	var about: Dictionary = card.animations.get(n, {})
	state = "clip"
	time = from
	until = player.get_animation(n).length
	_play(n, blend, from)
	var blows: Array = about.get("hit", [])
	return {blow = maxf(0.0, (blows[0] if blows.size() else from) - from), end = until - from, blows = blows.map(func(t: float) -> float: return t - from)}

func _play(n: String, blend: float, from := 0.0) -> void:
	_name = n
	player.play(n, blend)
	player.seek(from, true)

func attacks() -> PackedStringArray:
	var r := PackedStringArray()
	for n in card.get("animations", {}):
		if (n as String).begins_with("attack") and _has(n): r.append(n)
	return r

func attack(which := 0) -> Dictionary:
	var a := attacks()
	return _start(a[which % a.size()]) if a.size() else {blow = 0.0, end = 0.0}

func cast() -> Dictionary: return _start("cast") if _has("cast") else attack()

func hit() -> Dictionary:
	var h: Array = card.animations.get("hit", {}).get("hit", [0.0])
	return _start("hit", .05, maxf(0.0, h[0] - .03))

func block() -> Dictionary: return _start("defend", .08)

func fall() -> Dictionary:
	var r := _start("down", .08)
	state = "fall"
	return r

func lie() -> void:
	if not _has("down"): return
	fall()
	time = until
	player.play("down", 0)
	player.seek(until, true)

func hold_pose(pose: String) -> void:
	var n: String = {downed = "down"}.get(pose, pose)
	if player == null or not _has(n): return
	var blows: Array = card.animations.get(n, {}).get("hit", [])
	var length := player.get_animation(n).length
	state = "held"
	_name = n
	player.play(n, 0)
	player.seek(length if n == "down" else 0.0 if n == "idle" else minf(blows[0] + .22, length) if n == "hit" and blows.size() else blows[0] if blows.size() else length / 2, true)
	rotation.y = heading

func rise() -> Dictionary:
	if _has("rise"): return _start("rise", .05)
	stand()
	return {blow = 0.0, end = 0.0}

func stand() -> void:
	state = "stand"
	if player: _play("walk" if walking and _has("walk") else "idle", .18, player.current_animation_position if _name == "idle" and player.current_animation == "idle" else randf() * 3.0)

func walk(on: bool) -> void:
	if walking == on: return
	walking = on
	if player and state == "stand" and _has("walk"): _play("walk" if on else "idle", .2)

func flash(strength: float) -> void: _flash = strength

func rim(colour: Color) -> void: _tell("rim", Vector3(colour.r, colour.g, colour.b))

func shade(part: float) -> void: _tell("shade", part)

func see(part: float) -> void:
	if part == seen: return
	var was := seen
	seen = part
	_tell("seen", part)
	visible = part > .01
	if (was < .995) == (part < .995): return
	for m in meshes:
		for i in m.mesh.get_surface_count():
			var s := _own[m][i] as ShaderMaterial
			if s: m.set_surface_override_material(i, _thin(s) if part < .995 else s)

func _thin(s: ShaderMaterial) -> Material:
	if not s.has_meta("thin"):
		var t: ShaderMaterial = s.duplicate()
		if s.shader in [FIGURE, SOLID, LEAVES]: t.shader = THIN if _scenery else FAINT      # the others can do both
		t.next_pass = null
		s.set_meta("thin", t)
	return s.get_meta("thin")

func update(dt: float) -> void:
	rotation.y = heading
	if _flash > 0 or dt == 0:
		_tell("flash", _flash)
		_flash = maxf(0.0, _flash - dt * 7)
		if _flash == 0: _tell("flash", 0.0)
	if player == null: return
	if state == "clip" or state == "fall":
		time += dt
		if time >= until and state == "clip": stand()
	player.advance(dt * (stride if walking and state == "stand" else 1.0))

func muzzle(what := "shoot") -> Vector3:
	var p: Dictionary = card.get("points", {}).get(what, {})
	var at := Vector3(p.at[0], p.at[1], p.at[2]) if p.has("at") else Vector3.ZERO
	if p.has("bone") and skeleton:
		return skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(p.bone)) * at
	if p.has("at"): return global_transform * at
	if skeleton and skeleton.find_bone("hand_r") >= 0: return skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("hand_r")).origin
	return super.muzzle(what)
