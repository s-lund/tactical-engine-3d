class_name Areas extends Node3D
## Spells that last on the map: fog, webs, walls, circles, balls of light (PersistentAreas.tsx).  Every one lies on exactly the tiles of the server and is built anew only when the server changes it.
enum {GLOW, RINGS, WEB, GREASE, FROST, CIRCLE, EARTH, WIND, GREEN, BURNT}
const HOW := {      # colour, pattern on the ground, what stands on it
	fog_cloud = ["#C9D3D6", GLOW, "cloud"], darkness = ["#6B4C99", GLOW, "cloud"], stinking_cloud = ["#A9B24A", GLOW, "cloud"], cloudkill = ["#8FBF3A", GLOW, "cloud"], sleet_storm = ["#A3C6D3", FROST, "storm"], ice_storm = ["#A3C6D3", FROST, "storm"],
	spirit_guardians = ["#F0D27A", RINGS, "guardians"], aura_of_life = ["#4ADE80", RINGS, "life"], silence = ["#A58BC9", RINGS, ""], magic_circle = ["#7FB2F5", CIRCLE, "curtain"], globe_of_invulnerability = ["#8F98F8", CIRCLE, "dome"], antilife_shell = ["#C58BE0", RINGS, "dome"],
	web = ["#C9D0D4", WEB, "strands"], grease = ["#5A4028", GREASE, ""], spike_growth = ["#3A2A14", EARTH, "spikes"], plant_growth = ["#33502A", GREEN, "bushes"], speak_with_plants_terrain = ["#3F6B2C", GREEN, "bushes"], entangle = ["#46632E", GREEN, "vines"],
	wall_of_fire = ["#F97316", BURNT, "fire"], wall_of_ice = ["#BFE6F5", FROST, "ice"], wall_of_stone = ["#9CA3AF", EARTH, "stone"], wall_of_force = ["#8FE4F7", GLOW, "force"], wall_of_thorns = ["#26351C", GREEN, "thorns"], wind_wall = ["#BAE6FD", WIND, "wind"], blade_barrier = ["#E2E8F0", GLOW, "blades"],
	gust_of_wind = ["#A9BCCB", WIND, ""], flaming_sphere = ["#FF9A4C", GLOW, "fireball"], moonbeam = ["#A9CFE0", GLOW, "moon"], guardian_of_faith = ["#FEE48A", CIRCLE, "guardian"], arcane_eye = ["#60A5FA", GLOW, "eye"], daylight = ["#F6E3A1", GLOW, "day"], dancing_lights = ["#F6D98A", GLOW, "lights"],
	black_tentacles = ["#1C1030", EARTH, "tentacles"], insect_plague = ["#3A2A12", EARTH, "insects"], conjure_animals = ["#4ADE80", CIRCLE, "pack"], minor_illusion = ["#B79BE8", GLOW, "image"], silent_image = ["#B9A8E0", GLOW, "image"], major_image = ["#C084FC", GLOW, "image"],
	natures_sanctuary = ["#4ADE80", RINGS, "life"], forcecage = ["#67E8F9", CIRCLE, "force"],
	arcane_sword = ["#38BDF8", GLOW, "sword"], conjure_celestial = ["#FEF08A", RINGS, "celestial"], delayed_blast_fireball = ["#FB923C", GLOW, "fireball"],
	reverse_gravity = ["#818CF8", RINGS, "gravity"], antimagic_field = ["#94A3B8", CIRCLE, "dome"], antipathy_sympathy = ["#F472B6", RINGS, "curtain"],
	earthquake = ["#D97706", EARTH, "fissures"], holy_aura = ["#FEF08A", RINGS, "guardians"], incendiary_cloud = ["#F97316", BURNT, "cloud"],
	prismatic_wall = ["#E879F9", GLOW, "prismatic"], storm_of_vengeance = ["#38BDF8", FROST, "storm"], tsunami = ["#0284C7", WIND, "wave"], weird = ["#9333EA", GLOW, "cloud"]}
var battle: Battle
var land: Land
var _all := {}      ## id -> {key, node, turns: things that turn or float}
static var _looks := {}

func _init(battle_: Battle) -> void:
	battle = battle_
	land = battle.land

func forget() -> void:
	for a: Dictionary in _all.values(): a.node.queue_free()
	_all.clear()

