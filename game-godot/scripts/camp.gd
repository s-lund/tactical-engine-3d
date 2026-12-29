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
	var buyer := ""
	func _about(c: Dictionary) -> Array: return [c.view.get("shop"), c.view.currency_gp, c.eligible_heroes, _buyer(c), District.open(c)]
	func _buyer(c: Dictionary) -> String:
		for h: Dictionary in c.eligible_heroes: if h.id == buyer: return buyer
		return c.eligible_heroes[0].id if c.eligible_heroes else ""
	func _build(c: Dictionary) -> void:
		var all := _begin("Trade")
		var shop: Variant = c.view.get("shop")
		if not shop is Dictionary:
			all.add_child(Ui.words("There is no one to trade with here.", Camp.WIDE, 18, Ui.SOFT))
			return
		var both := _two(all)
		for v: VBoxContainer in both: v.add_theme_constant_override("separation", 6)
		var free := District.open(c)
		var to := _buyer(c)
		both[0].add_child(Camp.title("Buy · %s gp" % Gear.number(c.view.currency_gp)))
		both[0].add_child(Ui.label("Receiving hero", 16, Ui.SOFT))
		both[0].add_child(Camp.heroes(part, c.eligible_heroes, to, Camp.HALF, "Buyer", free, func(id: String) -> void:
			buyer = id
			_again()))
		for o: Dictionary in shop.offers: both[0].add_child(Camp.line(part, "Buy_" + o.id, "%s%s — %s gp" % [o.name, District.quality(o.get("quality")), Gear.number(o.price_gp)], free and to != "" and c.view.currency_gp >= o.price_gp, _sends.bind({type = "buy", shop = shop.id, offer = o.id, hero = to}), Camp.HALF, "buy"))
		both[1].add_child(Camp.title("Sell carried gear"))
		if shop.sales.is_empty(): both[1].add_child(Ui.words("Nothing your party carries is wanted here. Equipped, magic and quest items cannot be sold.", Camp.HALF, 17, Ui.SOFT))
		for x: Dictionary in shop.sales: both[1].add_child(Camp.line(part, "Sell_%s_%s_%s" % [x.hero, x.item, x.get("quality")], "%s%s from %s (%d spare) — %s gp" % [x.name, District.quality(x.get("quality")), District.called(c, x.hero, x.hero), x.available, Gear.number(x.price_gp)], free, _sends.bind({type = "sell", shop = shop.id, hero = x.hero, item = x.item, quality = x.get("quality")}), Camp.HALF, "sell"))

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
