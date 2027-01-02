class_name Region extends RefCounted
## A region around Blackmarsh while the party is there (components/regions/ in the browser version).  Here is what all of them share: what stands over the picture, the groups of choices, the ledger with its tabs, the large map, and what is said about a fight that belongs to a region.
## Every region fills this frame in a file of its own: borders.gd, legacy.gd, ostrobard.gd, raven.gd, vasan.gd, smoking_bay.gd, dragon_mountain.gd, western_wilds.gd, southern_frontier.gd, greywoods_shire.gd, northeast_wilds.gd, castle_intrigue.gd.  What can be done, what it costs and why something is locked is said by the server; the names of its planning (slices, K1, K3, ids) are left out or put into plain words.
const READY: Array[String] = ["borders", "legacy", "ostrobard", "raven", "vasan", "smoking_bay", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"]      ## those this version can play
## Ground and border of a choice, by what kind of choice the server calls it (variantClasses).
const LOOKS := {combat = ["#2D1310", "#A8402E"], primary = ["#2B2011", "#B98A34"], travel = ["#122223", "#2F7274"], warning = ["#2B1A10", "#C2622E"]}
const GREEN := ["#3F8F6B", "#0F2A1F", "#BFEBD3"]
const AMBER := ["#A8803A", "#33240F", "#F0D49A"]
const BLUE := ["#3E7FA8", "#102433", "#BFDCF0"]
const HEAD := Color("#E8C57B")
var id := ""
var tab := ""      ## the page of the ledger that is open
var wide := 400.0      ## of a page
var part: Part      ## the ledger, while it is built
## Regions whose first part the server closes for good as soon as the second one begins.
const ONE_WAY := ["borders"]

# ---------------------------------------------------------------- what a region says of itself
## Over the picture: [text, colours].
func tags(_r: Dictionary) -> Array: return []
## Groups of choices: [heading, choices].
func groups(_r: Dictionary) -> Array: return []
## Pages of the ledger: [id, title].
func tabs() -> Array: return []
func page(_r: Dictionary, _to: VBoxContainer) -> void: pass
## What the large map is called.
func chart() -> String: return ""
## The method that takes the party on to the second part, or "".
func next_part(_r: Dictionary) -> String: return ""
## What has just happened, without the description of the place, which stands beside it.
func news(r: Dictionary) -> Array: return r.messages.filter(func(t: String) -> bool: return t.strip_edges() != (r.description as String).strip_edges())
func quests(r: Dictionary) -> Array: return [] if not r.get("quests") is Dictionary else r.quests.keys().map(func(q: String) -> String: return "%s: %s" % [plain(q), HeroDraft.words(r.quests[q]).to_lower()])

## What the party has to know before it chooses anything: [heading, text], or [].
func warns(_r: Dictionary) -> Array: return []
## Warnings shown below the scene description (e.g. underwater dive readiness): [heading, lines], or [].
func cautions(_r: Dictionary) -> Array: return []
## The verdict of a region once settled: [heading, text], or [].
func ending(_r: Dictionary) -> Array: return []
## The force on the march that belongs to this region, or "": the server lists those of all regions.
func force() -> String: return ""
## Is the party under a roof?  Then a fight there has the light and the floor of a room.
func indoors(_r: Dictionary) -> bool: return false

# ---------------------------------------------------------------- which one
static func make(id_: String) -> Region:
	var r: Region = {borders = Borders, legacy = Legacy, ostrobard = Ostrobard, raven = Raven, vasan = Vasan, smoking_bay = SmokingBay, dragon_mountain = DragonMountain, western_wilds = WesternWilds, southern_frontier = SouthernFrontier, greywoods_shire = GreywoodsShire, northeast_wilds = NortheastWilds, castle_intrigue = CastleIntrigue}[id_].new()
	r.id = id_
	r.tab = r.tabs()[0][0]
	return r

## The region the party is in, if this version can show it, or "".
static func active(c: Dictionary) -> String:
	var far: Variant = c.get("regional_arcs")
	return far.active_arc if far is Dictionary and far.active_arc in READY and far.get(far.active_arc) is Dictionary else ""
static func of(c: Dictionary) -> Dictionary: return c.regional_arcs[active(c)] if active(c) else {}
## Does this way lead into a region this version can play, or belong to one?
static func can_go(way: Dictionary) -> bool: return way.arc in READY or (way.method as String).trim_prefix("enter_") in READY
static func intent(a: Dictionary) -> Dictionary: return {type = "regional_arc", arc = a.arc, method = a.method, params = a.get("params") if a.get("params") else {}}
static func home_way() -> Dictionary: return {type = "regional_arc", arc = "hub", method = "return_to_castle", params = {}}

## Asked before the party leaves the first part of a region for good: the server lets nobody go back.
const ONWARD := "Go on to part 2? The party cannot return to part 1 of this region."
## Would this way into a region end its first part, which has begun?
static func ends_part(far: Dictionary, way: Dictionary) -> bool:
	if not (way.method as String).trim_prefix("enter_") in ONE_WAY or not way.get("params") is Dictionary or way.params.get("slice") != "slice2": return false
	return far.available_arcs.any(func(a: Dictionary) -> bool: return a.started and a.get("launch_intent") is Dictionary and a.launch_intent.method == way.method and a.launch_intent.params.get("slice") == "slice1")

## "quest.bmb1.signal_watch" is Signal watch.
static func plain(id_: String) -> String:
	var t := id_.get_slice(".", id_.get_slice_count(".") - 1).replace("_", " ")
	return t.left(1).to_upper() + t.substr(1)

# ---------------------------------------------------------------- the choices
static func choice(p: Part, a: Dictionary, may: bool, press: Callable, long: float, group: String) -> Entry:
	var e := Entry.new("Arc_" + a.id, long, press, false, not (may and a.enabled))
	var look: Array = LOOKS.get(a.get("variant"), [])
	if look:
		for k: String in ["normal", "disabled"]: e.add_theme_stylebox_override(k, Ui.box(Color(look[0]), Color(look[1]), 0))
		for k: String in ["hover", "pressed"]: e.add_theme_stylebox_override(k, Ui.box(Color(look[0]).lightened(.07), Ui.ACCENT, 0))
	e.head(a.label, 18)
	if a.get("detail"): e.say(a.detail, 16, Color("#CFC2A6"))
	if a.get("reason"): e.say(a.reason, 16, Color("#D8A689"))
	e.set_meta("group", group)
	e.mouse_filter = Control.MOUSE_FILTER_PASS      # so that the wheel still moves the column
	p.waits(e, may and a.enabled)
	return e

## Active regional outfitter / merchant projection on the campaign, or {}.
static func trade_offer(c: Dictionary) -> Dictionary:
	var m: Variant = c.get("merchant")
	if m is Dictionary and not m.is_empty(): return m
	var avail := Clicks.list(c, "available_merchants")
	return avail[0] if not avail.is_empty() and avail[0] is Dictionary else {}

## Unified Outfitter Trade button so regional outfitters open the exact same BG3-style Trade sheet.
static func outfitter_button(p: Part, c: Dictionary, free: bool, open_trade: Callable, long: float) -> Entry:
	var m := trade_offer(c)
	if m.is_empty(): return null
	var label := str(m.get("merchant_name", m.get("name", "Regional Outfitter")))
	var sub := str(m.get("merchant_title", m.get("subtitle", "Buy, sell & barter expedition gear")))
	var e := Entry.new("OpenTrade", long, open_trade, false, not free)
	var look: Array = LOOKS.primary
	for k: String in ["normal", "disabled"]: e.add_theme_stylebox_override(k, Ui.box(Color(look[0]), Color(look[1]), 0))
	for k: String in ["hover", "pressed"]: e.add_theme_stylebox_override(k, Ui.box(Color(look[0]).lightened(.07), Ui.ACCENT, 0))
	var port := str(m.get("portrait_url", m.get("portrait", "")))
	var pic := Ui.asset(port) if port.begins_with("/assets/") else Ui.picture("portraits", port)
	if pic: e.with_picture(pic, Vector2(36, 36))
	e.head("Trade — " + label, 18)
	if sub != "": e.say(sub, 15, Color("#E8C57B"))
	e.set_meta("group", "trade")
	e.mouse_filter = Control.MOUSE_FILTER_PASS
	p.waits(e, free)
	return e

# ---------------------------------------------------------------- pieces of a page
func heading(to: VBoxContainer, text: String) -> void:
	if to.get_child_count():
		var gap := Control.new()
		gap.custom_minimum_size.y = 3
		to.add_child(gap)
	to.add_child(Story._small(text, HEAD))

func card(to: VBoxContainer) -> VBoxContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Ui.box(Color("#1B1712"), Color("#3C3226"), 10))
	var v := Ui.column(2)
	p.add_child(v)
	to.add_child(p)
	return v

