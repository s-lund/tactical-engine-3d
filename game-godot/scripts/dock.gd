class_name Dock extends VBoxContainer
## Bottom middle: what the chosen hero can do (BattleHUD.tsx, CombatActionBrowser.tsx, CombatWeaponSets.tsx, FlightMovement.tsx).  From above:
##   drawer   actions, abilities or spells, if one of the tabs is open; spells by level
##   flight   heights to fly to
##   notice   an unconscious hero: the turn ends by itself
##   strip    the weapon or spell that is ready: what to do now, slot, height, confirm, cancel
##   row      the hero, weapons, tabs, sets of weapons, end of turn; or placing the heroes
const COLUMN := 292.0
const HIGH := 262.0      ## of the drawer: three rows and the beginning of a fourth, so that one sees it goes on
var hud: Hud
var battle: Battle
var drawer: Part
var flight: Part
var notice: Part
var strip: Part
var row: Part
var memory := {}      ## hero -> {tab, level}: what was open last
var _aside := ""      ## the weapon or spell for which the drawer has stepped aside, so that the map is free to aim
var _scroll: ScrollContainer
var _hands_open := false
var _armed: Variant = null

func _init(hud_: Hud) -> void:
	hud = hud_
	battle = hud.battle
	name = "Dock"
	mouse_filter = MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 6)
	drawer = Part.new(hud, "Drawer")
	flight = Part.new(hud, "Flight", "Flight movement")
	notice = Part.new(hud, "Notice")
	strip = Part.new(hud, "Strip", "Armed action")
	row = Part.new(hud, "Row")
	for p: Part in [drawer, flight, notice, strip, row]:
		p.size_flags_horizontal = SIZE_SHRINK_CENTER
		add_child(p)

func room() -> float: return maxf(900, hud.root.size.x - 250)

static func groups(s: Dictionary) -> Dictionary:
	var all := Clicks.list(s, "combat_actions")
	return {
		Actions = all.filter(func(a: Dictionary) -> bool: return a.group != "spell" and a.group != "attack"),
		Abilities = all.filter(func(a: Dictionary) -> bool: return a.group == "spell" and a.get("category") != "spell"),
		Spells = all.filter(func(a: Dictionary) -> bool: return a.get("category") == "spell")}

## The open tab of this hero, "" if none, and the chosen level of spells, -1 for all.
func opened(s: Dictionary) -> Dictionary:
	var g := groups(s)
	var m: Dictionary = memory.get(s.get("selected_unit_id"), {tab = "", level = -1})
	var levels := []
	for a: Dictionary in g.Spells: if a.get("spell_level") != null and not int(a.spell_level) in levels: levels.append(int(a.spell_level))
	levels.sort()
	return {groups = g, tab = m.tab if g.get(m.tab) else "", level = m.level if m.level in levels else -1, levels = levels}

func open(tab: String, level := -2) -> void:
	var s := battle.state
	var m: Dictionary = memory.get(s.selected_unit_id, {tab = "", level = -1})
	memory[s.selected_unit_id] = {tab = tab, level = m.level if level == -2 else level}
	_aside = ""
	_armed = s.get("armed_action_id")
	hud.keep_focus(show_state.bind(s))
	if tab: battle.show_hero.call_deferred()

func forget() -> void:
	memory.clear()
	_aside = ""
	_hands_open = false

