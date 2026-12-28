extends Node3D
## Standalone art review. These are display arrangements on Land, with no server or combat session.
## Pieces are [model, x, z, degrees] in metres relative to the centre of the board.
const MAPS := [
	{title = "Keep ruins", site = "STRANGEHOLMS", light = "dusk", extent = 9.2, centre = 1.45, pieces = [
		["broken_arch", -.8, -2.35, -8], ["keep_corner", 3.4, -.35, -84],
		["fallen_wall", -3.1, .52, 48], ["ivy_pillar", -4.15, -2.6, 12],
		["berry_shrub", 1.65, 1.81, -10], ["mage", -.55, .4, 17]]},
	{title = "Desecrated row", site = "HOLLOWBECK", light = "morning", floor = "desecrated_row", extent = 6.8, pieces = [
		["sun_headstone", -2.3, -.55, 18], ["spire_headstone", -.34, -1.26, 4], ["split_headstone", 1.59, -.44, -15],
		["burnt_scrub", 2.67, -1.33, 22], ["lichen_cobble", -1.65, 1.42, 18],
		["briar_hedge", .82, 1.64, -12], ["mage", 3.3, 1.43, -30]]},
	{title = "Burial vault", site = "HOLLOWBECK", light = "room", floor = "crypt", extent = 7.6, centre = 1.2, pieces = [
		["barred_gate", -.25, -2.5, 0], ["empty_crypt_shelves", -3.3, -.93, 65],
		["tomb_shelf", -.3, 1.52, -9], ["urn_shelves", 2.93, -1.06, -45],
		["hand_lantern", .37, -.67, 45], ["mage", -1.3, -.17, 26]]},
	{title = "Mine entrance", site = "HOLLOWBECK", light = "room", floor = "m1", extent = 7.9, centre = 1.15, pieces = [
		["iron_door", -.2, -2.44, 0], ["braced_crate", -2.53, -.68, 11], ["ore_crate", -1.34, 1.28, 12],
		["stacked_crates", -3.26, 1.12, -6], ["mine_spoil", 3.14, -1.78, 70],
		["shored_spoil", 2.69, .03, -24], ["rail_spoil", 1.43, 2.31, 4], ["beacon_post", 1.16, -.58, 18]]},
	{title = "Grain store", site = "THE DROWNED MILL", light = "room", floor = "loft", extent = 7.6, centre = 1.48, pieces = [
		["ironbound_door", 0, -2.05, 0], ["ash_pillar", -2.66, -.98, 0], ["beacon_post", .43, .96, 42],
		["loft_sacks", 2.11, .13, -17], ["braced_crate", 2.97, -1.41, 12], ["mage", -1.54, 1.27, 38]]},
	{title = "Forest path", site = "GREYWOODS", light = "morning", extent = 13.4, centre = 2.85, pieces = [
		["pollard_oak", -4.18, -.95, 10], ["twin_birch", .34, -3.21, 8], ["windswept_pine", 4.65, -1.18, 30],
		["split_boulder", -.98, 2.26, 13], ["forked_menhir", 3.17, 1.78, 27], ["mage", 1.17, 2.15, -50]]},
	{title = "Reed banks", site = "TAVE MARSHES", light = "morning", extent = 6.8, pieces = [
		["cattails", -2.05, .18, 0], ["river_sedge", .16, 1.18, 30], ["golden_reeds", 2.22, -.31, 23],
		["lichen_cobble", -.65, -1.25, 16], ["burnt_scrub", -3.24, -1.33, 56], ["mage", 1.05, -1.43, -10]]},
	{title = "Coral gardens", site = "SMOKING BAY", light = "sea", extent = 9.6, centre = 2.63, pieces = [
		["fan_coral", -.39, .49, 18], ["staghorn_coral", 1.36, -.73, -13], ["cup_coral", 2.64, 1.11, -9],
		["viz_pillar", -2.09, -.96, 0], ["fan_coral", 3.38, -1.07, -17], ["staghorn_coral", -3.36, .94, 8],
		["cup_coral", -1.46, 1.21, 22], ["staghorn_coral", 3.67, .21, 24], ["cup_coral", .48, -.21, 16]]},
	{title = "Drift ice", site = "FROZEN COAST", light = "rain", extent = 7.2, pieces = [
		["ice_floe", .67, 1.68, 27], ["ice_spires", -2.77, -.41, 10], ["pressure_ridge", 2.18, -1.29, -16]]},
]
const FACE := preload("res://fonts/AlegreyaSans-Medium.ttf")
const HEAD := preload("res://fonts/AlegreyaSC-Bold.ttf")
const GOLD := Color("#e8bf7b")
const IVORY := Color("#f0e9d8")
const PANEL := Color("#111719ef")
var stage := Stage.new()
var land := Land.new(stage)
var display := Node3D.new()
var ui := CanvasLayer.new()
var menu := VBoxContainer.new()
var help := Label.new()
var actors: Array[Actor] = []
var keys: Array[String] = []
var page := 0
var focus := ""
var grid := true
var spin := false
var press := Vector2.ZERO
var dragged := false
var width := 240.0

