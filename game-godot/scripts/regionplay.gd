class_name Regionplay extends Districtplay
## Plays a region of the Blackmarsh campaign for Autoplay: both parts, every fight, out to the castle to rest and back in.  It needs an expedition of the right level (tests/campaign_party.py), which it loads from the menu.
##   --play --menus --adventure blackmarsh_opening --region borders --resume first --data folder
##   ... --goal combat_jellies      begins with that goal, if the party is there already
##   ... --stop-at 9      saves after so many choices, notes the state and closes the game;  --resume loads it, compares and plays on
##   ... --part 2 --goal accept_sigrun      enters the second part from the castle, without the first one
##   ... --part 1      ends before the second part
##   ... --route quick      settles by itself what the server offers to settle without a fight
## Where, and which buttons do: as in Districtplay.  NEXT: on to the second part.  HOME: to the castle and back.
const ROUTES := {borders = [["loc.bmb1.fishing_dock", "Arc_b1:accept_signal"], ["loc.bmb1.signal_tower", "Arc_b1:light_signal"], ["loc.bmb1.signal_tower", "+Arc_b1:combat_shore"], ["loc.bmb1.fishing_dock", "Arc_b1:settle_signal"],
	["loc.bmb1.inuacus_gate", "Arc_b1:hear_r10"], ["loc.bmb1.inuacus_gate", "Arc_b1:muster"], ["loc.bmb1.inuacus_hall", "Arc_b1:question_causari"], ["loc.bmb1.inuacus_hall", "Arc_b1:report_truth"],
	["loc.bmb1.blackoak_hall", "Arc_b1:accept_caravan"], ["loc.bmb1.blackoak_stores", "Arc_b1:buy:offer.alchemists_fire"], ["loc.bmb1.blackoak_gate", "HOME"],
	["loc.bmb1.caravan_wagons", "+Arc_b1:combat_troll_wagons", "Arc_b1:quick_troll_wagons"], ["loc.bmb1.caravan_wagons", "Arc_b1:ledger"], ["loc.bmb1.caravan_wagons", "Arc_b1:strongbox"],
	["loc.bmb1.caravan_hollow", "+Arc_b1:combat_prowlers", "Arc_b1:quick_prowlers"], ["loc.bmb1.caravan_hollow", "+Arc_b1:combat_carrion", "Arc_b1:drive_carrion"], ["loc.bmb1.blackoak_hall", "Arc_b1:settle_caravan"], ["", "NEXT"],
	["loc.bmb1.blackoak_hall", "Arc_b2:accept_sigrun"], ["loc.bmb2.march_ridge", "+Arc_b2:combat_s1", "Arc_b2:quick_s1"], ["loc.bmb2.march_baggage", "+Arc_b2:combat_s2", "Arc_b2:sabotage_s2"], ["loc.bmb2.march_command", "+Arc_b2:combat_s3", "Arc_b2:parley_s3"],
	["loc.bmb1.blackoak_gate", "Arc_b2:palisade"], ["loc.bmb1.blackoak_hall", "Arc_b2:settle_sigrun"], ["loc.bmb2.keep_portico", "Arc_b2:plaque"], ["loc.bmb2.keep_alembic_wing", "+Arc_b2:combat_jellies", "Arc_b2:quick_jellies"],
	["loc.bmb2.keep_great_hall", "+Arc_b2:combat_pudding", "Arc_b2:quick_pudding"], ["loc.bmb2.keep_great_hall", "+MEND"], ["loc.bmb1.blackoak_hall", "Arc_b2:settle_ooze"],
	["loc.bmb2.jorvik_market", "Arc_b2:inspect_market"], ["loc.bmb2.jorvik_market", "Arc_b2:buy:offer.jorvik.oil_flask"], ["loc.bmb2.jorvik_manor", "+Arc_b2:combat_maracan", "+Arc_b2:accord"], ["loc.bmb2.jorvik_market", "Arc_b2:envoy"]]}
