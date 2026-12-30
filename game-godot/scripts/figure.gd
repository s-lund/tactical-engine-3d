class_name Figure extends Node3D
## One unit of the server on the map: the 3D figure or the drawing, the shadow below it, its ring, and its way.
var id := ""
var unit := {}
var actor: Actor
var ring: MeshInstance3D
var lamp: Lamp
var route: Array[Vector3] = []
var turn_to := 0.0
var speed := 3.6      ## metres in a second on the map
var hp := 0      ## what the player sees; follows the server when the blow lands
var down := false
var scenery := false
var span := Vector2i.ONE
var signs := {}      ## rings for spells that work on it: name -> ring
var size := 1.0      ## enlarged, reduced, or a larger or smaller one of its kind
var float_to := 0.0      ## how far above its place it hovers, or how deep in the water it is
var ground := 0.0      ## height of what is below it
var _contact: MeshInstance3D
var _line: MeshInstance3D      ## from the ground up to somebody who flies
var _servers_span := Vector2i.ONE
signal arrived
signal stepped
var _since := 0.0      ## metres since the last foot was set down

const WAYS := {S = 0, SE = 1, E = 2, NE = 3, N = 4, NW = 5, W = 6, SW = 7}
static func angle(way: String) -> float: return WAYS.get(way, 0) * PI / 4

func _init(u: Dictionary, stage: Stage, state: Dictionary = {}) -> void:
	id = u.id
	name = id.validate_node_name()
	actor = Roster.actor(u, state)
	if actor == null: actor = Kinds.make(u.kind)
	scenery = u.controller == "scenery"
	span = Vector2i(u.get("footprint_w", 1), u.get("footprint_h", 1))
	add_child(actor)
	var side := maxi(span.x, span.y)
	var tree: bool = (u.kind as String).ends_with("tree")
	_contact = Stage.contact((1.5 if tree else 2.0 if side > 1 else .8) if scenery else .55 if side == 1 else .5 * side)
	add_child(_contact)
	_servers_span = Vector2i(Kinds.drawings.get(u.kind, {}).get("footprint", [1, 1])[0], 1)
	if not scenery: _new_ring(side)
	take(u)
	hp = u.get("hp", 0)
	turn_to = angle(u.get("facing", "S"))
	actor.heading = turn_to
	if lies(u): 
		actor.lie()
		down = true
	actor.update(0)
	if u.kind == "hanging_lantern":
		lamp = Lamp.new(stage)
		add_child(lamp)
		lamp.position = actor.muzzle("flame") - actor.global_position if actor.is_inside_tree() else Vector3(0, 2, 0)

func _new_ring(side: int) -> void:
	var shown := ring != null and ring.visible
	if ring: ring.queue_free()
	ring = Marks.ring(Kinds.TILE * .47 * side)
	ring.visible = shown
	add_child(ring)

static func lies(u: Dictionary) -> bool:
	return (u.controller != "scenery" or u.kind in ["authored_object", "monster_web"]) and (u.get("hp", 1) <= 0 or u.get("dead", false) or "unconscious" in u.get("conditions", []) or "prone" in u.get("conditions", []))

func take(u: Dictionary) -> void:
	unit = u
	if scenery: return
	var now := Vector2i(u.get("footprint_w", 1), u.get("footprint_h", 1))
	if now != span:
		span = now
		_new_ring(maxi(span.x, span.y))
	var c: Array = u.get("conditions", []) if u.get("conditions") else []
	var side := maxi(span.x, span.y)
	var usual := maxi(_servers_span.x, 1)      # the footprint its picture was made for: a young dragon and an old one are one kind
	size = (1.6 if side > usual else 1.25) if "enlarged" in c else .75 if "reduced" in c else side / float(usual)
	actor.see(.45 if "invisible" in c and Look.effect(u, "faerie_fire").is_empty() else 1.0)

## Updates a hero's 3D weapons, shield, armor, and carried light glow when the server state changes.
func sync_hero(u: Dictionary, state: Dictionary) -> void:
	if scenery or not Roster.has(u): return
	var next := Roster.actor_if_changed(u, state, actor)
	if next == null: return
	_swap_actor(next)

## Keep the gameplay figure, its contact, heading and target in the original square.
func dress_scenery(placement: Dictionary) -> void:
	if not scenery or unit.kind not in ["grain_sacks", "authored_object"]: return
	var key: String = placement.get("model", unit.kind)
	if actor.kind != key: _swap_actor(Kinds.make(key))
	if placement and actor is Model:
		var yaw := angle(unit.get("facing", "S"))
		var mesh := actor.get_child(0) as Node3D
		mesh.rotation.y = placement.yaw - yaw
		var offset: Vector3 = placement.origin - placement.target
		mesh.position = offset.rotated(Vector3.UP, -yaw)

func _swap_actor(next: Actor) -> void:
	var old := actor
	var was_heading := old.heading
	var was_y := old.position.y
	var was_scale := old.scale
	var was_seen := old.seen
	var was_walk := old.walking
	var was_stride: float = old.stride if old is Model else 1.0
	remove_child(old)
	if not Roster.keeps(id, old): old.queue_free()
	actor = next
	add_child(actor)
	actor.heading = was_heading
	actor.position.y = was_y
	actor.scale = was_scale
	actor.see(was_seen)
	if down:
		actor.lie()
	else:
		actor.walking = false
		actor.stand()
		if was_walk:
			actor.walk(true)
			if actor is Model: actor.stride = was_stride
	actor.update(0)

