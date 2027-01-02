class_name Menus extends CanvasLayer
## Everything before and between the fights: credits, main menu, choice of adventure, party, saved parties, saved games, and around the creator of heroes (creator.gd).
## Texts and order as in StartupCredits.tsx, MainMenu.tsx, ScenarioSelect.tsx, PartySelect.tsx, SavedParties.tsx, LoadGame.tsx, CampaignSaves.tsx, CampaignManualSaves.tsx and FrameShell.tsx; how one screen leads to the next, and what is kept of a half finished party and hero, as in app/page.tsx and app/hooks/useSessionRestoration.ts.
signal entered      ## the state in link is the game to show now
signal began(heroes: Array)      ## a fight with these heroes, before it is shown
signal server_wanted      ## the rules server could not start; once more

const NOTICE := "This work includes material from the System Reference Document 5.2.1 (“SRD 5.2.1”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode."      ## word for word the first paragraph of NOTICE; tests/same_heroes.mjs compares it
const BLACKMARSH := "This work includes material adapted from “Blackmarsh” (Version 11), © 2011 Robert S. Conley, Bat in the Attic Games, available at https://www.batintheattic.com/blackmarsh.php. Blackmarsh is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode. Changes were made: the text was rewritten and expanded, the maps were redrawn, and the rules content was replaced. This work is not affiliated with or endorsed by Robert S. Conley or Bat in the Attic Games."      ## word for word the Blackmarsh paragraph of NOTICE; compared there too
const CAMPAIGN := "blackmarsh_opening"
const READY := ["sandbox", "drowned_mill", "hollowbeck", CAMPAIGN]      ## what this version can play
const LATER := "This adventure cannot be played in this version yet."
const MOST := 4      ## heroes in a party
const WIDE := 860.0
const RED := Color("#F3B6A6")
const AMBER := Color("#E0A95C")

var link: Link
var creator: Creator
var road: Road
var root := Control.new()
var screen := "credits"
var ready_ := false      ## the server answers
var saves := []
var scenarios := []
var heroes := []
var parties := []
var expeditions := []
var manual := []
var scenario: Variant = null
var party_ids := []
var party_name := ""
var create_return := "menu"
var error := ""
var retry := Callable()      ## what to do again after the error
var loaded := false      ## the lists are there
var busy := false      ## the server is asked for something that must not be asked for twice
var left_fight := false      ## a fight is waiting that did not begin here (--start)
var by_keyboard := false:
	set(on):
		by_keyboard = on
		Ui.follow(_middle, on)
var file := ""      ## half finished things are kept here; "" = nowhere (tests)
var body: VBoxContainer      ## of the sheet that is shown
var foot: HBoxContainer
var _middle := CenterContainer.new()
var _scroll: ScrollContainer
var _back := Callable()
var _shown := ""
var _wait_at: StringName = &""
var _next := ""      ## the screen after the credits
var _round := 0
var _open := {}      ## what is unfolded: id -> true
var _names := {}      ## id of a party -> the new name that is being typed
var _next_for := {}      ## id of a party -> the adventure chosen for it
var _wrong := {}      ## what went wrong with one expedition: {id, text}
var _works := ""      ## the expedition the server is busy with
var _save_name := ""
var _saved := ""      ## the name of the save that was just made
var _created := {}      ## a new party whose adventure could not be started: it is not created once more

func _init(link_: Link) -> void:
	link = link_
	name = "Menus"
	layer = 5
	root.name = "MenuRoot"
	root.theme = Ui.theme().duplicate()
	root.theme.set_color("font_disabled_color", "Button", Color("#8F836D"))      # here also what cannot be chosen is to be read
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP
	root.draw.connect(_draw_ground)
	root.resized.connect(root.queue_redraw)
	add_child(root)
	_middle.set_anchors_preset(Control.PRESET_FULL_RECT)
	_middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_middle)
	creator = Creator.new(self)
	road = Road.new(self)

func _ready() -> void:
	root.resized.connect(func() -> void: if visible: draw())
	draw()

## Nobody works on figures any more when the program ends.
func _exit_tree() -> void: Roster.finish()

func _draw_ground() -> void:      # dark, a little warmer in the middle
	root.draw_rect(Rect2(Vector2.ZERO, root.size), Color("#0E0B09"))
	var m := root.size * Vector2(.5, .42)
	var far := root.size.length() * .62
	var points := PackedVector2Array([m])
	var colours := PackedColorArray([Color("#2A1E14")])
	for i in 65:
		points.append(m + Vector2.from_angle(TAU * i / 64) * far)
		colours.append(Color("#0E0B09"))
	var index := PackedInt32Array()
	for i in 64: index.append_array([0, i + 1, i + 2])
	RenderingServer.canvas_item_add_triangle_array(root.get_canvas_item(), index, points, colours)

# ---------------------------------------------------------------- what is kept over a restart, as the browser version keeps it when the page is loaded again
func keep() -> void:
	if file == "": return
	var f := FileAccess.open(file, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(Link.whole({screen = _next if screen == "credits" else screen, create_return = create_return, scenario = scenario, party_ids = party_ids, party_name = party_name, hero = creator.d.keep()})))

func take_kept() -> void:
	var k: Variant = JSON.parse_string(FileAccess.get_file_as_string(file)) if file and FileAccess.file_exists(file) else null
	if not k is Dictionary: return      # nothing there, or not readable: begin anew
	creator.d.take_kept(k.get("hero"))
	if not k.get("party_ids") is Array: return
	scenario = k.scenario if k.get("scenario") is String else null
	party_name = k.party_name if k.get("party_name") is String else ""
	party_ids = k.party_ids.filter(func(x: Variant) -> bool: return x is String).slice(0, MOST)
	create_return = "party" if k.get("create_return") == "party" else "menu"
	_next = k.screen if k.get("screen") in ["create", "party"] else ""

