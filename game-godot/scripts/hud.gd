class_name Hud extends CanvasLayer
## The controls of a fight, put together from their pieces: Order above, Party and Corner on the left, Record on the right, Dock below, Questions in between, Hover by the mouse.
## In an adventure the Story lies on the right.  Between the fights only the Place, the Party and the Story are there.
## Texts and order as in the browser version.  Also decides where the keyboard is: on the map, on a button, or inside a question.
signal act(action: Dictionary)
signal again      ## a new fight
signal turn(way: int)
signal cancel
signal menu      ## back to the main menu; the fight stays where it is
signal leave_road      ## leave the current road adventure back to the Ash valley map
signal save      ## the adventure is saved by hand
signal room(hero: Variant, action: Variant, again: bool)      ## the room map of the campaign: opens with this hero, closes with null; again: another hero walks

var battle: Battle
var parts: Array[Part] = []
var root := Control.new()
var map := Control.new()      ## holds the keyboard while it moves on the map
var top := VBoxContainer.new()
var order: Order
var party: Party
var corner: Corner
var log_box: Record
var dock: Dock
var questions: Questions
var help: Help
var place := Place.new()
var story: Story      ## of the adventure or of the campaign, whichever is played
var tale: Story
var district: District
var camp: Camp
var defeat: Defeat
var gear: Gear
var large_map: Story.LargeMap
var level: Level
var prepare: Level.Prepare
var risen: Part      ## says that a new level is done, until it is sent away
var sheets: Array[Sheet] = []
var walk: Walk      ## the room map of the campaign
var round_: Part      ## the end of a cast or of a round against an object, outside a fight
var card: Hover
var note := Label.new()
var waits := Callable()      ## for how long the server has been asked
var slow := PanelContainer.new()      ## says so when that takes long
var cue := PanelContainer.new()      ## what the keyboard is on
var numbers: Numbers
var signs: Signs
var by_keyboard := false:      ## the last choice came from the keyboard: show where it is
	set(on):
		if on != by_keyboard: Ui.follow(root, on)
		by_keyboard = on
var banner := VBoxContainer.new()      ## the turn that begins (TurnBanner.tsx)
var _cue_text := Ui.label("", 18, Color("#EDE5D2"), Ui.strong())
var _cue_hint := Ui.label("", 16, Color("#B0A287"))
var _note_left := 0.0
var _banner_age := 9.0
var _turn := {}
var _asked := ""
var _modals: Array[Dictionary] = []      ## open questions and sheets, the last on top: {who, back: where the keyboard was before}

