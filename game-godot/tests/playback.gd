extends SceneTree
## The movements the server asks for, without a window and without a server:
##   godot --headless --path game-godot --script res://tests/playback.gd
## a hidden unit walks, every movement is confirmed exactly once, number and weapon meet, a walk can be stopped, somebody falls.
var bad := 0
var sent: Array[Dictionary] = []
var battle: Node

func check(what: String, good: bool, more := "") -> void:
	print(("ok    " if good else "FAULT ") + what + ("  (" + more + ")" if more else ""))
	if not good: bad += 1

func unit(id: String, kind: String, who: String, x: int, y: int, hp := 10) -> Dictionary:
	return {id = id, name = id, kind = kind, controller = who, position = {x = float(x), y = float(y), z = 0.0}, facing = "S", hp = float(hp), hp_max = 10.0, armor_class = 12.0, action_available = true, bonus_available = true}

func state(units: Array, more := {}) -> Dictionary:
	return {session_instance = "t", playback_epoch = "e", state_revision = 1.0, width = 15.0, height = 15.0, units = units, visible_tiles = [], discovered_tiles = [], reachable_tiles = [], reachable_routes = {}, attackable_unit_ids = [], deployment_pending = false, deployment_tiles = [], deployment_targets = [], selected_unit_id = null, active_unit_id = null, active_side = "enemy", initiative_order = [], initiative_ties = [], combat_actions = [], combat_log = [], round_number = 1.0, armed_action_id = null}.merged(more, true)

func run(seconds: float) -> void:
	for i in int(seconds * 60):
		battle.step(1 / 60.0)
		await process_frame

func path(list: Array) -> Array: return list.map(func(p: Array) -> Dictionary: return {x = float(p[0]), y = float(p[1])})

