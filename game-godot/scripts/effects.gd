class_name Effects extends Node3D
## What blows, spells and steps leave behind: the swing in the air, sparks, columns and rings, traces on the ground, the ribbon between two who react (CombatVfxLayer.tsx, ImpactVfx.tsx, BattleDecals.tsx, ReactionSpotlight.tsx).
## Shows only what happens on tiles in sight.
const MOTES := 420
const HOOPS := 160
const TRACES := 64
const DRY := 10.0      ## seconds until blood is dark
const FROST := 20.0      ## seconds until frost is gone
const SHAPES := {blood = "pool", ichor = "pool", bone = "bones", debris = "bones", scorch = "scorch", frost = "scorch", acid = "scorch", ash = "scorch"}
const STEPS := {Land.WET: "#A9C2CC", Land.STONE: "#66625A", Land.GRASS: "#6E6B42", Land.MOSS: "#56613A"}      ## what flies up; everywhere else dry earth
var battle: Battle
var traces: Array[Dictionary] = []
var _motes: Array[Dictionary] = []
var _hoops: Array[Dictionary] = []
var _swings: Array[Dictionary] = []
var _beams: Array[Dictionary] = []
var _many := _multi(MOTES, "mote", QuadMesh.new())
var _rings := _multi(HOOPS, "hoop", PlaneMesh.new())
var _known := {}      ## who already has the traces it came with
var _tether := MeshInstance3D.new()
var _pair := ""
static var _arc: ArrayMesh

func _init(battle_: Battle) -> void:
	battle = battle_
	(_many.multimesh.mesh as QuadMesh).size = Vector2.ONE
	(_rings.multimesh.mesh as PlaneMesh).size = Vector2.ONE * 2
	add_child(_many)
	add_child(_rings)
	_tether.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_tether.material_override = Marks._paint(Color("#B8492F") * 1.6, .75, 3)
	(_tether.material_override as StandardMaterial3D).no_depth_test = true
	_tether.visible = false
	add_child(_tether)

static func _multi(count: int, shader: String, mesh: Mesh) -> MultiMeshInstance3D:
	var m := MultiMesh.new()
	m.transform_format = MultiMesh.TRANSFORM_3D
	m.use_colors = true
	m.use_custom_data = true
	m.mesh = mesh
	m.instance_count = count
	m.visible_instance_count = 0
	var o := MultiMeshInstance3D.new()
	o.multimesh = m
	o.material_override = _look(shader)
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.custom_aabb = AABB(Vector3(-200, -20, -200), Vector3(400, 60, 400))
	return o

static func _look(shader: String) -> ShaderMaterial:
	var s := ShaderMaterial.new()
	s.shader = load("res://shaders/%s.gdshader" % shader)
	s.render_priority = 4
	return s

func _sees(at: Vector3) -> bool: return battle.marks.sees(battle.land.tile_at(at.x, at.z))

func forget() -> void:
	for t in traces: t.node.queue_free()
	for s in _swings: s.node.queue_free()
	for b in _beams: b.node.queue_free()
	traces.clear()
	_swings.clear()
	_beams.clear()
	_motes.clear()
	_hoops.clear()
	_known.clear()
	_tie({})

# ---------------------------------------------------------------- pieces
## solid: 1 = a drop or a crumb, 0 = a light.  pull: how fast it falls; less than 0 lets it rise.
func mote(at: Vector3, way: Vector3, colour: Color, size: float, lasts: float, pull := 7.0, solid := 0.0, grow := 0.0, puff := false, wait_ := 0.0) -> void:
	if _motes.size() >= MOTES: _motes.pop_front()
	_motes.append({at = at, way = way, colour = colour, size = size, lasts = lasts, age = -wait_, pull = pull, solid = solid, grow = grow, puff = 1.0 if puff else 0.0, seed = randf(), floor = battle.land.top_of(battle.land.tile_at(at.x, at.z)) + .04})

func hoop(at: Vector3, colour: Color, from: float, to: float, lasts: float, inner := .55, glow := 0.0, square := 0.0, wait_ := 0.0) -> void:
	if _hoops.size() >= HOOPS: _hoops.pop_front()
	_hoops.append({at = at + Vector3(0, .05, 0), colour = colour, from = from, to = to, lasts = lasts, age = -wait_, inner = inner, glow = glow, square = square})

