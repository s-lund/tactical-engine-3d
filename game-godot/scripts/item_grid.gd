class_name ItemGrid extends VBoxContainer
## Reusable BG3-style square icon-grid widget with circular category filter bar,
## Order By selector (Price, Rarity, Type, Name, Weight, Date Found), search filter,
## rarity border/glow frames, stack/stock counts, attuned/unidentified/locked badges,
## and hover/selection/activation signals for live 3D Try-On and ItemTip inspection.

signal item_hovered(item: Dictionary)
signal item_unhovered()
signal item_selected(item: Dictionary)
signal item_activated(item: Dictionary)
signal item_secondary(item: Dictionary)
signal filter_changed(category: String, sort_by: String, ascending: bool, query: String)

const TILE_SIZE := 66.0

## Rarity visual palette: border, bg fill, subtle glow tint, title text, rank.
const RARITY := {
	mundane = {label = "Mundane", border = "#5C4E3E", fill = "#171310", glow = "#26201A", text = "#D9CDB1", rank = 0},
	common = {label = "Common", border = "#9C9383", fill = "#1B1814", glow = "#2F2A22", text = "#F0E6D2", rank = 1},
	uncommon = {label = "Uncommon", border = "#36B362", fill = "#102116", glow = "#1C492B", text = "#76EE9E", rank = 2},
	rare = {label = "Rare", border = "#3D92EE", fill = "#0F1B2C", glow = "#1B3D6B", text = "#7EC4FF", rank = 3},
	very_rare = {label = "Very Rare", border = "#A855F7", fill = "#1E122B", glow = "#442068", text = "#D9A8FF", rank = 4},
	legendary = {label = "Legendary", border = "#F5A623", fill = "#291B0C", glow = "#5D3B10", text = "#FFD269", rank = 5},
	artifact = {label = "Artifact", border = "#EF4444", fill = "#2A1111", glow = "#5D1D1D", text = "#FCA5A5", rank = 6},
}

const CATEGORY_ORDER := {
	weapon = 0, armor = 1, shield = 2, apparel = 3,
	wand = 4, staff = 5, rod = 6, wondrous = 7,
	potion = 8, scroll = 9, consumable = 10, gear = 11,
}

## Circular filter bar definitions: [id, tooltip/label, SVG paths inside 24x24].
const FILTERS := [
	["all", "All items", "<path d='M7 12c0-2.2 1.8-3.8 3.6-2.4L13.4 14.4C15.2 15.8 17 14.2 17 12s-1.8-3.8-3.6-2.4L10.6 14.4C8.8 15.8 7 14.2 7 12Z' fill='none' stroke='#F0E4CA' stroke-width='2'/>"],
	["weapons", "Weapons", "<path d='M18 4L10 12M18 4l-1 4-5 5M18 4l-4 1-5 5M7 13l4 4M5 19l4-4' fill='none' stroke='#F0E4CA' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'/>"],
	["armor", "Armor & Shields", "<path d='M12 3.5L5.5 6.5v5.3c0 4.3 2.8 7.4 6.5 8.7 3.7-1.3 6.5-4.4 6.5-8.7V6.5L12 3.5Z' fill='none' stroke='#F0E4CA' stroke-width='1.9' stroke-linejoin='round'/>"],
	["apparel", "Apparel & Accessories", "<circle cx='12' cy='13' r='5.5' fill='none' stroke='#F0E4CA' stroke-width='1.9'/><path d='M9.5 7.5L12 4.5l2.5 3' fill='none' stroke='#F0E4CA' stroke-width='1.8' stroke-linejoin='round'/>"],
	["potions", "Potions & Consumables", "<path d='M10 4h4M10.5 4v3.5L6.5 15a3.5 3.5 0 0 0 3.1 5h4.8a3.5 3.5 0 0 0 3.1-5l-4-7.5V4' fill='none' stroke='#F0E4CA' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'/>"],
	["scrolls", "Spell Scrolls", "<path d='M7 5h9a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2Z' fill='none' stroke='#F0E4CA' stroke-width='1.8'/><path d='M9 9h6M9 12.5h6M9 16h4' stroke='#F0E4CA' stroke-width='1.6' stroke-linecap='round'/>"],
	["magic", "Wands, Staves & Wondrous", "<path d='M12 4l1.6 4.4L18 10l-4.4 1.6L12 16l-1.6-4.4L6 10l4.4-1.6L12 4Z' fill='none' stroke='#F0E4CA' stroke-width='1.8' stroke-linejoin='round'/><path d='M17.5 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2Z' fill='#F0E4CA'/>"],
	["gear", "Gear & Misc", "<rect x='5' y='8' width='14' height='11' rx='2' fill='none' stroke='#F0E4CA' stroke-width='1.8'/><path d='M9 8V6a3 3 0 0 1 6 0v2M9 13h6' fill='none' stroke='#F0E4CA' stroke-width='1.8' stroke-linecap='round'/>"],
]

