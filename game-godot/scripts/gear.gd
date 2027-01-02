class_name Gear extends Sheet
## BG3-style Equipment & Carried Items sheet with live 3D HeroStand try-on, 9 paperdoll body slots,
## Weapon Sets 1 & 2, Attunement tracker (X/3 or X/4 for L13 Thief), metric carry weight,
## reusable ItemGrid (category filters + Order By Date Found / Weight / Price / Rarity / Type / Name),
## and ItemTip side-by-side comparison inspector with Equip, Attune, Identify, Use, and Transfer actions.

const SLOTS := ["head", "neck", "cloak", "armor", "hands", "belt", "boots", "ring_left", "ring_right"]
const LEFT_SLOTS := ["head", "cloak", "armor", "hands", "boots"]
const RIGHT_SLOTS := ["neck", "belt", "ring_left", "ring_right"]
const SHEET_WIDE := 1480.0
const LEFT_WIDE := 690.0
const RIGHT_WIDE := 766.0

var who := ""      ## active hero id
var all_open := false      ## for tests: unfold slot dropdowns
var _open := ""      ## unfolded slot key
var _selected_key := ""      ## currently selected carried item key
var _selected_item := {}      ## currently selected carried item dict
var _hovered_item := {}      ## currently hovered carried/slot item dict
var _use_target := ""      ## target hero id for out-of-combat consumable use
var _cat_filter := "all"
var _sort_by := "date_found"
var _sort_asc := false
var _search_query := ""

var _stand: HeroStand
var _stand_caption: Label
var _tip: ItemTip
var _grid: ItemGrid
var _active_row := {}
var _active_rows: Array = []
var _last_dress_spec := {}

func _init(hud_: Hud) -> void:
	super(hud_, "Gear", "Equipment & loot")

func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		if is_instance_valid(_stand) and not _stand.is_inside_tree():
			_stand.free()

## Where the equipment is listed.
static func _of(s: Dictionary) -> Dictionary: return s.campaign if s.has("campaign") else s.world

static func title(world: Dictionary) -> String:
	if world.has("services"): return "Equipment & carried items"
	var n := Clicks.list(world, "loot_sources").size()
	return "Equipment & loot" + (" · %d source(s)" % n if n else "")

static func number(n: float) -> String: return str(int(n)) if n == floorf(n) else String.num(n, 3)

## Shared hero record/unit lookup & live HeroStand 3D Try-On driver (used by both Gear and Camp.Trade).
static func find_hero_record(state: Dictionary, hero_id: String) -> Dictionary:
	if state.has("campaign") and state.campaign is Dictionary:
		for p: Variant in Clicks.list(state.campaign, "party"):
			if p is Dictionary and p.get("unit") is Dictionary and str(p.unit.get("id", "")) == hero_id:
				if p.get("record") is Dictionary: return p.record
	if Roster._known.has(hero_id) and Roster._known[hero_id] is Dictionary:
		return Roster._known[hero_id]
	return {}

static func find_hero_unit(state: Dictionary, hero_id: String) -> Dictionary:
	if state.has("campaign") and state.campaign is Dictionary:
		for p: Variant in Clicks.list(state.campaign, "party"):
			if p is Dictionary and p.get("unit") is Dictionary and str(p.unit.get("id", "")) == hero_id:
				return p.unit
	for u: Variant in Clicks.list(state, "units"):
		if u is Dictionary and str(u.get("id", "")) == hero_id: return u
	return {}

static func preview_stand(stand: HeroStand, state: Dictionary, hero_id: String, preview_item_id := "") -> Dictionary:
	if not is_instance_valid(stand): return {}
	var rec := find_hero_record(state, hero_id)
	var unit := find_hero_unit(state, hero_id)
	var species := str(rec.get("species_id", "human"))
	var size_ := str(rec.get("size", "medium"))
	var raw_look: Variant = rec.get("look")
	if not rec.is_empty() and HeroLook.may(species) and HeroLook.good(raw_look):
		var clean_look := HeroLook.clean(raw_look)
		var spec := HeroGear.preview(rec, state, {item_id = preview_item_id}) if preview_item_id != "" else HeroGear.resolve(rec, state, unit)
		stand.show_dressed(clean_look, spec, species, size_)
		return spec
	var kind_ := str(unit.get("kind", rec.get("kind", "")))
	if kind_ != "": stand.show_kind(kind_)
	return {}

