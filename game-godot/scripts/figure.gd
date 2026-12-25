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
signal arrived

const WAYS := {S = 0, SE = 1, E = 2, NE = 3, N = 4, NW = 5, W = 6, SW = 7}
static func angle(way: String) -> float: return WAYS.get(way, 0) * PI / 4

func _init(u: Dictionary, stage: Stage) -> void:
	id = u.id
	name = id.validate_node_name()
	actor = Kinds.make(u.kind)
	scenery = u.controller == "scenery"
	span = Vector2i(u.get("footprint_w", 1), u.get("footprint_h", 1))
	add_child(actor)
	var side := maxi(span.x, span.y)
	var tree: bool = (u.kind as String).ends_with("tree")
	add_child(Stage.contact((1.5 if tree else 2.0 if side > 1 else .8) if scenery else .55 if side == 1 else .5 * side))
	if not scenery:
		ring = Marks.ring(Kinds.TILE * .47 * side)
		ring.visible = false
		add_child(ring)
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

static func lies(u: Dictionary) -> bool:
	return u.controller != "scenery" and (u.get("hp", 1) <= 0 or u.get("dead", false) or "unconscious" in u.get("conditions", []))

func take(u: Dictionary) -> void: unit = u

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
	var t := wrapf(turn_to - actor.heading, -PI, PI)
	actor.heading += clampf(t, -dt * 14, dt * 14) * minf(1, .35 + absf(t))
	actor.update(dt)

func middle() -> Vector3: return global_position + Vector3(0, actor.tall * (.3 if down else .62), 0)
