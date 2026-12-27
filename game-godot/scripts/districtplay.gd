class_name Districtplay extends Storyplay
## Plays the districts of the Blackmarsh campaign for Autoplay, from the harbor to the end of the lower works: talks, takes commissions, walks, searches, fights, rests, trades, and tries once whatever else the screen offers.
##   --play --menus --adventure blackmarsh_opening      [--route full|fights|room]  [--heroes 4]
##   ... --stop-at 40 --data folder      after so many choices makes a save with a name, notes the state in <folder>/left.json and closes the game
##   ... --resume --data folder            goes on with that expedition from the menu, compares it with the note and plays on;  --resume saved  loads the save with a name instead,  --resume first  the first expedition there is, without a note,  --resume live  goes on with the fight it was broken off in;  --expedition id  for the last two;  --goal bmu2.attack_hall  from this goal on;  --autosave on|off  switches that first;  --break-at 2  closes the game in the middle of a fight, in that round
##   ... --until loc.bmu.gate      stops when the goals of that place are done
##   ... --lose, --record file      as in an adventure
const ROADS := {"loc.bm.harbor" = ["loc.bm.temple", "loc.bm.inn", "loc.bmu.gate", "loc.bmu.dax", "loc.bm.landing"], "loc.bm.landing" = ["loc.bm.tower"], "loc.bm.tower" = ["loc.bm.beacon", "loc.bm.lower"], "loc.bm.lower" = ["loc.bm.store"],
	"loc.bmu.gate" = ["loc.bmu.stair", "loc.bmb.apron"], "loc.bmb.apron" = ["loc.bmb.fork"], "loc.bmb.fork" = ["loc.bmb.herbarium"], "loc.bmu.stair" = ["loc.bmu.ossuary"], "loc.bmu.ossuary" = ["loc.bmu.gallery", "loc.bmu.pens", "loc.bmu.chapel"], "loc.bmu.gallery" = ["loc.bmu.study"], "loc.bmu.chapel" = ["loc.bmu2.descent"],
	"loc.bmu2.descent" = ["loc.bmu2.hall"], "loc.bmu2.hall" = ["loc.bmu2.archive", "loc.bmu2.ring", "loc.bmu2.cistern"], "loc.bmu2.cistern" = ["loc.bmu2.castellan"], "loc.bmu2.castellan" = ["loc.bmu2.workroom"]}
const BEDS := ["loc.bm.temple", "loc.bm.inn"]
const MARA := ["loc.bm.temple", "Talk_actor.bm.mara"]
const ILVAREN := ["loc.bmu.gate", "Talk_actor.bmu.ilvaren"]
## Where, and which buttons do; the first one that is offered.  "+" in front: again until it is no longer offered, but not for ever.
const LIGHTHOUSE := [MARA, ["loc.bm.temple", "Do_action.bm.accept_survey"], ["loc.bm.temple", "Do_action.bm.accept_supplies"], ["loc.bm.temple", "Do_action.bm.history"], ["loc.bm.temple", "Do_action.bm.leave_temple"],
	["loc.bm.inn", "Talk_actor.bm.oren"], ["loc.bm.inn", "Do_action.bm.read_note"], ["loc.bm.inn", "Do_action.bm.leave_inn"], ["loc.bm.landing", "Talk_actor.bm.tavin"], ["loc.bm.landing", "SCAVENGERS"], ["loc.bm.landing", "Do_action.bm.record_exterior"],
	["loc.bm.beacon", "Do_action.bm.record_beacon"], ["loc.bm.lower", "Do_action.bm.record_lower"], ["loc.bm.lower", "Do_action.bm.investigate_rack"], ["loc.bm.lower", "+Do_action.bm.clear_rack"], ["loc.bm.store", "+COLLECT"],
	MARA, ["loc.bm.temple", "Do_action.bm.full_report"], ["loc.bm.temple", "Do_action.bm.deliver_supplies"], ["loc.bm.temple", "Do_action.bmu.request_recommendation"]]
const UPPER := [["loc.bmu.dax", "Talk_actor.bmu.wenna"], ["loc.bmu.dax", "TRADE"], ILVAREN, ["loc.bmu.gate", "Do_action.bmu.read_recommendation"], ["loc.bmu.gate", "Do_action.bmu.accept_commission"], ["loc.bmu.gate", "Do_action.bmu.leave_gate"],
	MARA, ["loc.bm.temple", "Do_action.bmu.buy_potion"], ["loc.bmu.stair", "Do_action.bmu.chart_stair"], ["loc.bmu.ossuary", "+Do_action.bmu.attack_ossuary"], ["loc.bmu.ossuary", "Do_action.bmu.chart_ossuary"], ["loc.bmu.ossuary", "+COLLECT"],
	["loc.bmu.gallery", "Do_action.bmu.chart_gallery"], ["loc.bmu.gallery", "+Do_action.bmu.wedge", "+Do_action.bmu.deface", "+Do_action.bmu.search_gallery"], ["loc.bmu.study", "Do_action.bmu.chart_study"], ["loc.bmu.study", "Do_action.bmu.take_papers"],
	["loc.bmu.study", "+Do_action.bmu.disarm_needle", "+Do_action.bmu.search_box"], ["loc.bmu.study", "+Do_action.bmu.pick_lock", "+Do_action.bmu.force_box"], ["loc.bmu.study", "+COLLECT"], ["loc.bmu.pens", "+Do_action.bmu.attack_pens"], ["loc.bmu.pens", "Do_action.bmu.chart_pens"], ["loc.bmu.pens", "+COLLECT"],
	["loc.bmu.chapel", "Talk_actor.bmu.sefton"], ["loc.bmu.chapel", "LOYALISTS"], ["loc.bmu.chapel", "Do_action.bmu.chart_chapel"], ILVAREN, ["loc.bmu.gate", "Do_action.bmu.report_full"], ["loc.bmu.gate", "Do_action.bmu.deliver_papers"]]
