class_name LookPage extends RefCounted
## The step after the species: body, face, hair, beard and colors of the hero, with the figure beside it.  What there is to choose is in hero_look.gd; the look is kept in the draft of the hero.
const LEFT := 420.0
const RIGHT := Creator.WIDE - LEFT - 24
const TABS := [["body", "Body"], ["face", "Face"], ["hair", "Hair"], ["beard", "Beard"], ["colours", "Colors"]]
const HEAD := ["face", "hair", "beard"]      ## seen from close by
const MOST := 80      ## steps back
var creator: Creator
var tab := "body"
var stand: HeroStand
var _before: Array[Dictionary] = []
var _last := ""      # what was changed last, and when: a slider that is being moved is one step
var _when := 0
var _undo: Button

func _init(creator_: Creator) -> void: creator = creator_

func look() -> Dictionary: return creator.d.draft.look
func species() -> String: return creator.d.draft.species_id
func size() -> String: return str(creator.d.draft.get("size", "medium"))
func lineage() -> Variant: return creator.d.draft.get("lineage")

## The sheet is about to be cleared: the figure stays.
func rescue() -> void: if stand and stand.get_parent(): stand.get_parent().remove_child(stand)
func leave() -> void:
	rescue()
	if stand: stand.queue_free()
	stand = null
	_before.clear()
	_last = ""
	Shelf.forget()

func draw(v: Container) -> void:
	if stand == null:
		stand = HeroStand.new()
		stand.undo.connect(back)
		stand.near_to = 1.0 if tab in HEAD else 0.0
		stand.near = stand.near_to
	var two := Ui.row(24)
	two.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(two)
	var left := Ui.column(8)
	left.custom_minimum_size.x = LEFT
	stand.custom_minimum_size = Vector2(LEFT, 560)
	stand.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left.add_child(stand)
	var line := Ui.row(8)
	line.alignment = BoxContainer.ALIGNMENT_CENTER
	for b: Array in [["⟲", "LookLeft", func() -> void: stand.turn(-.6), "Turn left"], ["⟳", "LookRight", func() -> void: stand.turn(.6), "Turn right"], ["Whole figure", "LookWhole", func() -> void: stand.near_to = 0, ""], ["Head", "LookHead", func() -> void: stand.near_to = 1, ""]]:
		var x := Ui.button(b[0], b[1], b[2], "small", b[3])
		x.set_meta("group", "stand")
		if b[3]: x.add_theme_font_size_override("font_size", 26)
		line.add_child(x)
	left.add_child(line)
	var how := Ui.words("Drag to turn, or press Q and E. Scroll to move closer.", LEFT, 16, Creator.NOTE)
	how.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	left.add_child(how)
	two.add_child(left)
	var right := Ui.column(12)
	right.custom_minimum_size.x = RIGHT
	two.add_child(right)
	if not creator.d.draft.get("look") is Dictionary:
		right.add_child(Ui.words(("On the map, this species keeps the figure of its portrait." if HeroLook.card() else "This copy of the game has no bodies to choose from. On the map, your hero has the figure of the portrait.") + " You choose the portrait on the Confirm step.", RIGHT, 20, Color("#E2D6BC")))
		line.get_child(3).visible = false
		_show_portrait()
		return
	stand.modulate.a = 1
	stand.frame_hair = tab in ["hair", "beard"]
	stand.show_look(look(), species(), size())
	var tabs := Ui.row(8)
	tabs.accessibility_name = "Part"
	for t: Array in TABS:
		var b := Ui.choice(t[1], "Look_" + t[0], t[0] == tab, func() -> void:
			tab = t[0]
			if tab in HEAD: stand.near_to = 1
			elif tab == "body": stand.near_to = 0
			creator.menus.draw())
		_as_choice(b, t[0] == tab, "look_tabs", t[0])
		if t[0] == tab: b.set_meta("home", true)
		b.custom_minimum_size = Vector2(110, 44)
		b.add_theme_font_size_override("font_size", 20)
		tabs.add_child(b)
	right.add_child(tabs)
	var page := Ui.column(12)
	page.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(page)
	call("_" + tab, page)
	var end := Ui.row(8, true)
	end.custom_minimum_size.x = RIGHT
	var part: String = TABS.filter(func(t: Array) -> bool: return t[0] == tab)[0][1]
	end.add_child(Ui.button("Random " + part.to_lower(), "LookChance", func() -> void: change(HeroLook.chance(look(), tab, species())), "small"))
	end.add_child(Ui.button("Random everything", "LookChanceAll", func() -> void:
		var l := HeroLook.start(species(), HeroLook.bodies(species()).pick_random(), lineage())
		for t: Array in TABS: l = HeroLook.chance(l, t[0], species())
		change(l), "small"))
	if tab == "face": end.add_child(Ui.button("Reset face", "LookReset", func() -> void: change(look().merged({sliders = HeroLook.base_sliders(species())}, true)), "small"))
	_undo = Ui.button("Undo", "LookUndo", back, "small")
	_undo.tooltip_text = "Ctrl+Z"
	_undo.disabled = _before.is_empty()
	end.add_child(_undo)
	right.add_child(end)

