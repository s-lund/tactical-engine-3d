class_name Hud extends CanvasLayer
## The simple controls of a fight: turn order above, what the chosen hero can do below, questions of the server in between, the log on the right.
## Texts and order as in BattleHUD, Initiative, CombatDecision, CombatLogPanel and TargetHoverCard of the browser version.
signal act(action: Dictionary)
signal again      ## a new fight
signal turn(way: int)
signal cancel

var battle: Battle
var root := Control.new()
var top := VBoxContainer.new()
var order := HBoxContainer.new()
var bottom := PanelContainer.new()
var log_box := PanelContainer.new()
var log_text := RichTextLabel.new()
var card := PanelContainer.new()
var middle := VBoxContainer.new()
var note := Label.new()
var numbers: Numbers
var signs: Signs
var _note_left := 0.0
var banner := VBoxContainer.new()      ## the turn that begins (TurnBanner.tsx)
var _banner_age := 9.0
var _turn := {}
var _tied: Array = []
var _shown := ""
var _amounts := {}

func _init(battle_: Battle) -> void:
	battle = battle_
	root.theme = Ui.theme()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	signs = Signs.new(battle)
	root.add_child(signs)
	numbers = Numbers.new(battle.stage)
	root.add_child(numbers)
	top.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	top.grow_horizontal = Control.GROW_DIRECTION_BOTH
	top.offset_top = 12
	top.add_theme_constant_override("separation", 6)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	order.alignment = BoxContainer.ALIGNMENT_CENTER
	order.add_theme_constant_override("separation", 6)
	order.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(order)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.add_theme_stylebox_override("normal", Ui.box(Color("#2D1410"), Ui.THREAT, 12))
	note.add_theme_color_override("font_color", Color("#F3B6A6"))
	note.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	note.visible = false
	top.add_child(note)
	root.add_child(top)
	banner.set_anchors_preset(Control.PRESET_CENTER_TOP)
	banner.anchor_top = .16
	banner.anchor_bottom = .16
	banner.grow_horizontal = Control.GROW_DIRECTION_BOTH
	banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	banner.add_theme_constant_override("separation", 2)
	banner.draw.connect(_draw_banner)
	banner.visible = false
	root.add_child(banner)
	bottom.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	bottom.grow_horizontal = Control.GROW_DIRECTION_BOTH
	bottom.grow_vertical = Control.GROW_DIRECTION_BEGIN
	bottom.offset_bottom = -14
	root.add_child(bottom)
	log_box.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	log_box.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	log_box.offset_right = -14
	log_box.offset_top = 14
	log_box.custom_minimum_size = Vector2(380, 250)
	log_box.self_modulate.a = .9
	log_text.bbcode_enabled = true
	log_text.scroll_following = true
	log_text.add_theme_font_size_override("normal_font_size", 16)
	log_text.add_theme_font_size_override("bold_font_size", 16)
	log_text.add_theme_font_override("bold_font", Ui.strong())
	log_text.add_theme_color_override("default_color", Ui.SOFT)
	log_box.add_child(log_text)
	root.add_child(log_box)
	middle.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)      # low, so that the map stays in view while one decides
	middle.grow_horizontal = Control.GROW_DIRECTION_BOTH
	middle.grow_vertical = Control.GROW_DIRECTION_BEGIN
	middle.offset_bottom = -130
	middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(middle)
	card.visible = false
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_theme_stylebox_override("panel", Ui.box(Ui.DEEP, Ui.STRONG, 12, 8))
	root.add_child(card)

func say(text: String) -> void:
	note.text = text
	note.visible = text != ""
	_note_left = 6.0

## Says whose turn begins, never while heroes are placed and never when a fight is shown for the first time.
func _announce(s: Dictionary) -> void:
	var now := {fight = "%s %s" % [s.session_instance, battle._map], round = int(s.round_number), side = s.get("active_side", "player")}
	var was := _turn
	_turn = now
	if s.deployment_pending or now.round <= 0 or was.get("fight") != now.fight: return
	var who := ""
	for u: Dictionary in s.units: if u.id == s.get("active_unit_id") and not u.get("concealed", false): who = u.name
	var foe: bool = now.side == "enemy"
	if now.round > was.round: announce("Round %d" % now.round, "Enemy Turn" if foe else who if who else "Your Turn", foe)
	elif now.side != was.side: announce("Enemy Turn" if foe else "Your Turn", "" if foe else who, foe)

