class_name Party extends Part
## The heroes as pictures on the left: whose turn, who is chosen, hit points, what is left to do, spells that work on them; below each the way to a new level (PartyPortraitBar.tsx).

func show_state(s: Dictionary) -> void:
	var all := Clicks.list(s, "party")
	var rows := all.map(func(m: Dictionary) -> Array:
		var f: Figure = battle.figures.get(m.id)
		var u := Clicks.unit(s, m.id)
		return [m, f.hp if f else int(m.hp), m.id == s.get("selected_unit_id"), m.id == s.get("active_unit_id"), u.get("concentrating_ability"), Clicks.list(u, "effects"), Level.of(s, m.id)])
	var fights: bool = s.get("mode") != "explore"      # between fights nobody has to be chosen; in the campaign one looks at a hero then
	var camp: bool = s.has("campaign") and not fights
	build([rows, fights, camp] if rows and s.get("arena") != "room" else null, func() -> void:
		var v := Ui.column(6)
		for r: Array in rows:
			v.add_child(waits(Portrait.new(r, rows.size() > 4, func() -> void:
				if camp: hud.camp.who.show_hero(r[0].id)
				else: battle.choose(Clicks.portrait(battle.state, r[0].id))), fights or camp))
			if r[0].get("hp_max_reduction"): v.add_child(Vitals.loss(r[0].hp_max_reduction, true))
			if r[6]: v.add_child(waits(_level(r[6])))
		add_child(v)
		for which: String in ["Portrait_*", "Level_*"]:      # up and down go from portrait to portrait, and from level to level
			var line := v.find_children(which, "Button", true, false)
			for i in line.size():
				(line[i] as Control).focus_neighbor_top = line[i].get_path_to(line[maxi(i - 1, 0)])
				(line[i] as Control).focus_neighbor_bottom = line[i].get_path_to(line[mini(i + 1, line.size() - 1)]))

## A new level is ready, or something of this one is still open, or how far it is to the next.
func _level(l: Dictionary) -> Button:
	var rises: bool = l.target_level > l.current_level
	var b := Ui.button(("↑ Level up" if rises else "Choices") if l.ready else "Lv %d" % l.current_level, "Level_" + l.unit_id, func() -> void: hud.level.begin(l.unit_id), "small",
		(("Level up " if rises else "Character choices for ") if l.ready else "Progression for ") + l.name)
	b.tooltip_text = ("Level %d ready" % l.target_level if rises else "Optional character choices available") if l.ready else "%d XP" % l.xp
	b.set_meta("group", "levels")
	b.custom_minimum_size.x = 96
	b.add_theme_font_size_override("font_size", 15)
	for k: String in ["normal", "hover", "pressed", "disabled"]: (b.get_theme_stylebox(k) as StyleBoxFlat).set_content_margin_all(3)
	if l.ready:
		b.add_theme_stylebox_override("normal", Ui.box(Color("#54401F") if rises else Color("#3C2C16"), Color("#E2BD66") if rises else Color("#8D7348"), 3))
		b.add_theme_color_override("font_color", Color("#F4E6C6"))
	else: b.add_theme_color_override("font_color", Ui.SOFT)
	return b

class Portrait extends Button:
	var m: Dictionary
	var hp: int
	var on: bool
	var turn: bool
	var holds: Variant      ## the spell the hero concentrates on
	var effects: Array
	var _picture: Texture2D
	var _icons: Array      ## kept, because a picture that nobody holds is gone again before it reaches the screen, which leaves a white square
	func _init(r: Array, small: bool, press: Callable) -> void:
		m = r[0]
		hp = r[1]
		on = r[2]
		turn = r[3]
		holds = r[4]
		effects = r[5].slice(0, 3)
		_icons = effects.map(func(e: Dictionary) -> Texture2D: return Ui.picture("icons", e.get("icon") if e.get("icon") else Signs.LIKE.get(e.id, e.id)))
		name = ("Portrait_" + m.id as String).validate_node_name()
		accessibility_name = m.name + " portrait"
		tooltip_text = "%s · HP %d/%d%s" % [m.name, hp, m.hp_max, " · Concentrating (%s)" % holds.replace("_", " ") if holds else ""]
		if holds: accessibility_description = "Concentrating: " + holds.replace("_", " ")
		custom_minimum_size = Vector2(96, 112 if small else 132)
		_picture = Ui.picture("portraits", m.kind)
		pressed.connect(press)
		for k: String in ["normal", "hover", "pressed", "disabled"]: add_theme_stylebox_override(k, Ui.box(Color("#14110E"), Color("#4A3D2F"), 0, 6))
	func is_down() -> bool: return m.downed and (hp <= 0 or m.hp > 0)      # while a blow is still being shown, the hero stands
	func _draw() -> void:
		var down := is_down()
		var w := size.x
		var h := size.y
		if _picture:      # the upper part of the picture, as wide as the frame
			var k := _picture.get_width() / w
			draw_texture_rect_region(_picture, Rect2(1, 1, w - 2, h - 2), Rect2(0, 0, _picture.get_width(), minf(_picture.get_height(), h * k)), Color(.45, .45, .45) if down else Color.WHITE)
		draw_rect(Rect2(1, h - 44, w - 2, 43), Color(.07, .055, .045, .86))
		Ui.write(self, m.name, Vector2(6, h - 43), w - 12, 15, Color("#F0E4CA"), Ui.strong())
		Ui.write(self, "DOWN" if down else "%d/%d" % [hp, m.hp_max], Vector2(6, h - 26), w - 12, 14, Color("#E19886") if down else Color("#D9CDB1"))
		var part := clampf(hp / maxf(1, m.hp_max), 0, 1)
		draw_rect(Rect2(4, h - 8, w - 8, 5), Color("#120E0B"))
		draw_rect(Rect2(4, h - 8, (w - 8) * part, 5), Color("#5F5647") if down else Ui.blood(part))
		if not down:
			var x := 4.0
			for a: Array in [["action_available", "◆", "#C9A24A"], ["bonus_available", "◇", "#E0A95C"]]:
				if m.get(a[0]) == null: continue
				draw_circle(Vector2(x + 8, 12), 9, Color(.07, .055, .045, .8))
				Ui.write(self, a[1], Vector2(x, 1), 16, 15, Color(a[2]) if m[a[0]] else Color("#5F5647"), Ui.strong(), true)
				x += 19
			var y := 4.0
			if holds:
				_badge(y, "C", null)
				y += 21
			for i: int in effects.size():
				_badge(y, (effects[i].label as String).left(2), _icons[i])
				y += 21
		draw_rect(Rect2(0, 0, w, h), Ui.ACCENT if on else Color("#9C7C38") if turn else Color("#4A3D2F"), false, 3 if on else 2 if turn else 1)
	func _badge(y: float, text: String, pic: Texture2D) -> void:
		var r := Rect2(size.x - 23, y, 19, 19)
		draw_rect(r, Color("#15120F"))
		if pic: draw_texture_rect(pic, r.grow(-1), false)
		else: Ui.write(self, text, r.position + Vector2(0, 1), 19, 13, Color("#F4E6C6") if text == "C" else Look.TEXT, Ui.strong(), true)
		draw_rect(r, Ui.ACCENT if text == "C" else Color("#5A4A38"), false, 1)
