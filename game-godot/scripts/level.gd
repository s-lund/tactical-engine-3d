class_name Level extends Sheet
## A new level, or choices of this level that are still open (LevelUpPanel.tsx): first what the hero gains, then what there is to choose.  What is chosen is kept in level_draft.gd until it is confirmed.
const WIDE := 1120.0
var who := ""      ## the hero
var d: LevelDraft
var step := "gains"
var error := ""      ## why the server refused it; stays until something is accepted
var _list := ""      ## the list of spells that is open
var _key := ""

func _init(hud_: Hud) -> void:
	super(hud_, "Level", "Level up")
	stays = true

static func of(s: Dictionary, id: String) -> Dictionary:
	for v: Dictionary in Clicks.list(s, "advancement"): if v.unit_id == id: return v
	return {}

func begin(id: String) -> void:
	who = id
	_key = ""
	error = ""
	hud.told_level("")
	hud.prepare.start_anew()
	open()

func leave() -> void:
	if hud.battle.acting: return
	close()
	hud.show_state(hud.battle.state)      # spells that wait to be chosen come back

func hear(why: String) -> bool:
	if visible: error = why
	return visible

func _again() -> void: hud.keep_focus(show_state.bind(hud.battle.state))

func _show(s: Dictionary) -> void:
	var v := of(s, who)
	if v.is_empty():
		close()
		return
	var key := "%s:%d:%d" % [v.unit_id, v.current_level, v.revision]
	if key != _key:      # another hero, or the server knows something newer
		_key = key
		d = LevelDraft.new(v)
		_to("gains")
	panel.accessibility_name = ("Level up " if d.rises() else "Character choices for ") + v.name
	part.build([v, d.choices.duplicate(), d.spells, step, _list, error, hud.battle.acting, hud.root.size], _build.bind(v, s))
	part.busy(hud.battle.acting)

func _to(where: String) -> void:
	step = where
	_list = SpellPick.first(d.view.spells) if d.has_spells() else ""

func _build(v: Dictionary, s: Dictionary) -> void:
	var all := Ui.column(12)
	part.add_child(all)
	var top := Ui.row(18)
	var pic := Ui.picture("portraits", (s.party.filter(func(m: Dictionary) -> bool: return m.id == who) + [{}])[0].get("kind"))
	if pic: top.add_child(Story.Face.new(pic, Vector2(84, 112)))
	var about := Ui.column(0)
	about.size_flags_vertical = SIZE_SHRINK_CENTER
	about.add_child(Story._small("Ready to advance" if v.ready and d.rises() else "Available character choices" if v.ready else "Character progression", Color("#E8C57B")))
	about.add_child(Ui.label(v.name, 29, Ui.ACCENT, Ui.display()))
	about.add_child(Ui.label("%s · Level %d%s" % [HeroDraft.words(v.class_id), v.current_level, " → %d" % v.target_level if v.ready and d.rises() else ""], 19, Ui.TEXT, Ui.strong()))
	about.add_child(Ui.label("%d XP%s" % [v.xp, " / %d for the next level" % v.next_level_xp if v.get("next_level_xp") != null else ""], 17, Ui.SOFT))
	top.add_child(about)
	all.add_child(top)
	if error: all.add_child(_wrong(error))
	if v.ready:
		var way := Ui.row(8)
		way.accessibility_name = "Level-up steps"
		for a: Array in [["gains", "1 · Review gains"]] + ([["choices", "2 · Make choices"]] if d.has_choices() else []):
			var b := Ui.choice(a[1], "Level_step_" + a[0], a[0] == step, func() -> void:
				_to(a[0])
				_again())
			b.set_meta("group", "steps")
			way.add_child(b)
		all.add_child(way)
	var body := roll(all, "LevelBody", WIDE, 390 if error else 330, 10)
	if step == "gains":
		for t: String in v.gains: body.add_child(_row(t, Color("#8D6B33"), Color("#21180D"), Color("#F4E6C6"), 19))
		for t: String in Clicks.list(v, "limitations"): body.add_child(_row(t, Color("#4A3D2F"), Color("#15110E"), Color("#B0A287"), 17))
		if v.ready: body.add_child(Ui.words("Your gains apply together when you confirm. Spent resources stay spent; new capacity is added.", WIDE, 17, Color("#B0A287")))
	else:
		for g: Dictionary in d.groups(): body.add_child(_group(g))
		if d.has_spells(): SpellPick.draw(body, v.spells, d.spells, _list, WIDE, func(next: Dictionary) -> void:
			d.spells = next
			_again(), func(list: String) -> void:
			_list = list
			_again(), d.elsewhere())
	if v.get("reason"): all.add_child(Ui.words(v.reason, WIDE, 18, Color("#E8C57B")))
	var foot := Ui.row(12)
	foot.alignment = BoxContainer.ALIGNMENT_END
	var later := Ui.button("Decide later" if v.ready else "Close", "CloseLevelContent", leave)
	later.tooltip_text = "Esc"
	foot.add_child(part.waits(later))
	if v.ready and step == "gains" and d.has_choices(): foot.add_child(Ui.button("Continue to choices", "LevelGo", func() -> void:
		_to("choices")
		_again(), "gold"))
	elif v.ready: foot.add_child(part.waits(Ui.button("Applying…" if hud.battle.acting else "Confirm level %d" % v.target_level if d.rises() else "Apply choices", "LevelConfirm", _confirm, "gold"), v.can_confirm and d.complete()))
	all.add_child(foot)

