class_name Land extends Node3D
## The ground of a fight, built from the lists of the server: landscape, painted floors of rooms, water, raised ground, shafts, measured walls.
## Which surface a tile gets is worked out as in map-visualizer/lib/terrainSurface.ts; it is only for the eye.

enum {MUD, WET, GRASS, STONE, DIRT, MOSS}
const STEP := .3      ## how high raised ground stands out where the server gives no height
const DEPTHS := {ankle = .14, knee = .38, waist = .74}
const FOOT := .3      ## metres in a foot: a tile is 5 feet and 1.5 m
const CUT := .42      ## what is left of a wall that is open towards the camera
const SHAFT := 3.0
const MARGIN := 18      ## tiles around the map
const TREES := ["oak_tree", "pine_tree", "birch_tree", "dead_scrub"]
const REGIONS := preload("res://scripts/region_scenery.gd")
const BAY := preload("res://scripts/smoking_bay_scenery.gd")

var stage: Stage
var w := 0
var h := 0
var time := "dusk"      ## one of Stage.TIMES
var wish_time := ""      ## chosen on the command line instead
var regional_art := true      ## the placement viewer can compare the original ground
# Extra space to each bank of a resized regional battlefield, in metres.
var bank_margin := Vector2.ZERO
var site := ""
var level := 0.0      ## how deep the water is
var water := {}      ## tiles, as Vector2i
var pit := {}
var raised := {}
var heights := {}      ## Vector2i -> metres, measured by the server
var walls: Array[Dictionary] = []
var _hard := {}
var _stony := {}
var _reedy := {}
var _key := ""
var _built: Node3D
var _cut_key := ""
var _steps: Array[float] = []
var _open := {}      ## walls that are cut down now
signal reshaped      ## heights one can see have changed
static var _stone: ShaderMaterial
static var _shaft: ShaderMaterial

func _init(stage_: Stage) -> void: stage = stage_

static func set_of(list: Variant) -> Dictionary:
	var r := {}
	if list is Array: for t: Dictionary in list: r[Vector2i(int(t.x), int(t.y))] = true
	return r

func forget() -> void: _key = ""

# ---------------------------------------------------------------- which light and landscape (lib/look.config.ts, resolveArenaAmbientProfile)
const INDOORS := ["crypt", "chapel", "mill_floor", "millers_room", "grain_store", "loft", "undercroft", "wheel_", "tavern", "smithy", "shed", "herbarium", "glasshouse", "annex", "undercastle", "loc.bmu.pens", "loc.bmu2.", "ossuary", "gallery", "stair", "cellar", "dungeon", "chamber"]
static var _mine := RegEx.create_from_string("(?:^|[^a-z0-9])m[1-7](?:$|[^a-z0-9])")
static func _indoors(text: String) -> bool: return INDOORS.any(func(x: String) -> bool: return x in text) or _mine.search(text) != null
static func time_for(s: Dictionary) -> String:
	if s.get("arena_biome") == "underwater" or s.get("underwater", false): return "sea"
	if s.get("arena_biome") == "interior": return "room"
	for f: Variant in (s.get("support_heights_feet") if s.get("support_heights_feet") else {}).values(): if f > 0: return "room"
	var a: Dictionary = s.world if s.get("world") is Dictionary else {}
	if s.has("campaign"):
		var far := Region.active(s.campaign)
		if far and Region.make(far).indoors(Region.of(s.campaign)): return "room"
		a = {location_id = Region.of(s.campaign).location_id if far else s.campaign.view.location}
	var place := " ".join([a.get("location_art") if a.get("location_art") else a.get("location_id", ""), a.get("encounter_id") if a.get("encounter_id") else ""]).to_lower()
	if place.strip_edges() and _indoors(place): return "room"
	if place.strip_edges() and ["approach", "grounds", "yard", "village", "cemetery", "graveyard", "exterior", "gate", "apron_fork", "cottage_court"].any(func(x: String) -> bool: return x in place): return "dusk"
	return "room" if s.get("scenario_id") and _indoors((s.scenario_id as String).to_lower()) else "dusk"