const SHOP_SORTS := [
	["price", "Price"],
	["rarity", "Rarity"],
	["type", "Type"],
	["name", "Name"],
]

const INVENTORY_SORTS := [
	["date_found", "Date Found"],
	["weight", "Weight"],
	["price", "Price"],
	["rarity", "Rarity"],
	["type", "Type"],
	["name", "Name"],
]

static var _fallback_icons := {}
static var _filter_icons := {}
static var _tier_re: RegEx

var mode := "inventory"      ## "shop" or "inventory"
var columns := 7
var tile_size := TILE_SIZE
var min_grid_height := 320.0
var max_grid_height := 480.0
var selected_key := ""
var category := "all"
var sort_by := "date_found"
var ascending := false
var search_text := ""
var staged_counts := {}      ## item_key -> staged qty badge (e.g. barter cart)
var empty_text := "No items match this filter."

var _all_items: Array = []
var _shown_items: Array = []
var _filter_buttons := {}
var _sort_opt: OptionButton
var _dir_btn: Button
var _search_edit: LineEdit
var _count_lbl: Label
var _scroll: ScrollContainer
var _grid: GridContainer
var _empty_lbl: Label
var _tiles := {}      ## item_key -> ItemTile

func _init(mode_ := "inventory", columns_ := 7, tile_size_ := TILE_SIZE) -> void:
	mode = mode_
	columns = columns_
	tile_size = tile_size_
	sort_by = "price" if mode == "shop" else "date_found"
	ascending = false
	add_theme_constant_override("separation", 6)
	mouse_filter = MOUSE_FILTER_IGNORE
	_build_chrome()

