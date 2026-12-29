class_name Autoplay extends Node
## Plays alone, only with events of the mouse, or with --keys only of the keyboard, on what is on the screen, as a player would.  Shows that the controls are enough, and finds faults while nobody looks.
##   --play  [--fights 1] [--pace 3] [--keys] [--shots folder] [--limit 240]      a sandbox fight to its end
##   --play  --menus ...      from the credits over the menus to a new hero, a party and a fight with it, and once back to the menu
##   --play  --menus --fights 0 ...      only until the heroes stand on the map
##   --play  --menus --adventure drowned_mill ...      an adventure to its end, see storyplay.gd
##   --play  --demos troll,wight  [--wishes 10] ...      demonstrations: heroes in turn try what they can do, each thing once, aim, confirm, answer questions, end their turns (tests/demos.py plays all of them)
## Ends with 0 if everything came to its end, nothing was without effect and nothing was refused that should have worked.
var game: Node
var battle: Battle
var link: Link
var shots := ""
var fights := 1
var limit := 240.0
var _busy := false
var _done := {}      ## what was tried in this turn
var _been := {}      ## how often a turn began on a tile: a place that leads nowhere, behind a wall for instance, gets dearer until another one wins
var _turn := ""
var _taken := {}
var _clicks := 0
var _refused: Array[String] = []
var _known := 0      ## refusals that are a known fault of the server
var _began := Time.get_ticks_msec()
var _ends: Array[String] = []
var _idle := 0.0
var _placed := false
var _walks := 0
var _frames := 0
var keys := false
var demos: Array = []
var _demo := ""
var _wishes := 10      ## how many things are tried in a demonstration
var _tried := {}      ## in this demonstration
var _ever := {}      ## in all of them
var _turns := 0
var _aims := {}
var _hope := {}      ## what was done last and has to have an effect
var _faults := 0
var _old_card := false
var story: Storyplay      ## plays an adventure, or null
var _pressed := 0
var _times: Array[Vector3] = []      ## of every frame: ms on the clock, ms the graphics card worked, ms of our scripts