func _init(battle_: Battle) -> void:
	battle = battle_
	root.name = "Root"
	root.theme = Ui.theme()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	root.add_child(place)
	signs = Signs.new(battle)
	root.add_child(signs)
	numbers = Numbers.new(battle.stage)
	root.add_child(numbers)
	map.name = "Map"
	map.set_anchors_preset(Control.PRESET_FULL_RECT)
	map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	map.focus_mode = Control.FOCUS_CLICK
	map.accessibility_name = "Battle map. Arrow keys or brackets move between legal choices, Enter selects, Escape cancels."
	map.gui_input.connect(func(e: InputEvent) -> void: if e is InputEventKey and e.pressed and battle.key(e): map.accept_event())
	map.draw.connect(func() -> void: if map.has_focus(true): map.draw_rect(Rect2(Vector2(2, 2), map.size - Vector2(4, 4)), Color("#C9A55C"), false, 2))
	map.focus_entered.connect(map.queue_redraw)
	map.focus_exited.connect(map.queue_redraw)
	root.add_child(map)
	questions = Questions.new(self, "Questions")
	party = Party.new(self, "Party", "Party")
	_place(party, Control.PRESET_TOP_LEFT, Vector2(14, 14))
	corner = Corner.new(self, "Corner")
	_place(corner, Control.PRESET_TOP_LEFT, Vector2(124, 14))
	order = Order.new(self, "Order", "Initiative order")
	top.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	top.grow_horizontal = Control.GROW_DIRECTION_BOTH
	top.offset_top = 12
	top.add_theme_constant_override("separation", 7)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(order)
	defeat = Defeat.new(self, "Defeat", "Defeat")
	top.add_child(defeat)
	risen = Part.new(self, "Risen")
	risen.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	top.add_child(risen)
	cue.add_theme_stylebox_override("panel", Ui.box(Color(.086, .075, .06, .94), Color(Ui.ACCENT, .65), 14, 8))
	cue.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	cue.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cue.visible = false
	var line := Ui.row(16)
	_cue_text.accessibility_live = AccessibilityServer.LIVE_POLITE
	line.add_child(_cue_text)
	line.add_child(_cue_hint)
	cue.add_child(line)
	top.add_child(cue)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.add_theme_stylebox_override("normal", Ui.box(Color("#2D1410"), Ui.THREAT, 12))
	note.add_theme_color_override("font_color", Color("#F3B6A6"))
	note.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	note.accessibility_live = AccessibilityServer.LIVE_ASSERTIVE
	note.visible = false
	top.add_child(note)
	slow.add_theme_stylebox_override("panel", Ui.box(Color(.086, .075, .06, .94), Ui.BORDER, 14, 8))
	slow.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	slow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	slow.visible = false
	var wait := Ui.label("The game server is still working…", 17, Color("#D9CDB1"))
	wait.accessibility_live = AccessibilityServer.LIVE_POLITE
	slow.add_child(wait)
	top.add_child(slow)
	root.add_child(top)
	banner.set_anchors_preset(Control.PRESET_CENTER_TOP)
	banner.anchor_top = .2
	banner.anchor_bottom = .2
	banner.grow_horizontal = Control.GROW_DIRECTION_BOTH
	banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	banner.add_theme_constant_override("separation", 2)
	banner.draw.connect(_draw_banner)
	banner.visible = false
	root.add_child(banner)
	tale = Story.new(self)
	district = District.new(self)
	for t: Story in [tale, district]:
		t.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		_place(t, Control.PRESET_TOP_RIGHT, Vector2(-8, 10))
		t.anchor_bottom = 1
		t.below.grow_horizontal = Control.GROW_DIRECTION_BOTH
		t.below.grow_vertical = Control.GROW_DIRECTION_BEGIN
		_place(t.below, Control.PRESET_BOTTOM_LEFT, Vector2(0, -14))
	district.below.resized.connect(place.queue_redraw)
	story = tale
	log_box = Record.new(self, "Record")
	log_box.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_place(log_box, Control.PRESET_TOP_RIGHT, Vector2(-14, 14))
	dock = Dock.new(self)
	dock.grow_horizontal = Control.GROW_DIRECTION_BOTH
	dock.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_place(dock, Control.PRESET_CENTER_BOTTOM, Vector2(0, -12))
	questions.grow_horizontal = Control.GROW_DIRECTION_BOTH
	questions.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_place(questions, Control.PRESET_CENTER_BOTTOM, Vector2(0, -150))
	walk = Walk.new(self, "Walk", "Room map")
	_place(walk, Control.PRESET_TOP_LEFT, Vector2(14, 14))
	round_ = Part.new(self, "Round", "Action round")
	round_.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_place(round_, Control.PRESET_TOP_RIGHT, Vector2(-14, 14))
	card = Hover.new(self)
	root.add_child(card)
	large_map = Story.LargeMap.new(self)
	root.add_child(large_map)
	gear = Gear.new(self)
	root.add_child(gear)
	prepare = Level.Prepare.new(self)
	root.add_child(prepare)
	level = Level.new(self)
	camp = Camp.new(self)
	root.add_child(level)
	root.add_child(camp.sure)
	help = Help.new(self)
	root.add_child(help)

func _place(c: Control, where: Control.LayoutPreset, by: Vector2) -> void:
	root.add_child(c)
	c.set_anchors_preset(where)
	c.offset_left = by.x
	c.offset_right = by.x
	c.offset_top = by.y
	c.offset_bottom = by.y

func _ready() -> void:
	map.grab_focus.call_deferred(true)
	root.resized.connect(func() -> void: if battle.state: show_state(battle.state))