## Which portrait is chosen, or would be suggested for the hero as it is now, the server knows.
func _show_portrait() -> void:
	stand.modulate.a = 0.0 if stand.actor == null or stand.actor is HeroModel else 1.0
	var a := await creator.menus.link.ask(HTTPClient.METHOD_POST, "/characters/preview", creator.d.hero(), 10)
	if stand == null or not stand.is_inside_tree() or creator.d.draft.get("look") is Dictionary: return
	if not a.ok or not Kinds.models.has(a.data.record.kind): return
	stand.show_kind(a.data.record.kind)
	stand.near_to = 0
	stand.modulate.a = 1

# ---------------------------------------------------------------- changes
func _remember(what: String) -> void:
	var now := Time.get_ticks_msec()
	if what == "" or what != _last or now - _when > 1200:
		_before.append(look().duplicate(true))
		if _before.size() > MOST: _before.pop_front()
	_last = what
	_when = now
	if is_instance_valid(_undo): _undo.disabled = false

func _take(l: Dictionary) -> void:
	creator.d.patch({look = l})
	stand.show_look(l, species(), size())
	creator.menus.keep()

## Another choice: the page is drawn anew.
func change(l: Dictionary) -> void:
	_remember("")
	_take(l)
	creator.menus.draw()

## A slider or a color that is being moved.
func move(what: String, l: Dictionary) -> void:
	_remember(what)
	_take(l)

func back() -> void:
	if _before.is_empty(): return
	_last = ""
	_take(_before.pop_back())
	creator.menus.draw()

func _with(k: String, to: Variant) -> Dictionary: return look().merged({k: to}, true)

# ---------------------------------------------------------------- the pages
static func _as_choice(b: BaseButton, on: bool, group: String, id: Variant) -> void:
	b.toggle_mode = true
	b.set_pressed_no_signal(on)
	b.toggled.connect(func(_x: bool) -> void: b.set_pressed_no_signal(on))
	b.set_meta("group", group)
	b.set_meta("pick", id)
	b.set_meta("on", on)

func _title(into: Container, text: String) -> void: into.add_child(Ui.label(text, 20, Ui.ACCENT, Ui.strong()))

func _pick(into: Container, title: String, group: String, all: Dictionary, now: Variant, choose: Callable) -> void:
	_title(into, title)
	var line := Ui.row(8, true)
	line.accessibility_name = title
	line.custom_minimum_size.x = RIGHT
	for id: String in all:
		var b := Ui.choice(all[id], "Pick_%s_%s" % [group, id], id == now, func() -> void: if id != now: choose.call(id))
		_as_choice(b, id == now, group, id)
		b.custom_minimum_size = Vector2(110, 44)
		b.add_theme_font_size_override("font_size", 19)
		line.add_child(b)
	into.add_child(line)

## Compact single-row picker for Face options (Face, Markings/Scars, Tusks, Horns) so all 27 sliders fit without vertical scroll at 1920x1080.
func _pick_inline(into: Container, title: String, group: String, all: Dictionary, now: Variant, choose: Callable) -> void:
	var outer := Ui.row(8)
	var lbl := Ui.label(title, 18, Ui.ACCENT, Ui.strong())
	lbl.custom_minimum_size.x = 84
	lbl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	outer.add_child(lbl)
	var line := Ui.row(5, true)
	line.accessibility_name = title
	line.custom_minimum_size.x = RIGHT - 92
	for id: String in all:
		var b := Ui.choice(all[id], "Pick_%s_%s" % [group, id], id == now, func() -> void: if id != now: choose.call(id))
		_as_choice(b, id == now, group, id)
		b.custom_minimum_size = Vector2(0, 32)
		b.add_theme_font_size_override("font_size", 15)
		for st: String in ["normal", "hover", "pressed"]:
			var sb := (b.get_theme_stylebox(st) as StyleBoxFlat).duplicate() as StyleBoxFlat
			sb.content_margin_left = 9
			sb.content_margin_right = 9
			sb.content_margin_top = 3
			sb.content_margin_bottom = 3
			b.add_theme_stylebox_override(st, sb)
		line.add_child(b)
	outer.add_child(line)
	into.add_child(outer)

