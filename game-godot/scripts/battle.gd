class_name Battle extends Node3D
## The battle map: shows the state of the server and plays the movements it asks for.  Decides nothing about the rules.
## A walk or a blow in the state ("playback") is played once and then confirmed; until then the server waits.

signal wish(action: Dictionary, playback: Dictionary)      ## a choice for the server
signal blow_landed(info: Dictionary)      ## for tests: which number appeared when

var stage := Stage.new()
var land: Land
var scenery := preload("res://scripts/scenery_placement.gd").new()
var marks: Marks
var hud: Hud
var lights: Lights
var effects: Effects
var areas: Areas
var weather: Weather
var sounds: Sounds
var figures := {}      ## id -> Figure
var state := {}
var acting := false      ## a movement is being played, or the server is thinking
var stuck := false      ## the server refuses for good to go on with what is being played: the way to the menu stays open
var may_stop := false
var outcome := ""      ## "won", "lost" or ""; only for fights without a story around them
var telling := false      ## between two fights of an adventure: no map, only the story
var stay := false      ## the player wants to look at the map after the end
var hovered: Figure
var way_costs := ""      ## what the way to the tile under the mouse costs
var hover_tile := Vector2i(-1, -1)
var inspected := ""      ## whom the player is looking at (right click)
var height: Variant = null      ## the height in feet chosen for flying
var focus := {}      ## where the keyboard is on the map (Keys)
var _whose := ""      ## the fight and the hero the two above belong to
var pace := 1.0      ## 2 = everything twice as fast
var played := ""      ## the last movement shown
var settled := ""      ## the last movement confirmed
var log_blows: Array[Dictionary] = []
var _map := ""
var _clock := 0.0
var _mouse := Vector2(-1, -1)
var _down_at := Vector2(-99, -99)
var _bolts: Array[Bolt] = []
var _waiting: Array[Dictionary] = []
var _save: Variant = null      ## the last roll against dying that was shown
var _held := 0.0      ## a hard blow lets everybody stand still for a moment
var _skip_at := -1.0
var _skipped := ""

func _init() -> void:
	add_child(stage)
	Stage.on_map = stage
	land = Land.new(stage)
	add_child(land)
	add_child(scenery)
	marks = Marks.new(land)
	add_child(marks)
	lights = Lights.new(self)
	add_child(lights)
	areas = Areas.new(self)
	add_child(areas)
	weather = Weather.new(self)
	add_child(weather)
	sounds = Sounds.new(self)
	add_child(sounds)
	effects = Effects.new(self)
	add_child(effects)
	hud = Hud.new(self)
	add_child(hud)
	hud.act.connect(func(a: Dictionary) -> void:
		if a.is_empty() or acting: return
		if a.type == "world": hud.story.saved = ""
		if a.type == "end_turn": hud.defeat.leave()
		sounds.chosen(a, state)
		wish.emit(a, {}))
	hud.turn.connect(stage.turn)
	hud.cancel.connect(stop_walk)

static func tiles_of(u: Dictionary) -> Array:
	var r := []
	for y in int(u.get("footprint_h", 1)): for x in int(u.get("footprint_w", 1)): r.append({x = int(u.position.x) + x, y = int(u.position.y) + y})
	return r

## Where a unit stands whose first tile is x, y.
func spot(u: Dictionary, x: float, y: float, feet_ := 0.0) -> Vector3:
	var up := feet_ * Land.FOOT
	for j in int(u.get("footprint_h", 1)): for i in int(u.get("footprint_w", 1)): up = maxf(up, land.floor_of(Vector2i(roundi(x) + i, roundi(y) + j)))
	return land.place(x + (u.get("footprint_w", 1) - 1) / 2.0, y + (u.get("footprint_h", 1) - 1) / 2.0, up)

func feet(u: Dictionary) -> float:
	var f: Variant = state.get("foot_heights_feet")
	return float(f.get(u.id, 0)) if f is Dictionary else 0.0

func wait(seconds: float) -> void:
	if seconds <= 0: return
	var w := Waiter.new()
	_waiting.append({at = _clock + seconds, who = w})
	await w.over
class Waiter: signal over