func _initialize() -> void:
	await process_frame
	var kinds := root.get_node("Kinds")
	battle = load("res://scripts/battle.gd").new()
	root.add_child(battle)
	battle.set_process(false)
	battle.wish.connect(func(a: Dictionary, p: Dictionary) -> void: sent.append({action = a, playback = p}))

	var f := unit("fighter-1", "fighter", "player", 5, 5)
	battle.show_state(state([f], {move_playback = {id = 7.0, unit_id = "ghost-1", path = path([[1, 1], [2, 1]]), facings = ["E"], cancellable = false}}))
	check("a hidden unit walks: confirmed at once", sent.size() == 1 and sent[0].action.type == "settle_move" and sent[0].playback.id == 7)
	battle.show_state(battle.state)
	await run(.2)
	check("the same state again: not confirmed twice", sent.size() == 1)

	sent.clear()
	var there := path([[5, 5], [6, 5], [7, 6], [7, 7]])
	battle.show_state(state([f], {move_playback = {id = 8.0, unit_id = "fighter-1", path = there, facings = ["E", "SE", "S"], cancellable = true}}))
	await run(.3)
	check("a walk takes time", sent.is_empty() and battle.figures["fighter-1"].actor.walking)
	await run(2.5)
	var at: Vector3 = battle.figures["fighter-1"].position
	check("a walk ends where the server says, and is confirmed once", sent.size() == 1 and sent[0].action.type == "settle_move" and at.distance_to(battle.marks.place(7, 7)) < .01)

	sent.clear()
	f = unit("fighter-1", "fighter", "player", 7, 7)
	battle.show_state(state([f]))
	battle.show_state(state([f], {move_playback = {id = 9.0, unit_id = "fighter-1", path = path([[7, 7], [8, 7], [9, 7], [10, 7]]), facings = ["E", "E", "E"], cancellable = true}}))
	await run(.5)
	battle.stop_walk()
	battle.stop_walk()
	await run(2)
	check("Esc stops a walk at the nearest tile, once", sent.size() == 1 and sent[0].action.type == "cancel_move" and sent[0].action.stop.x in [8, 9], str(sent.map(func(s: Dictionary) -> Dictionary: return s.action)))

	battle.forget()
	var rolled := func(id: String, who: String) -> Dictionary: return {unit_id = id, name = id, controller = who, count = 9.0, rolls = [9.0], surprised = false}
	var turn := {initiative_order = [rolled.call("fighter-1", "player"), rolled.call("a", "ai")], active_unit_id = "fighter-1", auto_end_turn = true}
	battle.show_state(state([unit("fighter-1", "fighter", "player", 5, 5), unit("a", "troll", "ai", 9, 9, 0)], turn))
	check("no enemy standing in sight: won", battle.outcome == "won" and battle.hud.questions.open())
	battle.show_state(state([unit("fighter-1", "fighter", "player", 5, 5, 0), unit("a", "troll", "ai", 9, 9)], turn))
	sent.clear()
	await run(1.6)
	check("party down: lost, and nothing goes on behind the panel", battle.outcome == "lost" and sent.is_empty())
	battle.show_state(state([unit("fighter-1", "fighter", "player", 5, 5, 0), unit("a", "troll", "ai", 9, 9)], turn.merged({playback = {id = 1.0, kind = "combat", attacker_id = "a", defender_id = "a", attacker_facing = "S", defender_facing = "S", outcome = "hit", damage = 0.0, delivery = "buff", target_results = []}})))
	check("the end stays on the screen while somebody still acts", battle.outcome == "lost")
	battle.show_state(state([unit("fighter-1", "fighter", "player", 5, 5, 4), unit("a", "troll", "ai", 9, 9)], turn))
	check("a hero gets up again: the fight goes on", battle.outcome == "" and not battle.hud.questions.open())
	await run(1.6)
	check("a turn without choices ends by itself, once", sent.filter(func(d: Dictionary) -> bool: return d.action.type == "end_turn").size() == 1, str(sent.map(func(d: Dictionary) -> String: return d.action.type)))

	for who: String in kinds.models:
		if kinds.is_scenery(who): continue
		var anims: Dictionary = kinds.models[who].get("animations", {})
		if not anims.keys().any(func(n: String) -> bool: return n.begins_with("attack") and anims[n].get("hit")): continue
		for hits: bool in [true, false]:
			sent.clear()
			battle.log_blows.clear()
			battle._map = ""
			var a := unit("a", who, "ai", 7, 6)
			var b := unit("b", "cleric", "player", 7, 7)
			battle.show_state(state([a, b]))
			await run(.05)
			battle.show_state(state([a, unit("b", "cleric", "player", 7, 7, 0 if hits else 10)], {playback = {id = 2.0, kind = "combat", attacker_id = "a", defender_id = "b", attacker_facing = "S", defender_facing = "N", outcome = "hit" if hits else "miss", damage = 12.0 if hits else 0.0, delivery = "melee", target_results = [{unit_id = "b", damage = 12.0 if hits else 0.0, outcome = "hit" if hits else "miss", downed = hits}]}}))
			var early: int = battle.figures.b.hp
			for i in 30:      # the longest shot takes 3 seconds
				if sent: break
				await run(.2)
			await run(.3)
			var l: Dictionary = battle.log_blows[0] if battle.log_blows else {}
			var card: Array = l.get("card", [])
			var clips: Dictionary = battle.figures.a.actor.card.animations
			var want: float = INF
			for n: String in clips: if n.begins_with("attack") and clips[n].get("hit"): want = minf(want, absf(clips[n].hit[0] - l.get("clip", -9.0)))
			var fell: bool = battle.figures.b.down == hits
			check("%s %s: number and weapon meet" % [who, "hits" if hits else "misses"], battle.log_blows.size() == 1 and want < .035 and early == 10 and fell and sent.size() == 1 and sent[0].action.type == "settle_combat", "%.0f ms apart" % (want * 1000))
	print("%d faults" % bad if bad else "all good")
	quit(1 if bad else 0)