func show_state(s: Dictionary) -> void:
	var here := {}
	for a: Dictionary in s.get("areas", []) if s.get("areas") is Array else []:
		here[a.id] = true
		var key := str([a.ability_id, a.origin, a.tiles, a.get("meta"), a.get("burning_tiles")])
		if _all.has(a.id):
			if _all[a.id].key == key: continue
			_all[a.id].node.queue_free()
		var n := Node3D.new()
		add_child(n)
		_all[a.id] = {key = key, node = n, turns = []}
		_build(a, n, _all[a.id].turns)
	for id: String in _all.keys():
		if not here.has(id):
			_all[id].node.queue_free()
			_all.erase(id)

func step(dt: float) -> void:
	for a: Dictionary in _all.values():
		for t: Dictionary in a.turns:
			if t.has("spin"): t.node.rotate_y(t.spin * dt)
			if t.has("bob"): t.node.position.y = t.y + t.bob * sin(battle.stage.clock * 2.2 + t.get("at", 0.0))
			if t.has("actor"): t.actor.update(dt)

# ---------------------------------------------------------------- materials
static func _look(shader: String, how := {}) -> ShaderMaterial:
	var key := shader + str(how)
	if not _looks.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/%s.gdshader" % shader)
		for k: String in how: m.set_shader_parameter(k, how[k])
		m.render_priority = 2 if shader in ["cloud", "pane", "flames", "orb", "air"] else -4
		_looks[key] = m
	return _looks[key]
static func _solid(colour: Color, rough := .9, glow := 0.0) -> ShaderMaterial:
	var m := _look("scenery", {colour = colour, roughness = rough, glow = glow, bump = 0.0})
	m.render_priority = 0
	return m

static func _mesh(into: Node3D, mesh: Mesh, look: Material, at := Vector3.ZERO, shadow := false) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.material_override = look
	m.position = at
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	into.add_child(m)
	return m

# ---------------------------------------------------------------- shapes
## A sheet over tiles, a finger above the ground.
func sheet(into: Node3D, tiles: Array, colour: Color, kind: int, origin: Vector2i, burning := {}, more := {}) -> void:
	var first: Vector2i = tiles[0]
	var last := first
	for t: Vector2i in tiles:
		first = first.min(t)
		last = last.max(t)
	var im := Image.create(last.x - first.x + 3, last.y - first.y + 3, false, Image.FORMAT_RG8)
	for t: Vector2i in tiles: im.set_pixelv(t - first + Vector2i.ONE, Color(1, 1 if burning.has(t) else 0, 0))
	var look := ShaderMaterial.new()
	look.shader = load("res://shaders/area.gdshader")
	look.render_priority = -4
	var middle := land.place(origin.x, origin.y)
	for k: Array in [["where", ImageTexture.create_from_image(im)], ["first", Vector2(first - Vector2i.ONE)], ["half_map", Vector2(land.w, land.h) / 2], ["colour", colour], ["kind", kind], ["middle", Vector2(middle.x, middle.z)], ["radius", (maxi(last.x - first.x, last.y - first.y) + 1) * Kinds.TILE / 2]]: look.set_shader_parameter(k[0], k[1])
	for k: String in more: look.set_shader_parameter(k, more[k])
	_mesh(into, land.tops(tiles, func(t: Vector2i) -> float: return land.top_of(t) + .035), look)

func _many(into: Node3D, places: Array, size: Vector2, look: ShaderMaterial) -> void:      ## places: [where, size, own number, custom y]
	var q := QuadMesh.new()
	q.size = size
	var m := MultiMesh.new()
	m.transform_format = MultiMesh.TRANSFORM_3D
	m.use_custom_data = true
	m.mesh = q
	m.instance_count = places.size()
	for i in places.size():
		m.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * places[i][1]), places[i][0]))
		m.set_instance_custom_data(i, Color(places[i][2], places[i][3], 0, 0))
	var o := MultiMeshInstance3D.new()
	o.multimesh = m
	o.material_override = look
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.extra_cull_margin = 5
	into.add_child(o)

## Half pieces of a wall, from the middle of a tile to its border, wherever the wall goes on: [from, to].
func pieces(tiles: Array, shape: String, origin: Vector2i) -> Array:
	var r := []
	for t: Vector2i in tiles:
		var ways: Array = [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN].filter(func(d: Vector2i) -> bool: return tiles.has(t + d))
		if ways.is_empty(): ways = [Vector2i.UP, Vector2i.DOWN] if shape == "ns" or (shape != "ew" and absi(t.x - origin.x) > absi(t.y - origin.y)) else [Vector2i.LEFT, Vector2i.RIGHT]
		elif ways.size() == 1: ways.append(-ways[0])
		var c := land.on(t.x, t.y)
		for d: Vector2i in ways: r.append([c, c + Vector3(d.x, 0, d.y) * Kinds.TILE / 2, t])
	return r