func beam(at: Vector3, colour: Color, wide: float, high: float, lasts: float) -> void:
	var q := QuadMesh.new()
	q.center_offset = Vector3(0, .5, 0)
	var m := MeshInstance3D.new()
	m.mesh = q
	m.material_override = _beam_look()
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.position = at
	m.scale = Vector3(wide, high, wide)
	m.extra_cull_margin = 4
	m.set_instance_shader_parameter("colour", colour)
	add_child(m)
	_beams.append({node = m, age = 0.0, lasts = lasts})
static var _beams_look: ShaderMaterial
static func _beam_look() -> ShaderMaterial:
	if _beams_look == null: _beams_look = _look("beam")
	return _beams_look

## A crescent between the one who strikes and the one who is struck.
func swing(from: Vector3, to: Vector3, colour: Color, crit: bool, which: int) -> void:
	if _arc == null:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
		for i in 33:
			var a := lerpf(-.27, .27, i / 32.0) * PI
			for k in 2:
				st.set_uv(Vector2(i / 32.0, k))
				st.add_vertex(Vector3(sin(a), 0, cos(a)) * Kinds.TILE * (.40 if k == 0 else .74))
		_arc = st.commit()
	var m := MeshInstance3D.new()
	m.mesh = _arc
	m.material_override = _look("slash")
	(m.material_override as ShaderMaterial).set_shader_parameter("colour", colour)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var flat := Vector3(to.x - from.x, 0, to.z - from.z)
	var side := 1.0 if which % 2 else -1.0
	m.basis = Basis(Vector3.UP, atan2(flat.x, flat.z)) * Basis(Vector3.BACK, side * (.12 + .16 * (which % 3))) * Basis.from_scale(Vector3(side, 1, 1) * (1.32 if crit else 1.0))
	m.position = to - flat.normalized() * minf(flat.length(), Kinds.TILE * .62) + Vector3(0, .1, 0)
	add_child(m)
	_swings.append({node = m, age = 0.0, lasts = .26 if crit else .19, base = m.basis})

# ---------------------------------------------------------------- a blow that lands
## hits: what the server says about everybody who was meant.
func land(pb: Dictionary, hits: Array, a: Figure) -> void:
	var spec: Dictionary = pb.impact if pb.get("impact") is Dictionary else {}
	var aim: Variant = spec.get("target", pb.projectile.target if pb.get("projectile") is Dictionary else null)
	var first: Figure = battle.figures.get(pb.defender_id)
	var seen := hits.filter(func(h: Dictionary) -> bool: return battle.figures.has(h.unit_id) and _sees(battle.figures[h.unit_id].position))
	var place := battle.land.on(aim.x, aim.y) if aim is Dictionary else first.position if first else Vector3.INF
	if place == Vector3.INF or (seen.is_empty() and not _sees(place)): return
	var crit: bool = pb.get("critical", false)
	var big: bool = (spec.get("tiles") if spec.get("tiles") else []).size() >= 6 or seen.size() >= 2
	var pushed: bool = pb.get("defender_origin") is Dictionary
	var colour := Look.damage(pb.get("damage_type"), pb.get("ability_id"))
	var hurt := seen.any(func(h: Dictionary) -> bool: return h.get("damage", 0) > 0)
	if hurt and not pushed:
		battle.hold(.12 if crit else .07)
		battle.stage.shake(.6 if big else .5 if crit else .25)
		if crit: battle.stage.punch()
	if pb.get("delivery", "melee") == "melee" and a and first and a != first and not pushed: swing(a.middle(), first.middle(), Marks.GOLD if crit else colour, crit, int(pb.id))
	if crit or pb.get("delivery", "melee") != "melee": battle.lights.flash(place + Vector3(0, 1.35, 0), Marks.GOLD if crit else colour, 15.0 if big else 12.0 if crit else 9.5, 6.5 if big else 4.5, .22 if big else .14)
	if spec: _strike(spec, pb, colour)
	for i in seen.size():
		var h: Dictionary = seen[i]
		var t: Figure = battle.figures[h.unit_id]
		var way := t.position - a.position if a and a != t else Vector3.ZERO
		way.y = 0
		var kind := Look.trace(t.unit.get("creature_type"), t.unit.kind)
		if h.get("damage", 0) > 0:
			var own := Look.damage(h.get("damage_type") if h.get("damage_type") else pb.get("damage_type"), pb.get("ability_id"))
			burst(t.middle(), way, Marks.GOLD if h.get("critical") else own, {bone = "#C5BCA7", ichor = "#4F5A2A", debris = "#7C6348"}.get(kind, "#7E1A12"), 26 if h.get("critical") else 18 if big else 14, h.get("critical", false))
			_leave(t, kind, way, h, Look.text(h.get("damage_type") if h.get("damage_type") else pb.get("damage_type")), big)
		elif h.get("heal", 0) > 0:
			for k in 18: mote(t.position + Vector3(randf_range(-.45, .45), randf_range(.1, 1.0), randf_range(-.45, .45)), Vector3(0, randf_range(.5, 1.3), 0), Color(Look.DAMAGE.heal if k % 3 else Look.DAMAGE.radiant, .9), randf_range(.05, .1), randf_range(.5, 1.0), -.4)

