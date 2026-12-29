class_name Road extends RefCounted
## The Ash Valley road screen, track-north intro, leave-midway warning, and castle-gate handover list (DESIGN.md §§2, 6, 7).
## Owned by Menus (paralleling Creator); talks strictly to backend REST routes.

var menus: Menus
var party: Dictionary = {}
var state: Dictionary = {}
var preview: Dictionary = {}
var selected_stop := "drowned_mill"
var wand_bearer: Variant = null
var return_screen := "parties"
var leave_return_to_play := false

func _init(menus_: Menus) -> void:
	menus = menus_

func open(party_: Dictionary, back_to := "parties") -> void:
	party = party_.duplicate(true)
	return_screen = back_to
	leave_return_to_play = false
	state = {}
	menus.screen = "road"
	menus.fail("")
	menus.draw()
	_load_road()

func open_now(party_: Dictionary, back_to := "parties") -> String:
	party = party_.duplicate(true)
	return_screen = back_to
	leave_return_to_play = false
	state = {}
	menus.screen = "road"
	menus.fail("")
	menus.draw()
	return await _fetch_road()

func open_leave(party_id: String) -> void:
	party = {id = party_id}
	leave_return_to_play = true
	state = {}
	menus.screen = "road_leave"
	menus.fail("")
	menus.draw()
	_load_road()

func open_handover(party_: Dictionary, back_to := "parties") -> void:
	party = party_.duplicate(true)
	return_screen = back_to
	wand_bearer = null
	preview = {}
	menus.screen = "handover"
	menus.fail("")
	menus.draw()
	_load_preview()

func _fetch_road() -> String:
	var p_ans := await menus.link.ask(HTTPClient.METHOD_GET, "/parties/" + party.id)
	if p_ans.ok and p_ans.data is Dictionary: party = p_ans.data
	var a := await menus.link.ask(HTTPClient.METHOD_GET, "/parties/%s/road" % party.id)
	if not a.ok: return a.error if a.error else "Could not load the Ash valley road."
	state = a.data
	var avail: Array = Clicks.list(state, "stops").filter(func(s: Dictionary) -> bool: return s.can_enter)
	if avail and not Clicks.list(state, "stops").any(func(s: Dictionary) -> bool: return s.id == selected_stop and s.can_enter):
		selected_stop = avail[0].id
	return ""

func _load_road() -> void:
	menus._do(_fetch_road, _load_road)

func _fetch_preview() -> String:
	var p_ans := await menus.link.ask(HTTPClient.METHOD_GET, "/parties/" + party.id)
	if p_ans.ok and p_ans.data is Dictionary: party = p_ans.data
	var body := {party_id = party.id, party_revision = party.revision}
	if wand_bearer is String and wand_bearer != "": body["wand_bearer_id"] = wand_bearer
	var a := await menus.link.ask(HTTPClient.METHOD_POST, "/campaigns/handover/preview", body)
	if not a.ok: return a.error if a.error else "Could not check castle-gate handover."
	preview = a.data
	var w: Variant = preview.get("wand")
	if w is Dictionary and w.get("bearer_id"): wand_bearer = w.bearer_id
	return ""

func _load_preview() -> void:
	menus._do(_fetch_preview, _load_preview)

func mark_intro_seen() -> void:
	menus._do(func() -> String:
		var a := await menus.link.ask(HTTPClient.METHOD_POST, "/parties/%s/road/intro-seen" % party.id, {})
		if not a.ok: return a.error if a.error else "Could not open the valley map."
		state = a.data
		return "", mark_intro_seen)

func start_stop(stop_id: String) -> void:
	if stop_id == Menus.CAMPAIGN:
		if state.get("needs_handover", false):
			open_handover(party, "road")
		else:
			menus.depart(party, Menus.CAMPAIGN)
		return
	menus._do(func() -> String:
		var why := await menus._enters("/parties/%s/road/start" % party.id, {scenario_id = stop_id, revision = state.party_revision}, "Could not start this road stop.")
		if why:
			var a := await menus.link.ask(HTTPClient.METHOD_GET, "/parties/%s/road" % party.id)
			if a.ok: state = a.data
		return why, start_stop.bind(stop_id))