const LOWER := [ILVAREN, ["loc.bmu.gate", "Do_action.bmu2.ask_seal"], ["loc.bmu.gate", "Do_action.bmu2.accept_commission"], MARA, ["loc.bm.temple", "Do_action.bmu.buy_potion"], ["loc.bmu2.descent", "Do_action.bmu2.chart_descent"], ["loc.bmu2.hall", "+Do_action.bmu2.attack_hall"], ["loc.bmu2.hall", "Do_action.bmu2.chart_hall"],
	["loc.bmu2.hall", "+Do_action.bmu2.wedge_darts_hall", "+Do_action.bmu2.plug_darts_hall", "+Do_action.bmu2.search_darts_hall"], ["loc.bmu2.archive", "Do_action.bmu2.chart_archive"], ["loc.bmu2.archive", "Do_action.bmu2.take_ledger_first", "Do_action.bmu2.take_ledger_again"],
	["loc.bmu2.archive", "+Do_action.bmu2.pick_coffer", "+Do_action.bmu2.force_coffer"], ["loc.bmu2.archive", "+COLLECT"], ["loc.bmu2.ring", "+Do_action.bmu2.attack_ring"], ["loc.bmu2.ring", "Do_action.bmu2.chart_ring"], ["loc.bmu2.ring", "Do_action.bmu2.take_notes_first", "Do_action.bmu2.take_notes_again"],
	["loc.bmu2.cistern", "+Do_action.bmu2.attack_cistern"], ["loc.bmu2.cistern", "Do_action.bmu2.chart_cistern"], ["loc.bmu2.castellan", "+Do_action.bmu2.attack_castellan"], ["loc.bmu2.castellan", "Do_action.bmu2.chart_castellan"],
	["loc.bmu2.workroom", "Do_action.bmu2.chart_workroom"], ["loc.bmu2.workroom", "+Do_action.bmu2.pick_chest", "+Do_action.bmu2.force_chest"], ["loc.bmu2.workroom", "+COLLECT"],
	ILVAREN, ["loc.bmu.gate", "Do_action.bmu2.report_full"], ["loc.bmu.gate", "Do_action.bmu2.deliver_ledger"], ["loc.bmu.gate", "Do_action.bmu2.deliver_notes"]]
## The one place with a room map: walk, cast there, fight, and break the cabinet.  Only a fighter, a sorcerer, a cleric and a rogue of level 3 to 5 are let in by the server.
const GARDEN := [ILVAREN, ["loc.bmu.gate", "Do_action.bmb.survey.accept"], ["loc.bmu.gate", "Do_action.bmu.leave_gate"], ["loc.bmb.herbarium", "+ROOM"], ["loc.bmb.herbarium", "+CAST"], ["loc.bmb.herbarium", "+Do_action.bmb.herbarium.attack"], ["loc.bmb.herbarium", "+ROOM"], ["loc.bmb.herbarium", "+CAST"]]
const TWO_HANDS := ["greatsword", "greataxe", "maul", "longbow", "shortbow", "glaive", "halberd", "pike", "heavy_crossbow", "light_crossbow"]
const WEB := "action.bmb.web.attack"
const DONE := {"quest.bm.survey" = "full", "quest.bmu.chart" = "full", "quest.bmu2.chart" = "full"}
var until := ""
var saved := false      ## --resume saved
var bare := false      ## --resume first
var back_in := false      ## --resume live
var here := ""
var rounds := {}      ## how often a goal was tried
var fights := 0
var _walked := 0
var _room := 0
var _stuck := 0
var _seen := {}
var _tried := {}

func _init(p_: Autoplay, args: Dictionary) -> void:
	super(p_, args)
	goals = GARDEN if route == "room" else LIGHTHOUSE + UPPER + LOWER
	back_in = args.get("resume", "") == "live"
	bare = args.get("resume", "") == "first" or back_in and not FileAccess.file_exists(note)
	if bare: resumes = true
	until = args.get("until", "")
	for i in goals.size(): if args.get("goal", "-") in str(goals[i]) and at == 0: at = i
	saved = args.get("resume", "") == "saved"

func _place(s: Dictionary) -> String: return s.campaign.view.location

func load_name(m: Menus) -> String:
	var id: String = p.game.args.get("expedition", m.expeditions[0].id) if bare else (JSON.parse_string(FileAccess.get_file_as_string(note)) as Dictionary).id
	if saved: return "Manual_" + m.manual[0].id
	if p._top().find_child(("Expedition_" + id).validate_node_name(), true, false) == null:      # broken off in a fight: go on with it (--resume live), or back before it
		for way: String in ["Live_", "Before_"] if back_in else ["Before_", "Live_"]:
			if p._top().find_child((way + id).validate_node_name(), true, false): return way + id
	return "Expedition_" + id

func _button(name_: String) -> Button:
	for b: Button in battle.hud.root.find_children(name_.validate_node_name(), "Button", true, false): if b.is_visible_in_tree() and not b.disabled: return b
	return null

func _press(name_: String, expects := true) -> bool:
	choices += 1
	print("  chooses ", name_)
	if expects: p._expect(name_)
	if await p.press(name_): return true
	p._fault("no button for " + name_)
	return false

