class_name ItemTip extends PanelContainer
## Rich BG3-style item inspector card with rarity title, stats lines, attunement status,
## charges bar, metric weight, price, and side-by-side comparison against the hero's
## currently equipped item in the matching equipment slot.

var compact := false
var _root: VBoxContainer
var _placeholder: Label
var _body: HBoxContainer
var _actions: HFlowContainer

func _init(compact_ := false) -> void:
	compact = compact_
	name = "ItemTip"
	add_theme_stylebox_override("panel", Ui.box(Color("#15110E", 0.98), Ui.BORDER, 10))
	size_flags_horizontal = SIZE_EXPAND_FILL
	_root = Ui.column(6)
	add_child(_root)
	_placeholder = Ui.label("Hover or select an item to inspect its properties and compare with equipped gear.", 15, Ui.SOFT)
	_placeholder.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_root.add_child(_placeholder)
	_body = Ui.row(14)
	_body.visible = false
	_root.add_child(_body)
	_actions = Ui.row(6, true) as HFlowContainer
	_actions.visible = false
	_root.add_child(_actions)

## Raw weight string in lb (Godot's Metric Translation converts lb -> kg at render time, keeping .text parity with browser).
static func metric_weight(weight_lb: float) -> String:
	return "%s lb" % Gear.number(weight_lb)

## Compact gold action button matching "small" button height so inspector action rows align cleanly.
static func action_button(text: String, name_: String, press: Callable, primary := false, says := "") -> Button:
	var b := Ui.button(text, name_, press, "small", says)
	if primary:
		b.add_theme_font_override("font", Ui.strong())
		b.add_theme_color_override("font_color", Color("#F6E7C3"))
		b.add_theme_stylebox_override("normal", Ui.box(Color("#3C2C16"), Ui.ACCENT, 10))
		b.add_theme_stylebox_override("hover", Ui.box(Color("#54401F"), Color("#E2BD66"), 10))
		b.add_theme_stylebox_override("pressed", Ui.box(Color("#4B381B"), Ui.ACCENT, 10))
	return b

## Finds the hero's currently equipped item Dictionary matching `item`'s equipment slot, if any.
static func equipped_counterpart(item: Dictionary, equipment_row: Dictionary) -> Dictionary:
	if item.is_empty() or equipment_row.is_empty(): return {}
	var slot := str(item.get("slot", "") if item.get("slot") != null else "")
	if slot == "": return {}
	var eq: Dictionary = equipment_row.get("equipped", {}) if equipment_row.get("equipped") is Dictionary else {}
	var target_slot := slot
	var eq_id := ""
	if slot in ["main_hand", "off_hand"]:
		var sets: Array = eq.get("weapon_sets", []) if eq.get("weapon_sets") is Array else []
		var act := int(eq.get("active_set", 0))
		if act >= 0 and act < sets.size() and sets[act] is Dictionary:
			eq_id = str(sets[act].get(slot, "") if sets[act].get(slot) != null else "")
	elif slot == "ring":
		var left := str(eq.get("ring_left", "") if eq.get("ring_left") != null else "")
		var right := str(eq.get("ring_right", "") if eq.get("ring_right") != null else "")
		if left != "":
			eq_id = left
			target_slot = "ring_left"
		elif right != "":
			eq_id = right
			target_slot = "ring_right"
	else:
		eq_id = str(eq.get(slot, "") if eq.get(slot) != null else "")
	if eq_id == "":
		return {_slot = target_slot, _empty = true}
	var item_id := str(item.get("item", item.get("id", "")))
	if eq_id == item_id and bool(item.get("equipped", false)):
		return {_slot = target_slot, _same = true}
	# Look up full carried row for the equipped item so we can compare stats/weight/rarity
	for raw: Variant in Clicks.list(equipment_row, "carried"):
		if raw is Dictionary and str(raw.get("id", "")) == eq_id:
			return (raw as Dictionary).merged({_slot = target_slot}, true)
	# Fallback minimal descriptor from slot options
	var disp := eq_id.replace("_", " ").capitalize()
	var opts: Variant = equipment_row.get("options", {}).get(target_slot) if equipment_row.get("options") is Dictionary else null
	if opts is Array:
		for o: Variant in opts:
			if o is Dictionary and str(o.get("id", "")) == eq_id:
				disp = str(o.get("name", disp))
				break
	return {id = eq_id, name = disp, rarity = "mundane", stats_lines = [], _slot = target_slot}