func _init(game_: Node) -> void:
	game = game_
	battle = game.battle
	link = game.link
	fights = int(game.args.get("fights", "1"))
	limit = float(game.args.get("limit", "240"))
	shots = game.args.get("shots", "")
	keys = game.args.has("keys")
	if game.args.has("adventure"): story = Regionplay.new(self, game.args) if game.args.has("region") else Districtplay.new(self, game.args) if (game.args.adventure as String).begins_with(Menus.CAMPAIGN) else Storyplay.new(self, game.args)
	_wishes = int(game.args.get("wishes", "10"))
	if game.args.get("demos"):
		demos = Array((game.args.demos as String).split(","))
		_demo = demos.pop_front()
		game._start = _demo + "_demo=true"
		print("demo ", _demo)
	link.refused.connect(func(t: String) -> void:
		if story and story.known(t):
			_known += 1
			print("refused, a known fault of the server: ", t)
			return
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
	_check_card()
	_frames += 1
	if battle.state and not battle.state.deployment_pending and shots == "":
		var v := get_viewport().get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(v, true)
		_times.append(Vector3(dt * 1000, RenderingServer.viewport_get_measured_render_time_gpu(v), Performance.get_monitor(Performance.TIME_PROCESS) * 1000))
	if (Time.get_ticks_msec() - _began) / 1000.0 > limit:
		_fault("not finished after %d s; acting %s, state %s" % [limit, battle.acting, [battle.state.get("round_number"), battle.state.get("active_unit_id"), battle.state.get("pending_decision"), battle.played, battle.settled]])
		_finish(2)
		return
	if game.menus and game.menus.visible:
		if _busy: return
		_busy = true
		await _through_menus()
		_busy = false
		return
	if battle.state.is_empty() and _refused:
		_finish(1)
		return
	if _busy or battle.state.is_empty(): return
	if not _seen and battle.figures:
		_seen = true
		_own_figures()
		if fights == 0:
			_busy = true      # only looking, nobody plays on meanwhile
			await get_tree().create_timer(1).timeout
			await shot("heroes")
			battle.stage.zoom_to = 260
			for f: Figure in battle.figures.values().filter(func(x: Figure) -> bool: return x.actor is HeroModel):
				battle.stage.target_to = f.position + Vector3.UP * .8
				await get_tree().create_timer(1.2).timeout
				await shot("near_" + f.unit.name)
			_finish(0)
			return
	if battle.acting:
		var pb := Link.playback_of(battle.state)
		if pb.get("kind") == "move" and battle.figures.has(pb.unit_id):
			var f: Figure = battle.figures[pb.unit_id]
			if f.route.size() == 2: shot("walk_" + f.unit.controller)
		return
	_idle += dt
	if _idle < (.12 if game._sent == 0 else 9.0): return
	_idle = 0.0
	_busy = true
	if battle.telling or battle.state.get("arena", "") in ["room", "quiet_cast", "object_round"]:
		_check_hope()
		if story: await story.next(battle.state)
	else: await _next()
	_busy = false

# ---------------------------------------------------------------- menus
var _asked := {}      ## what was pressed on which screen, and how often
var _been_back := false
var _seen := false

## One thing on the screen that is open.
func _through_menus() -> void:
	var m: Menus = game.menus
	if m.busy or not m.ready_ and m.screen != "credits" or m.screen in ["parties", "load"] and not m.loaded:
		await get_tree().process_frame
		return
	await get_tree().create_timer(.15).timeout
	var where := m.screen
	if where == "create": where += "_" + HeroDraft.STEPS[m.creator.d.step][0]
	_asked[where] = _asked.get(where, 0) + 1
	if _asked[where] > 40:
		_fault("the menus do not go on from %s: %s" % [where, m.error])
		_finish(2)
		return
	await shot("menu_" + where)
	if story and await story.in_menu(m): return
	match where:
		"credits": await press("Dismiss")
		"menu":
			if story and story.moves: await press("Parties")
			elif m.link.state.get("scenario_id") or m.link.campaign or m.link.state.get("world") and battle.state: await press("Continue")
			elif story and story.resumes: await press("Load")
			else: await press("NewGame")
		"load": await press(story.load_name(m))
		"parties":
			var id: String = m.link.state.saved_party_id
			if m._next_for.get(id) != story.what: await press("Next_%s_%s" % [id, story.what])
			else:
				await shot("menu_next_adventure")
				await press("Depart_" + id)
		"handover":
			if m.road.preview.is_empty(): return
			await shot("menu_handover")
			var confirm := _found("HandoverConfirm")
			if confirm and confirm.disabled:
				for b: Button in _top().find_children("WandBearer_*", "Button", true, false):
					if not b.disabled and b.is_visible_in_tree():
						await press(b.name)
						return
			await press("HandoverConfirm")
		"road":
			if m.road.state.is_empty(): return
			if not m.road.state.get("intro_seen", false): await press("RoadContinue")
			elif story and _found("RoadEnter_" + story.what): await press("RoadEnter_" + story.what)
			elif story and _found("RoadStop_" + story.what): await press("RoadStop_" + story.what)
		"scenario": await press("Scenario_" + (story.what if story else "sandbox"))
		"party":
			if m.heroes.size() < int(game.args.get("heroes", "2")): await press("CreateHero")
			else:
				for h: Dictionary in m.heroes: if not h.id in m.party_ids:
					await press("Hero_" + h.id)
					return
				if story and m.party_name == "": await _type("PartyName", "The Wayfarers")
				await shot("menu_party_chosen")
				await press("StartParty")
		"create_name":
			if m.creator.d.draft.name == "": await _type("HeroName", ["Mira", "Tobren", "Ysolde", "Garrick"][m.heroes.size() % 4])
			await press("Next")
		"create_species":
			if await _pick("species", ["elf", "dwarf", "human", "orc"][m.heroes.size() % 4], m.creator.d.draft.species_id): await press("Next")
		"create_look":
			var way: Array = LOOKS[m.heroes.size()] if m.heroes.size() < 2 else []
			if _look_at < way.size():
				var what: String = way[_look_at]
				_look_at += 1
				if what.begins_with("Slide_"): await _slide(_top().find_child(what, true, false) as HSlider)
				else: await press(what)
				if m.creator.page.stand:
					while m.creator.page.stand.busy(): await get_tree().process_frame
				await get_tree().create_timer(.5).timeout
				await shot("menu_look_%d_%d" % [m.heroes.size(), _look_at])
			elif await press("Next"): _look_at = 0
		"create_class":
			if await _pick("class", ["cleric", "fighter", "paladin", "barbarian"][m.heroes.size() % 4], m.creator.d.draft.class_id): await press("Next")
		"create_confirm":
			if m.creator.preview.is_empty(): return
			if m.creator.portraits.is_empty() or m.creator.d.draft.get("appearance_kind") or m.creator.d.draft.get("portrait") or m.heroes.size(): await press("CreateDone")
			else: await press("Portrait_" + str(m.creator.portraits[-1].get("id", m.creator.portraits[-1].get("kind"))))
		_: if not await press("Next"): await get_tree().process_frame

func _type(field: String, text: String) -> void:
	var f := _top().find_child(field, true, false) as LineEdit
	if f == null: return
	if keys: await _reach(f)
	else: await _mouse(f.get_global_rect().get_center())
	for c: String in text:
		var k := InputEventKey.new()
		k.unicode = c.unicode_at(0)
		k.pressed = true
		get_viewport().push_input(k, true)
	await get_tree().process_frame

## What is chosen for the first and the second hero in the step for body and face.
const HEALS := ["healing_word", "cure_wounds", "lay_on_hands"]
const LOOKS := [["Pick_look_body_female", "Slide_height", "Look_face", "Slide_nose_long", "Slide_age", "LookUndo", "LookRight", "Look_hair", "Pick_look_hair_braid", "Look_colours", "Pick_look_skin_tan", "Pick_look_hair_colour_ginger", "LookWhole"],
	["Look_beard", "Pick_look_beard_forked", "Look_hair", "Pick_look_hair_undercut", "Look_colours", "Pick_look_hair_colour_white"]]
var _look_at := 0

func _slide(s: HSlider) -> void:
	if keys:
		if not await _reach(s): _fault("the keyboard does not get to " + s.name)
		for i in 5: await key(KEY_RIGHT)
	else: await _mouse(s.get_global_rect().position + s.size * Vector2(.85, .5))
	if s and is_instance_valid(s) and s.value < .3: _fault("%s does not move" % s.name)

## Every hero with a look of its own stands on the map with it.  What they look like is told in a short word, to compare it with the next time (tests/same_look.py).
func _own_figures() -> void:
	for f: Figure in battle.figures.values():
		if not Roster.has(f.unit): continue
		if not f.actor is HeroModel:
			_fault("%s has no figure of its own" % f.unit.name)
			continue
		var all := PackedByteArray()
		for x: MeshInstance3D in f.actor.meshes: for i in x.mesh.get_surface_count(): all.append_array((x.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX] as PackedVector3Array).to_byte_array())
		var h := HashingContext.new()
		h.start(HashingContext.HASH_MD5)
		h.update(all)
		h.update(JSON.stringify((f.actor as HeroModel).look, "", true).to_utf8_buffer())
		print("own figure: %s %s, %d points" % [f.unit.name, h.finish().hex_encode(), all.size() / 12])

