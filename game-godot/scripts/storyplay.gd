class_name Storyplay extends RefCounted
## Plays an adventure for Autoplay: goes where something is left to do, does it, rests when somebody is hurt, gives up a fight that is lost and tries it again.  Dice fall differently every time, so it looks at what the server offers and repeats nothing by heart.
##   --play --menus --adventure drowned_mill      [--route recite|fight]  [--heroes 4]
##   --play --menus --adventure hollowbeck      [--route full|bargain|partial|late], the four endings
##   ... --adventure drowned_mill:recite,hollowbeck:bargain      the party goes from one to the other over the saved parties, and has to arrive as it left
##   ... --stop-at 9 --data folder      saves after so many choices, notes the state in <folder>/left.json and closes the game
##   ... --resume --data folder            loads that game from the menu, compares it with the note and plays on
##   ... --lose        lets the first fight be lost, gives it up and goes on from before it
##   ... --record file        notes every step of the story, for tests/same_story.mjs
const WAYS := {
	drowned_mill = {"loc.mill_floor" = ["loc.loft", "loc.grain_store"], "loc.grain_store" = ["loc.sluice_gate"], "loc.sluice_gate" = ["loc.millers_room", "loc.undercroft"], "loc.undercroft" = ["loc.wheel_pit"]},
	hollowbeck = {"loc.street" = ["loc.tavern", "loc.chapel", "loc.smithy", "loc.grounds", "loc.m1"], "loc.grounds" = ["loc.desecrated_row", "loc.shed", "loc.crypt"], "loc.m1" = ["loc.m2"], "loc.m2" = ["loc.m3"], "loc.m3" = ["loc.m4", "loc.m5"], "loc.m5" = ["loc.m6"], "loc.m6" = ["loc.m7"]}}
const REST := {drowned_mill = ["loc.mill_floor", "rest:long"], hollowbeck = ["loc.chapel", "service:svc.healing"]}
const USUAL := {drowned_mill = "recite", hollowbeck = "full", blackmarsh_opening = "full"}
## Where, and which choices do; the first one that is offered.  "?" in front: may be left out when it is not offered.
const _ASK := [["loc.tavern", "talk:actor.bettan"], ["loc.tavern", "dialogue:opt.press_on_details"], ["loc.tavern", "dialogue:opt.after_admit"], ["loc.tavern", "dialogue:opt.accept"], ["loc.tavern", "dialogue:opt.leave_terms"]]
const _SEEK := [["loc.tavern", "talk:actor.kellow"], ["loc.tavern", "dialogue:opt.buy_drink"], ["loc.tavern", "dialogue:opt.leave_after"], ["loc.desecrated_row", "examine:clue.tailings"], ["loc.smithy", "talk:actor.hallam"], ["loc.smithy", "dialogue:opt.take_tools"], ["loc.smithy", "dialogue:opt.back_hallam"], ["loc.smithy", "dialogue:opt.show_tailings"],
	["loc.smithy", "dialogue:opt.leave_read"], ["loc.chapel", "talk:actor.ilve"], ["loc.chapel", "dialogue:opt.ask_name"], ["loc.chapel", "dialogue:opt.leave_named"], ["loc.chapel", "service:svc.healing"], ["loc.m2", "solve:obstacle.roof_gap:sol.crowbar", "solve:obstacle.roof_gap:sol.shore"]]