## One thing between two fights, or in the room map, or in a round outside a fight.
func next(s: Dictionary) -> void:
	var c: Dictionary = s.campaign
	var h := battle.hud
	if p.game.args.has("record"):
		var f := FileAccess.open(p.game.args.record, FileAccess.READ_WRITE if FileAccess.file_exists(p.game.args.record) else FileAccess.WRITE)
		f.seek_end()
		f.store_line(JSON.stringify({campaign = Link.whole(c), room = Link.whole(s.get("room", {}))}))
	if resumes:
		resumes = false
		if not bare: _compare(s)
		elif route == "room" and _place(s) == GARDEN[-1][0]: at = 3      # is there already
	if s.arena == "room":
		if Link.loads(s): return
		await _in_room(s)
		return
	if s.arena == "object_round":
		await _strikes(s)
		return
	if s.arena == "quiet_cast":
		await _casts(s)
		return
	var v: Dictionary = c.view
	if v.location != here:
		here = v.location
		print("== %s, day %d, %s gp, %s" % [v.name.text, District._day(v), v.currency_gp, ", ".join(c.party.map(func(x: Dictionary) -> String: return "%s %d/%d" % [x.record.name, x.unit.hp, x.unit.hp_max]))])
	await p.shot("place_" + here.trim_prefix("loc."), .7)
	if h.camp.sure.visible:
		p._fault("a question is left open: " + h.camp.sure.text)
		await p.press("SureNo")
		return
	if v.mode == "defeated":
		await p.shot("defeated", .2)
		await _press("Recover")
		return
	if v.get("pending_check") is Dictionary:
		await p.shot("check", .2)
		await _press("Check_use" if _button("Check_use") else "Check_skip")
		return
	if v.get("document") is Dictionary:
		await p.shot("document", .2)
		await _press("CloseDocument")
		return
	if await _risen(s): return
	if stop_at and choices >= stop_at and v.get("dialogue_actor") == null or stop_at and choices >= stop_at + 20:
		await _leave()
		return
	if v.actions.any(func(a: Dictionary) -> bool: return a.id == WEB) and _button("RoomMap") and rounds.get(WEB, 0) < 40:      # nobody may leave while one of them is still stuck in a web
		rounds[WEB] = rounds.get(WEB, 0) + 1
		await _press("RoomMap", false)
		return
	if await _care(s): return
	if await _aside(s): return
	if at >= goals.size() or until and at > 0 and goals[at - 1][0] == until and goals[at][0] != until:
		await _end(s)
		return
	var g: Array = goals[at]
	if here != g[0]:
		if not await _go(c, g[0]):
			p._fault("no way from %s to %s" % [here, g[0]])
			p._finish(2)
		return
	for id: String in g.slice(1):
		var again := id.begins_with("+")
		id = id.trim_prefix("+")
		if await _special(id, s): return
		if not _button(id): continue
		var k := "%d %s" % [at, id]
		rounds[k] = rounds.get(k, 0) + 1
		if rounds[k] > (30 if again else 1): continue
		if "attack_" in id: fights += 1
		_dead_before = dead.duplicate()
		_at_before = at
		if not again: at += 1
		var act: Array = v.actions.filter(func(a: Dictionary) -> bool: return "Do_" + a.id == id)
		if act and act[0].get("hero_required", false):      # the rogue first; if the server refuses it, the next one
			var able: Array = c.eligible_heroes.duplicate()
			able.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _class_of(c, a.id) == "rogue" and _class_of(c, b.id) != "rogue")
			var who: Dictionary = able[(rounds[k] - 1) % able.size()]
			if h.story.acting(c) != who.id and _button("Acting_" + who.id):
				print("  lets %s do it" % who.name)
				if not await p.press("Acting_" + who.id): p._fault("%s cannot be chosen to act" % who.name)
				await p.get_tree().process_frame
				if h.story.acting(c) != who.id: p._fault("%s does not act" % who.name)
		var asks: bool = v.actions.any(func(a: Dictionary) -> bool: return "Do_" + a.id == id and a.get("confirmation") is Dictionary)
		await _press(id, not asks)
		if asks: await _confirms(id)
		return
	at += 1

## The question before something that cannot be undone: once it is taken back first.
func _confirms(what_: String) -> void:
	await p.get_tree().process_frame
	if not battle.hud.camp.sure.visible:
		p._fault("no question before " + what_)
		return
	await p.shot("sure_" + what_.get_slice(".", 2), .1)
	if _first("think again"):
		var was: int = battle.state.state_revision
		if p.keys: await p.key(KEY_ESCAPE)
		else: await p.press("SureNo")
		if battle.hud.camp.sure.visible or battle.state.state_revision != was: p._fault("the question cannot be taken back")
		await p.press(what_)
		await p.get_tree().process_frame
	p._expect(what_)
	if not await p.press("SureYes"): p._fault("cannot confirm " + what_)

static func _class_of(c: Dictionary, id: String) -> String:
	for x: Dictionary in c.party: if x.unit.id == id: return x.record.class_id
	return ""

func _special(id: String, s: Dictionary) -> bool:
	var c: Dictionary = s.campaign
	match id:
		"SCAVENGERS":
			at += 1
			if _button("Do_action.bm.attack_scavengers") and route == "fights":
				fights += 1
				await _press("Do_action.bm.attack_scavengers", false)
				await _confirms("Do_action.bm.attack_scavengers")
			elif _button("Do_action.bm.agree_scavengers"): await _press("Do_action.bm.agree_scavengers")
			else: return false
			return true
		"LOYALISTS":
			at += 1
			if _button("Do_action.bmu.attack_loyalists") and route == "fights":
				fights += 1
				await _press("Do_action.bmu.attack_loyalists", false)
				await _confirms("Do_action.bmu.attack_loyalists")
			else: await _press("Do_action.bmu.let_leave")
			return true
		"COLLECT": return await _collects(s)
		"ROOM":
			if not _button("RoomMap") or not _first("room %d" % at): return false
			_walked = 0
			if not await p.press("RoomMap"): p._fault("the room map does not open")
			return true
		"CAST":
			for x: Dictionary in Clicks.list(c, "services"): if x.intent.type == "quiet_cast_begin" and x.enabled and _first("cast %s %d" % [x.id, at]):
				if not battle.hud.camp.supplies.visible: await p.press("Open_Supplies & rest")
				await p.get_tree().process_frame
				await _press("Serve_" + x.id)
				return true
		"TRADE": return await _trades(s)
	return false