## A slider with its name before it, and behind it which way it was moved.
func _slide(id: String, title: String, lo: String, hi: String, now: float, least: float, says: Callable, moved: Callable, wide: float, group: String, tall_px := 30.0) -> Control:
	var line := Ui.row(8)
	var l := Ui.label(title, 17 if tall_px < 28 else 18, Ui.TEXT)
	l.custom_minimum_size.x = 104
	line.add_child(l)
	var s := HSlider.new()
	s.name = "Slide_" + id
	s.min_value = least
	s.max_value = 1
	s.step = .02
	s.value = now
	s.scrollable = false
	s.custom_minimum_size = Vector2(wide - 104 - 84 - 16, tall_px)
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.accessibility_name = "%s, from %s to %s" % [title, lo, hi]
	s.tooltip_text = "%s – %s" % [lo, hi]
	s.set_meta("group", group)
	var word := Ui.label(says.call(now), 15 if tall_px < 28 else 16, Creator.NOTE)
	word.custom_minimum_size.x = 84
	s.value_changed.connect(func(x: float) -> void:
		if absf(x) < .035 and x != 0:
			s.value = 0      # the middle is easy to find again
			return
		word.text = says.call(x)
		moved.call(x))
	s.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.double_click and e.button_index == MOUSE_BUTTON_LEFT:
			s.accept_event()
			s.set_value.call_deferred(0)
		elif e is InputEventKey and e.pressed and e.keycode in [KEY_LEFT, KEY_RIGHT]:
			s.accept_event()
			s.value = snappedf(s.value + (.1 if e.keycode == KEY_RIGHT else -.1), .1))
	line.add_child(s)
	line.add_child(word)
	return line

static func _word(lo: String, hi: String) -> Callable: return func(x: float) -> String: return "" if absf(x) < .01 else hi if x > 0 else lo

func _body(v: Container) -> void:
	var names := {}
	for b: String in HeroLook.bodies(species()): names[b] = HeroLook.BODY_NAMES.get(b, HeroLook.card().faces[b].name)
	if names.size() > 1: _pick(v, "Body", "look_body", names, look().body, func(id: String) -> void: change(HeroLook.other_body(look(), species(), id, lineage())))
	_title(v, "Size")
	v.add_child(_slide("height", "Height", "short", "tall", look().height, -1, func(x: float) -> String: return "%d cm" % HeroLook.centimetres(_with("height", x), species(), size()), func(x: float) -> void: move("height", _with("height", x)), 560, "look_size"))
	v.add_child(_slide("build", "Build", "slender", "strong", look().build, -1, _word("slender", "strong"), func(x: float) -> void: move("build", _with("build", x)), 560, "look_size"))
	v.add_child(Ui.words("Height and build do not change your stats.", RIGHT, 18, Creator.NOTE))