const _CRYPT := [["loc.tavern", "talk:actor.wat"], ["loc.tavern", "dialogue:opt.take_key"], ["loc.shed", "take:item.burial_ledger"], ["loc.crypt", "examine:clue.journal"], ["loc.crypt", "open:container.lead_box:open"]]
const _FREE := [["loc.m5", "free:actor.tam"], ["loc.m5", "free:actor.sela"], ["loc.m5", "free:actor.ned"], ["loc.m5", "free:actor.hessian"]]
const _HOME := [["loc.tavern", "return-prisoners"], ["loc.tavern", "settle"]]
const _NIGHT := ["loc.tavern", "service:svc.rest"]
## How each ends: whether the quest is done, and which of its aims.
const ENDS := {recite = [true, [true, true, true]], fight = [true, [true, true, true]], full = [true, [true, true, true]], bargain = [true, [true, true, true]], partial = [true, [true, true, false]], late = [false, [false, false, false]]}
const GOALS := {
	"hollowbeck full" = _ASK + _CRYPT + _SEEK + [["loc.m5", "bribe:encounter.pen_guard", "engage:encounter.pen_guard"]] + _FREE + [["loc.tavern", "return-prisoners"], _NIGHT, ["loc.m6", ""], ["loc.m7", "talk:actor.vale"], ["loc.m7", "dialogue:opt.ask_about_door"], ["loc.m7", "dialogue:opt.back_vale"], ["loc.m7", "dialogue:opt.refuse", "engage:encounter.vale"]] + _HOME,
	"hollowbeck bargain" = _ASK + _SEEK + [["loc.m5", "engage:encounter.pen_guard"]] + _FREE + [["loc.m6", ""], ["loc.m7", "talk:actor.vale"], ["loc.m7", "dialogue:opt.name_the_dead"], ["loc.m7", "dialogue:opt.back_unmoved"], ["loc.m7", "dialogue:opt.accept_terms"]] + _HOME,
	"hollowbeck partial" = _ASK + _SEEK + [["loc.m5", "bribe:encounter.pen_guard", "engage:encounter.pen_guard"], ["loc.m5", "free:actor.tam"]] + _HOME,
	"hollowbeck late" = _ASK + [_NIGHT, _NIGHT, _NIGHT, _NIGHT, _NIGHT, _NIGHT, _NIGHT, _NIGHT, _NIGHT, _NIGHT, _NIGHT, _NIGHT],
	"drowned_mill recite" = [["loc.mill_floor", "talk:actor.wren"], ["loc.mill_floor", "dialogue:opt.promise_escort"], ["loc.loft", ""], ["loc.grain_store", "take:item.pry_bar"], ["loc.sluice_gate", "examine:obstacle.sluice"],
		["loc.sluice_gate", "solve:obstacle.sluice:sol.chain", "solve:obstacle.sluice:sol.lever", "solve:obstacle.sluice:sol.force"], ["loc.millers_room", "search:actor.dead_miller"], ["loc.millers_room", "search:container.strongbox"],
		["loc.millers_room", "open:container.strongbox:key", "open:container.strongbox:force", "open:container.strongbox:pick"], ["loc.millers_room", "open:container.emergency_cache:open"], ["loc.millers_room", "read:item.ledger"], ["loc.undercroft", ""],
		["loc.wheel_pit", "recite:res.ledger"], ["loc.wheel_pit", "interact:interactable.drive_shaft"]],
	"drowned_mill fight" = [["loc.mill_floor", "talk:actor.wren"], ["loc.mill_floor", "dialogue:opt.offer_food"], ["loc.mill_floor", "?dialogue:opt.leave"], ["loc.grain_store", "take:item.pry_bar"], ["loc.sluice_gate", "solve:obstacle.sluice:sol.force", "solve:obstacle.sluice:sol.lever", "solve:obstacle.sluice:sol.chain"],
		["loc.millers_room", "search:actor.dead_miller"], ["loc.millers_room", "search:container.strongbox"], ["loc.millers_room", "open:container.strongbox:force", "open:container.strongbox:pick", "open:container.strongbox:key"], ["loc.millers_room", "open:container.emergency_cache:open"], ["loc.undercroft", ""],
		["loc.wheel_pit", "engage:encounter.kessel"], ["loc.wheel_pit", "interact:interactable.drive_shaft"]]}
var p: Autoplay
var battle: Battle
var what := ""
var route := ""
var goals: Array = []
var legs: Array = []      ## the adventures one after the other: [which, how]
var leg := 0
var moves := false      ## on the way to the next one
var at := 0
var choices := 0      ## how many were made
var rests := 0
var lost := 0      ## how often every hero was down
var levels := 0      ## how often a hero rose
var dead := {}      ## the heroes that died; the server does not say so between fights
var stop_at := 0
var resumes := false
var loses := false
var note := ""
var _once := {}
var _tries := {}
var _trips := 0
var _dead_before := {}
var _at_before := 0
var _cared := false
var _short := 0      ## short rests since the last night
var _left := {}      ## how the party left the adventure before