## Everything that lies here: containers, things of a commission, caches, what the fallen have left.
func _collects(s: Dictionary) -> bool:
	var c: Dictionary = s.campaign
	for b: Dictionary in c.view.containers: if _first("take %s %d" % [b.id, c.revision]):
		await _press("Take_" + b.id)
		return true
	for a: Dictionary in c.view.actions: if "search" in a.id or "inspect" in a.id or "collect" in a.id or "take" in a.id or "pickup" in a.id: if _first("collect " + a.id):
		await _press("Do_" + a.id)
		return true
	var wants := []
	for x: Dictionary in c.caches: if x.can_collect and not x.collected: wants.append("Cache_" + x.id)
	for x: Dictionary in c.salvage: for i: Dictionary in x.items: if _seen.get("salvage", 0) < 2:
		wants.append("Salvage_%s_%s" % [x.encounter, i.id])
	if wants.is_empty(): return false
	if (wants[0] as String).begins_with("Salvage_"): _seen.salvage = _seen.get("salvage", 0) + 1
	if not battle.hud.camp.supplies.visible: await p.press("Open_Supplies & rest")
	await p.shot("collects", .2)
	await _press(wants[0])
	return true

## Buys what is useful below ground, and sells one thing.
func _trades(s: Dictionary) -> bool:
	var c: Dictionary = s.campaign
	var shop: Variant = c.view.get("shop")
	if not shop is Dictionary: return false
	var t := battle.hud.camp.trade
	if not t.visible:
		if _seen.get("trade", 0) > 3 or not await p.press("OpenTrade"): return false
		await p.shot("trade", .2)
		return true
	_seen.trade = _seen.get("trade", 0) + 1
	if _seen.trade == 1:
		for o: Dictionary in shop.offers: if "spike" in (o.id as String) and c.view.currency_gp >= o.price_gp:
			var second: Array = c.eligible_heroes
			if second.size() > 1:
				await p.press("Buyer_" + second[1].id)
				await p.get_tree().process_frame
			await _press("Buy_" + o.id)
			return true
	if _seen.trade == 2 and shop.sales:
		var x: Dictionary = shop.sales[0]
		await _press("Sell_%s_%s_%s" % [x.hero, x.item, x.get("quality")])
		return true
	await _closes(t)
	return true

## For whoever holds one, or has a hand free.
func _buys_torches(c: Dictionary) -> bool:
	var t := battle.hud.camp.trade
	if not t.visible:
		if not await p.press("OpenTrade"): return false
		return true
	var who := ""
	for r: Dictionary in c.equipment:
		var set_: Dictionary = r.equipped.weapon_sets[int(r.equipped.active_set)]
		if c.eligible_heroes.any(func(h: Dictionary) -> bool: return h.id == r.id) and (set_.off_hand == "torch" or who == "" and not set_.off_hand and not set_.main_hand in TWO_HANDS): who = r.id
	if not who and c.eligible_heroes: who = c.eligible_heroes[0].id      # only somebody with a two-handed weapon is left
	if who and _button("Buyer_" + who): await p.press("Buyer_" + who)
	await p.get_tree().process_frame
	_seen.torches = _seen.get("torches", 0) + 1
	_seen.erase("holds %s %d" % [who, District._day(c.view)])
	return await _press("Buy_torches_5")

func _closes(sheet: Sheet) -> void:
	if p.keys: await p.key(KEY_ESCAPE)
	else: await p.press("Close" + sheet.part.name)
	if sheet.visible:
		p._fault("%s does not close" % sheet.name)
		sheet.close()

func _service(c: Dictionary, kind: Callable) -> Dictionary:
	for x: Dictionary in Clicks.list(c, "services"): if x.enabled and kind.call(x): return x
	return {}

