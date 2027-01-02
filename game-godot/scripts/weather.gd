class_name Weather extends Node3D
## What moves in the air of a place: rain, dust, midges over water, sparks above fires, mist (WeatherRain.tsx, AmbientParticles.tsx, AmbientMist.tsx).  Only over tiles that are in sight, so that it gives nothing away.
const RAIN := .78      ## how hard it rains, as in the profile "blackmarsh-rain"
var battle: Battle
var _key := ""

func _init(battle_: Battle) -> void: battle = battle_

func forget() -> void: _key = ""

func show_state(s: Dictionary) -> void:
	var land := battle.land
	var fires: Array[Vector3] = []
	for u: Dictionary in s.units:
		if u.get("concealed", false) or not battle.marks.sees(Vector2i(int(u.position.x), int(u.position.y))): continue
		if u.kind == "hanging_lantern": fires.append(land.on(u.position.x, u.position.y) + Vector3(0, 1.7, 0))
		elif Look.lit(u) and battle.figures.has(u.id): fires.append(land.on(u.position.x, u.position.y) + Vector3(0, 1.5, 0))
	var key := str([land.site, land.time, land.w, land.h, hash(s.get("visible_tiles")), fires])
	if key == _key: return
	_key = key
	for c in get_children(): c.queue_free()
	var wet := land.time == "rain"
	RenderingServer.global_shader_parameter_set("rain", RAIN if wet else 0.0)
	var tiles: Array[Vector2i] = []
	var water: Array[Vector2i] = []
	for y in land.h: for x in land.w:
		var t := Vector2i(x, y)
		if not battle.marks.sees(t): continue
		if land.water.has(t): water.append(t)
		if land.heights.get(t, 0.0) <= 0 and not land.pit.has(t): tiles.append(t)
	var dark: bool = s.world.get("dark_without_light", false) if s.get("world") is Dictionary else false
	var room := land.time == "room"
	# Keep the three wide floors free of the bright specks, including
	# when the weather layer is rebuilt after movement or a lighting change.
	if tiles and not Land.REGIONS.wide(land.site):
		var dust := {room = ["#E8CFA0", .55], sea = ["#9AD6D2", .5], night = ["#A9B7CC", .4], rain = ["#B4C2CA", .25]}.get(land.time, ["#D9CDB1", .5]) as Array
		var inner: Array[Vector2i] = tiles.filter(func(t: Vector2i) -> bool: return t.x > 1 and t.y > 1 and t.x < land.w - 2 and t.y < land.h - 2) if room else tiles      # none before the black around a room
		if inner: _air(inner, clampi(inner.size(), 20, 110) if not dark else 18, 2, dust[0], dust[1], 1.3, func(k: float) -> float: return .2 + (1.0 if room else 2.3) * k)
	if water and not room and land.time != "sea" and not wet: _air(water, mini(18, water.size() * 2), 4, "#1B1A12", .8, .8, func(k: float) -> float: return .35 + .5 * k)
	if fires: _sparks(fires)
	if wet: _air(tiles, clampi(int(tiles.size() * 3.0), 120, 900), 0, "#C4D2DA", .42, 1.0, func(_k: float) -> float: return 0.0, 1.0)
	if land.time != "sea":
		var m := MeshInstance3D.new()
		var p := PlaneMesh.new()
		p.size = Vector2(land.w, land.h) * Kinds.TILE + (Vector2.ZERO if room else Vector2(28, 28))
		m.mesh = p
		m.position.y = .3
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var look := ShaderMaterial.new()
		look.shader = load("res://shaders/mist.gdshader")
		look.render_priority = -2
		look.set_shader_parameter("strength", .025 if room else .15 if wet else .09)
		look.set_shader_parameter("hidden_strength", 0.0 if s.get("visible_tiles") == null else .15 if room else .26)
		look.set_shader_parameter("half_map", Vector2(land.w, land.h) * Kinds.TILE / 2)
		m.material_override = look
		add_child(m)

func _air(tiles: Array[Vector2i], count: int, kind: int, colour: String, strength: float, size: float, up: Callable, spread := 1.0) -> void:
	var rnd := RandomNumberGenerator.new()
	rnd.seed = 41 + kind
	var places := []
	for i in count:
		var t := tiles[rnd.randi() % tiles.size()]
		places.append([battle.land.on(t.x, t.y) + Vector3(rnd.randf_range(-.75, .75), 0, rnd.randf_range(-.75, .75)) * spread, 1.0, rnd.randf(), up.call(rnd.randf())])
	battle.areas._many(self, places, Vector2.ONE, Areas._look("air", {kind = kind, colour = Color(colour), strength = strength, size = size}))

func _sparks(fires: Array[Vector3]) -> void:
	var places := []
	for i in mini(24, fires.size() * 6): places.append([fires[i % fires.size()] + Vector3(randf_range(-.08, .08), 0, randf_range(-.08, .08)), 1.0, randf(), 0.0])
	battle.areas._many(self, places, Vector2.ONE, Areas._look("air", {kind = 3, colour = Color("#FFB05A"), strength = 1.0, high = 1.9, size = .9}))
