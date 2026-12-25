class_name Stage extends Node3D
## Light, sky, view and ground, as in the demo workshop-3d/battle-map (map.js, look.js, ground.js).

const UP := 39.3      ## degrees the view looks down: atan(18 / 22), as in the browser version
const TIMES := {      # dusk and night as in map-visualizer/lib/look.config.ts, and a morning with the sun on the other side
	morning = {key = ["#ffe9cf", 4.3, 118, 47], sky = ["#9fb4c6", "#4b4436", 1.75], own = Vector3(.40, .40, .41), room = .55, lamp = .25, back = "#10110e"},
	dusk = {key = ["#f5ca94", 5.2, 255, 38], sky = ["#8499a8", "#443e36", 2.1], own = Vector3(.44, .43, .41), room = .62, lamp = .75, back = "#0e0d0c"},
	night = {key = ["#86a0c4", 1.75, 235, 46], sky = ["#33486a", "#171614", 1.6], own = Vector3(.10, .12, .155), room = .2, lamp = 1.5, back = "#07080a"},
	# rooms, rain and under water: strengths of the browser version, moved by the same steps that dusk was moved for the demo
	room = {key = ["#e8b980", 2.1, 255, 55], sky = ["#5c6068", "#2b231a", 1.15], own = Vector3(.235, .215, .19), room = .34, lamp = 1.25, back = "#050404", corners = .42},
	rain = {key = ["#b9c0c4", 2.6, 250, 45], sky = ["#5d6f7c", "#282622", 1.5], own = Vector3(.25, .27, .285), room = .36, lamp = 1.2, back = "#0a0c0d", saturation = .98},
	sea = {key = ["#6fb3b0", 2.3, 235, 62], sky = ["#2f6a70", "#0f2a2a", 1.7], own = Vector3(.13, .235, .245), room = .3, lamp = 1.2, back = "#04100f", corners = .45},
}
static var on_map: Stage      ## the one of the fight
var camera := Camera3D.new()
var sun := DirectionalLight3D.new()
var world := WorldEnvironment.new()
var finish: Finish
var ground: MeshInstance3D
var ground_look: ShaderMaterial
var yaw := PI / 4
var yaw_to := PI / 4
var up := deg_to_rad(UP)
var zoom := 60.0      ## pixels for a metre
var zoom_to := 60.0
var target := Vector3.ZERO
var target_to := Vector3.ZERO
var aside := 0.0      ## how many pixels left of the middle of the window the middle of the view lies
var lamp_strength := .75
var clock := 0.0
var time := ""
var _trauma := 0.0
var _punch := 9.0
var _hush := 0.0
var _hush_to := 0.0
var _sky := ShaderMaterial.new()

func _init() -> void:
	_sky.shader = preload("res://shaders/two_skies.gdshader")
	var e := Environment.new()
	var sky := Sky.new()
	sky.sky_material = _sky
	sky.radiance_size = Sky.RADIANCE_SIZE_64
	e.sky = sky
	e.background_mode = Environment.BG_COLOR
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.ambient_light_energy = 1.0
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR      # finish.gd does it
	world.environment = e
	finish = Finish.new()
	world.compositor = Compositor.new()
	world.compositor.compositor_effects = [finish]
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.near = 1
	camera.far = 130
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 90
	sun.light_angular_distance = 0.0
	sun.shadow_blur = .6
	sun.shadow_bias = .015
	sun.shadow_normal_bias = .4
	add_child(world)
	add_child(camera)
	add_child(sun)
	light("dusk")

func _ready() -> void:
	camera.make_current()
	look(0)

