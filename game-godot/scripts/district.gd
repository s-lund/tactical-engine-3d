class_name District extends Story
## The places of the Blackmarsh campaign (CampaignHUD.tsx, DistrictScene.tsx): in a column on the right who the party is, what can be done here and the maps; below the picture the place itself and what has just happened.
## The sheets that open from here are in camp.gd.  Everything chosen here is sent as an intent of the campaign.
## While the party is in one of the regions, that region stands here instead of the place (region.gd): its picture, its choices and its ledger.
const BLOCKS := ["Prepare", "Notice", "Back", "Remarks", "Warns", "Deeds", "Lost", "Check", "Page", "Away", "Acting", "Choices", "Boxes", "Temple", "Trade", "Hooks", "Ways"]
## Beside the warnings of two fights in which a hero can lose maximum hit points (lifeDrainGuidance; NOTICE and docs/writing/blackmarsh-life-drain-guidance.md).
const DRAINS := {"bmu2.warning.attack_ring" = "A hero dies if their maximum HP reaches 0. Keep the specters out of reach or use Turn Undead to interrupt them.",
	"bmu2.warning.attack_castellan" = "Thale’s Life Drain requires a Constitution save. Stay out of his melee reach to avoid it. A hero dies if their maximum HP reaches 0."}
const SMALL_WORDS := ["of", "and", "the"]
var maps: Part      ## always in sight below the choices
var here: Part
var ledger: Part      ## of a region, in the place of the maps
var region: Region      ## where the party is, or null in the districts
var _pages: ScrollContainer      ## what is read in the ledger
var hero := ""      ## who acts where one hero has to
var _turned_to := ""      ## the map that is shown
var _at := ""
var _greeted := ""
var _arrival_seen := ""
var arrival_sheet: Sheet

func _init(hud_: Hud) -> void:
	super(hud_, "District", BLOCKS)
	maps = Part.new(hud, "DistrictMap", "Illustrated site map")
	maps.add_theme_constant_override("margin_left", 4)
	maps.add_theme_constant_override("margin_right", 24)
	add_child(maps)
	ledger = Part.new(hud, "RegionLedger", "Ledger of the region")
	ledger.holds = true
	ledger.add_theme_constant_override("margin_left", 4)
	ledger.add_theme_constant_override("margin_right", 24)
	add_child(ledger)
	_all.minimum_size_changed.connect(_fit)
	prompt.resized.connect(_fit)
	here = Part.new(hud, "DistrictHere", "Scene description")
	news = Part.new(hud, "DistrictNews", "Just now")
	for p: Part in [here, news]:
		p.size_flags_vertical = SIZE_SHRINK_END
		below.add_child(p)