# ---------------------------------------------------------------- the state of the server
func show_state(s: Dictionary) -> void:
	if Walk.on(s): s = hud.walk.prepared(s)
	state = s
	Roster.sync(s)
	telling = s.get("mode") == "explore"
	visible = not telling
	if telling:
		_tell(s)
		return
	var whose := "%s:%s" % [s.session_instance, s.get("selected_unit_id")]
	if whose != _whose:
		_whose = whose
		inspected = ""
		height = null
	focus = Keys.still(focus, Keys.stops(s, height))
	var map := "%s %s %dx%d" % [s.session_instance, _place_of(s), s.width, s.height]
	if map != _map: _new_map(s, map)
	land.show_state(s)
	scenery.refresh(self, s)
	var pb := Link.playback_of(s)
	var here := {}
	for u: Dictionary in s.units:
		if u.get("concealed", false): continue
		here[u.id] = true
		if not figures.has(u.id):
			var f := Figure.new(u, stage, s)
			f.dress_scenery(scenery.by_unit.get(u.id, {}))
			figures[u.id] = f
			f.position = spot(u, u.position.x, u.position.y, feet(u))
			add_child(f)
			f.stepped.connect(_stepped.bind(f))
			f.actor.update(0)
			if f.lamp: f.lamp.position = f.actor.muzzle("flame") - f.global_position
			continue
		var f: Figure = figures[u.id]
		if f.unit.kind != u.kind:
			_exchange(f, u)
			f = figures[u.id]
		else: f.sync_hero(u, s)
		f.take(u)
		f.dress_scenery(scenery.by_unit.get(u.id, {}))
	for id: String in figures.keys():
		if not here.has(id):
			figures[id].queue_free()
			figures.erase(id)
	if hovered and not figures.has(hovered.id): hovered = null
	if not _struck_in(pb): for f: Figure in figures.values(): if not f.scenery: f.settle()
	if pb.get("kind") != "move":
		for f: Figure in figures.values(): _put_right(f, pb)
	_judge(s)
	var key := "" if pb.is_empty() else "%s:%s:%d" % [s.get("playback_epoch"), pb.kind, pb.id]
	if key and key != played and key != settled:      # a stopped walk that is shown once more stays stopped
		played = key
		acting = true
		may_stop = pb.kind == "move" and pb.get("cancellable", false)
		if pb.kind == "move": _walk(pb, key)
		else: _fight(pb, key)
	elif key == "":
		acting = Link.loads(s)
		may_stop = false
	_skip_at = -1.0
	if s.get("auto_end_turn") and key == "" and (outcome == "" or stay) and not s.get("pending_decision") and not s.get("accept_defeat"):
		var k := "%s:%d:%s:%d" % [s.session_instance, s.round_number, s.active_unit_id, s.state_revision]
		if k != _skipped:
			_skipped = k
			_skip_at = _clock + (.65 if Settings.calm else 1.2)
	if pb.get("kind") != "combat": _saves(s)
	_paint()

## In the campaign one session goes on through many maps.
static func _place_of(s: Dictionary) -> String: return "%s %s %s" % [s.arena, s.campaign.view.location, s.get("encounter", "")] if s.has("campaign") else ""

## The map of the last fight is cleared away, and the controls show the story.
func _tell(s: Dictionary) -> void:
	if _map or figures:      # figures without a map: another game was loaded; whoever stays here would keep the hit points of the fight before
		_sweep()
		_map = ""
		hud.rest()
	acting = Link.loads(s)
	may_stop = false
	_skip_at = -1.0
	inspected = ""
	height = null
	focus = {}
	Input.set_default_cursor_shape(Input.CURSOR_ARROW)
	hud.show_state(s)

func _exchange(f: Figure, u: Dictionary) -> void:      # it has turned into something else
	f.queue_free()
	var n := Figure.new(u, stage, state)
	n.position = f.position
	figures[u.id] = n
	n.stepped.connect(_stepped.bind(n))
	add_child(n)

func _stepped(f: Figure) -> void:
	effects.step_of(f)
	sounds.foot(f)

## A roll against dying, above whoever lies there (formatDeathSaveCallout in lib/targetPreview.ts).
func _saves(s: Dictionary) -> void:
	var c: Variant = s.get("death_save_callout")
	if not c is Dictionary or c.seq == _save: return
	_save = c.seq
	var f: Figure = figures.get(c.unit_id)
	if f == null: return
	var tally := "%d/3 ✓ · %d/3 ✕" % [c.successes, c.failures]
	var roll := "ROLL %d · " % c.roll if c.get("roll") != null else ""
	var how: Array = {revived = ["NAT 20! +1 HP", "REGAINS CONSCIOUSNESS", Ui.ACCENT, true, 1.65], stable = ["STABILIZED", "3/3 DEATH SAVES", Ui.HEAL, false, 1.45], died = ["SLAIN", "3/3 FAILURES", Ui.HURT, true, 1.65],
		critical_failure = ["CRIT FAIL ✕✕", "ROLL 1 · " + tally, Ui.HURT, true, 1.4], failure = ["DEATH SAVE ✕", roll + tally, Ui.HURT, false, 1.35], success = ["DEATH SAVE ✓", roll + tally, Ui.HEAL, false, 1.35],
		stable_tick = ["STABLE", "UNCONSCIOUS", Ui.MISS, false, 1.15], blocked = ["HEAL BLOCKED", "CHILL TOUCH", Ui.HURT, false, 1.35]}.get(c.outcome, [])
	if how.is_empty(): return
	hud.numbers.say(f.top(), how[0], how[2], how[3], how[1], how[4])
	if c.outcome in ["revived", "stable"]: sounds.press("confirm")
	elif c.outcome in ["died", "critical_failure"]: sounds.press("reaction")