static func floor_picture(s: Dictionary) -> Texture2D:
	var a: Variant = s.get("world")
	if not a is Dictionary: return null
	for n: String in [a.get("location_art", ""), {drowned_mill = "mill_floor", hollowbeck = "tavern"}.get((a.get("adventure_id", "") as String).trim_prefix("adv."), "")]:
		if n and ResourceLoader.exists("res://art/floors/%s.png" % n): return load("res://art/floors/%s.png" % n)
	return null

# ---------------------------------------------------------------- heights
func inside_map(t: Vector2i) -> bool: return t.x >= 0 and t.y >= 0 and t.x < w and t.y < h
## The solid ground of a tile, in metres.
func floor_of(t: Vector2i) -> float: return heights.get(t, 0.0) if heights else STEP if raised.has(t) else 0.0
## What one sees from above: the ground, or the water over it.
func top_of(t: Vector2i) -> float: return CUT if _open.has(t) else maxf(floor_of(t), level) if water.has(t) else floor_of(t)
func tile_at(x: float, z: float) -> Vector2i: return Vector2i(roundi(x / Kinds.TILE + (w - 1) / 2.0), roundi(z / Kinds.TILE + (h - 1) / 2.0))
func place(x: float, y: float, up := 0.0) -> Vector3: return Vector3((x - (w - 1) / 2.0) * Kinds.TILE, up, (y - (h - 1) / 2.0) * Kinds.TILE)
## The same on top of what is there.
func on(x: float, y: float) -> Vector3: return place(x, y, top_of(Vector2i(roundi(x), roundi(y))))
## All heights that occur, the highest first: what a click has to look at.
func steps() -> Array[float]: return _steps

# ---------------------------------------------------------------- noise, the same numbers as in the browser version (lib/seededRandom.ts)
const M := 0xffffffff
static func hash_tile(x: int, y: int, salt := 0) -> int:
	var a := (0x811c9dc5 ^ (x * 374761393)) & M
	a = (a * 0x01000193) & M
	a = (a ^ (y * 668265263)) & M
	a = (a * 0x01000193) & M
	a = (a ^ (salt * 2147483647)) & M
	a = (a * 0x01000193) & M
	a ^= a >> 13
	a = (a * 1274126177) & M
	return a ^ (a >> 16)
static func tile_float(x: int, y: int, salt := 0) -> float:
	var s := (hash_tile(x, y, salt) + 0x6d2b79f5) & M
	var t := ((s ^ (s >> 15)) * (1 | s)) & M
	t = ((t + (((t ^ (t >> 7)) * (61 | t)) & M)) & M) ^ t
	return float(t ^ (t >> 14)) / 4294967296.0
static func noise(x: float, y: float, salt: int) -> float:
	var ix := floori(x)
	var iy := floori(y)
	var f := Vector2(x - ix, y - iy)
	f = f * f * (Vector2(3, 3) - 2 * f)
	return lerpf(lerpf(tile_float(ix, iy, salt), tile_float(ix + 1, iy, salt), f.x), lerpf(tile_float(ix, iy + 1, salt), tile_float(ix + 1, iy + 1, salt), f.x), f.y)
static func fbm(x: float, y: float, salt: int) -> float: return noise(x, y, salt) * .58 + noise(x * 2.1 + 7.3, y * 2.1 + 3.1, salt + 19) * .28 + noise(x * 4.2 + 1.7, y * 4.2 + 9.4, salt + 47) * .14