func _build_chrome() -> void:
	# Row 1: circular category filter icon bar + item count
	var top := Ui.row(5)
	top.alignment = BoxContainer.ALIGNMENT_BEGIN
	add_child(top)
	var bar := Ui.row(4, true)
	bar.size_flags_horizontal = SIZE_EXPAND_FILL
	top.add_child(bar)
	for f: Array in FILTERS:
		var fid: String = f[0]
		var flabel: String = f[1]
		var svg: String = f[2]
		var b := Button.new()
		b.name = "Filter_" + fid
		b.custom_minimum_size = Vector2(34, 34)
		b.tooltip_text = flabel
		b.accessibility_name = flabel
		b.icon = _filter_icon(fid, svg)
		b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		b.expand_icon = true
		b.add_theme_constant_override("icon_max_width", 20)
		b.pressed.connect(_on_filter.bind(fid))
		bar.add_child(b)
		_filter_buttons[fid] = b
	_count_lbl = Ui.label("0", 14, Ui.SOFT)
	_count_lbl.size_flags_vertical = SIZE_SHRINK_CENTER
	top.add_child(_count_lbl)

	# Row 2: Order By selector + Asc/Desc toggle + quick search
	var tools := Ui.row(6)
	add_child(tools)
	var lbl := Ui.label("Order:", 15, Ui.SOFT)
	lbl.size_flags_vertical = SIZE_SHRINK_CENTER
	tools.add_child(lbl)

	_sort_opt = OptionButton.new()
	_sort_opt.name = "SortBy"
	_sort_opt.accessibility_name = "Order items by"
	_sort_opt.add_theme_font_size_override("font_size", 15)
	_sort_opt.custom_minimum_size = Vector2(126, 30)
	_populate_sort_options()
	_sort_opt.item_selected.connect(_on_sort_selected)
	tools.add_child(_sort_opt)

	_dir_btn = Ui.button("↓", "SortDir", _on_toggle_dir, "small", "Toggle sort direction")
	_dir_btn.custom_minimum_size = Vector2(32, 30)
	_dir_btn.tooltip_text = "Descending (click to flip)"
	tools.add_child(_dir_btn)

	_search_edit = LineEdit.new()
	_search_edit.name = "ItemSearch"
	_search_edit.placeholder_text = "Filter…"
	_search_edit.accessibility_name = "Filter items by name"
	_search_edit.size_flags_horizontal = SIZE_EXPAND_FILL
	_search_edit.custom_minimum_size = Vector2(90, 30)
	_search_edit.add_theme_font_size_override("font_size", 15)
	_search_edit.text_changed.connect(_on_search_changed)
	tools.add_child(_search_edit)

	# Row 3: Scrollable icon grid
	var frame := PanelContainer.new()
	frame.size_flags_vertical = SIZE_EXPAND_FILL
	frame.add_theme_stylebox_override("panel", Ui.box(Color("#120E0B", 0.96), Color("#4A3D2F"), 6))
	add_child(frame)

	_scroll = ScrollContainer.new()
	_scroll.name = "GridScroll"
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.size_flags_horizontal = SIZE_EXPAND_FILL
	_scroll.size_flags_vertical = SIZE_EXPAND_FILL
	_scroll.custom_minimum_size = Vector2(columns * (tile_size + 5) + 14, min_grid_height)
	frame.add_child(_scroll)

	var body := Ui.column(6)
	body.size_flags_horizontal = SIZE_EXPAND_FILL
	_scroll.add_child(body)

	_grid = GridContainer.new()
	_grid.name = "Tiles"
	_grid.columns = columns
	_grid.add_theme_constant_override("h_separation", 5)
	_grid.add_theme_constant_override("v_separation", 5)
	body.add_child(_grid)

	_empty_lbl = Ui.words(empty_text, columns * tile_size, 16, Ui.SOFT)
	_empty_lbl.visible = false
	body.add_child(_empty_lbl)

	_style_filters()

func _populate_sort_options() -> void:
	_sort_opt.clear()
	var opts := SHOP_SORTS if mode == "shop" else INVENTORY_SORTS
	var pick := 0
	for i in opts.size():
		_sort_opt.add_item(opts[i][1], i)
		_sort_opt.set_item_metadata(i, opts[i][0])
		if opts[i][0] == sort_by: pick = i
	_sort_opt.select(pick)

static func _filter_icon(fid: String, svg: String) -> Texture2D:
	if not _filter_icons.has(fid): _filter_icons[fid] = Ui.drawn(svg)
	return _filter_icons[fid]

func _style_filters() -> void:
	for fid: String in _filter_buttons:
		var b: Button = _filter_buttons[fid]
		var on := fid == category
		var normal_box := _circle_box(Color("#4B381B") if on else Color("#181410"), Ui.ACCENT if on else Color("#5A4A38"), 2 if on else 1)
		var hover_box := _circle_box(Color("#5C4420") if on else Color("#2A2118"), Color("#E8C57B"), 2 if on else 1)
		b.add_theme_stylebox_override("normal", normal_box)
		b.add_theme_stylebox_override("hover", hover_box)
		b.add_theme_stylebox_override("pressed", hover_box)
		b.set_meta("on", on)

static func _circle_box(fill: Color, border: Color, bw := 1) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = border
	s.set_border_width_all(bw)
	s.set_corner_radius_all(17)
	s.set_content_margin_all(4)
	return s

func set_height_bounds(min_h: float, max_h: float) -> void:
	min_grid_height = min_h
	max_grid_height = max_h
	if is_instance_valid(_scroll):
		_scroll.custom_minimum_size.y = clampf(min_grid_height, 180.0, max_grid_height)

func set_items(items: Array, staged: Dictionary = {}, selected := "") -> void:
	_all_items = items.duplicate()
	staged_counts = staged.duplicate()
	if selected != "": selected_key = selected
	_rebuild_tiles()

func update_staged(staged: Dictionary) -> void:
	staged_counts = staged.duplicate()
	for k: String in _tiles:
		var tile: ItemTile = _tiles[k]
		if is_instance_valid(tile):
			tile.set_staged(int(staged_counts.get(k, 0)))

