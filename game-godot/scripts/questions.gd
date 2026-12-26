class_name Questions extends Part
## Questions that have to be answered before anything else, low, so that the map stays in view (CombatDecision.tsx, InitiativeTie in Initiative.tsx), and the end of a fight.
## When one opens, the panel itself takes the keyboard and no answer is chosen in advance: an Enter that was still meant for the blow before cannot spend anything.
const WIDE := 640.0
const RIDERS := ["open hand", "stunning strike", "eldritch smite", "divine smite", "brutal strike", "cunning strike", "lifedrinker", "fire's burn", "frost's chill", "hill's tumble", "giant ancestry"]      # here the one who is asked has struck, not the other one
var panel: PanelContainer
var _tied: Array = []
var _shares := {}
var _sum: Label
var _answers: Array[Button] = []

func open() -> bool: return visible and panel != null
## Which question it is; a new one never takes over the button the keyboard was on.
func about() -> String: return "" if not open() else "%s %s" % [_shows[0], _shows[1].id if _shows[0] == "ask" else _shows[1] if _shows[0] == "end" else ""]

func show_state(s: Dictionary) -> void:
	var d: Variant = s.get("pending_decision")
	if battle.acting: build(null, Callable())
	elif Clicks.list(s, "initiative_ties"):
		var ids: Array = s.initiative_ties[0]
		if _tied.size() != ids.size() or not ids.all(func(i: String) -> bool: return i in _tied): _tied = ids.duplicate()
		build(["tie", _tied.duplicate()], _tie.bind(s))
	elif d is Dictionary: build(["ask", d], _ask.bind(s, d))
	elif battle.outcome: build(["end", battle.outcome], _end)
	else: build(null, Callable())

func _panel() -> VBoxContainer:
	panel = PanelContainer.new()
	panel.name = "Panel"
	panel.focus_mode = Control.FOCUS_CLICK
	panel.add_theme_stylebox_override("panel", Ui.box(Color(Ui.PANEL, .97), Ui.STRONG, 20, 14))
	add_child(panel)
	var v := Ui.column(10)
	panel.add_child(v)
	return v

func _title(text: String) -> Label:
	panel.accessibility_name = text
	return Ui.label(text, 25, Ui.ACCENT, Ui.display())

func _tie(s: Dictionary) -> void:
	var v := _panel()
	v.add_child(_title("Choose the order of tied heroes"))
	panel.accessibility_name = "Order tied heroes"
	v.add_child(Ui.words("These heroes rolled the same Initiative. Their order stays fixed for this fight.", WIDE))
	for i in _tied.size():
		var id: String = _tied[i]
		var who := id
		for e: Dictionary in s.initiative_order: if e.unit_id == id: who = e.name
		var row := Ui.row(10)
		row.add_child(Ui.label("%d." % (i + 1), 18, Ui.SOFT))
		var l := Ui.label(who)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(l)
		var up := Ui.button("↑", "Earlier_" + id, func() -> void:
			_tied.remove_at(i)
			_tied.insert(i - 1, id)
			hud.keep_focus(show_state.bind(s)), "", "Move %s earlier" % who)
		up.tooltip_text = "Move %s earlier" % who
		waits(up, i > 0)
		row.add_child(up)
		v.add_child(row)
	v.add_child(waits(Ui.button("Confirm turn order", "ConfirmOrder", func() -> void: hud.act.emit({type = "initiative_order", unit_ids = _tied.duplicate()}), "gold")))