func surface(t: Vector2i) -> int:
	if time == "room": return WET if water.has(t) else STONE
	var salt := w * 73 + h * 139 + 17
	if not inside_map(t):
		var o := fbm(t.x * .24 + 5.3, t.y * .24 + 9.1, salt)
		return WET if water.has(t.clamp(Vector2i.ZERO, Vector2i(w - 1, h - 1))) else MUD if o < .36 else MOSS if o < .55 else GRASS
	if water.has(t): return WET
	if raised.has(t) or heights.get(t, 0.0) > 0 or _stony.has(t): return STONE
	if _hard.has(t): return WET if noise(t.x * .5, t.y * .5, salt + 33) > .45 else MOSS
	var c := Vector2(w - 1, h - 1) / 2
	var a := fbm(t.x * .22, t.y * .22, salt)
	var away := Vector2((t.x - c.x) / maxf(1, c.x), (t.y - c.y) / maxf(1, c.y)).length()
	if _reedy.has(t) and a < .62: return MOSS
	if fbm(t.x * .28 + 11.4, t.y * .28 + 6.2, salt + 71) < .31 and away > .22: return WET
	if absf(t.x - c.x + sin(t.y * .45) * 1.4) < 1.85 and a > .32 and a < .78: return DIRT
	if away > .78 and a < .55: return MOSS
	return GRASS if a > .56 else DIRT if a > .42 else MUD

# ---------------------------------------------------------------- building
func show_state(s: Dictionary) -> void:
	var things := []
	for u: Dictionary in s.units: if u.controller == "scenery" and (u.kind in TREES or u.kind in ["cracked_menhir", "mossy_cobble"]): things.append([u.kind, u.position.x, u.position.y])
	var a: Dictionary = s.world if s.get("world") is Dictionary else {}
	site = REGIONS.site_for(s) if regional_art and not Kinds.scenery_drawn else ""
	bank_margin = Vector2.ZERO
	if REGIONS.RESIZED.has(site):
		bank_margin = (Vector2(s.width, s.height) - Vector2(14, 12)) * Kinds.TILE * .5
	var key := str([site, s.width, s.height, s.get("water_tiles"), s.get("void_tiles"), s.get("elevation_tiles"), s.get("difficult_tiles"), s.get("support_heights_feet"), things, a.get("location_art"), a.get("water_depth"), s.get("arena_biome")])
	if key != _key:
		_key = key
		_build(s, things, a.get("water_depth", ""))
	_open_walls(s)

func _build(s: Dictionary, things: Array, deep: String) -> void:
	w = s.width
	h = s.height
	water = set_of(s.get("water_tiles"))
	pit = set_of(s.get("void_tiles"))
	raised = set_of(s.get("elevation_tiles"))
	_hard = set_of(s.get("difficult_tiles"))
	level = DEPTHS.get(deep, .2) if water else 0.0
	heights = {}
	var given: Dictionary = s.support_heights_feet if s.get("support_heights_feet") else {}
	for k: String in given: heights[Vector2i(int(k.get_slice(",", 0)), int(k.get_slice(",", 1)))] = float(given[k]) * FOOT
	_stony = {}
	_reedy = {}
	for t: Array in things: for y in 3: for x in 3: (_reedy if t[0] in TREES else _stony)[Vector2i(int(t[1]) + x - 1, int(t[2]) + y - 1)] = true
	for t: Vector2i in pit: for y in 3: for x in 3: _stony[t + Vector2i(x - 1, y - 1)] = true
	time = wish_time if wish_time else REGIONS.LIGHT[site] if site else time_for(s)
	stage.light(time)
	if site == "tave": REGIONS.moonlight(stage)
	if _built: _built.queue_free()
	_built = Node3D.new()
	add_child(_built)
	_lay(floor_picture(s))
	walls.clear()
	_open.clear()
	_cut_key = ""
	if water: _pour()
	if pit: _dig()
	if heights: _measure()
	elif raised: _raise()
	# The queen's chamber has its own continuous perimeter of clay and rock.
	if time == "room" and not heights and site not in ["brood","forge"]: _kerb()
	for m: Node in _built.find_children("*", "MeshInstance3D", true, false): (m as MeshInstance3D).layers = 3 if m.name != "water" else 1      # the second layer: where traces show
	stage.ground.layers = 3
	_reshape()