func _ensure_stand() -> HeroStand:
	if not is_instance_valid(_stand):
		_stand = HeroStand.new()
		_stand.custom_minimum_size = Vector2(260, 320)
		_stand.size_flags_horizontal = SIZE_EXPAND_FILL
		_stand.size_flags_vertical = SIZE_EXPAND_FILL
	return _stand

func _detach_stand() -> void:
	if is_instance_valid(_stand) and _stand.get_parent():
		_stand.get_parent().remove_child(_stand)

func close() -> void:
	_open = ""
	_hovered_item = {}
	_detach_stand()
	super()

func _show(s: Dictionary) -> void:
	if s.has("campaign") and s.mode != "explore":
		close()
		return
	var rows := Clicks.list(_of(s), "equipment")
	if rows and not rows.any(func(r: Dictionary) -> bool: return r.id == who):
		who = s.selected_unit_id if rows.any(func(r: Dictionary) -> bool: return r.id == s.get("selected_unit_id")) else rows[0].id
	var key := [rows, Clicks.list(_of(s), "loot_sources"), not s.has("campaign") or District.open(s.campaign), who, _open, all_open, roundi(hud.root.size.y)]
	if typeof(key) != typeof(part._shows) or key != part._shows:
		_detach_stand()
	part.build(key, _build.bind(s, rows))
	part.busy(hud.battle.acting)

func _again() -> void: hud.keep_focus(show_state.bind(hud.battle.state))

func _do(id: String) -> void:
	_open = ""
	if hud.battle.state.has("campaign"): hud.story.sends(intent(id))
	else: hud.act.emit(Clicks.world(id))

func _send_campaign(payload: Dictionary) -> void:
	_open = ""
	if hud.battle.state.has("campaign"): hud.story.sends(payload)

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

func _button(text: String, name_: String, id: String, may: bool, says := "") -> Button:
	return part.waits(Ui.button(text, name_, _do.bind(id), "small", says), may)

func _build(s: Dictionary, rows: Array) -> void:
	_active_rows = rows
	_active_row = {}
	var v := Ui.column(10)
	v.custom_minimum_size.x = minf(SHEET_WIDE, hud.root.size.x - 80.0)
	part.add_child(v)
	head(v, title(_of(s)))
	if s.has("campaign") and not District.open(s.campaign):
		rows = rows.map(func(r: Dictionary) -> Dictionary: return r.merged({can_manage = false, can_switch = false}, true))
	var may: bool = rows.any(func(r: Dictionary) -> bool: return r.can_manage)
	var loot_list := Clicks.list(_of(s), "loot_sources")
	if not loot_list.is_empty():
		var loot_box := Ui.column(8)
		for l: Dictionary in loot_list: loot_box.add_child(_loot(l, may))
		v.add_child(loot_box)
	if rows.is_empty():
		v.add_child(Ui.words("Create a saved party to manage personal equipment.", 760.0, 18))
		return

	# 4-Hero selector strip with portraits, metric carry weight, and attunement badge
	var tabs := Ui.row(8, true)
	tabs.custom_minimum_size.x = v.custom_minimum_size.x
	for r: Dictionary in rows:
		var on: bool = r.id == who
		var wt_str := Metric.of("%.1f / %s lb" % [round(float(r.weight) * 10.0) / 10.0, number(float(r.capacity))])
		var att_n := int(r.get("attuned_count", 0))
		var att_max := int(r.get("max_attunement_slots", 3))
		var lbl := "%s · %s" % [r.name, wt_str]
		if s.has("campaign"): lbl += " · ◆ %d/%d" % [att_n, att_max]
		var b := Ui.choice(lbl, "Bearer_" + r.id, on, func() -> void:
			who = r.id
			_open = ""
			_selected_key = ""
			_selected_item = {}
			_hovered_item = {}
			_use_target = r.id
			_again())
		b.set_meta("group", "bearers")
		b.add_theme_font_size_override("font_size", 16)
		var unit := find_hero_unit(s, r.id)
		var pic := Ui.portrait_picture(unit) if not unit.is_empty() else null
		if pic:
			b.icon = Ui.thumbnail(pic, 24.0)
			b.add_theme_constant_override("icon_max_width", 24)
		tabs.add_child(b)
	v.add_child(tabs)

	for r: Dictionary in rows:
		if r.id == who:
			_active_row = r
			break
	if _active_row.is_empty(): _active_row = rows[0]
	if _use_target == "" or not rows.any(func(x: Dictionary) -> bool: return x.id == _use_target):
		_use_target = _active_row.id

	# Main body: Left (Paperdoll + Live 3D HeroStand + Weapon Sets) | Right (Carried ItemGrid + ItemTip Inspector)
	var body := Ui.row(18)
	v.add_child(body)

	var left := _build_paperdoll(s, _active_row)
	left.custom_minimum_size.x = LEFT_WIDE
	body.add_child(left)

	var right := _build_inventory_pane(s, _active_row, rows)
	right.size_flags_horizontal = SIZE_EXPAND_FILL
	right.custom_minimum_size.x = maxf(540.0, v.custom_minimum_size.x - LEFT_WIDE - 18.0)
	body.add_child(right)

	# Initialize 3D preview & inspector cleanly
	_refresh_try_on(s, _hovered_item if not _hovered_item.is_empty() else _selected_item)
	_refresh_inspector(s, _hovered_item if not _hovered_item.is_empty() else _selected_item)