func say(text: String) -> void:
	for l in sheets: if text and l.hear(text): return      # what was asked from a sheet is answered there
	note.text = text
	note.visible = text != ""
	_note_left = 6.0

# ---------------------------------------------------------------- the turn that begins
## Says whose turn begins, never while heroes are placed and never when a fight is shown for the first time.
func _announce(s: Dictionary) -> void:
	if s.get("arena", "combat") != "combat": return      # no turns there
	var now := {fight = "%s %s" % [s.session_instance, battle._map], round = int(s.round_number), side = s.get("active_side", "player")}
	var was := _turn
	_turn = now
	if s.deployment_pending or now.round <= 0 or was.get("fight") != now.fight: return
	var who := ""
	for u: Dictionary in s.units: if u.id == s.get("active_unit_id") and not u.get("concealed", false): who = u.name
	var foe: bool = now.side == "enemy"
	if now.round > was.round: announce("Round %d" % now.round, "Enemy Turn" if foe else who if who else "Your Turn", foe)
	elif now.side != was.side: announce("Enemy Turn" if foe else "Your Turn", "" if foe else who, foe)

func announce(title: String, below: String, foe: bool) -> void:
	Ui.clear(banner)
	banner.set_meta("line", Ui.THREAT if foe else Ui.ACCENT)
	var big := Ui.label(title.to_upper(), 38, Color("#E7A08E") if foe else Ui.TEXT, Ui.display())
	big.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner.add_child(big)
	if below:
		var small := Ui.label(below, 18, Ui.SOFT)
		small.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		banner.add_child(small)
	_banner_age = 0.0
	banner.visible = true
	banner.reset_size()

func _draw_banner() -> void:      # a dark band that fades to both sides, with a thin line above and below
	var r := Rect2(Vector2(-160, -10), banner.size + Vector2(320, 20))
	var dark := Color(.08, .07, .06, .84)
	var none := Color(.08, .07, .06, 0)
	var line: Color = banner.get_meta("line", Ui.ACCENT)
	var x := [r.position.x, r.position.x + r.size.x * .22, r.position.x + r.size.x * .78, r.end.x]
	for i in 3:
		var a := none if i == 0 else dark
		var b := none if i == 2 else dark
		banner.draw_polygon([Vector2(x[i], r.position.y), Vector2(x[i + 1], r.position.y), Vector2(x[i + 1], r.end.y), Vector2(x[i], r.end.y)], [a, b, b, a])
	for y: float in [r.position.y + 5, r.end.y - 5]:
		var m := r.get_center().x
		banner.draw_polyline_colors([Vector2(m - 130, y), Vector2(m, y), Vector2(m + 130, y)], [Color(line, 0), line, Color(line, 0)], 1.5)

func step(dt: float) -> void:
	if banner.visible:
		_banner_age += dt
		banner.modulate.a = clampf(_banner_age / .12, 0, 1) * clampf((1.05 - _banner_age) / .25, 0, 1)
		if _banner_age > 1.05: banner.visible = false
	numbers.step(dt)
	signs.step(dt)
	slow.visible = waits.is_valid() and waits.call() > 2.0
	if note.visible:
		_note_left -= dt
		if _note_left <= 0: note.visible = false
	if story.visible:      # beside the picture as high as the window, in a fight down to what lies below
		story.offset_bottom = -(dock.size.y + 22) if story.fights else -10.0
		place.step(dt)
	if questions.visible: questions.offset_bottom = -(dock.size.y + 22 if dock.visible and dock.row.visible else 14.0)
	if log_box.get_parent() == root: log_box.offset_top = 14 + (round_.size.y + 8 if round_.visible else 0.0)
	corner.step()
	card.step()