## Upright sheets along the pieces of a wall.
func _upright(into: Node3D, list: Array, high: float, look: Material, off := 0.0) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for p: Array in list:
		var a: Vector3 = p[0]
		var b: Vector3 = p[1]
		if a.x > b.x or a.z > b.z:
			a = p[1]
			b = p[0]
		var side := Vector3(b.z - a.z, 0, a.x - b.x).normalized()
		a += side * off
		b += side * off
		var u := a.x + a.z + off * 5
		var v := b.x + b.z + off * 5
		st.set_normal(side)
		for c: Array in [[a, u, 0], [b, v, 0], [b, v, 1], [a, u, 0], [b, v, 1], [a, u, 1]]:
			st.set_uv(Vector2(c[1], 1 - c[2]))
			st.add_vertex(c[0] + Vector3(0, high * c[2], 0))
	_mesh(into, st.commit(), look)

## A bent tube that gets thinner, for vines, thorns and tentacles.
static func tube(st: SurfaceTool, way: PackedVector3Array, thick: float, colour: Color, sides := 5, end := .25) -> void:
	st.set_color(colour.srgb_to_linear())
	var rings := []
	for i in way.size():
		var d := (way[mini(i + 1, way.size() - 1)] - way[maxi(i - 1, 0)]).normalized()
		var s := d.cross(Vector3.UP if absf(d.y) < .9 else Vector3.RIGHT).normalized()
		var o := []
		for k in sides: o.append(s.rotated(d, k * TAU / sides))
		rings.append([way[i], o, thick * lerpf(1, end, float(i) / (way.size() - 1))])
	for i in way.size() - 1: for k in sides:
		for c: Array in [[i, k], [i + 1, k], [i + 1, (k + 1) % sides], [i, k], [i + 1, (k + 1) % sides], [i, (k + 1) % sides]]:
			var q: Array = rings[c[0]]
			st.set_normal(q[1][c[1]])
			st.add_vertex(q[0] + q[1][c[1]] * q[2])

static func cone(st: SurfaceTool, at: Vector3, to: Vector3, thick: float, colour: Color, sides := 5) -> void: tube(st, [at, to], thick, colour, sides, .02)

static func leaf(st: SurfaceTool, at: Vector3, way: Vector3, size: float, colour: Color) -> void:
	st.set_color(colour.srgb_to_linear())
	var side := way.cross(Vector3.UP).normalized() * size * .42
	var n := side.cross(way).normalized()
	st.set_normal(n if n.y > 0 else -n)
	var m := at + way * size * .5 + Vector3(0, size * .12, 0)
	for p: Vector3 in [at, m - side, at + way * size, at, at + way * size, m + side]: st.add_vertex(p)

func _vines(into: Node3D, tiles: Array, each: int, high: float, leaves: int, dark: Color, light: Color) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for t: Vector2i in tiles:
		var c := land.on(t.x, t.y)
		var rnd := RandomNumberGenerator.new()
		rnd.seed = Land.hash_tile(t.x, t.y, 77)
		for i in each:
			var a := rnd.randf() * TAU
			var at := c + Vector3(rnd.randf_range(-.6, .6), 0, rnd.randf_range(-.6, .6))
			var way := PackedVector3Array()
			var up := rnd.randf_range(.45, 1.0) * high
			for k in 9:
				var f := k / 8.0
				way.append(at + Vector3(cos(a), 0, sin(a)) * f * rnd.randf_range(.75, .95) + Vector3(-sin(a), 0, cos(a)) * sin(f * 5 + i) * .16 + Vector3(0, sin(f * PI) * up + .02, 0))
			tube(st, way, rnd.randf_range(.022, .042), dark.lerp(light, rnd.randf() * .4))
			for k in leaves:
				var p := way[rnd.randi_range(1, 7)]
				leaf(st, p, Vector3(rnd.randf_range(-1, 1), rnd.randf_range(.1, .7), rnd.randf_range(-1, 1)).normalized(), rnd.randf_range(.13, .24), dark.lerp(light, rnd.randf_range(.3, 1)))
	var look: ShaderMaterial = _solid(Color.WHITE).duplicate()
	look.shader = load("res://shaders/scenery_both.gdshader")
	var m := _mesh(into, st.commit(), look, Vector3.ZERO, true)
	m.set_instance_shader_parameter("tall", 1.2)
	m.set_instance_shader_parameter("sway", .03)

