class_name Drawing extends Actor
## A drawing of the game standing on the map: an upright plane that turns with the view and shows one of eight views.
## It has a real place in depth, so 3D figures pass in front of it and behind it, and it throws a real shadow: a second, unseen plane faces the sun and carries the view the sun has of the creature.
## Ported from workshop-3d/battle-map/drawing.js; movements within a pose as in the browser version's combatChoreography.ts.

const SOLID := preload("res://shaders/drawing.gdshader")
const THIN := preload("res://shaders/drawing_thin.gdshader")
const SHADOW := preload("res://shaders/drawing_shadow.gdshader")
static var view_yaw := PI / 4      ## where the map looks from, kept by Stage
static var view_up := deg_to_rad(39.3)
static var sun_yaw := 0.0
static var _made := {}
static var _quad: QuadMesh

var card: Dictionary
var pose := ""
var px: float
var face := MeshInstance3D.new()
var back := MeshInstance3D.new()
var _off := {along = 0.0, up = 0.0, sy = 1.0, tip = 0.0}
var _side := 1.0
var _clock := randf() * 9
var _flash := 0.0
var _thin := false

func _init(kind_: String, card_: Dictionary) -> void:
	kind = kind_
	card = card_
	px = card.px
	if _quad == null: _quad = QuadMesh.new()
	for m: MeshInstance3D in [face, back]:
		m.mesh = _quad
		m.extra_cull_margin = 2.0
		add_child(m)
	face.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	back.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	face.set_instance_shader_parameter("phase", randf() * 40)
	var e: Dictionary = card.poses.idle
	tall = (e.h - card.foot) * px
	wide = e.w * px
	show_pose("idle")

func has_pose(p: String) -> bool: return card.poses.has(p)

func _materials(p: String) -> Array:
	var key := kind + "/" + p
	if not _made.has(key):
		var sheet: Texture2D = load("res://sprites/%s/%s.webp" % [kind, p])
		var r := []
		for s: Shader in [SOLID, THIN, SHADOW]:
			var m := ShaderMaterial.new()
			m.shader = s
			m.set_shader_parameter("sheet", sheet)
			if s != SHADOW:
				m.set_shader_parameter("nearer", card.shade)
				m.set_shader_parameter("sway", card.sway)
				m.set_shader_parameter("wide", .32 * tall)
				m.set_shader_parameter("scenery", Kinds.is_scenery(kind))
			r.append(m)
		_made[key] = r
	return _made[key]

func show_pose(p: String) -> void:
	if not has_pose(p): p = "idle"
	if p == pose: return
	pose = p
	var m := _materials(p)
	face.material_override = m[1 if _thin else 0]
	back.material_override = m[2]

func _cell(az: float) -> float:      # S SW W NW N NE E SE, as seen from there
	return float(posmod(roundi(-(heading - az) / (PI / 4)), 8))

# ---------------------------------------------------------------- the same orders a 3D figure understands
func _start(s: String, end: float, blow := 0.0) -> Dictionary:
	state = s
	time = 0.0
	until = end
	return {blow = blow, end = end, blows = [blow]}
func attack(_which := 0) -> Dictionary: return _start("attack", .75, .24)
func hit() -> Dictionary: return _start("hit", .55)
func block() -> Dictionary: return _start("defend", .6, .1)
func fall() -> Dictionary:      # falls to the side its back is on, as seen now
	_side = 1.0 if sin(heading - view_yaw) >= 0 else -1.0
	return _start("fall", .62)
func lie() -> void:
	fall()
	time = 9.0
func hold_pose(p: String) -> void:
	state = "held"
	_off = {along = 0.0, up = 0.0, sy = 1.0, tip = 0.0}
	show_pose(p)
	place()
func rise() -> Dictionary:
	stand()
	return {blow = 0.0, end = 0.0}
func stand() -> void:
	state = "stand"
	back.visible = true
	show_pose("idle")