## A name on the left and how it stands on the right.
func pair(to: VBoxContainer, name_: String, now: String) -> void:
	var line := Ui.row(8)
	var l := Ui.words(name_, 0, 17, Color("#F0E0BC"))
	l.add_theme_font_override("font", Ui.strong())
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	line.add_child(l)
	var n := Ui.label(now, 16, HEAD)
	n.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	line.add_child(n)
	to.add_child(line)

func small(to: VBoxContainer, text: String, colour := Color("#B0A287")) -> void: to.add_child(Ui.words(text, wide - 20, 16, colour))

func factions(to: VBoxContainer, all: Array, prices := false) -> void:
	for f: Dictionary in all:
		var v := card(to)
		pair(v, f.name, "%s (%s%d)" % [HeroDraft.words(f.tier), "+" if f.reputation >= 0 else "", f.reputation])
		var below: Array[String] = []
		if f.get("leader"): below.append(f.leader)
		if prices: below.append("Vendor price ×%.2f" % f.price_multiplier)
		if below: small(v, " · ".join(below))

func knowledge(to: VBoxContainer, title: String, all: Array) -> void:
	if all.is_empty(): return
	heading(to, title)
	for k: Dictionary in all:
		var v := card(to)
		v.add_child(Ui.label(HeroDraft.words(k.status), 16, HEAD))
		small(v, k.summary, Color("#CFC2A6"))