func select_key(key: String) -> void:
	selected_key = key
	for k: String in _tiles:
		var tile: ItemTile = _tiles[k]
		if is_instance_valid(tile): tile.set_selected(k == selected_key)

func set_filter(cat: String) -> void:
	if cat == category: return
	category = cat
	_style_filters()
	_rebuild_tiles()
	filter_changed.emit(category, sort_by, ascending, search_text)

func set_sort(by: String, asc: Variant = null) -> void:
	sort_by = by
	if asc != null: ascending = bool(asc)
	else: ascending = (by == "name" or by == "type")
	for i in _sort_opt.item_count:
		if str(_sort_opt.get_item_metadata(i)) == sort_by:
			_sort_opt.select(i)
			break
	_update_dir_button()
	_rebuild_tiles()
	filter_changed.emit(category, sort_by, ascending, search_text)

func _update_dir_button() -> void:
	_dir_btn.text = "↑" if ascending else "↓"
	_dir_btn.tooltip_text = "Ascending (click to flip)" if ascending else "Descending (click to flip)"

func _on_filter(fid: String) -> void: set_filter(fid)

func _on_sort_selected(index: int) -> void:
	var by := str(_sort_opt.get_item_metadata(index))
	set_sort(by, by == "name" or by == "type")

func _on_toggle_dir() -> void:
	ascending = not ascending
	_update_dir_button()
	_rebuild_tiles()
	filter_changed.emit(category, sort_by, ascending, search_text)

func _on_search_changed(txt: String) -> void:
	search_text = txt
	_rebuild_tiles()
	filter_changed.emit(category, sort_by, ascending, search_text)

func shown_items() -> Array: return _shown_items

func _rebuild_tiles() -> void:
	var filtered := filter_items(_all_items, category, search_text)
	_shown_items = sort_items(filtered, sort_by, ascending)
	_count_lbl.text = "%d" % _shown_items.size() if _shown_items.size() == _all_items.size() else "%d/%d" % [_shown_items.size(), _all_items.size()]
	_tiles.clear()
	Ui.clear(_grid)
	_empty_lbl.text = empty_text
	_empty_lbl.visible = _shown_items.is_empty()
	for i in _shown_items.size():
		var item: Dictionary = _shown_items[i]
		var key := key_of(item, i)
		var tile := ItemTile.new(item, key, tile_size, int(staged_counts.get(key, 0)), key == selected_key, mode)
		tile.hovered.connect(func(it: Dictionary) -> void: item_hovered.emit(it))
		tile.unhovered.connect(func() -> void: item_unhovered.emit())
		tile.selected.connect(func(it: Dictionary, k: String) -> void:
			select_key(k)
			item_selected.emit(it))
		tile.activated.connect(func(it: Dictionary, k: String) -> void:
			select_key(k)
			item_activated.emit(it))
		tile.secondary.connect(func(it: Dictionary, k: String) -> void:
			select_key(k)
			item_secondary.emit(it))
		_grid.add_child(tile)
		_tiles[key] = tile

# ---------------------------------------------------------------- pure static helpers (shared & smoke-testable)

## Unique deterministic key for an offer, sale, or carried item row.
static func key_of(item: Dictionary, fallback_idx := 0) -> String:
	if item.get("_grid_key") is String and item._grid_key != "": return item._grid_key
	var iid := str(item.get("instance_id", "") if item.get("instance_id") != null else "")
	if iid != "": return "inst:" + iid
	if item.get("from_buyback", false): return "bb:" + str(item.get("id", fallback_idx))
	var base := str(item.get("id", item.get("item", fallback_idx)))
	var qual := str(item.get("quality", "") if item.get("quality") != null else "")
	var hero := str(item.get("hero", "") if item.get("hero") != null else "")
	return "%s|%s|%s" % [hero, base, qual]

static func rarity_info(rarity: Variant) -> Dictionary:
	var k := str(rarity if rarity != null else "mundane").to_lower().replace(" ", "_")
	return RARITY.get(k, RARITY.mundane)

static func rarity_rank(item: Dictionary) -> int:
	return int(rarity_info(item.get("rarity", "mundane")).rank)