## Light, healing and rest, whatever is needed first.
func _care(s: Dictionary) -> bool:
	var c: Dictionary = s.campaign
	var sheet := battle.hud.camp.supplies
	var lit: bool = c.party.any(func(x: Dictionary) -> bool:
		var l: Variant = x.record.get("light_state")
		return l is Dictionary and l.get("lit") != null)
	var x := {}
	if not lit:
		x = _service(c, func(y: Dictionary) -> bool: return y.intent.type == "light" and y.intent.operation == "ignite")
		if not x: x = _service(c, func(y: Dictionary) -> bool: return y.intent.type == "light" and y.intent.operation == "unpack" and not _seen.has(y.id))
		if x: _seen[x.id] = true
		elif await _takes_light(c): return true
		elif c.view.currency_gp >= 1 and _seen.get("torches", 0) < 6 and at > goals.find(LOWER[0]) and route != "room":      # all burned down: new ones from the shop
			if c.view.get("shop") is Dictionary: return await _buys_torches(c)
			if c.view.get("dialogue_actor") == null: return await _go(c, "loc.bmu.dax")
	var alive: Array = c.party.filter(func(y: Dictionary) -> bool: return not y.unit.get("dead", false))
	if not x: x = _service(c, func(y: Dictionary) -> bool: return y.intent.type == "heal" and alive.any(func(z: Dictionary) -> bool: return z.unit.id == y.intent.target and z.unit.hp < z.unit.hp_max * .5))
	var hurt: bool = alive.any(func(y: Dictionary) -> bool: return y.unit.hp < y.unit.hp_max * .75 or y.unit.get("hp_max_reduction", 0) > 0) or _tired
	if not x and hurt:
		x = _service(c, func(y: Dictionary) -> bool: return y.intent.type == "rest" and y.intent.get("kind") == "long")
		if x:
			_tired = false
			rests += 1
			_short = 0
	var may_go: bool = here in BEDS or c.view.exits.size() > 0
	if not x and hurt and c.rest.short_rest_heroes: x = _service(c, func(y: Dictionary) -> bool: return y.intent.type in ["hit_die", "finish_rest"] and (y.intent.type == "finish_rest" or alive.any(func(z: Dictionary) -> bool: return z.unit.id == y.intent.hero and z.unit.hp < z.unit.hp_max)))
	if not x and c.rest.short_rest_heroes: x = _service(c, func(y: Dictionary) -> bool: return y.intent.type == "finish_rest")
	if not x and hurt and _short < 1 and not here in BEDS:
		x = _service(c, func(y: Dictionary) -> bool: return y.intent.type == "rest" and y.intent.get("kind") == "short")
		if x: _short += 1
	if x:
		for other: Sheet in [battle.hud.gear, battle.hud.camp.trade, battle.hud.camp.commissions, battle.hud.camp.spells, battle.hud.camp.regions, battle.hud.camp.who]: if other.visible:
			await _closes(other)
			return true
		if not sheet.visible:
			if not await p.press("Open_Supplies & rest"): return false
			await p.get_tree().process_frame
			await p.shot("supplies_" + x.intent.type, .2)
		await _press("Serve_" + x.id)
		return true
	if sheet.visible:
		await _closes(sheet)
		return true
	if hurt and may_go and rests < 14 and not here in BEDS and c.view.get("dialogue_actor") == null:
		return await _go(c, "loc.bm.inn")
	return false
var _tired := false

## A torch burns only in a hand: whoever has one free takes it, or else the last hero.
func _takes_light(c: Dictionary) -> bool:
	var g := battle.hud.gear
	var best := {}
	for r: Dictionary in c.equipment:
		var set_: Dictionary = r.equipped.weapon_sets[int(r.equipped.active_set)]
		if set_.off_hand in ["torch", "lamp", "hooded_lantern"] or not c.eligible_heroes.any(func(h: Dictionary) -> bool: return h.id == r.id): continue
		if set_.main_hand in TWO_HANDS and r.equipped.weapon_sets[1 - int(r.equipped.active_set)].off_hand in ["torch", "lamp", "hooded_lantern"] and not _seen.has("switched %s %d" % [r.id, District._day(c.view)]): best = {hero = r.id, switch = 1 - int(r.equipped.active_set), free = 9}
		for o: Dictionary in r.options.off_hand:
			if not o.id in ["torch", "lamp", "hooded_lantern"] or _seen.has("holds %s %d" % [r.id, District._day(c.view)]): continue
			var free := 0 if set_.off_hand else 1 if set_.main_hand in TWO_HANDS else 2
			if free == 1:      # into the other set of weapons, and then that one is taken up
				var other := 1 - int(r.equipped.active_set)
				if not r.equipped.weapon_sets[other].main_hand in TWO_HANDS and (best.is_empty() or best.free < 1): best = {hero = r.id, item = o.id, set = other, free = 1}
				continue
			if route == "room" and "fly" in Clicks.list(c.party.filter(func(x: Dictionary) -> bool: return x.unit.id == r.id)[0].unit, "granted_abilities"): free = -1      # needs the hand for a spell
			if best.is_empty() or free > best.free: best = {hero = r.id, item = o.id, set = int(r.equipped.active_set), free = free}
	if best.is_empty():
		if g.visible: await _closes(g)
		return false
	if not g.visible:
		await _clears()
		if not await p.press("Open_Equipment & carried items"): return false
		await p.get_tree().process_frame
		return true
	if g.who != best.hero:
		if not await p.press("Bearer_" + best.hero): p._fault("no tab for a hero in the equipment")
		return true
	if best.has("switch"):
		_seen["switched %s %d" % [best.hero, District._day(c.view)]] = true
		if _button("Switch_%d" % best.switch):
			await _press("Switch_%d" % best.switch)
			return true
		p._fault("the other set of weapons cannot be taken up")
		return false
	for b: Node in g.find_children("Wear_*", "Button", true, false): if b.get_meta("sends") == "gear:equip:%s:off_hand:%s:%d" % [best.hero, best.item, best.set]:
		_seen["holds %s %d" % [best.hero, District._day(c.view)]] = true
		await p.shot("takes_light", .1)
		await _press(b.name)
		return true
	for b: Node in g.find_children("Slot_*off_hand*%d" % best.set, "Button", true, false): if best.hero in b.name and _first("slot %s %d" % [best.hero, choices]):
		await p.press(b.name)
		return true
	p._fault("a light cannot be taken in hand")
	_seen["holds %s %d" % [best.hero, District._day(c.view)]] = true
	return false