## Everything on the map stands still for a moment.
func hold(seconds: float) -> void: if not Settings.calm: _held = maxf(_held, seconds)

func forget() -> void:      # a new fight begins
	_map = ""
	hud.forget()

func _new_map(s: Dictionary, map: String) -> void:
	_map = map
	_sweep()
	fit()

func _sweep() -> void:
	scenery.clear()
	for f: Figure in figures.values(): f.queue_free()
	figures.clear()
	Roster.clear_rigs()
	for a: Actor in _spirits.values(): a.queue_free()
	_spirits.clear()
	for m: MeshInstance3D in _dropped.values(): m.queue_free()
	_dropped.clear()
	for b in _bolts: if is_instance_valid(b): b.queue_free()
	_bolts.clear()
	for w in _waiting: w.who.over.emit.call_deferred()
	_waiting.clear()
	played = ""
	settled = ""
	outcome = ""
	stay = false
	hovered = null
	land.forget()
	marks.forget()
	lights.forget()
	effects.forget()
	areas.forget()
	weather.forget()
	sounds.forget()
	_held = 0.0
	stage.target_to = Vector3.ZERO

func fit() -> void:
	var v := get_viewport().get_visible_rect().size if is_inside_tree() else Vector2(1920, 1080)
	var side: float = (state.width + state.height) / 2.0 if state else 15.0
	var free := v.x / (side * 2.0 + 3)
	stage.aside = 0.0
	if state.get("world") is Dictionary:      # between the portraits and the column of the story
		var left := Place.LEFT
		var right := Story.NARROW + 26
		stage.aside = (right - left) / 2
		free = (v.x - left - right) / (side * 2.0 + 1)
	stage.zoom_to = minf(free, v.y / (side * 1.26 + 2.5))
	stage.look(0)

## Everybody stands where the server says.  Small differences are walked, others are set at once.
func _put_right(f: Figure, pb: Dictionary) -> void:
	if f.route: return
	var u := f.unit
	var at := spot(u, u.position.x, u.position.y, feet(u))
	if pb.get("defender_id") == u.id and pb.get("defender_origin") is Dictionary: at = spot(u, pb.defender_origin.x, pb.defender_origin.y, pb.get("defender_origin_height_feet") if pb.get("defender_origin_height_feet") else 0.0)
	var d := f.position.distance_to(at)
	if d > .01:
		if d < 2.4 and not f.scenery and not f.down and not state.deployment_pending: f.go([at] as Array[Vector3])
		else: f.position = at
	if not f.busy() and not f.route: f.turn_to = Figure.angle(u.get("facing", "S"))

func _struck_in(pb: Dictionary) -> bool: return pb.get("kind") == "combat"

## The server never says that a sandbox fight is over (it goes on taking turns).  So this only reads its lists: is one of our own still up, is an enemy still up in sight?
func _judge(s: Dictionary) -> void:
	if s.get("world") is Dictionary or s.has("campaign"):      # in an adventure the story says how it ended
		outcome = ""
		return
	if Link.playback_of(s): return      # while somebody acts, what was found before stays
	var was := outcome
	outcome = ""
	if s.deployment_pending or not s.initiative_order: return
	var own: Array = s.units.filter(func(u: Dictionary) -> bool: return u.controller == "player" and not u.get("bystander", false))
	if own and own.all(func(u: Dictionary) -> bool: return u.hp <= 0): outcome = "lost"
	else:
		var foes: Array = s.units.filter(func(u: Dictionary) -> bool: return u.controller == "ai" and not u.get("bystander", false))
		if foes and foes.all(func(u: Dictionary) -> bool: return u.hp <= 0): outcome = "won"
	if outcome == "": stay = false
	elif stay: outcome = ""
	if outcome and outcome != was: may_stop = false