func announce(title: String, below: String, foe: bool) -> void:
	clear(banner)
	banner.set_meta("line", Ui.THREAT if foe else Ui.ACCENT)
	var big := Ui.label(title.to_upper(), 38, Color("#E7A08E") if foe else Ui.TEXT, Ui.display())
	big.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner.add_child(big)
	if below:
		var small := Ui.label(below, 18, Ui.SOFT)
		small.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		banner.add_child(small)
	_banner_age = 0.0
	banner.visible = true
	banner.reset_size()

func _draw_banner() -> void:      # a dark band that fades to both sides, with a thin line above and below
	var r := Rect2(Vector2(-160, -10), banner.size + Vector2(320, 20))
	var dark := Color(.08, .07, .06, .84)
	var none := Color(.08, .07, .06, 0)
	var line: Color = banner.get_meta("line", Ui.ACCENT)
	var x := [r.position.x, r.position.x + r.size.x * .22, r.position.x + r.size.x * .78, r.end.x]
	for i in 3:
		var a := none if i == 0 else dark
		var b := none if i == 2 else dark
		banner.draw_polygon([Vector2(x[i], r.position.y), Vector2(x[i + 1], r.position.y), Vector2(x[i + 1], r.end.y), Vector2(x[i], r.end.y)], [a, b, b, a])
	for y: float in [r.position.y + 5, r.end.y - 5]:
		var m := r.get_center().x
		banner.draw_polyline_colors([Vector2(m - 130, y), Vector2(m, y), Vector2(m + 130, y)], [Color(line, 0), line, Color(line, 0)], 1.5)

func step(dt: float) -> void:
	if banner.visible:
		_banner_age += dt
		banner.modulate.a = clampf(_banner_age / .12, 0, 1) * clampf((1.05 - _banner_age) / .25, 0, 1)
		if _banner_age > 1.05: banner.visible = false
	numbers.step(dt)
	signs.step(dt)
	if note.visible:
		_note_left -= dt
		if _note_left <= 0: note.visible = false
	if card.visible and battle.hovered and is_instance_valid(battle.hovered):
		var f := battle.hovered
		var at := battle.stage.camera.unproject_position(f.middle()) + Vector2(46, -card.size.y / 2)
		var room := root.size - card.size - Vector2(10, 10)
		if at.x > room.x: at.x -= card.size.x + 92
		card.position = at.clamp(Vector2(10, 10), room)

static func clear(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()

# ---------------------------------------------------------------- the state of the game
func show_state(s: Dictionary) -> void:
	_announce(s)
	_order(s)
	_log(s)
	_middle(s)
	_bottom(s)

func _order(s: Dictionary) -> void:
	clear(order)
	var by := {}
	for u: Dictionary in s.units: by[u.id] = u
	for e: Dictionary in s.initiative_order:
		var foe: bool = e.controller == "ai"
		var now: bool = e.unit_id == s.active_unit_id
		var u: Dictionary = by.get(e.unit_id, {})
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", Ui.box(Color("#2D2212") if now else Color("#1D1310") if foe else Color("#161310"), Ui.ACCENT if now else Color("#7E3424") if foe else Color("#4A3D2F"), 4))
		p.tooltip_text = "%s · Initiative %d (Roll %s)%s" % [e.name, e.count, " / ".join(e.rolls.map(func(r: float) -> String: return str(int(r)))), " · Surprised" if e.surprised else ""]
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 1)
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var pic := TextureRect.new()
		pic.texture = Ui.picture("portraits", u.get("kind"))
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		pic.custom_minimum_size = Vector2(58, 62)
		pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(pic)
		if u:
			var f: Figure = battle.figures.get(e.unit_id)
			var hp: int = f.hp if f else int(u.hp)
			var bar := ProgressBar.new()
			bar.show_percentage = false
			bar.custom_minimum_size = Vector2(58, 5)
			bar.max_value = maxf(1, u.hp_max)
			bar.value = hp
			bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
			bar.add_theme_stylebox_override("background", Ui.box(Color("#120E0B"), Color("#120E0B"), 0))
			bar.add_theme_stylebox_override("fill", Ui.box(Ui.THREAT if foe else Ui.HEAL, Ui.THREAT if foe else Ui.HEAL, 0))
			v.add_child(bar)
			if hp <= 0: pic.modulate = Color(.42, .42, .42)
		var l := Ui.label(e.name, 13, Color("#F4E6C6") if now else Color("#E19886") if foe else Color("#D9CDB1"), Ui.strong())
		l.custom_minimum_size.x = 58
		l.clip_text = true
		l.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(l)
		p.add_child(v)
		order.add_child(p)