static func filter_group(item: Dictionary) -> String:
	var cat := str(item.get("category", "gear")).to_lower()
	var slot := str(item.get("slot", "") if item.get("slot") != null else "").to_lower()
	var iid := str(item.get("item", item.get("id", ""))).to_lower()
	if cat == "scroll" or iid.begins_with("spell_scroll:"): return "scrolls"
	if cat == "weapon": return "weapons"
	if cat in ["armor", "shield"]: return "armor"
	if cat == "apparel" or slot in ["head", "neck", "cloak", "hands", "belt", "boots", "ring", "ring_left", "ring_right"]: return "apparel"
	if cat in ["potion", "consumable"]: return "potions"
	if cat in ["wand", "staff", "rod", "wondrous"]: return "magic"
	return "gear"

static func filter_items(items: Array, cat := "all", query := "") -> Array:
	var q := query.strip_edges().to_lower()
	var out: Array = []
	for raw: Variant in items:
		if not raw is Dictionary: continue
		var it: Dictionary = raw
		if cat != "all" and cat != "" and filter_group(it) != cat: continue
		if q != "":
			var hay := (str(it.get("name", "")) + " " + str(it.get("category", "")) + " " + str(it.get("rarity", "")) + " " + str(it.get("description", ""))).to_lower()
			if not (q in hay): continue
		out.append(it)
	return out

static func unit_weight_lb(item: Dictionary) -> float:
	if item.has("weight_lb") and item.weight_lb != null: return float(item.weight_lb)
	if item.has("weight") and item.weight != null: return float(item.weight)
	return 0.0

static func stack_weight_lb(item: Dictionary) -> float:
	var qty := float(item.get("qty", item.get("available", 1)))
	if item.has("weight_lb") and item.has("price_gp") and not item.has("available"):
		# ShopOffer.weight_lb is already unit * offer.qty
		return float(item.weight_lb)
	return unit_weight_lb(item) * maxf(1.0, qty)

static func item_price_gp(item: Dictionary) -> int:
	if item.get("price_gp") != null: return int(item.price_gp)
	if item.get("base_gp") != null and int(item.base_gp) > 0: return int(item.base_gp)
	if item.get("sell_gp") != null: return int(item.sell_gp)
	return 0

static func sort_items(items: Array, by := "date_found", asc := false) -> Array:
	var out := items.duplicate()
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var cmp := _compare_items(a, b, by)
		if cmp == 0:
			var na := str(a.get("name", "")).to_lower()
			var nb := str(b.get("name", "")).to_lower()
			if na != nb: return na < nb
			return key_of(a) < key_of(b)
		return cmp < 0 if asc else cmp > 0)
	return out

static func _compare_items(a: Dictionary, b: Dictionary, by: String) -> int:
	match by:
		"price":
			var pa := item_price_gp(a)
			var pb := item_price_gp(b)
			if pa != pb: return -1 if pa < pb else 1
			var ra := rarity_rank(a)
			var rb := rarity_rank(b)
			return 0 if ra == rb else (-1 if ra < rb else 1)
		"rarity":
			var ra := rarity_rank(a)
			var rb := rarity_rank(b)
			if ra != rb: return -1 if ra < rb else 1
			var pa := item_price_gp(a)
			var pb := item_price_gp(b)
			return 0 if pa == pb else (-1 if pa < pb else 1)
		"type":
			var ca := int(CATEGORY_ORDER.get(str(a.get("category", "gear")).to_lower(), 99))
			var cb := int(CATEGORY_ORDER.get(str(b.get("category", "gear")).to_lower(), 99))
			if ca != cb: return -1 if ca < cb else 1
			var sa := str(a.get("slot", "") if a.get("slot") != null else "")
			var sb := str(b.get("slot", "") if b.get("slot") != null else "")
			if sa != sb: return -1 if sa < sb else 1
			var ra := rarity_rank(a)
			var rb := rarity_rank(b)
			return 0 if ra == rb else (1 if ra < rb else -1)
		"name":
			var na := str(a.get("name", "")).to_lower()
			var nb := str(b.get("name", "")).to_lower()
			return 0 if na == nb else (-1 if na < nb else 1)
		"weight":
			var wa := stack_weight_lb(a)
			var wb := stack_weight_lb(b)
			if not is_equal_approx(wa, wb): return -1 if wa < wb else 1
			return 0
		"date_found":
			var ra := int(a.get("acquired_round", 0))
			var rb := int(b.get("acquired_round", 0))
			if ra != rb: return -1 if ra < rb else 1
			var sa := int(a.get("acquired_seq", 0))
			var sb := int(b.get("acquired_seq", 0))
			return 0 if sa == sb else (-1 if sa < sb else 1)
	return 0

