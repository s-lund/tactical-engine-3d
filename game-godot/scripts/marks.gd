class_name Marks extends Node3D
## Paints the lists of the server on the ground: tiles one can reach, strike, aim at or place a hero on, tiles out of sight, the way to the tile under the mouse, rings.
const COLOURS := {walk_colour = "#A9C2CC", foe_colour = "#B8492F", place_colour = "#C9A24A", friend_colour = "#8DB07A", cover_colour = "#66625A"}      # map-visualizer/lib/look.config.ts
const GOLD := Color("#C9A24A")
const RED := Color("#B8492F")

var w := 0
var h := 0
var land: Land
var sheet := MeshInstance3D.new()
var look := ShaderMaterial.new()
var goal := Vector3.INF      ## end of the way shown now, for the note with its cost
var _ribbon := MeshInstance3D.new()
var _dots := MeshInstance3D.new()
var _high := MeshInstance3D.new()      ## tiles of a spell at their real heights

func _init(land_: Land) -> void:
	land = land_
	land.reshaped.connect(_shape)
	look.shader = preload("res://shaders/marks.gdshader")
	look.render_priority = -4
	for k: String in COLOURS: look.set_shader_parameter(k, Color(COLOURS[k]))
	sheet.material_override = look
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sheet)
	for m: MeshInstance3D in [_ribbon, _dots, _high]:
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(m)
	_ribbon.material_override = _paint(Color("#A9C2CC"), .78, -3)
	_dots.material_override = _paint(Color("#D9CDB1"), .9, -2)
	_high.material_override = _paint(Color.WHITE, 1.0, -2)
	(_high.material_override as StandardMaterial3D).vertex_color_use_as_albedo = true

static func _paint(c: Color, strength: float, order: int) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = Color(c, strength)
	m.render_priority = order
	return m

## One sheet over the ground, that follows its heights.
func _shape() -> void:
	w = land.w
	h = land.h
	var all := []
	for y in h: for x in w: if not land.pit.has(Vector2i(x, y)): all.append(Vector2i(x, y))
	sheet.mesh = land.tops(all, func(t: Vector2i) -> float: return land.top_of(t) + .02)
	look.set_shader_parameter("count", Vector2(w, h))
	look.set_shader_parameter("grid", .10 if land.heights.is_empty() else .0)

## s: state of the game.  quiet: somebody is acting, so only what can be seen is painted.  height: the one chosen for flying; then the tiles that can be reached there.
func show_state(s: Dictionary, quiet: bool, height: Variant = null) -> void:
	_see(s)
	var im := Image.create(w, h, false, Image.FORMAT_RGBA8)
	im.fill(Color8(0, 0, 0, 0))
	var put := func(list: Variant, channel: int, k: int) -> void:
		for t: Dictionary in list if list is Array else []:
			if t.x < 0 or t.y < 0 or t.x >= w or t.y >= h: continue
			var c := im.get_pixel(int(t.x), int(t.y))
			c[channel] = k / 255.0
			im.set_pixel(int(t.x), int(t.y), c)
	put.call(s.get("cover_tiles"), 3, 1)
	var points: Array = []
	if not quiet and s.deployment_pending: put.call(s.deployment_targets if s.deployment_targets else s.deployment_tiles, 0, 2)
	elif not quiet:
		if not s.get("armed_action_id"): put.call(s.reachable_tiles if height == null or not Clicks.list(s, "flight_moves") else s.flight_moves.filter(func(m: Dictionary) -> bool: return m.height_feet == height), 0, 1)      # while one aims, only the aim counts
		if s.get("ability_points"): points = s.ability_points
		else: put.call(s.get("ability_tiles"), 1, 1)
		put.call(s.get("strike_tiles"), 2, 1)
		put.call(s.get("area_aim_tiles"), 2, 1)
		put.call(s.get("chosen_tiles"), 0, 2)
		var ids := {}
		for a: Dictionary in s.attackable_unit_ids: ids[a.unit_id] = true
		for u: Dictionary in s.units:
			if ids.has(u.id): put.call(Battle.tiles_of(u), 2, 3 if u.controller == "player" else 2)
	look.set_shader_parameter("tiles", ImageTexture.create_from_image(im))
	var how := Clicks.option(s, s.get("armed_action_id"))
	var kind := Look.kind_of_damage(how.get("damage_type"), s.get("armed_action_id"))
	look.set_shader_parameter("spell_colour", Color(Look.DAMAGE[kind]) if kind and kind != "reed" else Color("#A58BC9"))
	_show_points(points)

func _show_points(points: Array) -> void:
	_high.visible = not points.is_empty()
	if points.is_empty(): return
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for p: Dictionary in points:
		var c := land.place(p.x, p.y, p.get("height_feet", 0) * Land.FOOT + .05)
		_quad(st, c, Vector2.ONE * Kinds.TILE * .48, Color(Look.DAMAGE.force, .14))
		for i in 4:
			var o := Vector2.RIGHT.rotated(i * PI / 2)
			_quad(st, c + Vector3(o.x, .003, o.y) * Kinds.TILE * .455, Vector2(.025 if absf(o.x) > .5 else .48, .025 if absf(o.y) > .5 else .48) * Kinds.TILE, Color(Look.DAMAGE.force, .75))
	_high.mesh = st.commit()

static func _quad(st: SurfaceTool, c: Vector3, half: Vector2, colour: Color) -> void:
	st.set_color(colour)
	for o: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, 1), Vector2(-1, 1)]: st.add_vertex(c + Vector3(o.x * half.x, 0, o.y * half.y))