func _paint() -> void:
	marks.show_state(state, acting, height)
	lights.show_state(state)
	areas.show_state(state)
	weather.show_state(state)
	sounds.show_state(state)
	var foes := Clicks.targets(state) if not acting else {}
	var asks: Variant = state.get("pending_decision")
	var matters: Array = [asks.unit_id, asks.get("trigger_unit_id")] if asks is Dictionary else []      # while somebody may react, the others step back
	_show_spirits()
	_show_dropped()
	if not _struck_in(Link.playback_of(state)): effects.show_state(state)
	for f: Figure in figures.values():
		if f.lamp: f.lamp.visible = marks.sees(Vector2i(int(f.unit.position.x), int(f.unit.position.y)))
		if f.actor is Thing: f.actor.cover(f.span, Vector2i(int(f.unit.position.x), int(f.unit.position.y)), self)
		if f.ring == null: continue
		f.show_signs(foes.get(f.id, {}))
		f.actor.shade((.78 if f.hp <= 0 else 1.0) * (.62 if matters and not f.id in matters else 1.0))
		f.ring.visible = f.id == state.selected_unit_id or (f.id == state.active_unit_id and not state.deployment_pending)
		f.ring.set_instance_shader_parameter("colour", Marks.RED if f.unit.controller == "ai" else Marks.GOLD)
	hud.show_state(state)
	_point()

# ---------------------------------------------------------------- weapons that float by themselves
var _spirits := {}      ## id of the caster -> the weapon
func _show_spirits() -> void:
	var want := {}
	for u: Dictionary in state.units: if u.get("spiritual_weapon_x") != null and u.get("spiritual_weapon_y") != null: want[u.id] = u
	for id: String in _spirits.keys():
		if not want.has(id):
			_spirits[id].queue_free()
			_spirits.erase(id)
	for id: String in want:
		var at := land.on(want[id].spiritual_weapon_x, want[id].spiritual_weapon_y) + Vector3(0, .5, 0)
		if not _spirits.has(id):
			var a := Kinds.make("spiritual_weapon")
			a.position = at
			add_child(a)
			_spirits[id] = a
		_spirits[id].set_meta("to", at)
		_spirits[id].heading = Figure.angle(want[id].get("facing", "S"))

func _move_spirits(dt: float) -> void:
	for a: Actor in _spirits.values():
		var to: Vector3 = a.get_meta("to")
		a.position = to if dt == 0 else a.position.move_toward(to + Vector3(0, .07 * sin(_clock * 2.2), 0), dt * 6)
		a.update(dt)

# ---------------------------------------------------------------- dropped weapons and shields on the ground
var _dropped := {}      ## key -> MeshInstance3D
func _show_dropped() -> void:
	var want := {}
	if not HeroLook.card().is_empty():
		for u: Dictionary in state.units:
			if u.get("concealed", false): continue
			if u.get("dropped_weapon", false) and not Figure.lies(u) and u.get("dropped_weapon_at") is Dictionary:
				var eq := Roster.equipped_of(state, u.id) if Roster.has(u) else {}
				var item_id: String = eq.sets[eq.active].main_hand if not eq.is_empty() else str(u.get("equipped_weapon_id", ""))
				var mesh_name := HeroGear.mesh_of(item_id, "main", false)
				if mesh_name != "":
					var pos: Dictionary = u.dropped_weapon_at
					want["%s:main:%s" % [u.id, mesh_name]] = {mesh = mesh_name, x = int(pos.x), y = int(pos.y), slot = 0}
			var items: Variant = u.get("dropped_held_items")
			if items is Array:
				for i in items.size():
					var d: Variant = items[i]
					if not (d is Dictionary and d.get("position") is Dictionary): continue
					var hand := "off" if d.get("held_slot") == "off_hand" else "main"
					var mesh_name := HeroGear.mesh_of(str(d.get("item_id", "")), hand, false)
					if mesh_name != "":
						var pos: Dictionary = d.position
						want["%s:held:%d:%s" % [u.id, i, mesh_name]] = {mesh = mesh_name, x = int(pos.x), y = int(pos.y), slot = i}
	for k: String in _dropped.keys():
		if not want.has(k):
			_dropped[k].queue_free()
			_dropped.erase(k)
	for k: String in want:
		var w: Dictionary = want[k]
		var tile := Vector2i(w.x, w.y)
		if not _dropped.has(k):
			var m := HeroModel.weapon_prop(w.mesh)
			var slot_i := int(w.slot)
			var spread: float = .22 * (slot_i % 3 - 1) if slot_i > 0 else .16
			m.rotation = Vector3(-PI / 2, .45 + slot_i * 1.1, 0)
			m.position = land.on(w.x, w.y) + Vector3(spread, .035, .14)
			add_child(m)
			_dropped[k] = m
		_dropped[k].visible = marks.sees(tile)