func _pick(group: String, id: String, now: String) -> bool:
	if now == id: return true
	await press("Pick_%s_%s" % [group, id])
	return false

func _fault(text: String) -> void:
	_faults += 1
	print("FAULT%s: %s" % [" in " + _demo if _demo else "", text])
	if story and _faults >= 12: _finish(1)      # something is stuck

# ---------------------------------------------------------------- mouse and keyboard
func _move(at: Vector2) -> void:
	var m := InputEventMouseMotion.new()
	m.position = at
	m.relative = Vector2.ONE
	get_viewport().push_input(m, true)
	await get_tree().process_frame

func _mouse(at: Vector2, which := MOUSE_BUTTON_LEFT) -> void:
	_clicks += 1
	await _move(at)
	for down: bool in [true, false]:
		var b := InputEventMouseButton.new()
		b.button_index = which
		b.pressed = down
		b.position = at
		b.button_mask = MOUSE_BUTTON_MASK_LEFT if down and which == MOUSE_BUTTON_LEFT else 0
		get_viewport().push_input(b, true)
		await get_tree().process_frame

func key(code: Key, shift := false) -> void:
	_pressed += 1
	for down: bool in [true, false]:
		var k := InputEventKey.new()
		k.keycode = code
		k.physical_keycode = code
		k.shift_pressed = shift
		k.pressed = down
		get_viewport().push_input(k, true)
		await get_tree().process_frame

## The button with this name; one that can be seen, if there are several.
func _found(name_: String) -> Button:
	var all := _top().find_children(name_.validate_node_name(), "Button", true, false)
	for b: Button in all: if b.is_visible_in_tree(): return b
	return all[0] if all else null