func show_state(s: Dictionary) -> void:
	var me := Clicks.me(s)
	var usual: bool = me.size() > 0 and not s.deployment_pending and not Clicks.list(s, "initiative_ties")
	var o := opened(s)
	var wide := roundi(room())
	var down: int = _scroll.scroll_vertical if is_instance_valid(_scroll) else 0
	var was: Variant = drawer._shows
	var armed: Variant = s.get("armed_action_id")
	if armed == null: _aside = ""
	elif armed != _armed: _aside = armed
	_armed = armed
	if _aside: o.tab = ""
	var shows: Variant = [me.id, o.tab, o.level, o.groups[o.tab], s.get("armed_action_id"), wide] if usual and o.tab and not hud.questions.open() else null
	if drawer.build(shows, _drawer.bind(s, o)) and was is Array and shows is Array and was.slice(0, 3) == shows.slice(0, 3): _scroll_to.call_deferred(down)
	var casts: bool = s.get("arena") == "quiet_cast"      # a spell outside a fight: nobody walks or changes weapons
	flight.build([me.id, me.get("movement_mode"), Clicks.list(s, "flight_moves"), battle.height, battle.feet(me), s.get("armed_action_id") != null] if usual and not casts and Clicks.list(s, "flight_moves") else null, _flight.bind(s, me))
	var ends: bool = usual and s.get("auto_end_turn", false) and not battle.acting and not s.get("accept_defeat") and battle.outcome == ""
	notice.build([me.name, s.get("death_save_callout")] if ends else null, _notice.bind(s, me))
	var a := Clicks.armed(s)
	strip.build([me.id, a, ["area_target", "selected_target_ids", "cast_slot_choices", "cast_slot_level", "status_aim_height_feet", "cast_target_limit", "cast_requires_confirmation", "condition_choices", "skill_choices", "attackable_unit_ids"].map(func(k: String) -> Variant: return s.get(k)), wide] if usual and a else null, _strip.bind(s, a))
	var f: Figure = battle.figures.get(me.get("id", ""))
	var gear := {}
	for g: Dictionary in Clicks.list(Gear._of(s), "equipment") if not casts and (s.get("world") is Dictionary or s.has("campaign")) else []: if g.id == me.get("id"): gear = g
	var walks: String = Link.playback_of(s).get("kind", "") if battle.acting else ""
	if Clicks.list(s, "initiative_ties"): row.build(null, Callable())
	elif s.deployment_pending: row.build(["place", me.get("name")], _place.bind(me))
	elif me.is_empty(): row.build(["none", s.get("active_side"), battle.acting], _nobody.bind(s))
	else: row.build([me, f.hp if f else 0, s.get("move_info"), Clicks.list(s, "combat_actions"), s.get("armed_action_id"), o.tab, gear, battle.may_stop, walks, s.get("active_side"), wide, _hands_open], _row.bind(s, me, f, o, gear, walks))

func _scroll_to(y: int) -> void:
	await get_tree().process_frame
	if is_instance_valid(_scroll): _scroll.scroll_vertical = y

func _box(p: Part, fill := Ui.PANEL) -> PanelContainer:
	var b := PanelContainer.new()
	b.add_theme_stylebox_override("panel", Ui.box(fill, Ui.BORDER, 12, 10))
	p.add_child(b)
	return b

func _do(a: Dictionary) -> void: if a: hud.act.emit(a)
## A weapon, an action or a spell is taken up: whoever the player was looking at is let go, as in the browser version.
func _take(a: Dictionary) -> void:
	if a.is_empty() or battle.acting: return
	if a.type != "escape": battle.inspected = ""
	_do(a)

# ---------------------------------------------------------------- actions, abilities, spells
func _drawer(s: Dictionary, o: Dictionary) -> void:
	var v := Ui.column(8)
	_box(drawer).add_child(v)
	drawer.accessibility_name = o.tab + " panel"
	var columns := clampi(floori((room() - 60) / (COLUMN + 6)), 2, 4 if o.tab == "Spells" else 3)
	var wide := columns * (COLUMN + 6) + 12
	var head := Ui.row(8)
	head.add_child(Ui.label(o.tab, 20, Ui.ACCENT, Ui.display()))
	if o.tab == "Spells":
		head.accessibility_name = "Spell level quick filter"
		if o.levels.size() > 1:
			head.add_child(Ui.label("Spell level", 16, Color("#E2D6BC")))
			for l: int in [-1] + o.levels: head.add_child(drawer.waits(Ui.choice("All" if l < 0 else "Cantrips" if l == 0 else str(l), "Level_%d" % l, l == o.level, open.bind("Spells", l), "All" if l < 0 else "Cantrips" if l == 0 else "Level %d" % l)))
		var hint := Ui.label("Filter by level; choose a slot after arming.", 15, Color("#B0A287"))
		hint.visible = columns > 3
		head.add_child(hint)
	var gap := Control.new()
	gap.size_flags_horizontal = SIZE_EXPAND_FILL
	head.add_child(gap)
	head.add_child(Ui.button("Close panel", "ClosePanel", open.bind(""), "small"))
	v.add_child(head)
	var shown: Array = o.groups[o.tab].filter(func(a: Dictionary) -> bool: return o.tab != "Spells" or o.level < 0 or a.get("spell_level") == o.level)
	_scroll = ScrollContainer.new()
	_scroll.name = "Cards"
	if o.tab == "Spells": _scroll.accessibility_name = "Spell level filter: " + ("All" if o.level < 0 else "Cantrips" if o.level == 0 else str(o.level))
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.follow_focus = hud.by_keyboard
	var grid := GridContainer.new()
	grid.columns = columns
	for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 6)
	for a: Dictionary in shown: grid.add_child(_card(drawer, s, a, COLUMN))
	_scroll.add_child(grid)
	_scroll.custom_minimum_size = Vector2(wide, 60)
	var fit := func() -> void: _fit(grid)
	grid.minimum_size_changed.connect(fit)
	fit.call_deferred()
	v.add_child(_scroll)

