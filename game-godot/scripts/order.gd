class_name Order extends Part
## Whose turn it is and who comes next (InitiativeOrder in Initiative.tsx).  Where nobody has rolled, only the side whose turn it is.
var scroll: ScrollContainer

func show_state(s: Dictionary) -> void:
	var by := {}
	for u: Dictionary in s.units: by[u.id] = u
	var rows := Clicks.list(s, "initiative_order").map(func(e: Dictionary) -> Array:
		var f: Figure = battle.figures.get(e.unit_id)
		var u: Dictionary = by.get(e.unit_id, {})
		if u.get("concealed", false): u = {}
		return [e, Ui.portrait_id(u), f.hp if f else int(u.get("hp", 0)), u.get("hp_max", 0), e.unit_id == s.active_unit_id, u.get("kind")])
	var key: Variant = null
	if Walk.on(s): pass      # nobody takes turns there
	elif rows: key = [rows, s.round_number, s.get("initiative_ties"), roundi(hud.root.size.x)]
	elif s.get("mode") != "explore" and not s.deployment_pending and s.get("active_side"): key = s.active_side
	build(key, func() -> void:
		var p := PanelContainer.new()
		p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		add_child(p)
		if rows.is_empty():
			var l := Ui.row(6)
			l.add_child(Ui.label("Turn:", 17, Ui.SOFT))
			l.add_child(Ui.label("Player" if key == "player" else "Enemy", 17, Ui.TEXT if key == "player" else Color("#E19886"), Ui.strong()))
			p.add_child(l)
			return
		p.add_theme_stylebox_override("panel", Ui.box(Ui.PANEL, Ui.BORDER, 8, 10))
		var v := Ui.column(5)
		p.add_child(v)
		var now := "Choose tied heroes" if s.get("initiative_ties") else "Combat ended"
		for r: Array in rows: if r[4]: now = r[0].name + "'s turn"
		var l := Ui.label("%s · %s" % ["Round %d" % s.round_number if s.round_number else "Initiative", now], 17, Ui.TEXT, Ui.strong())
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(l)
		scroll = ScrollContainer.new()
		scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		scroll.custom_minimum_size = Vector2(minf(rows.size() * 72.0, hud.root.size.x - 900), 0)
		var line := Ui.row(4)
		scroll.add_child(line)
		v.add_child(scroll)
		for r: Array in rows:
			var m := Medal.new(r)
			line.add_child(m)
			if r[4]: _show.call_deferred(m))

func _show(m: Control) -> void:      # the one whose turn it is stays in sight
	await get_tree().process_frame
	if is_instance_valid(m) and m.is_inside_tree() and is_instance_valid(scroll): scroll.scroll_horizontal = int(m.position.x + m.size.x / 2 - scroll.size.x / 2)

class Medal extends Control:
	var e: Dictionary
	var hp: int
	var most: float
	var now: bool
	var _picture: Texture2D
	func _init(r: Array) -> void:
		e = r[0]
		hp = r[2]
		most = r[3]
		now = r[4]
		_picture = Ui.portrait_picture({portrait = r[1], kind = r[5]})
		custom_minimum_size = Vector2(68, 92)
		tooltip_text = "%s · Initiative %d (Roll %s)%s" % [e.name, e.count, " / ".join(e.rolls.map(func(x: float) -> String: return str(int(x)))), " · Surprised" if e.surprised else ""]
		accessibility_name = e.name + " portrait"
		accessibility_description = tooltip_text + (" · Down" if (e.get("downed", false) and hp <= 0) or e.get("inactive", false) else "")
		mouse_filter = Control.MOUSE_FILTER_PASS
	func _draw() -> void:
		var foe: bool = e.controller == "ai"
		var down: bool = (e.get("downed", false) and hp <= 0) or e.get("inactive", false)
		var pale := Color(.5, .5, .5) if down else Color.WHITE
		draw_rect(Rect2(Vector2.ZERO, size), Color("#2D2212") if now else Color("#1D1310") if foe else Color("#161310"))
		var r := Rect2(9, 6, 50, 54)
		draw_rect(r, Color("#120E0B"))
		if _picture: draw_texture_rect_region(_picture, r, Rect2(0, 0, _picture.get_width(), _picture.get_width() * r.size.y / r.size.x), pale)
		else: Ui.write(self, "".join(Array((e.name as String).split(" ", false)).slice(0, 2).map(func(w: String) -> String: return w.left(1))).to_upper(), r.position + Vector2(0, 20), r.size.x, 20, Color("#D97864") if foe else Ui.MOVE, Ui.display(), true)
		draw_rect(Rect2(r.position, Vector2(22, 18)), Color(.07, .055, .045, .85))
		Ui.write(self, str(int(e.count)), r.position + Vector2(0, 0), 22, 14, Color("#F4E6C6"), Ui.strong(), true)
		if down:
			draw_rect(Rect2(9, 42, 50, 18), Color(.07, .055, .045, .88))
			Ui.write(self, "Down", Vector2(9, 42), 50, 14, Color("#E19886"), Ui.strong(), true)
		elif most > 0:
			draw_rect(Rect2(9, 60, 50, 5), Color("#120E0B"))
			draw_rect(Rect2(9, 60, 50 * clampf(hp / most, 0, 1), 5), Ui.THREAT if foe else Color("#9E2A1F"))
		draw_rect(r, Ui.ACCENT if now else Color("#9C3E2A") if foe else Color("#657982"), false, 1)
		Ui.write(self, e.name, Vector2(3, 69), 62, 14, Color("#F4E6C6") if now else Color("#E19886") if foe else Color("#D9CDB1"), Ui.strong(), true)
		draw_rect(Rect2(Vector2.ZERO, size), Ui.ACCENT if now else Color("#7E3424") if foe else Color("#4A3D2F"), false, 2 if now else 1)
