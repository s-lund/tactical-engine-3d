class_name Card extends Button
## A weapon, an action or a spell: picture, name, what it costs, what it does, and why it cannot be used (CombatActionCard in CombatActionBrowser.tsx).
## It draws itself, because there can be nearly three hundred.  Out of reach it is pale but can still be read and reached with the keyboard.
const ICON := 46.0
const NOTE := Color("#C98878")
var action := {}
var usable := true
var about: Button      ## shows and hides the description
var _on := false
var _open := false
var _wide := 0.0
var _lines: Array[Dictionary] = []
var _picture: Texture2D

func _init(a: Dictionary, on: bool, wide: float, press: Callable) -> void:
	action = a
	_on = on
	_wide = wide
	name = ("Action_" + a.id as String).validate_node_name()
	accessibility_name = a.label
	accessibility_description = " — ".join(["cost", "detail", "reason", "description"].map(func(k: String) -> String: return _of(k)).filter(func(t: String) -> bool: return t != ""))
	tooltip_text = "\n".join(["label", "cost", "detail", "description", "reason"].map(func(k: String) -> String: return _of(k)).filter(func(t: String) -> bool: return t != ""))
	_picture = Ui.picture("icons", a.get("icon"))
	pressed.connect(func() -> void: if usable: press.call())
	if _of("description"):
		about = Ui.button("i", "About_" + a.id, _turn_over, "small", "Details: " + a.label)
		about.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
		about.offset_left = -25
		about.tooltip_text = a.description
		for k: String in ["normal", "hover", "pressed"]: about.add_theme_stylebox_override(k, Ui.box(Color("#231C15") if k == "normal" else Color("#3A2B1D"), Color("#4A3D2F"), 0))
		add_child(about)
	for k: String in ["normal", "hover", "pressed"]: add_theme_stylebox_override(k, Ui.box(Color("#3B2A13") if on else Color("#181410") if k == "normal" else Color("#2A2119"), Ui.ACCENT if on else Color("#4A3D2F") if k == "normal" else Color("#8D7348"), 0))
	_lay()

func _of(k: String) -> String: return action[k] if action.get(k) is String else ""

func use(can: bool) -> void:
	if can == usable: return
	usable = can
	self_modulate = Color(1, 1, 1, 1) if can else Color(1, 1, 1, .55)
	queue_redraw()

func _turn_over() -> void:
	_open = not _open
	about.text = "−" if _open else "i"
	_lay()

func _lay() -> void:
	_lines.clear()
	var x := ICON + 14
	var wide := _wide - x - (32 if about else 8)
	var y := _put(_of("label"), x, 6, wide, 17, Color("#F4E6C6") if _on else Color("#E8DCC3"), Ui.strong(), 2)
	y = _put(_of("cost"), x, y, wide, 15, Ui.ACCENT, null, 1)
	y = _put(_of("detail"), x, y, wide, 15, Color("#B0A287"), null, 2 if not _open else 9)
	y = _put(_of("reason"), x, y, wide, 15, NOTE, null, 2 if not _open else 9)
	y = maxf(y, ICON + 11)
	if _open: y = _put(_of("description"), 9, y + 4, _wide - (42 if about else 18), 16, Color("#D9CDB1"), null, 99)
	custom_minimum_size = Vector2(_wide, y + 6)
	queue_redraw()

func _put(text: String, x: float, y: float, wide: float, size_: int, colour: Color, font: Font, most: int) -> float:
	if text == "": return y
	var p := TextParagraph.new()
	p.width = wide
	p.max_lines_visible = most
	p.text_overrun_behavior = TextServer.OVERRUN_TRIM_WORD_ELLIPSIS
	p.break_flags = TextServer.BREAK_WORD_BOUND | TextServer.BREAK_ADAPTIVE | TextServer.BREAK_MANDATORY
	p.add_string(Metric.of(text), font if font else Ui.plain(), size_)
	_lines.append({p = p, at = Vector2(x, y), c = colour})
	return y + p.get_size().y

func _draw() -> void:
	var r := Rect2(6, 6, ICON, ICON)
	draw_rect(r, Color("#120E0B"))
	if _picture: draw_texture_rect(_picture, r, false, Color(1.2, 1.2, 1.2))
	else: _sign(r.get_center())
	draw_rect(r, Ui.ACCENT if _on else Color("#5A4A38"), false, 1)
	for l in _lines: (l.p as TextParagraph).draw(get_canvas_item(), l.at, l.c)

## Where there is no picture: a sword, a star or a circle.
func _sign(c: Vector2) -> void:
	match action.get("group"):
		"attack":
			draw_line(c + Vector2(-13, 13), c + Vector2(12, -12), Ui.ACCENT, 3, true)
			draw_line(c + Vector2(-11, 3), c + Vector2(-3, 11), Ui.ACCENT, 3, true)
		"spell":
			var p := PackedVector2Array()
			for i in 9: p.append(c + Vector2.UP.rotated(i * PI / 4) * (15.0 if i % 2 == 0 else 5.0))
			draw_polyline(p, Ui.ACCENT, 2, true)
		_:
			draw_arc(c, 11, 0, TAU, 32, Ui.MOVE, 2, true)
			draw_polyline([c + Vector2(0, -6), c + Vector2(0, 1), c + Vector2(5, 4)], Ui.MOVE, 2, true)