func _init(p_: Autoplay, args: Dictionary) -> void:
	p = p_
	battle = p.battle
	for t: String in (args.adventure as String).split(","): legs.append([t.get_slice(":", 0), t.get_slice(":", 1) if ":" in t else args.get("route", USUAL[t])])
	_begin(0)
	stop_at = int(args.get("stop-at", "0"))
	resumes = args.has("resume")
	loses = args.has("lose")
	note = (args.get("data", "") as String).path_join("left.json")

func _begin(which: int) -> void:
	leg = which
	what = legs[leg][0]
	route = legs[leg][1]
	goals = GOALS.get("%s %s" % [what, route], [])
	at = 0
	_tries.clear()

func _first(k: String) -> bool:
	if _once.has(k): return false
	_once[k] = true
	return true

## Where the party is; and something to be done in the menu before going on.
func _place(s: Dictionary) -> String: return s.world.location_id
func in_menu(_m: Menus) -> bool: return false
## Is this refusal one that the server gives although it had offered the thing?
func known(_text: String) -> bool: return false

func load_name(m: Menus) -> String: return "Save_" + m.saves[0].id

func _can(w: Dictionary, id: String) -> bool: return w.actions.any(func(a: Dictionary) -> bool: return a.id == id and a.enabled)

## One choice between two fights.
func next(s: Dictionary) -> void:
	if s.has("campaign"):
		await _in_castle(s)
		return
	var w: Dictionary = s.world
	if p.game.args.has("record"):      # for tests/same_story.mjs
		var f := FileAccess.open(p.game.args.record, FileAccess.READ_WRITE if FileAccess.file_exists(p.game.args.record) else FileAccess.WRITE)
		f.seek_end()
		f.store_line(JSON.stringify(Link.whole(s)))
	if resumes:
		resumes = false
		_compare(s)
	if moves: _arrived(s)
	if s.get("pending_decision") is Dictionary:
		var d: Dictionary = s.pending_decision
		await p.shot("question_explore", .1)
		p._expect(d.label)
		for i in d.options.size():
			if d.options[i].id != "skip" and await p.press("Option_%d" % i): return
		for i in d.options.size():
			if await p.press("Option_%d" % i): return
		p._fault("cannot answer " + d.label)
		return
	if await _risen(s): return
	if w.quests and (w.quests[0].failed or w.quests[0].complete and (at >= goals.size() or what == "drowned_mill")):
		await _end(s)
		return
	await p.shot("place_" + (w.location_id as String).trim_prefix("loc."), .7)
	if w.get("dialogue"): await p.shot("talk", .1)
	if stop_at and choices >= stop_at:
		await _leave()
		return
	if await _aside(s): return
	if at >= goals.size():
		p._fault("nothing left to do, and the adventure is not over")
		p._finish(2)
		return
	if _cared:      # who still has no hit points after the chapel or a night's rest is dead: one can die on the way, and nothing says so
		_cared = false
		for u: Dictionary in s.party: if u.hp <= 0 and not dead.has(u.id):
			dead[u.id] = u.name
			print("  dead: ", u.name)
	_dead_before = dead.duplicate()
	_at_before = at
	for u: Dictionary in s.party: if dead.has(u.id) and u.hp > 0 and _first("back " + u.id): p._fault("%s is dead and has %d hit points" % [u.name, u.hp])      # a fight that the others lose would never end
	var alive: Array = s.party.filter(func(u: Dictionary) -> bool: return not dead.has(u.id))
	var hurt: bool = alive.any(func(u: Dictionary) -> bool: return u.hp < u.hp_max * .7)
	var bed: Array = REST[what]
	var here: String = w.location_id
	if hurt and not w.get("dialogue"):
		if here != bed[0] and _short < 2 and _can(w, "short-rest:start"):
			_short += 1
			await choose("short-rest:start")
			return
		if rests < 12 and not w.actions.any(func(a: Dictionary) -> bool: return a.id == "short-rest:finish"):
			if here != bed[0]:
				if await _travel(w, bed[0]): return
			else:
				for id: String in [bed[1], "short-rest:start"]: if _can(w, id):
					rests += 1
					_short = 0
					await choose(id)
					return
	for a: Dictionary in w.actions: if a.id.begins_with("short-rest:") and a.id != "short-rest:start" and a.enabled:      # a short rest that has begun goes to its end
		await choose(a.id)
		return
	var g: Array = goals[at]
	if w.get("dialogue") and not g.slice(1).any(func(id: String) -> bool: return _can(w, id)):      # nothing of what was meant to be said is offered
		if (g[1] as String).begins_with("dialogue:"): at += 1
		else: await choose(w.actions.filter(func(a: Dictionary) -> bool: return a.enabled)[-1].id)
		return
	if here != g[0]:
		if await _travel(w, g[0]): return
		p._fault("no way from %s to %s" % [here, g[0]])
		p._finish(2)
		return
	for id: String in g.slice(1): if _can(w, id.trim_prefix("?")):
		var k := "%d %s" % [at, id]
		_tries[k] = _tries.get(k, 0) + 1
		if _tries[k] > 6: continue
		if not (id.begins_with("solve:") or id.begins_with("open:")): at += 1      # these can fail and are tried again
		await choose(id.trim_prefix("?"))
		return
	at += 1      # not offered (any more): done, or not needed