func show_state(s: Dictionary) -> void:
	var c: Dictionary = s.get("campaign", {})
	visible = not c.is_empty() and s.mode == "explore"
	below.visible = visible
	if not visible: return
	custom_minimum_size.x = wide + 18
	var v: Dictionary = c.view
	var at_region := Region.active(c)
	if at_region != (region.id if region else ""): region = Region.make(at_region) if at_region else null
	var place: String = region.id + " " + Region.of(c).location_id if region else v.location      # a region can have places of the castle
	if place != _at:
		_at = place
		_turned_to = ""
		scroll.scroll_vertical = 0
	var free := open(c)
	var busy_ := [free]
	prompt.build([c.party_name, v.currency_gp, _day(v), _where(c), _panels(c)], _head.bind(c))
	var waits := Level.Prepare.waits(s)
	blocks.Prepare.build([waits.name] if waits and hud.prepare.put_off and not hud.level.visible else null, func() -> void: blocks.Prepare.add_child(Ui.button("Choose spells — " + waits.name, "ChooseSpells", hud.prepare.again, "gold")))
	blocks.Notice.build([c.notice] if c.get("notice") else null, func() -> void: _box(blocks.Notice).add_child(Ui.words(c.notice, _inside(), 16, Ui.SOFT)))
	var remarks := Clicks.list(c, "road_remarks")
	blocks.Remarks.build([remarks] if remarks else null, _remarks.bind(remarks))
	_show_region(c, free)
	if region:
		return
	_show_arrival(c)
	blocks.Lost.build([c.can_recover] if v.mode == "defeated" else null, _lost.bind(c))
	blocks.Check.build([v.pending_check] if v.get("pending_check") is Dictionary else null, _check.bind(c, v.get("pending_check")))
	blocks.Page.build([v.document, free] if v.get("document") is Dictionary else null, _document.bind(v.get("document"), free))
	var shop: Variant = v.get("shop")
	var opens := Link.loads(s)
	blocks.Away.build([free, v.get("document") != null, shop != null, opens] if Link.may_walk(c) else null, func() -> void:
		if opens:
			var line := Ui.row(10)
			line.add_child(Ui.button("Back to scene", "RoomBack", func() -> void: hud.room.emit(null, null, false)))
			var l := Ui.label("Loading destinations…", 17, Color("#D9CDB1"))
			l.accessibility_live = AccessibilityServer.LIVE_POLITE
			line.add_child(l)
			blocks.Away.add_child(line)
			return
		var b := Ui.button("Room map", "RoomMap", func() -> void: hud.room.emit(acting(c), null, false))
		blocks.Away.add_child(blocks.Away.waits(b, free and not v.get("document") and not shop)))
	var temple := Clicks.list(c, "services").filter(func(x: Dictionary) -> bool: return x.get("category") == "temple_supply")
	var needs: bool = v.actions.any(func(a: Dictionary) -> bool: return a.get("hero_required", false)) or v.containers or temple
	blocks.Acting.build([c.eligible_heroes, acting(c), free] if needs else null, _acting.bind(c, free))
	blocks.Choices.build([v.speakers, v.actions, c.scene.portrait_names, c.scene.get("speaker_names", {}), acting(c), Link.may_walk(c)] + busy_ if v.speakers or v.actions else null, _offers.bind(c, free))
	blocks.Boxes.build([v.containers, acting(c)] + busy_ if v.containers else null, _containers.bind(c, free))
	if acting(c): temple = temple.filter(func(x: Dictionary) -> bool: return x.intent.get("hero") == acting(c))
	blocks.Temple.build([temple] + busy_ if temple else null, _temple.bind(temple, free))
	var can_trade := has_trade(c)
	var trade_label := _trade_button_label(c)
	blocks.Trade.build([free, trade_label] if can_trade else null, func() -> void: blocks.Trade.add_child(blocks.Trade.waits(Ui.button(trade_label, "OpenTrade", func() -> void: hud.camp.trade.open(), "gold"), free)))
	var far: Variant = c.get("regional_arcs")
	var hooks: Array = Clicks.list(far, "hub_hooks") if far is Dictionary and far.active_arc == "none" else []
	blocks.Hooks.build([hooks, _open.has("Hooks"), far.party_min_level, far.party_max_level] + busy_ if hooks else [far.active_arc] + busy_ if far is Dictionary and far.active_arc != "none" else null, _hooks.bind(far, hooks, free))
	blocks.Ways.build([v.exits] + busy_ if v.exits else null, _ways.bind(v.exits, free))
	var now := site(s)
	maps.build([now, c.maps.map(func(m: Dictionary) -> Array: return [m.id, m.title]), free, hud.root.size.y] if now else null, _maps.bind(c, now, free))
	here.build([v.name, v.description, v.paragraphs, v.messages.is_empty(), hud.root.size], _place.bind(v))
	news.build([v.messages, hud.root.size] if v.messages else null, _just_now.bind(v.messages))
	_show_portraits(c, remarks)