func _build_paperdoll(s: Dictionary, r: Dictionary) -> VBoxContainer:
	var col := Ui.column(8)
	# Status summary bar: AC, Attack, Attunement badge, Metric carry weight
	var stats := Ui.row(8, true)
	col.add_child(stats)
	if r.get("armor_class") != null:
		stats.add_child(Ui.chip("AC %s" % number(float(r.armor_class)), ["#C9A24A", "#2C200E", "#F6E2A8"], 15))
	if str(r.get("attack_name", "")) != "":
		stats.add_child(Ui.chip(str(r.attack_name), ["#5E5245", "#1E1A16", "#E2D6BC"], 15))
	var att_n := int(r.get("attuned_count", 0))
	var att_max := int(r.get("max_attunement_slots", 3))
	var att_col := ["#3D92EE", "#10243E", "#BAE6FD"] if att_n < att_max else ["#C2622E", "#31190B", "#FDBA74"]
	stats.add_child(Ui.chip("Attuned %d / %d" % [att_n, att_max], att_col, 15))
	var wt_frac := clampf(float(r.weight) / maxf(1.0, float(r.capacity)), 0.0, 1.0)
	var wt_chip := Metric.of("Carry %.1f / %s lb" % [round(float(r.weight) * 10.0) / 10.0, number(float(r.capacity))])
	stats.add_child(Ui.chip(wt_chip, ["#983F2B", "#301511", "#F1B2A0"] if wt_frac >= 0.95 else ["#5E5245", "#1E1A16", "#D2C5AC"], 15))

	for w: String in Clicks.list(r, "armor_warnings"):
		col.add_child(Ui.words(w, LEFT_WIDE, 15, Color("#E0A95C")))
	if r.get("armor_timing_note"):
		col.add_child(Ui.words(str(r.armor_timing_note), LEFT_WIDE, 14, Color("#A89B83")))

	# 3-column paperdoll: Left body slots | Center 3D HeroStand | Right body slots
	var doll := Ui.row(10)
	col.add_child(doll)

	var left_slots := Ui.column(6)
	left_slots.custom_minimum_size.x = 196.0
	for slot: String in LEFT_SLOTS:
		left_slots.add_child(_slot_card(slot, r.equipped.get(slot), r.options.get(slot), r, 196.0, "%s %s" % [r.name, slot.replace("_", " ")], "gear:equip:%s:%s:" % [r.id, slot]))
	doll.add_child(left_slots)

	# Center 3D HeroStand try-on stage
	var stage_panel := PanelContainer.new()
	stage_panel.size_flags_horizontal = SIZE_EXPAND_FILL
	stage_panel.add_theme_stylebox_override("panel", Ui.box(Color("#120E0B", 0.98), Ui.BORDER, 6))
	var stage_v := Ui.column(4)
	stage_panel.add_child(stage_v)
	var stand := _ensure_stand()
	stand.custom_minimum_size = Vector2(262, 310)
	stage_v.add_child(stand)
	_stand_caption = Ui.label("Equipped: " + str(r.name), 14, Color("#E8C57B"), Ui.strong())
	_stand_caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_stand_caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	stage_v.add_child(_stand_caption)
	var ctrl := Ui.row(4)
	ctrl.alignment = BoxContainer.ALIGNMENT_CENTER
	ctrl.add_child(Ui.button("⟲", "GearTurnL", func() -> void: stand.turn(-0.5), "small", "Rotate left"))
	ctrl.add_child(Ui.button("⟳", "GearTurnR", func() -> void: stand.turn(0.5), "small", "Rotate right"))
	ctrl.add_child(Ui.button("Reset", "GearResetPreview", func() -> void:
		_hovered_item = {}
		_refresh_try_on(hud.battle.state, {}), "small", "Reset 3D preview to equipped gear"))
	stage_v.add_child(ctrl)
	doll.add_child(stage_panel)

	var right_slots := Ui.column(6)
	right_slots.custom_minimum_size.x = 196.0
	for slot: String in RIGHT_SLOTS:
		right_slots.add_child(_slot_card(slot, r.equipped.get(slot), r.options.get(slot), r, 196.0, "%s %s" % [r.name, slot.replace("_", " ")], "gear:equip:%s:%s:" % [r.id, slot]))
	doll.add_child(right_slots)

	# Weapon Sets 1 & 2 side by side below paperdoll
	var s_camp := s.has("campaign")
	var sets := Ui.row(10)
	col.add_child(sets)
	var set_wide := (LEFT_WIDE - 10.0) * 0.5
	for i: int in r.equipped.weapon_sets.size():
		var w: Dictionary = r.equipped.weapon_sets[i]
		var on: bool = int(r.equipped.active_set) == i
		var p := PanelContainer.new()
		p.custom_minimum_size.x = set_wide
		p.add_theme_stylebox_override("panel", Ui.box(Color("#1D160F"), Ui.ACCENT if on else Color("#4A3D2F"), 9))
		p.size_flags_vertical = SIZE_SHRINK_BEGIN
		var sv := Ui.column(6)
		p.add_child(sv)
		var line := Ui.row(6)
		var t := Ui.label("Weapon set %d%s" % [i + 1, " · Active" if on else ""], 16, Color("#F4E6C6") if on else Ui.TEXT, Ui.strong())
		t.size_flags_horizontal = SIZE_EXPAND_FILL
		t.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		line.add_child(t)
		if not on: line.add_child(_button("Switch to set %d" % (i + 1) if s_camp else "Switch", "Switch_%d" % i, "gear:switch:%s:%d" % [r.id, i], r.can_switch))
		sv.add_child(line)
		for hand: String in ["main_hand", "off_hand"]:
			sv.add_child(_slot_card(hand, w.get(hand), r.options.get(hand), r, set_wide - 18.0, "%s set %d %s" % [r.name, i + 1, hand.replace("_", " ")], "gear:equip:%s:%s:" % [r.id, hand], ":%d" % i))
		sets.add_child(p)

	if r.get("switch_note"): col.add_child(Ui.words(str(r.switch_note), LEFT_WIDE, 14, Color("#A89B83")))
	if Clicks.list(r, "cargo"): col.add_child(Ui.words("Shared supplies carried: " + ", ".join(r.cargo), LEFT_WIDE, 14, Color("#B0A287")))
	return col