## Sparks along the blow, every third in the colour of what was struck.
func burst(at: Vector3, way: Vector3, colour: Color, second: Variant, count: int, crit := false) -> void:
	var turn := atan2(way.z, way.x) if way.length() > .01 else randf() * TAU
	for i in count:
		var a := turn + (randf() - .5) * (2.1 if way.length() > .01 else TAU)
		var fast := randf_range(1.2, 4.2) * (1.35 if crit else 1.0)
		var up := randf_range(.6, 3.4) * (1.25 if crit else 1.0)
		if i % 3 == 0: mote(at, Vector3(cos(a) * fast * .7, up, sin(a) * fast * .7), Color(second, .95), randf_range(.05, .1), randf_range(.35, .6), 9.0, 1.0)
		else: mote(at, Vector3(cos(a) * fast, up, sin(a) * fast), Color(colour, 1.0) * Color(1.25, 1.25, 1.25, 1), randf_range(.035, .085), randf_range(.22, .42), 7.0)

## The place a spell strikes, tile by tile as the server lists them.
func _strike(spec: Dictionary, pb: Dictionary, colour: Color) -> void:
	var style: String = spec.get("style", "column")
	var own := Look.impact(spec.get("asset"), style)
	var tiles: Array = []
	if spec.get("points") is Array: tiles = spec.points
	elif spec.get("tiles"): tiles = spec.tiles
	else:
		for id: String in pb.get("target_ids", []):
			if battle.figures.has(id): tiles.append(battle.figures[id].unit.position)
		if tiles.is_empty(): tiles = [spec.target]
	if not Look.IMPACT.has(spec.get("asset")) and colour != Look.TEXT and style != "heal": own = colour
	var middle := battle.land.on(spec.target.x, spec.target.y)
	var from := battle.land.on(spec.origin.x, spec.origin.y) if spec.get("origin") is Dictionary and pb.get("delivery") != "projectile" else middle
	var wide := tiles.size() > 3
	var each := clampi(130 / maxi(1, tiles.size()), 3, 12)
	var kind := Look.kind_of_damage(pb.get("damage_type"), pb.get("ability_id"))
	if style == "heal": kind = "heal"
	if wide and style == "sound" and from == middle: hoop(middle, own, .4, sqrt(tiles.size() / PI) * Kinds.TILE * 1.15, .42, .86)
	for t: Dictionary in tiles:
		var at := battle.land.on(t.x, t.y)
		at.y = maxf(at.y, t.get("height_feet", spec.get("target_height_feet", 0)) * Land.FOOT)
		if not _sees(at): continue
		var late := clampf(at.distance_to(from) / 26, 0, .4) if wide else 0.0      # it runs outwards from where it begins
		if style == "column":
			beam(at, own, 1.0, 5.2, .5)
			hoop(at, own, .3, .95, .45, .7, .5)
		elif wide: hoop(at, own, .78, .78, .5, 1.0, .34, 1.0, late)
		elif style == "sound": hoop(at, own, .3, 1.3, .36, .8, .25)
		else: hoop(at, own, .55, .95, .45, .82, .35)
		for i in each:
			var p := at + Vector3(randf_range(-.7, .7), randf_range(.05, .5), randf_range(-.7, .7))
			var away := ((p - from) * Vector3(1, 0, 1)).limit_length(1.0)
			var w := late + randf() * .06
			if kind == "fire":
				if i % 3 < 2: mote(p, away * .7 + Vector3(0, randf_range(1.0, 2.6), 0), Color("#FF5A10" if i % 2 else "#FF8A1E", .8), randf_range(.7, 1.4), randf_range(.35, .7), -1.0, .25, .5, true, w)
				else: mote(p, Vector3(randf_range(-.5, .5), randf_range(1.2, 3.0), randf_range(-.5, .5)), Color("#FF9A3C") * Color(1.5, 1.5, 1.5, 1), randf_range(.03, .06), randf_range(.6, 1.4), .5, 0.0, 0.0, false, w)
				if i % 6 == 0: mote(p + Vector3(0, .8, 0), Vector3(0, randf_range(.7, 1.3), 0), Color("#1A1512", .5), randf_range(1.2, 1.9), randf_range(.9, 1.5), 0.0, 1.0, .7, true, w + .15)
			elif kind in ["cold", "poison", "acid", "necrotic"]:
				if i % 2: mote(p, away * .9 + Vector3(0, randf_range(.1, .6), 0), Color(colour, .55), randf_range(.9, 1.6), randf_range(.6, 1.1), 0.0, .55, .5, true, w)
				else: mote(p, away * 1.4 + Vector3(0, randf_range(.4, 1.6), 0), Color(colour, .95), randf_range(.03, .07), randf_range(.4, .8), 2.0, .3, 0.0, false, w)
			else: mote(p, Vector3(randf_range(-.3, .3), randf_range(.4, 1.8), randf_range(-.3, .3)), Color(own, .95), randf_range(.04, .09), randf_range(.35, .8), .3, 0.0, 0.0, false, w)