## Ways of a region: two places, and the journey between them; without one it is a few steps.
const WAYS_OF := {borders = [["loc.bm.harbor", "loc.bmb1.fishing_dock", "leg.bm.0913_to_0912"], ["loc.bm.harbor", "loc.bmb1.inuacus_gate", "leg.bm.0913_to_1113"], ["loc.bm.harbor", "loc.bmb1.blackoak_gate", "leg.bm.0913_to_0407"], ["loc.bmb1.blackoak_gate", "loc.bmb1.caravan_ridge", "leg.bm.0407_to_0702"],
	["loc.bmb1.fishing_dock", "loc.bmb1.signal_tower"], ["loc.bmb1.inuacus_gate", "loc.bmb1.inuacus_hall"], ["loc.bmb1.blackoak_gate", "loc.bmb1.blackoak_hall"], ["loc.bmb1.blackoak_gate", "loc.bmb1.blackoak_stores"], ["loc.bmb1.caravan_ridge", "loc.bmb1.caravan_wagons"], ["loc.bmb1.caravan_wagons", "loc.bmb1.caravan_hollow"],
	["loc.bmb1.blackoak_gate", "loc.bmb2.keep_portico", "leg.bm.0407_to_0309"], ["loc.bmb1.blackoak_gate", "loc.bmb2.march_ridge", "leg.bm.0407_to_0107"], ["loc.bm.harbor", "loc.bmb2.jorvik_gate", "leg.bm.0913_to_1316"],
	["loc.bmb2.keep_portico", "loc.bmb2.keep_alembic_wing"], ["loc.bmb2.keep_alembic_wing", "loc.bmb2.keep_great_hall"], ["loc.bmb2.march_ridge", "loc.bmb2.march_baggage"], ["loc.bmb2.march_baggage", "loc.bmb2.march_command"], ["loc.bmb2.jorvik_gate", "loc.bmb2.jorvik_market"], ["loc.bmb2.jorvik_market", "loc.bmb2.jorvik_manor"]]}
const NIGHT := {borders = "Arc_b1:rest_long"}
## Every fight of a region.
const FIGHTS := {borders = ["bmb1.shore_scouts", "bmb1.troll_wagon_pack", "bmb1.troll_prowlers", "bmb1.troll_carrion_pair", "bmb2.ochre_jellies", "bmb2.black_pudding", "bm.0107.vanguard", "bm.0107.supply_train", "bm.0107.sigrun_command", "bmb2.maracan_court"]}
const TRIES := 2      ## how often a fight is tried before the party settles it in another way, if there is one
var land := ""
var land_part := ""
var _fight := ""      ## the goal whose fight it is
var _hurt := false      ## since the last rest
var _rested := 0      ## nights in the open since the last fight
var _loads := false      ## back to the save from before the fight, in the menu

func _init(p_: Autoplay, args: Dictionary) -> void:
	super(p_, args)
	land = args.region
	land_part = args.get("part", "")
	goals = ROUTES[land]
	at = 0
	for i in goals.size(): if args.get("goal", "-") in str(goals[i]) and at == 0: at = i

## In a region the server lists spells, light and supplies as possible and refuses them all.
func known(text: String) -> bool: return text.begins_with("Return to Castle Blackmarsh from the active") or text == Link.CODES.finish_active_arc_combat_first

func _place(s: Dictionary) -> String:
	var r := Region.of(s.campaign)
	return r.location_id if r else super(s)

func next(s: Dictionary) -> void:
	var c: Dictionary = s.campaign
	if p.game.args.has("record"):
		var f := FileAccess.open(p.game.args.record, FileAccess.READ_WRITE if FileAccess.file_exists(p.game.args.record) else FileAccess.WRITE)
		f.seek_end()
		f.store_line(JSON.stringify({campaign = Link.whole(c), room = {}}))
	if resumes:
		resumes = false
		if not bare: _compare(s)
	if battle.hud.camp.sure.visible:
		p._fault("a question is left open: " + battle.hud.camp.sure.text)
		await p.press("SureNo")
		return
	if _place(s) != here:
		here = _place(s)
		print("== %s, day %d, %s gp, %s" % [here, District._day(c.view), c.view.currency_gp, ", ".join(c.party.map(func(x: Dictionary) -> String: return "%s %d/%d" % [x.record.name, x.unit.hp, x.unit.hp_max]))])
	await p.shot("place_" + here.trim_prefix("loc."), .7)
	if await _risen(s): return
	if Region.active(c) == "": await _in_castle(s)
	else: await _in_region(s)