# ---------------------------------------------------------------- from one screen to the next
func go(to: String) -> void:
	screen = to
	fail("")
	keep()
	if to == "create": creator.open()
	draw()

## Shows the error on the screen that is open; again: what the button beside it does.
func fail(text: String, again := Callable()) -> void:
	error = text
	retry = again

func open() -> void:      ## from the fight back to the menu
	visible = true
	loaded = false      # what the party has now is not in the old list
	parties = []
	go("menu")
	refresh()

func close() -> void:
	visible = false
	scenario = null
	party_ids = []
	party_name = ""
	screen = "menu"
	_shown = ""
	creator.page.rescue()
	creator.page.leave()
	Ui.clear(_middle)
	keep()

## The server answers, for the first time or again.
func server_ready() -> void:
	ready_ = true
	fail("")
	if not visible: return
	if screen != "credits": refresh()
	if screen == "create": creator.open()
	draw()

func server_gone(why: String, final := false) -> void:
	ready_ = false
	left_fight = false
	busy = false
	fail(why, server_wanted.emit if final else Callable())
	if visible: draw()

## Reads anew what the lists show.
func refresh() -> void:
	if not ready_: return
	_round += 1
	var mine := _round
	var first := await link.look()
	var got := {}
	var paths := {saves = "/saves", scenarios = "/game/adventures", heroes = "/characters", parties = "/parties", expeditions = "/campaigns", manual = "/campaign-saves"}
	if first == "":
		for k: String in paths: _read(k, paths[k], got)
		while got.size() < paths.size(): await get_tree().process_frame
	if mine != _round or not visible: return
	var bad: Array = [{error = first}] if first else got.values().filter(func(a: Dictionary) -> bool: return not a.ok or not a.data is Array)
	if bad:
		parties = []
		fail(bad[0].error if bad[0].error else "Failed to load menu", refresh)
	else:
		if retry == refresh: fail("")
		for k: String in paths: set(k, got[k].data)
		loaded = true
		party_ids = party_ids.filter(func(id: String) -> bool: return heroes.any(func(h: Dictionary) -> bool: return h.id == id))
		Roster.learn(heroes)
		for p: Dictionary in parties: for h: Dictionary in p.members: Roster.add(h)      # a party keeps its own copies, also of heroes who are not in the list any more
		for id: String in party_ids + _fighting(): Roster.prepare(id)
	draw()

## Whoever may stand on the map: the units, and between two fights the party.
func _fighting() -> Array: return (Clicks.list(link.state, "units") + Clicks.list(link.state, "party")).map(func(u: Dictionary) -> String: return u.id)

## The heroes get their figures; only the first time does that take long enough to be told.
func _dress() -> void:
	if link.state.get("saved_party_id"):
		var a := await link.ask(HTTPClient.METHOD_GET, "/parties/" + link.state.saved_party_id)
		if a.ok: for h: Dictionary in a.data.members: Roster.add(h)
	for p: Dictionary in Clicks.list(link.campaign, "party"): Roster.add(p.record)
	Roster.sync(link.state)
	for id: String in _fighting(): Roster.prepare(id)
	var from := Time.get_ticks_msec()
	while Roster.busy():
		var b := root.find_child("StartParty", true, false) as Button
		if b and Time.get_ticks_msec() - from > 300: b.text = "Preparing heroes…"
		await get_tree().process_frame
	Roster.keep_only(_fighting())

func _read(k: String, path: String, into: Dictionary) -> void:
	var a := await link.ask(HTTPClient.METHOD_GET, path)
	into[k] = a

## Does something that takes the server a moment; answers why it did not work, "" if it did.
func _do(what: Callable, again: Callable) -> void:
	if busy: return
	busy = true
	fail("")
	draw()
	var bad: String = await what.call()
	busy = false
	if bad: fail(bad, again)
	if visible: draw()

func resume() -> void:
	_do(func() -> String:
		var bad := await link.look()
		if bad: return bad
		await _dress()
		entered.emit()
		return "", resume)

func start_party() -> void:
	if party_ids.is_empty() or scenario != "sandbox" and party_name.strip_edges() == "":
		fail("Choose heroes and give your party a name.")
		draw()
		return
	if scenario == "sandbox":
		_do(func() -> String:
			var why := await link.start(scenario, party_ids)
			if why: return why
			await _dress()
			began.emit(party_ids.duplicate())
			entered.emit()
			return "", start_party)
		return
	_do(func() -> String:
		if _created.is_empty():
			var a := await link.ask(HTTPClient.METHOD_POST, "/parties", {name = party_name, character_ids = party_ids})
			if not a.ok: return a.error
			_created = a.data
		if scenario == "road_to_the_castle":
			var p := _created
			_created = {}
			party_ids = []
			party_name = ""
			return await road.open_now(p, "parties")
		if scenario:
			var why := await _departs(_created, scenario)
			if why: return why
			_created = {}
			return ""
		_created = {}
		party_ids = []
		party_name = ""
		go("parties")
		await refresh()
		return "", start_party)

func _departs(p: Dictionary, to: String) -> String:
	if to == CAMPAIGN: return await _enters("/campaigns", {scenario_id = to, party_id = p.id, party_revision = p.revision}, "Could not start adventure")
	return await _enters("/parties/%s/adventures" % p.id, {scenario_id = to, revision = p.revision}, "Could not start adventure")