# ---------------------------------------------------------------- the state of the game
func show_state(s: Dictionary) -> void:
	var explores: bool = s.get("mode") == "explore"
	story = district if s.has("campaign") else tale
	(tale if s.has("campaign") else district).show_state({})
	place.visible = explores
	place.right = Story.WIDE + 40
	if explores:
		place.show_state(s)
		story.below.offset_left = Place.LEFT
		story.below.offset_right = place.size.x - place.right - Place.EDGE
	else: _announce(s)
	for c: Control in [map, order, dock, signs, numbers]: c.visible = not explores
	if Walk.on(s): for c: Control in [order, dock]: c.visible = false
	if explores: for c: Control in [banner, card]: c.visible = false
	keep_focus(func() -> void:
		questions.show_state(s)
		story.show_state(s)
		defeat.show_state(s)
		order.show_state(s)
		party.show_state(s)
		corner.show_state(s)
		log_box.show_state(s)
		walk.show_state(s)
		_show_round(s)
		if not explores and not Walk.on(s): dock.show_state(s)
		for l in sheets: l.show_state(s)
		if not (district.arrival_sheet and district.arrival_sheet.visible): prepare.offer(s)
		for p in parts: p.busy(battle.acting or (questions.open() and not questions.is_ancestor_of(p) and p != questions)))
	var now := questions.about()
	if now == "": modal_over(questions)
	elif not _modals.any(func(m: Dictionary) -> bool: return m.who == questions): modal(questions)
	elif now != _asked and is_inside_tree(): questions.panel.grab_focus(true)
	_asked = now

## A cast or a round against an object outside a fight ends when the player says so (roundControls in app/page.tsx).
func _show_round(s: Dictionary) -> void:
	var kind: String = s.get("arena", "") if s.get("arena", "") in ["quiet_cast", "object_round"] else ""
	var of: Dictionary = s.campaign[kind] if kind else {}
	round_.build([kind, of.transaction_id, of.round_revision, of.can_finish, of.get("can_cancel"), of.get("remaining_strikes"), Clicks.option(s, of.get("ability_id"))] if kind else null, func() -> void:
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", Ui.box(Color(Ui.PANEL, .96), Ui.BORDER, 12, 8))
		round_.add_child(p)
		var v := Ui.column(8)
		p.add_child(v)
		var end := func(how: String) -> void: act.emit({type = "intent", intent = {type = kind + how, transaction_id = of.transaction_id, round_revision = of.round_revision}})
		if kind == "quiet_cast":
			v.add_child(Ui.label(Clicks.option(s, of.ability_id).get("label", "Spell casting"), 19, Ui.ACCENT, Ui.display()))
			var line := Ui.row(8)
			line.add_child(round_.waits(Ui.button("Finish cast", "RoundFinish", end.bind("_finish"), "gold"), of.can_finish))
			line.add_child(round_.waits(Ui.button("Cancel cast", "RoundCancel", end.bind("_cancel")), of.can_cancel))
			v.add_child(line)
			return
		v.add_child(Ui.label("%d attack remains." % of.remaining_strikes if of.remaining_strikes > 0 else "Action spent.", 17, Color("#E2D6BC")))
		v.add_child(round_.waits(Ui.button("Skip remaining attack and finish" if of.remaining_strikes > 0 else "Finish action round", "RoundFinish", end.bind("_finish"), "gold"), of.can_finish)))

## Another fight: nothing stays open from the one before.
func forget() -> void:
	dock.forget()
	story.forget()
	for l in sheets: l.close()
	prepare.start_anew()
	told_level("")
	if help.visible: help.close()

## Between two fights: the next one is announced anew.
func rest() -> void:
	_turn = {}
	tell_focus("", "")
	look_at_unit(null, {})
	dock.forget()
	if corner.open: corner.volumes(false)

func look_at_unit(f: Figure, aim: Dictionary) -> void: card.show_unit(f, aim)

## Says what became of a new level, until the player sends it away ("" = nothing any more).
func told_level(text: String) -> void:
	risen.build([text] if text else null, func() -> void:
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", Ui.box(Color(.13, .09, .05, .97), Ui.ACCENT, 14, 8))
		var line := Ui.row(14)
		var l := Ui.label(text, 18, Color("#F4E6C6"), Ui.strong())
		l.accessibility_live = AccessibilityServer.LIVE_POLITE
		line.add_child(l)
		line.add_child(Ui.close_button("CloseRisen", func() -> void: keep_focus(told_level.bind("")), "Dismiss level-up notification"))
		p.add_child(line)
		risen.add_child(p))