func press(name_: String) -> bool:
	if _found(name_): await get_tree().process_frame      # what has just opened gets its place in the next frame
	var b := _found(name_)
	if b == null or b.disabled or (b is Card and not b.usable) or not b.is_visible_in_tree(): return false
	print("  button ", b.accessibility_name if b.accessibility_name else name_)
	if keys:
		for i in 3:
			if await _reach(b): break
			if is_instance_valid(b) and b.is_inside_tree() or i == 2:
				var on := get_viewport().gui_get_focus_owner()
				_fault("the keyboard does not get to %s: it is on %s%s" % [name_, on.name if on else &"nothing", ", inside " + battle.hud._modals[-1].who.name if battle.hud._modals else ""])
				return false
			b = _found(name_)      # an answer of the server has put another one in its place
			if b == null or b.disabled: return false
		await key(KEY_ENTER)
		return true
	var above := b.get_parent()
	while above and not above is ScrollContainer: above = above.get_parent()
	var list := above as ScrollContainer
	for i in 200:      # turns the wheel until the button shows
		var place := list.get_global_rect() if list else Rect2()
		if list == null or place.has_point(b.get_global_rect().get_center() + Vector2(0, 12)) and place.has_point(b.get_global_rect().get_center() - Vector2(0, 12)): break
		var w := InputEventMouseButton.new()
		w.button_index = MOUSE_BUTTON_WHEEL_DOWN if b.global_position.y > place.position.y else MOUSE_BUTTON_WHEEL_UP
		w.position = place.get_center()
		for down: bool in [true, false]:      # without the second one the window goes on sending everything to what was below the wheel
			w.pressed = down
			get_viewport().push_input(w.duplicate(), true)
		await get_tree().process_frame
	if not _top().get_global_rect().has_point(b.get_global_rect().get_center()): _fault("%s is outside the window" % name_)
	var at := b.get_global_rect().get_center() - (Vector2(20, 0) if b is Card else Vector2.ZERO)
	await _mouse(at)
	if is_instance_valid(b) and b.is_visible_in_tree() and not b.get_global_rect().has_point(at): print("  %s has moved away under the mouse" % name_)
	return true

func _top() -> Control: return game.menus.root if game.menus and game.menus.visible else battle.hud.root
func _together(a: Control, b: Control) -> bool:
	if _top() == battle.hud.root: return battle.hud._group(a) != "" and battle.hud._group(a) == battle.hud._group(b)
	return a.get_meta("group", "") != "" and a.get_meta("group") == b.get_meta("group", "")

## Tab until the keyboard is there; inside the cards of a list the arrows.
func _reach(c: Control) -> bool:
	for i in 260:
		var now := get_viewport().gui_get_focus_owner()
		if now == c: return true
		if not is_instance_valid(c): return false
		if now and _together(now, c):
			var way := c.get_global_rect().get_center() - now.get_global_rect().get_center()
			if now.get_meta("group", "") == "site map": await key(KEY_RIGHT)
			elif absf(way.y) > 24: await key(KEY_DOWN if way.y > 0 else KEY_UP)
			else: await key(KEY_RIGHT if way.x > 0 else KEY_LEFT)
		else: await key(KEY_TAB)
	return false

func tile(x: int, y: int) -> bool:
	if keys: return await _tile_by_key(x, y)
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
			if battle.aim(at) != Vector2i(x, y) or _covered(at):
				print("  tile %d,%d cannot be clicked: at %s of %s, there is %s, covered %s" % [x, y, at, v, battle.aim(at), _covered(at)])
				return false
	await _mouse(at)
	return true

func _tile_by_key(x: int, y: int) -> bool:
	if not await _reach(battle.hud.map):
		_fault("the keyboard does not get to the map")
		return false
	var all: Array = Keys.stops(battle.state, battle.height).list
	var want := -1
	for i in all.size(): if Keys.tile_of(battle.state, {at = all[i]}) == Vector2i(x, y) or all[i].get("id") == Clicks.unit_on(battle.state, x, y, Clicks.targets(battle.state)).get("id", ""): want = i
	if want < 0: return false
	for i in all.size() + 1:
		if battle.focus and battle.focus.at == all[want]:
			await key(KEY_ENTER)
			return true
		await key(KEY_RIGHT if want <= all.size() / 2 else KEY_LEFT)
	_fault("the arrows do not get to tile %d,%d" % [x, y])
	return false

func _covered(p: Vector2) -> bool:
	return battle.hud.over_controls(p)