func _enters(path: String, body: Variant, otherwise: String) -> String:
	var why := await link.enter(path, body, otherwise)
	if why: return why
	await _dress()
	began.emit([])
	entered.emit()
	return ""

static func party_needs_handover(p: Dictionary) -> bool:
	if int(p.get("money_cp", 0)) % 100 != 0: return true
	var inv: Variant = p.get("inventory")
	if inv is Dictionary:
		for k: String in inv:
			if int(inv[k]) > 0: return true
	if int(p.get("wand_charges", 0)) > 0 or p.get("wand_bearer_id"): return true
	if p.get("road_progress") is Dictionary: return true
	var members: Array = p.get("members") if p.get("members") is Array else []
	if members and members.all(func(m: Dictionary) -> bool: return int(m.get("hp", 1)) <= 0): return true
	var hist: Array = p.get("adventure_history") if p.get("adventure_history") is Array else []
	return "drowned_mill" in hist or "hollowbeck" in hist

## The next adventure of a saved party.
func depart(p: Dictionary, to: String) -> void:
	if to == CAMPAIGN and party_needs_handover(p):
		road.open_handover(p, "parties")
		return
	_do(func() -> String:
		var why := await _departs(p, to)
		if why: await refresh()      # what is listed may be out of date
		return why, func() -> void: depart(HeroDraft.by_id(parties, p.id) if HeroDraft.by_id(parties, p.id) else p, to))

## A saved game: one from before there were saved parties becomes an independent party.
func load_save(id: String) -> void:
	_do(func() -> String:
		var s := HeroDraft.by_id(saves, id)
		return await _enters("/saves/%s/%s" % [id, "import-party" if s and not s.get("party_id") else "load"], null, "Could not load save"), load_save.bind(id))

# ---------------------------------------------------------------- the campaign
## An expedition goes on, or a fight that was interrupted, or from before that fight.  What may be chosen is said by the server.
func resume_expedition(id: String, how: Dictionary) -> void: _with(id, func() -> String:
	var why := await _enters("/campaigns/%s/resume" % id, how, "Could not resume expedition.")
	if why: await _read_expeditions()
	return why)

func keep_fights(id: String, on: bool) -> void: _with(id, func() -> String:
	var a := await link.ask(HTTPClient.METHOD_PUT, "/campaigns/%s/live-combat-autosave" % id, {enabled = on}, Link.LONG)
	if a.ok: expeditions = expeditions.map(func(r: Dictionary) -> Dictionary: return a.data if r.id == id else r)
	return "" if a.ok else a.error if a.error else "Could not change autosave.")

func _read_expeditions() -> void:
	var a := await link.ask(HTTPClient.METHOD_GET, "/campaigns")
	if a.ok and a.data is Array: expeditions = a.data

## What goes wrong is said beside the expedition it is about.
func _with(id: String, what: Callable) -> void:
	if busy: return
	_works = id
	_wrong = {}
	await _do(func() -> String:
		var why: String = await what.call()
		_works = ""
		if why: _wrong = {id = id, text = why}
		return "", Callable())

func load_manual(id: String, recovery := "default") -> void:
	var body := {recovery = recovery} if recovery != "default" else {}
	_do(func() -> String: return await _enters("/campaign-saves/%s/load" % id, body, "Could not load save"), load_manual.bind(id, recovery))

func save_campaign() -> void:
	var called := _save_name.strip_edges()
	if busy or called == "" or not link.campaign: return
	_saved = ""
	_do(func() -> String:
		var a := await link.ask(HTTPClient.METHOD_POST, "/campaigns/%s/saves" % link.campaign.id, {name = called, revision = link.campaign.revision}, Link.LONG)
		if not a.ok: return a.error if a.error else "Could not save game"
		_saved = called
		var list := await link.ask(HTTPClient.METHOD_GET, "/campaign-saves")
		if list.ok and list.data is Array: manual = list.data
		return "", Callable())

func rename(p: Dictionary, to: String) -> void:
	_do(func() -> String:
		var a := await link.ask(HTTPClient.METHOD_PATCH, "/parties/" + p.id, {name = to, revision = p.revision})
		if not a.ok: return a.error
		_names.erase(p.id)
		_open.erase("name " + p.id)
		await refresh()
		return "", rename.bind(p, to))

## A new hero is stored.
func created(h: Dictionary) -> void:
	if not heroes.any(func(x: Dictionary) -> bool: return x.id == h.id): heroes.append(h)
	Roster.add(h)
	if create_return == "party" and not h.id in party_ids and party_ids.size() < MOST: party_ids.append(h.id)
	Roster.prepare(h.id)
	go(create_return)

func turn_hero(id: String) -> void:
	_created = {}
	if id in party_ids: party_ids.erase(id)
	elif party_ids.size() < MOST:
		party_ids.append(id)
		Roster.prepare(id)
	keep()
	draw()

func _new_party(for_: Variant) -> void:
	scenario = for_
	party_ids = []
	party_name = ""
	_created = {}
	go("party")

