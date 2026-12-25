class_name Hover extends PanelContainer
## Who is under the mouse or the focus of the keyboard, and what an attack on them would do (TargetHoverCard.tsx).  All numbers come from the server.
const WIDE := 290.0
var hud: Hud
var on: Figure
var _shows: Array = []

func _init(hud_: Hud) -> void:
	hud = hud_
	visible = false
	mouse_filter = MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", Ui.box(Ui.DEEP, Ui.STRONG, 13, 10))

func show_unit(f: Figure, aim: Dictionary) -> void:
	on = f
	visible = f != null and not f.scenery and not hud.questions.open()
	if not visible: return
	var s := hud.battle.state
	var area: bool = Clicks.armed(s).get("target_filter") == "area"
	var shows := [f.unit, f.hp, aim, s.get("armed_action_id"), area]
	if shows == _shows:
		step()
		return
	_shows = shows
	Ui.clear(self)
	var u := f.unit
	var foe: bool = u.controller == "ai"
	var v := Ui.column(4)
	add_child(v)
	var head := Ui.row(12)
	var name_ := Ui.words(u.name, WIDE - 110, 19, Color("#E19886") if foe else Ui.TEXT)
	name_.add_theme_font_override("font", Ui.display())
	name_.size_flags_horizontal = SIZE_EXPAND_FILL
	head.add_child(name_)
	head.add_child(Ui.label("Down" if f.hp <= 0 else "HP %d/%d" % [f.hp, u.hp_max], 16, Color("#D9CDB1"), Ui.strong()))
	v.add_child(head)
	v.add_child(Ui.Bar.new(f.hp / maxf(1, u.hp_max), Ui.THREAT if foe else Color("#6D9660"), WIDE, 6))
	if u.get("hp_max_reduction"): v.add_child(Vitals.loss(u.hp_max_reduction))
	if aim.is_empty():
		var more: Array = ["AC %d" % u.armor_class]
		more.append_array(Clicks.list(u, "conditions").map(func(c: String) -> String: return c.capitalize()))
		v.add_child(Ui.words(" · ".join(more), WIDE, 16, Ui.SOFT))
	else: _forecast(v, aim, s, area)
	var told := Signs.told(u, f.hp)
	if told: v.add_child(Vitals.effects(told, WIDE, 5))
	var hint := Ui.row(14)
	if aim: hint.add_child(Ui.label(Preview.hint(Preview.of(aim).mode, s.get("armed_action_id") != null, area), 14, Color("#9C8F76")))
	hint.add_child(Ui.label("Right-click: inspect", 14, Color("#9C8F76")))
	v.add_child(hint)
	reset_size()
	step()      # beside them at once, not one picture later

func _forecast(v: VBoxContainer, aim: Dictionary, s: Dictionary, _area: bool) -> void:
	var p := Preview.of(aim)
	var row := Ui.row(10)
	var left := Ui.column(1)
	left.size_flags_horizontal = SIZE_EXPAND_FILL
	left.size_flags_vertical = SIZE_SHRINK_CENTER
	left.add_child(Ui.words(p.action, WIDE - 110, 17, Ui.ACCENT))
	if p.roll: left.add_child(Ui.words(p.roll, WIDE - 110, 15, Color("#B0A287")))
	row.add_child(left)
	var right := Ui.column(-4)
	for l: Label in [Ui.label(p.big, 29, Color(Preview.TONES[p.tone]), Ui.display()), Ui.label(p.about, 14, Color("#B0A287"), Ui.strong())]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		right.add_child(l)
	row.add_child(right)
	v.add_child(row)
	if p.effect or p.range:
		var line := Ui.row(7)
		if p.damage:
			var dot := ColorRect.new()
			dot.color = Look.damage(p.damage)
			dot.custom_minimum_size = Vector2(9, 9)
			dot.size_flags_vertical = SIZE_SHRINK_CENTER
			line.add_child(dot)
		var l := Ui.words(p.effect if p.effect else p.range, WIDE - 110, 16, Color("#E2D6BC"))
		l.size_flags_horizontal = SIZE_EXPAND_FILL
		line.add_child(l)
		if p.range: line.add_child(Ui.label(p.range, 16, Color("#D9CDB1"), Ui.strong()))
		v.add_child(line)
	if p.badges:
		var many := Ui.row(5, true)
		many.custom_minimum_size.x = WIDE
		for b: Array in p.badges: many.add_child(Ui.chip(b[0], Preview.BADGES[b[1]], 14))
		v.add_child(many)

func step() -> void:
	if not visible or not is_instance_valid(on): return
	var at := hud.battle.stage.camera.unproject_position(on.middle()) + Vector2(46, -size.y * .52)
	var room := hud.root.size - size - Vector2(12, 12)
	if at.x > room.x: at.x -= size.x + 92
	position = at.clamp(Vector2(12, 12), room).round()