# ---------------------------------------------------------------- walking
func _walk(pb: Dictionary, key: String) -> void:
	var f: Figure = figures.get(pb.unit_id)
	if f == null or pb.path.size() < 2:      # hidden: there is nothing to show, the server goes on at once
		_confirm("settle_move", pb, key)
		return
	_bring_into_view(f)
	var high: Variant = pb.get("altitudes_feet")
	var way: Array[Vector3] = []
	for i: int in pb.path.size(): way.append(spot(f.unit, pb.path[i].x, pb.path[i].y, high[i] if high else feet(f.unit)))
	while f.busy(): await get_tree().process_frame
	if played != key or not is_instance_valid(f): return
	f.position = way[0]
	for id: String in pb.get("companions", {}):
		var c: Figure = figures.get(id)
		if c == null: continue
		var with: Array[Vector3] = []
		for p: Dictionary in pb.companions[id]: with.append(spot(c.unit, p.x, p.y))
		if with.size() > 1: c.go(with.slice(1))
	f.speed = 4.6 * maxf(1.0, f.actor.tall / 1.9)
	f.go(way.slice(1))
	await f.arrived
	if played == key: _confirm("settle_move", pb, key)

## Ends the hero's own walk at the nearest tile of the way.
func stop_walk() -> void:
	var pb := Link.playback_of(state)
	if pb.get("kind") != "move" or not pb.get("cancellable", false) or settled == played or played.begins_with("stopped "): return
	var f: Figure = figures.get(pb.unit_id)
	if f == null: return
	var best := 0
	for i: int in pb.path.size(): if spot(f.unit, pb.path[i].x, pb.path[i].y).distance_to(f.position) < spot(f.unit, pb.path[best].x, pb.path[best].y).distance_to(f.position): best = i
	var stop := {x = int(pb.path[best].x), y = int(pb.path[best].y)}
	settled = played
	played = "stopped " + played
	f.stop()
	may_stop = false
	var high: Variant = pb.get("altitudes_feet")
	if pb.get("height_cancel_required", false) and high:
		stop.height_feet = high[best]
		wish.emit({type = "flight_cancel", stop = stop}, pb)
	else: wish.emit({type = "cancel_move", stop = stop}, pb)

func _confirm(what: String, pb: Dictionary, key: String) -> void:
	if settled == key: return      # each movement is confirmed once
	settled = key
	wish.emit({type = what}, pb)

# ---------------------------------------------------------------- blows
func _fight(pb: Dictionary, key: String) -> void:
	var a: Figure = figures.get(pb.attacker_id)
	var hits: Array = pb.get("target_results", [])
	if hits.is_empty() and figures.has(pb.defender_id):
		hits = [{unit_id = pb.defender_id, damage = pb.damage, heal = pb.get("heal", 0), outcome = pb.outcome, critical = pb.get("critical", false), save_success = pb.get("save_success"), downed = pb.outcome == "hit" and figures[pb.defender_id].unit.hp <= 0}]
	var first: Figure = figures.get(pb.defender_id)
	if a: _bring_into_view(a)
	elif first: _bring_into_view(first)
	while (a and is_instance_valid(a) and (a.busy() or a.route)) or (first and is_instance_valid(first) and (first.route or (first.busy() and first != a))): await get_tree().process_frame
	if played != key: return
	if a: a.turn_to = Figure.angle(pb.attacker_facing)
	if first and first != a and not first.down: first.turn_to = Figure.angle(pb.defender_facing)
	await wait(.14)
	if played != key: return
	if pb.get("defender_origin") is Dictionary:      # pushed or pulled
		if first:
			first.speed = 6.0
			first.go([spot(first.unit, first.unit.position.x, first.unit.position.y, feet(first.unit))] as Array[Vector3])
			first.actor.walk(false)
		await wait(.5)
		_land(pb, hits, a, 0)
		await wait(.6)
		if played == key: _confirm("settle_combat", pb, key)
		return
	var far: bool = pb.get("delivery") == "projectile" and pb.get("projectile") is Dictionary
	var spell: bool = pb.get("ability_id", "") != "" or not pb.get("delivery", "melee") in ["melee", "projectile"] or (far and pb.projectile.get("style", "orb") != "missile")
	var act := {blow = 0.0, end = 0.0, blows = [0.0]}
	if a and not a.down: act = a.actor.cast() if spell else a.actor.attack(int(pb.id))
	sounds.swing(pb, a)
	var began := _clock
	var guards := []      # whoever is missed lifts the shield in time
	for h: Dictionary in hits:
		var t: Figure = figures.get(h.unit_id)
		if t and t != a and not t.down and h.get("outcome") == "miss" and h.get("damage", 0) == 0 and h.get("heal", 0) == 0: guards.append(t)
	var fly := 0.0
	var bolt: Bolt
	if far and a:
		await wait(act.blow)
		if played != key: return
		var goal: Vector3 = first.middle() if first else spot({}, pb.projectile.target.x, pb.projectile.target.y) + Vector3(0, 1, 0)
		var past := marks.place(pb.projectile.miss_end.x, pb.projectile.miss_end.y) + Vector3(0, .12, 0)
		if pb.outcome == "miss" and past.distance_to(goal) > .5: goal += (past - goal).cross(Vector3.UP).normalized() * .42      # beside the one who was meant
		bolt = Bolt.new(pb.projectile, a.actor.muzzle(), goal)
		if pb.outcome == "miss": bolt.beyond = past
		add_child(bolt)
		sounds.shot(pb, a)
		_bolts.append(bolt)
		fly = bolt.lasts
	var left: float = fly if far else act.blow
	var lead := 0.0
	for t: Figure in guards: lead = maxf(lead, _guard_time(t))
	lead = minf(lead, left)
	await wait(left - lead)
	if played != key: return
	for t: Figure in guards: if is_instance_valid(t): t.actor.block()
	await wait(lead)
	if played != key: return
	_land(pb, hits, a, _clock - began - fly)
	var rest: float = act.end - act.blow - fly
	await wait(clampf(rest, .45, .7))
	if played == key: _confirm("settle_combat", pb, key)