func choose(id: String) -> void:
	choices += 1
	if id in ["service:svc.healing", _NIGHT[1]]: _cared = true
	print("  chooses ", id)
	p._expect(id)
	if not await p.press("Do_" + id): p._fault("no button for " + id)

## The next step on the way: with the buttons, now and then with the map, small or large.
func _travel(w: Dictionary, to: String) -> bool:
	var here: String = w.location_id
	var from := {here: ""}
	var line := [here]
	while line:
		var l: String = line.pop_front()
		for x: String in _beside(l): if not from.has(x):
			from[x] = l
			line.append(x)
	if not from.has(to): return false
	while from[to] != here: to = from[to]
	if not _can(w, "travel:" + to): return false
	if not w.get("site_map") or not w.site_map.nodes.any(func(n: Dictionary) -> bool: return n.get("travel_action") == "map-travel:" + to):      # another site is not on the map
		await choose("travel:" + to)
		return true
	_trips += 1
	if _trips % 3 == 1:
		await choose("travel:" + to)
		return true
	choices += 1
	print("  goes on the map to ", to)
	var large := _trips % 3 == 0
	if large:
		if not await p.press("ExpandMap"): p._fault("the large map does not open")
		await p.shot("large_map", .1)
	p._expect("map-travel:" + to)
	if not await p.press(("LargePlace_" if large else "Place_") + to): p._fault("no place on the map for " + to)
	if large and battle.hud.large_map.visible: p._fault("the large map stays open")
	return true

func _beside(l: String) -> Array:
	var r: Array = (WAYS[what].get(l, []) as Array).duplicate()
	for k: String in WAYS[what]: if l in WAYS[what][k]: r.append(k)
	return r