func _fit(grid: Control) -> void: if is_instance_valid(grid) and is_instance_valid(_scroll) and _scroll.is_ancestor_of(grid): _scroll.custom_minimum_size.y = minf(grid.get_combined_minimum_size().y, HIGH)

func _card(p: Part, s: Dictionary, a: Dictionary, wide: float) -> Card:
	var c := Card.new(a, s.get("armed_action_id") == a.id, wide, func() -> void: _take(Clicks.button(battle.state, a)))
	c.mouse_filter = MOUSE_FILTER_PASS      # so that the wheel still moves the list
	p.waits(c, a.get("enabled", true))
	return c

# ---------------------------------------------------------------- flying
func _flight(s: Dictionary, me: Dictionary) -> void:
	var line := Ui.row(8, true)
	_box(flight).add_child(line)
	line.add_child(Ui.label("%s at %d ft" % ["Flying" if me.get("movement_mode") == "flight" else "Standing", battle.feet(me)], 17, Ui.MOVE, Ui.strong()))
	line.add_child(Ui.label("Destination height", 17, Ui.SOFT))
	var free: bool = s.get("armed_action_id") == null
	var heights := []
	for m: Dictionary in s.flight_moves: if not m.height_feet in heights: heights.append(m.height_feet)
	heights.sort()
	for h: float in heights: line.add_child(flight.waits(Ui.choice("%d ft" % h, "Height_%d" % h, battle.height != null and battle.height == h, func() -> void: battle.fly_at(null if battle.height == h else h)), free))
	for m: Dictionary in s.flight_moves:
		if m.x == me.position.x and m.y == me.position.y and battle.height != null and m.height_feet == battle.height: line.add_child(flight.waits(Ui.button("Land here" if m.movement_mode == "ground" else "Move here", "FlyHere", func() -> void: _do(Clicks.fly(battle.state, m)), "gold"), free))
	if battle.height != null: line.add_child(Ui.label("Choose a highlighted tile.", 17, Color("#D9CDB1")))
	_flow(line)

func _notice(s: Dictionary, me: Dictionary) -> void:
	var line := Ui.row(14)
	_box(notice, Color("#2D1410")).add_child(line)
	var c: Variant = s.get("death_save_callout")
	line.add_child(Ui.label(c.text if c is Dictionary and c.get("text") else "%s is unconscious at 0 HP." % me.name, 17, Color("#F3B6A6")))
	line.add_child(Ui.label("Advancing turn…", 17, Ui.SOFT))