func _ask(s: Dictionary, d: Dictionary) -> void:
	var v := _panel()
	var low: String = d.label.to_lower()
	var head := Ui.row(14)
	var pic := Ui.picture("icons", d.get("icon"))
	var emblem := Emblem.new(pic)
	head.add_child(emblem)
	var names := Ui.column(2)
	names.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	head.add_child(names)
	var line := Ui.row(12, true)
	line.custom_minimum_size.x = WIDE - 70
	line.add_child(_title(d.label))
	if s.get("arena", "") in ["combat", "quiet_cast"]: head.add_child(_out())
	if "reaction" in d.detail.to_lower(): line.add_child(Ui.chip("▲ Reaction Interrupt", ["#657982", "#1B2226", "#A9C2CC"]))
	elif "initiative swap" in low or low.begins_with("alert:"): line.add_child(Ui.chip("Initiative", ["#8D6B33", "#2D2212", "#E8C57B"]))
	names.add_child(line)
	var asked := Clicks.unit(s, d.unit_id)
	var other := Clicks.unit(s, d.get("trigger_unit_id")) if d.get("trigger_unit_id") != d.unit_id else {}
	if asked and other and not other.get("concealed", false):
		var first := asked if RIDERS.any(func(x: String) -> bool: return x in low) else other
		var second := other if first == asked else asked
		var who := Ui.row(6)
		for part: Array in [[first.name, first], [" strikes ", {}], [second.name, second]]: who.add_child(Ui.label(part[0], 17, Ui.SOFT if part[1].is_empty() else Color("#E19886") if part[1].controller == "ai" else Color("#A9C2CC"), Ui.plain() if part[1].is_empty() else Ui.strong()))
		names.add_child(who)
	v.add_child(head)
	v.add_child(Ui.words(d.detail, WIDE, 18))
	_shares.clear()
	_answers.clear()
	var all := Clicks.list(d, "allocations")
	var of := "selections" if "Spell" in d.label else "HP"
	for a: Dictionary in all: v.add_child(_share(d, a, of))
	_sum = Ui.label("", 17, Ui.SOFT)
	if all: v.add_child(_sum)
	var places: Array = d.options.filter(func(o: Dictionary) -> bool: return o.get("target") is Dictionary)
	var by_map := places.size() > 2
	if by_map: _map(v, s, d, places)
	var scroll := ScrollContainer.new()      # some questions have very many answers
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = hud.by_keyboard
	var many := Ui.row(8, true)
	many.custom_minimum_size.x = WIDE
	scroll.add_child(many)
	v.add_child(scroll)
	for i: int in d.options.size():
		var o: Dictionary = d.options[i]
		if by_map and o.get("target") is Dictionary: continue
		var skip: bool = o.id == "skip"
		var b := Ui.button(o.label, "Option_%d" % i, func() -> void: hud.act.emit(Clicks.decide(d, o, {} if skip else _shares.duplicate())), "" if skip else "gold")
		if (o.label as String).length() > 60:      # a whole sentence as an answer
			b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			b.custom_minimum_size.x = WIDE - 12
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		waits(b)
		if not skip: _answers.append(b)
		many.add_child(b)
	many.minimum_size_changed.connect(func() -> void: scroll.custom_minimum_size.y = minf(many.get_combined_minimum_size().y + 8, 330))
	many.sort_children.connect(func() -> void: scroll.custom_minimum_size.y = minf(many.get_combined_minimum_size().y + 8, 330))
	_count(d)

## In the campaign one can go to the menu while a question is open; it waits.
func _out() -> Button:
	var b := waits(Ui.button("Menu", "AskMenu", func() -> void: hud.menu.emit(), "small"))
	b.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	return b

## How much of a pool somebody gets: buttons, or typed.
func _share(d: Dictionary, a: Dictionary, of: String) -> Control:
	_shares[a.unit_id] = int(a.recommended)
	var row := Ui.row(8)
	var l := Ui.label("%s (up to %d %s)" % [a.name, a.maximum, of])
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(l)
	var field := LineEdit.new()
	field.name = ("Share_" + a.unit_id as String).validate_node_name()
	field.text = str(_shares[a.unit_id])
	field.max_length = 4
	field.alignment = HORIZONTAL_ALIGNMENT_CENTER
	field.custom_minimum_size.x = 70
	field.accessibility_name = l.text
	var put := func(n: int) -> void:
		_shares[a.unit_id] = clampi(n, 0, int(a.maximum))
		field.text = str(_shares[a.unit_id])
		_count(d)
	field.text_changed.connect(func(t: String) -> void:
		_shares[a.unit_id] = int(t) if t.is_valid_int() else -1
		_count(d))
	field.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventKey and e.pressed and e.keycode in [KEY_UP, KEY_DOWN]:
			put.call(maxi(0, _shares[a.unit_id]) + (1 if e.keycode == KEY_UP else -1))
			field.accept_event())
	row.add_child(Ui.button("−", "Less_" + a.unit_id, func() -> void: put.call(maxi(0, _shares[a.unit_id]) - 1), "small", "Less for " + a.name))
	row.add_child(field)
	row.add_child(Ui.button("+", "More_" + a.unit_id, func() -> void: put.call(maxi(0, _shares[a.unit_id]) + 1), "small", "More for " + a.name))
	return row

