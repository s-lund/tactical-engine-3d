extends Node
## Second half of tests/same_campaign.mjs (as a scene, so that everything of the game is there): shows the same states of the Blackmarsh campaign with the real controls and compares them with what the browser's own components show, offer and send.
## A button of the browser version has to be there with the same words, equally locked or not, ask the same before and send the same; nothing may be there that the browser version does not have.  Buttons are pressed even when they are locked, to learn what they would send.
const PANELS := {"Commissions" = "commissions", "Supplies & rest" = "supplies", "Utility spells" = "spells", "Regional arcs" = "regions", "Trade" = "trade"}
## Only in the browser version: headings of what is a list, a tab or a sheet of its own here, and the words about the regions, which speak of the program instead of the game.
const THERE := ["Give one to…", "Give to…", "Resources", "Carried items", "Scene controls", "Scene description", "Expedition party", "Party supplies and rest", "Quests", "Equipment hero", "Party L", "Optional L5+ Blackmarsh regional arcs", "Sell", "Buy", "Healing", "Just now", "Latest spell result", "Room map", "Movement height", "Moving hero", "Light & supplies", "Action round", "HP:", "XP:", "Optional check resource", "Spell choices for", "Borders scene description", "Latest Borders update", "Borders controls", "Borders ledger", "Site actions", "Local exits", "Wilderness camp", "Frontier ledger", "Regional encounter status", "Legacy scene description", "Latest Legacy update", "Legacy controls", "Legacy actions", "Legacy travel", "Conclave dossier", "Ostrobard scene", "Ostrobard scene description", "Latest Ostrobard update", "Ostrobard controls", "Ostrobard site actions", "Ostrobard supplies", "Ostrobard routes", "Ostrobard dossier", "Raven scene description", "Latest Raven update", "Raven controls", "Raven site actions", "Regional travel", "Rest and recovery", "Raven operations dossier", "Vasan scene description", "Vasan arc outcome", "Latest Vasan update", "Vasan controls", "Vasan site actions", "Coastal travel", "Rest and provisions", "Vasan dossier", "Smoking Bay scene", "Smoking Bay scene description", "Latest Smoking Bay update", "Smoking Bay controls", "Underwater preparation", "Smoking Bay site actions", "Smoking Bay charters", "Rest aboard vessel", "Smoking Bay dossier", "Dragon Alliances and the Mountain scene", "Dragon Alliances and the Mountain scene description", "Latest Dragon Mountain update", "Dragon Alliances and the Mountain controls", "Dragon Mountain site actions", "Ethanfeld quartermaster", "Dragon Mountain routes", "Dragon Mountain dossier", "Western Wilds and Oldan Hold scene", "Western Wilds and Oldan Hold scene description", "Latest Western Wilds update", "Western Wilds controls", "Western Wilds site actions", "Shared Viz economy and Bolzak commissions", "Oldan Hold market supplies", "Western Wilds routes", "Western Wilds dossier", "Southern Frontier and Swamp Monolith scene", "Southern Frontier and Swamp Monolith scene description", "Latest Southern Frontier update", "Southern Frontier controls", "Lunar Calendar monolith rites", "Southern Frontier site actions", "Southern Frontier routes", "Southern Frontier dossier", "Greywoods, Stardell Falls and Halfling Shire scene", "Greywoods, Stardell Falls and Halfling Shire scene description", "Latest Greywoods and Shire update", "Greywoods and Shire controls", "Stardell Falls and Silvanus Sanctuary", "Greywoods and Shire site actions", "Greenton and Sack Market Outfitter", "Greywoods and Shire routes", "Greywoods and Shire dossier", "Northeast Wilds and Crimson Hills scene", "Northeast Wilds and Crimson Hills scene description", "Latest Northeast Wilds update", "Northeast Wilds controls", "Full-Moon Black-Stone Castle rites", "Queen's Chamber and Buried Cube", "Northeast Wilds site actions", "Crimson Hills Field Outfitter", "Northeast Wilds routes", "Northeast Wilds dossier", "Castle Blackmarsh Intrigue and Deeper Undercastle scene", "Castle Blackmarsh Intrigue scene description", "Latest Castle Blackmarsh update", "Castle Blackmarsh Intrigue controls", "Quarter and vault actions", "Establishment supplies and Viz Club", "Governor Tyrilas Civic Accord", "Quarters, Grey Sea and Vault routes", "Merry Legs Banquet Hall rest", "Castle Blackmarsh Intrigue dossier"]
## Only in the Godot version.
const NEW := ["These regions are optional", "This region cannot be played", "Party level", "Weapon set", "L5+ Regional Arcs", "Acting hero", "Receiving hero", "Choose a highlighted tile.", "Moving hero", "Movement height", "No entries yet.", "Shared supplies carried", "Loading destinations", "Switching the complete weapon set", "Blackmarsh", "REST AND RETREAT", "SUN-SHUTTERS", "FIGHT"]
const LOCAL := ["StoryMenu", "ExpandMap", "FoldHooks", "RoomMap", "CloseLargeMapContent"]
var battle := Battle.new()
var hud: Hud
var link := Link.new()
var menus: Kept
var sent: Array = []
var bad := 0
var sums := {}
var _from := ""
var _seen := ""
var _seen_parts := PackedStringArray()
var _seen_set := {}
var _seen_dirty := false
var _texts := {}
var _said := ""
var _said_set := {}
var _gears := {}
var _pics := {}
## What the server or the browser version calls after its planning, and the plain word for it here.
const TIDY := {"← Return to Castle Blackmarsh Hub" = "← Castle Blackmarsh", "← Castle Blackmarsh Harbor" = "← Castle Blackmarsh", "Advance to Slice 2 →" = "Go on to part 2 →", "Regional travel (K3)" = "Regional travel", "K1 Factions" = "Factions", "K3 Clocks & Signals" = "Clocks & signals", "Signal towers (0912)" = "Signal towers", "0107 Sigrun's March (3-Stage Skirmish)" = "Sigrun’s march", "No SRD 5.2 camp spells active (standard watch)." = "No camp spells active (standard watch).", "Slice 1" = "Part 1", "Slice 2" = "Part 2", "Rangers & Disputed Borders · Slice 1" = "Rangers & Disputed Borders · Part 1", "Rangers & Disputed Borders · Slice 2" = "Rangers & Disputed Borders · Part 2", "River & Overland Routes (K3)" = "River & overland routes", "K1 Factions & Lore" = "Factions & lore", "K3 Clocks & Map" = "Clocks & map", "Hook-triggered clocks (K3)" = "Hook-triggered clocks", "Travel routes (K3)" = "Travel routes", "Regional Clocks (K3)" = "Regional clocks", "Coastal charters (K3)" = "Coastal charters", "K3 Clocks & Chart" = "Clocks & chart", "Maritime Charters (K3)" = "Maritime charters", "Underwater Readiness (SRD 5.2 pp. 16, 189)" = "Underwater readiness", "Dragonbone & Smoking Bay Routes (K3)" = "Dragonbone & Smoking Bay routes", "Slice 1 Reported" = "Part 1 Reported", "Western Frontier Routes (K3)" = "Western frontier routes", "Southern Frontier & Tave Routes (K3)" = "Southern Frontier & Tave routes", "Shire, Greywoods & Rednut Routes (K3)" = "Shire, Greywoods & Rednut routes", "Crimson Hills & Wild North Routes (K3)" = "Crimson Hills & wild north routes"}
## The same for whole sentences of one region: what the browser version says there, and what stands for it here; "|" cuts it in two.
const SAID := {legacy = [["^Atacyl.s Legacy · Slice 1 .*$", "Atacyl’s Legacy"], ["^0918 Skylight Sun-Shutters$", "Skylight sun-shutters"], ["^1214 (Coven Marsh-Ward Charm)$", "$1"], ["^0918 Bluff Conclave & 1214 Coven", "Bluff Conclave & Coven"], ["^Atacyl.s Legacy 0918 Conclave & 1214 Coven Map$", "Map of the conclave and the coven’s marsh"],
	["^Coven Ward Used$", "Coven ward: used up"], ["^Coven Ward Active$", "Coven ward: active"], ["^Coven Marsh-Ward Ready$", "Coven ward: ready"], ["^Parley with Elder Maren Vael at 1214 Coven Shrine to earn a one-encounter Aura of Life ward\\.$", "Parley with Elder Maren Vael at the Coven Shrine to earn an Aura of Life ward for one fight."],
	["^Ready to activate before any 0918 undead battle\\.$", "Ready. It can be activated before a fight in the conclave."], ["^Consumed in sanctified battle\\.$", "Used up."], ["^Active for (.*)$", "Active for the fight: $1"],
	["^[✓○] (.*) — (.*)$", "$1|$2"], ["^Open \\(Sunlight Active\\)$", "Open · sunlight"], ["^Short-Rest cooldown: ", "Tried already, until a short rest: "], ["^Life Drain Max-HP Loss Active$", "Maximum hit points lost to Life Drain"], ["\\(-(\\d+) Max HP\\)(?=.* — restore at )", "(−$1)"], [" — restore at Temple of Thor \\(120 gp\\), Coven Shrine \\(60 gp\\), or Scholar.s Inn Long Rest\\.$", ". Restored at the Temple of Thor (120 gp), at the Coven Shrine (60 gp), or by a long rest at the Scholar’s Inn."],
	["^Only a hero with the spell on their class spell list .*$", "Only a hero with the spell on their class list can read a scroll. If its level is higher than they can cast, they need an ability check, DC 10 + the spell’s level."], ["^Legal casters: ", "Can read it: "], ["^No party caster currently has this spell on their class spell list\\.$", "Nobody in the party has this spell on their class list."]],
	ostrobard = [["· SLICE([12]) ·", "· Part $1 ·"], ["^(\\d{4} [^:]+):$", "$1"], ["^1503 egberts farm$", "1503 Egbert’s Farm"]],
	raven = [["^(Raven Pressure · )Slice ([12] \\(L.+\\))$", "$1Part $2"], ["^Hydra Drive Status:$", "Hydra Drive Status"], ["^[✓○] (.*) — (.*)$", "$1|$2"]],
	vasan = [["· Slice ([12] \\(L.+\\))$", "· Part $1"]],
	smoking_bay = [["· SLICE([12]) ·", "· Part $1 ·"], [" ★ FULL MOON", ""], ["^(\\d{4} [^:]+):$", "$1"], ["^Underwater Combat (\\(\\d+ ft\\) · Fire Resistance · )Piercing/Swim favored \\(SRD 5\\.2 p\\. 16\\)$", "Underwater combat $1Piercing and swimming favored"]],
	dragon_mountain = [["· SLICE([12]) ·", "· Part $1 ·"]],
	western_wilds = [["· SLICE([12]) ·", "· Part $1 ·"]],
	southern_frontier = [["· SLICE([12]) ·", "· Part $1 ·"]],
	greywoods_shire = [["· SLICE([12]) ·", "· Part $1 ·"]],
	northeast_wilds = [["· SLICE([12]) ·", "· Part $1 ·"]]}