static func _guard_time(f: Figure) -> float:
	if f.actor is Model: return (f.actor.card.animations.get("defend", {}).get("hit", [.1]) as Array)[0]
	return .1

## The blow lands: number, reaction and loss of hit points in the same moment.
func _land(pb: Dictionary, hits: Array, a: Figure, after: float) -> void:
	effects.land(pb, hits, a)
	sounds.blow(pb, hits, a, hits.size() >= 2)
	_saves(state)
	log_blows.append({id = pb.id, attacker = pb.attacker_id, after = after, card = a.actor.card.get("animations", {}).get("attack", {}).get("hit", []) if a and a.actor is Model else [], clip = a.actor.time if a else -1.0, frame = Engine.get_process_frames()})
	for h: Dictionary in hits:
		var t: Figure = figures.get(h.unit_id)
		if t == null: continue
		var at := t.top()
		var own: bool = t.unit.controller == "player"
		var crit: bool = h.get("critical", false)
		if h.get("heal", 0) > 0: hud.numbers.say(at, "+%d" % h.heal, Ui.HEAL)
		elif h.get("damage", 0) > 0:
			hud.numbers.say(at, "%d%s" % [h.damage, "!" if crit else ""], Ui.ACCENT if crit else Ui.HURT if own else Color("#F3E9D2"), crit, "SAVED · HALF" if h.get("save_success") else "CRIT" if crit else "")
			t.actor.flash(.24)
		elif h.get("outcome") == "miss" or h.get("save_success"): hud.numbers.say(at, "SAVED" if h.get("save_success") else "MISS", Ui.MISS)
		var was := t.down
		t.settle()
		if not was and not t.down and h.get("damage", 0) > 0 and t != a: t.actor.hit()
	hud.show_state(state)
	if hovered: hud.look_at_unit(hovered, {})
	blow_landed.emit(log_blows[-1])

func _bring_into_view(f: Figure) -> void:
	if f == null: return
	var v := get_viewport().get_visible_rect().size
	var p := stage.camera.unproject_position(f.position)
	var edge := Vector2(0, 0) if Settings.calm else Vector2(.12, .2)      # with less movement only if one could not see it at all, and then at once
	if p.x < v.x * edge.x or p.x > minf(v.x * (1 - edge.x), v.x - 2 * stage.aside - Place.LEFT if stage.aside else INF) or p.y < v.y * edge.y or p.y > v.y * (1 - maxf(edge.y, .12)): stage.show_place(f.position)

# ---------------------------------------------------------------- every frame
func _process(dt: float) -> void: step(dt * pace)

func step(dt: float) -> void:
	if telling:      # nothing moves but the picture of the place
		sounds.step(dt)
		hud.step(dt)
		return
	var real := dt
	if _held > 0:
		_held -= dt
		dt = 0.0001
	_clock += dt
	stage.look(real)
	land.step(real)
	marks.step(real)
	lights.step(real)
	effects.step(real)
	areas.step(real)
	sounds.step(real)
	for f: Figure in figures.values():
		f.set_height(land)
		f.update(dt)
	_move_spirits(dt)
	for i in range(_bolts.size() - 1, -1, -1):
		if is_instance_valid(_bolts[i]) and not _bolts[i].is_queued_for_deletion():
			_bolts[i].step(dt, stage)
			effects.trail(_bolts[i], dt)
		else: _bolts.remove_at(i)
	for i in range(_waiting.size() - 1, -1, -1):
		if i < _waiting.size() and _waiting[i].at <= _clock:
			var w: Waiter = _waiting[i].who
			_waiting.remove_at(i)
			w.over.emit()
	if _skip_at > 0 and _clock >= _skip_at:
		_skip_at = -1.0
		if not acting: wish.emit({type = "end_turn"}, {})
	_thin(real)
	hud.step(real)