func _spread(tiles: Array, each: int, low: float, high: float, small: float, big: float, dense := 1.0) -> Array:
	var r := []
	for t: Vector2i in tiles:
		var rnd := RandomNumberGenerator.new()
		rnd.seed = Land.hash_tile(t.x, t.y, 31)
		var c := land.on(t.x, t.y)
		for i in each: r.append([c + Vector3(rnd.randf_range(-.6, .6), rnd.randf_range(low, high), rnd.randf_range(-.6, .6)), rnd.randf_range(small, big), rnd.randf(), dense])
	return r

func _orb(into: Node3D, at: Vector3, size: float, colour: Color) -> MeshInstance3D:
	var b := SphereMesh.new()
	b.radius = size
	b.height = size * 2
	return _mesh(into, b, _look("orb", {colour = colour}), at)

func _round(into: Node3D, at: Vector3, radius: float, high: float, look: Material) -> MeshInstance3D:
	var c := CylinderMesh.new()
	c.top_radius = radius
	c.bottom_radius = radius
	c.height = high
	c.radial_segments = 40
	c.cap_top = false
	c.cap_bottom = false
	return _mesh(into, c, look, at + Vector3(0, high / 2, 0))

# ---------------------------------------------------------------- the spells
func _build(a: Dictionary, n: Node3D, turns: Array) -> void:
	var tiles: Array = a.tiles.map(func(t: Dictionary) -> Vector2i: return Vector2i(int(t.x), int(t.y))).filter(land.inside_map)
	if tiles.is_empty(): return
	var meta: Dictionary = a.meta if a.get("meta") is Dictionary else {}
	var how: Array = HOW.get(a.ability_id, [Look.IMPACT.get(a.ability_id, "#B9A8E0"), GLOW, ""])      # what the browser version has no picture for either gets a quiet glow
	var colour := Color(how[0])
	if a.ability_id == "spirit_guardians" and meta.get("damage_type") == "necrotic": colour = Color(Look.DAMAGE.necrotic)
	var o := Vector2i(int(a.origin.x), int(a.origin.y))
	var at := land.on(o.x, o.y)
	var wide := 0
	for t: Vector2i in tiles: wide = maxi(wide, maxi(absi(t.x - o.x), absi(t.y - o.y)))
	var radius := (wide + .5) * Kinds.TILE
	var burning := {}
	for k: String in a.get("burning_tiles", {}): burning[Vector2i(int(k.get_slice(",", 0)), int(k.get_slice(",", 1)))] = true
	var more := {}
	if how[1] == WIND:
		var aim := Vector2(1, 0)
		if meta.get("aim") is Array: aim = (Vector2(meta.aim[0], meta.aim[1]) - Vector2(o)).normalized()
		elif meta.get("shape") == "ns": aim = Vector2(0, 1)
		more.way = aim if aim.length() > .1 else Vector2(1, 0)
	if a.ability_id == "minor_illusion" and meta.get("mode") == "sound": how = ["#B79BE8", RINGS, ""]
	sheet(n, tiles, colour, how[1], o, burning, more)
	var wall: Array = pieces(tiles, meta.get("shape", "") if meta.get("shape") is String else "", o) if how[2] in ["fire", "ice", "stone", "force", "thorns", "wind", "blades", "prismatic", "wave"] else []
	match how[2]:
		"cloud":
			var c: Array = {fog_cloud = ["#C5CED0", "#7E898D", .62, 1.5], darkness = ["#1B1326", "#050408", .93, 1.7], stinking_cloud = ["#B9B565", "#6E7030", .5, 1.3], cloudkill = ["#9CBF4A", "#3F5A1C", .6, 1.4], incendiary_cloud = ["#FF7A28", "#4A1808", .72, 1.7], weird = ["#A855F7", "#2A083E", .68, 1.6]}.get(a.ability_id, ["#C5CED0", "#7E898D", .6, 1.5])
			_many(n, _spread(tiles, 5 if a.ability_id in ["darkness", "incendiary_cloud"] else 4, .25, c[3], 1.5, 2.3), Vector2.ONE, _look("cloud", {colour = Color(c[0]), deep = Color(c[1]), dense = c[2]}))
			if a.ability_id == "incendiary_cloud":
				_many(n, _spread(tiles, 6, .2, 1.6, 1, 1), Vector2.ONE, _look("air", {kind = 3, colour = Color("#FF9A3C"), strength = 1.0, high = 2.4, size = 1.15}))
		"storm":
			_many(n, _spread(tiles, 1, .3, 1.1, 1.6, 2.2), Vector2.ONE, _look("cloud", {colour = Color("#D5E4EA"), deep = Color("#8CA3AE"), dense = .30, drift = .7}))
			_many(n, _spread(tiles, 9, 0, .1, 1, 1), Vector2.ONE, _look("air", {kind = 1, colour = Color("#E4F1F6"), strength = .85, high = 3.6, size = 1.5 if a.ability_id == "ice_storm" else .8}))
		"insects":
			_many(n, _spread(tiles, 26, 0, 0, 1, 1).map(func(p: Array) -> Array: return [p[0], 1, p[2], .15 + 1.5 * fposmod(p[2] * 7, 1)]), Vector2.ONE, _look("air", {kind = 4, colour = Color("#1E1408"), strength = .95, size = 1.15}))
			_many(n, _spread(tiles, 1, .5, 1.0, 1.6, 2.1), Vector2.ONE, _look("cloud", {colour = Color("#8A6E32"), deep = Color("#4A3712"), dense = .22, drift = .5}))
		"guardians", "life":
			var ring := Node3D.new()
			ring.position = at + Vector3(0, .8, 0)
			n.add_child(ring)
			for i in 6 if how[2] == "guardians" else 4:
				var p := Vector3(cos(i * TAU / 6), .22 * sin(i * 1.7), sin(i * TAU / 6)) * (radius - .25) if how[2] == "guardians" else Vector3(cos(i * TAU / 4) * (radius - .4), .1, sin(i * TAU / 4) * (radius - .4))
				var orb := _orb(ring, p, .12, colour)
				orb.scale = Vector3(1, 2.4, 1) if how[2] == "guardians" else Vector3.ONE * .8
			turns.append({node = ring, spin = .9 if how[2] == "guardians" else .3})
			_many(n, _spread(tiles, 2, 0, .1, 1, 1), Vector2.ONE, _look("air", {kind = 3, colour = colour.lightened(.3), strength = .7, high = 1.6, size = 1.0}))
		"curtain": _round(n, at, radius * .93, 1.9, _look("pane", {kind = 2, colour = colour, strength = 1.0}))
		"dome":
			var b := SphereMesh.new()
			b.radius = radius * .97
			b.height = radius * .97
			b.is_hemisphere = true
			b.radial_segments = 48
			_mesh(n, b, _look("pane", {kind = 4, colour = colour, strength = 1.0}), at)
		"strands": _strands(n, tiles, burning)
		"spikes":
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for p: Array in _spread(tiles, 13, 0, 0, .16, .42): cone(st, p[0], p[0] + Vector3(p[2] - .5, 2.6, fposmod(p[2] * 9, 1) - .5).normalized() * p[1], .035 + p[1] * .07, Color("#5A4223").lerp(Color("#59682E"), p[2]))
			_mesh(n, st.commit(), _solid(Color.WHITE), Vector3.ZERO, true)
		"vines": _vines(n, tiles, 7, .42, 5, Color("#26331A"), Color("#6B8040"))
		"bushes": _vines(n, tiles, 10, .75, 12, Color("#1F3316"), Color("#6F9440"))
		"tentacles":
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for p: Array in _spread(tiles, 3, 0, 0, .8, 1.45):
				var way := PackedVector3Array()
				var turn: float = p[2] * TAU
				for k in 12:
					var f := k / 11.0
					way.append(p[0] + Vector3(cos(turn), 0, sin(turn)) * sin(f * 2.6) * .34 * p[1] + Vector3(-sin(turn), 0, cos(turn)) * sin(f * 5) * .12 + Vector3(0, f * p[1] - .05, 0))
				tube(st, way, .10, Color("#33204A").lerp(Color("#1A1024"), p[2]), 8, .12)
			var m := _mesh(n, st.commit(), _solid(Color.WHITE, .4), Vector3.ZERO, true)
			m.set_instance_shader_parameter("tall", 1.4)
			m.set_instance_shader_parameter("sway", .28)
		"fire":
			for off: float in [-.16, .02, .2]: _upright(n, wall, 2.1 - absf(off) * 1.6, _look("flames"), off)
			_many(n, _spread(tiles, 5, .3, 1.0, 1, 1), Vector2.ONE, _look("air", {kind = 3, colour = Color("#FF9A3C"), strength = 1.0, high = 2.6, size = 1.1}))
		"force": _upright(n, wall, 1.9, _look("pane", {kind = 0, colour = colour}))
		"wind": for off: float in [-.2, 0.0, .2]: _upright(n, wall, 2.0, _look("pane", {kind = 3, colour = colour, strength = .8}), off)
		"stone":
			for t: Vector2i in tiles:
				var high := 1.55 + Land.tile_float(t.x, t.y, 5) * .2
				var b := BoxMesh.new()
				b.size = Vector3(Kinds.TILE, high, Kinds.TILE)
				_mesh(n, b, Land._look("wall"), land.on(t.x, t.y) + Vector3(0, high / 2, 0), true)
		"ice":
			var gone := {}
			for b: Variant in meta.get("breaches", []) if meta.get("breaches") is Array else []:
				if b is Array: gone[Vector2i(int(b[0]), int(b[1]))] = true
			_ice(n, wall.filter(func(p: Array) -> bool: return not gone.has(p[2])), tiles.filter(func(t: Vector2i) -> bool: return not gone.has(t)))
			if gone: _many(n, _spread(gone.keys(), 2, .3, .7, 1.3, 1.7), Vector2.ONE, _look("cloud", {colour = Color("#DDF2FA"), deep = Color("#9CC4D4"), dense = .4}))
		"thorns":
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for t: Vector2i in tiles:
				var rnd := RandomNumberGenerator.new()
				rnd.seed = Land.hash_tile(t.x, t.y, 12)
				var c := land.on(t.x, t.y)
				for i in 15:
					var way := PackedVector3Array()
					var turn := rnd.randf() * TAU
					var from := c + Vector3(rnd.randf_range(-.6, .6), rnd.randf_range(-.1, .5), rnd.randf_range(-.6, .6))
					for k in 8: way.append(from + Vector3(cos(turn + k * .3), 0, sin(turn + k * .3)) * k * .11 + Vector3(0, sin(k / 7.0 * PI) * rnd.randf_range(.8, 1.15) * 1.0, 0))
					var c1 := Color("#2A2114").lerp(Color("#3E4A22"), rnd.randf())
					tube(st, way, rnd.randf_range(.035, .065), c1, 5, .5)
					for k in range(1, 7): cone(st, way[k], way[k] + Vector3(rnd.randf_range(-1, 1), rnd.randf_range(-.2, 1), rnd.randf_range(-1, 1)).normalized() * .2, .025, Color("#7A6242"), 4)
					for k in 3: leaf(st, way[rnd.randi_range(1, 6)], Vector3(rnd.randf_range(-1, 1), .4, rnd.randf_range(-1, 1)).normalized(), .2, Color("#3E5A2A"))
			var look: ShaderMaterial = _solid(Color.WHITE).duplicate()
			look.shader = load("res://shaders/scenery_both.gdshader")
			_mesh(n, st.commit(), look, Vector3.ZERO, true)
		"blades":
			for t: Vector2i in tiles:
				for k in 3:
					var b := Node3D.new()
					b.position = land.on(t.x, t.y) + Vector3(0, .35 + k * .5, 0)
					n.add_child(b)
					for i in 2:
						var p := PrismMesh.new()
						p.size = Vector3(.075, .5, .014)
						var m := _mesh(b, p, _solid(Color("#8E9AA8"), .25, .12), Vector3.ZERO)
						m.basis = Basis(Vector3.UP, i * PI) * Basis(Vector3.RIGHT, PI / 2)
						m.position = m.basis * Vector3(0, .28, 0)
					b.rotation.y = Land.tile_float(t.x, t.y, k) * TAU
					turns.append({node = b, spin = (7.0 + k) * (1 if k % 2 else -1)})
			_upright(n, wall, 1.6, _look("pane", {kind = 3, colour = Color("#C9D6E4"), strength = .35}))
		"fireball":
			var b := SphereMesh.new()
			b.radius = .5
			b.height = 1.0
			var m := _mesh(n, b, _look("flames", {ball = true}), at + Vector3(0, .62, 0))
			turns.append({node = m, spin = 1.4})
			_many(n, _spread([o], 14, .3, .6, 1, 1), Vector2.ONE, _look("air", {kind = 3, colour = Color("#FF9A3C"), strength = 1.0, high = 1.8, size = 1.1}))
		"moon":
			_round(n, at, radius * .9, 5.5, _look("pane", {kind = 2, colour = colour, strength = 1.5}))
			_many(n, _spread(tiles, 5, .2, 2.4, 1, 1).map(func(p: Array) -> Array: return [p[0], 1, p[2], 0]), Vector2.ONE, _look("air", {kind = 2, colour = Color("#E6F4FA"), strength = .9, size = 1.6}))
		"guardian":      # the guardian itself stands among the figures of the server's list; here is only the light it stands in
			var middle := Vector3(Kinds.TILE / 2, 0, Kinds.TILE / 2)
			_round(n, at + middle, 1.3, 3.0, _look("pane", {kind = 2, colour = colour, strength = .7}))
		"eye": turns.append({node = _orb(n, at + Vector3(0, 1.4, 0), .2, colour), bob = .12, y = at.y + 1.4})
		"sword":
			var blade_holder := Node3D.new()
			blade_holder.position = at + Vector3(0, 1.25, 0)
			n.add_child(blade_holder)
			var bm := BoxMesh.new()
			bm.size = Vector3(.12, 1.45, .04)
			_mesh(blade_holder, bm, _solid(Color("#38BDF8"), .2, 1.6), Vector3.ZERO)
			var guard := BoxMesh.new()
			guard.size = Vector3(.48, .08, .08)
			_mesh(blade_holder, guard, _solid(Color("#E0F2FE"), .2, 1.4), Vector3(0, -.38, 0))
			turns.append({node = blade_holder, spin = 1.6, bob = .14, y = at.y + 1.25})
		"celestial":
			_round(n, at, radius * .92, 5.2, _look("pane", {kind = 2, colour = Color("#FEF08A"), strength = 1.5}))
			turns.append({node = _orb(n, at + Vector3(0, 2.2, 0), .34, Color("#FFFBEB")), bob = .18, y = at.y + 2.2})
			_many(n, _spread(tiles, 4, .1, 2.8, 1, 1), Vector2.ONE, _look("air", {kind = 3, colour = Color("#FEF08A"), strength = .95, high = 3.2, size = 1.25}))
		"gravity":
			_round(n, at, radius * .92, 4.4, _look("pane", {kind = 3, colour = Color("#818CF8"), strength = .85}))
			_many(n, _spread(tiles, 5, .2, 3.6, 1, 1), Vector2.ONE, _look("air", {kind = 3, colour = Color("#C4B5FD"), strength = 1.0, high = 4.2, size = 1.1}))
		"fissures":
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for p: Array in _spread(tiles, 5, 0, 0, .18, .44): cone(st, p[0], p[0] + Vector3(p[2] - .5, 1.8, fposmod(p[2] * 7, 1) - .5).normalized() * p[1], .08, Color("#5C4026").lerp(Color("#8A6238"), p[2]))
			_mesh(n, st.commit(), _solid(Color.WHITE), Vector3.ZERO, true)
		"prismatic":
			var pcols := ["#EF4444", "#F97316", "#FACC15", "#22C55E", "#3B82F6", "#6366F1", "#A855F7"]
			var layers: Array = meta.get("layers", [1, 2, 3, 4, 5, 6, 7]) if meta.get("layers") is Array else [1, 2, 3, 4, 5, 6, 7]
			for idx in layers.size():
				var lnum := clampi(int(layers[idx]), 1, 7)
				var off := (idx - (layers.size() - 1) * .5) * .055
				_upright(n, wall, 2.35, _look("pane", {kind = 0, colour = Color(pcols[lnum - 1]), strength = 1.1}), off)
		"wave":
			var h_scale := clampf(float(meta.get("height_ft", 300)) / 300.0, .25, 1.0)
			for off: float in [-.25, 0.0, .25]:
				_upright(n, wall, 2.8 * h_scale, _look("pane", {kind = 3, colour = Color("#0284C7").lightened(.25), strength = 1.15}), off)
			_many(n, _spread(tiles, 4, .4, 2.2 * h_scale, 1, 1), Vector2.ONE, _look("air", {kind = 1, colour = Color("#BAE6FD"), strength = .9, high = 2.6 * h_scale, size = 1.2}))
		"day": turns.append({node = _orb(n, at + Vector3(0, 1.6, 0), .3, colour), bob = .05, y = at.y + 1.6})
		"lights":
			var ring := Node3D.new()
			ring.position = at + Vector3(0, 1.3, 0)
			n.add_child(ring)
			for i in 4: turns.append({node = _orb(ring, Vector3(cos(i * PI / 2) * .5, 0, sin(i * PI / 2) * .5), .1, colour), bob = .16, y = 0.0, at = i * 1.7})
			turns.append({node = ring, spin = .8})
		"pack":
			var ring := Node3D.new()
			ring.position = at
			n.add_child(ring)
			for i in 3:
				var w := Kinds.make("wild_shape_wolf")
				w.position = Vector3(cos(i * TAU / 3), 0, sin(i * TAU / 3)) * maxf(.7, radius * .5)
				w.scale = Vector3.ONE * .9
				ring.add_child(w)
				w.see(.8)
				w.rim(Color(.2, 1.3, .5))
				w.heading = -i * TAU / 3 + PI
				w.update(0)
				turns.append({node = w, actor = w})
		"image":
			var b := BoxMesh.new()
			var low := Vector3.INF
			var high_ := -Vector3.INF
			for t: Vector2i in tiles:
				low = low.min(land.on(t.x, t.y))
				high_ = high_.max(land.on(t.x, t.y))
			b.size = Vector3(high_.x - low.x + 1.35, 1.1 if a.ability_id == "minor_illusion" else 1.9, high_.z - low.z + 1.35)
			var box := Node3D.new()
			box.position = (low + high_) / 2
			box.position.y = low.y
			n.add_child(box)
			var look := _look("pane", {kind = 1, colour = colour, strength = .9})
			for i in 4:
				var q := QuadMesh.new()
				q.size = Vector2(b.size.x if i % 2 == 0 else b.size.z, b.size.y)
				var m := _mesh(box, q, look)
				m.basis = Basis(Vector3.UP, i * PI / 2)
				m.position = m.basis * Vector3(0, 0, (b.size.z if i % 2 == 0 else b.size.x) / 2) + Vector3(0, b.size.y / 2, 0)