func _log(s: Dictionary) -> void:
	var t := "[color=#C9A24A][b]Log[/b][/color]"
	for e: Dictionary in s.combat_log.slice(-40): t += "\n" + (e.text as String).replace("[", "[lb]")
	if log_text.text != t: log_text.text = t
	log_box.visible = s.combat_log.size() > 0

func _panel(title: String, detail := "") -> VBoxContainer:
	var p := PanelContainer.new()
	p.custom_minimum_size.x = 620
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	v.add_child(Ui.label(title, 24, Ui.ACCENT, Ui.display()))
	if detail:
		var d := Ui.label(detail, 18, Color("#D9CDB1"))
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		d.custom_minimum_size.x = 590
		v.add_child(d)
	p.add_child(v)
	middle.add_child(p)
	return v

## Questions that have to be answered before anything else, and the end of the fight.
func _middle(s: Dictionary) -> void:
	var d: Variant = s.get("pending_decision")
	var key := ""
	if not battle.acting:
		if s.initiative_ties: key = "tie:" + str(s.initiative_ties[0]) + str(_tied)
		elif d: key = "ask:%d%s" % [d.id, _amounts]
		elif battle.outcome: key = battle.outcome
	if key == _shown: return
	if not key.begins_with(_shown.get_slice("{", 0)) or _shown == "": _amounts = {}
	_shown = key
	clear(middle)
	if key == "": return
	if s.initiative_ties:
		var ids: Array = s.initiative_ties[0]
		if _tied.size() != ids.size() or not ids.all(func(i: String) -> bool: return i in _tied): _tied = ids.duplicate()
		_shown = "tie:" + str(ids) + str(_tied)
		var v := _panel("Choose the order of tied heroes", "These heroes rolled the same Initiative. Their order stays fixed for this fight.")
		for i in _tied.size():
			var name_: String = _tied[i]
			for e: Dictionary in s.initiative_order: if e.unit_id == _tied[i]: name_ = e.name
			var row := HBoxContainer.new()
			var l := Ui.label("%d. %s" % [i + 1, name_])
			l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			row.add_child(l)
			var up := Ui.button("↑", "Earlier_%d" % i, func() -> void:
				var id: String = _tied[i]
				_tied.remove_at(i)
				_tied.insert(i - 1, id)
				_middle(s))
			up.tooltip_text = "Move %s earlier" % name_
			up.disabled = i == 0
			row.add_child(up)
			v.add_child(row)
		v.add_child(Ui.button("Confirm turn order", "ConfirmOrder", func() -> void: act.emit({type = "initiative_order", unit_ids = _tied.duplicate()}), "gold"))
	elif d:
		var v := _panel(d.label, d.detail)
		var all: Array = d.get("allocations", [])
		for a: Dictionary in all:
			if not _amounts.has(a.unit_id): _amounts[a.unit_id] = int(a.recommended)
			var row := HBoxContainer.new()
			var l := Ui.label("%s (up to %d)" % [a.name, a.maximum])
			l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			row.add_child(l)
			row.add_child(Ui.button("−", "Less", func() -> void:
				_amounts[a.unit_id] = maxi(0, _amounts[a.unit_id] - 1)
				_middle(s)))
			row.add_child(Ui.label(str(_amounts[a.unit_id])))
			row.add_child(Ui.button("+", "More", func() -> void:
				_amounts[a.unit_id] = mini(int(a.maximum), _amounts[a.unit_id] + 1)
				_middle(s)))
			v.add_child(row)
		_shown = "ask:%d%s" % [d.id, _amounts]
		var sum: int = _amounts.values().reduce(func(a: int, b: int) -> int: return a + b, 0)
		if all: v.add_child(Ui.label("Allocate %d / %d" % [sum, d.pool], 16, Ui.SOFT))
		var many := HFlowContainer.new()
		many.add_theme_constant_override("h_separation", 8)
		many.add_theme_constant_override("v_separation", 8)
		many.custom_minimum_size.x = 590
		v.add_child(many)
		for i: int in d.options.size():
			var o: Dictionary = d.options[i]
			var b := Ui.button(o.label, "Option_%d" % i, func() -> void: act.emit({type = "decide", decision_id = d.id, option_id = o.id, allocations = _amounts.duplicate()}))
			b.disabled = all.size() > 0 and (sum <= 0 or sum > d.pool)
			many.add_child(b)
	else:
		var won := battle.outcome == "won"
		var v := _panel("No enemy is left standing in sight." if won else "Your party has fallen.")
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		row.add_child(Ui.button("New fight", "NewFight", func() -> void: again.emit(), "gold"))
		row.add_child(Ui.button("Look at the map", "Stay", func() -> void:
			battle.outcome = ""
			battle.stay = true
			_middle(s)))
		v.add_child(row)