## A region has its own places, people and maps; what belongs to the castle is not offered there.
func _show_region(c: Dictionary, free: bool) -> void:
	if not region:
		for p: Part in [blocks.Back, blocks.Warns, blocks.Deeds, ledger]: p.build(null, Callable())
		return
	for k: String in ["Lost", "Check", "Page", "Away", "Acting", "Choices", "Boxes", "Temple", "Hooks", "Ways"]: blocks[k].build(null, Callable())
	maps.build(null, Callable())
	var r := Region.of(c)
	var groups := region.groups(r).filter(func(g: Array) -> bool: return not g[1].is_empty())
	blocks.Back.build([region.next_part(r), free], _back.bind(region.next_part(r), free))
	var warns := region.warns(r)
	blocks.Warns.build(warns if warns else null, func() -> void:
		var w := _box(blocks.Warns, Color("#6E4A8C"), Color("#1E1428", .97))
		w.add_child(Ui.words(warns[0], _inside(), 18, Color("#D9C2F0")))
		w.add_child(Ui.words(warns[1], _inside(), 16)))
	blocks.Deeds.build([groups, free] if groups else null, _deeds.bind(groups, free))
	var reg_merchant := Region.trade_offer(c)
	blocks.Trade.build([reg_merchant.get("id", ""), reg_merchant.get("merchant_name", reg_merchant.get("name", "")), free] if not reg_merchant.is_empty() else null, func() -> void:
		var btn := Region.outfitter_button(blocks.Trade, c, free, func() -> void: hud.camp.trade.open(), wide)
		if btn: blocks.Trade.add_child(btn))
	ledger.build([region.id, region.tab, r, hud.root.size.y], func() -> void:
		_pages = region.ledger(ledger, r, _box(ledger, Ui.BORDER, Color("#171510", .98)), _inside(), func(to: String) -> void:
			region.tab = to
			hud.keep_focus(show_state.bind(battle.state)))
		_fit())
	_fit.call_deferred()
	var told := region.news(r)
	here.build([r.location_name, r.description, region.quests(r), region.cautions(r), region.ending(r), told.is_empty(), hud.root.size], _region_place.bind(r, told.is_empty()))
	news.build([told, hud.root.size] if told else null, _just_now.bind(told.map(func(t: String) -> Dictionary: return {text = t})))
	hud.place.guests(r.portraits.map(func(p: Dictionary) -> Dictionary: return {name = p.name, picture = Ui.asset(p.url)}), below, region.tags(r))

## The ledger takes what the choices leave free, but never so much or so little that one of both cannot be used.
func _fit() -> void:
	if not region or not is_instance_valid(_pages): return
	var high := hud.root.size.y
	_pages.custom_minimum_size.y = clampf(high - prompt.get_combined_minimum_size().y - _all.get_combined_minimum_size().y - 130, high * .25, high * .46)

## Nothing has to be answered before something else can be chosen.
static func open(c: Dictionary) -> bool: return c.view.get("pending_check") == null and c.view.mode == "explore"

func forget() -> void:
	super()
	hero = ""
	_turned_to = ""
	_at = ""
	_greeted = ""
	_arrival_seen = ""
	if arrival_sheet and arrival_sheet.visible: arrival_sheet.close()
	region = null

func home() -> Control:
	for p: Part in [blocks.Deeds, blocks.Lost, blocks.Check, blocks.Page, blocks.Choices, blocks.Boxes, blocks.Ways, prompt]:
		var all: Array[Control] = []
		Hud._gather(p, all)
		if all: return all[0]
	return hud.map

## Whoever is waiting for the party speaks first, once for each arrival.
func greet() -> void:
	var s := battle.state
	if not visible or battle.acting: return
	var c: Dictionary = s.campaign
	var who: Variant = c.scene.get("arrival_actor")
	if not who:
		_greeted = ""
		return
	if not open(c): return
	var key := "%s:%d:%s" % [c.id, c.view.revision, who]
	if key == _greeted: return
	_greeted = key
	sends({type = "talk", actor = who})

func sends(intent: Dictionary) -> void: hud.act.emit({type = "intent", intent = intent})

## The hero who acts: the one the player has chosen, or else the first who can.
func acting(c: Dictionary) -> String:
	for h: Dictionary in c.eligible_heroes: if h.id == hero: return hero
	return c.eligible_heroes[0].id if c.eligible_heroes else ""

static func called(c: Dictionary, id: Variant, otherwise := "Party") -> String:
	for p: Dictionary in c.party: if p.unit.id == id: return p.record.name
	return otherwise

static func plain(id: String) -> String: return id.replace("_", " ")
## "potion_of_healing" is a Potion of Healing.
static func item(id: String) -> String:
	var all := id.split("_")
	for i in all.size(): if i == 0 or not all[i] in SMALL_WORDS: all[i] = all[i].left(1).to_upper() + all[i].substr(1)
	return " ".join(all)