## What stands in front of somebody turns thin, as in the browser version and the demo.
func _thin(dt: float) -> void:
	var cam := stage.camera
	var rects: Array[Rect2] = []
	var deep: Array[float] = []
	var toward := cam.global_basis.z
	for f: Figure in figures.values():
		if f.scenery: continue
		rects.append(_patch(f.position, f.actor.tall * (.35 if f.down else .8), .5))
		deep.append(f.position.dot(toward))
	for s: Figure in figures.values():
		if not s.scenery or s.actor.tall < 1.0: continue
		_fade(s.actor, s.position, rects, deep, toward, dt)
	for a: Actor in scenery.edges.values():
		if a.tall >= 1.0: _fade(a, a.position, rects, deep, toward, dt)

func _fade(a: Actor, at: Vector3, rects: Array[Rect2], deep: Array[float], toward: Vector3, dt: float) -> void:
	var r := _patch(at, a.tall * .92, a.wide * .8)
	var d := at.dot(toward)
	var hides := false
	for i in rects.size(): if d > deep[i] + .2 and r.intersects(rects[i]): hides = true
	a.see(move_toward(a.seen, .25 if hides else 1.0, dt * 4))

func _patch(p: Vector3, tall: float, wide: float) -> Rect2:
	var a := stage.camera.unproject_position(p)
	var b := stage.camera.unproject_position(p + Vector3(0, tall, 0))
	var w := wide * stage.zoom
	return Rect2(a.x - w / 2, b.y, w, a.y - b.y)

# ---------------------------------------------------------------- mouse and keys
func tile_under(at: Vector2) -> Vector2i:
	for y in land.steps():      # the highest ground is nearest to the eye
		var g := stage.under(at, y)
		var t := land.tile_at(g.x, g.z)
		if land.inside_map(t) and is_equal_approx(land.top_of(t), y): return t
	return Vector2i(-1, -1)

## The tile a click means.  The ground decides, except when the mouse is on the body of somebody who can be attacked: then it is their tile.
func aim(at: Vector2) -> Vector2i:
	var foes := Clicks.targets(state)
	var best: Figure
	for f: Figure in figures.values():
		if not foes.has(f.id): continue
		if _patch(f.position, f.actor.tall * (.35 if f.down else 1.0), minf(1.6, f.actor.tall * .5)).has_point(at) and (best == null or f.position.dot(stage.camera.global_basis.z) > best.position.dot(stage.camera.global_basis.z)): best = f
	return Vector2i(int(best.unit.position.x), int(best.unit.position.y)) if best else tile_under(at)

func _point() -> void:
	if state.is_empty() or telling: return
	var quiet := acting or asks()
	var by_key := {} if quiet else Keys.seen(state, focus)
	hover_tile = by_key.tile if by_key else Vector2i(-1, -1) if _mouse.x < 0 else aim(_mouse)
	var foes := Clicks.targets(state) if not acting else {}
	var on := Clicks.unit_on(state, hover_tile.x, hover_tile.y, foes) if hover_tile.x >= 0 else {}
	var now: Figure = figures.get(on.get("id", ""))
	if hovered and is_instance_valid(hovered) and hovered != now: hovered.actor.rim(Color.BLACK)
	hovered = now
	if hovered and not hovered.scenery: hovered.actor.rim(Color(.5, .09, .04) if foes.has(hovered.id) else Color(.045, .038, .022))
	hud.look_at_unit(hovered, foes.get(hovered.id, {}) if hovered else {})
	var what := {} if quiet or hover_tile.x < 0 else Clicks.tile(state, hover_tile.x, hover_tile.y, height)
	Input.set_default_cursor_shape(Input.CURSOR_ARROW if by_key else Input.CURSOR_CROSS if hovered and foes.has(hovered.id) else Input.CURSOR_POINTING_HAND if what.get("action") or what.has("walk") else Input.CURSOR_ARROW)
	marks.focus(by_key)
	if by_key: marks.point(Vector2i(-9, -9))
	elif hovered and not hovered.scenery: marks.point(Vector2i(int(on.position.x), int(on.position.y)), hovered.span, Marks.RED if foes.has(hovered.id) else Color("#E6D9B4"))
	else: marks.point(hover_tile if what.get("action") or what.has("walk") or hover_tile.x < 0 else Vector2i(-9, -9))
	var mode: String = Keys.stops(state, height).mode if by_key else ""
	hud.tell_focus(Keys.told(state, focus, mode) if by_key else "", Keys.hint(mode) if by_key else "")
	var way: Variant = null
	if (what.get("action") if what.get("action") else {}).get("type") == "move": way = state.reachable_routes.get("%d,%d" % [hover_tile.x, hover_tile.y])
	marks.way(way.get("path", []) if way else [])
	way_costs = ""
	if way:
		way_costs = _number(way.get("cost", 0))
		for u: Dictionary in state.units: if u.id == state.selected_unit_id and u.get("movement_remaining") != null: way_costs += " / " + _number(u.movement_remaining)