func _reshape() -> void:
	var all := {0.0: true}
	for y in h: for x in w: all[top_of(Vector2i(x, y))] = true
	_steps.assign(all.keys())
	_steps.sort()
	_steps.reverse()
	reshaped.emit()

func _lay(picture: Texture2D) -> void:
	var size := Vector2i(w, h) + Vector2i.ONE * MARGIN * 2
	var mask := Image.create(size.x * 2, size.y * 2, false, Image.FORMAT_RGBA8)
	var more := Image.create(size.x * 2, size.y * 2, false, Image.FORMAT_R8)
	for y in size.y: for x in size.x:
		var k := surface(Vector2i(x, y) - Vector2i.ONE * MARGIN)
		var c := Color(1 if k in [MUD, WET] else 0, 1 if k == STONE else 0, 1 if k == MOSS else 0, 1 if k == WET else 0)
		mask.fill_rect(Rect2i(x * 2, y * 2, 2, 2), c)
		more.fill_rect(Rect2i(x * 2, y * 2, 2, 2), Color(1 if k == DIRT else 0, 0, 0))
	stage.ground_from(Vector2(size) * Kinds.TILE, Vector2(w, h) * Kinds.TILE / 2, mask, more)
	var look := stage.ground_look
	var holes := Image.create(w, h, false, Image.FORMAT_R8)
	for t: Vector2i in pit: if inside_map(t): holes.set_pixelv(t, Color.WHITE)
	look.set_shader_parameter("holes", ImageTexture.create_from_image(holes))
	look.set_shader_parameter("has_holes", not pit.is_empty())
	look.set_shader_parameter("indoors", time == "room")
	look.set_shader_parameter("painted", picture)
	look.set_shader_parameter("has_painted", picture != null)
	if BAY.BANKS.has(site):
		BAY.seabed(self,site)
		return
	if site in ["brood","forge"]:
		REGIONS.ground(self, site)
		return
	if time in ["room", "sea"]: return
	if site:
		REGIONS.ground(self, site)
		return
	var bare := func(x: float, z: float) -> Array:      # path, stone, moss, wet, as Stage.clearing gives them
		var t := tile_at(x, z)
		var k := surface(t)
		return [.45 if k == DIRT else .8 if k == MUD else 0.0, 1.0 if k == STONE or pit.has(t) else 0.0, 0.0, 1.0 if k == WET else 0.0]
	stage.ground.add_child(stage._tufts(2200 * (w * h + 200) / 425, w, h, bare, 5))
	stage.ground.add_child(_pebbles(bare))

func _pebbles(bare: Callable) -> MultiMeshInstance3D:
	var ball := SphereMesh.new()
	ball.radius = .5
	ball.height = 1.0
	ball.radial_segments = 6
	ball.rings = 3
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = ball
	mm.instance_count = w * h
	var r := RandomNumberGenerator.new()
	r.seed = w * 31 + h
	var n := 0
	for i in w * h:
		var at := place(r.randf() * w - .5, r.randf() * h - .5)
		var p: Array = bare.call(at.x, at.z)
		if p[1] + p[3] > 0 or r.randf() > .5: continue
		var q := .05 + r.randf() * r.randf() * .13
		mm.set_instance_transform(n, Transform3D(Basis(Vector3.UP, r.randf() * TAU) * Basis.from_scale(Vector3(q * (1.1 + r.randf() * .5), q * .62, q)), at + Vector3(0, q * .12, 0)))
		n += 1
	mm.visible_instance_count = n
	var o := MultiMeshInstance3D.new()
	o.multimesh = mm
	o.material_override = _look("pebble")
	return o

static func _look(what: String) -> ShaderMaterial:
	if _stone == null:
		_stone = ShaderMaterial.new()
		_stone.shader = preload("res://shaders/stone.gdshader")
		_shaft = _stone.duplicate()
		_shaft.set_shader_parameter("deep", SHAFT)
		_shaft.set_shader_parameter("moss", 0.0)
	if what == "shaft": return _shaft
	if what == "pebble":
		var p: ShaderMaterial = _stone.duplicate()
		p.set_shader_parameter("plain", true)
		return p
	return _stone