var _reasons := {}      ## why something is locked: below the button there, on it here
var _words_cache := {}
var _plain_cache := {}
var _said_re := {}
var _digit_re := RegEx.create_from_string("\\d")
var _date_re := RegEx.create_from_string("\\d+[/.]\\d+[/.]\\d{4}|\\d{4}-\\d")
var _iso_date_re := RegEx.create_from_string("\\d{4}-\\d")

## The menus, but what would be asked of the server is only noted down.
class Kept extends Menus:
	var told: Array = []
	func resume_expedition(id: String, how: Dictionary) -> void: told.append({resume = id, how = how})
	func keep_fights(id: String, on: bool) -> void: told.append({autosave = id, on = on})
	func load_manual(id: String, recovery := "default") -> void: told.append({load = id, recovery = recovery} if recovery != "default" else {load = id})
	func resume() -> void: told.append("continue")
	func save_campaign() -> void: told.append({save = _save_name.strip_edges()})

func _ready() -> void:
	for k: String in SAID:
		var compiled: Array = []
		for x: Array in SAID[k]: compiled.append([RegEx.create_from_string(x[0]), x[1]])
		_said_re[k] = compiled
	get_window().size = Vector2i(1920, 1080)
	add_child(link)
	add_child(battle)
	hud = battle.hud
	battle.set_process(false)
	battle.sounds.muted = true
	hud.gear.all_open = true
	battle.wish.connect(func(a: Dictionary, p: Dictionary) -> void: sent.append(_as_sent(a, p)))
	hud.room.connect(func(hero: Variant, action: Variant, _again: bool) -> void: sent.append({room = hero, action = action}))
	menus = Kept.new(link)
	menus.visible = false
	add_child(menus)
	await get_tree().process_frame
	for c: Dictionary in JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[-1])):
		_from = c.from
		if c.has("want"): c.want = _tidy(c.want)
		sums["states"] = sums.get("states", 0) + 1
		if c.has("rows"): await _saves(c)
		else: await _compare(c)
	_pics.clear()
	print("SUM ", JSON.stringify(sums))
	get_tree().quit(1 if bad else 0)