func _build_inventory_pane(s: Dictionary, r: Dictionary, rows: Array) -> VBoxContainer:
	var col := Ui.column(8)
	var hdr := Ui.row(8)
	var ttl := Ui.label("Carried items", 20, Ui.ACCENT, Ui.display())
	ttl.size_flags_horizontal = SIZE_EXPAND_FILL
	hdr.add_child(ttl)
	hdr.add_child(Ui.label("Click to inspect · Double-click to equip/use", 14, Ui.SOFT))
	col.add_child(hdr)

	var grid_cols := maxi(6, int((RIGHT_WIDE - 24.0) / 70.0))
	_grid = ItemGrid.new("inventory", grid_cols, 64.0)
	_grid.category = _cat_filter
	_grid.sort_by = _sort_by
	_grid.ascending = _sort_asc
	_grid.search_text = _search_query
	_grid.empty_text = "No carried items match this filter."
	var grid_h := clampf(hud.root.size.y - 470.0, 240.0, 440.0)
	_grid.set_height_bounds(grid_h, grid_h)
	_grid.filter_changed.connect(func(cat: String, sb: String, asc: bool, q: String) -> void:
		_cat_filter = cat
		_sort_by = sb
		_sort_asc = asc
		_search_query = q)
	_grid.item_hovered.connect(func(it: Dictionary) -> void:
		_hovered_item = it
		_refresh_try_on(hud.battle.state, it)
		_refresh_inspector(hud.battle.state, it))
	_grid.item_unhovered.connect(func() -> void:
		_hovered_item = {}
		_refresh_try_on(hud.battle.state, _selected_item)
		_refresh_inspector(hud.battle.state, _selected_item))
	_grid.item_selected.connect(func(it: Dictionary) -> void:
		_selected_key = ItemGrid.key_of(it)
		_selected_item = it
		_refresh_try_on(hud.battle.state, it)
		_refresh_inspector(hud.battle.state, it))
	_grid.item_activated.connect(func(it: Dictionary) -> void:
		_selected_key = ItemGrid.key_of(it)
		_selected_item = it
		_quick_activate(s, r, it))
	col.add_child(_grid)

	# Resolve persisted selected item across state refreshes
	var carried := Clicks.list(r, "carried")
	var found_sel := {}
	if _selected_key != "":
		for i in carried.size():
			if carried[i] is Dictionary and ItemGrid.key_of(carried[i], i) == _selected_key:
				found_sel = carried[i]
				break
	if found_sel.is_empty() and not carried.is_empty() and carried[0] is Dictionary:
		found_sel = carried[0]
		_selected_key = ItemGrid.key_of(found_sel, 0)
	_selected_item = found_sel
	_grid.set_items(carried, {}, _selected_key)
	_grid._style_filters()
	_grid._update_dir_button()
	if _search_query != "" and is_instance_valid(_grid._search_edit):
		_grid._search_edit.text = _search_query

	# Selected/Hovered Item Inspector + contextual actions
	_tip = ItemTip.new(false)
	_tip.custom_minimum_size.y = 185.0
	col.add_child(_tip)

	# When all_open is true (compatibility test harness), expose unfolded transfer buttons too
	if all_open:
		var compat := Ui.column(2)
		for i: int in carried.size():
			var item: Dictionary = carried[i]
			var others := rows.filter(func(x: Dictionary) -> bool: return x.id != r.id)
			if not s.has("campaign"):
				compat.add_child(_button("Leave one here", "Drop_%d" % i, "gear:drop:%s:%s" % [r.id, item.id], r.can_manage, "Leave one %s here" % item.name))
			for x: Dictionary in others:
				compat.add_child(_option(x.name, "Give_%d_%s" % [i, x.id], "gear:transfer:%s:%s:%s%s" % [r.id, item.id, x.id, ":%s" % (item.quality if item.get("quality") else "") if s.has("campaign") else ""], r.can_manage, false, "Transfer %s from %s" % [item.name, r.name]))
		col.add_child(compat)
	return col