## What a curious player does besides, each once: light, equipment, spells, stashes, saving, the menu.
func _aside(s: Dictionary) -> bool:
	var w: Dictionary = s.world
	if w.get("utility_prompt"):
		await p.shot("spell_question", .1)
		for o: Dictionary in w.utility_prompt.options: if o.enabled:
			await choose(o.id)
			return true
		p._expect("Cancel")
		await p.press("PromptCancel")
		return true
	if w.get("dialogue"): return false
	if choices >= 2 and _first("light"):
		for a: Dictionary in w.actions: if a.verb == "light" and a.enabled:
			if not await p.press("FoldLight"): p._fault("Light and supplies does not unfold")
			await p.shot("light", .1)
			await choose(a.id)
			return true
	if choices >= 3 and _first("torch"):
		for a: Dictionary in w.actions: if a.verb == "light" and a.enabled and (a.id as String).contains("equip"):
			await choose(a.id)
			return true
	if choices >= 4 and _first("spell"):
		for a: Dictionary in w.actions: if a.verb == "utility_spell" and a.enabled:
			if not await p.press("FoldSpells"): p._fault("Utility spells do not unfold")
			await p.shot("spells", .1)
			await choose(a.id)
			return true
	if w.get("loot_sources") and _first("loot"):
		await p.press("OpenGear")
		await p.shot("loot", .1)
		p._expect("loot")
		if not await p.press("Loot_" + w.loot_sources[0].id): p._fault("nothing can be collected")
		return true
	if battle.hud.gear.visible:
		if _first("wear"): for c: Control in battle.hud.gear.find_children("Slot_*main_hand*1", "Button", true, false):      # something else for the second set of weapons
			if (c as Button).disabled: continue
			await p.press(c.name)
			await p.shot("wear", .1)
			var from: Array[Node] = battle.hud.gear.find_children("Wear_*", "Button", true, false)
			from.reverse()
			for o: Control in from: if o.get_meta("sends") and not (o as Button).disabled:
				p._expect(o.get_meta("sends"))
				await p.press(o.name)
				return true
		await p.shot("equipment", .1)
		if p.keys: await p.key(KEY_ESCAPE)
		else: await p.press("CloseGearContent")
		if battle.hud.gear.visible: p._fault("the equipment does not close")
		return true
	if choices >= 5 and _first("stashes") and w.get("stashes"):
		if not await p.press("FoldStashes"): p._fault("the stashes do not unfold")
		await p.shot("stashes", .1)
		for x: Dictionary in w.stashes: for a: Dictionary in x.actions: if a.enabled:
			await choose(a.id)
			return true
	if choices >= 6 and _first("save"):
		if not await p.press("Save"): p._fault("cannot save")
		for i in 100:
			if battle.hud.story.saved and not battle.hud.story.saving: break
			await p.get_tree().process_frame
		if battle.hud.story.saved != "Saved.": p._fault("saving says: " + battle.hud.story.saved)
		await p.shot("saved", .1)
		return true
	if choices >= 7 and _first("menu"):
		if not await p.press("StoryMenu"): p._fault("no way to the menu")
		await p.get_tree().process_frame
		if not p.game.menus.visible: p._fault("the menu does not open")
		return true
	return false

## New levels, and spells after a night: these sheets lie over the story.
func _risen(s: Dictionary) -> bool:
	var h := battle.hud
	if h.prepare.visible:
		await p.shot("spells_after_rest", .2)
		if _first("put off"):
			await p.press("ClosePrepareContent")
			await _clears()
			if h.prepare.visible or not await p.press("ChooseSpells") or not h.prepare.visible: p._fault("the choice of spells cannot be put off and taken up again")
			return true
		p._expect("spells")
		if not await p.press("PrepareConfirm"): p._fault("the spells cannot be confirmed")
		return true
	if s.world.get("dialogue") or s.world.quests and s.world.quests[0].failed: return false
	for v: Dictionary in Clicks.list(s, "advancement"):
		var rises: bool = v.target_level > v.current_level
		if not v.ready or not v.can_confirm or not rises and not _first("choices %s %d" % [v.unit_id, v.current_level]): continue
		await _clears()
		var there := await p.press("Level_" + v.unit_id)
		if there and not h.level.visible:      # seen once in some thirty times on a busy computer: say what was in the way, and press again as a player would
			print("  pressed without effect: open %s, spells %s, acting %s" % [h._modals.map(func(m: Dictionary) -> String: return m.who.name), h.prepare.visible, battle.acting])
			there = await p.press("Level_" + v.unit_id)
		if not there or not h.level.visible:
			p._fault("no way to the new level of " + v.name)
			return false
		await p.shot("level_%s_%d" % [v.class_id, v.target_level], .2)
		if h.level.d.has_choices():
			await p.press("LevelGo")
			await p.shot("level_%s_%d_choices" % [v.class_id, v.target_level], .2)
		if not rises or _first("later " + v.unit_id):
			if p.keys: await p.key(KEY_ESCAPE)
			else: await p.press("CloseLevelContent")
			await p.get_tree().process_frame
			if h.level.visible: p._fault("the new level cannot be put off")
			return true
		p._expect("level %d of %s" % [v.target_level, v.name])
		if not await p.press("LevelConfirm"): p._fault("the level cannot be confirmed")
		levels += 1
		return true
	if h.risen.visible and _first("notice"):
		await p.shot("level_done", .1)
		if not await p.press("CloseRisen") or h.risen.visible: p._fault("the word about the new level does not go away")
		return true
	return false

