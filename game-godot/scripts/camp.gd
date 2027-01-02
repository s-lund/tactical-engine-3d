class_name Camp extends RefCounted
## What opens over a place of the Blackmarsh campaign (the panels of CampaignHUD.tsx): commissions, supplies and rest, utility spells, trade, regions, a hero, and the question before something that cannot be undone.
## Which of it is possible and what it costs is said by the server; here it is only put in order.
const WIDE := 1120.0
const HALF := 548.0
const COSTS := {free = ["#5C8F6C", "#122A1C", "#BFE3C9"], slot = ["#5D86A8", "#132433", "#BFDCF0"], potion = ["#A8803A", "#33240F", "#F0D49A"]}
var hud: Hud
var commissions: Commissions
var supplies: Supplies
var spells: Spells
var trade: Trade
var regions: Regions
var who: Who
var sure: Sure

func _init(hud_: Hud) -> void:
	hud = hud_
	commissions = Commissions.new(self, "Commissions", "Commissions")
	supplies = Supplies.new(self, "Supplies", "Supplies & rest")
	spells = Spells.new(self, "UtilitySpells", "Utility spells")
	trade = Trade.new(self, "Trade", "Trade")
	regions = Regions.new(self, "Regions", "Regional arcs")
	who = Who.new(self, "Who", "Expedition party")
	sure = Sure.new(self, "Sure", "Confirm action")
	for s: Sheet in [commissions, supplies, spells, trade, regions, who]: hud.root.add_child(s)

func show_panel(title: String) -> void:
	match title:
		"Commissions": commissions.open()
		"Supplies & rest": supplies.open()
		"Utility spells": spells.open()
		"Trade": trade.open()
		"Equipment & carried items": hud.gear.open()
		"Regional arcs": regions.open()

## One of the services the server offers.  after: what happens when it has been confirmed.
func serve(x: Dictionary, after := Callable()) -> void:
	if x.get("confirmation") and x.intent.type == "utility_spell":
		sure.ask(x.confirmation, "", func() -> void:
			hud.story.sends(x.intent.merged({confirmed = true}, true))
			if after.is_valid(): after.call())
	else: hud.story.sends(x.intent)

# ---------------------------------------------------------------- pieces
static func line(p: Part, name_: String, text: String, may: bool, press: Callable, wide: float, group := "", reason: Variant = null, picture: Texture2D = null) -> Entry:
	var e := Entry.new(name_, wide, press, false, not may)
	if picture: e.with_picture(picture, Vector2(34, 34))
	e.head(text, 18)
	if reason: e.say(reason, 16, Color("#D8A689") if not may else Color("#C5B291"))
	if group: e.set_meta("group", group)
	e.mouse_filter = Control.MOUSE_FILTER_PASS      # so that the wheel still moves the column
	p.waits(e, may)
	return e

## One of several heroes.  rows: {id, name}.
static func heroes(p: Part, rows: Array, now: String, wide: float, name_: String, may: bool, chosen: Callable) -> Container:
	var r := Ui.row(6, true)
	r.custom_minimum_size.x = wide
	for h: Dictionary in rows:
		var b := Ui.choice(h.name, "%s_%s" % [name_, h.id], h.id == now, chosen.bind(h.id))
		b.set_meta("group", name_)
		b.add_theme_font_size_override("font_size", 17)
		r.add_child(p.waits(b, may))
	return r

static func panel(border := Color("#4A3D2F"), fill := Color("#17120E")) -> Array:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Ui.box(fill, border, 14))
	p.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	var v := Ui.column(8)
	p.add_child(v)
	return [p, v]

static func title(text: String) -> Label: return Ui.label(text, 20, Ui.ACCENT, Ui.display())

## A sheet about the place the party is at; gone when a fight begins.
class CampSheet extends Sheet:
	var camp: Camp
	func _init(camp_: Camp, name_: String, says: String) -> void:
		camp = camp_
		super(camp_.hud, name_, says)
	func _show(s: Dictionary) -> void:
		if not s.has("campaign") or s.mode != "explore":
			close()
			return
		part.build(_about(s.campaign) + [hud.root.size], _build.bind(s.campaign))
		part.busy(hud.battle.acting)
	func _about(_c: Dictionary) -> Array: return []
	func _build(_c: Dictionary) -> void: pass
	func _again() -> void: hud.keep_focus(show_state.bind(hud.battle.state))
	func _sends(intent: Dictionary) -> void: hud.story.sends(intent)
	func _begin(title_: String, below := "", wide := Camp.WIDE) -> VBoxContainer:
		var v := Ui.column(12)
		part.add_child(v)
		head(v, title_, below)
		return roll(v, name + "Body", wide, 170, 12)
	## Two columns beside each other.
	func _two(into: Container) -> Array:
		var both := Ui.row(24)
		into.add_child(both)
		var r := []
		for i in 2:
			var v := Ui.column(12)
			v.custom_minimum_size.x = Camp.HALF
			both.add_child(v)
			r.append(v)
		return r

class Commissions extends CampSheet:
	func _about(c: Dictionary) -> Array: return [c.view.quests, c.view.documents, _studies(c), Clicks.list(c, "keepsakes"), District.open(c)]
	static func _studies(c: Dictionary) -> Array: return Clicks.list(c, "services").filter(func(x: Dictionary) -> bool: return x.intent.type == "study_document")
	func _build(c: Dictionary) -> void:
		var all := _begin("Commissions")
		if c.view.quests.is_empty(): all.add_child(Ui.words("No commissions accepted.", Camp.WIDE, 18, Ui.SOFT))
		for q: Dictionary in c.view.quests:
			var p := Camp.panel(Color("#8D6B33") if not q.terminal else Color("#4A3D2F"))
			p[1].add_child(Camp.title(q.title.text))
			p[1].add_child(Ui.words(q.objective.text, Camp.WIDE - 28, 18))
			p[1].add_child(Ui.label(HeroDraft.words(q.status), 16, Color("#E8C57B"), Ui.strong()))
			for r: Dictionary in q.progress:
				var line := Ui.row(8)
				var sign_ := Ui.label("✓" if r.done else "○", 17, Ui.HEAL if r.done else Color("#A89B83"), Ui.strong())
				sign_.custom_minimum_size.x = 18
				sign_.size_flags_vertical = SIZE_SHRINK_BEGIN
				line.add_child(sign_)
				line.add_child(Ui.words(r.text.text, Camp.WIDE - 54, 17))
				p[1].add_child(line)
			all.add_child(p[0])
		if not c.view.documents.is_empty():
			all.add_child(Camp.title("Documents"))
			for d: Dictionary in c.view.documents:
				var p := Camp.panel()
				var t := Ui.words(d.text.text, Camp.WIDE - 28, 17)
				t.max_lines_visible = 2
				t.text_overrun_behavior = TextServer.OVERRUN_TRIM_WORD_ELLIPSIS
				p[1].add_child(t)
				p[1].add_child(Story._first(part.waits(Ui.button("Read", "Read_" + d.id, func() -> void:
					_sends({type = "read_document", document = d.id})
					close(), "small"), District.open(c))))
				for x: Dictionary in _studies(c): if x.intent.document == d.id: p[1].add_child(Camp.line(part, "Serve_" + x.id, x.label, x.enabled, _sends.bind(x.intent), Camp.WIDE - 28, "", x.get("reason")))
				all.add_child(p[0])
		var keepsakes := Clicks.list(c, "keepsakes")
		if keepsakes:
			all.add_child(Camp.title("Keepsakes"))
			for k: Dictionary in keepsakes:
				var p := Camp.panel()
				var line := Ui.row(10)
				var ic := Ui.picture("items", k.icon_id)
				if ic:
					var tr := TextureRect.new()
					tr.texture = ic
					tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
					tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
					tr.custom_minimum_size = Vector2(32, 32)
					line.add_child(tr)
				var col := Ui.column(2)
				col.add_child(Ui.words(k.name, Camp.WIDE - 80, 18, Ui.TEXT))
				col.add_child(Ui.words("Keepsake from the road north · no monetary value", Camp.WIDE - 80, 15, Color("#A89B83")))
				line.add_child(col)
				p[1].add_child(line)
				all.add_child(p[0])