func _ready() -> void:
	if DisplayServer.get_name() == "headless": get_window().size = Vector2i(1280, 720)
	add_child(stage)
	add_child(land)
	add_child(display)
	add_child(ui)
	ui.add_child(menu)
	ui.add_child(help)
	menu.add_theme_constant_override("separation", 3)
	help.add_theme_font_override("font", FACE)
	help.add_theme_color_override("font_color", IVORY)
	help.add_theme_stylebox_override("normal", _box(PANEL, 11, 6))
	help.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	help.mouse_filter = Control.MOUSE_FILTER_IGNORE
	get_viewport().size_changed.connect(_resize)
	var args := Cli.read()
	_show(int(args.get("map", 1)) - 1)
	if args.has("piece") and args.piece in keys: _inspect(args.piece)
	if args.has("check"): _check()
	elif args.has("shots"): _shots(args.shots, args.has("map"))

func _show(index: int) -> void:
	page = posmod(index, MAPS.size())
	var layout: Dictionary = MAPS[page]
	var water := []
	var side := 12
	for y in side:
		for x in side:
			if layout.title == "Drift ice" or (layout.title == "Reed banks" and y >= 6 + int(sin(x))):
				water.append({x = x, y = y})
	land.wish_time = layout.light
	land.forget()
	land.show_state({width = side, height = side, units = [], water_tiles = water,
		world = {location_art = layout.get("floor", ""), water_depth = "ankle"}})
	Stage.see_all(side, side)
	if layout.light == "sea":
		var layers: Texture2DArray = stage.ground_look.get_shader_parameter("albedo_layers")
		stage.ground_look.shader = preload("res://shaders/reef_floor.gdshader")
		stage.ground_look.set_shader_parameter("albedo_layers", layers)
	stage.ground_look.set_shader_parameter("grid", .22 if grid else 0.)
	keys.clear()
	for item: Array in layout.pieces:
		if item[0] != "mage" and not item[0] in keys: keys.append(item[0])
	_inspect("")

func _inspect(key: String) -> void:
	focus = key
	actors.clear()
	for child in display.get_children(): child.free()
	seed(104 + page)
	var layout: Dictionary = MAPS[page]
	var pieces: Array = layout.pieces if key.is_empty() else [[key, 0., 0., 0.]]
	for item: Array in pieces:
		var actor := Kinds.make(item[0])
		actor.position = Vector3(item[1], 0, item[2])
		actor.heading = deg_to_rad(item[3])
		display.add_child(actor)
		actor.update(0)
		actors.append(actor)
		var shadow := Stage.contact(clampf(actor.wide*.7, .45, 1.75))
		shadow.position += actor.position
		display.add_child(shadow)
		if Kinds.models.get(actor.kind, {}).get("points", {}).has("flame"):
			var lamp := Lamp.new(stage)
			display.add_child(lamp)
			lamp.position = actor.muzzle("flame")
	if not focus.is_empty() and layout.light == "room": stage.light("dusk")
	else: stage.light(layout.light)
	stage.finish.exposure = 1.95 if layout.light == "sea" else 1.36
	_frame()
	_menu()