## How long something still takes that goes on without the party.  Clocks of other regions have no name yet, only an id: they are left out until they run.
func clocks(to: VBoxContainer, title: String, all: Array, says_dormant := false, bar := Color("#D09A3A")) -> void:
	heading(to, title)
	for c: Dictionary in shown_clocks(all):
		var v := card(to)
		pair(v, plain(c.label) if c.label == c.clock_id else c.label, HeroDraft.words(c.status))
		v.add_child(Ui.Bar.new(minf(1, c.elapsed_rounds / float(c.deadline_rounds)) if c.deadline_rounds > 0 else 0.0, bar, wide - 20))
		small(v, "Stage %d/%d · %d/%d hr%s" % [c.stage, c.max_stages, roundi(c.elapsed_rounds / 600.0), roundi(c.deadline_rounds / 600.0), " · ticks only once its hook is discovered" if says_dormant and c.status == "dormant" else ""])
static func shown_clocks(all: Array) -> Array: return all.filter(func(c: Dictionary) -> bool: return c.label != c.clock_id or c.status != "dormant")

func chips(to: VBoxContainer, all: Array) -> void:
	var line := Ui.row(6, true)
	line.custom_minimum_size.x = wide - 20
	for x: Array in all: line.add_child(Ui.chip(x[0], x[1], 14))
	to.add_child(line)

func map(to: VBoxContainer, url: String, says: String, caption: String) -> void:
	var pic := Ui.asset(url)
	var shot := Camp.Shot.new(pic, Vector2(wide, wide * (pic.get_height() / float(pic.get_width()) if pic else .56)))
	shot.accessibility_name = says
	to.add_child(shot)
	var line := Ui.row(8)
	var l := Ui.words(caption, 0, 15, Color("#B0A287"))
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	line.add_child(l)
	var b := Ui.button("Expand", "ExpandMap", func() -> void: part.hud.large_map.open(), "small", "Expand region map")
	b.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	line.add_child(b)
	to.add_child(line)

# ---------------------------------------------------------------- the ledger, below the choices
func ledger(p: Part, r: Dictionary, box: VBoxContainer, inside: float, turn: Callable) -> ScrollContainer:
	part = p
	wide = inside - 18
	var line := Ui.row(6, true)
	line.custom_minimum_size.x = inside
	for t: Array in tabs():
		var b := Ui.choice(t[1], "Tab_" + t[0], t[0] == tab, turn.bind(t[0]))
		b.set_meta("group", "ledger")
		line.add_child(b)
	box.add_child(line)
	var list := ScrollContainer.new()
	list.name = "Ledger_" + tab      # each page keeps its own place
	list.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	list.follow_focus = p.hud.by_keyboard
	list.custom_minimum_size.x = inside
	list.focus_mode = Control.FOCUS_ALL      # so that the arrows can roll it
	list.accessibility_name = tabs().filter(func(t: Array) -> bool: return t[0] == tab)[0][1]
	var v := Ui.column(6)
	page(r, v)
	list.add_child(v)
	box.add_child(list)
	return list

# ---------------------------------------------------------------- a fight of a region (ArcCombatOverlayBanner)
static func fight(p: Part, now: Dictionary, s: Dictionary) -> void:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Ui.box(Ui.PANEL, Ui.BORDER, 10, 8))
	p.add_child(panel)
	var v := Ui.column(7)
	panel.add_child(v)
	var t := Ui.words(now.title, 290, 19, Color("#E2BF6B"))
	t.add_theme_font_override("font", Ui.display())
	v.add_child(t)
	var all: Array = []
	if now.get("sunlight_active"): all.append(["Solar-Prism Sunlight" if now.arc == "castle_intrigue" else "Sun-Shutter Sunlight", AMBER])
	if now.get("coven_ward_active"): all.append(["Coven Marsh-Ward", GREEN])
	if all:
		var line := Ui.row(6, true)
		line.custom_minimum_size.x = 290
		for x: Array in all: line.add_child(Ui.chip(x[0], x[1], 14))
		v.add_child(line)
	if s.get("underwater"): v.add_child(Ui.words("Underwater combat (%d ft) · Fire Resistance · Piercing and swimming favored" % (s.underwater_depth_feet if s.get("underwater_depth_feet") else 0), 290, 16, Color("#BFE3E6")))
	if not now.get("can_retreat_bluff") and not now.get("can_withdraw"): return
	var b := Ui.button("Retreat to Sunlit Bluff Overlook" if now.get("can_retreat_bluff") else "Withdraw & Regroup", "Withdraw", func() -> void: p.hud.act.emit({type = "intent", intent = {type = "regional_arc", arc = now.arc, method = "retreat_active_combat", params = {}}}), "gold")
	b.add_theme_font_size_override("font_size", 17)
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	v.add_child(p.waits(b))