func light(name_: String) -> void:
	time = name_
	var t: Dictionary = TIMES[name_]
	var az := deg_to_rad(t.key[2])
	var el := deg_to_rad(t.key[3])
	var d := Vector3(sin(az) * cos(el), sin(el), cos(az) * cos(el))
	sun.light_color = Color(t.key[0])
	sun.light_energy = t.key[1] / PI      # three.js counts light without the division by pi that Godot makes
	sun.basis = Basis.looking_at(-d)
	Drawing.sun_yaw = az
	RenderingServer.global_shader_parameter_set("sun_dir", d)
	RenderingServer.global_shader_parameter_set("own_light", t.own)
	var part: float = t.sky[2] / PI
	var a := Color(t.sky[0]).srgb_to_linear() * part
	var b := Color(t.sky[1]).srgb_to_linear() * part
	RenderingServer.global_shader_parameter_set("sky_light", Vector3(a.r, a.g, a.b))
	RenderingServer.global_shader_parameter_set("ground_light", Vector3(b.r, b.g, b.b))
	RenderingServer.global_shader_parameter_set("room_light", t.room)
	_sky.set_shader_parameter("room", t.room)
	world.environment.background_color = Color(t.back)
	lamp_strength = t.lamp
	finish.corners = t.get("corners", .3)
	finish.saturation = t.get("saturation", 1.12)

## A quarter turn, as with Q and E.
func turn(n: int) -> void: yaw_to = roundf((yaw_to - PI / 4) / (PI / 2) + n) * PI / 2 + PI / 4

func height() -> float: return float(get_viewport().get_visible_rect().size.y) if is_inside_tree() else 1080.0

## Moves the view towards where it should be.
func look(dt: float) -> void:
	clock += dt
	RenderingServer.global_shader_parameter_set("wind_time", clock)
	yaw = yaw_to if absf(yaw_to - yaw) < .001 or dt == 0 or Settings.calm else yaw + (yaw_to - yaw) * (1 - exp(-dt * 9))
	target = target_to if dt == 0 else target.lerp(target_to, 1 - exp(-dt * 6))
	zoom = zoom_to if dt == 0 else zoom * pow(zoom_to / zoom, 1 - exp(-dt * 12))
	camera.position = target + Vector3(sin(yaw) * cos(up), sin(up), cos(yaw) * cos(up)) * 50
	camera.look_at_from_position(camera.position, target)
	camera.size = height() / zoom / (1 + .06 * (clampf(_punch / .12, 0, 1) if _punch < .12 else clampf((.52 - _punch) / .4, 0, 1)))
	camera.h_offset = aside / zoom
	_punch += dt
	if _trauma > 0:      # a blow shakes the view by a few pixels, without turning it
		var by := Vector2(sin(clock * 61) + sin(clock * 37 + 1), sin(clock * 53 + 2) + sin(clock * 41)) * .5 * _trauma * _trauma * 6 / zoom
		camera.position += camera.global_basis.x * by.x + camera.global_basis.y * by.y
		_trauma = maxf(0, _trauma - dt * 1.5)
	_hush = _hush_to if dt == 0 else move_toward(_hush, _hush_to, dt * 2)
	RenderingServer.global_shader_parameter_set("hush", _hush)
	Drawing.view_yaw = yaw
	Drawing.view_up = up
	RenderingServer.global_shader_parameter_set("view_yaw", yaw)

func shake(much: float) -> void: if not Settings.calm: _trauma = minf(1, _trauma + much)
func punch() -> void: if not Settings.calm: _punch = 0.0
## Brings a place into view: glides there, or with less movement is there at once.
func show_place(at: Vector3) -> void:
	target_to = at
	if Settings.calm: target = at
## Ground and scenery step back, because somebody has to decide.
func hush(part: float) -> void: _hush_to = part

## Mouse and keys that move the view: wheel, drag with the right or middle button, Q and E.  True if the event was one of them.
func steer(e: InputEvent) -> bool:
	if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		zoom_to = clampf(zoom_to * (1.12 if e.button_index == MOUSE_BUTTON_WHEEL_UP else 1 / 1.12), 14, 420)
		return true
	if e is InputEventMouseMotion and e.button_mask & (MOUSE_BUTTON_MASK_RIGHT | MOUSE_BUTTON_MASK_MIDDLE):
		target_to += (Vector3(cos(yaw), 0, -sin(yaw)) * -e.relative.x + Vector3(sin(yaw), 0, cos(yaw)) * -e.relative.y / sin(up)) / zoom
		target = target_to
		return true
	if e is InputEventKey and e.pressed and not e.echo and e.keycode in [KEY_Q, KEY_E]:
		turn(-1 if e.keycode == KEY_Q else 1)
		return true
	return false

