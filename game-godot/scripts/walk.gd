class_name Walk extends Part
## The room map of the campaign (QuietRoom.tsx): outside a fight a hero walks through a measured room, climbs, or strikes at an object there.  The map itself is the one of a fight; this is the panel beside it.
## Where the hero can go, how long it takes and what can be struck is listed by the server; here only one of it is chosen.
const WIDE := 440.0
var layer := ""      ## the height that is shown, in words
var _liked := ""      ## the height the player has chosen; not every hero can go there
var tile := {}      ## the destination that was chosen, or {}
var _sure := {}      ## an attack that waits for one more word: {text, intent}
var _of := ""

static func on(s: Dictionary) -> bool: return s.get("arena") == "room"

static func level(target: Dictionary) -> String: return "Fly · %s ft" % Gear.number(target.height_feet) if target.kind == "flight" else "Walk · %s ft" % Gear.number(target.support_feet)

static func _levels(s: Dictionary) -> Array:
	var r := []
	for d: Dictionary in s.walk.destinations: if not level(d.target) in r: r.append(level(d.target))
	return r

## The state of the room as the map can show it: the destinations of this height are the tiles one can reach.
func prepared(s: Dictionary) -> Dictionary:
	var of := "%s %d %s" % [s.campaign.id, s.campaign.revision, s.walk.hero]
	if of != _of:
		_of = of
		tile = {}
		_sure = {}
	var all := _levels(s)
	layer = _liked if _liked in all else all[0] if all else layer
	var r := s.duplicate()
	for k: String in ["strike_tiles", "ability_tiles", "ability_points", "area_aim_tiles", "flight_moves", "attackable_unit_ids", "initiative_order", "initiative_ties"]: r[k] = []
	r.reachable_tiles = _here(s).map(func(d: Dictionary) -> Dictionary: return {x = d.target.x, y = d.target.y}) if s.walk.get("pending") == null and not _sure else []
	r.chosen_tiles = [tile] if tile else []
	r.reachable_routes = {}
	r.armed_action_id = null
	r.auto_end_turn = false
	r.selected_unit_id = s.walk.hero
	r.active_unit_id = s.walk.hero
	return r

func _here(s: Dictionary) -> Array: return s.walk.destinations.filter(func(d: Dictionary) -> bool: return level(d.target) == layer)

func _chosen(s: Dictionary) -> Dictionary:
	if tile: for d: Dictionary in _here(s): if d.target.x == tile.x and d.target.y == tile.y: return d
	return {}

func _again() -> void: hud.keep_focus(battle.show_state.bind(battle.state))

## A tile was chosen on the map; choosing it again, or null, lets it go.
func pick(at: Dictionary) -> void:
	tile = {} if at == tile else at
	_again()
	if tile and hud.by_keyboard: hud.go_to("WalkNow")

func show_state(s: Dictionary) -> void:
	if not on(s):
		build(null, Callable())
		return
	var c: Dictionary = s.campaign
	build([s.walk, c.view.actions, s.get("room"), layer, tile, _sure, battle.may_stop, battle.acting], _build.bind(s))

func _emit(intent: Dictionary) -> void:
	tile = {}
	_sure = {}
	hud.act.emit({type = "intent", intent = intent})