func _refresh_try_on(s: Dictionary, item: Dictionary) -> void:
	if _active_row.is_empty() or not is_instance_valid(_stand): return
	var iid := str(item.get("item", item.get("id", ""))) if not item.is_empty() else ""
	_last_dress_spec = preview_stand(_stand, s, str(_active_row.id), iid)
	if is_instance_valid(_stand_caption):
		if iid != "" and not item.is_empty():
			_stand_caption.text = "Previewing: %s" % str(item.get("name", iid))
		else:
			_stand_caption.text = "Equipped: %s" % str(_active_row.name)

func _refresh_inspector(s: Dictionary, item: Dictionary) -> void:
	if not is_instance_valid(_tip): return
	if item.is_empty():
		_tip.clear_item("Hover or select a carried item to inspect, compare, equip, attune, identify, or use.")
		return
	var btns := _action_buttons(s, _active_row, item)
	_tip.show_item(item, _active_row, btns)

func _action_buttons(s: Dictionary, r: Dictionary, item: Dictionary) -> Array:
	var out: Array = []
	if r.is_empty() or item.is_empty(): return out
	var camp := s.has("campaign")
	var may := bool(r.get("can_manage", false))
	var iid := str(item.get("id", ""))
	var inst: Variant = item.get("instance_id")
	var active_set := int(r.equipped.get("active_set", 0))

	# 1. Equip / Unequip buttons
	var eq_slots := _equipped_slots_of(r, iid)
	for es: String in eq_slots:
		var is_hand := es in ["main_hand", "off_hand"]
		var lbl := "Unequip (%s)" % es.replace("_", " ").capitalize()
		var cmd := "gear:equip:%s:%s:-%s" % [r.id, es, ":%d" % active_set if is_hand else ""]
		out.append(part.waits(Ui.button(lbl, "ActUnequip_" + es, _do.bind(cmd), "small"), may))
	var target_slots := _equippable_slots_for(r, iid)
	for ts: String in target_slots:
		if ts in eq_slots: continue
		var is_hand := ts in ["main_hand", "off_hand"]
		var lbl := "Equip" if target_slots.size() == 1 else "Equip (%s)" % ts.replace("_", " ").capitalize()
		var cmd := "gear:equip:%s:%s:%s%s" % [r.id, ts, iid, ":%d" % active_set if is_hand else ""]
		out.append(part.waits(ItemTip.action_button(lbl, "ActEquip_" + ts, _do.bind(cmd), target_slots.size() == 1), may))

	# 2. Attune / Unattune (campaign)
	if camp:
		if bool(item.get("attuned", false)):
			out.append(part.waits(Ui.button("Unattune", "ActUnattune", _send_campaign.bind({type = "unattune", hero = r.id, item = iid, instance_id = inst}), "small"), may))
		elif bool(item.get("requires_attunement", false)):
			var slots_full := int(r.get("attuned_count", 0)) >= int(r.get("max_attunement_slots", 3))
			var can_att := bool(item.get("can_attune", true)) and not slots_full
			var b := Ui.button("Attune", "ActAttune", _send_campaign.bind({type = "attune", hero = r.id, item = iid, instance_id = inst}), "small")
			if not can_att:
				b.tooltip_text = str(item.get("attune_reason", "Maximum attunement slots reached." if slots_full else "Cannot attune."))
			out.append(part.waits(b, may and can_att))

		# 3. Identify (Spell / Short Rest 1h)
		if item.get("identified", true) == false:
			var can_spell := bool(r.get("can_identify_spell", false))
			var caster := _identify_caster(s, str(r.id))
			var b_spell := Ui.button("Identify (Spell)", "ActIdentifySpell", _send_campaign.bind({
				type = "identify_item", hero = caster, owner_hero = r.id, item = iid, instance_id = inst, method = "spell",
			}), "small")
			if not can_spell: b_spell.tooltip_text = "No conscious hero with Identify available."
			out.append(part.waits(b_spell, may and can_spell))
			out.append(part.waits(Ui.button("Identify (Short Rest 1h)", "ActIdentifyRest", _send_campaign.bind({
				type = "identify_item", hero = r.id, owner_hero = r.id, item = iid, instance_id = inst, method = "short_rest",
			}), "small"), may))

		# 4. Use Item (potions, elixirs, Pearl of Power, etc.)
		if bool(item.get("can_use", false)) or bool(item.get("usable_in_explore", false)):
			out.append(part.waits(ItemTip.action_button("Use Item", "ActUseItem", _send_campaign.bind({
				type = "use_item", hero = r.id, item = iid, target = _use_target if _use_target != "" else r.id, instance_id = inst,
			}), true), may))
			if _active_rows.size() > 1:
				for h: Dictionary in _active_rows:
					if h.id == r.id: continue
					out.append(part.waits(Ui.button("Use on " + str(h.name), "ActUseOn_" + str(h.id), _send_campaign.bind({
						type = "use_item", hero = r.id, item = iid, target = h.id, instance_id = inst,
					}), "small"), may))

	# 5. Transfer to another hero / Leave in world
	if not camp:
		out.append(_button("Leave one here", "ActDrop", "gear:drop:%s:%s" % [r.id, iid], may, "Leave one %s here" % str(item.get("name", iid))))
	for other: Dictionary in _active_rows:
		if other.id == r.id: continue
		var q_sfx := ":%s" % (item.quality if item.get("quality") else "") if camp else ""
		var t_cmd := "gear:transfer:%s:%s:%s%s" % [r.id, iid, other.id, q_sfx]
		out.append(part.waits(Ui.button("Give to " + str(other.name), "ActGive_" + str(other.id), _do.bind(t_cmd), "small"), may))

	return out