## Where a point of the screen meets the ground (or a plane above it).
func under(at: Vector2, y := 0.0) -> Vector3:
	var from := camera.project_ray_origin(at)
	var way := camera.project_ray_normal(at)
	return from + way * ((y - from.y) / way.y)

# ---------------------------------------------------------------- ground
static var _layers := {}
static func _array(file: String) -> Texture2DArray:
	if not _layers.has(file):
		var im: Image = (load("res://art/ground/%s.png" % file) as Texture2D).get_image()
		if im.is_compressed(): im.decompress()
		im.convert(Image.FORMAT_RGBA8)
		im.clear_mipmaps()
		im.resize(768, 512)
		var out: Array[Image] = []
		for i in 6:      # the atlas has two rows of three, the first three below
			var p := im.get_region(Rect2i(i % 3 * 256, (1 - i / 3) * 256, 256, 256))
			p.generate_mipmaps()
			out.append(p)
		var t := Texture2DArray.new()
		t.create_from_images(out)
		_layers[file] = t
	return _layers[file]

## paint: Callable(x, z) -> [path, stone, moss, wet], each 0 to 1, at a place in metres.  w, h: size of the map in tiles.
func lay_ground(w: int, h: int, paint: Callable, tufts := 2600, seed_ := 5) -> void:
	var size := maxf(w, h) * Kinds.TILE + 56
	var n := 320
	var data := PackedByteArray()
	data.resize(n * n * 4)
	for j in n:
		for i in n:
			var p: Array = paint.call((i + .5) / n * size - size / 2, (j + .5) / n * size - size / 2)
			for k in 4: data[4 * (j * n + i) + k] = int(255 * clampf(p[k], 0, 1))
	ground_from(Vector2(size, size), Vector2(w, h) * Kinds.TILE / 2, Image.create_from_data(n, n, false, Image.FORMAT_RGBA8, data), Image.create(1, 1, false, Image.FORMAT_R8))
	see_all(w, h)
	if tufts: ground.add_child(_tufts(tufts, w, h, paint, seed_))

## mask: mud, stone, moss, wet; more: trodden earth.  Both cover size metres around the middle.
func ground_from(size: Vector2, half_map: Vector2, mask: Image, more: Image) -> void:
	if ground: ground.queue_free()
	ground_look = ShaderMaterial.new()
	ground_look.shader = preload("res://shaders/ground.gdshader")
	for k: Array in [["albedo_layers", "albedo"], ["normal_layers", "normal"], ["rough_layers", "rough_height"]]: ground_look.set_shader_parameter(k[0], _array(k[1]))
	ground_look.set_shader_parameter("mask", ImageTexture.create_from_image(mask))
	ground_look.set_shader_parameter("more", ImageTexture.create_from_image(more))
	ground_look.set_shader_parameter("size", size)
	ground_look.set_shader_parameter("half_map", half_map)
	var plane := PlaneMesh.new()
	plane.size = size
	ground = MeshInstance3D.new()
	ground.mesh = plane
	ground.material_override = ground_look
	ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ground)

static var _sight: ImageTexture
## What is in sight, for all shaders: one point for each tile, red 1 = seen now, .5 = seen once, 0 = never, green = water.
static func sight(im: Image, fog: bool, water := 0.0) -> void:
	var half := Vector2(im.get_size()) * Kinds.TILE / 2
	if _sight and Vector2i(_sight.get_size()) == im.get_size() and _sight.get_format() == im.get_format(): _sight.update(im)
	else:
		_sight = ImageTexture.create_from_image(im)
		RenderingServer.global_shader_parameter_set("sight_map", _sight)
	RenderingServer.global_shader_parameter_set("sight_box", Vector4(half.x, half.y, 1.0 if fog else 0.0, water))
static func see_all(w: int, h: int) -> void:
	var im := Image.create(w, h, false, Image.FORMAT_RG8)
	im.fill(Color(1, 0, 0))
	sight(im, false)