func _bottom(s: Dictionary) -> void:
	clear(bottom)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	bottom.add_child(row)
	var me := {}
	for u: Dictionary in s.units: if u.id == s.selected_unit_id: me = u
	if s.deployment_pending:
		var v := VBoxContainer.new()
		var head := HBoxContainer.new()
		head.add_theme_constant_override("separation", 14)
		head.add_child(Ui.label("Place your party", 24, Ui.ACCENT, Ui.display()))
		head.add_child(Ui.label("Placing " + me.name if me else "Select a party member, or keep this formation.", 17, Color("#F4E6C6") if me else Color("#B0A287")))
		v.add_child(head)
		v.add_child(Ui.label("Select a hero, then click an amber tile to place them or an ally to swap. Q/E rotates the view.", 17, Color("#D9CDB1")))
		row.add_child(v)
		row.add_child(Ui.button("Confirm formation", "ConfirmFormation", func() -> void: act.emit({type = "confirm_deployment"}), "gold"))
		return
	if me.is_empty():
		row.add_child(Ui.label("Enemy turn in progress…" if s.active_side == "enemy" or battle.acting else "Select a hero portrait or tile to act.", 18, Color("#B0A287")))
	else:
		var pic := TextureRect.new()
		pic.texture = Ui.picture("portraits", me.kind)
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		pic.custom_minimum_size = Vector2(66, 82)
		row.add_child(pic)
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 0)
		v.add_child(Ui.label(me.name, 22, Ui.TEXT, Ui.display()))
		var f: Figure = battle.figures.get(me.id)
		v.add_child(Ui.label("HP %d / %d   AC %d" % [f.hp if f else me.hp, me.hp_max, me.armor_class], 17, Ui.SOFT))
		var mi: Variant = s.get("move_info")
		v.add_child(Ui.label("Move %s / %s   Action: %s   Bonus: %s" % [_n(mi.remaining) if mi else "0", _n(mi.maximum) if mi else "0", "ready" if me.action_available else "spent", "ready" if me.bonus_available else "spent"], 16, Ui.SOFT))
		row.add_child(v)
		var grid := HFlowContainer.new()
		grid.add_theme_constant_override("h_separation", 6)
		grid.add_theme_constant_override("v_separation", 6)
		grid.custom_minimum_size.x = clampf(s.combat_actions.size() * 128.0, 260, 820)
		grid.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		for a: Dictionary in s.combat_actions: grid.add_child(_action(s, a))
		row.add_child(grid)
	var right := HBoxContainer.new()
	right.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	right.add_theme_constant_override("separation", 6)
	row.add_child(right)
	if battle.may_stop: right.add_child(Ui.button("Cancel move (Esc)", "CancelMove", func() -> void: cancel.emit()))
	right.add_child(Ui.button("↺ Q", "TurnLeft", func() -> void: turn.emit(-1)))
	right.add_child(Ui.button("↻ E", "TurnRight", func() -> void: turn.emit(1)))
	if s.initiative_order:
		var e := Ui.button("End Turn", "EndTurn", func() -> void: act.emit({type = "end_turn"}), "rust")
		e.disabled = battle.acting or s.active_side != "player"
		right.add_child(e)

