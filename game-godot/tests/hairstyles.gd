extends Control
## Try on the portrait styles. Uses the same stage, materials and head builder as Appearance.
const GROUPS := [
	["windblown", "receding", "tight_curls", "split_fringe", "temple_plaits"],
	["coiled_bun", "wavy_bob", "side_braid", "braided_crown", "long_waves"],
	["horseshoe", "van_dyke", "whiskers", "single_plait", "split"],
]
const FACES := ["male", "female", "male"]
const ANGLES := [[-35, -46, 26, 19, -20], [-118, 26, 28, -53, 131], [19, 20, -34, 16, 8]]
const LONG := ["side_braid", "long_waves", "single_plait", "temple_plaits", "split"]
const COLOURS := ["dark brown", "grey", "white", "brown", "dark blond",
		"dark brown", "auburn", "brown", "blond", "chestnut",
		"grey", "dark brown", "auburn", "chestnut", "brown"]

class Portrait extends HeroStand:
	# Keep the empty-handed pose, with a collar for the hair to fall over.
	func _work(l: Dictionary) -> void:
		_shape.work(l, "woodland_druid" if l.face == "female" else "studded")
		_done.call_deferred(l)

var stand := Portrait.new()
var args := Cli.read()
var chosen := {}
var caption: Label
var buttons := {}
var swatches := {}
var clear_beard: Button
var dye := ""

func _ready() -> void:
	if not args.has("cards") and not args.has("review"):
		gallery()
		if args.has("shots"): await examples()
		return
	get_window().size = Vector2i(640, 640)
	add_child(stand)
	stand.size = Vector2(640, 640)
	stand.set_process(false)
	studio_light()
	await get_tree().process_frame
	if args.has("cards"): await cards()
	else: await render()
	stand.queue_free()
	Shelf.forget()
	await get_tree().process_frame
	await get_tree().process_frame
	get_tree().quit()

func studio_light() -> void:
	stand._stage.world.environment.background_color = Color("#282321")
	stand._stage.finish.corners = .38
	stand._stage.sun.light_energy = 2.08
	stand._stage.sun.directional_shadow_max_distance = 4
	stand._stage.sun.shadow_normal_bias = .35
	RenderingServer.global_shader_parameter_set("room_light", .30)
	RenderingServer.global_shader_parameter_set("own_light", Vector3(.26, .24, .24))
	var rim := DirectionalLight3D.new()
	rim.light_color = Color("#bdd9ed")
	rim.light_energy = .83
	rim.basis = Basis.looking_at(Vector3(-.84, -.36, .12))
	stand._view.add_child(rim)

func preset(group: int, id: String, face: String) -> Dictionary:
	var l := HeroLook.start("dwarf" if face == "dwarf" else "human", face)
	l.hair = id if group != 2 else "cropped"
	l.beard = id if group == 2 else null
	l.hair_colour = HeroLook.card().colours[COLOURS[group * 5 + GROUPS[group].find(id)]]
	if id == "tight_curls": l.skin = "#72442c"
	if id == "receding": l.sliders = {age = 1.0, face_full = .7}
	return l

func cards() -> void:
	# Save only the new library cards. The regular importer copies them into heroes/styles.
	var root := ProjectSettings.globalize_path("res://../workshop-3d/library/heads")
	for g in GROUPS.size():
		var kind := "beards" if g == 2 else "hair"
		for j in 5:
			var id: String = GROUPS[g][j]
			for face: String in HeroLook.card()[kind][id].faces:
				stand.show_look(preset(g, id, face))
				while stand.busy(): await get_tree().process_frame
				var scale_: float = HeroLook.card().faces[face].size
				var center := -.044 if id in LONG else (-.01 if g == 2 else .054)
				var width := .56 if id in ["single_plait", "side_braid"] else .51 if id in LONG else .39 if id in ["coiled_bun", "van_dyke"] else .365
				await pose(ANGLES[g][j], width * scale_, center * scale_)
				var image := stand._view.get_texture().get_image()
				image.resize(256, 256, Image.INTERPOLATE_LANCZOS)
				var path := root.path_join("%s/%s/%s.png" % [kind, id, face])
				if image.save_png(path) != OK: push_error(path)
			print(id)

func pose(angle: float, width: float, up: float) -> void:
	stand.actor.heading = HeroStand.FROM + deg_to_rad(angle)
	stand.actor.update(0)
	var target := Vector3(0, stand._eyes + up, 0)
	var dist := .5 * width / tan(deg_to_rad(stand._cam.fov / 2))
	stand._cam.position = target + Vector3(sin(HeroStand.FROM), .10, cos(HeroStand.FROM)) * dist
	stand._cam.look_at(target)
	for i in 3: await RenderingServer.frame_post_draw

func render() -> void:
	var out: String = args.get("out", "res://pictures")
	DirAccess.make_dir_recursive_absolute(out)
	for g in GROUPS.size():
		var sheet := Image.create_empty(1600, 960, false, Image.FORMAT_RGB8)
		for j in 5:
			var id: String = GROUPS[g][j]
			var l := preset(g, id, FACES[g])
			stand.show_look(l)
			while stand.busy(): await get_tree().process_frame
			var width := .44 if g == 2 else .40
			var center := -.012 if g == 2 else .044
			if id in LONG:
				width = .48 + stand._extra * 1.2
				center = -.45 * stand._extra
			for i in 3:
				await pose([18, -65, 139][i], width, center)
				var image := stand._view.get_texture().get_image()
				image.convert(Image.FORMAT_RGB8)
				image.resize(320, 320, Image.INTERPOLATE_LANCZOS)
				sheet.blit_rect(image, image.get_used_rect(), Vector2i(320 * j, 320 * i))
			print(id)
		sheet.save_jpg(out.path_join(["men.jpg", "women.jpg", "beards.jpg"][g]), .97)


