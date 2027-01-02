class_name Gear extends Sheet
## Equipment and what lies around to be taken (EquipmentPanel.tsx; in the campaign CampaignEquipment in CampaignHUD.tsx).  There it is a long list on the side; here everything of one hero is in sight at once.
const SLOTS := ["head", "neck", "cloak", "armor", "hands", "belt", "boots", "ring_left", "ring_right"]
const HALF := 560.0
var who := ""      ## the hero who is shown
var all_open := false      ## for tests: every list is unfolded at the same time
var _open := ""      ## the choice that is unfolded

func _init(hud_: Hud) -> void: super(hud_, "Gear", "Equipment & loot")

## Where the equipment is listed.
static func _of(s: Dictionary) -> Dictionary: return s.campaign if s.has("campaign") else s.world

static func title(world: Dictionary) -> String:
	if world.has("services"): return "Equipment & carried items"
	var n := Clicks.list(world, "loot_sources").size()
	return "Equipment & loot" + (" · %d source(s)" % n if n else "")

static func number(n: float) -> String: return str(int(n)) if n == floorf(n) else String.num(n, 3)

func close() -> void:
	_open = ""
	super()

func _show(s: Dictionary) -> void:
	if s.has("campaign") and s.mode != "explore":
		close()
		return
	var rows := Clicks.list(_of(s), "equipment")
	if rows and not rows.any(func(r: Dictionary) -> bool: return r.id == who): who = s.selected_unit_id if rows.any(func(r: Dictionary) -> bool: return r.id == s.get("selected_unit_id")) else rows[0].id
	part.build([rows, Clicks.list(_of(s), "loot_sources"), not s.has("campaign") or District.open(s.campaign), who, _open, all_open, roundi(hud.root.size.y)], _build.bind(s, rows))
	part.busy(hud.battle.acting)

func _again() -> void: hud.keep_focus(show_state.bind(hud.battle.state))

func _do(id: String) -> void:
	_open = ""
	if hud.battle.state.has("campaign"): hud.story.sends(intent(id))
	else: hud.act.emit(Clicks.world(id))

## The same choice in the words of the campaign.
static func intent(id: String) -> Dictionary:
	var p := id.split(":")
	var of := func(from: int, to: int) -> String: return ":".join(p.slice(from, to))
	match p[1]:
		"switch": return {type = "switch_weapons", hero = p[2], preset = int(p[3])}
		"transfer": return {type = "transfer_gear", sender = p[2], item = of.call(3, p.size() - 2), recipient = p[-2], quality = p[-1] if p[-1] else null}
	var hand := p[3] in ["main_hand", "off_hand"]
	var item: String = of.call(4, p.size() - (1 if hand else 0))
	var r := {type = "equip", hero = p[2], slot = p[3], item = null if item == "-" else item}
	if hand: r.preset = int(p[-1])
	return r

func _button(text: String, name_: String, id: String, may: bool, says := "") -> Button: return part.waits(Ui.button(text, name_, _do.bind(id), "small", says), may)

func _build(s: Dictionary, rows: Array) -> void:
	var v := Ui.column(12)
	part.add_child(v)
	head(v, title(_of(s)))
	var all := roll(v, "GearBody", HALF * 2 + 24, 150)
	if s.has("campaign") and not District.open(s.campaign): rows = rows.map(func(r: Dictionary) -> Dictionary: return r.merged({can_manage = false, can_switch = false}, true))
	var may: bool = rows.any(func(r: Dictionary) -> bool: return r.can_manage)
	for l: Dictionary in Clicks.list(_of(s), "loot_sources"): all.add_child(_loot(l, may))
	if rows.is_empty(): all.add_child(Ui.words("Create a saved party to manage personal equipment.", HALF * 2, 18))
	else:
		var tabs := Ui.row(8, true)
		tabs.custom_minimum_size.x = HALF * 2 + 24
		for r: Dictionary in rows:
			var b := Ui.choice("%s · %.1f / %s lb" % [r.name, round(r.weight * 10.0) / 10.0, number(r.capacity)], "Bearer_" + r.id, r.id == who, func() -> void:
				who = r.id
				_open = ""
				_again())
			b.set_meta("group", "bearers")
			b.add_theme_font_size_override("font_size", 18)
			tabs.add_child(b)
		all.add_child(tabs)
		for r: Dictionary in rows: if r.id == who: all.add_child(_hero(r, rows))