func _frame() -> void:
	var layout: Dictionary = MAPS[page]
	var extent: float = layout.extent
	var centre := Vector3.UP * float(layout.get("centre", .84))
	if not focus.is_empty():
		var card: Dictionary = Kinds.models[focus]
		extent = maxf(card.height_m * 1.38 + card.width_m * .47, card.width_m * 1.52)
		var bounds := AABB()
		for mesh in (actors[0] as Model).meshes:
			bounds = bounds.merge(mesh.global_transform * mesh.get_aabb())
		centre = bounds.get_center()
	var screen := get_viewport().get_visible_rect().size
	width = clampf(screen.x*.184, 215., 290.)
	stage.aside = -(width+24)*.5 if ui.visible else 0.
	stage.target_to = centre-Vector3.UP*.035*extent
	stage.up = deg_to_rad(32 if focus.is_empty() else 22)
	stage.yaw_to = deg_to_rad(18 if focus.is_empty() else 27)
	stage.zoom_to = maxf(1., minf((screen.y-60)/extent, (screen.x+2*stage.aside-46)/(extent * (1.29 if focus.is_empty() else 1.))))
	stage.look(0)

func _resize() -> void:
	_frame()
	_menu()

func _box(colour: Color, horizontal: float, vertical: float) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = colour
	style.set_corner_radius_all(3)
	style.content_margin_left = horizontal
	style.content_margin_right = horizontal
	style.content_margin_top = vertical
	style.content_margin_bottom = vertical
	return style

func _label(words: String, size: int, colour: Color, title := false) -> void:
	var line := Label.new()
	line.text = words
	line.add_theme_font_override("font", HEAD if title else FACE)
	line.add_theme_font_size_override("font_size", size)
	line.add_theme_color_override("font_color", colour)
	line.add_theme_stylebox_override("normal", _box(PANEL, 13, 5))
	menu.add_child(line)

func _button(parent: Control, words: String, action: Callable, active := false) -> void:
	var b := Button.new()
	b.text = words
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT if parent == menu else HORIZONTAL_ALIGNMENT_CENTER
	b.add_theme_font_override("font", FACE)
	b.add_theme_font_size_override("font_size", 18 if get_viewport().get_visible_rect().size.y >= 700 else 15)
	b.add_theme_color_override("font_color", GOLD if active else IVORY)
	b.add_theme_stylebox_override("normal", _box(Color("#474134f8") if active else PANEL, 13, 5))
	for state in ["hover", "pressed"]: b.add_theme_stylebox_override(state, _box(Color("#63523b"), 13, 5))
	b.pressed.connect(action)
	parent.add_child(b)

func _menu() -> void:
	for child in menu.get_children():
		menu.remove_child(child)
		child.queue_free()
	var screen := get_viewport().get_visible_rect().size
	var layout: Dictionary = MAPS[page]
	menu.position = Vector2(18, 18)
	menu.size = Vector2(width, 0)
	_label("%02d / %02d    %s" % [page+1, MAPS.size(), layout.site], 14, GOLD)
	_label(layout.title, 22, IVORY, true)
	var row := HBoxContainer.new()
	menu.add_child(row)
	_button(row, "‹  Previous", _show.bind(page-1))
	_button(row, "Next  ›", _show.bind(page+1))
	menu.add_spacer(false).custom_minimum_size.y = 7
	_button(menu, "Whole map", _inspect.bind(""), focus.is_empty())
	for key in keys: _button(menu, Kinds.title(key), _inspect.bind(key), key == focus)
	if not focus.is_empty():
		var c: Dictionary = Kinds.models[focus]
		_label("%.2f m tall    ·    %.2f m wide" % [c.height_m, c.width_m], 16, GOLD)
	var tools := HBoxContainer.new()
	menu.add_child(tools)
	_button(tools, "Pause" if spin else "Orbit", _spin, spin)
	_button(tools, "Grid", _grid, grid)
	_button(tools, "Reset", _frame)
	help.text = "Drag to orbit     ·     Wheel to zoom     ·     Right-drag to pan     ·     Q / E to turn     ·     L for light     ·     H to hide controls"
	help.add_theme_font_size_override("font_size", 17 if screen.x >= 1150 else 14)
	help.reset_size()
	help.position = Vector2((screen.x-help.size.x)/2, screen.y-help.size.y-14)