static func _tidy(v: Variant) -> Variant:
	if v is String: return TIDY.get(v, v)
	if v is Array: return v.map(func(x: Variant) -> Variant: return _tidy(x))
	if v is Dictionary: for k: String in v: v[k] = _tidy(v[k])
	return v

func fault(text: String) -> void:
	bad += 1
	sums["differ"] = sums.get("differ", 0) + 1
	if bad <= 14: print("FAULT %s: %s" % [_from, text])

func same(kind: String, what: String, want: Variant, got: Variant) -> void:
	sums[kind] = sums.get(kind, 0) + 1
	if _json(want) != _json(got): fault("%s %s\n      browser %s\n      godot   %s" % [kind, what, _json(want).left(500), _json(got).left(500)])

static func _norm(v: Variant) -> Variant:
	if v is float: return int(v) if v == floorf(v) and absf(v) < 1e15 else v
	if v is StringName: return String(v)
	if v is Dictionary:
		var r := {}
		for k in v: r[str(k)] = _norm(v[k])
		return r
	if v is Array:
		var r: Array = []
		r.resize(v.size())
		for i in v.size(): r[i] = _norm(v[i])
		return r
	return v

static func _json(v: Variant) -> String: return JSON.stringify(_norm(v), "", true)

func _plain(t: String) -> String:
	if _plain_cache.has(t): return _plain_cache[t]
	var p := t
	for x: String in [" ", " ", "\n", "\t", "·", "—", "…", "✓", "○", "_"]: p = p.replace(x, "")
	p = p.to_lower()
	_plain_cache[t] = p
	return p

func _clear_seen() -> void:
	_seen = ""
	_seen_parts.clear()
	_seen_set.clear()
	_seen_dirty = false

func _add_seen(p: String) -> void:
	if p.is_empty(): return
	_seen_parts.append(p)
	_seen_set[p] = true
	_seen_dirty = true

func _has_seen(p: String) -> bool:
	if _seen_set.has(p): return true
	if _seen_dirty:
		_seen = "|".join(_seen_parts) + "|"
		_seen_dirty = false
	return p in _seen

## The same words, in whatever order they stand on the button.
func _words_of(t: String) -> String:
	if _words_cache.has(t): return _words_cache[t]
	var s := t
	for x: String in ["·", "—", "…", "\n", " "]: s = s.replace(x, " ")
	var all := Array(s.to_lower().split(" ", false))
	all.sort()
	var res := " ".join(all)
	_words_cache[t] = res
	return res

## What would go to the server: the intent, or the action of a fight.
func _as_sent(a: Dictionary, p := {}) -> Variant:
	var way := link._dispatch(a, p if p else Link.playback_of(battle.state) if a.type != "intent" else {})
	return way[1].intent if way[0] == "intent" else way[1]

func _show(c: Dictionary, room: Dictionary) -> Dictionary:
	battle.forget()
	Ui.clear(hud.numbers)
	hud.numbers._all.clear()
	battle.acting = false
	link.campaign = c
	link.room = room
	link.state = Link.shown(c, room)
	hud.district._open["Hooks"] = true
	battle.show_state(link.state)
	battle.acting = false
	hud.show_state(battle.state)
	return battle.state

func _compare(c: Dictionary) -> void:
	_from = "%s, %s" % [c.from, c.campaign.view.location]
	_clear_seen()
	_said = ""
	_said_set.clear()
	_texts.clear()
	sent.clear()
	hud.camp.trade.buyer = ""      # the browser's half starts anew with every state
	var s := _show(c.campaign, c.room)
	match c.want.kind:
		"place": await _place(s, c.want)
		"room": await _room(s, c.want)
		"round": await _round(s, c.want)
	hud.forget()

# ---------------------------------------------------------------- pressing
## Every button below a node, with what it would send and what is asked before.  again() brings the node back when pressing has closed it.
func _pressed(from: Callable, skip := Callable(), only_open := false) -> Array:
	var r: Array = []
	var names: Array = []
	for b: Button in _buttons(from.call()):
		if b.name in LOCAL.map(func(x: String) -> StringName: return StringName(x)) or (b.name as String).begins_with("Close") and b.name != &"CloseDocument" or skip.is_valid() and skip.call(b): continue
		if only_open and b.disabled and not (b is SiteMap.Mark): continue
		names.append([b.get_path(), b.name])
	for n: Array in names:
		var b := get_node_or_null(n[0]) as Button
		if b == null or not b.is_visible_in_tree(): for x: Button in _buttons(from.call()): if x.name == n[1]: b = x
		if b == null:
			fault("the button %s is gone after another was pressed" % n[1])
			continue
		r.append(_one(b))
	return r

static func _buttons(from: Node) -> Array: return from.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.is_visible_in_tree())

func _one(b: Button) -> Dictionary:
	var names: Array = [b.accessibility_name, b.text]
	if b is Entry:
		names.append(" ".join(b.says.filter(func(x: String) -> bool: return x != Camp.Regions.LATER and not _reasons.has(x))))
		names.append(b.says[0])
	var one := {names = names, off = b.disabled, key = b.name}
	if b is SiteMap.Mark: one.off = b.of.busy or b.get_meta("goes") == ""
	sent.clear()
	var acts := battle.acting
	battle.acting = false
	var hold: Sheet = null
	for sh: Sheet in [hud.camp.regions, hud.camp.commissions, hud.camp.spells]:
		if sh.visible and sh.is_ancestor_of(b):
			hold = sh
			sh.visible = false
			break
	b.pressed.emit()
	if sent.is_empty() and hud.camp.sure.visible:
		one.asks = hud.camp.sure.find_children("*", "Label", true, false).map(func(l: Label) -> String: return l.text)
		(hud.camp.sure.find_child("SureYes", true, false) as Button).pressed.emit()
	if hold: hold.visible = true
	battle.acting = acts
	if acts: for p: Part in hud.parts: p.busy(true)      # a sheet that was built anew by this press was built as if nobody acted
	one.sends = sent.duplicate()
	sent.clear()
	return one