# A standalone fitting room. It needs no server and never writes a character.
const CANVAS := Vector2(1640, 980)
var page: Control

func place(node: Control, x: float, y: float, w: float, h: float) -> void:
	page.add_child(node)
	node.position = Vector2(x, y)
	node.size = Vector2(w, h)

func resize_page() -> void:
	var scale_ := minf(size.x / CANVAS.x, size.y / CANVAS.y)
	page.scale = Vector2.ONE * scale_
	page.position = (size - CANVAS * scale_) / 2

func rule(x: int, y: int, width: int) -> void:
	var line := ColorRect.new()
	line.color = Ui.BORDER
	place(line, x, y, width, 1)

func gallery() -> void:
	page = Control.new()
	get_window().title = "Character creation"
	RenderingServer.set_default_clear_color(Color("#15120f"))
	page.theme = Ui.theme()
	add_child(page)
	page.size = CANVAS
	resized.connect(resize_page)
	resize_page()
	place(Ui.label("Character creation", 46, Ui.TEXT, Ui.display()), 45, 14, 640, 65)
	place(Ui.label("Hair and beard", 30, Ui.ACCENT, Ui.display()), 738, 27, 265, 50)
	rule(968, 55, 628)
	place(stand, 44, 100, 648, 684)
	stand.frame_hair = true
	stand.near = 1.0
	stand.near_to = 1.0
	studio_light()
	caption = Ui.label("", 30, Ui.TEXT, Ui.display())
	caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	place(caption, 48, 797, 640, 54)
	place(Ui.button("Turn left", "Left", stand.turn.bind(-.55)), 45, 872, 142, 50)
	place(Ui.button("Turn right", "Right", stand.turn.bind(.55)), 550, 872, 142, 50)
	var hint := Ui.label("Drag to turn  ·  Scroll to zoom", 20, Ui.SOFT)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	place(hint, 194, 882, 350, 36)
	for g in GROUPS.size():
		var y := 93 + 245 * g
		place(Ui.label(["Men’s hair", "Women’s hair", "Beards"][g], 25, Ui.TEXT, Ui.strong()), 738, y, 250, 36)
		var kind := "beards" if g == 2 else "hair"
		for j in 5:
			var id: String = GROUPS[g][j]
			var label: String = HeroLook.card()[kind][id].name
			var b := Ui.button(label, id, choose.bind(g, id))
			b.icon = load("res://heroes/styles/%s_%s_%s.png" % [kind, id, FACES[g]])
			b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
			b.vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
			b.expand_icon = true
			b.add_theme_font_size_override("font_size", 20)
			b.add_theme_constant_override("h_separation", 3)
			b.add_theme_stylebox_override("hover", Ui.box(Color("#3a2c20"), Ui.ACCENT, 5))
			b.add_theme_stylebox_override("pressed", Ui.box(Color("#503d27"), Ui.ACCENT, 5))
			buttons[id] = b
			place(b, 738 + 174 * j, y + 44, 161, 185)
	clear_beard = Ui.button("Clean-shaven", "Clean", choose.bind(2, ""), "small")
	place(clear_beard, 1458, 580, 136, 35)
	rule(738, 849, 858)
	place(Ui.label("Hair color", 25, Ui.TEXT, Ui.strong()), 738, 876, 176, 46)
	var colors: Dictionary = HeroLook.card().colours
	var index := 0
	for k: String in colors:
		var color: String = colors[k]
		var b := Ui.button("", k, recolor.bind(color), "", k.capitalize())
		b.tooltip_text = k.capitalize()
		for state: String in ["pressed", "hover"]:
			b.add_theme_stylebox_override(state, Ui.box(Color(color), Ui.TEXT, 0))
		swatches[color] = b
		place(b, 960 + index * 64, 879, 54, 40)
		index += 1
	choose(1, "braided_crown")

func choose(g: int, id: String) -> void:
	if g < 2:
		var beard: Variant = chosen.get("beard")
		chosen = preset(g, id, FACES[g])
		if g == 0: chosen.beard = beard
		stand.yaw = deg_to_rad(ANGLES[g][GROUPS[g].find(id)])
	else:
		if chosen.face != "male": chosen = preset(0, "windblown", "male")
		chosen.beard = id if id else null
		stand.yaw = .25
	tint(chosen.hair_colour if dye.is_empty() else dye)

func recolor(color: String) -> void:
	dye = color
	tint(color)

func tint(color: String) -> void:
	chosen.hair_colour = color
	stand.show_look(chosen)
	var c := HeroLook.card()
	caption.text = c.hair[chosen.hair].name
	if chosen.beard: caption.text += "  ·  " + c.beards[chosen.beard].name
	clear_beard.visible = chosen.beard != null
	for id: String in buttons:
		var on: bool = id == chosen.hair or id == chosen.beard
		var style := Ui.box(Color("#48341e") if on else Color("#211b16"), Ui.ACCENT if on else Color("#59452f"), 5)
		style.set_border_width_all(3 if on else 1)
		buttons[id].add_theme_stylebox_override("normal", style)
	for k: String in swatches:
		var style := Ui.box(Color(k), Ui.TEXT if k == color else Ui.BORDER, 0)
		style.set_border_width_all(3 if k == color else 1)
		swatches[k].add_theme_stylebox_override("normal", style)

func examples() -> void:
	for id: String in ["braided_crown", "temple_plaits", "single_plait", "side_braid"]:
		buttons[id].pressed.emit()
		while stand.busy(): await get_tree().process_frame
		await get_tree().create_timer(.75).timeout
		await Cli.save(get_viewport(), (args.shots as String).path_join(id + ".png"))
	stand.queue_free()
	await get_tree().process_frame
	get_tree().quit()