class Supplies extends CampSheet:
	var _give := ""      ## the thing that is just being handed over
	func close() -> void:
		_give = ""
		super()
	func _about(c: Dictionary) -> Array: return [c.services, c.sources, c.caches, c.salvage, c.rest, c.party, c.eligible_heroes, c.view.mode, District.open(c), _give]
	## Everything but healing, studying, the temple and spells that make no light.
	static func rows(c: Dictionary) -> Array: return Clicks.list(c, "services").filter(func(x: Dictionary) -> bool: return not x.intent.type in ["heal", "study_document"] and x.get("category") != "temple_supply" and not (x.intent.type == "utility_spell" and x.get("category") != "light"))
	func _build(c: Dictionary) -> void:
		var free := District.open(c)
		var heals := Clicks.list(c, "services").filter(func(x: Dictionary) -> bool: return x.intent.type == "heal")
		var all := _begin("Supplies & rest", "", Camp.HALF * 2 + 24 if heals else Camp.HALF + 100)
		var both := _two(all) if heals else [all]
		var wide := Camp.HALF if heals else Camp.HALF + 100
		var left: VBoxContainer = both[0]
		if c.view.mode == "explore" and c.party.any(func(p: Dictionary) -> bool: return not p.unit.get("dead", false) and p.unit.get("hp_max_reduction", 0) > 0):
			left.add_child(Ui.words("Take a Long Rest here to restore surviving heroes’ maximum HP. Healing fills only up to the reduced maximum." if c.rest.get("long_rest_gp") != null else "Return to the inn and take a Long Rest to restore surviving heroes’ maximum HP. Healing fills only up to the reduced maximum.", wide, 17, Color("#D3C3EE")))
		for x: Dictionary in rows(c):
			var long: bool = x.intent.type == "rest" and x.intent.kind == "long"
			var e := Camp.line(part, "Serve_" + x.id, x.label + (" · 8 hours" if long else ""), x.enabled, camp.serve.bind(x), wide, "services", null, Ui.picture("icons", x.get("icon")))
			if long and c.rest.wait_rounds > 0: e.say("Includes a further %d minutes of waiting before the rest begins." % ceili(c.rest.wait_rounds / 10.0), 16, Color("#E8C57B"))
			if x.get("reason"): e.say(x.reason, 16, Color("#D8A689"))
			left.add_child(e)
		for x: Dictionary in c.sources:
			var p := Camp.panel()
			p[1].add_child(Ui.words("%s · %s lb · %s" % [x.name, Gear.number(x.weight), "Carried by " + District.called(c, x.carrier) if x.get("carrier") else "Available here"], wide - 28, 18, Ui.TEXT))
			if x.get("carrier"):
				var line := Ui.row(8, true)
				line.custom_minimum_size.x = wide - 28
				var b := Ui.fold("Give to…", "Give_" + x.id, _give == x.id, func() -> void:
					_give = "" if _give == x.id else x.id
					_again())
				b.accessibility_name = "Carry " + x.name
				line.add_child(part.waits(b, free))
				line.add_child(part.waits(Ui.button("Return to pickup location", "Leave_" + x.id, _sends.bind({type = "leave_source", source = x.id}), "small"), free))
				p[1].add_child(line)
				if _give == x.id: p[1].add_child(Camp.heroes(part, c.eligible_heroes, "", wide - 28, "To", free, func(id: String) -> void:
					_give = ""
					_sends({type = "transfer_source", source = x.id, hero = id})))
			left.add_child(p[0])
		for x: Dictionary in c.caches: if not x.collected: left.add_child(Camp.line(part, "Cache_" + x.id, "Collect " + x.name, free and x.can_collect, _sends.bind({type = "collect_cache", cache = x.id}), wide, "caches", x.get("reason")))
		for x: Dictionary in c.salvage:
			left.add_child(Camp.title("Salvage"))
			for i: Dictionary in x.items: left.add_child(Camp.line(part, "Salvage_%s_%s" % [x.encounter, i.id], "Take %s · %d available" % [i.name, i.qty], free, _sends.bind({type = "collect_salvage", encounter = x.encounter, item = i.id}), wide, "salvage"))
		if heals: _healing(both[1], c, heals, free)
	func _healing(v: VBoxContainer, c: Dictionary, heals: Array, free: bool) -> void:
		v.add_child(Camp.title("Healing"))
		v.add_child(Ui.words("Each heal takes one round and spends only the free cast, listed spell slot or potion shown below. Closing without selecting spends nothing.", Camp.HALF, 16, Color("#B0A287")))
		var last := {}
		for x: Dictionary in heals: last[x.intent.target] = true
		for target: String in last:
			var hp := ""
			for p: Dictionary in c.party: if p.unit.id == target: hp = "%d / %d HP%s" % [p.unit.hp, p.unit.hp_max, " · down" if p.unit.hp <= 0 else ""]
			v.add_child(Ui.label("%s · %s" % [District.called(c, target, target), hp], 18, Color("#F4E6C6"), Ui.strong()))
			for x: Dictionary in heals:
				if x.intent.target != target: continue
				var cost := Camp.healing_cost(x, c.party)
				var e := Camp.line(part, "Serve_" + x.id, x.label, free and x.enabled, _sends.bind(x.intent), Camp.HALF, "heals", null, Ui.picture("icons", x.get("icon")))
				e.say("%s%s" % [cost.badge, " · " + cost.detail if cost.detail else ""], 16, Color(Camp.COSTS[cost.kind][2]))
				if x.get("reason"): e.say(x.reason, 16, Color("#D8A689"))
				v.add_child(e)

## What a heal spends (describeHealingServiceCost in lib/campaign.ts).
static func healing_cost(x: Dictionary, party: Array) -> Dictionary:
	if x.intent.ability == "potion_healing": return {kind = "potion", badge = "Potion", detail = "1 potion · 1 round"}
	var rank: Variant = x.intent.get("slot_level")
	if rank == null and ((x.id as String).ends_with(":free") or (x.label as String).to_lower().ends_with("(free cast)")): return {kind = "free", badge = "Free cast", detail = "No slot spent · 1 round"}
	if rank == null: return {kind = "slot", badge = "Spell slot", detail = "Spends 1 slot · 1 round" if x.enabled else ""}
	var left: Variant = null
	var most: Variant = null
	for p: Dictionary in party:
		if p.unit.id != x.intent.hero: continue
		left = p.unit.get("spell_slots_%d" % rank)
		most = p.unit.get("spell_slots_%d_max" % rank)
	return {kind = "slot", badge = "Level %d slot" % rank, detail = "Spends L%d slot · 1 round" % rank if left == null else "%d%s L%d left · 1 round" % [left, "/%d" % most if most != null else "", rank]}