func _match(kind: String, want: Array, mine: Array) -> void:
	var count := mine.size()
	var m_json: Array[String] = []
	var m_words: Array = []
	var used: Array[bool] = []
	var by_sends := {}
	m_json.resize(count)
	m_words.resize(count)
	used.resize(count)
	for i in count:
		var mj := _json(mine[i].sends)
		m_json[i] = mj
		var ws := {}
		for n: String in mine[i].names: ws[_words_of(n)] = true
		m_words[i] = ws
		used[i] = false
		if not by_sends.has(mj): by_sends[mj] = []
		by_sends[mj].append(i)
	for b: Dictionary in want:
		sums["buttons"] = sums.get("buttons", 0) + 1
		var bj := _json(b.sends)
		var bw := _words_of(b.name)
		var at := -1
		for i: int in by_sends.get(bj, []):
			if not used[i] and m_words[i].has(bw):
				at = i
				break
		if at < 0:
			var near: Array = []
			var has_sends: bool = not b.sends.is_empty()
			for i in count:
				if used[i]: continue
				if (has_sends and m_json[i] == bj) or m_words[i].has(bw):
					near.append(mine[i])
					if near.size() >= 2: break
			fault("%s \"%s\" (sends %s, locked %s) is missing; nearest: %s" % [kind, b.name, bj.left(220), b.off, _json(near).left(420)])
			continue
		var hit: Dictionary = mine[at]
		var off: bool = b.off or _far(b.sends)
		if hit.off != off: fault("%s \"%s\": locked %s in the browser, %s in Godot" % [kind, b.name, off, hit.off])
		if b.has("asks"): same("questions", b.name, b.asks, hit.get("asks"))
		elif hit.has("asks") and Region.ONWARD in hit.asks: sums["asks before part 2"] = sums.get("asks before part 2", 0) + 1      # there is no way back, and the browser version does not say so
		elif hit.has("asks"): fault("%s \"%s\" asks something only in Godot: %s" % [kind, b.name, hit.asks])
		used[at] = true
	for i in count:
		if used[i]: continue
		var m: Dictionary = mine[i]
		if m.sends or not m.names.any(func(n: String) -> bool: return _plain(n) in _said): fault("%s %s %s (sends %s) is only in Godot" % [kind, m.key, m.names, m_json[i].left(200)])

## The way into a region this version cannot play yet: listed, but locked.
static func _far(sends: Array) -> bool: return sends.size() == 1 and sends[0] is Dictionary and sends[0].get("type") == "regional_arc" and (sends[0].arc != "hub" or (sends[0].method as String).begins_with("enter_")) and not Region.can_go(sends[0])

# ---------------------------------------------------------------- a place
func _place(s: Dictionary, want: Dictionary) -> void:
	var c: Dictionary = s.campaign
	var d := hud.district
	var all_said: Array = want.said.duplicate()
	for p: String in want.panels: all_said.append_array(want.panels[p].said)
	var r := Region.of(c)
	if r:
		var rules: Array = _said_re.get(Region.active(c), [])
		var dormant := {}
		if Region.active(c) == "smoking_bay":
			for x: Dictionary in Region.shown_clocks(Clicks.list(r, "clocks")):
				if x.status == "dormant": dormant["Stage %d/%d · %d/%d hr" % [x.stage, x.max_stages, roundi(x.elapsed_rounds / 600.0), roundi(x.deadline_rounds / 600.0)]] = true
		all_said = "\n".join(all_said.map(func(t: String) -> String:
			for x: Array in rules: t = (x[0] as RegEx).sub(t, x[1], true)
			if dormant.has(t): t += " · ticks only once its hook is discovered"
			return t.replace("|", "\n") if t != "|" else t)).split("\n")
	_said = _plain("".join(all_said))
	_said_set.clear()
	for t: String in all_said: _said_set[_plain(t)] = true
	_reasons.clear()
	for x: Dictionary in Clicks.list(c, "services") + Clicks.list(c.view, "exits") + (Clicks.list(r, "actions") + Clicks.list(r, "local_exits") + Clicks.list(r, "travel_legs") if r else []):
		var why: Variant = x.get("reason") if x.get("reason") else x.get("blocked_reason")
		if why: _reasons[why] = true
	var waits := Level.Prepare.waits(s)      # tests/same_levels.mjs looks at that choice itself
	same("spells", "a choice that waits lies over it", not waits.is_empty(), hud.prepare.visible)
	if waits:
		hud.prepare.leave()
		var again := _button("ChooseSpells")
		same("spells", "and can be taken up again", "Choose spells — " + waits.name, again.text if again else "is missing")
		hud.district.blocks.Prepare.build(null, Callable())
	d.greet()
	same("greeting", "on arrival", want.greets, sent.duplicate())
	sent.clear()
	for n: Node in [d, d.below]: _look(n)
	if r:
		all_said = _left_out(r, all_said)
		same("pages", "of the ledger", want.get("pages", []).map(func(t: String) -> String: return t.to_lower()), d.region.tabs().map(func(t: Array) -> String: return (t[1] as String).to_lower()))
		for x: Dictionary in hud.place._people: _add_seen(_plain(x.name))      # drawn into the picture
		_look(hud.place)
		for t: Array in d.region.tabs():
			d.region.tab = t[0]
			hud.show_state(s)
			_look(d)
		d.region.tab = d.region.tabs()[0][0]
		hud.show_state(s)
	if c.maps or r:
		hud.large_map.open()
		_look(hud.large_map)
		hud.large_map.close()
	var main := func(only_open := false) -> Array: return _pressed(func() -> Node: return d, func(b: Button) -> bool: return (b.name as String).begins_with("Open") or (b.name as String).begins_with("Acting_") or b.name == &"ChooseSpells" or (b.name as String).begins_with("Map_") or (b.name as String).begins_with("Tab_"), only_open)
	var expects := func(list: Array) -> Array: return list.filter(func(b: Dictionary) -> bool: return b.sends and b.sends[0] is Dictionary and not (b.sends[0].has("room") and b.sends[0].action == null))
	_match("button", expects.call(want.buttons), main.call())
	var walk := _button("RoomMap")
	var walks: Array = want.buttons.filter(func(b: Dictionary) -> bool: return b.name == "Room map")
	same("room map", "is offered", not walks.is_empty(), walk != null)
	if walk and walks: same("room map", "sends", [walks[0].off, walks[0].sends], [walk.disabled, _one(walk).sends])
	for b: Dictionary in want.buttons: if b.name == "Menu": same("menu", "is offered", true, _button("StoryMenu") != null)
	var tabs: Array = want.buttons.filter(func(b: Dictionary) -> bool: return b.sends.is_empty() and not b.has("asks")).map(func(b: Dictionary) -> String: return _plain(b.name))
	for m: Dictionary in c.maps: if c.maps.size() > 1 or _button("Map_" + m.id): same("maps", m.title, _plain(m.title) in tabs, _button("Map_" + m.id) != null)
	same("panels", "that open", want.opens, _opens())
	same("pictures", "of the place", want.picture, r.scene_url if r and hud.place._now else "url('%s')" % c.scene.background_url if c.scene.get("background_url") and hud.place._now else null)
	same("pictures", "people", want.people.size(), hud.place._people.size())
	for l: Dictionary in want.lists: if l.name == "Acting hero":
		same("lists", l.name, [l.off, l.now, l.options], _choice(d, "Acting_", l.now))
		for id: String in want.others:
			d.hero = id
			hud.show_state(s)
			_match("%s acts, button" % District.called(c, id), expects.call(want.others[id]), main.call())
		d.hero = ""
		hud.show_state(s)
	for title: String in want.panels:
		if title == "Equipment & carried items": await _gear(s, want.panels[title])
		elif title == "Trade": await _trade(s, want.panels[title])
		else: await _panel(s, title, want.panels[title])
	for p: Dictionary in c.party:
		hud.camp.who.show_hero(p.unit.id)
		_look(hud.camp.who)
		var b := _button("Progress")
		var theirs: Array = want.buttons.filter(func(x: Dictionary) -> bool: return x.name in ["Level up / choices", "Progression"])
		var i: int = c.party.find(p)
		same("new levels", p.record.name, [theirs[i].name, theirs[i].off], [b.text, b.disabled] if b else [])
	hud.camp.who.close()
	_look(hud.party)
	_words(all_said)
	# while the server is asked
	battle.acting = true
	hud.show_state(s)
	_locked("place", want.busy.buttons, main.call(true))
	for title: String in want.busy.panels: if PANELS.has(title):
		var sheet: Sheet = hud.camp.get(PANELS[title])
		sheet.open()
		hud.show_state(s)
		if title == "Trade":
			if is_instance_valid(hud.camp.trade._confirm_btn):
				sums["while busy"] = sums.get("while busy", 0) + 1
				if not hud.camp.trade._confirm_btn.disabled: fault("Trade: Confirm Barter can be pressed while the server is asked")
		else:
			_locked(title, want.busy.panels[title].buttons, _pressed(func() -> Node:
				if not sheet.visible: sheet.open()
				hud.show_state(s)
				return sheet, Callable(), true))
		sheet.close()
	battle.acting = false