func _quick_activate(s: Dictionary, r: Dictionary, item: Dictionary) -> void:
	if not bool(r.get("can_manage", false)) or item.is_empty(): return
	var iid := str(item.get("id", ""))
	var slots := _equippable_slots_for(r, iid)
	if not slots.is_empty():
		var ts: String = slots[0]
		var is_hand := ts in ["main_hand", "off_hand"]
		var active_set := int(r.equipped.get("active_set", 0))
		_do("gear:equip:%s:%s:%s%s" % [r.id, ts, iid, ":%d" % active_set if is_hand else ""])
		return
	if s.has("campaign") and (bool(item.get("can_use", false)) or bool(item.get("usable_in_explore", false))):
		_send_campaign({type = "use_item", hero = r.id, item = iid, target = r.id, instance_id = item.get("instance_id")})

static func _equipped_slots_of(r: Dictionary, item_id: String) -> Array[String]:
	var out: Array[String] = []
	var eq: Dictionary = r.get("equipped", {}) if r.get("equipped") is Dictionary else {}
	for slot: String in SLOTS:
		if str(eq.get(slot, "") if eq.get(slot) != null else "") == item_id: out.append(slot)
	var sets: Array = eq.get("weapon_sets", []) if eq.get("weapon_sets") is Array else []
	var act := int(eq.get("active_set", 0))
	if act >= 0 and act < sets.size() and sets[act] is Dictionary:
		for hand: String in ["main_hand", "off_hand"]:
			if str(sets[act].get(hand, "") if sets[act].get(hand) != null else "") == item_id: out.append(hand)
	return out

