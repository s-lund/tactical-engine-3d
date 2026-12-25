class_name Autoplay extends Node
## Plays a sandbox fight alone, only with mouse events on what is on the screen, as a player would.  Shows that the controls are enough, and finds faults while nobody looks.
##   --play  [--fights 1] [--pace 3] [--shots folder] [--limit 240]
## Ends with 0 if every fight came to its end and nothing was refused that should have worked.
var game: Node
var battle: Battle
var link: Link
var shots := ""
var fights := 1
var limit := 240.0
var _busy := false
var _done := {}      ## what was tried in this turn
var _turn := ""
var _taken := {}
var _clicks := 0
var _refused: Array[String] = []
var _began := Time.get_ticks_msec()
var _ends: Array[String] = []
var _idle := 0.0
var _placed := false
var _walks := 0
var _frames := 0
var _times: Array[Vector3] = []      ## of every frame: ms on the clock, ms the graphics card worked, ms of our scripts

func _init(game_: Node) -> void:
	game = game_
	battle = game.battle
	link = game.link
	fights = int(game.args.get("fights", "1"))
	limit = float(game.args.get("limit", "240"))
	shots = game.args.get("shots", "")
	link.refused.connect(func(t: String) -> void:
		_refused.append(t)
		print("refused: ", t))
	battle.blow_landed.connect(func(_i: Dictionary) -> void:
		var pb := Link.playback_of(battle.state)
		var fell: bool = (pb.get("target_results", []) as Array).any(func(r: Dictionary) -> bool: return r.get("downed", false))
		shot("blow_" + pb.get("delivery", "melee") + ("_miss" if pb.outcome == "miss" else ""), .03)
		if fell: shot("falls", .5 / battle.pace))

func shot(what: String, later := 0.0) -> void:
	if shots == "" or _taken.has(what): return
	_taken[what] = true
	if later > 0: await get_tree().create_timer(later).timeout
	await Cli.save(get_viewport(), shots.path_join("%02d_%s.jpg" % [_taken.size(), what]))

func _process(dt: float) -> void:
	_frames += 1
	if battle.state and not battle.state.deployment_pending and shots == "":
		var v := get_viewport().get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(v, true)
		_times.append(Vector3(dt * 1000, RenderingServer.viewport_get_measured_render_time_gpu(v), Performance.get_monitor(Performance.TIME_PROCESS) * 1000))
	if (Time.get_ticks_msec() - _began) / 1000.0 > limit:
		print("FAULT: not finished after %d s; acting %s, state %s" % [limit, battle.acting, [battle.state.get("round_number"), battle.state.get("active_unit_id"), battle.state.get("pending_decision"), battle.played, battle.settled]])
		_finish(2)
		return
	if battle.state.is_empty() and _refused:
		_finish(1)
		return
	if _busy or battle.state.is_empty(): return
	if battle.acting:
		var pb := Link.playback_of(battle.state)
		if pb.get("kind") == "move" and battle.figures.has(pb.unit_id):
			var f: Figure = battle.figures[pb.unit_id]
			if f.route.size() == 2: shot("walk_" + f.unit.controller)
		return
	_idle += dt
	if _idle < .12: return
	_idle = 0.0
	_busy = true
	await _next()
	_busy = false

# ---------------------------------------------------------------- mouse
func _mouse(at: Vector2) -> void:
	_clicks += 1
	var v := get_viewport()
	var m := InputEventMouseMotion.new()
	m.position = at
	v.push_input(m, true)
	await get_tree().process_frame
	for down: bool in [true, false]:
		var b := InputEventMouseButton.new()
		b.button_index = MOUSE_BUTTON_LEFT
		b.pressed = down
		b.position = at
		b.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
		v.push_input(b, true)
		await get_tree().process_frame

func key(code: Key) -> void:
	for down: bool in [true, false]:
		var k := InputEventKey.new()
		k.keycode = code
		k.pressed = down
		get_viewport().push_input(k, true)
		await get_tree().process_frame