## The next step of the way: with the buttons, on the small map or on the large one.
func _go(c: Dictionary, to: String) -> bool:
	if c.view.location == to: return false
	var from := {c.view.location: ""}
	var line: Array = [c.view.location]
	while line:
		var l: String = line.pop_front()
		var beside: Array = (ROADS.get(l, []) as Array).duplicate()
		for k: String in ROADS: if l in ROADS[k]: beside.append(k)
		for x: String in beside: if not from.has(x):
			from[x] = l
			line.append(x)
	if not from.has(to): return false
	while from[to] != c.view.location: to = from[to]
	var way := {}
	for e: Dictionary in c.view.exits: if e.destination == to: way = e
	if way.is_empty(): return false
	await _clears()
	_trips += 1
	choices += 1
	var asks: bool = way.get("confirmation") is Dictionary
	var name_: String = "Go_" + way.id
	var large := _trips % 4 == 0
	if _trips % 2 == 0 and _button("Place_" + to):
		name_ = "Place_" + to
		if large:
			if not await p.press("ExpandMap"): p._fault("the large map does not open")
			await p.shot("large_map", .2)
			name_ = "LargePlace_" + to
	print("  goes to %s with %s" % [to, name_])
	if not asks: p._expect(name_)
	if not await p.press(name_):
		p._fault("no button for " + name_)
		return false
	if asks: await _confirms(name_)
	return true

## What a curious player does besides, each once.
func _aside(s: Dictionary) -> bool:
	var c: Dictionary = s.campaign
	var h := battle.hud
	if h.camp.supplies.visible or h.camp.trade.visible: return false
	for w: Array in [["Commissions", h.camp.commissions, 4], ["Utility spells", h.camp.spells, 6], ["Equipment & carried items", h.gear, 8], ["Regional arcs", h.camp.regions, 10]]:
		var sheet: Sheet = w[1]
		if sheet.visible:
			await _closes(sheet)
			return true
		if choices < w[2] or not _button("Open_" + w[0]) or not _first("open " + w[0]): continue
		if not await p.press("Open_" + w[0]) or not sheet.visible:
			p._fault("%s does not open" % w[0])
			return false
		await p.shot("sheet_" + sheet.name, .3)
		if w[0] == "Utility spells":
			var x := _service(c, func(y: Dictionary) -> bool: return y.intent.type == "utility_spell" and y.get("category") != "light" and y.intent.mode in ["cantrip", "ritual"] and not y.get("confirmation"))
			if x: await _press("Serve_" + x.id)
		if w[0] == "Regional arcs":
			for a: Dictionary in c.regional_arcs.available_arcs: if _button("Enter_" + a.id) and not Region.can_go(a.launch_intent): p._fault("%s can be entered" % a.title)
		return true
	if choices >= 9 and _first("hero"):
		if not await p.press("Portrait_" + c.party[0].unit.id) or not h.camp.who.visible: p._fault("the card of a hero does not open")
		await p.shot("sheet_hero", .3)
		return true
	if h.camp.who.visible:
		await _closes(h.camp.who)
		return true
	if choices >= 12 and _first("save"):
		await _menu_save()
		return true
	if _button("RoomMap") and _room < 1 and route != "room" and not c.view.get("shop"):
		_room += 1
		_walked = 0
		p._expect("nothing")
		p._hope = {}
		if not await p.press("RoomMap"): p._fault("the room map does not open")
		return true
	return false

func _menu_save() -> void:
	if not await p.press("StoryMenu"): p._fault("no way to the menu")
	await p.get_tree().process_frame
	if not p.game.menus.visible: p._fault("the menu does not open")
	wants_save = true
var wants_save := false

## In the menu, before going on: a save with a name.
func in_menu(m: Menus) -> bool:
	if m.screen == "load" and p.game.args.has("autosave") and _first("autosave"):      # keep fights while they last, or no longer
		var id: String = p.game.args.get("expedition", m.expeditions[0].id)
		var on: bool = p.game.args.autosave == "on"
		if HeroDraft.by_id(m.expeditions, id).live_combat_autosave != on and not await p.press("Autosave_" + id): p._fault("autosave cannot be switched")
		for i in 900:
			await p.get_tree().process_frame
			if not m.busy: break
		if HeroDraft.by_id(m.expeditions, id).live_combat_autosave != on: p._fault("autosave is not " + p.game.args.autosave)
		else: print("campaign: autosave in fights is " + p.game.args.autosave)
		await p.shot("menu_autosave_" + p.game.args.autosave, .2)
		return true
	if not wants_save: return false
	if m.screen == "menu":
		if not await p.press("SaveGame"): p._fault("the menu offers no save")
	elif m.screen == "save":
		if m._saved:
			print("  saved as ", m._saved)
			await p.shot("menu_saved", .1)
			wants_save = false
			if p.keys: await p.key(KEY_ESCAPE)
			else: await p.press("Back")
		elif m._save_name == "": await p._type("SaveName", "Before %d" % choices)
		else: await p.press("SaveNow")
	return true