## What the browser version says of other regions, or only with ids; here it is left out or said with names.
func _left_out(r: Dictionary, said: Array) -> Array:
	var gone := {}
	var line := func(x: Dictionary) -> String: return "Stage %d/%d · %d/%d hr" % [x.stage, x.max_stages, roundi(x.elapsed_rounds / 600.0), roundi(x.deadline_rounds / 600.0)]
	var clocks := Clicks.list(r, "clocks")
	for x: Dictionary in clocks: if x.label == x.clock_id: gone[x.label] = true
	for x: Dictionary in clocks: if not x in Region.shown_clocks(clocks): for t: String in [line.call(x), x.status]: gone[t] = true
	for x: Dictionary in Region.shown_clocks(clocks): for t: String in [line.call(x), x.status]: gone.erase(t)
	for x: Dictionary in r.get("large_forces", []): if x.force_id != hud.district.region.force(): gone["%d brigands · %d/3 stages complete" % [x.nominal_force_size, x.completed_stages.size()]] = true
	for x: Dictionary in Clicks.list(r, "knowledge"): gone[x.knowledge_id] = true
	for x: Dictionary in r.get("witness_reports", []): for k: String in ["recipient_faction", "subject_id", "report_id"]: if x.get(k): gone[x[k]] = true
	if r.get("encounters") is Dictionary and r.encounters.is_empty(): gone["Encounters"] = true
	return said.filter(func(t: String) -> bool: return not gone.has(t)).map(func(t: String) -> String: return t.get_slice(" (", 0) if t.begins_with(hud.district.region.chart() + " (") else t)

func _button(name_: String) -> Button:
	for b: Button in hud.root.find_children(name_.validate_node_name(), "Button", true, false): if b.is_visible_in_tree(): return b
	return null

func _opens() -> Array:
	var r: Array = []
	for title: String in ["Commissions", "Supplies & rest", "Utility spells", "Equipment & carried items", "Trade", "Regional arcs"]:
		var b := _button("Open_" + title)
		if b: r.append([b.text, b.disabled])
	return r

## A list of the browser version, of which every choice is a button here.
func _choice(from: Node, begins: String, now: String) -> Array:
	var r: Array = []
	var off := false
	var on := ""
	for b: Button in _buttons(from):
		if not (b.name as String).begins_with(begins): continue
		for h: Dictionary in battle.state.campaign.party: if b.name == StringName((begins + h.unit.id).validate_node_name()):
			r.append([h.unit.id, b.text])
			off = b.disabled
			if b.get_meta("on", b.button_pressed): on = h.unit.id
	return [off, on if on else now, r]

func _panel(s: Dictionary, title: String, want: Dictionary) -> void:
	var sheet: Sheet = hud.camp.get(PANELS[title])
	var c: Dictionary = s.campaign
	sheet.open()
	_look(sheet)
	var of := func() -> Node:
		if not sheet.visible: sheet.open()
		return sheet
	var skip := func(b: Button) -> bool: return (b.name as String).begins_with("Give_") or (b.name as String).begins_with("Buyer_")
	_match(title + ", button", want.buttons, _pressed(of, skip))
	for l: Dictionary in want.lists:
		if l.name == "Receiving hero":
			same("lists", l.name, [l.off, l.now, l.options.map(func(o: Dictionary) -> Array: return [o.value, o.name])], _choice(of.call(), "Buyer_", l.now))
			for id: String in want.others:
				hud.camp.trade.buyer = id
				of.call().show_state(s)
				_match("Trade for %s, button" % District.called(c, id), want.others[id], _pressed(of, skip))
			hud.camp.trade.buyer = ""
			continue
		for x: Dictionary in c.sources: if l.name == "Carry " + x.name:      # the light that is handed over
			hud.camp.supplies._give = x.id
			of.call().show_state(s)
			var b := _button("Give_" + x.id)
			same("lists", l.name, l.off, b.disabled if b else "is missing")
			var mine: Array = []
			for h: Dictionary in c.eligible_heroes:
				hud.camp.supplies._give = x.id
				of.call().show_state(s)
				var to := _button("To_" + h.id)
				mine.append([h.name, _one(to).sends] if to else [h.name, "is missing"])
			same("lists", l.name + ", choices", l.options.filter(func(o: Dictionary) -> bool: return o.value != "").map(func(o: Dictionary) -> Array: return [o.name, o.sends]), mine)
			hud.camp.supplies._give = ""
	sheet.close()
	await get_tree().process_frame