static func quality(of: Variant) -> String: return " · Dax quality" if of == "dax" else ""

static func _day(v: Dictionary) -> int: return int(v.elapsed_rounds) / 14400 + 1

static func _where(c: Dictionary) -> String:
	var r := ""
	for m: Dictionary in c.maps: if m.nodes.any(func(n: Dictionary) -> bool: return n.current): r = m.title
	return r

## The map that is shown: the one the player has turned to, or else the last with the party on it.
func site(s: Dictionary) -> Dictionary:
	var c: Dictionary = s.get("campaign", {})
	if c.is_empty() or s.get("mode") != "explore" or Region.active(c): return {}
	var now := {}
	for m: Dictionary in c.maps:
		if _turned_to and m.id == _turned_to: return m
		if m.nodes.any(func(n: Dictionary) -> bool: return n.current): now = m
	return now if now else c.maps[0] if c.maps else {}

func travel(route: String) -> void:
	for e: Dictionary in battle.state.campaign.view.exits:
		if e.id != route or not e.get("confirmation") is Dictionary: continue
		hud.camp.sure.ask(e.confirmation.text, "", sends.bind({type = "travel", route = route, confirmed = true}))
		return
	sends({type = "travel", route = route})

func does(a: Dictionary) -> void:
	var c: Dictionary = battle.state.campaign
	if a.get("room_map", false):
		hud.room.emit(acting(c), a.id, false)
		return
	var intent := {type = "execute", action = a.id}
	if a.get("hero_required", false): intent.hero = acting(c)
	if not a.get("confirmation") is Dictionary:
		sends(intent)
		return
	intent.confirmed = true
	hud.camp.sure.ask(a.confirmation.text, DRAINS.get(a.confirmation.id, ""), sends.bind(intent))

## True whenever a hub merchant, regional outfitter, or room shop is accessible here.
static func has_trade(c: Dictionary) -> bool:
	if c.get("merchant") is Dictionary and not (c.merchant as Dictionary).is_empty(): return true
	if not Clicks.list(c, "available_merchants").is_empty(): return true
	var v: Variant = c.get("view")
	return v is Dictionary and v.get("shop") is Dictionary

static func _trade_button_label(c: Dictionary) -> String:
	var avail := Clicks.list(c, "available_merchants")
	if avail.size() > 1: return "Trade — Hub Merchants (%d)" % avail.size()
	var m: Variant = c.get("merchant")
	if m is Dictionary and str(m.get("merchant_name", "")) != "":
		return "Trade — " + str(m.merchant_name)
	if not avail.is_empty() and avail[0] is Dictionary and str(avail[0].get("name", "")) != "":
		return "Trade — " + str(avail[0].name)
	return "Trade — buy and sell"

# ---------------------------------------------------------------- the pieces
static func _panels(c: Dictionary) -> Array:
	var r := ["Commissions", "Supplies & rest"]
	if Camp.Spells.rows(c): r.append("Utility spells")
	if has_trade(c): r.append("Trade")
	r.append("Equipment & carried items")
	if c.get("regional_arcs") is Dictionary and Clicks.list(c.regional_arcs, "available_arcs"): r.append("Regional arcs")
	return r

func _head(c: Dictionary) -> void:
	var v := _box(prompt)
	v.add_child(_small("Blackmarsh" + (" · " + _where(c) if _where(c) else ""), Color("#E8C57B")))
	var t := Ui.words(c.party_name if c.get("party_name") else "Expedition", _inside(), 23, Ui.ACCENT)
	t.add_theme_font_override("font", Ui.display())
	v.add_child(t)
	v.add_child(Ui.words("Day %d · %s gp · Progress autosaves" % [_day(c.view), Gear.number(c.view.currency_gp)], _inside(), 16, Color("#C5B291")))
	var line := Ui.row(6, true)
	line.custom_minimum_size.x = _inside()
	line.accessibility_name = "Expedition management"
	for title: String in _panels(c): line.add_child(Ui.button(title, "Open_" + title, hud.camp.show_panel.bind(title), "small"))
	line.add_child(Ui.button("Menu", "StoryMenu", func() -> void: if not battle.acting or battle.stuck: hud.menu.emit(), "small"))
	v.add_child(line)