func _tufts(count: int, w: int, h: int, paint: Callable, seed_: int) -> MultiMeshInstance3D:
	var r := RandomNumberGenerator.new()
	r.seed = seed_
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 2:
		var a := k * PI / 2 + .4
		var p := Vector3(cos(a) / 2, 0, sin(a) / 2)
		var corners := [[-p, Vector2(0, 1)], [p, Vector2(1, 1)], [p + Vector3.UP, Vector2(1, 0)], [-p + Vector3.UP, Vector2(0, 0)]]
		for i: int in [0, 1, 2, 0, 2, 3]:
			st.set_uv(corners[i][1])
			st.add_vertex(corners[i][0])
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = st.commit()
	mm.instance_count = count
	var n := 0
	for _try in count * 40:
		if n >= count: break
		var x := (r.randf() - .5) * (w * Kinds.TILE + 14)
		var z := (r.randf() - .5) * (h * Kinds.TILE + 14)
		var p: Array = paint.call(x, z)
		var free := maxf(0, 1 - 1.25 * p[0] - 1.1 * p[1] - p[3]) * (.3 + .7 * patchy(x * .9, z * .9))
		if r.randf() > free: continue
		var q := .24 + r.randf() * .22
		mm.set_instance_transform(n, Transform3D(Basis(Vector3.UP, r.randf() * TAU) * Basis.from_scale(Vector3(q, (.17 + r.randf() * .2) * (.6 + .4 * free), q)), Vector3(x, -.01, z)))
		var l := (.62 + r.randf() * .5) * (1 - minf(.8, maxf(maxf(absf(x) - w * Kinds.TILE / 2, absf(z) - h * Kinds.TILE / 2), 0) / 9))
		mm.set_instance_color(n, Color(l, l * (.95 + r.randf() * .12), l * .92))
		n += 1
	mm.visible_instance_count = n
	var o := MultiMeshInstance3D.new()
	o.multimesh = mm
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/tuft.gdshader")
	m.set_shader_parameter("blades", load("res://art/ground/blades.png"))
	o.material_override = m
	return o

static func patchy(x: float, z: float) -> float: return .5 + .5 * sin(x * 1.7 + z * .6) * cos(z * 1.3 - x * .4)

## The clearing of the demo: a path, a paved place, moss and a few puddles.
static func clearing(x: float, z: float) -> Array:
	var c := -1.2 + 2.6 * sin(z * .19 + .5)
	var d := absf(x - c) / (1.75 + .5 * sin(z * .7))
	var way := 1 - smoothstep(.55, 1.25, d)
	var stone := (1 - smoothstep(3.1, 4.6, Vector2(x - 4.6, (z + 5.2) * 1.05).length())) * (1.0 if patchy(x * 1.3, z * 1.3) > .12 else .35)
	var moss := smoothstep(.62, .9, patchy(x * .45 + 3, z * .45)) + (1 - smoothstep(1.6, 3.4, Vector2(x + 7.4, z - 2.6).length()))
	return [way * (1 - stone), stone, moss * (1 - way) * (1 - stone), way * (1 - stone) * smoothstep(.78, .97, patchy(x * .8 + 1, z * .55 + 2))]

# ---------------------------------------------------------------- marks on the ground
static var _soft: GradientTexture2D
## The soft dark patch below everything that stands.
static func contact(radius: float, strength := .6) -> MeshInstance3D:
	if _soft == null:
		var g := Gradient.new()
		g.offsets = [0.0, .45, 1.0]
		g.colors = [Color8(10, 8, 6, 242), Color8(10, 8, 6, 128), Color8(10, 8, 6, 0)]
		_soft = GradientTexture2D.new()
		_soft.gradient = g
		_soft.fill = GradientTexture2D.FILL_RADIAL
		_soft.fill_from = Vector2(.5, .5)
		_soft.fill_to = Vector2(1, .5)
		_soft.width = 128
		_soft.height = 128
	var m := flat(_soft, Color(1, 1, 1, strength), radius * 2)
	m.position.y = .012
	return m

## A picture lying on the ground.
static func flat(map: Texture2D, colour: Color, size: float, order := 0) -> MeshInstance3D:
	var p := PlaneMesh.new()
	p.size = Vector2(size, size)
	var s := StandardMaterial3D.new()
	s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	s.albedo_texture = map
	s.albedo_color = colour
	s.render_priority = order - 5
	var m := MeshInstance3D.new()
	m.mesh = p
	m.material_override = s
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m