# ---------------------------------------------------------------- choosing
func _once(what: String) -> bool:
	if _done.has(what): return false
	_done[what] = true
	return true

## The card beside the mouse belongs to somebody who is on the map now, never to a fight that is over.
func _check_card() -> void:
	var c := battle.hud.card
	if _old_card or not c.is_visible_in_tree() or is_instance_valid(c.on) and battle.figures.get(c.on.id) == c.on: return
	_old_card = true
	_fault("a card is shown for nobody on the map")

## Changes with everything the server has done.
func _step() -> Array: return [battle.state.state_revision, battle.state.campaign.revision if battle.state.has("campaign") else 0]

func _check_hope() -> void:
	if _hope and _step() == _hope.revision and _refused.size() + _known == _hope.refused: _fault("without effect: " + _hope.what)
	_hope = {}

static func _apart(a: Dictionary, b: Dictionary) -> int: return maxi(absi(int(a.x - b.x)), absi(int(a.y - b.y)))

func _next() -> void:
	var s := battle.state
	if s.deployment_pending:
		await _place(s)
		return
	if s.initiative_ties:
		shot("order_of_heroes", .1)
		await get_tree().create_timer(.2).timeout
		var last: String = s.initiative_ties[0][-1]
		if _once("earlier " + last) and await press("Earlier_" + last): return
		await press("ConfirmOrder")
		return
	if s.get("pending_decision"):
		shot("question", .1)
		await get_tree().create_timer(.2).timeout
		var d: Dictionary = s.pending_decision
		var n: int = d.options.size()
		if _demo or keys or d.get("label") == "Shield":      # an answer that does something, if there is one
			for i in n: if d.options[i].id != "skip" and await press("Option_%d" % i): return
		await press("Option_%d" % (n - 1))
		return
	_check_hope()
	if _demo:
		await _show(s)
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
	if story: story.fight(s)
	if battle.hud.questions.open(): return
	if story and s.get("accept_defeat"):
		await story.defeat()
		return
	if battle._skip_at > 0: return      # an unconscious hero: the turn ends by itself
	if story: await shot("fight_" + story._place(s).trim_prefix("loc."), .4)
	if story and story.loses:
		if not await press("EndTurn"): await get_tree().create_timer(.1).timeout
		return
	var turn := "%d %s" % [s.round_number, s.active_unit_id]
	if turn != _turn:
		if _turn == "": print("begins in round %d; %s" % [s.round_number, ", ".join(s.units.map(func(u: Dictionary) -> String: return "%s %d" % [u.name, u.hp]))])
		_turn = turn
		_done.clear()
		print("round %d, %s" % [s.round_number, s.active_unit_id])
		if game.args.has("break-at") and s.round_number >= int(game.args["break-at"]):      # as if the computer were switched off
			print("broken off in round %d; %s" % [s.round_number, ", ".join(s.units.map(func(u: Dictionary) -> String: return "%s %d" % [u.name, u.hp]))])
			await shot("broken_off", .2)
			get_tree().quit(0)
			return
		for u: Dictionary in s.units: if u.id == s.active_unit_id: _been[_spot(u.position)] = _been.get(_spot(u.position), 0) + 1
	var foes: Array = s.units.filter(func(u: Dictionary) -> bool: return u.controller == "ai" and u.hp > 0 and not (story and ((u.id as String).begins_with("bystander-") or (u.id as String).begins_with("lantern-"))))      # nobody hits the prisoners they came for
	var me := {}
	for u: Dictionary in s.units: if u.id == s.selected_unit_id: me = u
	if me.is_empty():
		for u: Dictionary in s.units: if u.id == s.active_unit_id and u.controller == "player" and _once("select"):
			if keys: await press("Portrait_" + u.id)
			else: await tile(int(u.position.x), int(u.position.y))
			return
		await press("EndTurn")
		return
	if game.menus and not _been_back and not story and s.round_number >= 2:
		_been_back = true
		await _expect_menu()
		return
	if s.round_number >= 3 and not _taken.has("turned") and shots:
		if keys: await key(KEY_Q)      # the buttons are for the mouse
		else: await press("TurnLeft")
		await get_tree().create_timer(.9).timeout
		await shot("turned")
	if me.hp > 0:
		shot("turn_of_hero", .05)
		if story is Districtplay and await story.turn(s, me, foes): return
		var aims: Array = s.attackable_unit_ids
		var fallen: Array = s.units.filter(func(u: Dictionary) -> bool: return u.controller == "player" and u.hp <= 0 and not Clicks.list(u, "effects").any(func(e: Dictionary) -> bool: return e.label == "Dead"))
		if s.get("armed_action_id") in HEALS:
			for u: Dictionary in fallen: if aims.any(func(a: Dictionary) -> bool: return a.unit_id == u.id) and _once("help " + u.id):
				print("  helps ", u.name)
				if await tile(int(u.position.x), int(u.position.y)): return
			if await press("Confirm"): return
		elif s.get("armed_action_id") == null:
			if story and fallen:
				for h: String in HEALS: if s.combat_actions.any(func(a: Dictionary) -> bool: return a.id == h and a.enabled) and _once("arm " + h):
					if await _use(s, h): return
			if me.hp <= me.hp_max / 2.0 and s.combat_actions.any(func(a: Dictionary) -> bool: return a.id == "second_wind" and a.enabled) and _once("second_wind"):
				if await _use(s, "second_wind"): return
			for spell: String in ["fire_bolt", "sacred_flame", "guiding_bolt"]:
				if foes and s.combat_actions.any(func(a: Dictionary) -> bool: return a.id == spell and a.enabled) and _once("arm " + spell):
					if await _use(s, spell): return
		if aims and (s.get("armed_action_id") or s.combat_actions.any(func(a: Dictionary) -> bool: return a.group == "attack" and a.enabled)):
			var near := {}
			var worth := func(u: Dictionary) -> int: return u.hp + (1000 if "incapacitated" in u.get("conditions", []) else 0)      # whoever cannot strike back can wait
			for u: Dictionary in foes: if aims.any(func(a: Dictionary) -> bool: return a.unit_id == u.id) and (near.is_empty() or worth.call(u) < worth.call(near)): near = u
			if near and _once("strike %s %d %s" % [near.id, near.hp, s.get("armed_action_id")]):
				print("  strikes ", near.id)
				if await tile(int(near.position.x), int(near.position.y)):
					return
		if s.get("armed_action_id"):
			if _once("disarm") and await press("CancelAim"): return
			if _once("disarm with Esc"):
				await key(KEY_ESCAPE)
				return
			_fault("cannot let go of " + s.armed_action_id)
		if s.reachable_tiles and me.action_available:
			var goal := {}
			var best := 9999.0
			for t: Dictionary in s.reachable_tiles:
				var d := 0.0
				if foes: d = foes.map(func(f: Dictionary) -> int: return _apart(t, f.position)).min()
				else: d = absf(t.y - 2) + absf(t.x - 7) * .3
				if story is Districtplay: d += foes.map(func(f: Dictionary) -> int: return _apart(t, f.position)).reduce(func(a: int, b: int) -> int: return a + b, 0) * .1      # where most of them are
				d += .01 * (absf(t.x - me.position.x) + absf(t.y - me.position.y)) + 2 * _been.get(_spot(t), 0)
				if d < best:
					best = d
					goal = t
			var now := 9999.0
			if foes: now = foes.map(func(f: Dictionary) -> int: return _apart(me.position, f.position)).min() + 2 * (_been.get(_spot(me.position), 1) - 1)
			if story is Districtplay: now += foes.map(func(f: Dictionary) -> int: return _apart(me.position, f.position)).reduce(func(a: int, b: int) -> int: return a + b, 0) * .1
			if goal and best < now and _once("walk %d,%d" % [goal.x, goal.y]):
				_walks += 1
				print("  walks to %d,%d" % [goal.x, goal.y])
				if await tile(int(goal.x), int(goal.y)): return
	if not await press("EndTurn"): await get_tree().create_timer(.2).timeout