func _lost(c: Dictionary) -> void:
	var v := _box(blocks.Lost, Color("#7E3424"), Color("#281210", .97))
	v.add_child(Ui.label("Expedition defeated", 21, Color("#F1B2A0"), Ui.display()))
	v.add_child(Ui.words("Restore the checkpoint from before the encounter. Combat progress will be discarded." if c.can_recover else "There is no precombat checkpoint for this defeat.", _inside(), 17))
	if c.can_recover: v.add_child(blocks.Lost.waits(Ui.button("Restore precombat checkpoint", "Recover", sends.bind({type = "recover"}), "rust")))

func _check(c: Dictionary, q: Dictionary) -> void:
	var v := _box(blocks.Check, Color("#8D6B33"), Color("#21180D", .98))
	v.add_child(Ui.words("%s · %s" % [called(c, q.get("hero")), HeroDraft.words(q.kind)], _inside(), 19, Color("#E8C57B")))
	v.add_child(Ui.words(("Check total %d" % q.total if q.get("total") != null else "An optional resource is available") + (" · DC %d" % q.dc if q.get("dc") != null else ""), _inside()))
	var line := Ui.row(8)
	for o: String in q.options: line.add_child(blocks.Check.waits(Ui.button("Use resource" if o == "use" else "Skip", "Check_" + o, sends.bind({type = "decide_check", decision = q.id, option = o}), "gold" if o == "use" else "")))
	line.add_child(blocks.Check.waits(Ui.button("Cancel check", "CheckCancel", sends.bind({type = "cancel"}))))
	v.add_child(line)

func _document(d: Dictionary, free: bool) -> void:
	var v := _box(blocks.Page, Color("#8D6B33"), Color("#241A0F", .98))
	v.add_theme_constant_override("separation", 10)
	var t := Ui.words(d.text, _inside(), 18, Color("#F0E4CA"))
	t.name = "Document"
	t.accessibility_live = AccessibilityServer.LIVE_POLITE
	v.add_child(t)
	v.add_child(_first(blocks.Page.waits(Ui.button("Close document", "CloseDocument", sends.bind({type = "close_document"})), free)))

func _acting(c: Dictionary, free: bool) -> void:
	var v := Ui.column(4)
	blocks.Acting.add_child(v)
	v.add_child(Ui.label("Acting hero", 16, Ui.SOFT))
	v.add_child(Camp.heroes(blocks.Acting, c.eligible_heroes, acting(c), wide, "Acting", free, func(id: String) -> void:
		hero = id
		hud.keep_focus(show_state.bind(battle.state))))

## A choice in this column.
func _one(p: Part, name_: String, text: String, may: bool, press: Callable, group := "", reason: Variant = null, picture: Texture2D = null) -> Entry: return Camp.line(p, name_, text, may, press, wide, group, reason, picture)

func _offers(c: Dictionary, free: bool) -> void:
	var v := Ui.column(6)
	choices.add_child(v)
	for who: String in c.view.speakers: v.add_child(_one(choices, "Talk_" + who, "Talk to " + c.scene.get("speaker_names", {}).get(who, c.scene.portrait_names.get(who, plain(who))), free, sends.bind({type = "talk", actor = who}), "choices"))
	for a: Dictionary in c.view.actions: v.add_child(_one(choices, "Do_" + a.id, offer(a), free and (not a.get("hero_required", false) or acting(c) != "") and (not a.get("room_map", false) or Link.may_walk(c)), does.bind(a), "choices"))

## "…" at the end says that a question follows; if none does, it goes.
static func offer(a: Dictionary) -> String: return a.label.text if a.get("confirmation") is Dictionary else (a.label.text as String).strip_edges(false).trim_suffix("…").strip_edges(false)