class Spells extends CampSheet:
	const GROUPS := {"utility:active" = "Active spell choices", "utility:divination" = "Detection & divination", "utility:locks" = "Locks, traps & manipulation", "utility:survival" = "Survival, rest & summons",
		"utility:restoration" = "Restoration & healing", "utility:buffs" = "Buffs, wards & social", "" = "Other utility spells"}
	static func rows(c: Dictionary) -> Array: return Clicks.list(c, "services").filter(func(x: Dictionary) -> bool: return x.intent.type == "utility_spell" and x.get("category") != "light")
	func _about(c: Dictionary) -> Array: return [rows(c), c.view.messages, District.open(c)]
	func _build(c: Dictionary) -> void:
		var all := _begin("Utility spells")
		if rows(c).is_empty():
			all.add_child(Ui.words("No exploration utility spells or rituals are currently available.", Camp.WIDE, 18, Ui.SOFT))
			return
		if c.view.messages:
			var p := Camp.panel(Color("#8D6B33"), Color("#21180D"))
			p[1].add_child(Story._small("Just now", Color("#E8C57B")))
			for m: Dictionary in c.view.messages:
				var l := Ui.words(m.text, Camp.WIDE - 28, 18, Color("#F0E4CA"))
				l.accessibility_live = AccessibilityServer.LIVE_POLITE
				p[1].add_child(l)
			all.add_child(p[0])
		all.add_child(Ui.words("Cast prepared exploration spells, cantrips, and rituals. Rituals spend extra exploration time instead of a spell slot.", Camp.WIDE, 16, Color("#B0A287")))
		for g: String in GROUPS:
			var some := rows(c).filter(func(x: Dictionary) -> bool: return (x.category if GROUPS.has(x.get("category") if x.get("category") else "") and x.get("category") else "") == g)
			if some.is_empty(): continue
			var p := Camp.panel(Color("#C9A24A") if g == "utility:active" else Color("#4A3D2F"), Color("#21180D") if g == "utility:active" else Color("#17120E"))
			p[1].add_child(Camp.title(GROUPS[g]))
			var grid := GridContainer.new()
			grid.columns = 2
			for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 8)
			for x: Dictionary in some:
				grid.add_child(Camp.line(part, "Serve_" + x.id, x.label + (" …" if x.get("confirmation") else ""), District.open(c) and x.enabled, camp.serve.bind(x, close), (Camp.WIDE - 36) / 2, g if g else "other", x.get("reason"), Ui.picture("icons", x.get("icon"))))
			p[1].add_child(grid)
			all.add_child(p[0])