func _spot(p: Dictionary) -> Vector2i: return Vector2i(int(p.x), int(p.y))

## Once in the middle of a fight to the menu and back.
func _expect_menu() -> void:
	if not await press("Menu"):
		_fault("no way to the menu")
		return
	await get_tree().process_frame
	if not game.menus.visible or battle.visible: _fault("the menu does not open")

func _place(s: Dictionary) -> void:
	shot("placing", .1)
	var own: Array = s.units.filter(func(u: Dictionary) -> bool: return u.controller == "player")
	if not _placed:
		if s.selected_unit_id == null:
			if keys: await press("Portrait_" + own[0].id)
			else: await tile(int(own[0].position.x), int(own[0].position.y))
			return
		_placed = true
		await shot("placing_chosen", .1)
		var free: Array = s.deployment_targets.filter(func(t: Dictionary) -> bool: return not own.any(func(u: Dictionary) -> bool: return u.position.x == t.x and u.position.y == t.y))
		if free:      # after a fight that was lost they stand differently
			var t: Dictionary = free[(story.lost * 5 if story else 0) % free.size()]
			await tile(int(t.x), int(t.y))
			return
	await press("ConfirmFormation")

## Presses the card of an action, in whatever list it is.
func _use(s: Dictionary, id: String) -> bool:
	var g := Dock.groups(s)
	for k: String in g:
		if g[k].any(func(a: Dictionary) -> bool: return a.id == id) and battle.hud.dock.opened(s).tab != k:
			if not await press("Tab_" + k): return false
			await get_tree().process_frame
			await get_tree().process_frame
	return await press("Action_" + id)