func confirm_leave() -> void:
	menus._do(func() -> String:
		var a := await menus.link.ask(HTTPClient.METHOD_POST, "/parties/%s/road/leave" % party.id, {revision = state.party_revision, confirmed = true})
		if not a.ok: return a.error if a.error else "Could not leave this stop."
		state = a.data
		leave_return_to_play = false
		menus.screen = "road"
		var avail: Array = Clicks.list(state, "stops").filter(func(s: Dictionary) -> bool: return s.can_enter)
		if avail: selected_stop = avail[0].id
		return "", confirm_leave)

func confirm_handover() -> void:
	menus._do(func() -> String:
		var ho := {}
		if wand_bearer is String and wand_bearer != "": ho["wand_bearer_id"] = wand_bearer
		var why := await menus._enters("/campaigns", {
			scenario_id = Menus.CAMPAIGN,
			party_id = preview.party_id,
			party_revision = preview.party_revision,
			handover = ho,
		}, "Could not board the barge to Castle Blackmarsh.")
		if why: await menus.refresh()
		return why, confirm_handover)

# ---------------------------------------------------------------- drawing
func draw_road() -> void:
	var back := func() -> void:
		menus.go(return_screen)
		menus.refresh()
	if state.is_empty():
		var v := menus.sheet("The Road North", back, 960.0)
		v.add_child(menus._quiet("Loading the Ash valley road…" if menus.error == "" else "", 960.0))
		return
	if not state.get("intro_seen", false):
		_draw_intro(back)
		return
	_draw_map(back)

func _draw_intro(back: Callable) -> void:
	const W := 920.0
	var v := menus.sheet(state.get("intro_title", "The Road North"), back, W)
	var pic := Ui.asset(state.get("track_art_url"))
	if pic:
		var frame := PanelContainer.new()
		frame.add_theme_stylebox_override("panel", Ui.box(Color("#0E0D0C"), Ui.STRONG, 4))
		var tex := TextureRect.new()
		tex.texture = pic
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tex.custom_minimum_size = Vector2(W - 24, (W - 24) * 2.0 / 3.0)
		frame.add_child(tex)
		v.add_child(frame)
	v.add_child(menus._quiet(state.get("intro_text", ""), W, 20, Color("#E8DEC8")))
	v.add_child(menus._quiet("Party: " + state.get("party_name", party.get("name", "")), W, 16, Color("#B0A287")))
	menus._to_the_right()
	var go_btn := menus._button("Open the Ash valley map", "RoadContinue", mark_intro_seen, "gold")
	go_btn.set_meta("home", true)
	menus.foot.add_child(go_btn)