func _in_room(s: Dictionary) -> void:
	var w := battle.hud.walk
	await p.shot("room", .8)
	if s.get("pending_decision") is Dictionary:
		await p.shot("room_question", .1)
		await p.press("Option_0")
		return
	if s.walk.get("pending") != null: return
	if s.campaign.view.actions.any(func(a: Dictionary) -> bool: return a.id == WEB):
		await _frees(s)
		return
	_stuck += 1
	if _walked == 0 and s.walk.heroes.size() > 1 and _first("other walker"):
		var other: Array = s.walk.heroes.filter(func(id: String) -> bool: return id != s.walk.hero)
		await p.press("Walker_" + other[0])
		return
	if _walked < 3 and _stuck < 14:
		var far := {}
		var best := -1.0
		for d: Dictionary in s.walk.destinations:
			if Walk.level(d.target) != w.layer: continue
			var u := Clicks.me(s)
			var n: float = absf(d.target.x - u.position.x) + absf(d.target.y - u.position.y)
			if n > best and Clicks.unit_on(s, d.target.x, d.target.y).is_empty():
				best = n
				far = d.target
		if w.tile:
			await p.shot("room_chosen", .2)
			_walked += 1
			await _press("WalkNow")
			for i in 3000:      # the server thinks for some seconds before the hero sets out
				await p.get_tree().process_frame
				if battle.may_stop or i > 20 and p.game.link.waits() == 0 and not battle.acting: break
			if battle.may_stop and _walked == 2:      # once the hero is stopped on the way
				await p.shot("room_walking")
				p._hope = {}
				if p.keys: await p.key(KEY_ESCAPE)
				else: await p.press("CancelMove")
			return
		if far and await p.tile(int(far.x), int(far.y)): return
	var things: Array = s.units.filter(func(u: Dictionary) -> bool: return u.kind == "authored_object")
	if things and not _seen.has("strike") and w.find_children("Strike_*", "Button", true, false).is_empty():      # to the cabinet: whoever is nearest, then beside it
		var to: Dictionary = things[0].position
		var far_from := func(at_: Dictionary) -> float: return maxf(absf(at_.x - to.x), absf(at_.y - to.y))
		var by: Array = s.walk.heroes.duplicate()
		by.sort_custom(func(a: String, b: String) -> bool: return far_from.call(Clicks.unit(s, a).position) < far_from.call(Clicks.unit(s, b).position))
		if by[0] != s.walk.hero and _first("nearest walker"):
			await p.press("Walker_" + by[0])
			return
		var near: Array = s.walk.destinations.filter(func(d: Dictionary) -> bool: return Walk.level(d.target) == w.layer and far_from.call(d.target) <= 1 and Clicks.unit_on(s, d.target.x, d.target.y).is_empty())
		if w.tile and _once.has("beside"):
			await _press("WalkNow")
			return
		if near and _first("beside"): for d: Dictionary in near: if await p.tile(int(d.target.x), int(d.target.y)): return
	for b: Node in w.find_children("Strike_*", "Button", true, false): if _first("strike"):
		await p.shot("strike", .2)
		await _press(b.name, false)
		await p.get_tree().process_frame
		if _button("StrikeYes"):
			p._expect("StrikeYes")
			await p.press("StrikeYes")
		return
	_stuck = 0
	if not await p.press("RoomBack"): p._fault("the room map does not close")

## Somebody is stuck in a web after the fight with the spiders: whoever can reach it strikes, the others go there first.
func _frees(s: Dictionary) -> void:
	var w := battle.hud.walk
	for b: Node in w.find_children("Strike_*web*", "Button", true, false):
		print("  strikes the web")
		await p.shot("strike_web", .2)
		await _press(b.name, false)
		return
	for b: Node in w.find_children("Web_*", "Button", true, false):
		print("  goes to the web")
		await p.shot("web_approach", .2)
		await _press(b.name)
		return
	var near: Array = s.walk.destinations.filter(func(d: Dictionary) -> bool: return Walk.level(d.target) == w.layer and Clicks.list(d, "web_approaches") and Clicks.unit_on(s, d.target.x, d.target.y).is_empty())
	if near and _tried.get(s.walk.hero, 0) < 3:
		_tried[s.walk.hero] = _tried.get(s.walk.hero, 0) + 1
		if await p.tile(int(near[0].target.x), int(near[0].target.y)): return
	var others: Array = s.walk.heroes.filter(func(id: String) -> bool: return not _tried.has(id) and id != s.walk.hero)
	_tried[s.walk.hero] = 9
	if others:
		await p.press("Walker_" + others[0])
		return
	_tried.clear()
	p._fault("nobody gets to the web")
	await p.press("RoomBack")

func _strikes(s: Dictionary) -> void:
	await p.shot("object_round", .3)
	if s.get("pending_decision") is Dictionary:
		await p.press("Option_0")
		return
	if s.campaign.object_round.can_finish: await _press("RoundFinish")

func _casts(s: Dictionary) -> void:
	await p.shot("quiet_cast", .3)
	if s.get("pending_decision") is Dictionary:
		await p.press("Option_0")
		return
	var aims: Array = Clicks.list(s, "attackable_unit_ids")
	if s.get("armed_action_id") and aims and _first("aim %d" % s.campaign.revision):
		var u := Clicks.unit(s, aims[0].unit_id)
		if aims[0].get("heal_formula"): for a: Dictionary in aims:      # who needs it most
			var other := Clicks.unit(s, a.unit_id)
			if other.controller == "player" and (u.controller != "player" or other.hp - other.hp_max < u.hp - u.hp_max): u = other
		if await p.tile(int(u.position.x), int(u.position.y)): return
	if s.get("armed_action_id") and await p.press("Confirm"): return
	await _press("RoundFinish" if _button("RoundFinish") else "RoundCancel")

func _risen(s: Dictionary) -> bool:
	var was: Dictionary = s.duplicate()
	was.world = {quests = []}
	return await super(was)