# ---------------------------------------------------------------- the weapon or spell that is ready
func _strip(s: Dictionary, a: Dictionary) -> void:
	var line := Ui.row(9, true)
	_box(strip, Color("#2B2012")).add_child(line)
	var id: String = a.id
	var area: bool = a.get("target_filter") == "area"
	var aimed: bool = s.get("area_target") is Dictionary
	var n := Clicks.list(s, "selected_target_ids").size()
	var most := int(s.cast_target_limit) if s.get("cast_target_limit") != null else 1
	var several: bool = id != "bless" and (s.get("cast_requires_confirmation") or most > 1)
	line.add_child(Ui.label(a.label, 20, Ui.ACCENT, Ui.display()))
	var told := Clicks.guide(s)
	if area: told = "Review the highlighted area, then Confirm." if aimed else "Click a tile to preview the area."
	elif id == "guidance": told = "Choose a skill for Guidance." if n else "Click an ally or yourself, then choose a skill."
	line.add_child(Ui.label(told, 17, Color("#D9CDB1")))
	if several: line.add_child(Ui.label("Choose up to %d eligible %s, then Confirm." % [most, "creature" if most == 1 else "creatures"], 17, Color("#D9CDB1")))
	var chance := Clicks.chance(s)
	if chance: line.add_child(Ui.chip(chance, ["#657982", "#1B2226", "#C6D8DF"]))
	if Clicks.list(s, "attackable_unit_ids").any(Clicks.sneaks): line.add_child(Ui.chip("Gold ring: Sneak Attack", ["#8D6B33", "#2D2212", "#E8C57B"]))
	var slots := Clicks.list(s, "cast_slot_choices")
	if slots.size() > 1:
		line.add_child(Ui.label("Spell slot", 17, Color("#E2D6BC")))
		for l: float in slots: line.add_child(strip.waits(Ui.choice("Level %d" % l, "Slot_%d" % l, l == (s.cast_slot_level if s.get("cast_slot_level") != null else 1.0), func() -> void: _do(Clicks.slot(battle.state, int(l))))))
	if id == "fireball" and aimed and s.get("status_aim_height_feet") != null:
		var feet := int(s.status_aim_height_feet)
		line.add_child(Ui.label("Aim elevation: %d ft" % feet, 17, Color("#E2D6BC")))
		line.add_child(strip.waits(Ui.button("−5 ft", "AimLower", func() -> void: _do(Clicks.aim_height(battle.state, feet - 5)), "small", "Aim 5 feet lower"), feet >= 5))
		line.add_child(strip.waits(Ui.button("+5 ft", "AimHigher", func() -> void: _do(Clicks.aim_height(battle.state, feet + 5)), "small", "Aim 5 feet higher")))
	var empty := id in Clicks.EMPTY_AREA
	if id == "faerie_fire":
		for c: String in ["blue", "green", "violet"]: line.add_child(strip.waits(Ui.button("Cast %s outline" % c, "Confirm_" + c, func() -> void: _do(Clicks.confirm(battle.state, c)), "gold"), aimed and n >= 1))
	elif id in ["bless", "turn_undead"] or area or several:
		line.add_child(strip.waits(Ui.button("Confirm area" if empty else "Confirm (%d%s)" % [n, "/%d" % most if id == "bless" else ""], "Confirm", func() -> void: _do(Clicks.confirm(battle.state)), "gold"), (empty or n >= 1) and (aimed or not area)))
	for c: String in Clicks.list(s, "condition_choices"): line.add_child(strip.waits(Ui.button("Cast: Blinded" if c == "blinded" else "Cast: Deafened", "Condition_" + c, func() -> void: _do(Clicks.condition(battle.state, c)), "gold")))
	if id == "guidance" and n: for k: String in Clicks.list(s, "skill_choices"): line.add_child(strip.waits(Ui.button(k.replace("_", " "), "Skill_" + k, func() -> void: _do(Clicks.skill(battle.state, k)), "small")))
	line.add_child(strip.waits(Ui.button("Cancel", "CancelAim", func() -> void: _do(Clicks.disarm(battle.state)))))
	_flow(line)

## A row that breaks, only as wide as it has to be.
func _flow(line: Container) -> void:
	var sum := 0.0
	for c: Control in line.get_children():
		c.size_flags_vertical = SIZE_SHRINK_CENTER
		sum += c.get_combined_minimum_size().x + 9
	line.custom_minimum_size.x = minf(sum + 2, room() - 40)

# ---------------------------------------------------------------- the row at the bottom
func _utilities(s: Dictionary) -> VBoxContainer:
	var v := Ui.column(6)
	v.size_flags_vertical = SIZE_SHRINK_CENTER
	if battle.may_stop: v.add_child(Ui.button("Cancel move (Esc)", "CancelMove", func() -> void: hud.cancel.emit()))
	var line := Ui.row(6)
	var ways: Array = [["↺ Q", "TurnLeft", -1, "Rotate CCW (Q)", "Rotate camera counter-clockwise (Q)"], ["↻ E", "TurnRight", 1, "Rotate CW (E)", "Rotate camera clockwise (E)"]]
	for w: Array in ways:
		var b := Ui.button(w[0], w[1], func() -> void: hud.turn.emit(w[2]), "small", w[3])
		b.tooltip_text = w[4]
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		line.add_child(b)
	v.add_child(line)
	if not s.get("arena", "") in ["quiet_cast", "object_round"]: v.add_child(row.waits(Ui.button("End Turn", "EndTurn", func() -> void: hud.act.emit({type = "end_turn"}), "rust"), s.get("active_side") == "player"))
	return v