func _expect(what: String) -> void: _hope = {what = what, revision = _step(), refused = _refused.size() + _known}

# ---------------------------------------------------------------- demonstrations
func _show(s: Dictionary) -> void:
	if battle.outcome or _turns >= 3 or _wishes_done() >= _wishes and s.get("armed_action_id") == null:
		await _next_demo()
		return
	if battle.hud.questions.open() or battle._skip_at > 0: return
	var me := Clicks.me(s)
	if s.get("active_side") == "enemy" and me.is_empty():
		if _once("enemy") : return
		_expect("End Turn")
		if not await press("EndTurn"):
			print("  the enemies are on turn and nothing can be chosen")
			await _next_demo()
		return
	if s.get("armed_action_id"):
		await _aim(s)
		return
	if me:
		if _demo and shots and not _taken.has("demo_" + _demo): await shot("demo_" + _demo, .2)
		var new: Array = Clicks.list(s, "combat_actions").filter(func(a: Dictionary) -> bool: return a.get("enabled", true) and not _tried.has(me.id + a.id))
		new.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _ever.get(a.id, 0) < _ever.get(b.id, 0) if _ever.get(a.id, 0) != _ever.get(b.id, 0) else a.id < b.id)
		if new and _wishes_done() < _wishes:
			var a: Dictionary = new[0]
			_tried[me.id + a.id] = true
			_ever[a.id] = _ever.get(a.id, 0) + 1
			_aims.clear()
			if not await _use(s, a.id): _fault("no button for " + a.id)
			else: _expect(a.id)
			return
		if Clicks.list(s, "flight_moves") and not _tried.has("fly"):
			_tried.fly = true
			var up: Array = s.flight_moves.filter(func(m: Dictionary) -> bool: return m.height_feet > battle.feet(me) and Clicks.unit_on(s, m.x, m.y).is_empty())
			if up and await press("Height_%d" % up[-1].height_feet):
				await get_tree().process_frame
				if await tile(int(up[-1].x), int(up[-1].y)): _expect("fly")
				return
		var free: Array = Clicks.list(s, "reachable_tiles").filter(func(t: Dictionary) -> bool: return Clicks.unit_on(s, t.x, t.y).is_empty())
		if free and not _tried.has("walk" + me.id):
			_tried["walk" + me.id] = true
			_walks += 1
			for t: Dictionary in [free[free.size() / 2], free[0], free[-1]]:
				if await tile(int(t.x), int(t.y)):
					_expect("walk to %d,%d" % [t.x, t.y])
					return
			_fault("no way to walk")
	for u: Dictionary in Clicks.list(s, "party"):      # the next hero, where the server lets one choose
		if s.initiative_order and u.id != s.active_unit_id or u.get("downed", false) or _tried.has("hero" + u.id) or u.id == s.get("selected_unit_id"): continue
		_tried["hero" + u.id] = true
		if await press("Portrait_" + u.id):
			_expect("portrait of " + u.id)
			return
	_turns += 1
	for k: String in _tried.keys(): if k.begins_with("hero") or k.begins_with("walk"): _tried.erase(k)
	_done.clear()
	if await press("EndTurn"): _expect("End Turn")
	else: await _next_demo()

func _wishes_done() -> int: return _tried.keys().filter(func(k: String) -> bool: return not k.begins_with("hero") and not k.begins_with("walk") and k != "fly").size()