## Between two journeys: healing and a bed, then back.
func _in_castle(s: Dictionary) -> void:
	var c: Dictionary = s.campaign
	if c.view.get("document") is Dictionary:
		await _press("CloseDocument")
		return
	if await _care(s): return
	_hurt = false
	await _clears()
	if not here in ["loc.bm.harbor", "loc.bmu.gate", "loc.bm.temple", "loc.bm.inn"] and await _go(c, "loc.bm.harbor"): return
	if c.view.get("dialogue_actor") != null:      # first out of a talk
		for a: Dictionary in c.view.actions: if "leave" in a.id:
			await _press("Do_" + a.id)
			return
	var way := ""
	for a: Dictionary in c.regional_arcs.available_arcs: if (a.launch_intent.method as String).trim_prefix("enter_") == land and (way == "" or a.started or land_part) and (land_part == "" or a.started or a.id.ends_with("slice" + land_part)): way = a.id
	if not battle.hud.camp.regions.visible:
		if not await p.press("Open_Regional arcs"): p._fault("the list of regions does not open")
		await p.shot("regions", .2)
		return
	for a: Dictionary in c.regional_arcs.available_arcs: if Region.can_go(a.launch_intent) != (_button("Enter_" + a.id) != null): p._fault("%s: can be entered is %s" % [a.title, _button("Enter_" + a.id) != null])
	await _press("Enter_" + way)

func _in_region(s: Dictionary) -> void:
	var c: Dictionary = s.campaign
	var r := Region.of(c)
	if _seen.has("left"):
		var other: Array[String] = []
		_differ("", _seen.left, _stays(r), other)
		_seen.erase("left")
		print("region: back in %s, %s" % [land, "as it was left" if other.is_empty() else "; ".join(other)])
		for o in other: p._fault("the region is not as it was left: " + o)
	var told := "".join(r.messages)
	if _seen.get("fighting", "") and ("Victory" in told or "Withdrew" in told or "Conceded" in told or "Defeated" in told):
		print("  fight %s: %s" % [_seen.fighting, " / ".join(r.messages).left(180)])
		if "Victory" in told: _seen["won " + _seen.fighting] = true
		_seen.erase("fighting")
		await p.shot("after_" + here.trim_prefix("loc."), .3)
		var down := fallen(c)
		if down and ("Victory" not in told or goals[_at_before].size() > 2):
			print("  unconscious for good: ", ", ".join(down))
			if "Victory" in told: rounds[_fight] = TRIES + 1      # won once is enough
			await _takes_back("StoryMenu")
			return
	if stop_at and choices >= stop_at:
		await _leave()
		return
	if await _reads(): return
	if await _aside(s): return
	if await _rests(s): return
	if at >= goals.size() or until and at > 0 and goals[at - 1][1] == until:
		await _end(s)
		return
	var g: Array = goals[at]
	if g[0] and here != g[0]:
		if not await _goes(g[0]):
			p._fault("no way from %s to %s" % [here, g[0]])
			p._finish(2)
		return
	for id: String in g.slice(1):
		var again := id.begins_with("+")
		id = id.trim_prefix("+")
		if id in ["NEXT", "HOME", "MEND"]:
			if await _special_way(id, r): return
			continue
		if not _button(id): continue
		var is_fight := "combat_" in id
		if is_fight and route == "quick" and g.size() > 2: continue
		var k := "%d %s" % [at, id]
		if is_fight and not rounds.has(k) and _first("saves " + k):
			await _menu_save()
			return
		if is_fight: _fight = k
		rounds[k] = rounds.get(k, 0) + 1
		if rounds[k] > (TRIES if again else 1): continue
		_dead_before = dead.duplicate()
		_at_before = at
		if is_fight: fights += 1
		if not again: at += 1
		await _press(id)
		return
	at += 1