func press(name_: String) -> bool:
	var b := battle.hud.root.find_child(name_, true, false) as Button
	if b == null or b.disabled or not b.is_visible_in_tree(): return false
	print("  button ", b.text if b.text else name_)
	await _mouse(b.get_global_rect().get_center())
	return true

func tile(x: int, y: int) -> bool:
	var at := battle.stage.camera.unproject_position(battle.marks.place(x, y))
	var v := get_viewport().get_visible_rect().size
	if not Rect2(Vector2(40, 40), v - Vector2(80, 80)).has_point(at) or _covered(at) or battle.aim(at) != Vector2i(x, y):      # somewhere else on the tile
		var good := false
		for d: Vector2 in [Vector2(.3, .3), Vector2(-.3, .3), Vector2(.3, -.3), Vector2(-.3, -.3), Vector2(.4, 0), Vector2(-.4, 0), Vector2(0, .4), Vector2(0, -.4)]:
			var p := battle.stage.camera.unproject_position(battle.marks.place(x + d.x, y + d.y))
			if battle.aim(p) == Vector2i(x, y) and not _covered(p):
				at = p
				good = true
				break
		if not good:
			battle.stage.target_to = battle.marks.place(x, y)      # move the map until the tile is free
			await get_tree().create_timer(.8).timeout
			at = battle.stage.camera.unproject_position(battle.marks.place(x, y))
			if battle.aim(at) != Vector2i(x, y): return false
	await _mouse(at)
	return true

func _covered(p: Vector2) -> bool:
	for c: Control in [battle.hud.bottom, battle.hud.log_box, battle.hud.order]: if c.is_visible_in_tree() and c.get_global_rect().has_point(p): return true
	return false

# ---------------------------------------------------------------- choosing
func _once(what: String) -> bool:
	if _done.has(what): return false
	_done[what] = true
	return true

static func _apart(a: Dictionary, b: Dictionary) -> int: return maxi(absi(int(a.x - b.x)), absi(int(a.y - b.y)))

