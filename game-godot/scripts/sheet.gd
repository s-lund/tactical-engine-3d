class_name Sheet extends Control
## Lies over everything until it is closed and keeps the keyboard inside: the large map of a site, equipment and loot, new levels and spells.
var hud: Hud
var stays := false      ## a click beside it does not close it: what is chosen in it would be lost
var panel := PanelContainer.new()
var part: Part      ## what is in it; built anew only when that has changed

func _init(hud_: Hud, name_: String, says: String) -> void:
	hud = hud_
	name = name_ + "Sheet"
	visible = false
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	gui_input.connect(func(e: InputEvent) -> void: if e is InputEventMouseButton and e.pressed and not stays: leave())
	draw.connect(func() -> void: draw_rect(Rect2(Vector2.ZERO, size), Color(.05, .043, .04, .75)))
	panel.name = "Panel"
	panel.focus_mode = FOCUS_CLICK
	panel.accessibility_name = says
	panel.add_theme_stylebox_override("panel", Ui.box(Color(Ui.PANEL, .99), Ui.STRONG, 22, 16))
	var middle := CenterContainer.new()      # stays in the middle however high its content gets
	middle.set_anchors_preset(PRESET_FULL_RECT)
	middle.mouse_filter = MOUSE_FILTER_IGNORE
	middle.add_child(panel)
	add_child(middle)
	part = Part.new(hud, name_ + "Content")
	part.holds = true
	panel.add_child(part)
	hud.sheets.append(self)

func open() -> void:
	if visible: return
	visible = true
	var top := get_index()      # what opens last lies on top: spells to choose after a rest came up below the sheet it was taken from
	for l: Sheet in hud.sheets: if l != self and l.visible and l.get_parent() == get_parent(): top = maxi(top, l.get_index())
	if top > get_index(): get_parent().move_child(self, top)
	show_state(hud.battle.state)
	hud.modal(self)

func close() -> void:
	if not visible: return
	visible = false
	part.build(null, Callable())
	hud.modal_over(self)

## The player goes away from it.
func leave() -> void: close()

## Takes what the server refused, if it was asked from here.
func hear(_why: String) -> bool: return false

## Shows the state, if it is open.
func show_state(s: Dictionary) -> void:
	if not visible: return
	if not s.get("world") is Dictionary and not s.has("campaign"):
		close()
		return
	_show(s)

func _show(_s: Dictionary) -> void: pass

## Title and the way out.
func head(into: Container, title: String, below := "", way_out := "Close", says := "Close") -> void:
	var row := Ui.row(12)
	var v := Ui.column(0)
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	v.add_child(Ui.label(title, 27, Ui.ACCENT, Ui.display()))
	if below: v.add_child(Ui.label(below, 16, Ui.SOFT))
	row.add_child(v)
	var b := Ui.button(way_out, "Close" + part.name, leave, "", says)
	b.size_flags_vertical = SIZE_SHRINK_CENTER
	b.tooltip_text = "Esc"
	row.add_child(b)
	into.add_child(row)

## A column that rolls when it gets higher than the window has room for.  rest: how high everything above and below it is.
func roll(into: Container, name_: String, wide: float, rest: float, gap := 14) -> VBoxContainer:
	var scroll := ScrollContainer.new()
	scroll.name = name_
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = hud.by_keyboard
	var inner := MarginContainer.new()
	for k: String in ["left", "top", "bottom"]: inner.add_theme_constant_override("margin_" + k, 4)
	inner.add_theme_constant_override("margin_right", 16)
	var all := Ui.column(gap)
	inner.add_child(all)
	scroll.add_child(inner)
	into.add_child(scroll)
	var fit := func() -> void: if is_instance_valid(scroll): scroll.custom_minimum_size = Vector2(wide + 22, minf(inner.get_combined_minimum_size().y, hud.root.size.y - rest))
	inner.minimum_size_changed.connect(fit)
	fit.call_deferred()
	return all
