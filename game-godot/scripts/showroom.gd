extends Node3D
## All kinds of figures and scenery on tiles.   godot --path game-godot res://scenes/showroom.tscn
## Q E turn, wheel zoom, drag with the right button to move, F figures and G scenery as drawings or in 3D, 1 to 8 stand, walk, attack, second attack, guard, hit, fall, get up, L light, space: everybody in turn.
## With -- --shot file.png [--turn n] [--zoom z] [--at x,z] [--pose attack] [--drawn] it saves a picture and ends.

const ORDERS := ["stand", "walk", "attack", "attack_2", "defend", "hit", "fall", "rise"]
var stage := Stage.new()
var places: Array[Dictionary] = []      ## kind, at, actor, label
var parade := false
var _next := 0.0

func _ready() -> void:
	add_child(stage)
	var kinds := Kinds.drawings.keys()
	kinds.sort_custom(func(a: String, b: String) -> bool: return _rank(a) < _rank(b))
	var x := 0
	var y := 0
	var deep := 1
	var width := 30
	for k: String in kinds:
		var n := _tiles(k)
		if x + n > width:
			x = 0
			y += deep + 1
			deep = 1
		places.append({kind = k, tile = Vector2i(x, y), n = n})
		x += n + 1
		deep = maxi(deep, n)
	var h := y + deep
	stage.lay_ground(width, h, func(px: float, pz: float) -> Array: return [.5 * Stage.patchy(px * .3, pz * .3), 0, 0, 0], 0)
	stage.ground_look.set_shader_parameter("grid", .3)
	for p in places:
		p.at = Vector3((p.tile.x + (p.n - width) / 2.0) * Kinds.TILE, 0, (p.tile.y + (p.n - h) / 2.0) * Kinds.TILE)
		var c := Stage.contact(.5 * maxf(p.n, 1.0) * .8 + .15)
		c.position += p.at
		add_child(c)
		var l := Label3D.new()
		l.text = Kinds.title(p.kind)
		l.pixel_size = .006
		l.font_size = 40
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.modulate = Color("#e9d7ae") if Kinds.models.has(p.kind) else Color("#b9b2a4")
		l.outline_size = 10
		l.position = p.at + Vector3(sin(stage.yaw), 0, cos(stage.yaw)) * p.n * .85
		l.no_depth_test = true
		add_child(l)
		p.label = l
	_fill()
	stage.zoom_to = 26
	var a := Cli.read()
	if a.has("light"): stage.light(a.light)
	if a.has("shot"): _shot(a)
	else: stage.look(0)

func _rank(k: String) -> int:
	return (0 if Kinds.models.has(k) else 1000) + (500 if Kinds.is_scenery(k) else 0) + 100 * _tiles(k) + Kinds.drawings.keys().find(k)

func _tiles(k: String) -> int:
	return maxi(int(Kinds.drawings[k].footprint[0]), 3 if k.ends_with("_tree") else 1)

func _fill() -> void:
	for p in places:
		if p.has("actor"): p.actor.queue_free()
		var a := Kinds.make(p.kind)
		a.position = p.at
		a.heading = 0
		add_child(a)
		a.update(0)
		p.actor = a

func order(what: String) -> void:
	for p in places: _one(p.actor, what)

func _one(a: Actor, what: String) -> void:
	a.walk(what == "walk")
	match what:
		"stand", "walk": a.stand()
		"attack": a.attack()
		"attack_2": a.attack(1)
		"defend": a.block()
		"hit": a.hit()
		"fall": a.fall()
		"rise": a.rise()

func _process(dt: float) -> void:
	stage.look(dt)
	for p in places:
		p.actor.update(dt)
		p.label.position = p.at + Vector3(sin(stage.yaw), 0, cos(stage.yaw)) * (.5 + p.n * .45)
	if parade:
		_next -= dt
		if _next <= 0:
			_next = .12
			var p: Dictionary = places.pick_random()
			if p.actor.state == "stand": _one(p.actor, ["attack", "defend", "hit"].pick_random())

func _unhandled_input(e: InputEvent) -> void:
	if stage.steer(e): return
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode >= KEY_1 and e.keycode <= KEY_8: order(ORDERS[e.keycode - KEY_1])
		match e.keycode:
			KEY_F: Kinds.figures_drawn = not Kinds.figures_drawn; _fill()
			KEY_G: Kinds.scenery_drawn = not Kinds.scenery_drawn; _fill()
			KEY_L: stage.light(["morning", "dusk", "night"].pick_random())
			KEY_SPACE: parade = not parade
			KEY_ESCAPE: get_tree().quit()

func _shot(a: Dictionary) -> void:
	set_process(false)
	stage.yaw_to = PI / 4 + int(a.get("turn", "0")) * PI / 2
	stage.zoom_to = float(a.get("zoom", "26"))
	if a.has("at"): stage.target_to = Vector3(float(a.at.split(",")[0]), 0, float(a.at.split(",")[1]))
	for p in places:
		if p.kind == a.get("on", ""): stage.target_to = p.at + Vector3(0, .8, 0)
	if a.has("drawn"):
		Kinds.figures_drawn = true
		Kinds.scenery_drawn = true
		_fill()
	stage.look(0)
	for p in places:
		if a.has("pose"): p.actor.hold_pose(a.pose)
		else: p.actor.update(0)
	for i in 4: await get_tree().process_frame
	await Cli.save(get_viewport(), a.shot)
	get_tree().quit()