func _draw_map(back: Callable) -> void:
	const W := 1060.0
	const MAP_W := 600.0
	const MAP_H := 400.0
	const SIDE_W := 420.0
	var v := menus.sheet("The Road to Castle Blackmarsh", back, W)
	v.add_child(menus._quiet("Choose any stop along the Ash. Each road story can be played once, in any order, or you may sail straight for the castle.", W, 17, Color("#C5B291")))

	var split := Ui.row(24)
	v.add_child(split)

	# Left: painted Ash valley map with river waypoints, moving marker, and 3 clickable stop pins.
	var map_frame := PanelContainer.new()
	map_frame.add_theme_stylebox_override("panel", Ui.box(Color("#0E0D0C"), Ui.STRONG, 4))
	var board := Control.new()
	board.name = "AshValleyMap"
	board.custom_minimum_size = Vector2(MAP_W, MAP_H)
	var art := Ui.asset(state.get("map_art_url"))
	var waypoints: Array = Clicks.list(state, "route_waypoints")
	var marker_idx := int(state.get("marker_index", 0))
	board.draw.connect(func() -> void:
		if art: board.draw_texture_rect(art, Rect2(Vector2.ZERO, board.size), false)
		if waypoints.size() >= 2:
			var pts := PackedVector2Array()
			for pt: Array in waypoints:
				pts.append(Vector2(float(pt[0]) / 100.0 * board.size.x, float(pt[1]) / 100.0 * board.size.y))
			board.draw_polyline(pts, Color("#E8C57B", 0.55), 3.0, true)
			var idx := clampi(marker_idx, 0, pts.size() - 1)
			var pos := pts[idx]
			board.draw_circle(pos, 10.0, Color("#14100C", 0.9))
			board.draw_circle(pos, 7.0, Color("#F2C96B"))
	)
	var stops: Array = Clicks.list(state, "stops")
	for s: Dictionary in stops:
		var pin := Ui.choice(s.title, "RoadPin_" + s.id, selected_stop == s.id, func() -> void:
			selected_stop = s.id
			menus.draw())
		pin.set_meta("group", "road_pins")
		pin.add_theme_font_size_override("font_size", 14)
		var tag := _status_tag(s)
		if tag != "": pin.text = "%s (%s)" % [_short_pin_name(s.id), tag]
		else: pin.text = _short_pin_name(s.id)
		pin.size = pin.get_combined_minimum_size()
		var px := clampf(float(s.x) / 100.0 * MAP_W - pin.size.x / 2.0, 6.0, MAP_W - pin.size.x - 6.0)
		var py := clampf(float(s.y) / 100.0 * MAP_H - pin.size.y / 2.0, 6.0, MAP_H - pin.size.y - 6.0)
		pin.position = Vector2(px, py)
		board.add_child(pin)
	map_frame.add_child(board)
	split.add_child(map_frame)

	# Right: stop cards & active selection detail.
	var side := Ui.column(10)
	side.custom_minimum_size.x = SIDE_W
	split.add_child(side)
	var chosen: Dictionary = {}
	for s: Dictionary in stops:
		var on: bool = s.id == selected_stop
		if on: chosen = s
		var badge := _status_tag(s)
		var subtitle: String = str(s.place_label) + (" · " + badge if badge != "" else "")
		var e := Entry.new("RoadStop_" + str(s.id), SIDE_W, func() -> void:
			selected_stop = str(s.id)
			menus.draw(), on, false)
		e.set_meta("group", "road_stops")
		e.head(str(s.title), 19).say(subtitle, 15, Color("#E8C57B") if s.can_enter else Color("#9C8F76"))
		side.add_child(e)

	if not chosen.is_empty():
		var detail := Ui.column(8)
		detail.add_child(Ui.words(str(chosen.summary), SIDE_W - 28, 17, Color("#E2D6BC")))
		if chosen.get("outcome_label"):
			detail.add_child(Ui.words("Status: " + str(chosen.outcome_label), SIDE_W - 28, 16, Color("#E8C57B")))
		if chosen.get("reason"):
			detail.add_child(Ui.words(str(chosen.reason), SIDE_W - 28, 16, Menus.AMBER))
		var action_label: String = (
			"Prepare barge to Castle Blackmarsh" if chosen.id == Menus.CAMPAIGN and state.get("needs_handover", false)
			else "Start at Castle Blackmarsh" if chosen.id == Menus.CAMPAIGN
			else "Travel to " + str(chosen.title)
		)
		var go_stop := menus._button(action_label, "RoadEnter_" + str(chosen.id), start_stop.bind(str(chosen.id)), "gold", not chosen.can_enter)
		go_stop.set_meta("home", true)
		detail.add_child(go_stop)
		side.add_child(menus._inset(detail))