func _face(v: Container) -> void:
	v.add_theme_constant_override("separation", 6)
	var c := HeroLook.card()
	var names := {}
	for f: String in c.faces: names[f] = c.faces[f].name
	_pick_inline(v, "Face", "look_face", names, look().face, func(id: String) -> void: change(HeroLook.clean(_with("face", id))))
	var mks := HeroLook.markings_for(species())
	if not mks.is_empty():
		var m_title := "Scars" if species() == "orc" else "Markings"
		var m_opts := {"": "None"}
		for k: String in mks: m_opts[k] = c.markings[k].name
		var now_m: String = str(look().get("markings", "")) if look().get("markings") is String else ""
		_pick_inline(v, m_title, "look_markings", m_opts, now_m, func(id: String) -> void:
			var next := look().duplicate(true)
			if id == "":
				next.erase("markings")
				next.erase("marking_colour")
			else:
				next.markings = id
				if not next.has("marking_colour"): next.marking_colour = "#9a8678" if species() == "orc" else "#2c2e32"
			change(next))
	if HeroLook.has_tusks(species()):
		var t_cat: Dictionary = c.get("attachments", {}).get("tusks", {})
		if not t_cat.is_empty():
			var t_opts := {"": "None"}
			for k: String in t_cat: t_opts[k] = t_cat[k].name
			var now_t: String = str(look().get("tusks", "")) if look().get("tusks") is String else ""
			_pick_inline(v, "Tusks", "look_tusks", t_opts, now_t, func(id: String) -> void:
				var next := look().duplicate(true)
				if id == "": next.erase("tusks")
				else: next.tusks = id
				change(next))
	if HeroLook.has_horns(species()):
		var h_cat: Dictionary = c.get("attachments", {}).get("horns", {})
		if not h_cat.is_empty():
			var h_opts := {"": "None"}
			for k: String in h_cat: h_opts[k] = h_cat[k].name
			var now_h: String = str(look().get("horns", "")) if look().get("horns") is String else ""
			_pick_inline(v, "Horns", "look_horns", h_opts, now_h, func(id: String) -> void:
				var next := look().duplicate(true)
				if id == "":
					next.erase("horns")
					next.erase("horn_colour")
				else:
					next.horns = id
					if not next.has("horn_colour"): next.horn_colour = "#2c2a2e"
				change(next))
	var two := Ui.row(24)
	v.add_child(two)
	var columns := [Ui.column(1), Ui.column(1)]
	for x: Control in columns: two.add_child(x)
	var group := ""
	for k: String in c.sliders:
		var s: Dictionary = c.sliders[k]
		var into: Container = columns[0 if s.group in ["Face", "Eyes and brows", "Ears"] else 1]
		if s.group != group:
			group = s.group
			into.add_child(Ui.label(group, 17, Ui.ACCENT, Ui.strong()))
		into.add_child(_slide(k, s.name, s.lo, s.hi, look().sliders.get(k, 0.0), 0 if s.get("one_way") else -1, _word(s.lo, s.hi), func(x: float) -> void:
			var all: Dictionary = look().sliders.duplicate()
			if x: all[k] = x
			else: all.erase(k)
			move(k, _with("sliders", all)), (RIGHT - 24) / 2, "slide_" + group.to_snake_case(), 25.0))      # Tab goes from one part of the face to the next

func _hair(v: Container) -> void: _styles(v, "Hair", "hair", "hair")

func _beard(v: Container) -> void:
	if HeroLook.card().faces[look().face].beards: _styles(v, "Beard", "beard", "beards")
	else: v.add_child(Ui.words("There is no beard for this face.", RIGHT, 18, Creator.NOTE))

## All ways to wear hair or a beard, with a picture on the face that is chosen.
func _styles(v: Container, title: String, part: String, kind: String) -> void:
	var all: Dictionary = HeroLook.card()[kind]
	_title(v, title)
	var grid := GridContainer.new()
	grid.columns = 8      # five rows for the 33 cuts and None
	grid.accessibility_name = title
	for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 6)
	var now: Variant = look().get(part)
	for id: Variant in [null] + all.keys():
		var b := Style.new("None" if id == null else all[id].name, null if id == null else load("res://heroes/styles/%s_%s_%s.png" % [kind, id, look().face]), id == now, func() -> void: if id != now: change(_with(part, id)))
		b.name = "Pick_look_%s_%s" % [part, id if id else "none"]
		_as_choice(b, id == now, "look_" + part, id)
		grid.add_child(b)
	v.add_child(grid)

