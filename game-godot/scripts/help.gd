class_name Help extends Control
## What the keys and signs of a fight mean (HelpOverlay.tsx).  Lies over everything until it is closed.
const ROWS := [
	["Camera", "Q / E rotate · Scroll zoom"],
	["Move & Target", "Click pale-steel ground to walk · Hover an enemy for hit % & damage · Left-click in-range foe to attack with equipped weapon · Esc or right-click empty ground cancels"],
	["Keyboard", "On the map, ←/→ or [/] cycles legal choices, Enter selects, Esc clears focus · Tab moves on to the panels"],
	["Economy", "◆ Action · ◇ Bonus · ▲ Reaction"],
	["Battlefield", "Right-click any creature (or left-click an out-of-range foe) to inspect HP & active conditions"]]
var hud: Hud
var panel := PanelContainer.new()

func _init(hud_: Hud) -> void:
	hud = hud_
	name = "HelpSheet"
	visible = false
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	gui_input.connect(func(e: InputEvent) -> void: if e is InputEventMouseButton and e.pressed: close())
	draw.connect(func() -> void: draw_rect(Rect2(Vector2.ZERO, size), Color(.05, .043, .04, .6)))
	panel.name = "Panel"
	panel.focus_mode = FOCUS_CLICK
	panel.accessibility_name = "Combat controls and legend"
	panel.set_anchors_and_offsets_preset(PRESET_CENTER)
	panel.grow_horizontal = GROW_DIRECTION_BOTH
	panel.grow_vertical = GROW_DIRECTION_BOTH
	panel.add_theme_stylebox_override("panel", Ui.box(Color(Ui.PANEL, .98), Ui.STRONG, 24, 16))
	add_child(panel)

func open() -> void:
	if visible: return
	Ui.clear(panel)
	var v := Ui.column(14)
	panel.add_child(v)
	var head := Ui.row(10)
	var t := Ui.label("Tactical Controls", 27, Ui.ACCENT, Ui.display())
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	head.add_child(t)
	head.add_child(Ui.close_button("CloseHelp", close, "Close help"))
	v.add_child(head)
	for r: Array in ROWS:
		var row := Ui.row(18)
		var l := Ui.label(r[0], 18, Ui.ACCENT, Ui.strong())
		l.custom_minimum_size.x = 140
		l.size_flags_vertical = SIZE_SHRINK_BEGIN
		row.add_child(l)
		row.add_child(Ui.words(r[1], 560, 18))
		v.add_child(row)
	v.add_child(Corner.calm_switch("Reduce motion (disables screen shake, hit-stop & camera pan)", "CalmHelp"))
	visible = true
	hud.modal(self)

func close() -> void:
	visible = false
	Ui.clear(panel)
	hud.modal_over(self)