var _want := PackedByteArray()
var _have := PackedByteArray()
var _fog := false
## What is seen now and what was seen once.  Changes softly, or the dark would jump with every step.
func _see(s: Dictionary) -> void:
	_fog = s.get("visible_tiles") is Array      # no list: no fog, everything is seen
	_want = PackedByteArray()
	_want.resize(w * h * 2)
	for i in w * h:
		_want[2 * i] = 0 if _fog else 255
		_want[2 * i + 1] = 255 if land.water.has(Vector2i(i % w, i / w)) else 0
	if _fog:
		for t: Dictionary in s.discovered_tiles if s.get("discovered_tiles") is Array else []: _want[2 * (int(t.y) * w + int(t.x))] = 128
		for t: Dictionary in s.visible_tiles: _want[2 * (int(t.y) * w + int(t.x))] = 255
		if s.get("world") is Dictionary and s.world.get("dark_without_light", false):      # a place without light of its own: what a torch reaches, its edge, and what only eyes for the dark see
			var bright := Land.set_of(s.get("bright_light_tiles"))
			var dim := Land.set_of(s.get("dim_light_tiles"))
			for t: Dictionary in s.visible_tiles:
				var p := Vector2i(int(t.x), int(t.y))
				if not bright.has(p): _want[2 * (p.y * w + p.x)] = 208 if dim.has(p) else 182
	if _have.size() != _want.size():
		_have = _want.duplicate()
		_show_sight()
func sees(t: Vector2i) -> bool: return not _fog or (t.x >= 0 and t.y >= 0 and t.x < w and t.y < h and _want.size() > 0 and _want[2 * (t.y * w + t.x)] > 140)
func _show_sight() -> void: Stage.sight(Image.create_from_data(w, h, false, Image.FORMAT_RG8, _have), _fog, land.level)
func forget() -> void: _have.clear()
func step(dt: float) -> void:
	if _have.is_empty() or _have == _want: return
	var n := maxi(1, roundi(dt * 700))
	for i in _have.size(): _have[i] = move_toward(_have[i], _want[i], n)
	_show_sight()

func point(tile: Vector2i, span := Vector2i.ONE, colour := Color("#E6D9B4")) -> void:
	look.set_shader_parameter("pointer", Vector2(tile))
	look.set_shader_parameter("pointer_size", Vector2(span))
	look.set_shader_parameter("pointer_colour", colour)

## Where the keyboard is: a light frame over a dark one, with a second one inside if it is on somebody.  at: from Keys.seen, or {}.
func focus(at: Dictionary) -> void:
	look.set_shader_parameter("focus", Vector2(at.tile) if at else Vector2(-9, -9))
	look.set_shader_parameter("focus_size", Vector2(at.span) if at else Vector2.ONE)
	look.set_shader_parameter("focus_unit", at.get("unit", false))

## The way the server would take: a ribbon with dots, and a ring where it ends.
func way(path: Array) -> void:
	_ribbon.visible = path.size() > 1
	_dots.visible = path.size() > 1
	goal = Vector3.INF
	if path.size() < 2: return
	var line := SurfaceTool.new()
	line.begin(Mesh.PRIMITIVE_TRIANGLES)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var up := Vector3(0, .04, 0)
	for i in range(1, path.size()):
		var a := place(path[i - 1].x, path[i - 1].y) + up
		var b := place(path[i].x, path[i].y) + up
		var flat := Vector3(b.x - a.x, 0, b.z - a.z).normalized() * .045
		var side := Vector3(-flat.z, 0, flat.x)
		var half := (a + b) / 2
		if absf(a.y - b.y) > .01:      # up the front of a step, not through it
			var e := Vector3(half.x, a.y, half.z)
			var g := Vector3(half.x, b.y, half.z)
			_strip(line, a, e, side)
			_strip(line, e - flat * .3, g - flat * .3, side)
			_strip(line, g, b, side)
		else: _strip(line, a - flat * .5, b + flat * .5, side)
		_disc(st, Vector3(half.x, maxf(a.y, b.y), half.z) + Vector3(0, .004, 0), 0, .08)
		if i < path.size() - 1: _disc(st, b + Vector3(0, .004, 0), 0, .08)
	goal = place(path[-1].x, path[-1].y)
	_disc(st, goal + up, .21, .31)
	_ribbon.mesh = line.commit()
	_dots.mesh = st.commit()

static func _strip(st: SurfaceTool, a: Vector3, b: Vector3, side: Vector3) -> void:
	for p: Vector3 in [a - side, a + side, b + side, a - side, b + side, b - side]: st.add_vertex(p)
static func _disc(st: SurfaceTool, c: Vector3, inner: float, outer: float) -> void:
	for i in 20:
		var a := Vector3(cos(i * TAU / 20), 0, sin(i * TAU / 20))
		var b := Vector3(cos((i + 1) * TAU / 20), 0, sin((i + 1) * TAU / 20))
		for p: Vector3 in [a * inner, a * outer, b * outer, a * inner, b * outer, b * inner]: st.add_vertex(c + p)

func place(x: float, y: float) -> Vector3: return land.on(x, y)

## A ring below a figure.  sides: 0 round, 4 or 6 corners.
static func ring(radius: float, colour := GOLD, sides := 0) -> MeshInstance3D:
	var p := PlaneMesh.new()
	p.size = Vector2(radius, radius) * 2
	var m := MeshInstance3D.new()
	m.mesh = p
	m.material_override = _ring()
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.position.y = .03
	m.set_instance_shader_parameter("colour", colour)
	m.set_instance_shader_parameter("sides", sides)
	return m
static var _ring_look: ShaderMaterial
static func _ring() -> ShaderMaterial:
	if _ring_look == null:
		_ring_look = ShaderMaterial.new()
		_ring_look.shader = preload("res://shaders/ring.gdshader")
		_ring_look.render_priority = -3
	return _ring_look