func _grid() -> void:
	grid = not grid
	stage.ground_look.set_shader_parameter("grid", .22 if grid else 0.)
	_menu()

func _spin() -> void:
	spin = not spin
	_menu()

func _process(dt: float) -> void:
	if spin: stage.yaw_to += dt*.38
	stage.look(dt)
	for a in actors: a.update(dt)

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
		dragged = dragged or e.position.distance_to(press) > 4
		if dragged:
			stage.yaw_to -= e.relative.x*.008
			stage.up = clampf(stage.up+e.relative.y*.006, .085, 1.47)
			stage.yaw = stage.yaw_to
	elif e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		if e.pressed:
			var factor := 1.12 if e.button_index == MOUSE_BUTTON_WHEEL_UP else 1/1.12
			stage.zoom_to = clampf(stage.zoom_to*factor, 14., 3600.)
	elif e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			press = e.position
			dragged = false
		elif not dragged and focus.is_empty():
			var best := INF
			var key := ""
			for a in actors:
				if not a.kind in keys: continue
				var distance := stage.camera.unproject_position(a.position+Vector3.UP*a.tall*.46).distance_to(e.position)
				if distance < best and distance < stage.zoom*maxf(a.wide, a.tall)*.56:
					best = distance
					key = a.kind
			if key: _inspect(key)
	elif e is InputEventKey and e.pressed and not e.echo:
		match e.keycode:
			KEY_LEFT: _show(page-1)
			KEY_RIGHT: _show(page+1)
			KEY_ESCAPE: _inspect("")
			KEY_SPACE: _spin()
			KEY_G: _grid()
			KEY_H:
				ui.visible = not ui.visible
				stage.aside = -(width+24)*.5 if ui.visible else 0.
			KEY_R: _frame()
			KEY_L:
				var times := Stage.TIMES.keys()
				stage.light(times[(times.find(stage.time)+1)%times.size()])
			KEY_Q, KEY_E: stage.yaw_to += PI*.5*(-1 if e.keycode == KEY_Q else 1)
			_:
				if e.keycode >= KEY_1 and e.keycode <= KEY_9: _show(e.keycode-KEY_1)
	else:
		stage.steer(e)

func _check() -> void:
	var found := {}
	for i in MAPS.size():
		_show(i)
		for key in keys:
			if not Kinds.is_scenery(key) or not Kinds.shown_in_3d(key):
				push_error("Missing scenery model " + key)
				get_tree().quit(1)
				return
			_inspect(key)
			if actors.size() != 1 or not actors[0] is Model or (actors[0] as Model).meshes.is_empty():
				push_error("Failed to isolate " + key)
				get_tree().quit(1)
				return
			found[key] = true
			var turn := InputEventKey.new()
			turn.pressed = true
			turn.keycode = KEY_E
			var initial := stage.yaw_to
			_unhandled_input(turn)
			if not is_equal_approx(stage.yaw_to - initial, PI/2):
				get_tree().quit(1)
				return
		_inspect("")
		if actors.size() != MAPS[i].pieces.size():
			get_tree().quit(1)
			return
		await get_tree().process_frame
	print("Scenery review: %d models across %d maps" % [found.size(), MAPS.size()])
	get_tree().quit(0 if found.size() == 42 else 1)

func _shots(folder: String, single: bool) -> void:
	set_process(false)
	var first := page
	for i in range(first, first+1 if single else MAPS.size()):
		if not single: _show(i)
		var start := stage.yaw_to
		for j in 4:
			stage.yaw_to = start+j*PI/2
			stage.look(0)
			for tick in 4: await get_tree().process_frame
			await Cli.save(get_viewport(), folder.path_join("scenery_%02d_%d.jpg" % [i+1, j]))
	get_tree().quit()