func _loot(l: Dictionary, may: bool) -> Control:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Ui.box(Color("#15100C"), Color("#8D6B33"), 14))
	var v := Ui.column(7)
	p.add_child(v)
	var row := Ui.row(12)
	var about := Ui.column(0)
	about.size_flags_horizontal = SIZE_EXPAND_FILL
	about.add_child(Ui.words(l.label, HALF, 19, Color("#F4E6C6")))
	about.add_child(Ui.label("Optional pickup. Items too heavy remain here.", 16, Color("#B0A287")))
	row.add_child(about)
	var b := _button("Collect what we can carry", "Loot_" + l.id, "gear:loot:%s:*" % l.id, may)
	b.size_flags_vertical = SIZE_SHRINK_CENTER
	row.add_child(b)
	v.add_child(row)
	var two := GridContainer.new()
	two.columns = 2
	two.add_theme_constant_override("h_separation", 24)
	two.add_theme_constant_override("v_separation", 5)
	for i: Dictionary in l.items:
		var one := Ui.row(10)
		var t := Ui.words("%s ×%d · %s lb each" % [i.name, i.qty, number(i.weight)], HALF - 90, 17)
		t.size_flags_horizontal = SIZE_EXPAND_FILL
		one.add_child(t)
		one.add_child(_button("Take", "Take_%s_%s" % [l.id, i.id], "gear:loot:%s:%s" % [l.id, i.id], may, "Take " + i.name))
		two.add_child(one)
	v.add_child(two)
	return p

func _hero(r: Dictionary, rows: Array) -> Control:
	var both := Ui.row(24)
	var left := Ui.column(10)
	var right := Ui.column(6)
	for c: Control in [left, right]:
		c.custom_minimum_size.x = HALF
		both.add_child(c)
	if r.get("armor_class") != null: left.add_child(Ui.words("AC %s · %s" % [number(r.armor_class), r.get("attack_name", "")], HALF, 18, Color("#E8C57B")))
	for w: String in Clicks.list(r, "armor_warnings"): left.add_child(Ui.words(w, HALF, 16, Color("#E0A95C")))
	if r.get("armor_timing_note"): left.add_child(Ui.words(r.armor_timing_note, HALF, 15, Color("#A89B83")))
	var grid := GridContainer.new()
	grid.columns = 3
	for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 8)
	for slot: String in SLOTS: grid.add_child(_pick(slot, r.equipped.get(slot), r.options.get(slot), r, (HALF - 16) / 3, "%s %s" % [r.name, slot.replace("_", " ")], "gear:equip:%s:%s:" % [r.id, slot]))
	left.add_child(grid)
	var s_camp := hud.battle.state.has("campaign")
	var sets := Ui.row(10)
	for i: int in r.equipped.weapon_sets.size():
		var w: Dictionary = r.equipped.weapon_sets[i]
		var on: bool = r.equipped.active_set == i
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", Ui.box(Color("#1D160F"), Ui.ACCENT if on else Color("#4A3D2F"), 11))
		p.size_flags_vertical = SIZE_SHRINK_BEGIN
		var v := Ui.column(7)
		p.add_child(v)
		var line := Ui.row(8)
		var t := Ui.label("Weapon set %d%s" % [i + 1, " · Active" if on else ""], 17, Color("#F4E6C6") if on else Ui.TEXT, Ui.strong())
		t.size_flags_horizontal = SIZE_EXPAND_FILL
		t.custom_minimum_size.y = 34
		t.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		line.add_child(t)
		if not on: line.add_child(_button("Switch to set %d" % (i + 1) if s_camp else "Switch", "Switch_%d" % i, "gear:switch:%s:%d" % [r.id, i], r.can_switch))
		v.add_child(line)
		for hand: String in ["main_hand", "off_hand"]: v.add_child(_pick(hand, w.get(hand), r.options.get(hand), r, HALF / 2 - 29, "%s set %d %s" % [r.name, i + 1, hand.replace("_", " ")], "gear:equip:%s:%s:" % [r.id, hand], ":%d" % i))
		sets.add_child(p)
	left.add_child(sets)
	if r.get("switch_note"): left.add_child(Ui.words(r.switch_note, HALF, 15, Color("#A89B83")))
	if Clicks.list(r, "cargo"): left.add_child(Ui.words("Shared supplies carried: " + ", ".join(r.cargo), HALF, 16, Color("#B0A287")))
	right.add_child(Ui.label("Carried items", 20, Ui.ACCENT, Ui.display()))
	for i: int in r.carried.size(): right.add_child(_carried(r, r.carried[i], i, rows))
	return both