## Something is ready: choose slot, targets or place, confirm; if there is nothing to aim at, let go of it.
func _aim(s: Dictionary) -> void:
	var a := Clicks.armed(s)
	var tries: int = _aims.get("n", 0)
	_aims.n = tries + 1
	var chosen := Clicks.list(s, "selected_target_ids")
	if tries < 9:
		var slots := Clicks.list(s, "cast_slot_choices")
		if slots.size() > 1 and not _aims.has("slot"):
			_aims.slot = true
			if await press("Slot_%d" % slots[-1]):
				_expect("slot")
				return
		var most := int(s.cast_target_limit) if s.get("cast_target_limit") != null else 1
		var foes: Array = s.units.filter(func(u: Dictionary) -> bool: return u.controller == "ai" and u.hp > 0 and not u.get("concealed", false))
		if a.get("target_filter") == "area":
			if s.get("area_target"):
				for c: String in ["Confirm", "Confirm_blue"]: if await press(c):
					_expect("confirm " + a.id)
					return
			var near: Array = Clicks.list(s, "area_aim_tiles").duplicate()
			near.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return _far(p, foes) < _far(q, foes))
			if near:
				var t: Dictionary = near[mini(tries * 3, near.size() - 1)]
				if await tile(int(t.x), int(t.y)):
					_expect("aim %s at %d,%d" % [a.id, t.x, t.y])
					return
		else:
			for c: String in Clicks.list(s, "condition_choices"): if await press("Condition_" + c): return
			if a.id == "guidance" and chosen and s.get("skill_choices") and await press("Skill_" + s.skill_choices[0]): return
			var more: Array = Clicks.list(s, "attackable_unit_ids").filter(func(t: Dictionary) -> bool: return not t.unit_id in chosen)
			if chosen.size() < most and more or chosen.is_empty() and more:
				var u := Clicks.unit(s, more[mini(tries, more.size() - 1)].unit_id)
				if u and await tile(int(u.position.x), int(u.position.y)):
					_expect("%s at %s" % [a.id, u.id])
					return
			if await press("Confirm"):
				_expect("confirm " + a.id)
				return
			for t: Dictionary in Clicks.list(s, "ability_tiles").slice(tries): if Clicks.unit_on(s, t.x, t.y).is_empty() and await tile(int(t.x), int(t.y)):
				_expect("%s on %d,%d" % [a.id, t.x, t.y])
				return
		print("  nothing to aim at with ", a.id)
	if tries % 2:
		_expect("Cancel")
		if await press("CancelAim"): return
	_expect("Esc")
	await key(KEY_ESCAPE)
	if tries > 14:
		_fault("cannot let go of " + a.id)
		await _next_demo()

static func _far(p: Dictionary, foes: Array) -> float: return 0.0 if foes.is_empty() else foes.map(func(f: Dictionary) -> int: return _apart(p, f.position)).min()

func _next_demo() -> void:
	_ends.append("%s (%d)" % [_demo, _wishes_done()])
	if demos.is_empty():
		_finish(0)
		return
	_demo = demos.pop_front()
	_tried.clear()
	_done.clear()
	_aims.clear()
	_hope = {}
	_turns = 0
	_placed = false
	print("demo ", _demo)
	game._start = _demo + "_demo=true"
	await game.begin()

func _finish(code: int) -> void:
	set_process(false)
	if _times:
		var part := func(i: int, p: float) -> float:
			var l := _times.map(func(t: Vector3) -> float: return t[i])
			l.sort()
			return l[int(p * (l.size() - 1))]
		print("window %s, frame: middle %.1f ms, 95 of 100 under %.1f, worst %.1f; graphics card middle %.1f, 95 of 100 under %.1f; scripts middle %.1f, 95 of 100 under %.1f" % [get_window().size, part.call(0, .5), part.call(0, .95), part.call(0, 1.0), part.call(1, .5), part.call(1, .95), part.call(2, .5), part.call(2, .95)])
	print("%s: %s" % ["demonstrations, and how many things were tried" if _demo else "fights", ", ".join(_ends)])
	if _ever: print("tried: ", " ".join(_ever.keys()))
	print("mouse clicks %d, keys %d, faults %d, blows %d, walks %d, refused %d, frames a second %d" % [_clicks, _pressed, _faults, battle.log_blows.size(), _walks, _refused.size(), roundi(_frames * 1000.0 / maxf(1, Time.get_ticks_msec() - _began))])
	await get_tree().process_frame
	get_tree().quit(code if code else 1 if _faults or _refused and not _demo else 0)