func _build(s: Dictionary) -> void:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Ui.box(Color(Ui.PANEL, .96), Ui.BORDER, 14, 10))
	add_child(p)
	var v := Ui.column(9)
	p.add_child(v)
	var c: Dictionary = s.campaign
	var moves: bool = s.walk.get("pending") != null
	var loads: bool = s.walk.get("loads", false) or s.room.get("hero", s.walk.hero) != s.walk.hero
	v.add_child(Ui.label(c.view.name.text, 21, Ui.ACCENT, Ui.display()))
	var line := Ui.row(7)
	line.add_child(waits(Ui.button("Back to scene", "RoomBack", func() -> void: hud.room.emit(null, null, false)), not moves) if not loads else Ui.button("Back to scene", "RoomBack", func() -> void: hud.room.emit(null, null, false)))
	for w: Array in [["↺ Q", "TurnLeft", -1, "Rotate left"], ["↻ E", "TurnRight", 1, "Rotate right"]]: line.add_child(Ui.button(w[0], w[1], func() -> void: hud.turn.emit(w[2]), "small", w[3]))
	if battle.may_stop: line.add_child(Ui.button("Stop moving", "CancelMove", func() -> void: hud.cancel.emit(), "gold"))
	v.add_child(line)
	if moves: return
	if loads:
		var l := Ui.label("Loading destinations…", 17, Color("#D9CDB1"))
		l.accessibility_live = AccessibilityServer.LIVE_POLITE
		v.add_child(l)
	if s.walk.get("loads", false): return
	if _sure:
		v.add_child(Ui.words(_sure.text, WIDE, 18, Ui.TEXT))
		var yes := Ui.row(8)
		yes.add_child(waits(Ui.button("Confirm attack", "StrikeYes", func() -> void: _emit(_sure.intent), "rust")))
		yes.add_child(waits(Ui.button("Cancel", "StrikeNo", func() -> void:
			_sure = {}
			_again())))
		v.add_child(yes)
		return
	v.add_child(Ui.label("Moving hero", 16, Ui.SOFT))
	v.add_child(Camp.heroes(self, s.walk.heroes.map(func(id: String) -> Dictionary: return {id = id, name = District.called(c, id, id)}), s.walk.hero, WIDE, "Walker", true, func(id: String) -> void: if id != battle.state.walk.hero: hud.room.emit(id, null, true)))
	var all := _levels(s)
	if all:
		v.add_child(Ui.label("Movement height", 16, Ui.SOFT))
		var heights := Ui.row(6, true)
		heights.custom_minimum_size.x = WIDE
		for l: String in all:
			var b := Ui.choice(l, "Layer_" + l, l == layer, func() -> void:
				_liked = l
				tile = {}
				_again())
			b.set_meta("group", "layers")
			heights.add_child(waits(b))
		v.add_child(heights)
	else: v.add_child(Ui.words("%s cannot move anywhere from here." % District.called(c, s.walk.hero, s.walk.hero), WIDE, 17, Ui.SOFT))
	var by := {}
	for a: Dictionary in c.view.actions: by[a.id] = a
	var d := _chosen(s)
	if d:
		var n := int(d.duration_rounds)
		v.add_child(waits(Ui.button("Move · %d %s" % [n, "round" if n == 1 else "rounds"], "WalkNow", func() -> void: _emit({type = "quiet_move_begin", hero = s.walk.hero, target = d.target}), "gold")))
		for w: Dictionary in Clicks.list(d, "web_approaches"):
			var what := Clicks.unit(s, w.object_id)
			if by.has(w.action) and what: v.add_child(waits(Ui.button("%s · %s" % [by[w.action].label.text, what.name], "Web_" + w.object_id, func() -> void: _emit({type = "quiet_move_begin", hero = s.walk.hero, target = d.target, web_approach = w}))))
	elif all: v.add_child(Ui.words("Choose a highlighted tile.", WIDE, 17, Color("#D9CDB1")))
	var only: Variant = s.get("room", {}).get("action")
	var strikes := 0
	for a: Dictionary in Clicks.list(s.walk, "object_attacks"):
		var what := Clicks.unit(s, a.target)
		if not by.has(a.action) or only and a.action != only or what.is_empty(): continue
		if strikes == 0:
			var l := ColorRect.new()
			l.color = Color("#4A3D2F")
			l.custom_minimum_size.y = 1
			v.add_child(l)
		strikes += 1
		var act: Dictionary = by[a.action]
		v.add_child(Camp.line(self, "Strike_%s_%s_%s" % [a.action, a.target, a.operation.attack.kind], "%s · %s · %s" % [act.label.text, what.name, a.label], true, func() -> void:
			var intent := {type = "object_round_begin", action = act.id, operation = a.operation}
			if act.get("confirmation") is Dictionary:
				_sure = {text = act.confirmation.text, intent = intent.merged({confirmed = true})}
				_again()
				if hud.by_keyboard: hud.go_to("StrikeYes")
			else: _emit(intent), WIDE, "strikes"))
