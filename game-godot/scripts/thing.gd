class_name Thing extends Actor
## Two things of the server that have neither a drawing nor a model: a cabinet of oak (AuthoredObject.tsx) and the web of a spider, which lies on the ground and hangs in threads.  Gone when they are destroyed.
var _built: Node3D
var _span := Vector2i.ZERO

func _init(kind_: String) -> void:
	kind = kind_
	tall = 1.65 if kind == "authored_object" else .3

func lie() -> void: visible = false
func fall() -> Dictionary:
	visible = false
	return {blow = 0.0, end = 0.0}
func rise() -> Dictionary:
	visible = true
	return {blow = 0.0, end = 0.0}

func cover(span: Vector2i, tile: Vector2i, battle: Battle) -> void:
	if span == _span: return
	_span = span
	if _built: _built.queue_free()
	_built = Node3D.new()
	add_child(_built)
	wide = span.x * Kinds.TILE * .8
	if kind == "monster_web":
		_built.top_level = true      # it follows the ground, so it is built in places of the map
		_built.global_transform = Transform3D.IDENTITY
		var tiles := []
		for y in span.y: for x in span.x: tiles.append(tile + Vector2i(x, y))
		battle.areas.sheet(_built, tiles, Color("#C9D0D4"), Areas.WEB, tile, {}, {border = 0.0})
		battle.areas._strands(_built, tiles, {})
		return
	var w := span.x * Kinds.TILE
	var d := span.y * Kinds.TILE
	var box := func(size: Vector3, at: Vector3, colour: String, rough := .85) -> void:
		var b := BoxMesh.new()
		b.size = size
		Areas._mesh(_built, b, Areas._solid(Color(colour), rough), at, true)
	box.call(Vector3(w * .82, 1.62, d * .66), Vector3(0, .82, 0), "#422B1B")
	box.call(Vector3(w * .88, .09, d * .74), Vector3(0, 1.66, 0), "#332014")
	box.call(Vector3(w * .86, .12, d * .71), Vector3(0, .06, 0), "#2B1A10")
	for side: float in [-1.0, 1.0]:
		box.call(Vector3(w * .37, 1.40, .05), Vector3(side * w * .195, .84, d * .34), "#5C3D25")
		for y: float in [.52, 1.16]: box.call(Vector3(w * .27, .50, .03), Vector3(side * w * .195, y, d * .34 + .03), "#4C3120")
		box.call(Vector3(.05, .14, .06), Vector3(side * w * .055, .84, d * .34 + .05), "#B38D46", .35)

func update(_dt: float) -> void: rotation.y = 0.0