# ---------------------------------------------------------------- steps
func step_of(f: Figure) -> void:
	var land := battle.land
	var t := land.tile_at(f.position.x, f.position.z)
	if not battle.marks.sees(t) or f.actor.position.y > .4 and not land.water.has(t): return
	var at := f.position + Vector3(0, f.ground - f.position.y, 0)
	var k := land.surface(t)
	if land.water.has(t):
		hoop(at, Color("#A9C2CC", .30), .2, .85, .75, .86)
		for i in 5: mote(at + Vector3(randf_range(-.2, .2), .05, randf_range(-.2, .2)), Vector3(randf_range(-.8, .8), randf_range(.8, 1.7), randf_range(-.8, .8)), Color("#C9DCE4", .55), randf_range(.03, .055), .4, 9.0)
		return
	var c := Color(STEPS.get(k, "#6B5236"))
	if k == Land.WET: hoop(at, Color("#A9C2CC", .22), .12, .5, .45, .82)
	for i in 6 if k == Land.WET else 4: mote(at + Vector3(randf_range(-.12, .12), .04, randf_range(-.12, .12)), Vector3(randf_range(-.5, .5), randf_range(.2, .9), randf_range(-.5, .5)), Color(c, .5), randf_range(.03, .06) if k == Land.WET else randf_range(.08, .17), .42 if k == Land.WET else .5, 5.0 if k == Land.WET else .6, 1.0, 0.0 if k == Land.WET else .8)

## What a spell or arrow on its way leaves behind it.
func trail(b: Bolt, dt: float) -> void:
	if b.done or not _sees(b.position): return
	b.owed += dt * (70 if b.orb else 24)
	while b.owed >= 1:
		b.owed -= 1
		if b.orb: mote(b.position + Vector3(randf_range(-.1, .1), randf_range(-.1, .1), randf_range(-.1, .1)), Vector3(randf_range(-.3, .3), randf_range(-.1, .5), randf_range(-.3, .3)), Color(b.light.light_color, .85), randf_range(.06, .15), randf_range(.18, .38), .4)
		else: mote(b.position, Vector3.ZERO, Color("#D9CDB1", .22), .05, .16, 0.0)

# ---------------------------------------------------------------- traces on the ground
func _leave(t: Figure, kind: String, way: Vector3, h: Dictionary, damage: String, big: bool) -> void:
	var fell: bool = h.get("downed", false)
	var span := maxi(t.span.x, t.span.y)
	var off := way.normalized() * (.14 if fell else .34) * Kinds.TILE + Vector3(randf_range(-.18, .18), 0, randf_range(-.18, .18))
	if "fire" in damage: trace("scorch", t.position, (1.15 if big else .82) * span, randf() * TAU, false, .22)
	elif "cold" in damage: trace("frost", t.position, .85 * span, randf() * TAU, false, .24)
	elif "acid" in damage or "poison" in damage: trace("acid", t.position, .72 * span, randf() * TAU, false, .26)
	trace(kind, t.position + off, (.96 if fell else .72 if h.get("critical") else .56) * span, atan2(way.x, way.z) - PI / 2 + randf_range(-.4, .4), false, 1.2 if fell else .18, fell or randf() < .4)
	if fell: _known[t.id + " down"] = true