# ---------------------------------------------------------------- drawing
func draw() -> void:
	var had := get_viewport().gui_get_focus_owner() if is_inside_tree() else null
	var where: StringName = had.name if had and root.is_ancestor_of(had) else &""
	if _wait_at: where = _wait_at      # while the server is asked most buttons are locked; afterwards the keyboard is where it was
	_wait_at = where if busy else &""
	var caret := (had as LineEdit).caret_column if had is LineEdit else -1
	var down := {}
	for s: ScrollContainer in _middle.find_children("*", "ScrollContainer", true, false): down[s.name] = s.scroll_vertical
	creator.page.rescue()
	Ui.clear(_middle)
	if screen != "create": creator.page.leave()
	_back = Callable()
	_scroll = null
	body = null
	foot = null
	call("_draw_" + screen)
	var bare := creator.d.options.is_empty() if screen == "create" else not loaded
	var now := "%s %s" % [screen, [creator.d.step if screen == "create" else 0, bare, bare and error != ""]]      # when the lists have come, or have failed, it is a new screen: the keyboard goes to the first thing to choose
	var same := now == _shown
	if not busy: _shown = now
	if not is_inside_tree() or not visible: return
	if same: for s: ScrollContainer in _middle.find_children("*", "ScrollContainer", true, false): if down.get(s.name): Ui.scroll_back(s, down[s.name])
	_look_after(null if same else _home())
	var again: Control = root.find_child(where, true, false) if same and where else null
	if again == null or not again.is_visible_in_tree() or again is BaseButton and again.disabled or again.focus_mode == Control.FOCUS_NONE: again = _home()
	if again:
		again.grab_focus(not by_keyboard and not again is LineEdit)
		if again is LineEdit:
			again.edit()
			again.caret_column = caret if caret >= 0 and same else again.text.length()

## As soon as everything has its place: lists follow the keyboard, and on a new screen what is chosen is in sight.
func _look_after(c: Control) -> void:
	await get_tree().process_frame
	Ui.follow(_middle, by_keyboard)
	if not is_instance_valid(c) or not c.is_inside_tree(): return
	var up := c.get_parent()
	while up != _middle:
		if up is ScrollContainer: up.ensure_control_visible(c)
		up = up.get_parent()

func _draw_create() -> void: creator.draw()
func _draw_road() -> void: road.draw_road()
func _draw_road_leave() -> void: road.draw_road_leave()
func _draw_handover() -> void: road.draw_handover()

## A sheet as in FrameShell.tsx: title, way back, what went wrong, the content, and what stays below while it scrolls.  high: 0 = as high as the content.
func sheet(title: String, back := Callable(), wide := WIDE, high := 0.0, below: Control = null) -> VBoxContainer:
	_back = back
	var p := PanelContainer.new()
	p.name = "Sheet"
	p.accessibility_name = title
	p.add_theme_stylebox_override("panel", Ui.box(Color(Ui.PANEL, 1), Ui.STRONG, 30, 18))
	p.custom_minimum_size.y = minf(high, root.size.y - 40)
	_middle.add_child(p)
	var v := Ui.column(14)
	p.add_child(v)
	var head := Ui.row(16)
	var t := Ui.label(title, 32, Ui.ACCENT, Ui.display())
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(t)
	if back.is_valid():
		var b := Ui.button("Back", "Back", back)
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		b.tooltip_text = "Esc"
		head.add_child(b)
	v.add_child(_edge(head))
	if below: v.add_child(_edge(below))
	_say_error(v, wide)
	_scroll = ScrollContainer.new()
	_scroll.name = "Body"
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.custom_minimum_size = Vector2(wide + 26, 0)      # also with room for the bar
	body = Ui.column(14)
	body.custom_minimum_size.x = wide
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var inner := MarginContainer.new()      # room for the line around what has the keyboard
	for k: String in ["left", "top", "right", "bottom"]: inner.add_theme_constant_override("margin_" + k, 5 if k != "right" else 11)
	inner.size_flags_vertical = Control.SIZE_EXPAND_FILL
	inner.add_child(body)
	_scroll.add_child(inner)
	v.add_child(_scroll)
	if high > 0: _scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	else:
		var s := _scroll
		var fit := func() -> void: if is_instance_valid(s): s.custom_minimum_size.y = minf(inner.get_combined_minimum_size().y, root.size.y - 260)
		inner.minimum_size_changed.connect(fit)
		fit.call()
	foot = Ui.row(12)
	v.add_child(_edge(foot))
	return body

## Begins and ends where the texts of the sheet do.
static func _edge(c: Control) -> MarginContainer:
	var m := MarginContainer.new()
	m.add_theme_constant_override("margin_left", 5)
	m.add_theme_constant_override("margin_right", 21)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	m.add_child(c)
	return m

## What goes on lies on the right.
func _to_the_right() -> void:
	var gap := Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	foot.add_child(gap)

func _say_error(into: Container, wide: float) -> void:
	if error == "": return
	var line := Ui.row(14)
	var l := Ui.words(error, wide - 150, 18, RED)
	l.name = "Error"
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.accessibility_live = AccessibilityServer.LIVE_ASSERTIVE
	line.add_child(l)
	if retry.is_valid(): line.add_child(Ui.button("Try again", "Retry", retry, "small"))
	into.add_child(_edge(line) if wide > 600 else line)

func _button(text: String, name_: String, press: Callable, kind := "", off := false) -> Button:
	var b := Ui.button(text, name_, press, kind)
	b.disabled = off or busy
	return b

func _quiet(text: String, wide := WIDE, size_ := 18, colour := Color("#C5B291")) -> Label: return Ui.words(text, wide, size_, colour)

func _draw_credits() -> void:
	var v := sheet("Credits")
	for t: String in [NOTICE, BLACKMARSH]: v.add_child(_quiet(t, WIDE, 20, Color("#E2D6BC")))
	_to_the_right()
	foot.add_child(Ui.button("Continue", "Dismiss", func() -> void:
		var to := _next if _next else "menu"
		_next = ""
		go(to)
		refresh(), "gold"))

