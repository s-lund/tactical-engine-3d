extends Node
## Drawing and 3D model of one kind side by side: same ground, light, height and view.
##   godot --path game-godot res://scenes/compare.tscn                     to look at: arrows change the kind, 1-5 the pose, 6 walk, A D turn the figure, Q E the view, space swaps drawing and model on the spot, S saves a picture
##   ... -- --kind troll --shot troll.jpg [--light dusk]                    saves one picture with 8 directions and every pose that has a drawing
##   ... -- --depth depth.jpg                                               drawings and models close together: who covers whom?
##   ... -- --all pictures/compare                                          one picture for each kind that has a model
const POSES := ["idle", "attack", "defend", "hit", "downed"]
const NAMES := {idle = "standing", attack = "attack", defend = "guard", hit = "hit", downed = "fallen"}
const CELL := Vector2(250, 300)
const HEAD := 70
var stage: Stage
var view: Node
var kind := "fighter"
var pose := "idle"
var heading := PI / 4
var one := false      ## one figure on the spot instead of two side by side
var drawn := false
var _actors: Array[Actor] = []
var _things: Array[Node] = []
var _text := Label.new()

func _ready() -> void:
	var a := Cli.read()
	kind = a.get("kind", kind)
	if a.has("depth"):
		await _depth(a.depth)
		get_tree().quit()
		return
	if a.has("shot") or a.has("all"):
		var kinds: Array = Kinds.models.keys() if a.has("all") else [kind]
		for k: String in kinds: await _picture(k, a.all.path_join(k + ".jpg") if a.has("all") else a.shot, a.get("light", "dusk"))
		get_tree().quit()
		return
	view = self
	stage = Stage.new()
	add_child(stage)
	stage.light(a.get("light", "dusk"))
	stage.lay_ground(14, 12, Stage.clearing)
	stage.zoom_to = 260
	stage.target_to = Vector3(0, .7, 0)
	stage.look(0)
	_text.position = Vector2(24, 18)
	_text.add_theme_font_size_override("font_size", 22)
	add_child(_text)
	_show()

func _clear() -> void:
	for t in _things: t.queue_free()
	_things.clear()
	_actors.clear()

func _put(k: String, form: String, at: Vector3, turned: float, what: String) -> Actor:
	var a := Kinds.make(k, form)
	a.position = at
	a.heading = turned
	stage.add_child(a)
	a.update(0)
	if what == "walk": a.walk(true)
	elif what != "" and what != "idle": a.hold_pose(what)
	elif not Kinds.is_scenery(k): a.hold_pose("idle")
	_actors.append(a)
	_things.append(a)
	var c := Stage.contact(clampf(a.wide * .5, .35, 2.2))
	c.position += at
	stage.add_child(c)
	_things.append(c)
	return a

func _show() -> void:
	_clear()
	var side := Vector3(cos(stage.yaw_to), 0, -sin(stage.yaw_to)) * maxf(.8, .5 * float(Kinds.drawings[kind].get("wide", 1.4)))
	if one: _put(kind, "sprite" if drawn else "3d", Vector3.ZERO, heading, pose)
	else:
		_put(kind, "sprite", -side, heading, pose)
		if Kinds.models.has(kind): _put(kind, "3d", side, heading, pose)
	_text.text = "%s, %s   %s\narrows: kind   1-5: pose, 6: walk   A D: turn the figure   Q E: turn the view   space: swap on the spot   S: picture" % [Kinds.title(kind), NAMES.get(pose, pose), ("drawing" if drawn else "3D") if one else "left the drawing, right the model"]

func _process(dt: float) -> void:
	if stage == null or view != self: return
	stage.look(dt)
	for a in _actors: a.update(dt)

func _unhandled_input(e: InputEvent) -> void:
	if stage == null or view != self or stage.steer(e): return
	if e is InputEventKey and e.pressed and not e.echo:
		var all := Kinds.models.keys()
		match e.keycode:
			KEY_RIGHT: kind = all[(all.find(kind) + 1) % all.size()]
			KEY_LEFT: kind = all[all.find(kind) - 1]
			KEY_A: heading -= PI / 4
			KEY_D: heading += PI / 4
			KEY_SPACE:
				drawn = one and not drawn
				one = true
			KEY_ENTER: one = false
			KEY_6: pose = "walk"
			KEY_S: Cli.save(get_viewport(), "pictures/%s_%s.png" % [kind, pose])
			KEY_ESCAPE: get_tree().quit()
			_:
				if e.keycode < KEY_1 or e.keycode > KEY_5: return
				pose = POSES[e.keycode - KEY_1]
		_show()