## The state itself also says who was wounded or fell: whoever comes with that has its traces at once (a saved game, somebody who comes into sight).
func show_state(s: Dictionary) -> void:
	var fire := {}
	var cold := {}
	for l: Dictionary in s.get("combat_log", []):
		if not l.get("target"): continue
		var x := Look.text(l.text)
		if ["fire", "burn", "flame"].any(func(w: String) -> bool: return w in x): fire[Look.text(l.target)] = true
		if ["cold", "frost", "ice"].any(func(w: String) -> bool: return w in x): cold[Look.text(l.target)] = true
	for f: Figure in battle.figures.values():
		if f.scenery or not _sees(f.position): continue
		var fell: bool = f.unit.hp <= 0 or f.unit.get("dead", false)
		var old := _known.has(f.id)
		_known[f.id] = true
		if (old or f.unit.hp >= f.unit.hp_max) and not (fell and not _known.has(f.id + " down")): continue
		var kind := Look.trace(f.unit.get("creature_type"), f.unit.kind)
		var span := maxi(f.span.x, f.span.y)
		var any := func(part: float) -> Vector3: return Vector3(randf() - .5, 0, randf() - .5) * part * Kinds.TILE
		if not old:
			var name_ := Look.text(f.unit.name)
			if fire.has(name_): trace("scorch", f.position, 1.38 * span, randf() * TAU, true)
			elif cold.has(name_): trace("frost", f.position, 1.15 * span, randf() * TAU, true)
		if fell:
			_known[f.id + " down"] = true
			trace(kind, f.position + any.call(.2), randf_range(1.08, 1.30) * span, randf() * TAU, not old, 1.2, true)
			trace(kind, f.position + any.call(.85), randf_range(.72, .92) * span, randf() * TAU, not old, 1.2, false)
		else: trace(kind, f.position + any.call(.6 * span), randf_range(.76, .96) * span, randf() * TAU, true, 0, false)
	for t in traces: t.node.visible = _sees(t.node.position)
	_tie(s.pending_decision if s.get("pending_decision") is Dictionary else {})

## size: in tiles, across.  settled: it has been there for a while.
func trace(kind: String, at: Vector3, size: float, turn: float, settled: bool, grows := 0.0, pool := true) -> void:
	var shape: String = SHAPES[kind]
	if shape == "pool" and not pool: shape = "spray"
	var d := Decal.new()
	d.texture_albedo = load("res://art/effects/%s_%d.png" % [shape, randi() % 2 + 1])
	if kind == "scorch": d.texture_emission = load("res://art/effects/embers.png")
	d.emission_energy = 0.0
	d.cull_mask = 2      # the ground only, not whoever stands on it
	d.size = Vector3(size * Kinds.TILE, .7, size * Kinds.TILE)
	d.position = Vector3(at.x, battle.land.floor_of(battle.land.tile_at(at.x, at.z)), at.z)
	d.rotation.y = turn
	d.upper_fade = .2
	d.lower_fade = .2
	d.normal_fade = .3
	add_child(d)
	traces.append({node = d, kind = kind, age = 999.0 if settled else 0.0, grows = grows, size = d.size, settled = settled})
	if traces.size() > TRACES: traces.pop_front().node.queue_free()
	_tint(traces[-1])

func _tint(t: Dictionary) -> void:
	var d: Decal = t.node
	var grown := clampf(t.age / t.grows, 0, 1) if t.grows > 0 else 1.0
	d.size = Vector3(t.size.x, t.size.y / (.45 + .55 * (1 - pow(1 - grown, 2))), t.size.z) * (.45 + .55 * (1 - pow(1 - grown, 2)))
	var c := Color("#6B5A44")
	var a := .86
	match t.kind:
		"blood":
			c = Color("#7E1A12").lerp(Color("#4A120D"), minf(1, t.age / DRY))
			a = .82
		"ichor": c = Color("#5C6A2F")
		"bone": c = Color("#DDD3BC")
		"debris": c = Color("#7A6146")
		"ash":
			c = Color("#4A4846")
			a = .55
		"scorch":
			c = Color("#120F0D")
			var glow := .12 if t.settled else maxf(0, 1 - t.age / 4)
			d.emission_energy = glow * 5.0
			d.modulate = Color(c, .8).srgb_to_linear()
			return
		"frost":
			c = Color(Look.DAMAGE.cold)
			a = .55 if t.settled else .72 * maxf(0, 1 - t.age / FROST)
		"acid":
			c = Color(Look.DAMAGE.acid) * .75
			a = .67
	d.modulate = Color(c, a).srgb_to_linear()