func _trade(s: Dictionary, want: Dictionary) -> void:
	var tr: Camp.Trade = hud.camp.trade
	var wt: Dictionary = want.get("trade", {})
	tr.selected_shop = ""
	tr.buyer = ""
	tr.merchant_tab = "stock"
	tr.clear_cart()
	tr.open()
	var c: Dictionary = s.campaign
	var shop: Dictionary = tr._resolve_shop(c)
	same("trade", "shop id", wt.get("shop_id", ""), str(shop.get("id", "")))
	var m_tabs: Array = []
	for b: Button in _buttons(tr):
		if (b.name as String).begins_with("Merchant_"): m_tabs.append(str(b.get_meta("shop_id", (b.name as String).trim_prefix("Merchant_"))))
	same("trade", "merchant tabs", wt.get("merchants", []), m_tabs)
	var h_tabs: Array = []
	for b: Button in _buttons(tr):
		if (b.name as String).begins_with("Buyer_"): h_tabs.append(b.text)
	same("trade", "hero tabs", wt.get("heroes", []), h_tabs)
	var inv_tabs: Array = []
	for tname: String in ["MerchantTab_stock", "MerchantTab_buyback"]:
		var tb := tr.find_child(tname, true, false) as Button
		if tb: inv_tabs.append(tb.text)
	same("trade", "stock/buyback tabs", wt.get("tabs", []), inv_tabs)
	same("trade", "offer count", int(wt.get("offer_count", 0)), Clicks.list(shop, "offers").size())
	same("trade", "buyback count", int(wt.get("buyback_count", 0)), Clicks.list(shop, "buyback").size())
	if is_instance_valid(tr._confirm_btn):
		same("trade", "confirm initially disabled", bool(wt.get("confirm_initially_off", true)), tr._confirm_btn.disabled)
	if wt.has("sample"):
		var smp: Dictionary = wt.sample
		var hero_id := tr._buyer(c)
		if smp.get("buy_offer") != null:
			for o: Dictionary in Clicks.list(shop, "offers"):
				if str(o.get("id", "")) == str(smp.buy_offer):
					tr.stage_buy(o, 1)
					break
		if smp.get("sell_item") is Dictionary:
			var si: Dictionary = smp.sell_item
			for row: Dictionary in tr._hero_grid_items(shop, tr._active_hero_row, hero_id):
				var match_inst: bool = si.get("instance_id") != null and str(row.get("instance_id", "")) == str(si.instance_id)
				var match_id: bool = si.get("instance_id") == null and str(row.get("item", row.get("id", ""))) == str(si.item) and (row.get("quality") == si.get("quality"))
				if match_inst or match_id:
					tr.stage_sell(row, 1)
					break
		tr._refresh_cart_ui()
		var got_sends: Array = []
		if is_instance_valid(tr._confirm_btn) and not tr._confirm_btn.disabled:
			sent.clear()
			tr._confirm_btn.pressed.emit()
			got_sends = sent.duplicate()
			sent.clear()
		# Godot also guards hero carry capacity locally (preventing doomed server rejections); when both allow, intents must match verbatim!
		if not (is_instance_valid(tr._warn_lbl) and tr._warn_lbl.visible and "exceed carry capacity" in tr._warn_lbl.text):
			same("trade", "barter confirm disabled", bool(smp.off), tr._confirm_btn.disabled if is_instance_valid(tr._confirm_btn) else true)
			same("trade", "barter intent", smp.sends, got_sends)
		tr.clear_cart()
	tr.close()
	await get_tree().process_frame

## Everything of every hero, with every list unfolded; a hero whose things have not changed is not asked again.
func _gear(s: Dictionary, want: Dictionary) -> void:
	var g := hud.gear
	g.open()
	for id: String in want.heroes:
		var w: Dictionary = want.heroes[id]
		var row: Dictionary = s.campaign.equipment.filter(func(r: Dictionary) -> bool: return r.id == id)[0]
		var key := _json([row, s.campaign.equipment.map(func(x: Dictionary) -> String: return x.name), District.open(s.campaign)])
		if _gears.has(key):
			continue
		sums["equipment"] = sums.get("equipment", 0) + 1
		g.who = id
		g._open = ""
		g.show_state(s)
		var mine := []
		for b: Button in _buttons(g):
			if b.has_meta("sends") and b.get_meta("sends"): mine.append({names = [b.accessibility_name], off = b.disabled, sends = [Gear.intent(b.get_meta("sends"))], key = b.name})
			elif (b.name as String).begins_with("Switch_"): mine.append({names = [b.text], off = b.disabled, sends = _one(b).sends, key = b.name})
		var theirs: Array = w.buttons.filter(func(b: Dictionary) -> bool: return not b.sends.is_empty())
		for l: Dictionary in w.lists: for o: Dictionary in l.options: if o.value != l.now and not o.sends.is_empty(): theirs.append({name = "%s: %s" % [(l.name as String).split(" · Dax quality from ")[0] + (" from " + (l.name as String).split(" · Dax quality from ")[1] if " · Dax quality from " in l.name else ""), o.name], off = l.off, sends = o.sends})
		_match("equipment, " + row.name + ",", theirs, mine)
		if w.has("carried") and is_instance_valid(g._grid):
			var got_carried: Array = g._grid._all_items.map(func(i: Dictionary) -> Array: return [str(i.get("id", "")), str(i.get("name", "")), int(i.get("qty", 1)), str(i.get("rarity", "mundane")), str(i.get("category", "gear")), i.get("charges")])
			same("equipment, carried grid " + row.name, "items", w.carried, got_carried)
		await get_tree().process_frame
		_gears[key] = true
	g.close()