func _containers(c: Dictionary, free: bool) -> void:
	var all := Ui.column(8)
	blocks.Boxes.add_child(all)
	for b: Dictionary in c.view.containers:
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", Ui.box(Color(Ui.PANEL, .95), Color("#8D6B33"), 13))
		var v := Ui.column(5)
		p.add_child(v)
		v.add_child(Ui.words(b.name.text, _inside(), 18, Color("#E8C57B")))
		v.add_child(Ui.words(", ".join((["%s gp" % Gear.number(b.gp)] if b.get("gp") else []) + b.items.map(item)), _inside()))
		v.add_child(_first(blocks.Boxes.waits(Ui.button("Take the contents — " + called(c, acting(c)), "Take_" + b.id, sends.bind({type = "collect_container", container = b.id, hero = acting(c)}), "small"), free and acting(c) != "")))
		all.add_child(p)

func _temple(rows: Array, free: bool) -> void:
	var v := Ui.column(6)
	blocks.Temple.add_child(v)
	v.add_child(_small("Temple supplies", Color("#E8C57B")))
	for x: Dictionary in rows: v.add_child(_one(blocks.Temple, "Serve_" + x.id, x.label, free and x.enabled, hud.camp.serve.bind(x), "temple", x.get("reason"), Ui.picture("icons", x.get("icon"))))

func _hooks(far: Dictionary, hooks: Array, free: bool) -> void:
	if hooks.is_empty():      # the party is in a region already
		var v := _box(blocks.Hooks, Color("#8D6B33"))
		v.add_child(Ui.words(Camp.Regions.AWAY, _inside()))
		v.add_child(_first(blocks.Hooks.waits(Ui.button("Return to Castle Blackmarsh Hub (0913)", "Return", sends.bind(Region.home_way()), "small"), free)))
		return
	var fold := Ui.fold("L5+ Regional Arcs · Party L%s" % Camp.Regions.levels(far), "FoldHooks", _open.has("Hooks"), _unfold.bind("Hooks"))
	var v := Ui.column(6)
	blocks.Hooks.add_child(v)
	v.add_child(fold)
	if not _open.has("Hooks"): return
	for h: Dictionary in hooks:
		var may: bool = Region.can_go(h)
		var e := _one(blocks.Hooks, "Hook_" + h.id, h.label, free and h.enabled and may, enters.bind(far, Region.intent(h)), "hooks")
		if h.get("detail"): e.say(h.detail, 15)
		if not may: e.say(Camp.Regions.LATER, 15, Menus.AMBER)
		elif h.get("reason"): e.say(h.reason, 15, Color("#D8A689"))
		v.add_child(e)

## Into a region.  Whoever would leave its first part for good is asked first.
func enters(far: Dictionary, way: Dictionary) -> void:
	if Region.ends_part(far, way): hud.camp.sure.ask(Region.ONWARD, "", sends.bind(way))
	else: sends(way)

func _back(next: String, free: bool) -> void:
	var line := Ui.row(8)
	var b := Ui.button("← Castle Blackmarsh", "Return", sends.bind(Region.home_way()), "small")
	line.add_child(blocks.Back.waits(b, free))
	if next:
		var on := Ui.button("Go on to part 2 →", "NextPart", func() -> void:
			var way := {type = "regional_arc", arc = "hub", method = next, params = {}}
			if region.id in Region.ONE_WAY: hud.camp.sure.ask(Region.ONWARD, "", sends.bind(way))
			else: sends(way), "small")
		line.add_child(blocks.Back.waits(on, free))
	for x: Button in line.get_children(): x.add_theme_font_size_override("font_size", 17)
	blocks.Back.add_child(line)

func _deeds(groups: Array, free: bool) -> void:
	var v := Ui.column(6)
	blocks.Deeds.add_child(v)
	for g: Array in groups:
		v.add_child(_small(g[0], Color("#E8C57B")))
		for a: Dictionary in g[1]: v.add_child(Region.choice(blocks.Deeds, a, free, sends.bind(Region.intent(a)), wide, g[0]))