## Pure comparison summary (also used in headless verification).
static func comparison_summary(item: Dictionary, equipment_row: Dictionary) -> Dictionary:
	var other := equipped_counterpart(item, equipment_row)
	if other.is_empty(): return {status = "none"}
	if other.get("_empty", false): return {status = "empty_slot", slot = other._slot}
	if other.get("_same", false): return {status = "already_equipped", slot = other._slot}
	var w_new := ItemGrid.unit_weight_lb(item)
	var w_old := ItemGrid.unit_weight_lb(other)
	var p_new := ItemGrid.item_price_gp(item)
	var p_old := ItemGrid.item_price_gp(other)
	return {
		status = "compare",
		slot = other._slot,
		equipped = other,
		weight_delta_lb = w_new - w_old,
		price_delta_gp = p_new - p_old,
		rarity_delta = ItemGrid.rarity_rank(item) - ItemGrid.rarity_rank(other),
	}

func clear_item(placeholder_msg := "") -> void:
	if placeholder_msg != "": _placeholder.text = placeholder_msg
	_placeholder.visible = true
	_body.visible = false
	_actions.visible = false
	Ui.clear(_body)
	Ui.clear(_actions)
	add_theme_stylebox_override("panel", Ui.box(Color("#15110E", 0.98), Ui.BORDER, 10))

## Renders the inspected item, optional side-by-side equipped comparison, and optional action buttons.
func show_item(item: Dictionary, equipment_row: Dictionary = {}, action_buttons: Array = []) -> void:
	if item.is_empty():
		clear_item()
		return
	_placeholder.visible = false
	_body.visible = true
	Ui.clear(_body)
	Ui.clear(_actions)

	var rinfo := ItemGrid.rarity_info(item.get("rarity", "mundane"))
	add_theme_stylebox_override("panel", Ui.box(Color("#16120E", 0.99), Color(rinfo.border), 10))

	var primary := _build_card(item, false, "")
	primary.size_flags_horizontal = SIZE_EXPAND_FILL
	_body.add_child(primary)

	var cmp := comparison_summary(item, equipment_row)
	if cmp.status == "compare":
		var sep := ColorRect.new()
		sep.color = Color("#4A3D2F")
		sep.custom_minimum_size = Vector2(1, 70)
		_body.add_child(sep)
		var other: Dictionary = cmp.equipped
		var slot_label := str(cmp.slot).replace("_", " ").capitalize()
		var right := _build_card(other, true, "Equipped (%s)" % slot_label)
		right.size_flags_horizontal = SIZE_EXPAND_FILL
		# Compact delta line
		var deltas: Array[String] = []
		var wd := float(cmp.weight_delta_lb)
		if absf(wd) >= 0.05:
			var sign_ := "+" if wd > 0 else "−"
			deltas.append("%s%s" % [sign_, metric_weight(absf(wd))])
		var pd := int(cmp.price_delta_gp)
		if pd != 0 and ItemGrid.item_price_gp(item) > 0 and ItemGrid.item_price_gp(other) > 0:
			deltas.append("%s%s gp" % ["+" if pd > 0 else "−", Metric.write(absi(pd))])
		if deltas:
			right.add_child(Ui.label("Vs. inspected: " + " · ".join(deltas), 13, Color("#C5B291")))
		_body.add_child(right)
	elif cmp.status == "empty_slot":
		var tag := Ui.chip("Slot %s: Empty" % str(cmp.slot).replace("_", " ").capitalize(), ["#5E5245", "#1E1A16", "#D2C5AC"], 13)
		tag.size_flags_horizontal = SIZE_SHRINK_BEGIN
		primary.add_child(tag)
	elif cmp.status == "already_equipped":
		var tag := Ui.chip("Currently Equipped (%s)" % str(cmp.slot).replace("_", " ").capitalize(), ["#C9A24A", "#33240F", "#F4E6C6"], 13)
		tag.size_flags_horizontal = SIZE_SHRINK_BEGIN
		primary.add_child(tag)

	if not action_buttons.is_empty():
		_actions.visible = true
		for btn: Variant in action_buttons:
			if btn is Control: _actions.add_child(btn)
	else:
		_actions.visible = false

