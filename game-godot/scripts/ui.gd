class_name Ui
## The look of panels and buttons: dark iron and parchment, colours of map-visualizer/app/globals.css.
const PANEL := Color(42 / 255.0, 31 / 255.0, 22 / 255.0, .93)
const DEEP := Color(28 / 255.0, 20 / 255.0, 14 / 255.0, .96)
const BORDER := Color("#765C3D")
const STRONG := Color("#9E7C50")
const ACCENT := Color("#C9A24A")
const THREAT := Color("#B8492F")
const MOVE := Color("#A9C2CC")
const HEAL := Color("#8DB07A")
const TEXT := Color("#F0E4CA")
const SOFT := Color("#C5B291")
const DIM := Color("#6B6151")
const HURT := Color("#D0503A")
const MISS := Color("#9C8F76")

static var _fonts := {}

## The fonts of the browser version lie in fonts/, with their licence.  If they are missing, one of the system stands in.
static func _font(file: String, names: PackedStringArray, weight: int) -> Font:
	if not _fonts.has(file):
		if ResourceLoader.exists("res://fonts/" + file): _fonts[file] = load("res://fonts/" + file)
		else:
			var f := SystemFont.new()
			f.font_names = names
			f.font_weight = weight
			_fonts[file] = f
	return _fonts[file]
static func display() -> Font: return _font("AlegreyaSC-Bold.ttf", ["Alegreya SC", "Constantia", "Georgia", "serif"], 700)
static func plain() -> Font: return _font("AlegreyaSans-Medium.ttf", ["Alegreya Sans", "Candara", "Segoe UI", "sans-serif"], 500)
static func strong() -> Font: return _font("AlegreyaSans-Bold.ttf", ["Alegreya Sans", "Candara", "Segoe UI", "sans-serif"], 700)