## The pages of the ledger and the large map, each once.
func _reads() -> bool:
	var d := battle.hud.district
	for t: Array in d.region.tabs(): if _first("page " + t[0]):
		if not await p.press("Tab_" + t[0]) or d.region.tab != t[0]: p._fault("the page %s does not open" % t[1])
		await p.shot("page_" + t[0], .3)
		if t[0] == d.region.tabs()[-1][0]:
			if not await p.press("ExpandMap") or not battle.hud.large_map.visible: p._fault("the large map does not open")
			await p.shot("large_map", .3)
			await _closes(battle.hud.large_map)
		return true
	return false

func _rests(s: Dictionary) -> bool:
	var alive: Array = s.campaign.party.filter(func(y: Dictionary) -> bool: return not y.unit.get("dead", false))
	if not _hurt and not alive.any(func(y: Dictionary) -> bool: return y.unit.hp < y.unit.hp_max * .6): return false
	if _rested < 2 and _button(NIGHT.get(land, "")):
		_rested += 1
		rests += 1
		if _rested == 1: _hurt = false
		await _press(NIGHT[land])
		return true
	if rests > 30:
		_hurt = false
		return false
	await _home(Region.of(s.campaign))
	return true

## What has to be the same when the party comes back.
static func _stays(r: Dictionary) -> Dictionary: return JSON.parse_string(JSON.stringify({place = r.location_id, slice = r.slice, quests = r.quests, encounters = r.encounters, reputation = r.factions.map(func(f: Dictionary) -> Array: return [f.faction_id, f.reputation]), known = r.knowledge.size(), actions = r.actions.map(func(a: Dictionary) -> String: return a.id)}))

func _home(r: Dictionary) -> void:
	_seen.left = _stays(r)
	_tired = true      # sees to a bed there
	_rested = 0
	print("  goes to the castle to rest")
	await _press("Return")

func _special_way(id: String, r: Dictionary) -> bool:
	match id:
		"HOME":
			at += 1
			await _home(r)
			return true
		"NEXT":
			if land_part == "1":
				at = goals.size()
				return true
			at += 1
			if not _button("NextPart"): return false
			if not _seen.has("asked"):
				_seen.asked = true
				if not await p.press("NextPart"): p._fault("no way to the second part")
				await p.shot("next_part", .3)
				if not battle.hud.camp.sure.visible: p._fault("nothing is asked before the first part is left for good")
				await _closes_sure()
			if not await p.press("NextPart"): p._fault("the question cannot be asked again")
			p._expect("NextPart")
			if not await p.press("SureYes"): p._fault("cannot go on to the second part")
			return true
		"MEND":
			for a: Dictionary in r.actions: if a.enabled and "mend" in a.id and rounds.get(a.id, 0) < 3:
				rounds[a.id] = rounds.get(a.id, 0) + 1
				await _press("Arc_" + a.id)
				return true
	return false

func _closes_sure() -> void:
	var was: int = battle.state.state_revision
	if p.keys: await p.key(KEY_ESCAPE)
	else: await p.press("SureNo")
	if battle.hud.camp.sure.visible or battle.state.state_revision != was: p._fault("the question cannot be taken back")

## The next step of the way to a place.
func _goes(to: String) -> bool:
	var from := {here: []}
	var line: Array = [here]
	while line:
		var l: String = line.pop_front()
		for w: Array in WAYS_OF[land]:
			for i in 2: if w[i] == l and not from.has(w[1 - i]):
				from[w[1 - i]] = [l, w[2] + (":fwd" if i == 0 else ":rev") if w.size() > 2 else ""]
				line.append(w[1 - i])
	if not from.has(to): return false
	while from[to][0] != here: to = from[to][0]
	var name_: String = "Arc_leg:" + from[to][1] if from[to][1] else "Arc_local:" + to
	if not _button(name_): return false
	return await _press(name_)

func fight(s: Dictionary) -> void:
	super(s)
	var now: Variant = s.campaign.regional_arcs.get("active_combat")
	if not now is Dictionary:
		p._fault("nothing says which fight of the region this is")
		return
	_seen.fighting = (now.encounter_id as String).trim_prefix("encounter.")
	_seen["fought " + _seen.fighting] = true
	_hurt = true
	_rested = 0