## Looks on in a fight: who dies, and whether it goes on for ever.
func fight(s: Dictionary) -> void:
	for u: Dictionary in s.units: if u.controller == "player" and Clicks.list(u, "effects").any(func(e: Dictionary) -> bool: return e.label == "Dead") and not dead.has(u.id):
		dead[u.id] = u.name
		print("  dead: ", u.name)
	if s.round_number > 80 and _first("endless"):
		p.shot("endless")
		p._fault("the fight does not end: round %d, %s" % [s.round_number, ", ".join(s.units.map(func(u: Dictionary) -> String: return "%s %d %s" % [u.name, u.hp, u.conditions]))])
		p._finish(2)

## Every hero is down: once let the question go again, then go back to before the fight.
func defeat() -> void:
	await p.shot("defeat", .3)
	if not await p.press("Concede"): return
	await p.shot("defeat_sure", .1)
	if _first("think again"):
		await p.press("ConcedeCancel")
		return
	lost += 1
	loses = false
	dead = _dead_before.duplicate()      # everything is as it was before the fight
	at = _at_before
	print("  every hero is down, time %d" % lost)
	if lost > 5:
		p._fault("lost too often")
		p._finish(2)
		return
	p._expect("accept_defeat")
	await p.press("ConcedeConfirm")

func _end(s: Dictionary) -> void:
	var q: Dictionary = s.world.quests[0]
	var how := "complete" if q.complete else "failed" if q.failed else "open"
	print("story: %s %s: %s; %d choices, %d rests, %d times lost, %d new levels; day %s, purse %s" % [what, route, how, choices, rests, lost, levels, s.world.get("clock_day"), s.world.get("currency_display")])
	for o: Dictionary in q.objectives: print("   [%s] %s" % ["x" if o.done else " ", o.summary])
	for l: String in s.world.log_new: print("   ", l)
	await p.shot("ending_%s_%s" % [what, route], .8)
	if q.complete != ENDS[route][0] or route != "late" and q.objectives.map(func(o: Dictionary) -> bool: return o.done) != ENDS[route][1]: p._fault("the adventure does not end as it should")
	p._ends.append("%s %s %s" % [what, route, how])
	if leg + 1 >= legs.size():
		p._finish(0)
		return
	_left = _carried(s)
	_begin(leg + 1)
	moves = true
	if not await p.press("StoryMenu"): p._fault("no way to the menu")

## Final leg at Castle Blackmarsh after arriving by barge from the road north.
func _in_castle(s: Dictionary) -> void:
	moves = false
	var d := battle.hud.district
	if d.arrival_sheet and d.arrival_sheet.visible:
		await p.shot("barge_arrival", .3)
		if not await p.press("DismissArrival"): p._fault("cannot dismiss barge arrival")
		return
	if battle.hud.prepare.visible:
		p._expect("spells")
		if not await p.press("PrepareConfirm"): p._fault("cannot confirm prepared spells after barge rest")
		return
	var c: Dictionary = s.campaign
	var v: Dictionary = c.view
	var loc: String = v.location
	if loc == "loc.bm.harbor":
		if _first("castle_harbor"):
			var road_legs := legs.any(func(row: Array) -> bool: return row[0] in ["drowned_mill", "hollowbeck"])
			if road_legs and Clicks.list(c, "keepsakes").is_empty(): p._fault("no keepsakes after arriving from the road")
			if road_legs and not Clicks.list(c, "road_remarks").any(func(r: Dictionary) -> bool: return r.id == "road.quay.stamped_sack"): p._fault("missing stamped sack remark on harbor quay")
			await p.shot("castle_harbor_quay", .7)
		if _first("castle_commissions"):
			if await p.press("Open_Commissions"):
				await p.shot("castle_keepsakes", .2)
				await p.press("CloseCommissionsContent")
				return
		if _first("castle_gear"):
			if await p.press("Open_Equipment & carried items"):
				await p.shot("castle_equipment", .2)
				await p.press("CloseGearContent")
				return
		for e: Dictionary in v.exits:
			if e.destination == "loc.bm.temple":
				p._expect("Go_" + e.id)
				if not await p.press("Go_" + e.id): p._fault("cannot walk to Temple of Thor")
				return
		p._fault("no exit to Temple of Thor from harbor")
		p._finish(2)
		return
	if loc == "loc.bm.temple":
		if v.get("dialogue_actor") != "actor.bm.mara":
			if await p.press("Talk_actor.bm.mara"): return
			await p.get_tree().create_timer(.2).timeout
			return
		var mara_remarks: Array = Clicks.list(c, "road_remarks").filter(func(r: Dictionary) -> bool: return str(r.id).begins_with("road.mara."))
		if mara_remarks.is_empty(): p._fault("Mara Venn did not remark on the road")
		await p.shot("castle_temple_mara", .4)
		print("story: arrived at Castle Blackmarsh via barge; %d keepsakes; Mara says: %s" % [Clicks.list(c, "keepsakes").size(), mara_remarks[0].text if mara_remarks else "(none)"])
		p._ends.append("blackmarsh_opening arrived")
		p._finish(0)
		return
	p._fault("unexpected Castle Blackmarsh location: " + loc)
	p._finish(2)