func _build_card(item: Dictionary, is_compare: bool, header_tag: String) -> VBoxContainer:
	var v := Ui.column(4)
	var rinfo := ItemGrid.rarity_info(item.get("rarity", "mundane"))
	var top := Ui.row(10)
	v.add_child(top)

	# Framed icon preview
	var icon_box := PanelContainer.new()
	icon_box.add_theme_stylebox_override("panel", ItemGrid.rarity_box(item.get("rarity", "mundane"), not is_compare, 3.0))
	icon_box.size_flags_vertical = SIZE_SHRINK_BEGIN
	var tex_rect := TextureRect.new()
	tex_rect.texture = ItemGrid.icon_of(item)
	tex_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tex_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	tex_rect.custom_minimum_size = Vector2(40, 40) if (compact or is_compare) else Vector2(48, 48)
	icon_box.add_child(tex_rect)
	top.add_child(icon_box)

	# Title + subtitle + badges
	var head := Ui.column(2)
	head.size_flags_horizontal = SIZE_EXPAND_FILL
	top.add_child(head)

	if header_tag != "":
		head.add_child(Ui.label(header_tag.to_upper(), 12, Ui.SOFT, Ui.strong()))

	var title_txt := str(item.get("name", "Item"))
	if item.get("quality") == "dax": title_txt += " · Dax quality"
	var title := Ui.label(title_txt, 17 if is_compare else 19, Color(rinfo.text), Ui.display())
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	head.add_child(title)

	var sub_parts: Array[String] = [str(rinfo.label)]
	var cat := str(item.get("category", "gear")).capitalize()
	if cat != "": sub_parts.append(cat)
	var slot := str(item.get("slot", "") if item.get("slot") != null else "")
	var slot_lbl := slot.replace("_", " ").capitalize()
	if slot_lbl != "" and slot_lbl.to_lower() != cat.to_lower(): sub_parts.append(slot_lbl)
	if item.get("from_buyback", false): sub_parts.append("Buyback")
	elif item.get("rotating", false): sub_parts.append("Rotating Curio")
	head.add_child(Ui.label(" · ".join(sub_parts), 13, Ui.SOFT))

	# Meta chips (weight in metric, price, stock, attunement, charges)
	var chips := Ui.row(6, true)
	v.add_child(chips)
	var wt := ItemGrid.unit_weight_lb(item)
	chips.add_child(Ui.chip(metric_weight(wt), ["#4A3D2F", "#1B1712", "#D9CDB1"], 13))
	var gp := ItemGrid.item_price_gp(item)
	if gp > 0:
		var p_label := "%s gp" % Metric.write(gp)
		if item.get("sell_gp") != null and item.get("price_gp") == null:
			p_label = "Value %s gp · Sells %s gp" % [Metric.write(gp), Metric.write(int(item.sell_gp))]
		chips.add_child(Ui.chip(p_label, ["#A8803A", "#2C200E", "#F6E2A8"], 13))
	if item.get("stock") != null:
		var st := int(item.stock)
		chips.add_child(Ui.chip("Stock: %d" % st if st > 0 else "Out of stock", ["#3E7FA8", "#102433", "#BFDCF0"] if st > 0 else ["#983F2B", "#301511", "#F1B2A0"], 13))
	if item.get("identified", true) == false:
		chips.add_child(Ui.chip("Unidentified", ["#A855F7", "#2A1542", "#E9D5FF"], 13))
	if item.get("attuned", false):
		chips.add_child(Ui.chip("◆ Attuned", ["#3D92EE", "#10243E", "#BAE6FD"], 13))
	elif item.get("requires_attunement", false):
		var anote := str(item.get("attunement_note", "") if item.get("attunement_note") != null else "")
		var albl := "◇ Requires Attunement" + (" (%s)" % anote if anote != "" else "")
		chips.add_child(Ui.chip(albl, ["#8D6B33", "#241A0F", "#E8C57B"], 13))
	var ch: Variant = item.get("charges")
	var mch: Variant = item.get("max_charges")
	if ch != null and mch != null and int(mch) > 0:
		chips.add_child(Ui.chip("Charges %d/%d" % [int(ch), int(mch)], ["#38BDF8", "#0E2233", "#BAE6FD"], 13))

	# Stats lines (skip duplicate weight/value line since we show metric chips above)
	var stats := Clicks.list(item, "stats_lines")
	if not stats.is_empty():
		var shown_lines: Array[String] = []
		for raw_line: Variant in stats:
			var s := str(raw_line)
			if s.begins_with("Weight:") and "Value:" in s: continue
			shown_lines.append(s)
		if not shown_lines.is_empty():
			var st_lbl := Ui.label(" · ".join(shown_lines) if compact else "\n".join(shown_lines), 14, Color("#EFE3C8"))
			st_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			v.add_child(st_lbl)

	# Short description
	var desc := str(item.get("description", "") if item.get("description") != null else "")
	if desc != "" and not is_compare:
		var dl := Ui.label(desc, 14, Color("#C5B291"))
		dl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		if compact:
			dl.max_lines_visible = 2
			dl.text_overrun_behavior = TextServer.OVERRUN_TRIM_WORD_ELLIPSIS
		v.add_child(dl)

	# Warnings: attunement ineligibility, tier lock, or unsellable protection
	var warn := str(item.get("locked_reason", "") if item.get("locked_reason") != null else "")
	if warn == "": warn = str(item.get("_unsellable_reason", "") if item.get("_unsellable_reason") != null else "")
	if warn == "" and bool(item.get("requires_attunement", false)) and not bool(item.get("attuned", false)) and item.get("attune_reason") is String and str(item.attune_reason) != "":
		warn = str(item.attune_reason)
	if warn != "" and not is_compare:
		var wl := Ui.label(warn, 14, Color("#FDBA74"), Ui.strong())
		wl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(wl)

	return v