func _draw_menu() -> void:
	const W := 460.0
	var v := Ui.column(12)
	v.name = "Body"
	body = v
	_middle.add_child(v)
	var t := Ui.label("Tactical Engine", 76, Ui.ACCENT, Ui.display())
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(t)
	var line := Control.new()
	line.custom_minimum_size = Vector2(620, 14)
	line.draw.connect(func() -> void:
		var m := line.size / 2
		line.draw_polyline_colors([Vector2(0, m.y), m, Vector2(line.size.x, m.y)], [Color(Ui.ACCENT, 0), Ui.ACCENT, Color(Ui.ACCENT, 0)], 1.5)
		line.draw_colored_polygon([m + Vector2(-6, 0), m + Vector2(0, -6), m + Vector2(6, 0), m + Vector2(0, 6)], Ui.ACCENT))
	v.add_child(line)
	var about := Ui.label("Load a saved adventure, author a hero, or start a scenario.", 19, Color("#C5B291"))
	about.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(about)
	var gap := Control.new()
	gap.custom_minimum_size.y = 14
	v.add_child(gap)
	var all := Ui.column(10)
	all.custom_minimum_size.x = W
	all.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(all)
	_say_error(all, W + 90)
	if not ready_ and error == "": all.add_child(_quiet("Starting the rules server…", W, 18))
	var goes_on: bool = link.state.get("scenario_id") != null or left_fight
	var any := saves.size() + expeditions.size() + manual.size() > 0
	var add := func(text: String, name_: String, press: Callable, gold := false, off := false, below := "") -> void:
		var b := Ui.button(text, name_, press, "gold" if gold else "")
		b.disabled = off
		b.custom_minimum_size = Vector2(W, 52)
		b.add_theme_font_override("font", Ui.display())
		b.add_theme_font_size_override("font_size", 23)
		if gold: b.set_meta("home", true)
		all.add_child(b)
		if below == "": return
		b.accessibility_description = below
		var l := Ui.label(below, 16, Color("#9C8F76"))
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		all.add_child(l)
	if goes_on: add.call("Continue current adventure", "Continue", resume, true, not ready_)
	if link.campaign: add.call("Save game", "SaveGame", func() -> void:
		_saved = ""
		_save_name = ""
		go("save"), false, not ready_ or busy)
	add.call("Saved parties", "Parties", func() -> void:
		go("parties")
		refresh(), false, not ready_)
	add.call("Load game", "Load", go.bind("load"), false, not ready_ or not any, "" if any or not loaded else "No saved games yet")
	add.call("Create character", "Create", func() -> void:
		create_return = "menu"
		go("create"), false, not ready_)
	add.call("Start a new game", "NewGame", go.bind("scenario"), not goes_on, not ready_)
	add.call("Quit", "Quit", func() -> void: get_tree().quit(), false, false, "" if not goes_on or link.state.get("mode") == "explore" or HeroDraft.by_id(expeditions, link.campaign.get("id", "")).get("live_combat_autosave", false) else "The current fight will not be kept.")

func _draw_scenario() -> void:
	var v := sheet("Start a new game", go.bind("menu"))
	if not loaded and error == "": v.add_child(_quiet("Loading…"))
	for s: Dictionary in scenarios:
		var here: bool = s.id in READY
		var e := Entry.new("Scenario_" + s.id, WIDE, _new_party.bind(s.id), false, busy or not here or not s.playable)
		v.add_child(e.head(s.title, 21).say(s.summary).say("" if here else LATER, 16, AMBER))
	if loaded:
		var road_entry := Entry.new("StartRoad", WIDE, _new_party.bind("road_to_the_castle"), false, busy)
		v.add_child(road_entry.head("The Road to Castle Blackmarsh", 21).say("Begin in Southland along the river Ash: settle Ashgate’s drowned mill and Hollowbeck in any order, then board a barge through the Black Marshes to the castle."))

func _draw_party() -> void:
	var v := sheet("Party", go.bind("scenario" if scenario else "parties"))
	v.add_child(_quiet("Choose 1–4 heroes. Create a new character if the roster is empty."))
	var start := _button("Start" if scenario == "sandbox" else "Save party and start" if scenario else "Save party", "StartParty", start_party, "gold")
	var may := func() -> void: start.disabled = busy or party_ids.is_empty() or scenario != "sandbox" and party_name.strip_edges() == ""
	if scenario != "sandbox":
		v.add_child(Ui.label("Party name", 17, Ui.SOFT))
		v.add_child(field("PartyName", party_name, "Party name", func(t: String) -> void:
			party_name = t
			_created = {}
			keep()
			may.call(), "The Wayfarers"))
		v.add_child(_quiet("Your party keeps independent copies of these heroes. Starting coins are pooled; XP, equipment and supplies travel with this party.", WIDE, 16, Color("#B0A287")))
	if not loaded and error == "": v.add_child(_quiet("Loading…"))
	for h: Dictionary in heroes:
		var on: bool = h.id in party_ids
		var line := Ui.row(8)
		var e := Entry.new("Hero_" + h.id, WIDE - 108, turn_hero.bind(h.id), on, busy or not on and party_ids.size() >= MOST)
		var pic := Ui.portrait_picture(h)
		if pic: e.with_picture(pic, Vector2(54, 62))
		e.with_box_right()
		line.add_child(e.head(h.name).say("%s · %s · %d/%d HP" % [HeroSheet.kind(h), HeroDraft.words(h.get("background_id")), h.hp, h.hp_max]))
		line.add_child(_fold("Review", h.id, "Review " + h.name))
		v.add_child(line)
		if _open.has(h.id): v.add_child(_inset(HeroSheet.build(h, WIDE - 40)))
	foot.add_child(_button("Create character", "CreateHero", func() -> void:
		create_return = "party"
		go("create")))
	may.call()
	_to_the_right()
	foot.add_child(start)