## Whoever has fallen in a fight of a region stays unconscious when it ends, however it ends: the server heals the wounds of a rest and not that, and the castle lets such a party no longer rest at all.  So a fight that went wrong is taken back with the save from before it, as a player would.
func defeat() -> void:
	await p.shot("defeat", .3)
	if _first("think again") and await p.press("Concede"):
		await p.shot("defeat_sure", .1)
		await p.press("ConcedeCancel")
		return
	print("  every hero is down")
	await _takes_back("Menu")

func _takes_back(way: String) -> void:
	lost += 1
	dead = _dead_before.duplicate()
	at = _at_before
	_hurt = false
	_seen.erase("fighting")
	if lost > 16:
		p._fault("lost too often")
		p._finish(2)
		return
	_loads = true
	if not await p.press(way): p._fault("no way to the menu")

func in_menu(m: Menus) -> bool:
	if not _loads: return await super(m)
	if m.screen == "menu":
		if not await p.press("Load"): p._fault("the menu loads nothing")
	elif m.screen == "load":
		print("  loads ", m.manual[0].name)
		await p.shot("menu_takes_back", .1)
		if await p.press("Manual_" + m.manual[0].id): _loads = false
	return true

static func fallen(c: Dictionary) -> Array: return c.party.filter(func(x: Dictionary) -> bool: return "unconscious" in x.unit.conditions).map(func(x: Dictionary) -> String: return x.record.name)

## Once out of a fight by the way the region offers, and once something from the supplies.
func turn(s: Dictionary, me: Dictionary, foes: Array) -> bool:
	if s.round_number >= 2 and not resumes and _first("withdraws"):
		await p.shot("withdraws", .1)
		p._expect("Withdraw")
		if await p.press("Withdraw"): return true
		p._fault("no way out of the fight")
	var may := func(id: String) -> bool: return s.combat_actions.any(func(a: Dictionary) -> bool: return a.id == id and a.enabled)
	var low: Array = s.units.filter(func(u: Dictionary) -> bool: return u.controller == "player" and not u.get("dead", false) and u.hp <= u.hp_max * .4)
	if s.get("armed_action_id") == "mass_healing_word":
		for u: Dictionary in low: if s.attackable_unit_ids.any(func(a: Dictionary) -> bool: return a.unit_id == u.id) and not u.id in Clicks.list(s, "selected_target_ids") and p._once("mass " + u.id): return await p.tile(int(u.position.x), int(u.position.y))
		return await p.press("Confirm") or await p.press("CancelAim")
	if s.get("armed_action_id") == null:
		if low and may.call("mass_healing_word") and p._once("arm mass"): if await p._use(s, "mass_healing_word"): return true
		if may.call("sorcerous_burst") and me.action_available and p._once("arm burst"): if await p._use(s, "sorcerous_burst"): return true
	return await super(s, me, foes)

func _end(s: Dictionary) -> void:
	var r := Region.of(s.campaign)
	print("region: %s at %s, day %d, %s gp; %d choices, %d rests, %d fights begun, %d times lost, %d new levels" % [land, r.location_name, District._day(s.campaign.view), r.party_gp, choices, rests, fights, lost, levels])
	for x: Dictionary in s.campaign.party: print("   %s, level %d, %d XP, %d/%d HP%s" % [x.record.name, x.record.class_level, x.record.xp, x.unit.hp, x.unit.hp_max, ", dead" if x.unit.get("dead", false) else ""])
	print("   quests ", r.quests, "\n   encounters ", r.encounters)
	for e: String in FIGHTS[land]:
		print("   %s: %s" % [e, "won" if _seen.has("won " + e) else "fought" if _seen.has("fought " + e) else "never fought"])
		if not _seen.has("fought " + e) and route != "quick" and not until and (land_part == "" or land_part == ("1" if e.begins_with("bmb1") else "2")): p._fault("%s was never fought" % e)
	await p.shot("ending", .8)
	p._ends.append("%s to the end" % land)
	p._finish(0)