func _place(me: Dictionary) -> void:
	var line := Ui.row(18)
	_box(row).add_child(line)
	line.accessibility_name = "Party deployment"
	var v := Ui.column(4)
	var head := Ui.row(14)
	head.add_child(Ui.label("Place your party", 24, Ui.ACCENT, Ui.display()))
	head.add_child(Ui.label("Placing " + me.name if me else "Select a party member, or keep this formation.", 17, Color("#F4E6C6") if me else Color("#B0A287")))
	v.add_child(head)
	v.add_child(Ui.words("Select a hero or portrait, then click an amber tile to place them or an ally to swap. On the map, ←/→ or [/] cycles tiles, Enter places, Esc clears focus, and Q/E rotates the view.", minf(room() - 300, 860)))
	line.add_child(v)
	var b := row.waits(Ui.button("Confirm formation", "ConfirmFormation", func() -> void: hud.act.emit({type = "confirm_deployment"}), "gold"))
	b.size_flags_vertical = SIZE_SHRINK_CENTER
	line.add_child(b)

func _nobody(s: Dictionary) -> void:
	var line := Ui.row(18)
	_box(row).add_child(line)
	var l := Ui.label("Enemy turn in progress…" if s.get("active_side") == "enemy" else "Select a hero portrait or tile to act.", 18, Color("#B0A287"))
	l.size_flags_vertical = SIZE_SHRINK_CENTER
	line.add_child(l)
	line.add_child(_utilities(s))

func _row(s: Dictionary, me: Dictionary, f: Figure, o: Dictionary, gear: Dictionary, doing: String) -> void:
	var line := Ui.row(18)
	_box(row).add_child(line)
	var hero := _hero(s, me, f.hp if f else int(me.hp), doing)
	line.add_child(hero)
	var effects := Clicks.list(me, "effects")
	if effects:
		var scroll := ScrollContainer.new()
		scroll.name = "Effects"
		scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		var all := Vitals.effects(effects, 230)
		scroll.add_child(all)
		scroll.custom_minimum_size = Vector2(246, 104)
		if effects.size() > 4: scroll.focus_mode = FOCUS_ALL
		scroll.accessibility_name = "Effects (%d)" % effects.size()
		line.add_child(scroll)
	var can := Ui.row(8, true)
	can.size_flags_vertical = SIZE_SHRINK_CENTER
	var attacks: Array = Clicks.list(s, "combat_actions").filter(func(a: Dictionary) -> bool: return a.group == "attack")
	can.accessibility_name = ", ".join((["Weapon attacks"] if attacks else []) + (["Combat weapon sets"] if gear else []))
	for a: Dictionary in attacks: can.add_child(_card(row, s, a, 218))
	for k: String in o.groups:
		if o.groups[k].is_empty(): continue
		var b := Ui.choice("%s  %d" % [k, o.groups[k].size()], "Tab_" + k, o.tab == k, func() -> void: open("" if o.tab == k else k), "%s %d" % [k, o.groups[k].size()])
		b.custom_minimum_size.y = 58
		b.add_theme_font_size_override("font_size", 18)
		can.add_child(row.waits(b))
	if gear: _weapons(can, gear)
	line.add_child(can)
	var sum := 0.0
	for c: Control in can.get_children(): sum += c.get_combined_minimum_size().x + 8
	can.custom_minimum_size.x = clampf(sum + 2, 60, room() - 500 - (264 if effects else 0))
	line.add_child(_utilities(s))