## A button that unfolds something below it.
func _fold(text: String, id: String, says: String) -> Button:
	var b := Ui.choice(text, "Fold_" + id, _open.has(id), func() -> void:
		if _open.has(id): _open.erase(id)
		else: _open[id] = true
		draw(), says)
	b.toggle_mode = true
	b.set_pressed_no_signal(_open.has(id))
	b.custom_minimum_size.x = 100
	b.icon = Ui.drawn("<path d='M6 9 L18 9 L12 17 Z' fill='#C5B291'/>" if _open.has(id) else "<path d='M8 6 L16 12 L8 18 Z' fill='#C5B291'/>")
	b.icon_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	b.add_theme_constant_override("icon_max_width", 15)
	return b

func _inset(c: Control) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Ui.box(Color("#15100C"), Color("#4A3D2F"), 16))
	p.add_child(c)
	return p

func field(name_: String, now: String, says: String, typed: Callable, example := "", most := 80) -> LineEdit:
	var f := LineEdit.new()
	f.name = name_.validate_node_name()
	f.text = now
	f.max_length = most
	f.placeholder_text = example
	f.accessibility_name = says
	f.custom_minimum_size = Vector2(0, 44)
	f.add_theme_font_size_override("font_size", 20)
	f.text_changed.connect(typed)
	f.focus_entered.connect(f.edit)
	return f

func _draw_parties() -> void:
	const IN := WIDE - 40
	var v := sheet("Saved parties", go.bind("menu"))
	v.add_child(_quiet("Keep the same heroes and supplies across adventures. Loading an older adventure creates a separate party branch."))
	for p: Dictionary in parties:
		var c := Ui.column(8)
		var t := Ui.words(p.name, IN, 24, Ui.ACCENT)
		t.add_theme_font_override("font", Ui.display())
		c.add_child(t)
		var cp := int(p.money_cp)
		c.add_child(_quiet("Shared purse: %d gp · %d sp · %d cp" % [cp / 100, cp % 100 / 10, cp % 10], IN))
		for h: Dictionary in p.members:
			var id := "%s %s" % [p.id, h.id]
			var line := Ui.row(8)
			var e := Entry.new("Member_" + id, IN - 108, Callable())
			e.focus_mode = Control.FOCUS_NONE
			e.mouse_filter = Control.MOUSE_FILTER_IGNORE
			var pic := Ui.portrait_picture(h)
			if pic: e.with_picture(pic, Vector2(44, 48))
			line.add_child(e.head(h.name, 18).say("%s · Level %d · %d XP · %d/%d HP" % [HeroDraft.words(h.class_id), HeroDraft.count(h, "class_level") if h.get("class_level") != null else 1, HeroDraft.count(h, "xp"), h.hp, h.hp_max], 16))
			line.add_child(_fold("Review", id, "Review " + h.name))
			c.add_child(line)
			if _open.has(id): c.add_child(_inset(HeroSheet.build(h, IN - 40, null, false)))
		var things: Array = p.inventory.keys().filter(func(k: String) -> bool: return p.inventory[k] > 0).map(func(k: String) -> String: return "%s ×%d" % [p.item_names[k] if p.item_names.get(k) else HeroDraft.words(k), p.inventory[k]])
		c.add_child(_quiet("Shared supplies: " + (", ".join(things) if things else "None yet"), IN))
		if p.inventory.get("item.wand"): c.add_child(_quiet("Wand charges remaining: %d" % HeroDraft.count(p, "wand_charges"), IN, 16, Color("#B0A287")))
		if p.adventure_history: c.add_child(_quiet("Adventures: " + " → ".join(p.adventure_history.map(func(id: String) -> String: return HeroDraft.by_id(scenarios, id).get("title", HeroDraft.words(id)))), IN, 16, Color("#B0A287")))
		if p.get("active_save_id"):
			var of := HeroDraft.by_id(saves, p.active_save_id)
			var may_go: bool = of.is_empty() or of.scenario_id in READY
			c.add_child(_button("Resume " + p.name, "Resume_" + p.id, load_save.bind(p.active_save_id), "gold", not may_go))
			if not may_go: c.add_child(_quiet(LATER, IN, 16, AMBER))
		c.add_child(Ui.label("Next adventure for " + p.name, 17, Ui.SOFT))
		var to := Ui.row(8, true)
		to.custom_minimum_size.x = IN
		for s: Dictionary in scenarios:
			if s.kind != "adventure" or not s.playable: continue
			var b := Ui.choice(s.title, "Next_%s_%s" % [p.id, s.id], _next_for.get(p.id) == s.id, func() -> void:
				if _next_for.get(p.id) == s.id: _next_for.erase(p.id)
				else: _next_for[p.id] = s.id
				draw())
			b.set_meta("group", "next " + p.id)
			b.disabled = busy or not s.id in READY
			if not s.id in READY: b.tooltip_text = LATER
			to.add_child(b)
		c.add_child(to)
		c.add_child(_quiet("Carry XP, coins, gear and remaining resources. The previous adventure stays saved. Departure does not restore HP or spell slots.", IN, 16, Color("#B0A287")))
		c.add_child(_button("Start adventure with " + p.name, "Depart_" + p.id, func() -> void: depart(p, _next_for[p.id]), "", not _next_for.get(p.id) in READY))
		var row := Ui.row(8)
		row.add_child(_fold("Rename party", "name " + p.id, "Rename " + p.name))
		row.add_child(_button("The road north", "Road_" + p.id, func() -> void: road.open(p, "parties")))
		c.add_child(row)
		if _open.has("name " + p.id):
			var save := _button("Save name", "SaveName_" + p.id, func() -> void: rename(p, _names.get(p.id, p.name)))
			var may := func() -> void: save.disabled = busy or _names.get(p.id, p.name).strip_edges() == "" or _names.get(p.id, p.name) == p.name
			c.add_child(Ui.label("New name for " + p.name, 17, Ui.SOFT))
			var f := field("NewName_" + p.id, _names.get(p.id, p.name), "New name for " + p.name, func(x: String) -> void:
				_names[p.id] = x
				may.call())
			f.text_submitted.connect(func(_t: String) -> void: if not save.disabled: save.pressed.emit())
			may.call()
			c.add_child(f)
			save.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
			c.add_child(save)
		v.add_child(_inset(c))
	if not loaded: v.add_child(_quiet("Loading…" if error == "" else ""))
	elif parties.is_empty(): v.add_child(_quiet("No saved parties yet. Choose heroes and give their party a name."))
	_to_the_right()
	foot.add_child(_button("Create a party", "CreateParty", _new_party.bind(null), "gold"))