class Trade extends CampSheet:
	## BG3-style 3-pane Trade & Staged Barter Cart sheet with Merchant Switcher tabs,
	## 4-hero inventory grid, embedded live 3D HeroStand try-on viewport, Stock/Buyback
	## merchant grid, finite merchant purse, restock countdown, and ItemTip side-by-side comparison.
	const SHEET_WIDE := 1540.0
	const SIDE_WIDE := 526.0
	const MID_WIDE := 456.0

	var buyer := ""
	var selected_shop := ""
	var merchant_tab := "stock"      ## "stock" or "buyback"
	var buy_cart := {}      ## key -> {offer: Dictionary, qty: int}
	var sell_cart := {}      ## key -> {sale: Dictionary, qty: int}

	var _fetched_shop := {}
	var _fetched_id := ""
	var _fetched_rev := -1
	var _loading_shop := ""
	var _fetch_token := 0
	var _last_rev := -1
	var _last_camp_id := ""

	var _hero_cat := "all"
	var _hero_sort := "date_found"
	var _hero_asc := false
	var _hero_query := ""
	var _shop_cat := "all"
	var _shop_sort := "price"
	var _shop_asc := false
	var _shop_query := ""

	var _stand: HeroStand
	var _stand_caption: Label
	var _tip: ItemTip
	var _hero_grid: ItemGrid
	var _shop_grid: ItemGrid
	var _cart_box: VBoxContainer
	var _balance_lbl: Label
	var _warn_lbl: Label
	var _confirm_btn: Button
	var _clear_btn: Button
	var _party_gold_lbl: Label
	var _weight_lbl: Label
	var _hovered_item := {}
	var _selected_item := {}
	var _selected_side := ""      ## "hero" or "shop"
	var _active_shop := {}
	var _active_hero_row := {}
	var _active_campaign := {}
	var _last_dress_spec := {}

	func _notification(what: int) -> void:
		if what == NOTIFICATION_PREDELETE:
			if is_instance_valid(_stand) and not _stand.is_inside_tree():
				_stand.free()

	func open_shop(shop_id := "") -> void:
		if shop_id != "":
			if shop_id != selected_shop:
				selected_shop = shop_id
				clear_cart()
		open()

	func _ensure_stand() -> HeroStand:
		if not is_instance_valid(_stand):
			_stand = HeroStand.new()
			_stand.custom_minimum_size = Vector2(MID_WIDE - 16.0, 265.0)
			_stand.size_flags_horizontal = SIZE_EXPAND_FILL
		return _stand

	func _detach_stand() -> void:
		if is_instance_valid(_stand) and _stand.get_parent():
			_stand.get_parent().remove_child(_stand)

	func close() -> void:
		_hovered_item = {}
		_detach_stand()
		super()

	func _show(s: Dictionary) -> void:
		if not s.has("campaign") or s.mode != "explore":
			close()
			return
		var c: Dictionary = s.campaign
		var cid := str(c.get("id", ""))
		var rev := int(c.get("revision", 0))
		if cid != _last_camp_id or rev != _last_rev:
			# Campaign state advanced (e.g. barter committed or traveled) — clear stale cart
			_last_camp_id = cid
			_last_rev = rev
			clear_cart()
			_hovered_item = {}
			_selected_item = {}
			_fetched_shop = {}
			_fetched_id = ""
			_fetched_rev = -1
		var resolved := _resolve_shop(c)
		if selected_shop != "" and resolved.get("id", "") != selected_shop and _loading_shop != selected_shop:
			_request_shop(c, selected_shop)
		var shows := _about(c) + [hud.root.size]
		if typeof(shows) != typeof(part._shows) or shows != part._shows:
			_detach_stand()
		part.build(shows, _build.bind(c))
		part.busy(hud.battle.acting)

	func _about(c: Dictionary) -> Array:
		return [
			_resolve_shop(c),
			Clicks.list(c, "available_merchants"),
			c.view.currency_gp,
			c.eligible_heroes,
			c.equipment,
			_buyer(c),
			selected_shop,
			merchant_tab,
			_loading_shop,
			District.open(c),
		]

	func _buyer(c: Dictionary) -> String:
		for h: Dictionary in c.eligible_heroes:
			if h.id == buyer: return buyer
		return c.eligible_heroes[0].id if c.eligible_heroes else ""

	func _default_shop(c: Dictionary) -> Dictionary:
		if c.get("merchant") is Dictionary and not (c.merchant as Dictionary).is_empty(): return c.merchant
		if c.view.get("shop") is Dictionary and not (c.view.shop as Dictionary).is_empty(): return c.view.shop
		return {}

	func _resolve_shop(c: Dictionary) -> Dictionary:
		var def := _default_shop(c)
		var avail := Clicks.list(c, "available_merchants")
		if selected_shop == "":
			if not def.is_empty(): selected_shop = str(def.get("id", ""))
			elif not avail.is_empty() and avail[0] is Dictionary: selected_shop = str(avail[0].get("id", ""))
		elif not avail.is_empty() and not avail.any(func(m: Dictionary) -> bool: return str(m.get("id", "")) == selected_shop):
			selected_shop = str(def.get("id", avail[0].get("id", "")))
		if not def.is_empty() and str(def.get("id", "")) == selected_shop:
			return def
		if _fetched_id == selected_shop and _fetched_rev == int(c.get("revision", 0)) and not _fetched_shop.is_empty():
			return _fetched_shop
		return def

	func _request_shop(c: Dictionary, shop_id: String) -> void:
		var cid := str(c.get("id", ""))
		var rev := int(c.get("revision", 0))
		if cid == "" or shop_id == "": return
		_loading_shop = shop_id
		_fetch_token += 1
		var tok := _fetch_token
		var data := await hud.story.fetch_merchant(cid, shop_id)
		if tok != _fetch_token: return
		_loading_shop = ""
		if not data.is_empty():
			_fetched_shop = data
			_fetched_id = shop_id
			_fetched_rev = rev
		if visible: _again()

	# ---------------------------------------------------------------- staged barter cart model
	func clear_cart() -> void:
		buy_cart.clear()
		sell_cart.clear()

	func stage_buy(offer: Dictionary, qty := 1) -> bool:
		if offer.is_empty() or qty <= 0: return false
		var reason := str(offer.get("locked_reason", "") if offer.get("locked_reason") != null else "")
		if reason != "": return false
		var key := ItemGrid.key_of(offer)
		var cur := int(buy_cart.get(key, {}).get("qty", 0))
		var stock: Variant = offer.get("stock")
		var max_q := int(stock) if stock != null else 99
		if max_q <= 0 or cur >= max_q: return false
		var next_q := mini(max_q, cur + qty)
		buy_cart[key] = {offer = offer, qty = next_q}
		return true

	func unstage_buy(key: String, qty := 1) -> void:
		if not buy_cart.has(key): return
		var next_q := int(buy_cart[key].qty) - qty
		if next_q <= 0: buy_cart.erase(key)
		else: buy_cart[key].qty = next_q

	func stage_sell(sale_item: Dictionary, qty := 1) -> bool:
		if sale_item.is_empty() or qty <= 0: return false
		if not bool(sale_item.get("_sellable", true)): return false
		var max_q := int(sale_item.get("available", sale_item.get("qty", 0)))
		if max_q <= 0: return false
		var key := ItemGrid.key_of(sale_item)
		var cur := int(sell_cart.get(key, {}).get("qty", 0))
		if cur >= max_q: return false
		var next_q := mini(max_q, cur + qty)
		sell_cart[key] = {sale = sale_item, qty = next_q}
		return true

	func unstage_sell(key: String, qty := 1) -> void:
		if not sell_cart.has(key): return
		var next_q := int(sell_cart[key].qty) - qty
		if next_q <= 0: sell_cart.erase(key)
		else: sell_cart[key].qty = next_q

	func cart_summary() -> Dictionary:
		var buy_gp := 0
		var sell_gp := 0
		var buy_count := 0
		var sell_count := 0
		var buy_weight := 0.0
		var freed_by_hero := {}
		var buy_lines: Array = []
		var sell_lines: Array = []
		for k: String in buy_cart:
			var entry: Dictionary = buy_cart[k]
			var o: Dictionary = entry.offer
			var q := int(entry.qty)
			buy_gp += int(o.get("price_gp", 0)) * q
			buy_count += q
			buy_weight += float(o.get("weight_lb", 0.0)) * q
			buy_lines.append({
				offer = str(o.get("id", "")),
				qty = q,
				from_buyback = bool(o.get("from_buyback", false)),
				instance_id = o.get("instance_id"),
			})
		for k: String in sell_cart:
			var entry: Dictionary = sell_cart[k]
			var s_it: Dictionary = entry.sale
			var q := int(entry.qty)
			var h_id := str(s_it.get("hero", ""))
			sell_gp += int(s_it.get("price_gp", 0)) * q
			sell_count += q
			var wt := ItemGrid.unit_weight_lb(s_it) * q
			freed_by_hero[h_id] = float(freed_by_hero.get(h_id, 0.0)) + wt
			sell_lines.append({
				hero = h_id,
				item = str(s_it.get("item", s_it.get("id", ""))),
				qty = q,
				quality = s_it.get("quality"),
				instance_id = s_it.get("instance_id"),
			})
		return {
			buy_gp = buy_gp,
			sell_gp = sell_gp,
			net_gp = buy_gp - sell_gp,
			buy_count = buy_count,
			sell_count = sell_count,
			buy_weight_lb = buy_weight,
			sell_weight_by_hero = freed_by_hero,
			buy_lines = buy_lines,
			sell_lines = sell_lines,
		}

	func barter_intent(shop_id: String, buyer_hero: String) -> Dictionary:
		var sum := cart_summary()
		return {
			type = "barter",
			shop = shop_id,
			buyer_hero = buyer_hero,
			buy = sum.buy_lines,
			sell = sum.sell_lines,
		}

	func _staged_map(cart: Dictionary) -> Dictionary:
		var m := {}
		for k: String in cart: m[k] = int(cart[k].qty)
		return m

	# ---------------------------------------------------------------- UI build
	func _build(c: Dictionary) -> void:
		_active_campaign = c
		var total_w := minf(SHEET_WIDE, hud.root.size.x - 64.0)
		var root_v := Ui.column(8)
		root_v.custom_minimum_size.x = total_w
		part.add_child(root_v)

		var shop := _resolve_shop(c)
		_active_shop = shop
		var avail := Clicks.list(c, "available_merchants")
		var free := District.open(c)
		var to := _buyer(c)

		# Header row with title + close
		var mname := str(shop.get("merchant_name", "Trade")) if not shop.is_empty() else "Trade"
		var msub := str(shop.get("merchant_title", "")) if not shop.is_empty() else ""
		head(root_v, mname, msub)

		# Hub merchant switcher tabs when multiple merchants are available
		if avail.size() > 1:
			var mtabs := Ui.row(8, true)
			mtabs.custom_minimum_size.x = total_w
			for m: Variant in avail:
				if not m is Dictionary: continue
				var mid := str(m.get("id", ""))
				var on := mid == str(shop.get("id", selected_shop))
				var b := Ui.choice(str(m.get("name", mid)), "Merchant_" + mid, on, func() -> void:
					if mid == selected_shop: return
					selected_shop = mid
					merchant_tab = "stock"
					clear_cart()
					_hovered_item = {}
					_selected_item = {}
					if str(_default_shop(c).get("id", "")) != mid:
						_request_shop(c, mid)
					_again())
				b.set_meta("group", "merchants")
				b.set_meta("shop_id", mid)
				b.add_theme_font_size_override("font_size", 16)
				var port := str(m.get("portrait_url", m.get("portrait", "")))
				var pic := Ui.picture("portraits", port)
				if pic:
					b.icon = Ui.thumbnail(pic, 24.0)
					b.add_theme_constant_override("icon_max_width", 24)
				mtabs.add_child(part.waits(b, free))
			if _loading_shop != "":
				mtabs.add_child(Ui.label("Loading merchant…", 15, Color("#E8C57B")))
			root_v.add_child(mtabs)

		if shop.is_empty():
			root_v.add_child(Ui.words("There is no one to trade with here.", total_w, 18, Ui.SOFT))
			return

		# Active hero equipment row
		_active_hero_row = {}
		for r: Variant in Clicks.list(c, "equipment"):
			if r is Dictionary and str(r.get("id", "")) == to:
				_active_hero_row = r
				break
		if _active_hero_row.is_empty() and not Clicks.list(c, "equipment").is_empty():
			_active_hero_row = c.equipment[0]

		# Compute responsive column widths
		var mid_w := clampf(MID_WIDE, 390.0, total_w * 0.30)
		var side_w := (total_w - mid_w - 24.0) * 0.5
		var grid_cols := maxi(5, int((side_w - 24.0) / 68.0))
		var grid_h := clampf(hud.root.size.y - 475.0, 220.0, 390.0)

		var cols := Ui.row(12)
		root_v.add_child(cols)

		# LEFT PANE: 4-Hero portrait tabs + Party gold + Hero carried ItemGrid
		var left := _build_hero_pane(c, shop, to, free, side_w, grid_cols, grid_h)
		cols.add_child(left)

		# CENTER PANE: Live 3D HeroStand Try-On + Staged Barter Cart
		var center := _build_center_pane(c, shop, to, free, mid_w)
		cols.add_child(center)

		# RIGHT PANE: Merchant header + Finite Purse + Stock/Buyback ItemGrid
		var right := _build_merchant_pane(c, shop, free, side_w, grid_cols, grid_h)
		cols.add_child(right)

		# BOTTOM INSPECTOR: ItemTip with side-by-side equipped comparison & Stage controls
		_tip = ItemTip.new(true)
		_tip.custom_minimum_size = Vector2(total_w, 148.0)
		root_v.add_child(_tip)

		_refresh_cart_ui()
		_refresh_try_on(_hovered_item if not _hovered_item.is_empty() else _selected_item)
		_refresh_inspector(_hovered_item if not _hovered_item.is_empty() else _selected_item, _selected_side)

	func _build_hero_pane(c: Dictionary, shop: Dictionary, to: String, free: bool, wide: float, grid_cols: int, grid_h: float) -> VBoxContainer:
		var v := Ui.column(6)
		v.custom_minimum_size.x = wide

		# 4-Hero portrait tabs
		var htabs := Ui.row(5, true)
		htabs.custom_minimum_size.x = wide
		for h: Dictionary in c.eligible_heroes:
			var on: bool = h.id == to
			var b := Ui.choice(h.name, "Buyer_" + h.id, on, func() -> void:
				buyer = h.id
				_hovered_item = {}
				if _selected_side == "hero": _selected_item = {}
				_again())
			b.set_meta("group", "Buyer")
			b.add_theme_font_size_override("font_size", 15)
			var unit := Gear.find_hero_unit(hud.battle.state, h.id)
			var pic := Ui.portrait_picture(unit) if not unit.is_empty() else null
			if pic:
				b.icon = Ui.thumbnail(pic, 24.0)
				b.add_theme_constant_override("icon_max_width", 24)
			htabs.add_child(part.waits(b, free))
		v.add_child(htabs)

		# Party gold purse + active hero metric carry weight bar
		var purse_panel := PanelContainer.new()
		purse_panel.add_theme_stylebox_override("panel", Ui.box(Color("#1A140E", 0.96), Color("#6B5534"), 8))
		var pv := Ui.column(3)
		purse_panel.add_child(pv)
		var g_row := Ui.row(8)
		_party_gold_lbl = Ui.label("Party Purse: %s gp" % Metric.write(float(c.view.currency_gp)), 17, Color("#F6DF98"), Ui.strong())
		_party_gold_lbl.size_flags_horizontal = SIZE_EXPAND_FILL
		g_row.add_child(_party_gold_lbl)
		_weight_lbl = Ui.label("", 14, Ui.SOFT)
		g_row.add_child(_weight_lbl)
		pv.add_child(g_row)
		v.add_child(purse_panel)

		# Hero carried items grid (enriched with sell price & protection reason from shop.sales)
		var hero_items := _hero_grid_items(shop, _active_hero_row, to)
		_hero_grid = ItemGrid.new("inventory", grid_cols, 62.0)
		_hero_grid.category = _hero_cat
		_hero_grid.sort_by = _hero_sort
		_hero_grid.ascending = _hero_asc
		_hero_grid.search_text = _hero_query
		_hero_grid.empty_text = "No carried items for this hero match the filter."
		_hero_grid.set_height_bounds(grid_h, grid_h)
		_hero_grid.filter_changed.connect(func(cat: String, sb: String, asc: bool, q: String) -> void:
			_hero_cat = cat
			_hero_sort = sb
			_hero_asc = asc
			_hero_query = q)
		_hero_grid.item_hovered.connect(func(it: Dictionary) -> void:
			_hovered_item = it
			_refresh_try_on(it)
			_refresh_inspector(it, "hero"))
		_hero_grid.item_unhovered.connect(func() -> void:
			_hovered_item = {}
			_refresh_try_on(_selected_item)
			_refresh_inspector(_selected_item, _selected_side))
		_hero_grid.item_selected.connect(func(it: Dictionary) -> void:
			_selected_item = it
			_selected_side = "hero"
			if free and bool(it.get("_sellable", false)):
				stage_sell(it, 1)
				_refresh_cart_ui()
			_refresh_try_on(it)
			_refresh_inspector(it, "hero"))
		_hero_grid.item_activated.connect(func(it: Dictionary) -> void:
			_selected_item = it
			_selected_side = "hero"
			if free and bool(it.get("_sellable", false)):
				stage_sell(it, 1)
				_refresh_cart_ui()
			_refresh_inspector(it, "hero"))
		_hero_grid.item_secondary.connect(func(it: Dictionary) -> void:
			unstage_sell(ItemGrid.key_of(it), 1)
			_refresh_cart_ui()
			_refresh_inspector(it, "hero"))
		_hero_grid.set_items(hero_items, _staged_map(sell_cart))
		_hero_grid._style_filters()
		_hero_grid._update_dir_button()
		if _hero_query != "" and is_instance_valid(_hero_grid._search_edit):
			_hero_grid._search_edit.text = _hero_query
		v.add_child(_hero_grid)
		return v

	func _hero_grid_items(shop: Dictionary, hero_row: Dictionary, hero_id: String) -> Array:
		var sale_by_inst := {}
		var sale_by_key := {}
		for s_raw: Variant in Clicks.list(shop, "sales"):
			if not s_raw is Dictionary or str(s_raw.get("hero", "")) != hero_id: continue
			var inst := str(s_raw.get("instance_id", "") if s_raw.get("instance_id") != null else "")
			if inst != "": sale_by_inst[inst] = s_raw
			var sk := "%s|%s" % [str(s_raw.get("item", "")), str(s_raw.get("quality", "") if s_raw.get("quality") != null else "")]
			sale_by_key[sk] = s_raw

		var out: Array = []
		var carried := Clicks.list(hero_row, "carried")
		for idx in carried.size():
			var raw: Variant = carried[idx]
			if not raw is Dictionary: continue
			var it: Dictionary = (raw as Dictionary).duplicate(true)
			var iid := str(it.get("id", ""))
			var qual := str(it.get("quality", "") if it.get("quality") != null else "")
			var inst := str(it.get("instance_id", "") if it.get("instance_id") != null else "")
			var matched: Dictionary = sale_by_inst.get(inst, {}) if inst != "" else sale_by_key.get("%s|%s" % [iid, qual], {})
			it["hero"] = hero_id
			it["item"] = iid
			it["_grid_key"] = "sell:%s:%s" % [hero_id, inst if inst != "" else "%s|%s|%d" % [iid, qual, idx]]
			if not matched.is_empty():
				it["_sellable"] = true
				it["price_gp"] = int(matched.get("price_gp", 0))
				it["available"] = int(matched.get("available", it.get("qty", 1)))
				it["_unsellable_reason"] = ""
			else:
				it["_sellable"] = false
				it["available"] = 0
				if bool(it.get("attuned", false)):
					it["_unsellable_reason"] = "Protected: unattune this item before selling."
				elif bool(it.get("equipped", false)):
					it["_unsellable_reason"] = "Protected: unequip this item before selling."
				elif iid in ["spellbook", "holy_symbol", "arcane_focus", "druidic_focus", "diamond_300gp"]:
					it["_unsellable_reason"] = "Protected class or quest gear."
				else:
					it["_unsellable_reason"] = "Merchant will not purchase this item."
			out.append(it)
		return out

	func _build_center_pane(c: Dictionary, shop: Dictionary, to: String, free: bool, wide: float) -> VBoxContainer:
		var v := Ui.column(8)
		v.custom_minimum_size.x = wide

		# Live 3D Try-On stage
		var stand_panel := PanelContainer.new()
		stand_panel.add_theme_stylebox_override("panel", Ui.box(Color("#120E0B", 0.98), Ui.STRONG, 6))
		var sv := Ui.column(4)
		stand_panel.add_child(sv)
		var stand := _ensure_stand()
		stand.custom_minimum_size = Vector2(wide - 14.0, 260.0)
		sv.add_child(stand)
		var cap_row := Ui.row(6)
		_stand_caption = Ui.label("Live 3D Try-On", 14, Color("#E8C57B"), Ui.strong())
		_stand_caption.size_flags_horizontal = SIZE_EXPAND_FILL
		_stand_caption.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		cap_row.add_child(_stand_caption)
		cap_row.add_child(Ui.button("⟲", "TradeTurnL", func() -> void: stand.turn(-0.5), "small", "Rotate hero left"))
		cap_row.add_child(Ui.button("⟳", "TradeTurnR", func() -> void: stand.turn(0.5), "small", "Rotate hero right"))
		cap_row.add_child(Ui.button("Reset", "TradeResetStand", func() -> void:
			_hovered_item = {}
			_refresh_try_on({}), "small", "Reset 3D preview to equipped gear"))
		sv.add_child(cap_row)
		v.add_child(stand_panel)

		# Staged Barter Cart
		var cart_panel := PanelContainer.new()
		cart_panel.size_flags_vertical = SIZE_EXPAND_FILL
		cart_panel.add_theme_stylebox_override("panel", Ui.box(Color("#17120E", 0.98), Color("#6B5534"), 9))
		var cv := Ui.column(6)
		cart_panel.add_child(cv)

		var hdr := Ui.row(8)
		var ttl := Ui.label("Staged Barter Cart", 17, Ui.ACCENT, Ui.display())
		ttl.size_flags_horizontal = SIZE_EXPAND_FILL
		hdr.add_child(ttl)
		_clear_btn = Ui.button("Clear", "TradeClearCart", func() -> void:
			clear_cart()
			_refresh_cart_ui(), "small", "Clear barter cart")
		hdr.add_child(_clear_btn)
		cv.add_child(hdr)

		var cart_scroll := ScrollContainer.new()
		cart_scroll.name = "BarterCartScroll"
		cart_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		cart_scroll.custom_minimum_size = Vector2(wide - 20.0, 145.0)
		cart_scroll.size_flags_vertical = SIZE_EXPAND_FILL
		_cart_box = Ui.column(4)
		_cart_box.size_flags_horizontal = SIZE_EXPAND_FILL
		cart_scroll.add_child(_cart_box)
		cv.add_child(cart_scroll)

		_balance_lbl = Ui.label("Click items to stage for barter", 16, Color("#E8C57B"), Ui.strong())
		_balance_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		cv.add_child(_balance_lbl)

		_warn_lbl = Ui.words("", wide - 20.0, 14, Color("#F1B2A0"))
		_warn_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_warn_lbl.visible = false
		cv.add_child(_warn_lbl)

		_confirm_btn = part.waits(Ui.button("Confirm Barter", "TradeConfirmBarter", func() -> void:
			var intent := barter_intent(str(shop.get("id", "")), to)
			if (intent.buy as Array).is_empty() and (intent.sell as Array).is_empty(): return
			_sends(intent), "gold", "Confirm staged barter trade"), false)
		_confirm_btn.size_flags_horizontal = SIZE_EXPAND_FILL
		cv.add_child(_confirm_btn)
		v.add_child(cart_panel)
		return v

	func _build_merchant_pane(c: Dictionary, shop: Dictionary, free: bool, wide: float, grid_cols: int, grid_h: float) -> VBoxContainer:
		var v := Ui.column(6)
		v.custom_minimum_size.x = wide

		# Merchant portrait, finite gold purse, restock countdown, tier badge
		var hdr_panel := PanelContainer.new()
		hdr_panel.add_theme_stylebox_override("panel", Ui.box(Color("#1A140E", 0.96), Color("#6B5534"), 8))
		var hrow := Ui.row(10)
		hdr_panel.add_child(hrow)

		var port := str(shop.get("portrait_url", "") if shop.get("portrait_url") != null else "")
		var pic := Ui.asset(port) if port.begins_with("/assets/") else Ui.picture("portraits", port)
		if pic:
			var face := Story.Face.new(pic, Vector2(54, 68))
			face.accessibility_name = str(shop.get("merchant_name", "Merchant")) + " portrait"
			hrow.add_child(face)

		var info := Ui.column(4)
		info.size_flags_horizontal = SIZE_EXPAND_FILL
		hrow.add_child(info)

		var top_line := Ui.row(6, true)
		var m_gold: Variant = shop.get("gold_gp")
		var m_max: Variant = shop.get("max_gold_gp")
		var gold_txt := "Merchant Purse: %s / %s gp" % [Metric.write(float(m_gold)), Metric.write(float(m_max))] if m_gold != null and m_max != null else "Merchant Purse: Unlimited"
		top_line.add_child(Ui.label(gold_txt, 16, Color("#F6DF98"), Ui.strong()))
		info.add_child(top_line)

		if m_gold != null and m_max != null and float(m_max) > 0.0:
			info.add_child(Ui.Bar.new(float(m_gold) / float(m_max), Color("#D8A63C"), wide - 100.0, 6.0))

		var offers := Clicks.list(shop, "offers")
		var buyback := Clicks.list(shop, "buyback")
		var rotating_n := 0
		for raw_o: Variant in offers:
			if raw_o is Dictionary and bool((raw_o as Dictionary).get("rotating", false)):
				rotating_n += 1
		var badges := Ui.row(6, true)
		var tier_lbl := str(shop.get("tier_label", "Tier %d" % int(shop.get("party_tier", 1))))
		badges.add_child(Ui.chip(tier_lbl, ["#A8803A", "#2C200E", "#F6E2A8"], 13))
		if rotating_n > 0:
			badges.add_child(Ui.chip("%d Rotating" % rotating_n, ["#7B68EE", "#1E1938", "#D6CEFF"], 13))
		if shop.get("days_until_refresh") != null:
			var d := int(shop.days_until_refresh)
			badges.add_child(Ui.chip("Restocks in %d %s" % [d, "day" if d == 1 else "days"], ["#3E7FA8", "#102433", "#BFDCF0"], 13))
		var mult := float(shop.get("price_multiplier", 1.0))
		if not is_equal_approx(mult, 1.0):
			badges.add_child(Ui.chip("Price ×%.2f" % mult, ["#5C8F6C", "#122A1C", "#BFE3C9"] if mult < 1.0 else ["#C2622E", "#31190B", "#FDBA74"], 13))
		info.add_child(badges)
		v.add_child(hdr_panel)

		# Stock / Buyback sub-tabs
		var stabs := Ui.row(6)
		stabs.add_child(Ui.choice("Stock (%d)" % offers.size(), "MerchantTab_stock", merchant_tab == "stock", func() -> void:
			merchant_tab = "stock"
			_again()))
		stabs.add_child(Ui.choice("Buyback (%d)" % buyback.size(), "MerchantTab_buyback", merchant_tab == "buyback", func() -> void:
			merchant_tab = "buyback"
			_again()))
		v.add_child(stabs)

		# Merchant ItemGrid
		var shown_offers := buyback if merchant_tab == "buyback" else offers
		_shop_grid = ItemGrid.new("shop", grid_cols, 62.0)
		_shop_grid.category = _shop_cat
		_shop_grid.sort_by = _shop_sort
		_shop_grid.ascending = _shop_asc
		_shop_grid.search_text = _shop_query
		_shop_grid.empty_text = "No items in merchant buyback yet." if merchant_tab == "buyback" else "No merchant stock matches this filter."
		_shop_grid.set_height_bounds(grid_h, grid_h)
		_shop_grid.filter_changed.connect(func(cat: String, sb: String, asc: bool, q: String) -> void:
			_shop_cat = cat
			_shop_sort = sb
			_shop_asc = asc
			_shop_query = q)
		_shop_grid.item_hovered.connect(func(it: Dictionary) -> void:
			_hovered_item = it
			_refresh_try_on(it)
			_refresh_inspector(it, "shop"))
		_shop_grid.item_unhovered.connect(func() -> void:
			_hovered_item = {}
			_refresh_try_on(_selected_item)
			_refresh_inspector(_selected_item, _selected_side))
		_shop_grid.item_selected.connect(func(it: Dictionary) -> void:
			_selected_item = it
			_selected_side = "shop"
			if free:
				stage_buy(it, 1)
				_refresh_cart_ui()
			_refresh_try_on(it)
			_refresh_inspector(it, "shop"))
		_shop_grid.item_activated.connect(func(it: Dictionary) -> void:
			_selected_item = it
			_selected_side = "shop"
			if free:
				stage_buy(it, 1)
				_refresh_cart_ui()
			_refresh_inspector(it, "shop"))
		_shop_grid.item_secondary.connect(func(it: Dictionary) -> void:
			unstage_buy(ItemGrid.key_of(it), 1)
			_refresh_cart_ui()
			_refresh_inspector(it, "shop"))
		_shop_grid.set_items(shown_offers, _staged_map(buy_cart))
		_shop_grid._style_filters()
		_shop_grid._update_dir_button()
		if _shop_query != "" and is_instance_valid(_shop_grid._search_edit):
			_shop_grid._search_edit.text = _shop_query
		v.add_child(_shop_grid)
		return v

	func _refresh_cart_ui() -> void:
		if not is_instance_valid(_cart_box): return
		var c := _active_campaign
		var shop := _active_shop
		var to := _buyer(c) if not c.is_empty() else ""
		var sum := cart_summary()
		if is_instance_valid(_hero_grid): _hero_grid.update_staged(_staged_map(sell_cart))
		if is_instance_valid(_shop_grid): _shop_grid.update_staged(_staged_map(buy_cart))

		Ui.clear(_cart_box)
		var empty := buy_cart.is_empty() and sell_cart.is_empty()
		if empty:
			_cart_box.add_child(Ui.label("Click any merchant or carried item to stage it into the barter cart.", 14, Ui.SOFT))
		else:
			if not buy_cart.is_empty():
				_cart_box.add_child(Ui.label("BUYING (%d · %s gp)" % [sum.buy_count, Metric.write(sum.buy_gp)], 13, Color("#7EC4FF"), Ui.strong()))
				for k: String in buy_cart.keys():
					var e: Dictionary = buy_cart[k]
					var o: Dictionary = e.offer
					var q := int(e.qty)
					_cart_box.add_child(_cart_row(str(o.get("name", "Item")), q, int(o.get("price_gp", 0)) * q, func() -> void:
						unstage_buy(k, 1)
						_refresh_cart_ui(), func() -> void:
						stage_buy(o, 1)
						_refresh_cart_ui(), func() -> void:
						buy_cart.erase(k)
						_refresh_cart_ui()))
			if not sell_cart.is_empty():
				_cart_box.add_child(Ui.label("SELLING (%d · +%s gp)" % [sum.sell_count, Metric.write(sum.sell_gp)], 13, Color("#76EE9E"), Ui.strong()))
				for k: String in sell_cart.keys():
					var e: Dictionary = sell_cart[k]
					var s_it: Dictionary = e.sale
					var q := int(e.qty)
					var label_txt := "%s (%s)" % [str(s_it.get("name", "Item")), District.called(c, s_it.get("hero"), "")]
					_cart_box.add_child(_cart_row(label_txt, q, int(s_it.get("price_gp", 0)) * q, func() -> void:
						unstage_sell(k, 1)
						_refresh_cart_ui(), func() -> void:
						stage_sell(s_it, 1)
						_refresh_cart_ui(), func() -> void:
						sell_cart.erase(k)
						_refresh_cart_ui()))

		# Net gold balance & validation checks
		var party_gp := int(c.view.get("currency_gp", 0)) if c.get("view") is Dictionary else 0
		var merch_gp: Variant = shop.get("gold_gp")
		var net := int(sum.net_gp)
		var problem := ""
		if not empty:
			if net > 0 and net > party_gp:
				problem = "Party needs %s gp more to cover this trade." % Metric.write(net - party_gp)
			elif net < 0 and merch_gp != null and (-net) > int(merch_gp):
				problem = "%s only has %s gp (owes %s gp)." % [str(shop.get("merchant_name", "Merchant")), Metric.write(int(merch_gp)), Metric.write(-net)]
		# Carry weight check for receiving hero
		if not _active_hero_row.is_empty():
			var cur_w := float(_active_hero_row.get("weight", 0.0))
			var cap_w := float(_active_hero_row.get("capacity", 100.0))
			var net_w := cur_w + float(sum.buy_weight_lb) - float(sum.sell_weight_by_hero.get(to, 0.0))
			var w_str := "%.1f / %s lb" % [round(maxf(0.0, net_w) * 10.0) / 10.0, Gear.number(cap_w)]
			if is_instance_valid(_weight_lbl):
				_weight_lbl.text = "Carry: " + w_str
				_weight_lbl.add_theme_color_override("font_color", Color("#F1B2A0") if net_w > cap_w + 0.001 else Ui.SOFT)
			if not empty and net_w > cap_w + 0.001 and problem == "":
				problem = "%s would exceed carry capacity (%s)." % [str(_active_hero_row.get("name", "Hero")), w_str]

		if is_instance_valid(_party_gold_lbl):
			var delta_str := ""
			if not empty and net > 0: delta_str = "  (−%s gp)" % Metric.write(net)
			elif not empty and net < 0: delta_str = "  (+%s gp)" % Metric.write(-net)
			_party_gold_lbl.text = "Party Purse: %s gp%s" % [Metric.write(party_gp), delta_str]

		if empty:
			_balance_lbl.text = "Net Balance: 0 gp"
			_balance_lbl.add_theme_color_override("font_color", Ui.SOFT)
		elif net > 0:
			_balance_lbl.text = "Pay %s gp" % Metric.write(net)
			_balance_lbl.add_theme_color_override("font_color", Color("#F1B2A0") if problem != "" else Color("#F6DF98"))
		elif net < 0:
			_balance_lbl.text = "Receive %s gp" % Metric.write(-net)
			_balance_lbl.add_theme_color_override("font_color", Color("#F1B2A0") if problem != "" else Color("#76EE9E"))
		else:
			_balance_lbl.text = "Even Barter (0 gp)"
			_balance_lbl.add_theme_color_override("font_color", Color("#76EE9E"))

		_warn_lbl.text = problem
		_warn_lbl.visible = problem != ""
		_clear_btn.disabled = empty
		var can_confirm := not empty and problem == "" and not c.is_empty() and District.open(c) and to != ""
		part.allow(_confirm_btn, can_confirm)

	func _cart_row(title_: String, qty: int, total_gp: int, on_minus: Callable, on_plus: Callable, on_del: Callable) -> HBoxContainer:
		var r := Ui.row(4)
		var l := Ui.label("%s ×%d" % [title_, qty], 14, Ui.TEXT)
		l.size_flags_horizontal = SIZE_EXPAND_FILL
		l.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		r.add_child(l)
		r.add_child(Ui.label("%s gp" % Metric.write(total_gp), 14, Color("#E8C57B"), Ui.strong()))
		for spec: Array in [["−", on_minus], ["+", on_plus], ["×", on_del]]:
			var b := Ui.button(spec[0], "CartBtn", spec[1], "small")
			b.custom_minimum_size = Vector2(24, 24)
			b.add_theme_font_size_override("font_size", 13)
			r.add_child(b)
		return r

	func _refresh_try_on(item: Dictionary) -> void:
		if _active_hero_row.is_empty() or not is_instance_valid(_stand): return
		var iid := str(item.get("item", item.get("id", ""))) if not item.is_empty() else ""
		_last_dress_spec = Gear.preview_stand(_stand, hud.battle.state, str(_active_hero_row.id), iid)
		if is_instance_valid(_stand_caption):
			if iid != "" and not item.is_empty():
				_stand_caption.text = "Trying on: %s" % str(item.get("name", iid))
			else:
				_stand_caption.text = "Equipped: %s" % str(_active_hero_row.get("name", "Hero"))

	func _refresh_inspector(item: Dictionary, side: String) -> void:
		if not is_instance_valid(_tip): return
		if item.is_empty():
			_tip.clear_item("Hover any merchant or carried item for stats, side-by-side comparison, and live 3D Try-On.")
			return
		var btns: Array = []
		var free := not _active_campaign.is_empty() and District.open(_active_campaign)
		var key := ItemGrid.key_of(item)
		if side == "shop":
			var locked := str(item.get("locked_reason", "") if item.get("locked_reason") != null else "") != ""
			var cur := int(buy_cart.get(key, {}).get("qty", 0))
			var stock: Variant = item.get("stock")
			var rem := (int(stock) - cur) if stock != null else (99 - cur)
			btns.append(part.waits(ItemTip.action_button("Stage Buy +1", "TipStageBuy", func() -> void:
				if stage_buy(item, 1): _refresh_cart_ui()
				_refresh_inspector(item, "shop"), true), free and not locked and rem > 0))
			if cur > 0:
				btns.append(part.waits(Ui.button("Unstage −1", "TipUnstageBuy", func() -> void:
					unstage_buy(key, 1)
					_refresh_cart_ui()
					_refresh_inspector(item, "shop"), "small"), free))
		elif side == "hero":
			var ok := bool(item.get("_sellable", false))
			var cur := int(sell_cart.get(key, {}).get("qty", 0))
			var avail := int(item.get("available", 0)) - cur
			btns.append(part.waits(ItemTip.action_button("Stage Sell +1", "TipStageSell", func() -> void:
				if stage_sell(item, 1): _refresh_cart_ui()
				_refresh_inspector(item, "hero"), true), free and ok and avail > 0))
			if ok and avail > 1:
				btns.append(part.waits(Ui.button("Stage All (%d)" % avail, "TipStageSellAll", func() -> void:
					if stage_sell(item, avail): _refresh_cart_ui()
					_refresh_inspector(item, "hero"), "small"), free))
			if cur > 0:
				btns.append(part.waits(Ui.button("Unstage −1", "TipUnstageSell", func() -> void:
					unstage_sell(key, 1)
					_refresh_cart_ui()
					_refresh_inspector(item, "hero"), "small"), free))
		_tip.show_item(item, _active_hero_row, btns)