func _box(size: Vector3, at: Vector3, look: Material = null) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = size
	var m := MeshInstance3D.new()
	m.mesh = b
	m.material_override = look if look else _look("wall")
	m.position = at
	_built.add_child(m)
	return m

## Flat pieces of the ground at another height.
func _tops(tiles: Array, y: Callable, look: Material) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = tops(tiles, y)
	m.material_override = look
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m
func tops(tiles: Array, y: Callable) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_normal(Vector3.UP)
	st.set_tangent(Plane(1, 0, 0, 1))
	for t: Vector2i in tiles:
		var c := place(t.x, t.y) + Vector3(0, y.call(t), 0)
		for o: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, 1), Vector2(-1, 1)]:
			st.set_uv((Vector2(t) + o / 2 + Vector2(.5, .5)) / Vector2(w, h))
			st.add_vertex(c + Vector3(o.x, 0, o.y) * Kinds.TILE / 2)
	return st.commit()

func _raise() -> void:
	for t: Vector2i in raised: if inside_map(t): _box(Vector3(Kinds.TILE, STEP - .01, Kinds.TILE), place(t.x, t.y) + Vector3(0, STEP / 2 - .005, 0))
	_built.add_child(_tops(raised.keys().filter(inside_map), func(_t: Vector2i) -> float: return STEP, stage.ground_look))

## Water has a real surface: whoever stands in it is in it up to the knee or the waist.  At the border of the map it goes on, as the ground does.
func _pour() -> void:
	var look := ShaderMaterial.new()
	look.shader = preload("res://shaders/water.gdshader")
	look.render_priority = -8
	look.set_shader_parameter("half_map", Vector2(w, h) * Kinds.TILE / 2)
	look.set_shader_parameter("indoors", time == "room")
	var im := Image.create(w + 2, h + 2, false, Image.FORMAT_R8)
	for y in h + 2: for x in w + 2:
		var t := Vector2i(x - 1, y - 1).clamp(Vector2i.ZERO, Vector2i(w - 1, h - 1))
		im.set_pixel(x, y, Color.WHITE if water.has(t) and (inside_map(Vector2i(x - 1, y - 1)) or time != "room") else Color.BLACK)
	look.set_shader_parameter("where", ImageTexture.create_from_image(im))
	var p := PlaneMesh.new()
	p.size = Vector2(w, h) * Kinds.TILE + (Vector2.ZERO if time == "room" else Vector2(24, 24))
	var m := MeshInstance3D.new()
	m.mesh = p
	m.material_override = look
	m.position.y = level
	m.name = "water"
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_built.add_child(m)

func _dig() -> void:
	var black := StandardMaterial3D.new()
	black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	black.albedo_color = Color.BLACK
	var n := Kinds.TILE
	for t: Vector2i in pit:
		var c := place(t.x, t.y)
		var bottom := _tops([t], func(_t: Vector2i) -> float: return -SHAFT + .02, black)
		_built.add_child(bottom)
		for d: Vector2i in [Vector2i(0, -1), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(1, 0)]:
			if pit.has(t + d): continue
			var o := Vector3(d.x, 0, d.y)
			var side := Vector3(absf(o.z), 0, absf(o.x))
			_box(side * n + Vector3(absf(o.x), 0, absf(o.z)) * .1 + Vector3(0, SHAFT, 0), c + o * (n / 2 + .05) + Vector3(0, -SHAFT / 2 - .02, 0), _look("shaft")).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_box(side * (n + .16) + Vector3(absf(o.x), 0, absf(o.z)) * .2 + Vector3(0, .1, 0), c + o * (n / 2 + .06) + Vector3(0, .05, 0))

func _kerb() -> void:
	var a := Vector2(w, h) * Kinds.TILE / 2
	var tall := maxf(.34, level + .2)
	for s: int in [-1, 1]:
		_box(Vector3(a.x * 2 + .6, tall, .3), Vector3(0, tall / 2, s * (a.y + .15)))
		_box(Vector3(.3, tall, a.y * 2), Vector3(s * (a.x + .15), tall / 2, 0))