func _draw_load() -> void:
	var v := sheet("Load game", go.bind("menu"))
	v.add_child(_quiet("Older adventures resume as independent party branches. Legacy saves are imported into a saved party, leaving their originals intact."))
	if manual:
		v.add_child(Ui.label("Blackmarsh manual saves", 22, Ui.ACCENT, Ui.display()))
		v.add_child(_quiet("Loading opens a separate expedition at the saved point. This save and your other expeditions stay available.", WIDE, 16, Color("#B0A287")))
	for r: Dictionary in manual:
		if r.get("unavailable_reason") and r.get("can_load_precombat"):
			var c := Ui.column(9)
			c.add_child(Ui.words(r.name, WIDE - 40, 21, Ui.TEXT))
			(c.get_child(0) as Label).add_theme_font_override("font", Ui.strong())
			c.add_child(_quiet(r.unavailable_reason, WIDE - 40, 17, AMBER))
			c.add_child(_quiet("%s · %s · %s" % [r.party_name, r.location, {combat = "Combat", defeated = "Defeat"}.get(r.mode, "Exploration")], WIDE - 40, 17))
			c.add_child(_quiet(_when(r.created_at), WIDE - 40, 16))
			c.add_child(_quiet("Return to the moment before this fight. The original save stays available.", WIDE - 40, 17))
			var b := _button("Load before this fight", "ManualBefore_" + r.id, load_manual.bind(r.id, "precombat"), "gold")
			b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
			c.add_child(b)
			v.add_child(_inset(c))
		elif r.get("unavailable_reason"): v.add_child(_listed("Manual_" + r.id).head(r.name).say(r.unavailable_reason, 16, AMBER))
		else: v.add_child(Entry.new("Manual_" + r.id, WIDE, load_manual.bind(r.id), false, busy).head(r.name).say("%s · %s · %s" % [r.party_name, r.location, {combat = "Combat", defeated = "Defeat"}.get(r.mode, "Exploration")]).say(_when(r.created_at), 16))
	if expeditions: v.add_child(Ui.label("Blackmarsh expeditions", 22, Ui.ACCENT, Ui.display()))
	for r: Dictionary in expeditions: v.add_child(_inset(_expedition(r, WIDE - 40)))
	for s: Dictionary in saves:
		var may_go: bool = not s.get("unavailable_reason") and s.scenario_id in READY
		var e := Entry.new("Save_" + s.id, WIDE, load_save.bind(s.id), false, busy) if may_go else _listed("Save_" + s.id)
		if s.get("unavailable_reason"): e.head("Unavailable save: " + s.title).say(s.unavailable_reason, 17, AMBER).say("Restore a known-good backup, or use the engine version that created this save.", 16)
		else: e.head(s.title).say(s.party_name if s.get("party_name") else "", 17, AMBER).say(" · ".join([s.scenario_title] + ([", ".join(s.party_names)] if s.party_names else []) + ([_when(s.updated_at)] if s.get("updated_at") else [])), 16).say("" if may_go else LATER, 16, AMBER)
		v.add_child(e)
	if saves.is_empty() and manual.is_empty() and expeditions.is_empty(): v.add_child(_quiet("No saved games."))