static func _equippable_slots_for(r: Dictionary, item_id: String) -> Array[String]:
	var out: Array[String] = []
	var opts: Dictionary = r.get("options", {}) if r.get("options") is Dictionary else {}
	for slot: String in SLOTS + ["main_hand", "off_hand"]:
		var list: Variant = opts.get(slot)
		if not list is Array: continue
		for o: Variant in list:
			if o is Dictionary and str(o.get("id", "")) == item_id:
				out.append(slot)
				break
	return out

static func _identify_caster(s: Dictionary, fallback_hero: String) -> String:
	if not s.has("campaign") or not s.campaign is Dictionary: return fallback_hero
	for p: Variant in Clicks.list(s.campaign, "party"):
		if not p is Dictionary: continue
		var u: Variant = p.get("unit")
		if not u is Dictionary or int(u.get("hp", 0)) <= 0 or bool(u.get("dead", false)): continue
		var abils := Clicks.list(u, "granted_abilities")
		if "identify" in abils or str(u.get("class_kit", "")) in ["wizard", "bard"]:
			return str(u.get("id", fallback_hero))
	return fallback_hero

static func _carried_by_id(r: Dictionary, item_id: String) -> Dictionary:
	for raw: Variant in Clicks.list(r, "carried"):
		if raw is Dictionary and str(raw.get("id", "")) == item_id: return raw
	return {}