func _region_place(r: Dictionary, alone: bool) -> void:
	var title := Ui.words(r.location_name, 0, 30, Ui.ACCENT)
	title.add_theme_font_override("font", Ui.display())
	var lines: Array[Control] = [title]
	var qs := region.quests(r)
	if qs:
		var line := Ui.row(6, true)
		for q: String in qs: line.add_child(Ui.chip(q, ["#4A3D2F", "#1B1712", "#D2C5AC"], 14))
		lines.append(line)
	lines.append(Ui.words(r.description, 0, 19, Color("#E2D6BC")))
	var warn := region.cautions(r)
	if warn:
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", Ui.box(Color("#31190B", .95), Color("#C2622E"), 10))
		var v := Ui.column(4)
		if warn[0]: v.add_child(_small(warn[0], Color("#FDBA74")))
		for line_text: String in warn[1]: v.add_child(Ui.words("• " + line_text, 0, 16, Color("#FFEDD5")))
		p.add_child(v)
		lines.append(p)
	var end := region.ending(r)
	if end:
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", Ui.box(Color("#2D210E", .95), Color("#B98A34"), 10))
		var v := Ui.column(4)
		if end[0]: v.add_child(_small(end[0], Color("#E8C57B")))
		v.add_child(Ui.words(end[1], 0, 17, Color("#F6E7C3")))
		p.add_child(v)
		lines.append(p)
	_told_in(here, "HereList", lines, alone)

func _ways(exits: Array, free: bool) -> void:
	var v := Ui.column(6)
	blocks.Ways.add_child(v)
	v.add_child(_small("Travel", Color("#E8C57B")))
	for e: Dictionary in exits: v.add_child(_one(blocks.Ways, "Go_" + e.id, e.label.text + (" …" if e.get("confirmation") is Dictionary else ""), free and not e.get("blocked_reason"), travel.bind(e.id), "ways", e.get("blocked_reason")))

func _maps(c: Dictionary, now: Dictionary, free: bool) -> void:
	var v := _box(maps, Ui.BORDER, Color("#171510", .98))
	var line := Ui.row(6)
	var tabs := Ui.row(6, true)
	tabs.size_flags_horizontal = SIZE_EXPAND_FILL
	for m: Dictionary in c.maps:
		var b := Ui.choice(m.title, "Map_" + m.id, m.id == now.id, func() -> void:
			_turned_to = m.id
			hud.keep_focus(show_state.bind(battle.state)))
		b.set_meta("group", "maps")
		b.add_theme_font_size_override("font_size", 15)
		tabs.add_child(b)
	line.add_child(tabs)
	var b := Ui.button("Expand", "ExpandMap", func() -> void: hud.large_map.open(), "small", "Expand site map")
	b.size_flags_vertical = SIZE_SHRINK_BEGIN
	line.add_child(b)
	v.add_child(line)
	v.add_child(Ui.label(now.perspective, 15, Color("#A89B83")))
	var map := SiteMap.new(now, _inside(), travel, false, hud.root.size.y * .235)
	v.add_child(_site(maps, map, free))

func _remarks(remarks: Array) -> void:
	var all := Ui.column(8)
	blocks.Remarks.add_child(all)
	for r: Dictionary in remarks:
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", Ui.box(Color("#1E1810", .97), Color("#B98A34"), 13))
		var box := Ui.column(5)
		p.add_child(box)
		var head := Ui.words(str(r.get("title", "From the road")).to_upper(), _inside(), 14, Color("#E8C57B"))
		head.add_theme_font_override("font", Ui.strong())
		box.add_child(head)
		var line := Ui.row(10)
		var pic := Ui.asset(r.get("portrait_url"))
		if pic == null and r.get("portrait_key"): pic = Ui.picture("portraits", r.portrait_key)
		if pic:
			var face := Story.Face.new(pic, Vector2(54, 72))
			face.size_flags_vertical = SIZE_SHRINK_BEGIN
			line.add_child(face)
		var text_w := _inside() - (64 if pic else 0)
		line.add_child(Ui.words(r.text, text_w, 17, Color("#F2E4C8")))
		box.add_child(line)
		all.add_child(p)

