class_name Marks extends Node3D
## Paints the lists of the server on the ground: tiles one can reach, strike, aim at or place a hero on, tiles out of sight, the way to the tile under the mouse, rings.
enum {NONE, WALK, FOE, PLACE, SPELL}
const COLOURS := ["#000000", "#A9C2CC", "#B8492F", "#C9A24A", "#9A86C8"]      # movement, threat and selection of map-visualizer/lib/look.config.ts
const GOLD := Color("#C9A24A")
const RED := Color("#B8492F")

var w := 0
var h := 0
var tiles: Image
var sheet := MeshInstance3D.new()
var look := ShaderMaterial.new()
var dots := MultiMeshInstance3D.new()

func _init() -> void:
	look.shader = preload("res://shaders/marks.gdshader")
	look.render_priority = -4
	look.set_shader_parameter("colours", PackedColorArray(COLOURS.map(func(c: String) -> Color: return Color(c))))
	look.set_shader_parameter("fills", PackedFloat32Array([0, .085, .26, .10, .14]))
	sheet.material_override = look
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sheet.position.y = .02
	add_child(sheet)
	var disc := CylinderMesh.new()
	disc.top_radius = .075
	disc.bottom_radius = .075
	disc.height = .004
	disc.radial_segments = 16
	disc.rings = 0
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color("#DCEBF0")
	disc.material = m
	dots.multimesh = MultiMesh.new()
	dots.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	dots.multimesh.mesh = disc
	dots.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(dots)

func size(w_: int, h_: int) -> void:
	w = w_
	h = h_
	var p := PlaneMesh.new()
	p.size = Vector2(w, h) * Kinds.TILE
	sheet.mesh = p
	look.set_shader_parameter("count", Vector2(w, h))

func _picture(fill: Callable) -> ImageTexture:
	var im := Image.create(w, h, false, Image.FORMAT_R8)
	fill.call(im)
	return ImageTexture.create_from_image(im)

## s: state of the game.  quiet: somebody is acting, so only what can be seen is painted.
func show_state(s: Dictionary, quiet: bool) -> void:
	look.set_shader_parameter("sight", _picture(func(im: Image) -> void:
		if not s.get("visible_tiles") is Array:      # no list: no fog, everything is seen
			im.fill(Color(1, 0, 0))
			return
		if s.get("discovered_tiles") is Array: for t: Dictionary in s.discovered_tiles: im.set_pixel(t.x, t.y, Color(.5, 0, 0))
		for t: Dictionary in s.visible_tiles: im.set_pixel(t.x, t.y, Color(1, 0, 0))))
	look.set_shader_parameter("tiles", _picture(func(im: Image) -> void:
		if quiet: return
		var put := func(list: Variant, k: int) -> void:
			for t: Dictionary in list if list is Array else []:
				if t.x >= 0 and t.y >= 0 and t.x < w and t.y < h: im.set_pixel(int(t.x), int(t.y), Color8(k, 0, 0))
		if s.deployment_pending:
			put.call(s.deployment_targets if s.deployment_targets else s.deployment_tiles, PLACE)
			return
		put.call(s.reachable_tiles, WALK)
		put.call(s.get("ability_tiles", []), SPELL)
		put.call(s.get("area_aim_tiles", []), SPELL)
		var ids := {}
		for a: Dictionary in s.attackable_unit_ids: ids[a.unit_id] = true
		for u: Dictionary in s.units:
			if ids.has(u.id): put.call(Battle.tiles_of(u), FOE)))

func point(tile: Vector2i, span := Vector2i.ONE, colour := Color("#E6D9B4")) -> void:
	look.set_shader_parameter("pointer", Vector2(tile))
	look.set_shader_parameter("pointer_size", Vector2(span))
	look.set_shader_parameter("pointer_colour", colour)

## The way the server would take, as dots.
func way(path: Array) -> void:
	var at := PackedVector3Array()
	for i in range(1, path.size()):
		var a := place(path[i - 1].x, path[i - 1].y)
		var b := place(path[i].x, path[i].y)
		at.append((a + b) / 2)
		if i < path.size() - 1: at.append(b)
	var m := dots.multimesh
	m.instance_count = at.size()
	for i in at.size(): m.set_instance_transform(i, Transform3D(Basis(), at[i] + Vector3(0, .035, 0)))

func place(x: float, y: float) -> Vector3: return Vector3((x - (w - 1) / 2.0) * Kinds.TILE, 0, (y - (h - 1) / 2.0) * Kinds.TILE)

static func ring(radius: float) -> MeshInstance3D:
	var p := PlaneMesh.new()
	p.size = Vector2(radius, radius) * 2
	var m := MeshInstance3D.new()
	m.mesh = p
	m.material_override = _ring()
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.position.y = .03
	return m
static var _ring_look: ShaderMaterial
static func _ring() -> ShaderMaterial:
	if _ring_look == null:
		_ring_look = ShaderMaterial.new()
		_ring_look.shader = preload("res://shaders/ring.gdshader")
		_ring_look.render_priority = -3
	return _ring_look