## Everybody who has fallen or is badly hurt is helped, the living dead are turned away, spells are thrown from afar and nobody who throws them walks into the enemies.  Returns whether something was done.
const FIRST := ["stand", "retrieve_weapon", "innate_sorcery"]
const THROWN := ["magic_missile", "guiding_bolt", "fire_bolt", "sacred_flame"]
func turn(s: Dictionary, me: Dictionary, foes: Array) -> bool:
	var may := func(id: String) -> bool: return s.combat_actions.any(func(a: Dictionary) -> bool: return a.id == id and a.enabled)
	var aims: Array = s.attackable_unit_ids
	var ready_: Variant = s.get("armed_action_id")
	var low := {}
	for u: Dictionary in s.units: if u.controller == "player" and not u.get("dead", false) and u.hp <= u.hp_max / 2.0 and (low.is_empty() or u.hp < low.hp): low = u
	if ready_ in p.HEALS:
		if low and aims.any(func(a: Dictionary) -> bool: return a.unit_id == low.id) and p._once("help " + low.id):
			print("  helps ", low.name)
			return await p.tile(int(low.position.x), int(low.position.y))
		return await p.press("CancelAim")
	if ready_ == "turn_undead": return p._once("turns") and await p.press("Confirm")
	if ready_ != null: return false
	if _button("FoldGoods") and not _seen.has("goods"):      # light and supplies during a fight: opened once, and the first that may be used is used
		_seen.goods = true
		await p.press("FoldGoods")
		await p.shot("battle_supplies", .2)
		for b: Node in battle.hud.corner.find_children("Serve_*", "Button", true, false): if not (b as Button).disabled:
			print("  uses in the fight: ", (b as Button).text if (b as Button).text else String(b.name))
			await p.press(b.name)
			for i in 600:
				await p.get_tree().process_frame
				if i > 10 and p.game.link.waits() == 0 and not battle.acting: break
			await p.shot("battle_supplies_used", .3)
			break
		if _button("FoldGoods"): await p.press("FoldGoods")
		return true
	for id: String in FIRST: if may.call(id) and not id in me.conditions and p._once(id): if await p._use(s, id): return true
	if may.call("second_wind") and me.hp <= me.hp_max * .6 and p._once("second_wind"): if await p._use(s, "second_wind"): return true
	if low: for id: String in p.HEALS: if may.call(id) and p._once("arm " + id): if await p._use(s, id): return true
	if may.call("turn_undead"):
		var within := func(at_: Dictionary) -> int: return foes.filter(func(f: Dictionary) -> bool: return p._apart(f.position, at_) <= 6 and not "turn_undead" in f.conditions).size()
		var here_: int = within.call(me.position)
		if here_ < 4 and s.reachable_tiles and p._once("forward"):
			var to := {}
			for t: Dictionary in s.reachable_tiles: if to.is_empty() or within.call(t) > within.call(to) or within.call(t) == within.call(to) and p._apart(t, me.position) < p._apart(to, me.position): to = t
			if within.call(to) > here_:
				print("  walks to %d,%d, for the undead" % [to.x, to.y])
				if await p.tile(int(to.x), int(to.y)): return true
		if here_ >= 2 and p._once("turn"): if await p._use(s, "turn_undead"): return true
	for id: String in THROWN: if may.call(id) and p._once("arm " + id): if await p._use(s, id): return true
	if may.call("action_surge") and not me.action_available and foes.any(func(f: Dictionary) -> bool: return p._apart(f.position, me.position) <= 1) and p._once("surge"):
		for k: String in p._done.keys(): if k.begins_with("strike"): p._done.erase(k)
		if await p._use(s, "action_surge"): return true
	return false

func fight(s: Dictionary) -> void:
	_tired = true
	for u: Dictionary in s.units: if u.controller == "player" and u.get("dead", false) and not dead.has(u.id):
		dead[u.id] = u.name
		print("  dead: ", u.name)
	if s.round_number > 80 and _first("endless"):
		p._fault("the fight does not end: round %d" % s.round_number)
		p._finish(2)

func _end(s: Dictionary) -> void:
	var c: Dictionary = s.campaign
	print("campaign: at %s, day %d, %s gp; %d choices, %d rests, %d times lost, %d new levels" % [c.view.name.text, District._day(c.view), c.view.currency_gp, choices, rests, lost, levels])
	for x: Dictionary in c.party: print("   %s, level %d, %d XP, %d/%d HP%s" % [x.record.name, x.record.class_level, x.record.xp, x.unit.hp, x.unit.hp_max, ", dead" if x.unit.get("dead", false) else ""])
	for q: Dictionary in c.view.quests:
		print("   %s: %s" % [q.title.text, q.status])
		if not until and DONE.has(q.id) and q.status != DONE[q.id]: p._fault("%s is %s" % [q.id, q.status])
	await p.shot("ending", .8)
	p._ends.append("blackmarsh %s" % ("until " + until if until else "to the end"))
	p._finish(0)

func _clears() -> void:
	var c := battle.hud.camp
	for sheet: Sheet in [c.supplies, c.spells, c.commissions, c.trade, battle.hud.gear]: if sheet.visible: await _closes(sheet)

func _what_counts(s: Dictionary) -> Dictionary:
	var c: Dictionary = JSON.parse_string(JSON.stringify(Link.whole(s.campaign)))
	for k: String in ["id", "party_id", "session_instance", "state_revision", "revision", "notice"]: c.erase(k)
	c.view.erase("revision")
	c.view.erase("messages")
	return c

func _leave() -> void:
	if not saved and _first("leave"):
		await _clears()
		await _menu_save()
		return
	var f := FileAccess.open(note, FileAccess.WRITE)
	f.store_string(JSON.stringify({id = battle.state.campaign.id, state = _what_counts(battle.state), at = at, once = _once, rests = rests, seen = _seen, rounds = rounds, choices = choices, dead = dead}))
	f.close()
	print("campaign: left at %s after %d choices" % [_place(battle.state), choices])
	p._ends.append("blackmarsh left")
	p._finish(0)

func _compare(s: Dictionary) -> void:
	var was: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(note))
	at = int(was.at)
	_once = was.once
	rests = int(was.rests)
	_seen = was.seen
	rounds = was.rounds
	choices = int(was.choices)
	dead = was.dead
	stop_at = 0 if stop_at <= choices else stop_at
	if back_in: return      # the note is older than the fight that has just been played to its end
	var other: Array[String] = []
	_differ("", was.state, _what_counts(s), other)
	print("campaign: loaded at %s, %s" % [_place(s), "exactly as it was left" if other.is_empty() else "different: " + "; ".join(other)])
	for o in other: p._fault("not as it was left: " + o)