## Whatever the browser version locks while the server is asked has to be locked here too.
func _locked(kind: String, want: Array, mine: Array) -> void:
	var open_sends := {}
	for m: Dictionary in mine: if not m.off: open_sends[_json(m.sends)] = true
	for b: Dictionary in want: if b.sends and b.off:
		sums["while busy"] = sums.get("while busy", 0) + 1
		if not open_sends.is_empty() and open_sends.has(_json(b.sends)): fault("%s: \"%s\" can be pressed while the server is asked" % [kind, b.name])

# ---------------------------------------------------------------- the room map
func _room(s: Dictionary, want: Dictionary) -> void:
	var w := hud.walk
	_said = _plain("".join(want.said) + s.campaign.view.name.text)
	_look(hud)
	if not want.has("lists"):
		same("room map", "loads", ["Loading destinations…" in want.said, want.back], ["Loading destinations…" in _texts, _button("RoomBack") == null or _button("RoomBack").disabled])
		return
	same("room map", "back to the scene is locked", want.back, _button("RoomBack") == null or _button("RoomBack").disabled)
	var pb := Link.playback_of(s)
	if pb: same("room map", "what follows a way", want.settles, [_as_sent({type = "settle_move" if pb.kind == "move" else "settle_combat"}, pb)])
	for l: Dictionary in want.lists:
		if l.name == "Moving hero": same("lists", l.name, [l.now, l.options], _choice(w, "Walker_", l.now).slice(1))
		else: same("lists", l.name, l.options.map(func(o: Array) -> String: return o[1]), _buttons(w).filter(func(b: Button) -> bool: return (b.name as String).begins_with("Layer_")).map(func(b: Button) -> String: return b.text))
	var skip := func(b: Button) -> bool: return b.name in [&"RoomBack", &"TurnLeft", &"TurnRight", &"CancelMove"] or (b.name as String).begins_with("Walker_") or (b.name as String).begins_with("Layer_")
	var strikes: Array = want.buttons.filter(func(b: Dictionary) -> bool: return b.name != "Stop moving" and b.sends.any(func(x: Variant) -> bool: return x is Dictionary and x.type != "quiet_move_continue"))
	var mine: Array = []
	for b: Button in _buttons(w):
		if skip.call(b): continue
		var n := b.name
		var one := _one(b)
		if one.sends.is_empty() and _button("StrikeYes"):
			one.asks = [w._sure.text]
			one.sends = _one(_button("StrikeYes")).sends
			battle.show_state(link.state)
			battle.acting = false
			hud.show_state(battle.state)
		one.key = n
		mine.append(one)
	_match("room map, button", strikes, mine)
	for name_: String in want.layers:
		var l: Dictionary = want.layers[name_]
		w._liked = name_
		w.tile = {}
		battle.show_state(link.state)
		battle.acting = false
		var order := func(a: Variant, b: Variant) -> bool: return _json(a) < _json(b)
		var tiles: Array = l.tiles.duplicate()
		var here: Array = battle.state.reachable_tiles.map(func(t: Dictionary) -> Array: return [t.x, t.y])
		tiles.sort_custom(order)
		here.sort_custom(order)
		same("tiles", name_, tiles, here)
		for t: Dictionary in l.chosen:
			w.tile = {}
			w.pick({x = int(t.tile[0]), y = int(t.tile[1])})
			battle.acting = false
			hud.show_state(battle.state)
			var them: Array = t.buttons.filter(func(b: Dictionary) -> bool: return b.sends[0].type == "quiet_move_begin")
			var some: Array = []
			for k: String in _buttons(w).map(func(b: Button) -> String: return b.name).filter(func(k: String) -> bool: return k == "WalkNow" or k.begins_with("Web_")):
				w.tile = {}
				w.pick({x = int(t.tile[0]), y = int(t.tile[1])})
				some.append(_one(_button(k)))
			_match("room map, tile %s, button" % [t.tile], them, some)
	w._liked = ""
	w.tile = {}
	battle.show_state(link.state)
	battle.acting = true
	hud.show_state(battle.state)
	var locked: Array = _buttons(w).filter(func(b: Button) -> bool: return not skip.call(b)).map(func(b: Button) -> Dictionary: return {names = [b.text], off = b.disabled, sends = ["any"]})
	sums["while busy"] = sums.get("while busy", 0) + 1
	for m: Dictionary in locked: if not m.off: fault("room map: %s can be pressed while the server is asked" % [m.names])
	battle.acting = false
	_words(want.said)

# ---------------------------------------------------------------- a round outside a fight, and the services during one
func _round(s: Dictionary, want: Dictionary) -> void:
	var rules: Array = _said_re.get(Region.active(s.campaign), [])
	var said: Array = want.said.map(func(t: String) -> String:
		for x: Array in rules: t = (x[0] as RegEx).sub(t, x[1], true)
		return t)
	_said = _plain("".join(said))
	_said_set.clear()
	for t: String in said: _said_set[_plain(t)] = true
	hud.corner._unpacked = true
	hud.show_state(s)
	hud.questions.visible = false
	_look(hud.round_)
	_look(hud.corner)
	var goods := hud.corner._goods
	var waits: bool = s.get("pending_decision") != null or not Link.playback_of(s).is_empty()
	var of := func(p: Node, only_open := false) -> Array: return _pressed(func() -> Node: return p, func(b: Button) -> bool: return b.name == &"FoldGoods", only_open)
	var theirs := func(list: Array) -> Array: return list.map(func(b: Dictionary) -> Dictionary: return b.merged({off = b.off or waits}, true))      # something has to be answered or seen first
	var mine := func(list: Array) -> Array: return list.map(func(b: Dictionary) -> Dictionary: return b.merged({off = b.off or waits}, true))
	_match("services, button", theirs.call(want.supplies), mine.call(of.call(goods) + of.call(hud.corner._region)))
	_match("round, button", theirs.call(want.controls), mine.call(of.call(hud.round_)))
	same("defeat", "is asked", want.defeat != null, s.get("accept_defeat") is Dictionary)
	if want.defeat:
		same("defeat", "says", [want.defeat.label, want.defeat.really], [s.accept_defeat.label, s.accept_defeat.confirmation])
		same("defeat", "sends", {type = "accept_defeat", confirmed = true}, _as_sent({type = "accept_defeat", confirmed = true}))
	_words(said)
	battle.acting = true
	hud.show_state(s)
	_locked("services", want.busy.supplies, of.call(goods, true) + of.call(hud.corner._region, true))
	_locked("round", want.busy.controls, of.call(hud.round_, true))
	battle.acting = false