func draw_road_leave() -> void:
	var stay := func() -> void:
		if leave_return_to_play: menus.resume()
		else: menus.go("menu")
	var v := menus.sheet("Leave This Stop?", stay, 760.0)
	if state.is_empty():
		v.add_child(menus._quiet("Checking road state…" if menus.error == "" else "", 760.0))
		return
	var warn: String = state.get("leave_warning") if state.get("leave_warning") is String else "If you leave this stop now, you will not return to finish it. Continue back to the Ash valley road?"
	v.add_child(menus._quiet(warn, 760.0, 20, Color("#F2DEC0")))
	menus.foot.add_child(menus._button("Stay here", "LeaveCancel", stay))
	menus._to_the_right()
	var confirm := menus._button("Leave and return to the road", "LeaveConfirm", confirm_leave, "gold")
	menus.foot.add_child(confirm)

func draw_handover() -> void:
	const W := 920.0
	var cancel := func() -> void:
		if return_screen == "road": open(party, "parties")
		else:
			menus.go(return_screen)
			menus.refresh()
	var v := menus.sheet("Handover at the Castle Gate", cancel, W)
	if preview.is_empty():
		v.add_child(menus._quiet("Sorting supplies for the barge to Castle Blackmarsh…" if menus.error == "" else "", W))
		return

	v.add_child(menus._quiet("Your original party and older saves stay untouched. Castle Blackmarsh receives an independent copy after a day and a night by barge.", W, 17, Color("#C5B291")))

	var blockers: Array = Clicks.list(preview, "blockers")
	if blockers:
		var box := Ui.column(6)
		for b: String in blockers: box.add_child(Ui.words(b, W - 40, 18, Menus.RED))
		v.add_child(menus._inset(box))

	# Passage, days & Long Rest
	var passage := Ui.column(6)
	passage.add_child(Ui.label("Barge Passage & Rest", 20, Ui.ACCENT, Ui.display()))
	passage.add_child(Ui.words("Days: Day %d → Day %d (+1 day through the Black Marshes)" % [int(preview.day_before), int(preview.day_after)], W - 40, 17))
	var rested: Array = Clicks.list(preview, "rested_heroes")
	if rested: passage.add_child(Ui.words("Long Rest on the barge (SRD 5.2): " + ", ".join(rested), W - 40, 17, Color("#B9E3B2")))
	var unrested: Array = Clicks.list(preview, "unrested_heroes")
	if unrested: passage.add_child(Ui.words("At 0 HP — no Long Rest recovery: " + ", ".join(unrested), W - 40, 17, Menus.AMBER))
	var rem := int(preview.remainder_cp)
	var purse_line := (
		"Purse: %d gp · %d sp · %d cp → rounded up to %d gp" % [int(preview.gold_before_gp), rem / 10, rem % 10, int(preview.gold_after_gp)]
		if rem > 0 else "Purse: %d gp (unchanged)" % int(preview.gold_after_gp)
	)
	passage.add_child(Ui.words(purse_line, W - 40, 17))
	v.add_child(menus._inset(passage))

	# Wand of Magic Missiles (with bearer choice if needed)
	var w: Variant = preview.get("wand")
	if w is Dictionary:
		var wb := Ui.column(8)
		wb.add_child(Ui.label("Wand of Magic Missiles", 20, Ui.ACCENT, Ui.display()))
		var who: String = "Bearer: %s" % str(w.bearer_name) if w.get("bearer_name") else "Choose which hero carries the wand onto the barge:"
		wb.add_child(Ui.words("%s · %d/%d charges (recharges 1d6 + 1 at dawn). %s" % [w.name, int(w.charges), int(w.max_charges), who], W - 40, 17, Color("#F2DEC0")))
		var choices: Array = Clicks.list(preview, "wand_bearer_choices")
		if choices:
			var row := Ui.row(8, true)
			for ch: Dictionary in choices:
				var btn := Ui.choice(ch.name, "WandBearer_" + ch.id, wand_bearer == ch.id, func() -> void:
					wand_bearer = ch.id
					_load_preview())
				btn.set_meta("group", "wand_bearer")
				btn.disabled = menus.busy
				row.add_child(btn)
			wb.add_child(row)
		v.add_child(menus._inset(wb))

	# Potions & carried items
	var potions: Array = Clicks.list(preview, "potions")
	var carried: Array = Clicks.list(preview, "carried_items")
	if potions or carried:
		var bag := Ui.column(6)
		bag.add_child(Ui.label("Moved Into Personal Gear", 20, Ui.ACCENT, Ui.display()))
		for p_row: Dictionary in potions:
			bag.add_child(Ui.words("Potion of Healing ×%d → %s’s stash" % [int(p_row.qty), p_row.hero_name], W - 40, 17))
		for c_row: Dictionary in carried:
			bag.add_child(Ui.words("%s ×%d → %s’s carried items" % [c_row.name, int(c_row.qty), c_row.hero_name], W - 40, 17))
		v.add_child(menus._inset(bag))

	# Keepsakes
	var keepsakes: Array = Clicks.list(preview, "keepsakes")
	if keepsakes:
		var kb := Ui.column(6)
		kb.add_child(Ui.label("Keepsakes", 20, Ui.ACCENT, Ui.display()))
		kb.add_child(Ui.words("Shown in Commissions at Castle Blackmarsh (no monetary value or combat effect):", W - 40, 16, Color("#B0A287")))
		for k: Dictionary in keepsakes:
			var line := Ui.row(8)
			var ic := Ui.picture("items", k.icon_id)
			if ic:
				var tr := TextureRect.new()
				tr.texture = ic
				tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
				tr.custom_minimum_size = Vector2(28, 28)
				line.add_child(tr)
			line.add_child(Ui.words(k.name, W - 80, 17, Color("#EDE5D2")))
			kb.add_child(line)
		v.add_child(menus._inset(kb))

	# Eaten on the barge & left behind
	var eaten: Array = Clicks.list(preview, "eaten_on_barge")
	var dropped: Array = Clicks.list(preview, "left_behind")
	if eaten or dropped:
		var left_box := Ui.column(6)
		left_box.add_child(Ui.label("Used or Left Behind", 20, Ui.ACCENT, Ui.display()))
		for row: Dictionary in eaten:
			left_box.add_child(Ui.words("%s ×%d — %s" % [row.name, int(row.qty), row.note], W - 40, 16, Color("#C5B291")))
		for row: Dictionary in dropped:
			left_box.add_child(Ui.words("%s ×%d — %s" % [row.name, int(row.qty), row.note], W - 40, 16, Color("#9C8F76")))
		v.add_child(menus._inset(left_box))

	# Remembered outcomes
	var outcomes: Array = Clicks.list(preview, "outcomes")
	if outcomes:
		var ob := Ui.column(6)
		ob.add_child(Ui.label("What the Road Remembers", 20, Ui.ACCENT, Ui.display()))
		for line_text: String in outcomes:
			ob.add_child(Ui.words("• " + line_text, W - 40, 17, Color("#E2D6BC")))
		v.add_child(menus._inset(ob))

	menus.foot.add_child(menus._button("Cancel", "HandoverCancel", cancel))
	menus._to_the_right()
	var board_btn := menus._button("Board the barge", "HandoverConfirm", confirm_handover, "gold", not preview.get("can_depart", false))
	if preview.get("can_depart", false): board_btn.set_meta("home", true)
	menus.foot.add_child(board_btn)

static func _short_pin_name(id: String) -> String:
	return {"drowned_mill": "Ashgate Mill", "hollowbeck": "Hollowbeck", Menus.CAMPAIGN: "Castle Blackmarsh"}.get(id, id)

static func _status_tag(s: Dictionary) -> String:
	var st: String = str(s.get("status", "available"))
	if st == "available": return ""
	if st == "active": return "In progress"
	if s.get("outcome_label"): return str(s.outcome_label)
	return st.capitalize()