## Loads a 2D item icon from res://art/items/<key>.webp (or .png fallback, scroll_generic, or drawn SVG fallback).
static func icon_of(item: Dictionary) -> Texture2D:
	var candidates: Array[String] = []
	var ik := str(item.get("icon_key", "") if item.get("icon_key") != null else "")
	if ik != "":
		candidates.append(ik.get_basename())
		candidates.append(ik)
	var iurl := str(item.get("icon_url", "") if item.get("icon_url") != null else "")
	if iurl != "":
		candidates.append(iurl.get_file().get_basename())
	var raw_id := str(item.get("item", item.get("id", "")))
	if raw_id != "":
		candidates.append(raw_id)
		candidates.append(raw_id.replace(".", "_"))
		if raw_id.begins_with("spell_scroll:"):
			candidates.append("scroll_" + raw_id.trim_prefix("spell_scroll:"))
		if raw_id.begins_with("item."):
			candidates.append(raw_id.trim_prefix("item."))
	for key: String in candidates:
		if key == "": continue
		var tex := Ui.picture("items", key)
		if tex: return tex
		var png := "res://art/items/%s.png" % key
		if ResourceLoader.exists(png): return load(png)
	# Scroll generic fallback per Track C asset pipeline
	if str(item.get("category", "")) == "scroll" or raw_id.begins_with("spell_scroll:"):
		var gen := Ui.picture("items", "scroll_generic")
		if gen: return gen
	# Final crisp category SVG fallback
	var grp := filter_group(item)
	if not _fallback_icons.has(grp):
		for f: Array in FILTERS:
			if f[0] == grp:
				_fallback_icons[grp] = Ui.drawn(f[2])
				break
		if not _fallback_icons.has(grp): _fallback_icons[grp] = Ui.drawn(FILTERS[0][2])
	return _fallback_icons[grp]

## StyleBox for a tile or icon badge colored by rarity.
static func rarity_box(rarity: Variant, active := false, pad := 3.0) -> StyleBoxFlat:
	var info := rarity_info(rarity)
	var s := StyleBoxFlat.new()
	s.bg_color = Color(info.glow if active else info.fill)
	s.border_color = Color("#F5E2B3") if active else Color(info.border)
	s.set_border_width_all(2 if active or int(info.rank) >= 2 else 1)
	s.set_corner_radius_all(3)
	s.set_content_margin_all(pad)
	if int(info.rank) >= 2:
		s.shadow_color = Color(Color(info.border), 0.35 if active else 0.18)
		s.shadow_size = 4 if active else 2
	return s