func _carried(r: Dictionary, item: Dictionary, at: int, rows: Array) -> Control:
	var v := Ui.column(4)
	var line := Ui.row(8)
	var camp := hud.battle.state.has("campaign")
	var charge_text := " · %d/7 charges" % int(item.charges) if item.get("charges") != null else ""
	var t := Ui.words("%s%s%s ×%d · %s lb" % [item.name, District.quality(item.get("quality")), charge_text, item.qty, number(item.weight * item.qty)], HALF - 270, 17)
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	t.size_flags_vertical = SIZE_SHRINK_CENTER
	line.add_child(t)
	if not camp: line.add_child(_button("Leave one here", "Drop_%d" % at, "gear:drop:%s:%s" % [r.id, item.id], r.can_manage, "Leave one %s here" % item.name))
	var others := rows.filter(func(x: Dictionary) -> bool: return x.id != r.id)
	var key := "give %d" % at
	if others:
		var b := _unfold("Give one to…", "Give_%d" % at, key, r.can_manage, "Transfer %s%s from %s" % [item.name, District.quality(item.get("quality")) if camp else "", r.name])
		line.add_child(b)
	v.add_child(line)
	if _open == key or all_open:
		var to := Ui.row(6, true)
		to.alignment = FlowContainer.ALIGNMENT_END
		for x: Dictionary in others: to.add_child(_option(x.name, "Give_%d_%s" % [at, x.id], "gear:transfer:%s:%s:%s%s" % [r.id, item.id, x.id, ":%s" % (item.quality if item.get("quality") else "") if camp else ""], r.can_manage, false, "Transfer %s from %s" % [item.name, r.name]))
		v.add_child(to)
	return v

func _unfold(text: String, name_: String, key: String, may: bool, says: String) -> Button:
	var b := Ui.fold(text, name_, _open == key, func() -> void:
		_open = "" if _open == key else key
		_again())
	b.accessibility_name = says
	b.add_theme_font_size_override("font_size", 16)
	return part.waits(b, may)

func _option(text: String, name_: String, id: String, may: bool, on: bool, of: String) -> Button:
	var b := Ui.choice(text, name_, on, func() -> void:
		if on:
			_open = ""
			_again()
		else: _do(id), "%s: %s" % [of, text])
	b.set_meta("group", "options")
	b.set_meta("sends", "" if on else id)
	return part.waits(b, may)

## What is worn somewhere, and what could be worn there instead.
func _pick(slot: String, now: Variant, from: Variant, r: Dictionary, wide: float, says: String, id: String, end := "") -> Control:
	var v := Ui.column(3)
	v.custom_minimum_size.x = wide
	var worn: String = now if now is String and now != "" else "-"
	var all: Array = [{id = "-", name = "Empty"}] + (from if from is Array else [])
	v.add_child(Ui.label(slot.replace("_", " ").capitalize(), 15, Ui.SOFT))
	var text := "Empty" if worn == "-" else worn.replace("_", " ")
	for o: Dictionary in all: if o.id == worn: text = o.name
	var key := says
	var b := _unfold(text, "Slot_" + id + end, key, r.can_manage and (all.size() > 1 or worn != "-"), "%s: %s" % [says, text])
	b.custom_minimum_size.x = wide
	b.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	b.tooltip_text = text
	v.add_child(b)
	if _open == key or all_open: for o: Dictionary in all:
		var c := _option(o.name, "Wear_%s%s%s" % [id, o.id, end], id + o.id + end, r.can_manage, o.id == worn, says)
		c.custom_minimum_size.x = wide
		c.alignment = HORIZONTAL_ALIGNMENT_LEFT
		c.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(c)
	return v