## A ring for every spell the server names on it, thin and with different corners.
func show_signs(aim: Dictionary) -> void:
	var want := {}
	if not unit.get("concealed", false):
		if Look.effect(unit, "bless"): want.bless = [.43, Color(Look.DAMAGE.radiant), 0]
		if Look.effect(unit, "shield_of_faith"): want.shield_of_faith = [.46, Color("#A9C2CC"), 6]
		if Look.effect(unit, "guiding_bolt"): want.guiding_bolt = [.47, Color(Look.DAMAGE.radiant), 4]
		if "levitate" in unit.get("conditions", []): want.levitate = [.52, Color(Look.DAMAGE.force), 0]
		if unit.kind == "unseen_servant": want.servant = [.42, Color("#A9C2CC"), 0]
		if aim.get("sneak_applied") or (aim.get("implicit_effects") if aim.get("implicit_effects") else []).any(func(e: Dictionary) -> bool: return e.get("id") == "sneak_attack"): want.sneak = [.55, Color("#E08A3C"), 0]
		if aim.get("selected"): want.picked = [.51, Marks.GOLD, 0]
	for k: String in signs.keys():
		if not want.has(k):
			signs[k].queue_free()
			signs.erase(k)
	for k: String in want:
		if signs.has(k): continue
		var m := Marks.ring(Kinds.TILE * want[k][0] * maxi(span.x, span.y), want[k][1], want[k][2])
		m.set_instance_shader_parameter("strength", .8)
		add_child(m)
		signs[k] = m

## Where its feet are compared with the place the server gives: hovering, swimming, or with the water up to where the server says.
func set_height(land: Land) -> void:
	var tile := land.tile_at(position.x, position.z)
	ground = land.top_of(tile)
	float_to = 0.0
	if scenery: return
	var hover: float = unit.get("hover_z", 0) if unit.get("hover_z") else 0.0
	var fly: float = unit.get("flight_altitude_feet", 0) if unit.get("flight_altitude_feet") else 0.0
	var tall := actor.tall * size
	if hover > 0: float_to = hover * Kinds.TILE * (.22 if unit.kind == "familiar_owl" else .55)
	elif fly > 0 and position.y <= ground + .01: float_to = minf(fly * Land.FOOT * .55, 3.6)
	elif land.water.has(tile) and position.y < land.level:
		var deep := land.level - position.y
		if down: float_to = maxf(0.0, deep - .22)
		elif "drowning" in unit.get("conditions", []): float_to = deep - tall * .82
		elif unit.get("submerged"): float_to = deep - tall * .48
		else: float_to = maxf(0.0, deep - tall * .55)      # who is small swims, or nothing of it would be seen

## Falls or gets up, if the server says so and nobody has shown it yet.
func settle() -> void:
	hp = unit.get("hp", 0)
	var now := lies(unit)
	if now == down: return
	down = now
	if down: actor.fall()
	else: actor.rise()

func busy() -> bool: return actor.state == "clip" or (actor.state == "fall" and actor.time < actor.until) or actor.state in ["attack", "hit", "defend"]
func face(to: Vector3) -> void:
	var d := to - position
	if Vector2(d.x, d.z).length() > .05: turn_to = atan2(d.x, d.z)

func go(way: Array[Vector3]) -> void:
	route = way
	if route.is_empty(): return
	actor.walk(true)
	if actor is Model and actor.player: actor.stride = speed / maxf(.1, actor.speed)

func stop() -> void:
	route.clear()
	actor.walk(false)
	if actor is Model: actor.stride = 1.0

func update(dt: float) -> void:
	if route:
		var left := speed * dt
		_since += left
		if _since > (.75 if not down else 9.0) * maxf(1.0, actor.tall / 2.2):
			_since = 0.0
			stepped.emit()
		while left > 0 and route:
			var d := route[0] - position
			var n := d.length()
			if Vector2(d.x, d.z).length() > .02: turn_to = atan2(d.x, d.z)
			if n <= left:
				position = route.pop_front()
				left -= n
			else:
				position += d / n * left
				left = 0
		if route.is_empty():
			stop()
			arrived.emit()
	actor.position.y = float_to if dt == 0 else move_toward(actor.position.y, float_to, dt * 2.5)
	if not is_equal_approx(actor.scale.x, size): actor.scale = Vector3.ONE * (size if dt == 0 else move_toward(actor.scale.x, size, dt * 1.2))
	var below := ground - position.y
	_contact.position.y = below + .012
	if ring: ring.position.y = below + .03
	for k: String in signs: signs[k].position.y = below + .034
	_show_line(actor.position.y - below)
	var t := wrapf(turn_to - actor.heading, -PI, PI)
	actor.heading += clampf(t, -dt * 14, dt * 14) * minf(1, .35 + absf(t))
	actor.update(dt)

func middle() -> Vector3: return global_position + Vector3(0, actor.position.y + actor.tall * size * (.3 if down else .62), 0)
func top() -> Vector3: return global_position + Vector3(0, actor.position.y + (minf(1.0, actor.tall * .5) if down else actor.tall * size) + .12, 0)

## A thin line from the ground up to the feet, or nobody could tell how high somebody flies.
func _show_line(up: float) -> void:
	if up < .5 or scenery:
		if _line: _line.visible = false
		_contact.scale = Vector3.ONE
		return
	if _line == null:
		var c := CylinderMesh.new()
		c.top_radius = .014
		c.bottom_radius = .014
		c.height = 1.0
		c.radial_segments = 6
		_line = MeshInstance3D.new()
		_line.mesh = c
		_line.material_override = Marks._paint(Color("#A9C2CC"), .5, 0)
		_line.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_line)
	_line.visible = true
	_line.scale.y = up
	_line.position.y = actor.position.y - up / 2
	_contact.scale = Vector3.ONE * clampf(1.1 - up * .08, .5, 1.0)