# ---------------------------------------------------------------- two who react
func _tie(ask: Dictionary) -> void:
	var a: Figure = battle.figures.get(ask.get("trigger_unit_id", "") if ask.get("trigger_unit_id") else "")
	var b: Figure = battle.figures.get(ask.get("unit_id", ""))
	var key := "%s %s" % [a.id, b.id] if a and b and a != b and _sees(a.position) and _sees(b.position) else ""
	battle.stage.hush(.45 if ask and b else 0.0)
	_tether.visible = key != ""
	if key == _pair: return
	_pair = key
	if key == "": return
	var p := a.position + Vector3(0, .95, 0)
	var q := b.position + Vector3(0, .95, 0)
	var top := p.lerp(q, .5) + Vector3(0, 2 * maxf(.65, p.distance_to(q) * .25), 0)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 24:
		var x := p.lerp(top, i / 24.0).lerp(top.lerp(q, i / 24.0), i / 24.0)
		var y := p.lerp(top, (i + 1) / 24.0).lerp(top.lerp(q, (i + 1) / 24.0), (i + 1) / 24.0)
		var way := (y - x).normalized()
		var side := way.cross(Vector3.UP).normalized() * .035
		var up := side.cross(way).normalized() * .035
		for k in 4:
			var o := side.rotated(way, k * PI / 2)
			var n := side.rotated(way, (k + 1) * PI / 2)
			for v: Vector3 in [x + o, x + n, y + n, x + o, y + n, y + o]: st.add_vertex(v)
	_tether.mesh = st.commit()

# ---------------------------------------------------------------- every frame
func step(dt: float) -> void:
	var m := _many.multimesh
	for i in range(_motes.size() - 1, -1, -1):
		var p := _motes[i]
		p.age += dt
		if p.age >= p.lasts:
			_motes.remove_at(i)
			continue
		if p.age < 0: continue
		p.way.y -= p.pull * dt
		p.at += p.way * dt
		if p.at.y < p.floor and p.solid > 0:
			p.at.y = p.floor
			p.way = Vector3.ZERO
	m.visible_instance_count = _motes.size()
	for i in _motes.size():
		var p := _motes[i]
		var t: float = maxf(0, p.age / p.lasts)
		m.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * p.size * (1 + p.grow * t if p.grow > 0 else 1 - t * .6)), p.at))
		var c: Color = p.colour
		c.a = 0.0 if p.age < 0 else p.colour.a * ((1 - t * t) if p.puff == 0 else 1 - t * t * t) * minf(1, t * 10 + .4)
		m.set_instance_color(i, c)
		m.set_instance_custom_data(i, Color(p.solid, t, p.seed, p.puff))
	m = _rings.multimesh
	for i in range(_hoops.size() - 1, -1, -1):
		_hoops[i].age += dt
		if _hoops[i].age >= _hoops[i].lasts: _hoops.remove_at(i)
	m.visible_instance_count = _hoops.size()
	for i in _hoops.size():
		var p := _hoops[i]
		var t: float = maxf(0, p.age / p.lasts)
		m.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * lerpf(p.from, p.to, 1 - pow(1 - t, 2))), p.at))
		m.set_instance_color(i, Color(p.colour, 0.0 if p.age < 0 else p.colour.a * (1 - t)))
		m.set_instance_custom_data(i, Color(p.inner, p.glow * (1 - t), p.square))
	for i in range(_swings.size() - 1, -1, -1):
		var s := _swings[i]
		s.age += dt
		if s.age >= s.lasts:
			s.node.queue_free()
			_swings.remove_at(i)
			continue
		s.node.basis = s.base * Basis.from_scale(Vector3.ONE * (.8 + .4 * s.age / s.lasts))
		s.node.material_override.set_shader_parameter("t", s.age / s.lasts)
	for i in range(_beams.size() - 1, -1, -1):
		var b := _beams[i]
		b.age += dt
		if b.age >= b.lasts:
			b.node.queue_free()
			_beams.remove_at(i)
			continue
		var t: float = b.age / b.lasts
		b.node.set_instance_shader_parameter("strength", minf(1, t * 8) * (1 - t * t))
	for i in range(traces.size() - 1, -1, -1):
		var t := traces[i]
		if t.settled: continue
		t.age += dt
		if t.kind == "frost" and t.age > FROST:
			t.node.queue_free()
			traces.remove_at(i)
		elif t.age < DRY + 1 or t.kind == "frost": _tint(t)
	if _tether.visible: (_tether.material_override as StandardMaterial3D).albedo_color.a = .72 * (.85 + .15 * sin(battle.stage.clock * PI * 1.4))