func _measure() -> void:
	for t: Vector2i in heights:
		var tall: float = heights[t]
		if tall <= 0: continue
		var body := _box(Vector3(Kinds.TILE, tall, Kinds.TILE), place(t.x, t.y) + Vector3(0, tall / 2, 0))
		walls.append({tile = t, tall = tall, now = tall, to = tall, body = body})

## Walls of six feet and more between the camera and a visible room are cut down (lib/wallCutaway.ts).
func _open_walls(s: Dictionary) -> void:
	if walls.is_empty(): return
	var dir := -Vector2(sin(stage.yaw_to), cos(stage.yaw_to))
	var feet: Dictionary = s.foot_heights_feet if s.get("foot_heights_feet") else {}
	var here := s.units.filter(func(u: Dictionary) -> bool: return not u.get("concealed", false) and (u.controller != "scenery" or (u.kind == "authored_object" and u.hp > 0))) as Array
	var key := str([roundi(stage.yaw_to * 20), s.get("visible_tiles"), here.map(func(u: Dictionary) -> Array: return [u.position.x, u.position.y, feet.get(u.id, 0)])])
	if key == _cut_key: return
	_cut_key = key
	var fog: bool = s.get("visible_tiles") is Array
	var seen := set_of(s.get("visible_tiles"))
	var on_top := {}
	var low := []
	for u: Dictionary in here:
		var tiles: Array = Battle.tiles_of(u).map(func(t: Dictionary) -> Vector2i: return Vector2i(t.x, t.y))
		if fog and not tiles.any(func(t: Vector2i) -> bool: return seen.has(t)): continue
		var up: float = feet.get(u.id, heights.get(tiles[0], 0.0) / FOOT)
		if up >= 5: for t: Vector2i in tiles: on_top[t] = true
		else: low.append({at = Vector2(tiles[0]) + Vector2(u.get("footprint_w", 1) - 1, u.get("footprint_h", 1) - 1) / 2, feet = up, wide = maxf(u.get("footprint_w", 1), u.get("footprint_h", 1)) / 2})
	var ways: Array[Vector2i] = []
	var sx := int(signf(dir.x)) if absf(dir.x) > .2 else 0
	var sy := int(signf(dir.y)) if absf(dir.y) > .2 else 0
	for d: Vector2i in [Vector2i(sx, 0), Vector2i(0, sy), Vector2i(sx, sy)]: if d != Vector2i.ZERO and not d in ways: ways.append(d)
	var now_open := {}
	for q in walls:
		var t: Vector2i = q.tile
		var f: float = q.tall / FOOT
		q.to = q.tall
		if f < 6 or on_top.has(t): continue
		var open: bool = low.any(func(o: Dictionary) -> bool:
			var d: Vector2 = o.at - Vector2(t)
			var along := d.dot(dir)
			return o.feet <= f - 4 and along > .35 and along < 6.5 and absf(d.cross(dir)) < 1.85 + o.wide)
		for d in ways:
			for n in [1, 2, 3]:
				var b: Vector2i = t + d * n
				if open or not inside_map(b): break
				if (not fog or seen.has(b)) and heights.get(b, 0.0) / FOOT <= f - 4: open = true
		if open:
			q.to = minf(q.tall, CUT)
			now_open[t] = true
	if now_open.keys() != _open.keys():
		_open = now_open
		_reshape()

func step(dt: float) -> void:
	for q in walls:
		if q.now == q.to: continue
		q.now = q.to if absf(q.to - q.now) < .005 or dt == 0 else lerpf(q.now, q.to, minf(1, dt * 12))
		var b: MeshInstance3D = q.body
		(b.mesh as BoxMesh).size.y = q.now
		b.position.y = q.now / 2
		b.set_instance_shader_parameter("cut", 1.0 if q.to < q.tall else 0.0)
		b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if q.to < q.tall else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
