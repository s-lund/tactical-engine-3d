class_name Entry extends Button
## One line of a list in the menus: a picture or a box to tick, a title and what there is to say about it.  Draws itself, because lists of spells are long.
const PAD := 12.0
var lines: Array[Dictionary] = []      ## {p: TextParagraph, at, c}
var picture: Texture2D
var ticks := false      ## has a box, or a ring where only one can be chosen
var ring := false
var on := false
var says: Array[String] = []
var _wide := 0.0
var _y := 0.0
var _x := 0.0
var _picture_size := Vector2.ZERO
var _right := false

func _init(name_: String, wide: float, press: Callable, on_ := false, off := false) -> void:
	name = name_.validate_node_name()
	_wide = wide
	on = on_
	disabled = off
	_x = PAD
	_y = 8.0
	if press.is_valid(): pressed.connect(press)
	for k: String in ["normal", "hover", "pressed", "disabled"]: add_theme_stylebox_override(k, Ui.box(Color("#3B2A13") if on else Color("#181410") if k in ["normal", "disabled"] else Color("#2A2119"), Ui.ACCENT if on else Color("#4A3D2F") if k in ["normal", "disabled"] else Color("#8D7348"), 0))
	if off: self_modulate = Color(1, 1, 1, .74)

func with_picture(p: Texture2D, size_: Vector2) -> Entry:
	picture = p
	_picture_size = size_
	_x += size_.x + 12
	return self

func with_box(ring_ := false) -> Entry:
	ticks = true
	ring = ring_
	toggle_mode = true
	set_pressed_no_signal(on)
	_x += 32
	return self

## The box on the right side, where a picture stands on the left.
func with_box_right() -> Entry:
	with_box()
	_x -= 32
	_right = true
	return self

func say(text: String, size_ := 17, colour := Color("#C5B291"), font: Font = null) -> Entry:
	if text == "": return self
	var p := TextParagraph.new()
	p.width = _wide - _x - PAD - (34 if _right else 0)
	p.break_flags = TextServer.BREAK_WORD_BOUND | TextServer.BREAK_ADAPTIVE | TextServer.BREAK_MANDATORY
	p.add_string(Metric.of(text), font if font else Ui.plain(), size_)
	lines.append({p = p, at = Vector2(_x, _y), c = colour})
	_y += p.get_size().y + 1
	says.append(text)
	accessibility_name = says[0]
	accessibility_description = Metric.of(" — ".join(says.slice(1)))
	custom_minimum_size = Vector2(_wide, maxf(_y + 8, _picture_size.y + 14 if picture else 0.0))
	return self

func head(text: String, size_ := 20) -> Entry: return say(text, size_, Color("#F4E6C6") if on else Ui.TEXT, Ui.strong())

func _draw() -> void:
	if picture: draw_portrait(self, picture, Rect2(PAD - 5, 7, _picture_size.x, _picture_size.y))
	if ticks:
		var c := Vector2(size.x - 24, size.y / 2) if _right else Vector2(PAD + 11, 20)
		if ring:
			draw_circle(c, 9, Color("#120E0B"))
			draw_arc(c, 9, 0, TAU, 32, Color("#A88B58"), 1.6, true)
			if on: draw_circle(c, 5, Color("#E2BD66"), true, -1, true)
		else:
			draw_rect(Rect2(c - Vector2(9, 9), Vector2(18, 18)), Color("#120E0B"))
			draw_rect(Rect2(c - Vector2(9, 9), Vector2(18, 18)), Color("#A88B58"), false, 1.6)
			if on: draw_polyline([c + Vector2(-5, 0), c + Vector2(-1.3, 4), c + Vector2(5.5, -4.5)], Color("#E2BD66"), 2.8, true)
	for l in lines: (l.p as TextParagraph).draw(get_canvas_item(), l.at, l.c)

## The upper part of a portrait, as wide as the frame.
static func draw_portrait(on_: CanvasItem, p: Texture2D, r: Rect2) -> void:
	on_.draw_rect(r, Color("#120E0B"))
	var w := float(p.get_width())
	on_.draw_texture_rect_region(p, r, Rect2(0, 0, w, minf(p.get_height(), w * r.size.y / r.size.x)))
	on_.draw_rect(r, Color("#5A4A38"), false, 1)