# ---------------------------------------------------------------- the lists of saves
func _saves(c: Dictionary) -> void:
	_clear_seen()
	_texts.clear()
	menus.visible = true
	menus.loaded = true
	menus.ready_ = true
	menus.expeditions = c.rows
	menus.manual = c.manual
	menus.saves = []
	menus.busy = c.busy
	menus._works = c.pendingId if c.pendingId else ""
	menus._wrong = {id = c.problem.id, text = c.problem.message} if c.problem else {}
	link.campaign = {id = c.active, combat = {}} if c.active else {}
	menus.screen = "load"
	menus.draw()
	_look(menus.root)
	var want: Dictionary = c.want
	var i := 0
	for r: Dictionary in c.manual:
		var w: Dictionary = want.articles[i]
		i += 1
		var may: bool = not w.buttons.is_empty()
		if r.get("unavailable_reason") and r.get("can_load_precombat"):
			var b := menus.root.find_child(("ManualBefore_" + r.id).validate_node_name(), true, false) as Button
			same("saves", "%s precombat fallback" % r.name, [may, w.buttons[0].name if may else "", w.buttons[0].off if may else false, w.buttons[0].sends if may else []], [b != null, b.text if b else "", b.disabled if b else false, _asked(b) if b else []])
		else:
			var b := menus.root.find_child(("Manual_" + r.id).validate_node_name(), true, false) as Entry
			same("saves", "%s can be loaded" % r.name, [may, w.buttons[0].off if may else false, w.buttons[0].sends if may else []], [b != null and not r.get("unavailable_reason"), b.disabled if may else false, _asked(b) if may else []])
	for r: Dictionary in c.rows:
		var w: Dictionary = want.articles[i]
		i += 1
		var mine: Array = []
		for n: String in ["Fight", "Live", "Before", "Expedition"]:
			var b := menus.root.find_child((n + "_" + r.id).validate_node_name(), true, false) as Button
			if b: mine.append([b.text, b.disabled, _asked(b)])
		same("saves", "ways on for %s" % r.get("party_name"), w.buttons.map(func(b: Dictionary) -> Array: return [b.name, b.off, b.sends]), mine)
		var box := menus.root.find_child(("Autosave_" + r.id).validate_node_name(), true, false) as Entry
		same("saves", "autosave of fights", [w.box.off, w.box.sends] if w.box else null, [box.disabled, _asked(box)] if box else null)
	var there := _plain("".join(want.said))
	for t: String in want.said:
		if t.length() < 2 or t.begins_with("Load ") or _date_re.search(t): continue      # the date is written another way here
		sums["texts"] = sums.get("texts", 0) + 1
		if not _has_seen(_plain(t)): fault("text only in the browser: \"%s\"" % t.left(160))
	for t: String in _texts:
		if t in ["Load game", "Back", "Loading…", "No saved games."] or t.begins_with("Older adventures") or _iso_date_re.search(t): continue
		sums["texts"] = sums.get("texts", 0) + 1
		if not _plain(t) in there: fault("text only in Godot: \"%s\"" % t.left(160))
	# the save with a name
	for k: String in want.form:
		var f: Dictionary = want.form[k]
		menus.busy = k == "busy"
		menus.error = "The save could not be written." if k == "refused" else ""
		menus._save_name = {empty = "", typed = "  By the gate "}.get(k, "By the gate")
		link.campaign = {id = "x", revision = 1}
		menus.screen = "save"
		menus.draw()
		var b := menus.root.find_child("SaveNow", true, false) as Button
		var theirs: Dictionary = f.buttons.filter(func(x: Dictionary) -> bool: return x.name in ["Save", "Saving…"])[0]
		same("saves", "with a name, %s" % k, [theirs.name, theirs.off, theirs.sends if not theirs.off else []], [b.text, b.disabled, _asked(b) if not b.disabled else []])
		_clear_seen()
		_look(menus.root)
		for t: String in f.said: if t.length() > 1 and not _has_seen(_plain(t)): fault("saving, %s: text only in the browser: \"%s\"" % [k, t.left(160)])
	menus.busy = false
	menus.error = ""
	menus._save_name = ""
	link.campaign = {}
	menus.visible = false
	await get_tree().process_frame

func _asked(b: Button) -> Array:
	menus.told.clear()
	b.pressed.emit()
	return menus.told.duplicate()

# ---------------------------------------------------------------- words
## Collects what stands there, what a screen reader says and what appears under the mouse.
func _look(from: Node) -> void:
	for c: Control in from.find_children("*", "Control", true, false):
		if not c.is_visible_in_tree(): continue
		if c is Camp.Shot and c.picture: _pics[c.picture] = true
		var all: Array = [c.get("text") if c.get("text") is String else "", c.get_meta("original_text", c.get_parsed_text()) if c is RichTextLabel else "", c.accessibility_name, c.tooltip_text]
		if c is Entry: all.append_array(c.says)
		for t: String in all: _add_seen(_plain(t))
		if c is Label and c.text.strip_edges().length() > 1: _texts[c.text] = true

func _words(said: Array) -> void:
	for t: String in said:
		t = t.replace(" · ", " ") if t.contains(" · ") and not _has_seen(_plain(t)) else t
		if t.length() < 2 or THERE.any(func(x: String) -> bool: return t.begins_with(x)): continue
		sums["texts"] = sums.get("texts", 0) + 1
		if _has_seen(_plain(t)): continue
		if Array(t.split(" ", false)).all(func(x: String) -> bool: return _has_seen(_plain(x))) and _digit_re.search(t): continue      # the same numbers, put together another way
		fault("text only in the browser: \"%s\"" % t.left(160))
	for t: String in _texts:
		if NEW.any(func(x: String) -> bool: return t.begins_with(x)) or t.ends_with(" cannot move anywhere from here."): continue
		if t.begins_with("−") and t.ends_with(" max HP"): continue      # the browser version says so on a portrait during a fight and here only when the hero is opened
		sums["texts"] = sums.get("texts", 0) + 1
		var pt := _plain(t)
		if _said_set.has(pt) or pt in _said: continue
		if Array(t.split(" ", false)).all(func(x: String) -> bool:
			var px := _plain(x)
			return _said_set.has(px) or px in _said) and _digit_re.search(t): continue
		fault("text only in Godot: \"%s\"" % t.left(160))