func flash(strength: float) -> void: _flash = strength
func rim(colour: Color) -> void: face.set_instance_shader_parameter("rim", Vector3(colour.r, colour.g, colour.b))
func see(part: float) -> void:
	if part == seen: return
	seen = part
	face.set_instance_shader_parameter("seen", part)
	_thin = part < .995
	face.visible = part > .01
	face.material_override = _materials(pose)[1 if _thin else 0]
func shade(part: float) -> void: face.set_instance_shader_parameter("shade", part)
func muzzle(_what := "shoot") -> Vector3: return global_position + Vector3(0, tall * .8, 0)

static func _ease(t: float) -> float: return 1 - pow(1 - clampf(t, 0, 1), 3)

func update(dt: float) -> void:
	_clock += dt
	if _flash > 0 or dt == 0:
		face.set_instance_shader_parameter("flash", _flash)
		_flash = maxf(0.0, _flash - dt * 7)
		if _flash == 0: face.set_instance_shader_parameter("flash", 0.0)
	_off = {along = 0.0, up = 0.0, sy = 1.0, tip = 0.0}
	if state != "stand":
		time += dt
		var ms := time * 1000
		match state:
			"attack":
				show_pose("attack" if ms > 90 and ms <= 640 else "idle")
				_off.along = -.1 * _ease(ms / 90) if ms < 90 else lerpf(-.1, .34, _ease((ms - 90) / 110)) if ms < 200 else .34 if ms < 430 else .34 * (1 - _ease((ms - 430) / 260))
			"hit":
				show_pose("hit")
				_off.along = -.2 * _ease(ms / 60) if ms < 60 else -.2 * (1 - _ease((ms - 60) / 380))
			"defend":
				show_pose("defend")
				_off.along = -.06 * sin(minf(1, ms / 350) * PI)
			"fall":
				if has_pose("downed"): show_pose("hit" if ms < 170 else "downed")
				else:      # no drawing of lying down: the struck one topples over
					var f := pow(minf(1, ms / 620), 2)
					show_pose("hit")
					_off.tip = f
					back.visible = f < .5
		if state != "fall" and time >= until: stand()
	elif walking: _off.up = .07 * absf(sin(_clock * 7))
	elif card.sway == 0 and has_pose("attack"): _off.sy = 1 + .011 * sin(_clock * 1.96)
	place()

func place() -> void:
	var az := view_yaw - global_rotation.y if is_inside_tree() else view_yaw
	var e: Dictionary = card.poses[pose]
	var w: float = e.w * px
	var h: float = e.h * px
	var f: float = card.foot * px
	var s := sin(heading)
	var c := cos(heading)
	var sy: float = _off.sy * (1 + card.round * tan(view_up))      # seen from above an upright plane shrinks more than a body does; this gives back the difference
	var at := Vector3(sin(az) * card.front + s * _off.along, _off.up, cos(az) * card.front + c * _off.along)
	var turn := Basis(Vector3.UP, az)
	var size := Vector3(w, h * sy, 1)
	if _off.tip > 0:
		turn = turn * Basis(Vector3.BACK, 1.5 * _off.tip * _side)
		at += Vector3(cos(az), 0, -sin(az)) * .42 * tall * _off.tip * _side + Vector3(0, .2 * tall * _off.tip, 0)
		size.x *= 1 - .18 * _off.tip
	face.transform = Transform3D(turn * Basis.from_scale(size), at + turn * Vector3(0, (h / 2 - f) * sy, 0))
	back.transform = Transform3D(Basis(Vector3.UP, sun_yaw) * Basis.from_scale(Vector3(w, h * _off.sy, 1)), Vector3(s * _off.along, _off.up + (h / 2 - f) * _off.sy, c * _off.along))
	face.set_instance_shader_parameter("cell", _cell(az))
	back.set_instance_shader_parameter("cell", _cell(sun_yaw))