## The regions around Blackmarsh (RegionalArcsLauncher).  They are offered from the start; the levels only say for whom they are meant.
class Regions extends CampSheet:
	const LATER := "This region cannot be played in this version yet."
	const AWAY := "This expedition is in one of the regions. This version cannot show it yet."
	static func levels(far: Dictionary) -> String: return "%d" % far.party_min_level + ("" if far.party_max_level == far.party_min_level else "–%d" % far.party_max_level)
	func _about(c: Dictionary) -> Array: return [c.get("regional_arcs"), District.open(c)]
	func _build(c: Dictionary) -> void:
		var far: Dictionary = c.regional_arcs
		var all := _begin("Regional arcs", "Party level%s %s" % ["" if far.party_max_level == far.party_min_level else "s", levels(far)])
		all.add_child(Ui.words("These regions are optional and meant for heroes of level 5 and higher. Your party, gold, and XP stay the same wherever you go.", Camp.WIDE, 17, Color("#B0A287")))
		if far.active_arc != "none": all.add_child(Story._first(part.waits(Ui.button("Return to Castle Blackmarsh Hub (0913)", "ReturnHome", func() -> void:
			_sends(Region.home_way())
			close()), District.open(c))))
		var grid := GridContainer.new()
		grid.columns = 3
		for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 14)
		all.add_child(grid)
		var wide := (Camp.WIDE - 28) / 3
		for a: Dictionary in far.available_arcs:
			var p := Camp.panel(Ui.ACCENT if a.active else Color("#4A3D2F"))
			p[0].size_flags_vertical = SIZE_FILL
			var pic := Shot.new(Ui.asset(a.map_url), Vector2(wide - 28, 170))
			pic.accessibility_name = a.title
			p[1].add_child(pic)
			var line := Ui.row(6)
			line.add_child(Ui.chip("Levels %d–%d" % [a.level_band[0], a.level_band[1]], ["#A8803A", "#33240F", "#F0D49A"], 14))
			if a.active: line.add_child(Ui.chip("Active", Camp.COSTS.free, 14))
			p[1].add_child(line)
			p[1].add_child(Ui.words(a.title, wide - 28, 18, Color("#F4E6C6")))
			var t := Ui.words(a.subtitle, wide - 28, 15, Color("#B0A287"))
			t.size_flags_vertical = SIZE_EXPAND_FILL
			t.vertical_alignment = VERTICAL_ALIGNMENT_TOP
			p[1].add_child(t)
			var may: bool = a.get("launch_intent") is Dictionary and Region.can_go(a.launch_intent)
			var b := Ui.button("Continue this arc" if a.active else "Resume this arc" if a.started else "Enter optional arc", "Enter_" + a.id, func() -> void:
				close()
				hud.district.enters(far, Region.intent(a.launch_intent)), "small")
			b.set_meta("group", "regions")
			p[1].add_child(part.waits(b, may and District.open(c)))
			if not may: p[1].add_child(Ui.words(LATER, wide - 28, 15, Menus.AMBER))
			grid.add_child(p[0])