## Threads that hang between the borders of the tiles, above the web on the ground.
func _strands(n: Node3D, tiles: Array, burning: Dictionary) -> void:
	for hot: bool in [false, true]:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var any := false
		for t: Vector2i in tiles:
			if burning.has(t) != hot: continue
			any = true
			var rnd := RandomNumberGenerator.new()
			rnd.seed = Land.hash_tile(t.x, t.y, 9)
			var c := land.on(t.x, t.y)
			for i in 6:
				var turn := rnd.randf() * TAU
				var a := c + Vector3(cos(turn) * .74, rnd.randf_range(.1, 1.1), sin(turn) * .74)
				turn += rnd.randf_range(2.2, 4.0)
				var b := c + Vector3(cos(turn) * .74, rnd.randf_range(.02, .6), sin(turn) * .74)
				var way := PackedVector3Array()
				for k in 7: way.append(a.lerp(b, k / 6.0) - Vector3(0, sin(k / 6.0 * PI) * .16, 0))
				tube(st, way, .009, Color.WHITE, 3, 1.0)
		if any: _mesh(n, st.commit(), _solid(Color("#FF8A3A") if hot else Color("#C4CCD0"), .8, 2.5 if hot else .25))
	if burning: _many(n, _spread(burning.keys(), 9, .0, .5, 1, 1), Vector2.ONE, _look("air", {kind = 3, colour = Color("#FF9A3C"), strength = 1.0, high = 1.7, size = 1.2}))
	if burning: for t: Vector2i in burning:
		var c := land.on(t.x, t.y)
		_upright(n, [[c - Vector3(.6, 0, 0), c + Vector3(.6, 0, 0), t], [c - Vector3(0, 0, .6), c + Vector3(0, 0, .6), t]], 1.1, _look("flames"))