func _slot_card(slot: String, now: Variant, from: Variant, r: Dictionary, wide: float, says: String, id: String, end := "") -> Control:
	var v := Ui.column(3)
	v.custom_minimum_size.x = wide
	var worn: String = now if now is String and now != "" else "-"
	var all: Array = [{id = "-", name = "Empty"}] + (from if from is Array else [])
	var text := "Empty" if worn == "-" else District.item(worn)
	for o: Dictionary in all: if o.id == worn: text = o.name
	var worn_row := _carried_by_id(r, worn) if worn != "-" else {}
	var rinfo := ItemGrid.rarity_info(worn_row.get("rarity", "mundane") if not worn_row.is_empty() else "mundane")

	var row := Ui.row(6)
	v.add_child(row)
	# Small framed item icon for the slot
	var icon_box := PanelContainer.new()
	icon_box.add_theme_stylebox_override("panel", ItemGrid.rarity_box(worn_row.get("rarity", "mundane") if not worn_row.is_empty() else "mundane", worn != "-", 2.0))
	icon_box.custom_minimum_size = Vector2(36, 36)
	icon_box.size_flags_vertical = SIZE_SHRINK_CENTER
	if worn != "-":
		var tr := TextureRect.new()
		tr.texture = ItemGrid.icon_of(worn_row if not worn_row.is_empty() else {id = worn, slot = slot})
		tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tr.custom_minimum_size = Vector2(30, 30)
		icon_box.add_child(tr)
	row.add_child(icon_box)

	var inner := Ui.column(1)
	inner.size_flags_horizontal = SIZE_EXPAND_FILL
	row.add_child(inner)
	inner.add_child(Ui.label(slot.replace("_", " ").capitalize(), 13, Ui.SOFT))
	var key := says
	var b := _unfold(text, "Slot_" + id + end, key, r.can_manage and (all.size() > 1 or worn != "-"), "%s: %s" % [says, text])
	b.custom_minimum_size.x = wide - 44.0
	b.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	b.tooltip_text = text
	if worn != "-" and int(rinfo.rank) >= 2:
		b.add_theme_color_override("font_color", Color(rinfo.text))
	if worn != "-" and not worn_row.is_empty():
		b.mouse_entered.connect(func() -> void:
			_hovered_item = worn_row
			_refresh_try_on(hud.battle.state, worn_row)
			_refresh_inspector(hud.battle.state, worn_row))
		b.mouse_exited.connect(func() -> void:
			_hovered_item = {}
			_refresh_try_on(hud.battle.state, _selected_item)
			_refresh_inspector(hud.battle.state, _selected_item))
	inner.add_child(b)

	if _open == key or all_open:
		for o: Dictionary in all:
			var c := _option(o.name, "Wear_%s%s%s" % [id, o.id, end], id + o.id + end, r.can_manage, o.id == worn, says)
			c.custom_minimum_size.x = wide
			c.alignment = HORIZONTAL_ALIGNMENT_LEFT
			c.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			if o.id != "-":
				var opt_row := _carried_by_id(r, o.id)
				c.mouse_entered.connect(func() -> void:
					var preview_it := opt_row if not opt_row.is_empty() else {id = o.id, name = o.name, slot = slot}
					_hovered_item = preview_it
					_refresh_try_on(hud.battle.state, preview_it)
					_refresh_inspector(hud.battle.state, preview_it))
			v.add_child(c)
	return v

func _loot(l: Dictionary, may: bool) -> Control:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Ui.box(Color("#15100C"), Color("#8D6B33"), 12))
	var v := Ui.column(6)
	p.add_child(v)
	var row := Ui.row(12)
	var about := Ui.column(0)
	about.size_flags_horizontal = SIZE_EXPAND_FILL
	about.add_child(Ui.words(l.label, 520.0, 18, Color("#F4E6C6")))
	about.add_child(Ui.label("Optional pickup. Items too heavy remain here.", 15, Color("#B0A287")))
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
		var t := Ui.words("%s ×%d · %s each" % [i.name, i.qty, ItemTip.metric_weight(float(i.weight))], 440.0, 16)
		t.size_flags_horizontal = SIZE_EXPAND_FILL
		one.add_child(t)
		one.add_child(_button("Take", "Take_%s_%s" % [l.id, i.id], "gear:loot:%s:%s" % [l.id, i.id], may, "Take " + i.name))
		two.add_child(one)
	v.add_child(two)
	return p

func _unfold(text: String, name_: String, key: String, may: bool, says: String) -> Button:
	var b := Ui.fold(text, name_, _open == key, func() -> void:
		_open = "" if _open == key else key
		_again())
	b.accessibility_name = says
	b.add_theme_font_size_override("font_size", 15)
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