## The server has taken the choices for a level.
func levelled(action: Dictionary) -> void:
	level.close()
	var v := Level.of(battle.state, action.unit_id)
	told_level("%s: level %d choices applied." % [v.get("name", "Character"), action.target_level])
	show_state(battle.state)

## What the keyboard is on, in words.
func tell_focus(text: String, hint: String) -> void:
	cue.visible = text != ""
	if _cue_text.text != text: _cue_text.text = text
	_cue_hint.text = hint

# ---------------------------------------------------------------- where the keyboard is
## Does something that may build controls anew, and puts the keyboard back where it was: on the control of the same name, or else on the map.
func keep_focus(work: Callable) -> void:
	if not is_inside_tree():
		work.call()
		return
	var had := get_viewport().gui_get_focus_owner()
	var where := had.name if had else &""
	var shown := had != null and had.has_focus(true)
	work.call()
	var now := get_viewport().gui_get_focus_owner()
	if now and now.is_visible_in_tree(): return
	var again_: Control = root.find_child(where, true, false) if where else null
	if again_ == null or not again_.is_visible_in_tree() or again_.focus_mode == Control.FOCUS_NONE: again_ = _home()
	again_.grab_focus(not shown)

## Where the keyboard goes if the place it was at is gone.
func _home() -> Control: return _modals[-1].who.panel if _modals and is_instance_valid(_modals[-1].who.panel) and _modals[-1].who.panel.is_inside_tree() else story.home() if place.visible else map

func go_to(name_: String) -> void:
	var c := root.find_child(name_, true, false) as Control
	if c and c.is_visible_in_tree(): c.grab_focus(not by_keyboard)

## A question or a sheet opens over the rest: the keyboard stays inside until it is gone.
func modal(who: Control) -> void:
	var had := get_viewport().gui_get_focus_owner() if is_inside_tree() else null
	_modals.append({who = who, back = had.name if had else &"Map", shown = had != null and had.has_focus(true)})
	if is_inside_tree(): who.panel.grab_focus(true)
	battle.point_again()

func modal_over(who: Control) -> void:
	for i in range(_modals.size() - 1, -1, -1):
		if _modals[i].who != who: continue
		var m := _modals[i]
		_modals.remove_at(i)
		if i < _modals.size() or not is_inside_tree(): continue
		var back: Control = root.find_child(m.back, true, false)
		if back == null or not back.is_visible_in_tree(): back = _home()
		back.grab_focus(not (m.shown or by_keyboard))
		battle.point_again()

func covered() -> bool: return not _modals.is_empty()

## A place of the screen that lies below a panel.
func over_controls(p: Vector2) -> bool:
	if sheets.any(func(l: Sheet) -> bool: return l.visible): return true
	for c: Control in [story.scroll, defeat, risen, dock.drawer, dock.flight, dock.notice, dock.strip, dock.row, log_box, order, party, corner._tools, corner._more, corner._region, corner._goods, corner._who, questions, walk, round_]: if c.is_visible_in_tree() and c.get_global_rect().has_point(p): return true
	return false

## Everything Tab stops at, in order: the map, what is ready, the hero, the open drawer, flying, portraits, sound and help, the log.  Inside a question only its own.  The cards of a drawer are one stop: arrows move between them.
func stops() -> Array[Control]:
	var r: Array[Control] = []
	if _modals:
		_gather(_modals[-1].who, r)
		return r
	if place.visible:
		for n: Node in [risen, story, story.below, party]: _gather(n, r)
		return r
	r.append(map)
	if walk.visible:
		_gather(walk, r)
		return r
	_gather(round_, r)
	_gather(defeat, r)
	_gather(risen, r)
	_gather(dock.strip, r)
	_gather(dock.row, r)
	var cards: Array[Control] = []
	_gather(dock.drawer, cards)
	var at := r.size()
	for i in r.size(): if (r[i].name as String).begins_with("Tab_"): at = i + 1
	for i in cards.size(): r.insert(at + i, cards[i])
	for n: Node in [dock.flight, party, corner, story if story.visible else log_box]: _gather(n, r)
	return r