## Four rows: standing in eight directions as drawing and as model, then the poses in pairs, seen from the front and from behind.
func _picture(k: String, file: String, light: String) -> void:
	var poses := POSES.slice(1).filter(func(p: String) -> bool: return Kinds.drawings[k].poses.has(p))
	var rows := 2 + (2 if poses.size() else 0)
	var v := SubViewport.new()
	v.size = Vector2i(int(CELL.x) * 8, int(CELL.y) * rows + HEAD)
	v.own_world_3d = true
	v.msaa_3d = Viewport.MSAA_4X
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(v)
	view = v
	stage = Stage.new()
	v.add_child(stage)
	stage.light(light)
	stage.finish.corners = 0
	stage.lay_ground(60, 60, func(x: float, z: float) -> Array: return [.45 * Stage.patchy(x * .3, z * .3), 0, 0, 0], 0)
	stage.ground_look.set_shader_parameter("grid", .12)
	var body: Actor = Kinds.make(k, "3d")
	stage.zoom_to = minf(200 / (body.tall * .774 + .45), 225 / maxf(body.wide, 1.0))
	body.free()
	stage.look(0)
	var spot := func(col: float, row: int) -> Vector3: return stage.under(Vector2((col + .5) * CELL.x, HEAD + (row + (.80 if row < 2 else .72)) * CELL.y))
	for i in 8:
		_put(k, "sprite", spot.call(i, 0), i * PI / 4, "idle")
		_put(k, "3d", spot.call(i, 1), i * PI / 4, "idle")
	for j in poses.size():
		for back in 2:
			_put(k, "sprite", spot.call(j * 2, 2 + back), PI if back else 0.0, poses[j])
			_put(k, "3d", spot.call(j * 2 + 1, 2 + back), PI if back else 0.0, poses[j])
	var c: Dictionary = Kinds.models[k]
	var moves: Array = c.get("animations", {}).keys()
	_write(v, "%s   %.2f m   %s triangles%s" % [Kinds.title(k), c.height_m, String.num_uint64(c.triangles), ("   movements: " + ", ".join(moves)) if moves.size() else ""], Vector2(16, 12), 28, Color("#e9d7ae"))
	_write(v, "drawing", Vector2(12, HEAD + 4), 20)
	_write(v, "3D model", Vector2(12, HEAD + CELL.y + 4), 20)
	for j in poses.size(): _write(v, "%s: drawing, 3D" % NAMES[poses[j]], Vector2(j * 2 * CELL.x + 12, HEAD + 2 * CELL.y + 4), 20)
	for i in 5: await get_tree().process_frame
	await Cli.save(v, file)
	_things.clear()
	_actors.clear()
	v.queue_free()
	stage = null

## A figure in the middle with others on the eight tiles around it: left the middle in 3D among drawings, right the other way round.
func _depth(file: String) -> void:
	var v := SubViewport.new()
	v.size = Vector2i(2000, 1000)
	v.own_world_3d = true
	v.msaa_3d = Viewport.MSAA_4X
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(v)
	view = v
	stage = Stage.new()
	v.add_child(stage)
	stage.lay_ground(20, 20, Stage.clearing, 0)
	stage.ground_look.set_shader_parameter("grid", .5)
	stage.zoom_to = 135
	stage.target_to = Vector3(0, .6, 0)
	stage.look(0)
	var round := ["troll", "goblin_spear", "orc_warrior", "wild_shape_wolf", "barbarian", "goblin_club_shield", "mage", "round_shrub"]
	for half in 2:
		var at := Vector3(cos(stage.yaw), 0, -sin(stage.yaw)) * (3.6 if half else -3.6)
		_put("fighter", "sprite" if half else "3d", at, 0, "idle")
		for i in 8:
			var d: Vector2i = [Vector2i(-1, -1), Vector2i(0, -1), Vector2i(1, -1), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1), Vector2i(-1, 1), Vector2i(-1, 0)][i]
			_put(round[i], "3d" if half else "sprite", at + Vector3(d.x, 0, d.y) * Kinds.TILE, i * PI / 4, "idle")
	for i in 5: await get_tree().process_frame
	await Cli.save(v, file)

func _write(to: Node, text: String, at: Vector2, size: int, colour := Color("#d8cfba")) -> void:
	var l := Label.new()
	l.text = text
	l.position = at
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", colour)
	l.add_theme_constant_override("outline_size", 6)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, .7))
	to.add_child(l)