static func _n(v: float) -> String: return str(int(v)) if v == floorf(v) else "%.1f" % v

func _action(s: Dictionary, a: Dictionary) -> Button:
	var b := Ui.button(a.label, "Action_" + a.id, func() -> void: act.emit(Clicks.button(s, a)))
	b.add_theme_font_size_override("font_size", 17)
	b.disabled = battle.acting or not a.get("enabled", true)
	var pic := Ui.picture("icons", a.icon if a.get("icon") else a.id)
	if pic:
		b.icon = pic
		b.expand_icon = true
		b.add_theme_constant_override("icon_max_width", 34)
		b.custom_minimum_size = Vector2(0, 44)
	var tip: String = a.label
	for k: String in ["detail", "description", "reason"]: if a.get(k): tip += "\n" + a[k]
	b.tooltip_text = tip
	if s.get("armed_action_id") == a.id:
		b.add_theme_stylebox_override("normal", Ui.box(Color("#4B381B"), Ui.ACCENT, 12))
		b.add_theme_color_override("font_color", Color("#F4E6C6"))
	return b

## Who is under the mouse, and what an attack on them would do.  All numbers come from the server.
func look_at_unit(f: Figure, aim: Dictionary) -> void:
	card.visible = f != null and not f.scenery and middle.get_child_count() == 0
	if not card.visible: return
	clear(card)
	var u := f.unit
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 1)
	v.add_child(Ui.label(u.name, 20, Color("#E19886") if u.controller == "ai" else Ui.TEXT, Ui.display()))
	v.add_child(Ui.label("Down" if f.hp <= 0 else "HP %d / %d   AC %d" % [f.hp, u.hp_max, u.armor_class], 16, Ui.SOFT))
	if u.get("conditions"): v.add_child(Ui.label(", ".join(u.conditions.map(func(c: String) -> String: return c.capitalize())), 15, Ui.MOVE))
	for e: Dictionary in Signs.told(u, f.hp).slice(0, 6):
		v.add_child(Ui.label(e.label + (" · %d rounds remaining" % e.remaining_rounds if e.get("remaining_rounds") != null else ""), 15, Ui.HEAL))
	if aim:
		var big := "%d%%" % aim.hit_chance
		var about := "to hit"
		if aim.get("save_dc") != null and aim.get("save_ability"):
			big = "%d%%" % aim.save_fail_chance if aim.get("save_fail_chance") != null else "DC %d" % aim.save_dc
			about = "fail save (%s DC %d)" % [aim.save_ability, aim.save_dc]
		elif aim.get("heal_formula"):
			big = aim.heal_formula
			about = "HP"
		var h := HBoxContainer.new()
		h.add_child(Ui.label(big, 28, Ui.ACCENT, Ui.display()))
		h.add_child(Ui.label(about, 16, Ui.SOFT))
		v.add_child(h)
		if aim.get("damage_formula"): v.add_child(Ui.label("%s: %s %s" % [aim.get("attack_name", "Attack"), aim.damage_formula, aim.get("damage_type", "")], 16))
		var also: Array = []
		if aim.get("advantage"): also.append("Advantage")
		if aim.get("disadvantage"): also.append("Disadvantage")
		if aim.get("cover_bonus", 0) > 0: also.append(("Half Cover (+%d)" if aim.cover_degree == "half" else "3/4 Cover (+%d)") % aim.cover_bonus)
		if aim.get("sneak_applied"): also.append("Sneak Attack")
		if aim.get("damage_trait", "none") != "none": also.append((aim.damage_trait as String).capitalize())
		if also: v.add_child(Ui.label(" · ".join(also), 15, Ui.MOVE))
	card.add_child(v)
	card.reset_size()