func _confirm() -> void:
	hud.act.emit(d.sends())
	_again()

static func _wrong(text: String) -> Label:
	var l := Ui.words(text, WIDE, 18, Menus.RED)
	l.name = "Refused"
	l.add_theme_stylebox_override("normal", Ui.box(Color("#2D1410"), Ui.THREAT, 12))
	l.accessibility_live = AccessibilityServer.LIVE_ASSERTIVE
	return l

func _row(text: String, border: Color, ground: Color, colour: Color, size_: int) -> Control:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Ui.box(ground, border, 14))
	p.add_child(Ui.words(text, WIDE - 28, size_, colour))
	return p

## One thing to choose.
func _group(g: Dictionary) -> Control:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Ui.box(Color("#17120E"), Color("#4A3D2F"), 14))
	var v := Ui.column(8)
	p.add_child(v)
	var now: Array = d.choices.get(g.id, [])
	var most := int(g.count)
	v.add_child(Ui.label("%s · %d/%d" % [g.label, now.size(), most], 20, Ui.ACCENT, Ui.strong()))
	if g.optional:
		var e := Entry.new("Decide_" + g.id, 420, func() -> void:
			d.decide(g, not d.choices.has(g.id))
			_again(), d.choices.has(g.id))
		e.with_box().say("Choose now (you can decide later)", 18)
		e.size_flags_horizontal = SIZE_SHRINK_BEGIN
		e.set_meta("pick", g.id)
		v.add_child(e)
	if g.optional and not d.choices.has(g.id): return p
	var grid := GridContainer.new()
	var long: int = g.options.reduce(func(n: int, o: String) -> int: return maxi(n, LevelDraft.words(o).length()), 0)
	grid.columns = 4 if long < 26 else 3 if long < 38 else 2
	for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 8)
	for o: String in g.options:
		var on: bool = o in now
		var e := Entry.new("Choose_%s_%s" % [g.id, o], (WIDE - 28 - 8.0 * (grid.columns - 1)) / grid.columns, func() -> void: if not (on and most == 1):
			d.turn(g, o)
			_again(), on, most > 1 and not on and now.size() >= most)
		e.with_box(most == 1).say(LevelDraft.words(o), 18, Color("#F4E6C6") if on else Ui.TEXT)
		e.set_meta("group", g.id)
		e.set_meta("pick", o)
		grid.add_child(e)
	v.add_child(grid)
	return p

## Spells that have to be chosen between two fights, mostly after a long rest (SpellChoicesPanel.tsx).  Opens by itself, one hero after the other, and can be put off.
class Prepare extends Sheet:
	var now := {}
	var error := ""
	var put_off := false
	var _list := ""
	var _key := ""

	func _init(hud_: Hud) -> void:
		super(hud_, "Prepare", "Spell choices")
		stays = true

	## The first that waits, or {}.
	static func waits(s: Dictionary) -> Dictionary: return Clicks.list(s, "spell_choices")[0] if Clicks.list(s, "spell_choices") else {}

	func start_anew() -> void:
		_key = ""
		close()

	## Opens when there is something to choose and nothing about levels is open.
	func offer(s: Dictionary) -> void:
		var v := waits(s)
		if v.is_empty() or hud.level.visible:
			start_anew()
			return
		var key := "%s:%d:%d" % [v.unit_id, v.revision, v.level]
		if key != _key:
			_key = key
			now = v.recommended
			error = ""
			put_off = false
			_list = SpellPick.first(v)
		if put_off: return
		if visible: show_state(s)
		else: open()

	func again() -> void:
		put_off = false
		_list = SpellPick.first(waits(hud.battle.state))
		hud.show_state(hud.battle.state)

	func leave() -> void:
		if hud.battle.acting: return
		put_off = true
		close()
		hud.show_state(hud.battle.state)

	func hear(why: String) -> bool:
		if visible: error = why
		return visible

	func _again() -> void: hud.keep_focus(show_state.bind(hud.battle.state))

	static func title(v: Dictionary) -> String:
		return "%s — %s" % [v.name, "Choose Fighting Style cantrips" if SpellPick.new_warrior(v) else "Character level %d: spell choices" % v.level if v.context == "level" else "Prepare after resting"]

	func _show(s: Dictionary) -> void:
		var v := waits(s)
		if v.is_empty():
			start_anew()
			return
		panel.accessibility_name = "Spell choices for " + v.name
		part.build([v, now, _list, error, hud.root.size], _build.bind(v))
		part.busy(hud.battle.acting)

	func _build(v: Dictionary) -> void:
		var all := Ui.column(12)
		part.add_child(all)
		all.add_child(Ui.label(title(v), 27, Ui.ACCENT, Ui.display()))
		if error: all.add_child(Level._wrong(error))
		SpellPick.draw(roll(all, "PrepareBody", WIDE, 250 if error else 190, 10), v, now, _list, WIDE, func(next: Dictionary) -> void:
			now = next
			_again(), func(list: String) -> void:
			_list = list
			_again())
		var foot := Ui.row(12)
		foot.add_child(part.waits(Ui.button("Confirm choices", "PrepareConfirm", func() -> void:
			hud.act.emit({type = "spell_choices", unit_id = v.unit_id, revision = v.revision, selection = now})
			part.busy(hud.battle.acting), "gold"), SpellPick.done(v, now)))
		var b := Ui.button("Cancel", "ClosePrepareContent", leave)
		b.tooltip_text = "Esc"
		foot.add_child(part.waits(b))
		all.add_child(foot)