## An expedition and the ways it can go on (lib/campaign-recovery.ts): what is possible, and why something is not, is said by the server; what is sent back names the state the list was made from, so that an old list is refused.
func _expedition(r: Dictionary, wide: float) -> VBoxContainer:
	var c := Ui.column(9)
	c.add_child(Ui.words(r.party_name if r.get("party_name") else "Blackmarsh expedition", wide, 21, Ui.TEXT))
	(c.get_child(0) as Label).add_theme_font_override("font", Ui.strong())
	c.add_child(_quiet(", ".join(HeroDraft.list(r, "hero_names")), wide, 17))
	if r.get("unavailable_reason"):
		c.add_child(_quiet(r.unavailable_reason, wide, 17, AMBER))
		return c
	if _wrong.get("id") == r.id:
		var l := _quiet(_wrong.text, wide, 17, RED)
		l.name = "Error"
		l.accessibility_live = AccessibilityServer.LIVE_ASSERTIVE
		c.add_child(l)
	if _works == r.id: c.add_child(_quiet("Working on this expedition…", wide, 17))
	var way := func(text: String, name_: String, press: Callable, about := "") -> void:
		if about: c.add_child(_quiet(about, wide, 17))
		var b := _button(text, name_ + "_" + r.id, press, "gold")
		b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		c.add_child(b)
	if link.campaign.get("id") == r.id and link.campaign.get("combat") is Dictionary: way.call("Continue combat", "Fight", resume, "This fight is open in the current session.")
	else:
		var live := {}
		var before := {}
		for o: Dictionary in HeroDraft.list(r, "recovery_options"):
			if o.kind == "live_checkpoint" and not live: live = o
			if o.kind == "precombat" and o.available and not before: before = o
		if r.get("interrupted_combat"): c.add_child(_quiet("Combat was interrupted. Choose how to continue.", wide, 17, AMBER))
		if live and live.available: way.call("Resume saved fight", "Live", resume_expedition.bind(r.id, {recovery = "live_checkpoint", revision = live.revision, checkpoint_id = live.checkpoint_id}), "The saved fight restarts after its last saved action.")
		elif live: c.add_child(_quiet("Saved fight unavailable. %s" % (live.reason if live.get("reason") else ""), wide, 17, AMBER))
		if before: way.call("Restore precombat checkpoint", "Before", resume_expedition.bind(r.id, {recovery = "precombat", revision = before.revision}), "Return to the moment before this fight. All progress in the fight is lost%s." % (", and its saved fight is deleted" if live else ""))
		else: way.call("Resume expedition", "Expedition", resume_expedition.bind(r.id, {}))
	var on: bool = r.get("live_combat_autosave") == true
	var e := Entry.new("Autosave_" + r.id, wide, keep_fights.bind(r.id, not on), on, busy)
	c.add_child(e.with_box().head("Autosave live combat", 18).say("Saves your fight as you play, so it can be resumed after a restart. Turning this off deletes the saved fight.", 16))
	return c

func _draw_save() -> void:
	var v := sheet("Save game", go.bind("menu"))
	v.add_child(_quiet("Save this point in your Blackmarsh expedition, including combat. Autosaves will not overwrite it."))
	v.add_child(Ui.label("Save name", 17, Ui.SOFT))
	var b := _button("Saving…" if busy else "Save", "SaveNow", save_campaign, "gold")
	var may := func() -> void: b.disabled = busy or _save_name.strip_edges() == "" or not link.campaign
	var f := field("SaveName", _save_name, "Save name", func(t: String) -> void:
		_save_name = t
		_saved = ""
		var told := root.find_child("Saved", true, false) as Label
		if told: told.text = ""
		may.call())
	f.editable = not busy
	f.text_submitted.connect(func(_t: String) -> void: save_campaign())
	v.add_child(f)
	if _saved:
		var l := _quiet("Saved “%s”. Find it in Load game → Blackmarsh manual saves." % _saved, WIDE, 18, Ui.HEAL)
		l.name = "Saved"
		l.accessibility_live = AccessibilityServer.LIVE_POLITE
		v.add_child(l)
	may.call()
	_to_the_right()
	foot.add_child(b)

## Can be read and reached, but not opened yet.
func _listed(name_: String) -> Entry:
	var e := Entry.new(name_, WIDE, Callable())
	e.mouse_default_cursor_shape = Control.CURSOR_ARROW
	return e

## "2026-12-25T18:04:11.52+00:00" -> "2026-12-25 19:04" by the clock of this computer.
static func _when(t: String) -> String:
	var s := Time.get_unix_time_from_datetime_string(t.left(19))
	return Time.get_datetime_string_from_unix_time(s + int(Time.get_time_zone_from_system().bias) * 60, true).left(16).replace(" ", char(0xA0)) if s > 0 else t

# ---------------------------------------------------------------- where the keyboard is
## Everything Tab stops at.  A group of choices or a list is one stop; the arrows move inside it.
func stops() -> Array:
	var all: Array[Control] = []
	Hud._gather(_middle, all)
	var r := []
	var last := ""
	for c in all:
		if c is ScrollContainer: continue
		var g: String = c.get_meta("group", "")
		if g != "" and g == last: r[-1].append(c)
		else: r.append([c])
		last = g
	return r

## Where the keyboard begins on a new screen: at the first thing to choose, otherwise at a button below.
func _home() -> Control:
	for b: Node in _middle.find_children("*", "Button", true, false): if b.has_meta("home") and not b.disabled: return b
	for from: Node in [body, foot, root.find_child("Retry", true, false), _middle]:
		if from == null: continue
		if from is Button: return from
		var all: Array[Control] = []
		Hud._gather(from, all)
		all = all.filter(func(c: Control) -> bool: return not c is ScrollContainer)
		if all: return _of_group(all.filter(func(c: Control) -> bool: return c.get_meta("group", str(c.get_instance_id())) == all[0].get_meta("group", str(all[0].get_instance_id()))))
	return null

## In a group the one that is chosen, or else the first.
static func _of_group(g: Array) -> Control:
	for c: Control in g: if c is Entry and c.on or c.get_meta("on", false): return c
	return g[0]

func tab(way: int) -> void:
	var all := stops()
	if all.is_empty(): return
	var had := get_viewport().gui_get_focus_owner()
	var at := -1 if way > 0 else all.size()
	for i in all.size(): if had in all[i]: at = i
	_of_group(all[posmod(at + way, all.size())]).grab_focus()

func _input(e: InputEvent) -> void:
	if not visible: return
	if e is InputEventMouseButton and e.pressed: by_keyboard = false
	if not e is InputEventKey or not e.pressed: return
	by_keyboard = true
	if e.keycode in [KEY_TAB, KEY_BACKTAB] and not e.ctrl_pressed and not e.alt_pressed:
		tab(-1 if e.shift_pressed or e.keycode == KEY_BACKTAB else 1)
		get_viewport().set_input_as_handled()
	elif e.keycode == KEY_ESCAPE and not e.echo:
		get_viewport().set_input_as_handled()
		if _back.is_valid() and not busy: _back.call()