func _count(d: Dictionary) -> void:
	var all := Clicks.list(d, "allocations")
	if all.is_empty(): return
	var sum: int = _shares.values().reduce(func(a: int, b: int) -> int: return a + maxi(0, b), 0)
	_sum.text = "Allocate %d / %d %s" % [sum, d.pool, "selections" if "Spell" in d.label else "HP"]
	var good: bool = sum > 0 and sum <= d.pool and all.all(func(a: Dictionary) -> bool: return _shares[a.unit_id] >= 0 and _shares[a.unit_id] <= a.maximum)
	for w in _waits: if w[0] in _answers: w[1] = good
	busy(battle.acting)

## More than two places to choose from: a small map with north above.
func _map(v: VBoxContainer, s: Dictionary, d: Dictionary, places: Array) -> void:
	v.add_child(Ui.words("North ↑ · Choose a highlighted destination. Gold marks your position.", WIDE, 16, Ui.SOFT))
	var by := {}
	for o: Dictionary in places: by[Vector2i(int(o.target.x), int(o.target.y))] = o
	var one := minf(30.0, floorf(minf(WIDE / s.width, 460.0 / s.height)) - 2)
	var grid := GridContainer.new()
	grid.columns = int(s.width)
	grid.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 2)
	for y in int(s.height): for x in int(s.width):
		var o: Dictionary = by.get(Vector2i(x, y), {})
		if o:
			var b := Ui.button("", "Option_%d" % d.options.find(o), func() -> void: hud.act.emit(Clicks.decide(d, o, {})), "", o.label)
			b.tooltip_text = o.label
			for k: String in ["normal", "hover", "pressed"]: b.add_theme_stylebox_override(k, Ui.box(Color("#54707C") if k == "normal" else Color("#8FB2C0"), Ui.MOVE, 0))
			b.custom_minimum_size = Vector2(one, one)
			grid.add_child(waits(b))
			continue
		var c := ColorRect.new()
		c.custom_minimum_size = Vector2(one, one)
		c.color = Color("#15120F")
		for u: Dictionary in s.units:
			if u.position.x != x or u.position.y != y or u.get("concealed", false): continue
			c.color = Ui.ACCENT if u.id == d.unit_id else Ui.THREAT if u.controller == "ai" else c.color
			c.tooltip_text = u.name
		grid.add_child(c)
	v.add_child(grid)

func _end() -> void:
	var v := _panel()
	v.add_child(_title("No enemy is left standing in sight." if battle.outcome == "won" else "Your party has fallen."))
	var row := Ui.row(10)
	row.add_child(Ui.button("New fight", "NewFight", func() -> void: hud.again.emit(), "gold"))
	row.add_child(Ui.button("Look at the map", "Stay", func() -> void:
		battle.outcome = ""
		battle.stay = true
		hud.show_state(battle.state)))
	row.add_child(Ui.button("Menu", "EndMenu", func() -> void: hud.menu.emit()))
	v.add_child(row)

## The picture of what is asked about, or a shield.
class Emblem extends Control:
	var picture: Texture2D
	func _init(p: Texture2D) -> void:
		picture = p
		custom_minimum_size = Vector2(56, 56)
		size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	func _draw() -> void:
		draw_rect(Rect2(0, 0, 56, 56), Color("#120E0B"))
		if picture: draw_texture_rect(picture, Rect2(0, 0, 56, 56), false, Color(1.2, 1.2, 1.2))
		else:
			draw_polyline([Vector2(28, 8), Vector2(12, 15), Vector2(12, 28), Vector2(17, 40), Vector2(28, 49), Vector2(39, 40), Vector2(44, 28), Vector2(44, 15), Vector2(28, 8)], Ui.ACCENT, 2, true)
			draw_line(Vector2(28, 14), Vector2(28, 42), Color(Ui.ACCENT, .6), 2, true)
			draw_line(Vector2(18, 25), Vector2(38, 25), Color(Ui.ACCENT, .6), 2, true)
		draw_rect(Rect2(0, 0, 56, 56), Ui.BORDER, false, 1)