static func _gather(n: Node, into: Array[Control]) -> void:
	if n is Control and not n.visible: return
	if (n is BaseButton or n is Slider or n is LineEdit or n is RichTextLabel or n is ScrollContainer) and n.focus_mode == Control.FOCUS_ALL and not (n is BaseButton and n.disabled) and not n.name in [&"TurnLeft", &"TurnRight"]: into.append(n)      # to turn the view the keyboard has Q and E
	for c in n.get_children(): _gather(c, into)

## The cards of a drawer and every other group of choices are one stop; the arrows move inside.
func _group(c: Control) -> String:
	if c == null: return ""
	return "cards" if is_instance_valid(dock._scroll) and dock._scroll.is_ancestor_of(c) else c.get_meta("group", "")

func tab(way: int) -> void:
	var all := stops()
	if all.is_empty(): return
	var had := get_viewport().gui_get_focus_owner()
	var i := all.find(had)
	var inside := _group(had)
	if i < 0: i = -1 if way > 0 else all.size()
	for n in all.size():
		i = posmod(i + way, all.size())
		if inside and _group(all[i]) == inside: continue
		break
	var into := _group(all[i])
	if way < 0 and into: while i > 0 and _group(all[i - 1]) == into: i -= 1      # enters a group at the first
	by_keyboard = true
	all[i].grab_focus()

const ARROWS := {KEY_LEFT: Vector2.LEFT, KEY_RIGHT: Vector2.RIGHT, KEY_UP: Vector2.UP, KEY_DOWN: Vector2.DOWN}
## The arrows between buttons.  Godot looks for whatever is nearest on the whole screen: it leaves a row for the list below it, and an open sheet for what lies behind it.
## Here they stay in the group of the button, or else among what Tab can reach; at the end of a line they go on with the next one.
func arrow(way: Vector2) -> bool:
	var had := get_viewport().gui_get_focus_owner()
	if not had is BaseButton or had is SiteMap.Mark or not root.is_ancestor_of(had): return false      # the map, sliders and fields have arrows of their own
	if had.get_focus_neighbor(SIDE_LEFT if way.x < 0 else SIDE_RIGHT if way.x > 0 else SIDE_TOP if way.y < 0 else SIDE_BOTTOM): return false
	var inside := _group(had)
	var all := stops().filter(func(c: Control) -> bool: return not inside or _group(c) == inside)
	var i := all.find(had)
	if i < 0:
		tab(1)
		return true
	var from := had.get_global_rect()
	var best: Control = null
	var least := INF
	for c: Control in all:
		var to := c.get_global_rect()
		var ahead := (to.get_center() - from.get_center()).dot(way)
		var aside := maxf(0, maxf(to.position.y - from.end.y, from.position.y - to.end.y) if way.x else maxf(to.position.x - from.end.x, from.position.x - to.end.x))
		if c == had or ahead < 2 or way.x and aside > 0: continue
		if ahead + aside * 3 < least:
			least = ahead + aside * 3
			best = c
	if best == null and inside and way.x: best = all[clampi(i + int(way.x), 0, all.size() - 1)]
	if best and best != had: best.grab_focus()
	return true

func _input(e: InputEvent) -> void:
	if not visible: return
	if e is InputEventMouseButton and e.pressed: by_keyboard = false
	if not e is InputEventKey or not e.pressed: return
	by_keyboard = true
	if e.keycode in [KEY_TAB, KEY_BACKTAB] and not e.ctrl_pressed and not e.alt_pressed:
		tab(-1 if e.shift_pressed or e.keycode == KEY_BACKTAB else 1)
		get_viewport().set_input_as_handled()
	elif ARROWS.has(e.keycode) and not (e.shift_pressed or e.ctrl_pressed or e.alt_pressed):
		if arrow(ARROWS[e.keycode]): get_viewport().set_input_as_handled()
	elif e.keycode == KEY_ESCAPE and not e.echo:
		get_viewport().set_input_as_handled()
		if help.visible: help.close()
		elif _modals and _modals[-1].who is Sheet: _modals[-1].who.leave()
		elif corner.open: corner.volumes(false)
		else: battle.escape()