func _hero(s: Dictionary, me: Dictionary, hp: int, doing: String) -> VBoxContainer:
	var v := Ui.column(4)
	v.size_flags_vertical = SIZE_SHRINK_CENTER
	var head := Ui.row(10)
	var name_ := Ui.label(me.name, 21, Ui.TEXT, Ui.display())
	name_.size_flags_horizontal = SIZE_EXPAND_FILL
	head.add_child(name_)
	head.add_child(Ui.label("HP %d/%d" % [hp, me.hp_max], 17, Color("#D9CDB1"), Ui.strong()))
	v.add_child(head)
	v.add_child(Ui.Bar.new(hp / maxf(1, me.hp_max), Ui.blood(hp / maxf(1, me.hp_max)), 260))
	if me.get("hp_max_reduction"): v.add_child(Vitals.loss(me.hp_max_reduction))
	var mi: Dictionary = s.move_info if s.get("move_info") is Dictionary else {}
	var left: Variant = mi.remaining if mi.get("remaining") != null else me.get("movement_remaining")
	var most: Variant = mi.maximum if mi.get("maximum") != null else me.get("movement_max")
	if left != null and most != null and s.get("arena") != "quiet_cast":
		var way := Ui.row(8)
		if most > 0: way.add_child(Ui.Bar.new(left / most, Ui.MOVE, 160, 7, mini(10, ceili(most))))
		way.add_child(Ui.label("Move %s/%s" % [_n(left), _n(most)], 16, Ui.SOFT))
		v.add_child(way)
	var pips := Ui.row(12)
	for p: Array in [["◆", "Action", me.get("action_available") == true, "#C9A24A"], ["◇", "Bonus", me.get("bonus_available") != false, "#E0A95C"], ["▲", "React", me.get("reaction_available") != false, "#A9C2CC"]]:
		var one := Ui.row(4)
		one.add_child(Ui.label(p[0], 16, Color(p[3]) if p[2] else Color("#5F5647")))
		var l := Ui.label(p[1] if p[0] == "▲" else "%s: %s" % [p[1], "ready" if p[2] else "spent"], 16, Color("#E2D6BC") if p[2] else Color("#7A6F5D"))
		if p[0] == "▲":
			l.tooltip_text = "Reaction ready" if p[2] else "Reaction spent"
			l.accessibility_name = l.tooltip_text
			l.mouse_filter = MOUSE_FILTER_PASS
		one.add_child(l)
		pips.add_child(one)
	v.add_child(pips)
	var tags := Ui.row(6, true)
	if me.get("extra_action"): tags.add_child(Ui.chip("Action Surge ready", ["#8D6B33", "#2D2212", "#E8C57B"]))
	if me.get("divine_order"): tags.add_child(Ui.chip("Protector" if me.divine_order == "protector" else me.divine_order))
	if doing == "move": tags.add_child(Ui.chip("Moving — Esc stops" if battle.may_stop else "Enemy moving…", ["#657982", "#1B2226", "#A9C2CC"]))
	elif doing: tags.add_child(Ui.chip("Combat…", ["#983F2B", "#301511", "#F1B2A0"]))
	if tags.get_child_count(): v.add_child(tags)
	return v

static func _n(v: float) -> String: return str(int(v)) if v == floorf(v) else "%.1f" % v

func _weapons(into: Container, gear: Dictionary) -> void:
	var names := {}
	for list: Array in gear.options.values(): for i: Dictionary in list: names[i.id] = i.name
	var cost := "Free" if gear.get("switch_cost") == "free" else "Action"
	for i: int in gear.equipped.weapon_sets.size():
		var set_: Dictionary = gear.equipped.weapon_sets[i]
		var on: bool = gear.equipped.active_set == i
		var holds := " + ".join([set_.main_hand, set_.off_hand].filter(func(x: Variant) -> bool: return x is String and x != "").map(func(x: String) -> String: return names.get(x, x)))
		if holds == "": holds = "Empty hands"
		var c := Card.new({id = "set_%d" % i, label = "Set %d · %s" % [i + 1, "Active" if on else cost], detail = holds, group = "attack"}, on, 218, func() -> void: _take(Clicks.weapons(battle.state, i)))
		c.name = "Set_%d" % (i + 1)
		c.accessibility_name = "%s weapon set %d: %s" % ["Active" if on else "Switch to", i + 1, holds]
		into.add_child(row.waits(c, not on and gear.can_switch))
	var hands := Clicks.list(gear, "combat_hand_actions") if not battle.state.has("campaign") else []
	if hands:
		into.add_child(Ui.choice("Draw / Stow / Shield%s %s" % [" · 1 Free" if gear.get("free_weapon_available") else " · Action", "▾" if _hands_open else "▸"], "Hands", _hands_open, func() -> void:
			_hands_open = not _hands_open
			hud.keep_focus(show_state.bind(battle.state)), "Draw / Stow / Shield"))
		if _hands_open:
			for h: Dictionary in hands:
				var b := Ui.button(h.label, "Hand_" + h.id, func() -> void: _take({type = "world", action_id = h.id}), "small")
				if h.get("reason"): b.tooltip_text = h.reason
				into.add_child(row.waits(b, h.enabled))
	var note: Variant = gear.switch_reason if gear.get("switch_reason") != null else gear.get("switch_note")
	if note: into.add_child(Ui.words(note, 230, 15, Color("#B0A287")))
