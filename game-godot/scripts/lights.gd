class_name Lights extends Node3D
## At most eight lights besides the sun: torches in the hand, glowing spells, webs on fire, blows.  Never one on a tile that is not in sight (DynamicLightPool.tsx).
## Lanterns that hang have their own, see lamp.gd.
const MOST := 8
const TORCH := 12.0
const REACH := 6.5
const AREAS := {      # colour, strength, reach in tiles, unsteady
	flaming_sphere = ["#ff9a4c", 13.8, 6.5, true], daylight = ["#F0D27A", 9.0, 7.5, false], dancing_lights = ["#F0D27A", 5.0, 4.5, true], moonbeam = ["#A3C6D3", 6.0, 4.5, false], sleet_storm = ["#A3C6D3", 4.2, 5.0, false],
	ice_storm = ["#A3C6D3", 4.2, 5.0, false], wall_of_fire = ["#E07A34", 7.5, 6.0, true], guardian_of_faith = ["#F0D27A", 6.8, 5.0, true], aura_of_life = ["#4ade80", 5.5, 6.0, false], globe_of_invulnerability = ["#B9A8E0", 5.2, 4.5, false],
	wall_of_force = ["#B9A8E0", 5.2, 4.5, false], arcane_eye = ["#60a5fa", 4.0, 3.5, true], cloudkill = ["#6F8F3A", 3.8, 5.0, false], spirit_guardians = ["#F0D27A", 6.5, 5.5, true]}
var battle: Battle
var fire := false      ## something burns in sight: it crackles
var _all: Array[OmniLight3D] = []
var _want: Array[Dictionary] = []
var _flashes: Array[Dictionary] = []

func _init(battle_: Battle) -> void:
	battle = battle_
	for i in MOST:
		var l := OmniLight3D.new()
		l.omni_attenuation = 1.6
		l.light_specular = .3
		l.visible = false
		add_child(l)
		_all.append(l)

func show_state(s: Dictionary) -> void:
	_want.clear()
	var land := battle.land
	var see := func(t: Vector2i) -> bool: return battle.marks.sees(t)
	var put := func(rank: int, at: Vector3, colour: Color, strength: float, tiles: float, unsteady: bool, unit := "") -> void: _want.append({rank = rank, at = at, colour = colour, strength = strength, reach = tiles * Kinds.TILE, unsteady = unsteady, unit = unit, seed = _want.size() * 1.7})
	fire = false
	for a: Dictionary in s.get("areas", []):
		if a.ability_id == "web":
			for k: String in a.get("burning_tiles", {}):
				var t := Vector2i(int(k.get_slice(",", 0)), int(k.get_slice(",", 1)))
				if see.call(t):
					put.call(85, land.on(t.x, t.y) + Vector3(0, 1.0, 0), Look.TORCH, TORCH * .85, REACH, true)
					fire = true
			continue
		var how: Array = AREAS.get(a.ability_id, [])
		if how.is_empty() or not see.call(Vector2i(int(a.origin.x), int(a.origin.y))): continue
		var c := Color("#7FA06A") if a.ability_id == "spirit_guardians" and a.get("meta", {}).get("damage_type") == "necrotic" else Color(how[0])
		put.call(80, land.on(a.origin.x, a.origin.y) + Vector3(0, 1.9, 0), c, how[1], how[2], how[3])
		if a.ability_id in ["flaming_sphere", "wall_of_fire"]: fire = true
	for u: Dictionary in s.units:
		if u.get("concealed", false) or not see.call(Vector2i(int(u.position.x), int(u.position.y))): continue
		if u.kind == "hanging_lantern": fire = true
		if Look.lit(u):
			var hooded: bool = u.carried_light is Dictionary and int(u.carried_light.get("bright", 1)) == 0
			put.call(70, Vector3.ZERO, Look.TORCH, TORCH * (.25 if hooded else 1.0), 2.0 if hooded else REACH, true, u.id)
			fire = true
		var f := Look.effect(u, "faerie_fire")
		if f: put.call(55, Vector3(0, -.6, 0), Color(Look.DAMAGE[{green = "acid", blue = "cold"}.get(f.get("color"), "psychic")]), 3.5, 3.5, false, u.id)
	var middle := Vector2.ZERO
	var n := 0
	for t: Dictionary in s.get("bright_light_tiles", []) if s.get("bright_light_tiles") is Array else []:
		if see.call(Vector2i(int(t.x), int(t.y))):
			middle += Vector2(t.x, t.y)
			n += 1
	if n and not _want.any(func(w: Dictionary) -> bool: return w.rank == 70): put.call(45, land.place(middle.x / n, middle.y / n, 2.4), Color("#F0D27A"), 5.0, 5.5, false)
	var dark: bool = s.world.get("dark_without_light", false) if s.get("world") is Dictionary else false
	if land.time == "room" and not dark and _want.size() < 2:      # two places on the walls of a room that has light
		for p: Vector2 in [Vector2(.25, .72), Vector2(.75, .28)]:
			var t := Vector2i(int(s.width * p.x), int(s.height * p.y))
			if see.call(t): put.call(25, land.place(t.x, t.y, 3.4), Look.TORCH, TORCH * .72, REACH + 1.5, true)
	if land.time == "night" and not dark and _want.is_empty():
		for u: Dictionary in s.units:
			if u.controller == "player" and u.hp > 0 and see.call(Vector2i(int(u.position.x), int(u.position.y))):
				put.call(25, Vector3.ZERO, Look.TORCH, TORCH * .82, REACH, true, u.id)
				break
	_want.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.rank > b.rank)

## A short light, for a blow.
func flash(at: Vector3, colour: Color, strength: float, tiles: float, lasts: float) -> void:
	_flashes.append({at = at, colour = colour, strength = strength, reach = tiles * Kinds.TILE, left = lasts, lasts = lasts})
	if _flashes.size() > 6: _flashes.pop_front()

func forget() -> void:
	_flashes.clear()
	_want.clear()

func step(dt: float) -> void:
	for i in range(_flashes.size() - 1, -1, -1):
		_flashes[i].left -= dt
		if _flashes[i].left <= 0: _flashes.remove_at(i)
	var t := battle.stage.clock
	var part := lerpf(.85, 1.25, clampf(battle.stage.lamp_strength / 1.5, 0, 1))
	for i in MOST:
		var l := _all[i]
		var w: Dictionary = _flashes[i] if i < _flashes.size() else _want[i - _flashes.size()] if i - _flashes.size() < _want.size() else {}
		l.visible = not w.is_empty()
		if w.is_empty(): continue
		var strength: float = w.strength * (w.left / w.lasts if w.has("left") else 1.0)
		if w.get("unsteady", false): strength *= 1 + .08 * sin(t * 9 + w.seed) + .06 * sin(t * 23 + w.seed * 3)
		var at: Vector3 = w.at
		if w.get("unit"):
			var f: Figure = battle.figures.get(w.unit)
			if f == null:
				l.visible = false
				continue
			at += f.position + Vector3(0, minf(2.6, f.actor.tall * 1.05), 0) + Vector3(sin(f.actor.heading), 0, cos(f.actor.heading)) * .35
		l.position = at
		l.light_color = w.colour
		l.omni_range = w.reach * 1.1
		l.light_energy = strength * 1.35 * part / PI