func point_again() -> void: _point()
## The mouse as if it were on a place of the map (for pictures).
func point_at(place: Vector3) -> void:
	_mouse = stage.camera.unproject_position(place)
	_point()

static func _number(n: float) -> String: return str(int(n)) if is_equal_approx(n, roundf(n)) else "%.1f" % n

## A question is open that has to be answered first.
func asks() -> bool: return state.get("pending_decision") is Dictionary or not Clicks.list(state, "initiative_ties").is_empty() or hud.covered()

func click(at: Vector2) -> void:
	if state.is_empty() or acting or asks(): return
	var t := aim(at)
	if t.x >= 0: click_tile(t)

func click_tile(t: Vector2i) -> void: choose(Clicks.tile(state, t.x, t.y, height))

## Does what Clicks says a tile, a right click or a portrait means.
func choose(r: Dictionary) -> void:
	var was := inspected
	if r.has("inspect"): inspected = r.inspect if r.inspect else ""
	if r.get("say"): hud.say(r.say)
	if r.has("walk"): hud.walk.pick(r.walk)
	if r.get("first"): wish.emit(r.first, {})
	if r.get("action"): wish.emit(r.action, {})
	elif inspected != was: hud.show_state(state)

func fly_at(feet_: Variant) -> void:
	height = feet_
	focus = {}
	_paint()

## The hero comes into view if a list that opens would cover them.
func show_hero() -> void:
	if telling: return
	var f: Figure = figures.get(state.get("selected_unit_id"))
	if f and hud.over_controls(stage.camera.unproject_position(f.position)): stage.show_place(f.position)

## A key while the map has the keyboard.  True if it belongs to the map.
func key(e: InputEventKey) -> bool:
	var r := Keys.press(e, focus, state, acting or asks(), height)
	if r.used:
		_mouse = Vector2(-1, -1)      # one pointer at a time
		focus = r.focus
		if focus: _show_tile(Keys.tile_of(state, focus))
		_point()
		if r.get("tile", Vector2i(-1, -1)).x >= 0: click_tile(r.tile)
	return r.used

## The map moves if the place is outside the picture or below the controls.
func _show_tile(t: Vector2i) -> void:
	var p := stage.camera.unproject_position(marks.place(t.x, t.y))
	var v := get_viewport().get_visible_rect().size
	if not Rect2(Vector2(60, 60), v - Vector2(120, 120)).has_point(p) or hud.over_controls(p): stage.show_place(marks.place(t.x, t.y))

## Esc: first the focus, then a walk stops, or the weapon or spell is put away.
func escape() -> void:
	if state.is_empty() or telling: return
	focus = {}
	if acting:
		if may_stop: stop_walk()
	elif Walk.on(state) and hud.walk.tile: hud.walk.pick({})
	elif not asks() and state.get("armed_action_id") and state.get("selected_unit_id"): wish.emit(Clicks.disarm(state), {})
	_point()

func _unhandled_input(e: InputEvent) -> void:
	if telling: return
	if e is InputEventMouse: _mouse = e.position
	if e is InputEventMouseMotion and e.relative != Vector2.ZERO: focus = {}      # the mouse takes over
	if state.is_empty(): return
	if stage.steer(e):
		stage.target_to = stage.target_to.clamp(Vector3(-marks.w, 0, -marks.h) * .75, Vector3(marks.w, 0, marks.h) * .75)
		_point()
		return
	if e is InputEventMouseMotion: _point()
	elif e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
		if e.pressed:
			_down_at = e.position
			hud.map.grab_focus(true)
		elif e.position.distance_to(_down_at) < 8:
			focus = {}
			if e.button_index == MOUSE_BUTTON_LEFT: click(e.position)
			elif not acting and not asks():
				var t := aim(e.position)
				if t.x >= 0:
					var r := Clicks.right(state, t.x, t.y)
					if r.get("action"): sounds.press("click")
					choose(r)