# ---------------------------------------------------------------- single square grid tile
class ItemTile extends Button:
	signal hovered(item: Dictionary)
	signal unhovered()
	signal selected(item: Dictionary, key: String)
	signal activated(item: Dictionary, key: String)
	signal secondary(item: Dictionary, key: String)

	var item: Dictionary
	var key := ""
	var staged := 0
	var is_selected := false
	var grid_mode := "inventory"
	var _icon_tex: Texture2D
	var _locked := false
	var _lock_tag := ""
	var _rarity_info: Dictionary

	func _init(item_: Dictionary, key_: String, px: float, staged_: int, sel_: bool, mode_: String) -> void:
		item = item_
		key = key_
		staged = staged_
		is_selected = sel_
		grid_mode = mode_
		_rarity_info = ItemGrid.rarity_info(item.get("rarity", "mundane"))
		_icon_tex = ItemGrid.icon_of(item)
		_refresh_lock()
		name = ("Tile_" + key).validate_node_name()
		custom_minimum_size = Vector2(px, px)
		focus_mode = Control.FOCUS_ALL
		mouse_filter = Control.MOUSE_FILTER_PASS
		accessibility_name = _a11y_label()
		tooltip_text = _short_tip()
		_apply_style()
		mouse_entered.connect(func() -> void: hovered.emit(item))
		mouse_exited.connect(func() -> void: unhovered.emit())
		focus_entered.connect(func() -> void: hovered.emit(item))
		gui_input.connect(_on_gui_input)

	func _refresh_lock() -> void:
		var reason := str(item.get("locked_reason", "") if item.get("locked_reason") != null else "")
		var unsell := str(item.get("_unsellable_reason", "") if item.get("_unsellable_reason") != null else "")
		var stock: Variant = item.get("stock")
		var out_of_stock := stock != null and int(stock) <= 0
		_locked = reason != "" or unsell != "" or out_of_stock
		_lock_tag = ""
		if out_of_stock: _lock_tag = "OUT"
		elif reason != "":
			if ItemGrid._tier_re == null: ItemGrid._tier_re = RegEx.create_from_string("Tier (\\d)")
			var m := ItemGrid._tier_re.search(reason)
			_lock_tag = "T" + m.get_string(1) if m else "LOCK"
		elif unsell != "":
			_lock_tag = "EQ" if item.get("equipped", false) else ("ATT" if item.get("attuned", false) else "HOLD")

	func _a11y_label() -> String:
		var parts: Array[String] = [str(item.get("name", "Item"))]
		if item.get("identified", true) == false: parts.append("Unidentified")
		if item.get("attuned", false): parts.append("Attuned")
		if item.get("equipped", false): parts.append("Equipped")
		var q := _display_qty()
		if q > 1: parts.append("quantity %d" % q)
		var p := ItemGrid.item_price_gp(item)
		if p > 0: parts.append("%d gp" % p)
		return ", ".join(parts)

	func _short_tip() -> String:
		var nm := str(item.get("name", "Item"))
		var q := _display_qty()
		var wt := ItemGrid.stack_weight_lb(item)
		var head := "%s ×%d · %s lb" % [nm, q, Gear.number(wt)] if grid_mode != "shop" else nm
		var lines: Array[String] = [head]
		var p := ItemGrid.item_price_gp(item)
		if p > 0: lines.append("%s gp" % Metric.write(p))
		var reason := str(item.get("locked_reason", "") if item.get("locked_reason") != null else "")
		var unsell := str(item.get("_unsellable_reason", "") if item.get("_unsellable_reason") != null else "")
		if reason != "": lines.append(reason)
		elif unsell != "": lines.append(unsell)
		return "\n".join(lines)

	func _display_qty() -> int:
		if grid_mode == "shop":
			var stock: Variant = item.get("stock")
			if stock != null: return maxi(0, int(stock) - staged)
			return int(item.get("qty", 1))
		return int(item.get("qty", item.get("available", 1)))

	func set_staged(n: int) -> void:
		if staged == n: return
		staged = n
		queue_redraw()

	func set_selected(sel: bool) -> void:
		if is_selected == sel: return
		is_selected = sel
		_apply_style()
		queue_redraw()

	func _apply_style() -> void:
		var normal := ItemGrid.rarity_box(item.get("rarity", "mundane"), is_selected, 2.0)
		var hover := ItemGrid.rarity_box(item.get("rarity", "mundane"), true, 2.0)
		hover.border_color = Color("#F6EBCF")
		add_theme_stylebox_override("normal", normal)
		add_theme_stylebox_override("hover", hover)
		add_theme_stylebox_override("pressed", hover)
		add_theme_stylebox_override("disabled", normal)

	func _on_gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed:
			if e.button_index == MOUSE_BUTTON_LEFT:
				if e.double_click: activated.emit(item, key)
				else: selected.emit(item, key)
				accept_event()
			elif e.button_index == MOUSE_BUTTON_RIGHT:
				secondary.emit(item, key)
				accept_event()
		elif e is InputEventKey and e.pressed and e.keycode in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]:
			activated.emit(item, key)
			accept_event()

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		var rank := int(_rarity_info.rank)
		# Subtle bottom rarity gradient glow inside frame (BG3 look)
		if rank >= 2:
			var glow_col := Color(_rarity_info.border)
			draw_rect(Rect2(2, size.y * 0.56, size.x - 4, size.y * 0.42), Color(glow_col, 0.20 if not _locked else 0.08))
		# Draw 2D icon
		if _icon_tex:
			var pad := 5.0
			var box := Rect2(Vector2(pad, pad), size - Vector2(pad * 2.0, pad * 2.0))
			var tint := Color(0.52, 0.50, 0.48, 0.58) if _locked else Color.WHITE
			draw_texture_rect(_icon_tex, box, false, tint)
		# Top-left status badge: Unidentified '?' or Attuned gem
		var font_b := Ui.strong()
		if item.get("identified", true) == false:
			_badge(Rect2(3, 3, 18, 17), Color("#3B1B54", 0.94), Color("#C084FC"), "?", Color("#F3E8FF"), font_b, 13)
		elif item.get("attuned", false):
			_badge(Rect2(3, 3, 18, 17), Color("#15314D", 0.94), Color("#60A5FA"), "◆", Color("#93C5FD"), font_b, 12)
		elif item.get("requires_attunement", false):
			_badge(Rect2(3, 3, 18, 17), Color("#1B1814", 0.85), Color("#8B7E68"), "◇", Color("#C5B291"), font_b, 12)
		# Top-right badge: Staged count OR Locked tier tag OR Equipped 'E' OR Rotating Curio '✦'
		if staged > 0:
			var stxt := "+%d" % staged if grid_mode == "shop" else "−%d" % staged
			var bw := 24.0 if stxt.length() <= 2 else 30.0
			_badge(Rect2(size.x - bw - 3, 3, bw, 17), Color("#4D3511", 0.96), Ui.ACCENT, stxt, Color("#FFE49C"), font_b, 12)
		elif _lock_tag != "":
			var lw := 28.0 if _lock_tag.length() <= 3 else 36.0
			_badge(Rect2(size.x - lw - 3, 3, lw, 16), Color("#2B1410", 0.92), Color("#C2622E"), _lock_tag, Color("#FDBA74"), font_b, 11)
		elif item.get("equipped", false):
			_badge(Rect2(size.x - 19, 3, 16, 16), Color("#3B2B11", 0.94), Ui.ACCENT, "E", Color("#FDE68A"), font_b, 11)
		elif bool(item.get("rotating", false)):
			_badge(Rect2(size.x - 19, 3, 16, 16), Color("#2B1F0A", 0.94), Color("#D97706"), "✦", Color("#FCD34D"), font_b, 11)
		# Bottom-left badge: charges (e.g. 5/7)
		var ch: Variant = item.get("charges")
		var mch: Variant = item.get("max_charges")
		if ch != null and mch != null and int(mch) > 0:
			var ctxt := "%d/%d" % [int(ch), int(mch)]
			_badge(Rect2(3, size.y - 18, 28, 15), Color("#0E2233", 0.92), Color("#38BDF8"), ctxt, Color("#BAE6FD"), font_b, 10)
		# Bottom-right stack / stock count
		if grid_mode == "shop" and item.get("stock") != null:
			var rem := maxi(0, int(item.stock) - staged)
			var t := "×%d" % rem
			_badge(Rect2(size.x - 26, size.y - 19, 23, 16), Color("#120E0B", 0.88), Color("#6B5A44"), t, Color("#F0E4CA") if rem > 0 else Color("#E07A5F"), font_b, 11)
		else:
			var qty := int(item.get("qty", item.get("available", 1)))
			if qty > 1:
				var qtxt := str(qty)
				var qw := maxf(18.0, 9.0 + qtxt.length() * 7.0)
				_badge(Rect2(size.x - qw - 3, size.y - 19, qw, 16), Color("#120E0B", 0.88), Color("#5A4A38"), qtxt, Color("#F5EAD2"), font_b, 12)
		# Selection corner highlights
		if is_selected:
			draw_rect(r.grow(-1), Color("#F6EBCF"), false, 2.0)

	func _badge(rect: Rect2, fill: Color, border: Color, txt: String, col: Color, font: Font, fsize: int) -> void:
		draw_rect(rect, fill)
		draw_rect(rect, border, false, 1.0)
		var l := TextLine.new()
		l.add_string(txt, font, fsize)
		l.width = rect.size.x
		l.alignment = HORIZONTAL_ALIGNMENT_CENTER
		var y := rect.position.y + (rect.size.y - l.get_size().y) * 0.5 - 1.0
		l.draw(get_canvas_item(), Vector2(rect.position.x, y), col)