func _ice(n: Node3D, wall: Array, tiles: Array) -> void:
	if tiles.is_empty(): return
	var look := StandardMaterial3D.new()
	look.albedo_texture = load("res://art/areas/wall_of_ice.png")
	look.uv1_triplanar = true
	look.uv1_scale = Vector3.ONE * .6
	look.albedo_color = Color("#A9CFE0")
	look.roughness = .16
	look.metallic_specular = .7
	look.emission_enabled = true
	look.emission = Color("#1E4252")
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for p: Array in wall:
		var b := BoxMesh.new()
		var d: Vector3 = p[1] - p[0]
		b.size = Vector3(absf(d.x) + .01 if d.x else .5, 1.45, absf(d.z) + .01 if d.z else .5)
		st.append_from(b, 0, Transform3D(Basis.IDENTITY, (p[0] + p[1]) / 2 + Vector3(0, .72, 0)))
	for t: Vector2i in tiles:
		var rnd := RandomNumberGenerator.new()
		rnd.seed = Land.hash_tile(t.x, t.y, 4)
		for i in 7:
			var c := CylinderMesh.new()
			c.top_radius = .01
			c.bottom_radius = rnd.randf_range(.12, .26)
			c.height = rnd.randf_range(.5, 1.0)
			c.radial_segments = 5
			c.rings = 1
			st.append_from(c, 0, Transform3D(Basis.from_euler(Vector3(rnd.randf_range(-.3, .3), rnd.randf() * 3, rnd.randf_range(-.3, .3))), land.on(t.x, t.y) + Vector3(rnd.randf_range(-.6, .6) if wall and wall[0][0].x != wall[0][1].x else rnd.randf_range(-.15, .15), 1.3 + c.height * .3 if i < 4 else c.height * .4, rnd.randf_range(-.6, .6) if wall and wall[0][0].z != wall[0][1].z else rnd.randf_range(-.15, .15) if i < 4 else rnd.randf_range(-.4, .4))))
	_mesh(n, st.commit(), look, Vector3.ZERO, true)