func _colours(v: Container) -> void:
	var hair := {}
	for k: String in HeroLook.card().colours: hair[(k.left(1).to_upper() + k.substr(1)).replace("Grey", "Gray")] = HeroLook.card().colours[k]
	if species() == "tiefling":
		var now_es := "solid" if look().get("eye_style") == "solid" else "standard"
		_pick(v, "Eye style", "look_eye_style", {solid = "Solid", standard = "Standard"}, now_es, func(id: String) -> void:
			var next := look().duplicate(true)
			if id == "solid":
				next.eye_style = "solid"
				if not next.eyes in HeroLook.SOLID_EYES.values(): next.eyes = "#d4a63a"
			else:
				next.erase("eye_style")
				if not next.eyes in HeroLook.EYES.values(): next.eyes = "#6b4224"
			change(next))
	var rows := [["Skin", "skin", HeroLook.skins_for(species())], ["Eyes", "eyes", HeroLook.eyes_for(species(), look().get("eye_style") == "solid")], ["Hair", "hair_colour", hair]]
	if not HeroLook.markings_for(species()).is_empty() and look().get("markings") is String:
		rows.append(["Scar color" if species() == "orc" else "Marking color", "marking_colour", HeroLook.marking_colours_for(species())])
	if HeroLook.has_horns(species()) and look().get("horns") is String:
		rows.append(["Horn color", "horn_colour", HeroLook.HORN_COLOURS])
	for part: Array in rows:
		var now: String = str(look().get(part[1], part[2].values()[0]))
		_title(v, part[0])
		var line := Ui.row(8, true)
		line.accessibility_name = part[0]
		line.custom_minimum_size.x = RIGHT
		for n: String in part[2]:
			var on: bool = part[2][n] == now
			var b := Swatch.new(n, Color(part[2][n]), on, func() -> void: if not on: change(_with(part[1], part[2][n])))
			b.name = "Pick_look_%s_%s" % [part[1], n.to_snake_case()]
			_as_choice(b, on, "look_" + part[1], part[2][n])
			line.add_child(b)
		var own := ColorPickerButton.new()
		own.name = "Own_" + part[1]
		own.color = Color(now)
		own.edit_alpha = false
		own.custom_minimum_size = Vector2(96, 48)
		own.accessibility_name = "%s: own color" % part[0]
		own.tooltip_text = "Own color"
		own.set_meta("group", "look_" + part[1])
		own.set_meta("on", not now in part[2].values())
		var p := own.get_picker()
		for k: String in ["sampler_visible", "presets_visible", "color_modes_visible", "sliders_visible", "can_add_swatches"]: p.set(k, false)
		var name_ := Ui.label("", 17, Creator.NOTE)
		var write := func(c: String) -> void: name_.text = HeroLook.named(part[2], c)
		own.color_changed.connect(func(c: Color) -> void:
			move(part[1], _with(part[1], "#" + c.to_html(false)))
			write.call("#" + c.to_html(false)))
		own.popup_closed.connect(func() -> void: if look()[part[1]] != now: creator.menus.draw.call_deferred())      # not while the window is closing
		line.add_child(own)
		v.add_child(line)
		write.call(now)
		v.add_child(name_)

## A way to wear hair or beard, with its picture.
class Style extends Button:
	var label: String
	var picture: Texture2D
	var on: bool
	func _init(label_: String, picture_: Texture2D, on_: bool, press: Callable) -> void:
		label = label_
		picture = picture_
		on = on_
		accessibility_name = label
		tooltip_text = label
		custom_minimum_size = Vector2(86, 105)
		pressed.connect(press)
		for k: String in ["normal", "hover", "pressed"]: add_theme_stylebox_override(k, Ui.box(Color("#3B2A13") if on else Color("#181410") if k == "normal" else Color("#2A2119"), Ui.ACCENT if on else Color("#4A3D2F") if k == "normal" else Color("#8D7348"), 0))
	func _draw() -> void:
		if picture: draw_texture_rect(picture, Rect2(9, 4, size.x - 18, size.x - 18), false)
		else:
			var m := Vector2(size.x / 2, size.x / 2 - 5)
			draw_arc(m, 20, 0, TAU, 48, Ui.DIM, 3, true)
			draw_line(m + Vector2(14, -14), m + Vector2(-14, 14), Ui.DIM, 3, true)
		var p := TextParagraph.new()
		p.width = size.x - 6
		p.max_lines_visible = 2
		p.text_overrun_behavior = TextServer.OVERRUN_TRIM_WORD_ELLIPSIS
		p.alignment = HORIZONTAL_ALIGNMENT_CENTER
		p.line_spacing = -4
		var short_label := "Shoulder length" if label == "Loose, shoulder-length" else label
		p.add_string(short_label, Ui.strong() if on else Ui.plain(), 14)
		p.draw(get_canvas_item(), Vector2(3, size.x - 14 + (36 - minf(p.get_size().y, 36)) / 2), Color("#F4E6C6") if on else Color("#C5B291"))

class Swatch extends Button:
	var colour: Color
	var on: bool
	func _init(label: String, colour_: Color, on_: bool, press: Callable) -> void:
		colour = colour_
		on = on_
		accessibility_name = label
		tooltip_text = label
		custom_minimum_size = Vector2(48, 48)
		pressed.connect(press)
		for k: String in ["normal", "hover", "pressed"]: add_theme_stylebox_override(k, Ui.box(Color("#181410"), Ui.ACCENT if on else Color("#4A3D2F") if k == "normal" else Color("#8D7348"), 0))
	func _draw() -> void:
		draw_rect(Rect2(6, 6, size.x - 12, size.y - 12), colour)
		if on: draw_rect(Rect2(3, 3, size.x - 6, size.y - 6), Ui.ACCENT, false, 2)