func _show_portraits(c: Dictionary, remarks: Array) -> void:
	var rows: Array = c.scene.portraits.keys().map(func(id: String) -> Dictionary: return {name = c.scene.portrait_names.get(id, District.plain(id)), picture = Ui.asset(c.scene.portraits[id])})
	var seen_names := {}
	for row: Dictionary in rows: seen_names[row.name] = true
	if c.view.location == "loc.bm.harbor":
		for r: Dictionary in remarks:
			if r.get("speaker_name") and not seen_names.has(r.speaker_name):
				var pic := Ui.asset(r.get("portrait_url"))
				if pic == null and r.get("portrait_key"): pic = Ui.picture("portraits", r.portrait_key)
				if pic:
					seen_names[r.speaker_name] = true
					rows.append({name = r.speaker_name, picture = pic})
	hud.place.guests(rows, below)

func _show_arrival(c: Dictionary) -> void:
	var arr: Variant = c.get("road_arrival")
	if not arr is Dictionary or _arrival_seen == c.id: return
	_arrival_seen = c.id
	if arrival_sheet == null:
		arrival_sheet = Sheet.new(hud, "BargeArrival", "Arrival at Castle Blackmarsh")
		hud.root.add_child(arrival_sheet)
	arrival_sheet.part.build([c.id, arr.title, arr.text, arr.art_url], func() -> void:
		var v := Ui.column(14)
		arrival_sheet.part.add_child(v)
		arrival_sheet.head(v, arr.title, "")
		var pic := Ui.asset(arr.art_url)
		if pic:
			var frame := PanelContainer.new()
			frame.add_theme_stylebox_override("panel", Ui.box(Color("#0E0D0C"), Ui.STRONG, 4))
			var tex := TextureRect.new()
			tex.texture = pic
			tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			tex.custom_minimum_size = Vector2(780, 520)
			frame.add_child(tex)
			v.add_child(frame)
		v.add_child(Ui.words(arr.text, 780, 19, Color("#EDE5D2")))
		var row := Ui.row(12)
		var gap := Control.new()
		gap.size_flags_horizontal = SIZE_EXPAND_FILL
		row.add_child(gap)
		var btn := Ui.button("Step onto the quay", "DismissArrival", func() -> void:
			arrival_sheet.close()
			hud.prepare.offer(battle.state), "gold")
		row.add_child(btn)
		v.add_child(row))
	arrival_sheet.open()

func _place(v: Dictionary) -> void:
	var t := Ui.label(v.name.text, 30, Ui.ACCENT, Ui.display())
	var lines: Array[Control] = [t, Ui.words(v.description.text, 0, 19, Color("#E2D6BC"))]
	for p: Dictionary in v.paragraphs: lines.append(Ui.words(p.text, 0, 18, Color("#CDBFA3")))
	_told_in(here, "HereList", lines, v.messages.is_empty())

func _just_now(all: Array) -> void:
	var lines: Array[Control] = [_small("Just now", Color("#E8C57B"))]
	for m: Dictionary in all: lines.append(Ui.words(m.text, 0, 19, Color("#F0E4CA")))
	_told_in(news, "NewsList", lines, false)

## A box below the picture.  It rolls when it would cover too much of it.
func _told_in(p: Part, name_: String, lines: Array[Control], alone: bool) -> void:
	var room := hud.place.size.x - Place.LEFT - hud.place.right - 2 * Place.EDGE - 40
	var long := minf(TOLD, room if alone else room / 2 - 25)
	var v := _box(p, Color("#A88B58") if p == news else Ui.BORDER, Color(Ui.PANEL, .97))
	var list := ScrollContainer.new()
	list.name = name_
	list.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var col := Ui.column(7)
	for l in lines:
		if l is Container or l.autowrap_mode != TextServer.AUTOWRAP_OFF: l.custom_minimum_size.x = long
		if p == news: l.accessibility_live = AccessibilityServer.LIVE_POLITE
		col.add_child(l)
	list.add_child(col)
	list.custom_minimum_size.x = long + 12
	var most := hud.root.size.y * .4
	var fit := func() -> void:
		if not is_instance_valid(list): return
		var high := col.get_combined_minimum_size().y
		list.custom_minimum_size.y = minf(high, most)
		list.focus_mode = FOCUS_ALL if high > most else FOCUS_NONE      # so that the arrows can roll it
	col.minimum_size_changed.connect(fit)
	fit.call_deferred()
	v.add_child(list)