static func box(fill: Color, border: Color, pad := 10, shadow := 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = border
	s.set_border_width_all(1)
	s.set_corner_radius_all(2)
	s.set_content_margin_all(pad)
	s.content_margin_top = pad * .7
	s.content_margin_bottom = pad * .7
	s.shadow_color = Color(.03, .024, .02, .5)
	s.shadow_size = shadow
	return s

static var _theme: Theme
static func theme() -> Theme:
	if _theme: return _theme
	var t := Theme.new()
	t.default_font = plain()
	t.default_font_size = 18
	t.set_color("font_color", "Label", TEXT)
	t.set_stylebox("panel", "PanelContainer", box(PANEL, BORDER, 14, 10))
	t.set_stylebox("normal", "Button", box(Color(PANEL, .96), BORDER, 12))
	t.set_stylebox("hover", "Button", box(Color("#3A2B1D"), ACCENT, 12))
	t.set_stylebox("pressed", "Button", box(Color("#4B381B"), ACCENT, 12))
	t.set_stylebox("disabled", "Button", box(Color(DEEP, .7), Color("#4A3D2F"), 12))
	for k: String in ["Button", "HSlider", "LineEdit", "ScrollContainer", "RichTextLabel", "CheckBox"]: t.set_stylebox("focus", k, focus())
	t.set_color("font_color", "Button", TEXT)
	t.set_color("font_focus_color", "Button", Color("#F4E9CE"))
	t.set_color("font_hover_color", "Button", Color("#F4E9CE"))
	t.set_color("font_pressed_color", "Button", Color("#F4E6C6"))
	t.set_color("font_hover_pressed_color", "Button", Color("#F4E6C6"))
	t.set_color("font_disabled_color", "Button", DIM)
	t.set_stylebox("panel", "TooltipPanel", box(DEEP, STRONG, 12))
	t.set_color("font_color", "TooltipLabel", TEXT)
	t.set_font_size("font_size", "TooltipLabel", 17)
	t.set_stylebox("normal", "LineEdit", box(Color("#120E0B"), BORDER, 8))
	t.set_color("font_color", "LineEdit", TEXT)
	t.set_color("caret_color", "LineEdit", ACCENT)
	t.set_color("selection_color", "LineEdit", Color("#5A4320"))
	var line := box(Color("#120E0B"), Color("#4A3D2F"), 0)
	line.content_margin_top = 3
	line.content_margin_bottom = 3
	t.set_stylebox("slider", "HSlider", line)
	for k: String in ["grabber_area", "grabber_area_highlight"]:
		var full := box(Color("#8B6E30"), Color("#8B6E30"), 0)
		full.content_margin_top = 3
		full.content_margin_bottom = 3
		t.set_stylebox(k, "HSlider", full)
	t.set_icon("grabber", "HSlider", drawn("<circle cx='12' cy='12' r='8' fill='#E2BD66' stroke='#120E0B' stroke-width='2'/>"))
	t.set_icon("grabber_highlight", "HSlider", drawn("<circle cx='12' cy='12' r='9' fill='#F6EBCF' stroke='#120E0B' stroke-width='2'/>"))
	var square := "<rect x='3' y='3' width='18' height='18' rx='2' fill='#120E0B' stroke='#A88B58' stroke-width='1.6'/>"
	for k: String in ["unchecked", "unchecked_disabled"]: t.set_icon(k, "CheckBox", drawn(square))
	for k: String in ["checked", "checked_disabled"]: t.set_icon(k, "CheckBox", drawn(square + "<path d='M7 12.5 L10.7 16 L17 8' fill='none' stroke='#E2BD66' stroke-width='2.8'/>"))
	t.set_constant("h_separation", "CheckBox", 9)
	for k: String in ["VScrollBar", "HScrollBar"]:
		var way := box(Color("#120E0B"), Color("#120E0B"), 0)
		way.set_content_margin_all(5)
		t.set_stylebox("scroll", k, way)
		for g: String in ["grabber", "grabber_highlight", "grabber_pressed"]: t.set_stylebox(g, k, box(BORDER if g == "grabber" else ACCENT, BORDER, 0))
	_theme = t
	return t

## A small sign from a few lines of SVG on 24 x 24, sharp in every size of the window.
static func drawn(svg: String) -> Texture2D:
	var i := Image.new()
	i.load_svg_from_string("<svg xmlns='http://www.w3.org/2000/svg' width='24' height='24'>%s</svg>" % svg, 4)
	var t := ImageTexture.create_from_image(i)
	t.set_size_override(Vector2i(24, 24))
	return t

## Where the keyboard is: a light line around it, a little outside, so that it also shows on gold and rust.
static func focus() -> StyleBoxFlat:
	var f := StyleBoxFlat.new()
	f.draw_center = false
	f.border_color = Color("#F6EBCF")
	f.set_border_width_all(2)
	f.set_corner_radius_all(3)
	f.set_expand_margin_all(3)
	f.shadow_color = Color(.03, .024, .02, .8)
	f.shadow_size = 2
	return f

static func label(text: String, size := 18, colour := TEXT, font: Font = null) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", colour)
	if font: l.add_theme_font_override("font", font)
	return l

## says: what a screen reader calls it, where the text alone is not enough.
static func button(text: String, name_: String, press: Callable, kind := "", says := "") -> Button:
	var b := Button.new()
	b.text = text
	b.name = name_.validate_node_name()
	b.accessibility_name = says if says else text
	if press.is_valid(): b.pressed.connect(press)
	if kind == "gold" or kind == "rust":
		var gold := kind == "gold"
		b.add_theme_font_override("font", display())
		b.add_theme_font_size_override("font_size", 20)
		_boxes(b, 16, [Color("#3C2C16") if gold else Color("#5A2418"), ACCENT if gold else THREAT], [Color("#54401F") if gold else Color("#7A3020"), Color("#E2BD66") if gold else Color("#DB6A4C")])
	elif kind == "small":
		b.add_theme_font_size_override("font_size", 16)
		_boxes(b, 9, [Color("#181410"), Color("#4A3D2F")], [Color("#3A2B1D"), ACCENT])
	return b

## The four looks of a button with the same room around the letters, so that nothing moves when it changes.
static func _boxes(b: Button, side: float, usual: Array, over: Array) -> void:
	b.add_theme_stylebox_override("normal", box(usual[0], usual[1], side))
	b.add_theme_stylebox_override("hover", box(over[0], over[1], side))
	b.add_theme_stylebox_override("pressed", box(Color("#4B381B"), ACCENT, side))
	b.add_theme_stylebox_override("disabled", box(Color(DEEP, .7), Color("#4A3D2F"), side))

static func close_button(name_: String, press: Callable, says: String) -> Button:
	var b := button("", name_, press, "small", says)
	b.icon = drawn("<path d='M6 6 L18 18 M18 6 L6 18' stroke='#EDE5D2' stroke-width='2.2' fill='none'/>")
	b.tooltip_text = says
	return b

## A button that is one of several to choose from, and whether it is the one.
static func choice(text: String, name_: String, on: bool, press: Callable, says := "") -> Button:
	var b := button(text, name_, press, "small", says)
	mark(b, on)
	return b
static func mark(b: Button, on: bool) -> void:
	b.set_meta("on", on)
	if not on: return
	for k: String in ["normal", "hover", "disabled"]: b.add_theme_stylebox_override(k, box(Color("#4B381B"), ACCENT, 9))
	b.add_theme_color_override("font_color", Color("#F4E6C6"))

static func chip(text: String, colours := ["#5E5245", "#1E1A16", "#D2C5AC"], size := 15) -> Label:      # border, ground, letters
	var l := label(text, size, Color(colours[2]), strong())
	var s := box(Color(colours[1]), Color(colours[0]), 7)
	s.content_margin_top = 1
	s.content_margin_bottom = 2
	l.add_theme_stylebox_override("normal", s)
	return l

## A text that breaks into lines at this width.
static func words(text: String, wide: float, size := 17, colour := Color("#D9CDB1")) -> Label:
	var l := label(text, size, colour)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = wide
	return l

## A button over the whole width that unfolds what belongs to it.
static func fold(text: String, name_: String, open: bool, press: Callable) -> Button:
	var b := button(text, name_, press, "small")
	b.toggle_mode = true
	b.set_pressed_no_signal(open)
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.icon = drawn("<path d='%s' fill='#C5B291'/>" % ("M5 9 L19 9 L12 17 Z" if open else "M9 5 L17 12 L9 19 Z"))
	b.add_theme_constant_override("icon_max_width", 15)
	b.add_theme_font_size_override("font_size", 18)
	return b

static func row(gap := 8, wrap := false) -> Container:
	if wrap:
		var f := HFlowContainer.new()
		f.add_theme_constant_override("h_separation", gap)
		f.add_theme_constant_override("v_separation", mini(gap, 7))
		f.mouse_filter = Control.MOUSE_FILTER_IGNORE
		return f
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", gap)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return h
static func column(gap := 6) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", gap)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return v

## Lists roll to what gets the keyboard, but only when it is used: under the mouse a card that is half in sight would slip away between press and release, and the click be lost.
static func follow(n: Node, on: bool) -> void: for s: ScrollContainer in n.find_children("*", "ScrollContainer", true, false): s.follow_focus = on

## Lists keep their place when they are drawn anew.  Containers find their size a little later, but still before the next picture.
static func scroll_back(s: ScrollContainer, y: int, tries := 60) -> void:
	if not is_instance_valid(s): return
	s.scroll_vertical = y
	if s.scroll_vertical != y and tries > 0: scroll_back.call_deferred(s, y, tries - 1)

static func clear(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()

## Writes one line into a control that draws itself; what does not fit ends in "…".
static func write(on: CanvasItem, text: String, at: Vector2, wide: float, size: int, colour: Color, font: Font = null, middle := false) -> void:
	var l := TextLine.new()
	l.add_string(Metric.of(text), font if font else plain(), size)
	l.width = wide
	l.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	l.alignment = HORIZONTAL_ALIGNMENT_CENTER if middle else HORIZONTAL_ALIGNMENT_LEFT
	l.draw(on.get_canvas_item(), at, colour)

## A bar for hit points, or for steps when it has pieces.
class Bar extends Control:
	var part := 0.0
	var colour := Color.WHITE
	var pieces := 0
	func _init(part_: float, colour_: Color, wide: float, high := 7.0, pieces_ := 0) -> void:
		part = clampf(part_, 0, 1)
		colour = colour_
		pieces = pieces_
		custom_minimum_size = Vector2(wide, high)
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _draw() -> void:
		if pieces == 0:
			draw_rect(Rect2(Vector2.ZERO, size), Color("#120E0B"))
			draw_rect(Rect2(0, 0, size.x * part, size.y), colour)
			draw_rect(Rect2(Vector2.ZERO, size), Color("#4A3D2F"), false, 1)
			return
		for i in pieces:
			var full := clampf(part * pieces - i, 0, 1)
			draw_rect(Rect2(i * size.x / pieces, 0, size.x / pieces - 2, size.y), colour if full > .95 else Color(colour, .45) if full > .05 else Color(.35, .29, .22, .35))

static func blood(part: float) -> Color: return Color("#D0503A") if part <= .35 else Color("#A72B21")

## All controls are laid out for a window 1080 high and grow with it.
static func fit(w: Window) -> void: w.content_scale_factor = clampf(w.size.y / 1080.0, .7, 4)

## A picture the server names by its address in the browser version: /assets/blackmarsh/inn.png.
static func asset(url: Variant) -> Texture2D:
	if not url is String or not url.begins_with("/assets/"): return null
	var id: String = url.trim_prefix("/assets/").get_slice("?", 0).get_basename()
	if id.begins_with("sprites/portraits/"):
		var rest := id.trim_prefix("sprites/portraits/")
		if rest.begins_with("npc/"):
			return picture("portraits", "npc_" + rest.trim_prefix("npc/").trim_suffix("_portrait"))
		return picture("portraits", rest.get_slice("/", 0))      # one person: halvor.png or halvor/halvor_portrait.png
	return picture("campaign", id)

## The same picture, made small once and well: a large one drawn on a few pixels would only be noise.
static var _small := {}
static func thumbnail(p: Texture2D, wide: float) -> Texture2D:
	if p == null or p.get_width() < wide * 2.5: return p
	var to := ceili(wide * 2)
	var key := "%s %d" % [p.resource_path, to]
	if not _small.has(key):
		var i := p.get_image()
		if i.is_compressed(): i.decompress()
		i.resize(to, maxi(1, roundi(to * p.get_height() / float(p.get_width()))), Image.INTERPOLATE_LANCZOS)
		_small[key] = ImageTexture.create_from_image(i)
	return _small[key]

static func picture(folder: String, id: Variant) -> Texture2D:
	var p := "res://art/%s/%s.webp" % [folder, id]
	return load(p) if id and ResourceLoader.exists(p) else null

static func portrait_id(entry: Variant) -> Variant:
	if not entry is Dictionary: return null
	var p: Variant = entry.get("portrait")
	return p if p is String and p != "" else entry.get("kind")

static func portrait_picture(entry: Variant) -> Texture2D:
	var pic := picture("portraits", portrait_id(entry))
	if pic == null and entry is Dictionary and entry.get("portrait"): pic = picture("portraits", entry.get("kind"))
	return pic