## Closes what lies over the place.
func _clears() -> void: pass

## What goes with the party.
func _carried(s: Dictionary) -> Dictionary:
	var r := {money = s.world.get("currency_display"), hp = s.party.map(func(u: Dictionary) -> String: return "%s %d/%d" % [u.name, u.hp, u.hp_max]), levels = Clicks.list(s, "advancement").map(func(v: Dictionary) -> String: return "%s %d, %d XP" % [v.name, v.current_level, v.xp]), stashes = Clicks.list(s.world, "stashes").map(func(x: Dictionary) -> Array: return x.items),
		supplies = s.world.inventory.map(func(i: Dictionary) -> String: return "%s ×%d" % [i.name, i.qty])}
	for e: Dictionary in Clicks.list(s.world, "equipment"): r["things of " + e.name] = [e.equipped, e.carried, e.get("armor_class")]
	return r

func _arrived(s: Dictionary) -> void:
	moves = false
	var now: Dictionary = JSON.parse_string(JSON.stringify(_carried(s)))
	var other: Array[String] = []
	_differ("", JSON.parse_string(JSON.stringify(_left)), now, other)
	print("story: the party arrives in %s with %s; %s; %s; %s" % [s.world.title, now.money, ", ".join(now.levels), ", ".join(now.hp), ", ".join(now.supplies)])
	for o in other: p._fault("not as it left: " + o)

## Saves, notes how things are, and closes the game.
func _leave() -> void:
	if not await p.press("Save"): p._fault("cannot save")
	for i in 200:
		if battle.hud.story.saved and not battle.hud.story.saving: break
		await p.get_tree().process_frame
	var f := FileAccess.open(note, FileAccess.WRITE)
	f.store_string(JSON.stringify({state = _what_counts(battle.state), leg = leg, at = at, once = _once, rests = rests}))
	f.close()
	print("story: left at %s after %d choices, %s" % [battle.state.world.location_id, choices, battle.hud.story.saved])
	p._ends.append(what + " left")
	p._finish(0)

func _what_counts(s: Dictionary) -> Dictionary: return {world = s.world, party = s.party, save_id = s.save_id, saved_party_id = s.saved_party_id}

## Is it exactly as it was left?
func _compare(s: Dictionary) -> void:
	var was: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(note))
	_begin(int(was.leg))
	at = int(was.at)
	_once = was.once
	rests = int(was.rests)
	var now: Dictionary = JSON.parse_string(JSON.stringify(_what_counts(s)))
	var other: Array[String] = []
	for part: String in now: _differ(part, was.state[part], now[part], other)
	print("story: loaded at %s, %s" % [s.world.location_id, "exactly as it was left" if other.is_empty() else "different: " + "; ".join(other)])
	for o in other: if not "log_new" in o: p._fault("not as it was left: " + o)      # what has just happened is told once

static func _differ(path: String, a: Variant, b: Variant, into: Array[String]) -> void:
	if a is Dictionary and b is Dictionary:
		var keys := {}
		for k: String in a: keys[k] = true
		for k: String in b: keys[k] = true
		for k: String in keys: _differ(path + "." + k, a.get(k), b.get(k), into)
	elif JSON.stringify(a) != JSON.stringify(b): into.append("%s: %s, now %s" % [path, JSON.stringify(a).left(120), JSON.stringify(b).left(120)])