## A picture that fills its frame.
class Shot extends Control:
	var picture: Texture2D
	func _init(p: Texture2D, size_: Vector2) -> void:
		picture = p
		custom_minimum_size = size_
		mouse_filter = MOUSE_FILTER_IGNORE
	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		if picture:
			var whole := picture.get_size()
			var k := minf(whole.x / size.x, whole.y / size.y)
			draw_texture_rect_region(picture, r, Rect2((whole - size * k) / 2, size * k))
		else: draw_rect(r, Color("#120E0B"))
		draw_rect(r, Color("#5A4A38"), false, 1)

## One of the heroes: what the cards on the left side of the browser version say.
class Who extends CampSheet:
	var id := ""
	func show_hero(id_: String) -> void:
		id = id_
		if visible: _again()
		else: open()
	func _about(c: Dictionary) -> Array: return [c.party, c.advancement, id, District.open(c)]
	func _build(c: Dictionary) -> void:
		var now: Dictionary = c.party[0]
		for p: Dictionary in c.party: if p.unit.id == id: now = p
		var all := _begin(now.record.name, "%s · Level %d" % [HeroDraft.words(now.record.class_id), now.record.get("class_level", 1)], 640)
		all.add_child(Camp.heroes(part, c.party.map(func(p: Dictionary) -> Dictionary: return {id = p.unit.id, name = p.record.name}), now.unit.id, 640, "Hero", true, show_hero))
		var row := Ui.row(18)
		all.add_child(row)
		var pic := Ui.portrait_picture(now.unit)
		if pic: row.add_child(Story.Face.new(pic, Vector2(132, 176)))
		var v := Ui.column(6)
		row.add_child(v)
		v.add_child(Ui.label("%d/%d HP · %d XP" % [now.unit.hp, now.unit.hp_max, now.record.get("xp", 0)], 19, Ui.TEXT, Ui.strong()))
		if now.unit.get("hp_max_reduction"): v.add_child(Vitals.loss(now.unit.hp_max_reduction))
		if Clicks.list(now.unit, "conditions"): v.add_child(Ui.words(", ".join(now.unit.conditions.map(HeroDraft.words)), 470, 17, Color("#E9A46A")))
		if Clicks.list(now.unit, "effects"): v.add_child(Vitals.effects(now.unit.effects, 470))
		for r: Dictionary in now.resources:
			if r.label in ["HP", "XP"]: continue      # said above
			var line := Ui.row(8)
			line.add_child(Ui.label(r.label + ":", 17, Ui.SOFT))
			line.add_child(Ui.words(str(r.value), 300, 17, Ui.TEXT))
			v.add_child(line)
		var ready_: bool = c.advancement.any(func(a: Dictionary) -> bool: return a.unit_id == now.unit.id and a.ready)
		v.add_child(Story._first(part.waits(Ui.button("Level up / choices" if ready_ else "Progression", "Progress", func() -> void:
			close()
			hud.level.begin(now.unit.id), "gold" if ready_ else "small"), District.open(c))))

## One more question before it happens.
class Sure extends CampSheet:
	var text := ""
	var detail := ""
	var then: Callable
	func ask(text_: String, detail_: String, then_: Callable) -> void:
		text = text_
		detail = detail_
		then = then_
		open()
		hud.go_to("SureYes")
	func _about(_c: Dictionary) -> Array: return [text, detail]
	func _build(_c: Dictionary) -> void:
		var v := Ui.column(16)
		part.add_child(v)
		v.add_child(Ui.words(text, 520, 20, Ui.TEXT))
		if detail: v.add_child(Ui.words(detail, 520, 17, Color("#E8C57B")))
		var line := Ui.row(10)
		line.add_child(part.waits(Ui.button("Confirm", "SureYes", func() -> void:
			close()
			then.call(), "gold")))
		line.add_child(part.waits(Ui.button("Cancel", "SureNo", close)))
		v.add_child(line)