func _next() -> void:
	var s := battle.state
	if s.deployment_pending:
		await _place(s)
		return
	if s.initiative_ties:
		shot("order_of_heroes", .1)
		await get_tree().create_timer(.2).timeout
		await press("ConfirmOrder")
		return
	if s.get("pending_decision"):
		shot("question", .1)
		await get_tree().create_timer(.2).timeout
		await press("Option_%d" % (s.pending_decision.options.size() - 1))
		return
	if battle.outcome:
		_ends.append("%s in round %d" % [battle.outcome, s.round_number])
		print("fight %d: %s" % [_ends.size(), _ends[-1]])
		await get_tree().create_timer(.4).timeout
		await shot("end_" + battle.outcome)
		if _ends.size() >= fights:
			_finish(0)
			return
		await press("NewFight")
		_placed = false
		return
	if battle.hud.middle.get_child_count(): return
	if battle._skip_at > 0: return      # an unconscious hero: the turn ends by itself
	var turn := "%d %s" % [s.round_number, s.active_unit_id]
	if turn != _turn:
		_turn = turn
		_done.clear()
		print("round %d, %s" % [s.round_number, s.active_unit_id])
	var foes: Array = s.units.filter(func(u: Dictionary) -> bool: return u.controller == "ai" and u.hp > 0)
	var me := {}
	for u: Dictionary in s.units: if u.id == s.selected_unit_id: me = u
	if me.is_empty():
		for u: Dictionary in s.units: if u.id == s.active_unit_id and u.controller == "player" and _once("select"):
			await tile(int(u.position.x), int(u.position.y))
			return
		await press("EndTurn")
		return
	if s.round_number >= 3 and not _taken.has("turned") and shots:
		await press("TurnLeft")
		await get_tree().create_timer(.9).timeout
		await shot("turned")
	if me.hp > 0:
		shot("turn_of_hero", .05)
		var aims: Array = s.attackable_unit_ids
		if s.get("armed_action_id") == null:
			if me.hp <= me.hp_max / 2.0 and s.combat_actions.any(func(a: Dictionary) -> bool: return a.id == "second_wind" and a.enabled) and _once("second_wind"):
				if await press("Action_second_wind"): return
			for spell: String in ["fire_bolt", "sacred_flame", "guiding_bolt"]:
				if foes and s.combat_actions.any(func(a: Dictionary) -> bool: return a.id == spell and a.enabled) and _once("arm " + spell):
					if await press("Action_" + spell): return
		if aims and (s.get("armed_action_id") or s.combat_actions.any(func(a: Dictionary) -> bool: return a.group == "attack" and a.enabled)):
			var near := {}
			for u: Dictionary in foes: if aims.any(func(a: Dictionary) -> bool: return a.unit_id == u.id) and (near.is_empty() or u.hp < near.hp): near = u
			if near and _once("strike %s %d %s" % [near.id, near.hp, s.get("armed_action_id")]):
				print("  strikes ", near.id)
				if await tile(int(near.position.x), int(near.position.y)):
					return
		if s.get("armed_action_id"):
			if _once("disarm") and await press("Action_" + s.armed_action_id): return
			if _once("disarm with Esc"):
				await key(KEY_ESCAPE)
				return
			print("FAULT: cannot let go of ", s.armed_action_id)
		if s.reachable_tiles and me.action_available:
			var goal := {}
			var best := 9999.0
			for t: Dictionary in s.reachable_tiles:
				var d := 0.0
				if foes: d = foes.map(func(f: Dictionary) -> int: return _apart(t, f.position)).min()
				else: d = absf(t.y - 2) + absf(t.x - 7) * .3
				d += .01 * (absf(t.x - me.position.x) + absf(t.y - me.position.y))
				if d < best:
					best = d
					goal = t
			var now := 9999.0
			if foes: now = foes.map(func(f: Dictionary) -> int: return _apart(me.position, f.position)).min()
			if goal and best < now and _once("walk %d,%d" % [goal.x, goal.y]):
				_walks += 1
				print("  walks to %d,%d" % [goal.x, goal.y])
				if await tile(int(goal.x), int(goal.y)): return
	if not await press("EndTurn"): await get_tree().create_timer(.2).timeout

func _place(s: Dictionary) -> void:
	shot("placing", .1)
	var own: Array = s.units.filter(func(u: Dictionary) -> bool: return u.controller == "player")
	if not _placed:
		if s.selected_unit_id == null:
			await tile(int(own[0].position.x), int(own[0].position.y))
			return
		_placed = true
		await shot("placing_chosen", .1)
		for t: Dictionary in s.deployment_targets:
			if not own.any(func(u: Dictionary) -> bool: return u.position.x == t.x and u.position.y == t.y):
				await tile(int(t.x), int(t.y))
				return
	await press("ConfirmFormation")

func _finish(code: int) -> void:
	set_process(false)
	if _times:
		var part := func(i: int, p: float) -> float:
			var l := _times.map(func(t: Vector3) -> float: return t[i])
			l.sort()
			return l[int(p * (l.size() - 1))]
		print("window %s, frame: middle %.1f ms, 95 of 100 under %.1f, worst %.1f; graphics card middle %.1f, 95 of 100 under %.1f; scripts middle %.1f, 95 of 100 under %.1f" % [get_window().size, part.call(0, .5), part.call(0, .95), part.call(0, 1.0), part.call(1, .5), part.call(1, .95), part.call(2, .5), part.call(2, .95)])
	print("fights: ", ", ".join(_ends))
	print("mouse clicks %d, blows %d, walks %d, refused %d, frames a second %d" % [_clicks, battle.log_blows.size(), _walks, _refused.size(), roundi(_frames * 1000.0 / maxf(1, Time.get_ticks_msec() - _began))])
	await get_tree().process_frame
	get_tree().quit(code if code else (1 if _refused.size() else 0))
