class_name Creator extends RefCounted
## The screens on which a hero is made, in ten steps (CharacterCreator.tsx, ScoreAllocation.tsx, SpellPicker.tsx, CharacterSummary.tsx).  Instead of AppearancePicker.tsx one chooses a portrait; there is no custom art here.
## What a choice changes is in hero_draft.gd.  Where the browser version has lists to unfold, all choices lie open here.
const WIDE := 1180.0
const HIGH := 950.0
const NOTE := Color("#B0A287")
const AMBER := Color("#E0A95C")
var menus: Menus
var d := HeroDraft.new()
var portraits := []      ## what the server has: {kind, label, ...}; as many as there are
var portrait_error := ""
var spell_error := ""
var preview := {}      ## {record, armor_class} for the hero as chosen now, or {}
var preview_error := ""
var saving := false
var _suggested := ""      ## the portrait for this species and class
var _last := {}      ## the preview before, shown until the new one is there
var _list := ""      ## the list of spells that is open
var _asked_options := 0
var _asked_spells := 0
var _asked_preview := 0
var _spells_for := ""
var page := LookPage.new(self)      ## body, face, hair, colors
var _hint: Label
var _next: Button

func _init(menus_: Menus) -> void: menus = menus_

## The screen is entered: ask the server what there is.
func open() -> void:
	saving = false
	_list = ""
	_ask_options()
	_ask_spells()
	_ask_portraits()
	if _step() == "confirm": _ask_preview()

func _step() -> String: return HeroDraft.STEPS[d.step][0]
func _fetch(path: String) -> Dictionary: return await menus.link.ask(HTTPClient.METHOD_GET, path, null, 10)
func _draw_again() -> void: if menus.visible and menus.screen == "create": menus.draw()

func _ask_options() -> void:
	_asked_options += 1
	var mine := _asked_options
	var a := await _fetch("/meta/character-options")
	if mine != _asked_options: return
	if a.ok and not (a.data is Dictionary and a.data.get("classes") is Array and a.data.classes.all(func(k: Dictionary) -> bool: return k.get("suggested_scores") is Dictionary and k.get("equipment_details") is Array)):
		a = {ok = false, error = "Character options are incompatible with this app. Restart the backend with the current code, then retry."}
	if a.ok:
		d.take_options(a.data)
		menus.fail("")
		if d.key() != _spells_for: _ask_spells()
	else: menus.fail(a.error, _ask_options)
	_draw_again()

func _ask_spells() -> void:
	_asked_spells += 1
	var mine := _asked_spells
	var key := d.key()
	_spells_for = key
	spell_error = ""
	var a := await _fetch("/meta/spell-options?class_id=%s&divine_order=%s&primal_order=%s" % [d.draft.class_id.uri_encode(), d.draft.divine_order.uri_encode(), d.draft.primal_order.uri_encode()])
	if mine != _asked_spells: return
	if a.ok and not (a.data is Dictionary and a.data.get("recommended") is Dictionary and a.data.get("options") is Array and a.data.get("editable_fields") is Array):
		a = {ok = false, error = "Spell choices are incompatible with this app. Restart the backend with the current code, then retry."}
	if a.ok: d.take_spells(key, a.data)
	else: spell_error = "Could not load spell choices: " + a.error
	menus.keep()
	_draw_again()

func _ask_portraits() -> void:
	var a := await _fetch("/meta/appearances")
	portrait_error = "" if a.ok and a.data is Array else "Could not load the portraits. Your suggested portrait is still available."
	if portrait_error == "": portraits = a.data
	_draw_again()

func _ask_preview() -> void:
	_asked_preview += 1
	var mine := _asked_preview
	if preview: _last = preview
	preview = {}
	preview_error = ""
	var hero := d.hero()
	var a := await menus.link.ask(HTTPClient.METHOD_POST, "/characters/preview", hero, 10)
	if mine != _asked_preview: return
	if a.ok:
		preview = a.data
		if hero.get("appearance_kind") == null: _suggested = preview.record.kind
		elif _suggested == "":      # came back to a hero whose portrait is chosen: which one would it have been?
			var usual := await menus.link.ask(HTTPClient.METHOD_POST, "/characters/preview", hero.merged({appearance_kind = null}, true), 10)
			if mine != _asked_preview: return
			if usual.ok: _suggested = usual.data.record.kind
	else: preview_error = a.error if a.error else "Could not review character."
	_draw_again()

## After every choice.
func _changed() -> void:
	menus.fail("")
	preview = {}
	_suggested = "" if _step() != "confirm" else _suggested
	if d.key() != _spells_for: _ask_spells()
	if _step() == "confirm": _ask_preview()
	menus.keep()
	menus.draw()

func _go(by: int) -> void:
	if by > 0 and d.missing(): return
	if _step() == "look": page.leave()
	d.step = clampi(d.step + by, 0, HeroDraft.STEPS.size() - 1)
	menus.keep()
	if _step() == "confirm": _ask_preview()
	menus.draw()

func _save() -> void:
	if saving: return
	if d.draft.name.strip_edges() == "":
		d.step = 0
		menus.fail("Name is required.")
		menus.draw()
		return
	saving = true
	menus.fail("")
	menus.draw()
	var a := await menus.link.ask(HTTPClient.METHOD_POST, "/characters", d.hero())
	saving = false
	if a.ok:
		d = _anew()
		preview = {}
		_last = {}
		_suggested = ""
		_spells_for = ""
		menus.created(a.data)
		return
	menus.fail(a.error if a.error else "Could not create character")
	_draw_again()

func _anew() -> HeroDraft:
	var n := HeroDraft.new()
	if d.options: n.take_options(d.options)
	return n

# ---------------------------------------------------------------- the sheet
func draw() -> void:
	var back := menus.go.bind(menus.create_return)
	if d.options.is_empty():
		var w := menus.sheet("Create character", back, WIDE)
		if menus.error == "": w.add_child(menus._quiet("Loading options…", WIDE))
		return
	var v := menus.sheet("Create character — " + HeroDraft.STEPS[d.step][1], back, WIDE, HIGH, _way())
	call("_" + _step(), v)
	if d.step > 0: menus.foot.add_child(Ui.button("Previous", "Previous", _go.bind(-1)))
	menus._to_the_right()
	_hint = Ui.label("", 17, AMBER)
	_hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	menus.foot.add_child(_hint)
	if _step() == "confirm":
		_next = Ui.button("Saving…" if saving else "Create", "CreateDone", _save, "gold")
		_next.disabled = saving or preview.is_empty() or preview_error != ""
	else: _next = Ui.button("Next", "Next", _go.bind(1), "gold")
	_next.custom_minimum_size.x = 130
	menus.foot.add_child(_next)
	_may()

func _may() -> void:
	if _step() == "confirm": return
	var why := d.missing()
	_next.disabled = why != ""
	_hint.text = why if d.step > 0 else ""      # an empty name needs no explanation before anything is typed

## All steps, and which one this is.
func _way() -> Control:
	var line := Ui.row(6)
	line.accessibility_name = "Step %d of %d" % [d.step + 1, HeroDraft.STEPS.size()]
	for i in HeroDraft.STEPS.size():
		if i: line.add_child(Ui.label("›", 17, Ui.DIM))
		line.add_child(Ui.label(HeroDraft.STEPS[i][1], 17, Ui.ACCENT if i == d.step else Ui.SOFT if i < d.step else Color("#7A6F5D"), Ui.strong() if i == d.step else Ui.plain()))
	return line

func _title(into: Container, text: String) -> void: into.add_child(Ui.label(text, 20, Ui.ACCENT, Ui.strong()))
func _note(into: Container, text: String, colour := NOTE, wide := WIDE) -> void: into.add_child(Ui.words(text, wide, 18, colour))

static func _left(b: Button) -> Button:
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	return b

## One of several.  all: [[id, text, off]]; choose gets the id.
func _one(into: Container, title: String, group: String, all: Array, now: Variant, choose: Callable, says := "", least := 100.0) -> void:
	var v := Ui.column(6)
	if title: _title(v, title)
	var line := Ui.row(8, true)
	line.accessibility_name = says if says else title
	line.custom_minimum_size.x = WIDE
	for a: Array in all:
		var on: bool = a[0] == now
		var b := Ui.choice(a[1], "Pick_%s_%s" % [group, a[0]], on, func() -> void: if not on:
			choose.call(a[0])
			_changed())
		b.disabled = a.size() > 2 and a[2]
		b.toggle_mode = true
		b.set_pressed_no_signal(on)
		b.toggled.connect(func(_x: bool) -> void: b.set_pressed_no_signal(on))
		b.custom_minimum_size = Vector2(least, 44)
		b.add_theme_font_size_override("font_size", 19)
		b.set_meta("group", group)
		b.set_meta("pick", a[0])
		line.add_child(b)
	v.add_child(line)
	into.add_child(v)

## Things to tick.  all: [[id, text, on, off]]
func _many(into: Container, group: String, all: Array, turn: Callable, columns := 4) -> void:
	var grid := GridContainer.new()
	grid.columns = columns
	for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 8)
	for a: Array in all:
		var e := Entry.new("Tick_%s_%s" % [group, a[0]], (WIDE - 8.0 * (columns - 1)) / columns, func() -> void:
			turn.call(a[0])
			_changed(), a[2], a[3])
		e.with_box().say(a[1], 19, Color("#F4E6C6") if a[2] else Ui.TEXT)
		e.set_meta("group", group)
		e.set_meta("pick", a[0])
		grid.add_child(e)
	into.add_child(grid)

static func _named(all: Array) -> Array: return all.map(func(x: Dictionary) -> Array: return [x.id, x.name + (" (%s)" % x.reason if x.get("reason") else ""), x.get("selectable") == false])
static func _titled(all: Array) -> Array: return all.map(func(x: String) -> Array: return [x, HeroDraft.title(x)])

# ---------------------------------------------------------------- the steps
func _name(v: Container) -> void:
	_title(v, "Name")
	var f := menus.field("HeroName", d.draft.name, "Name", func(t: String) -> void:
		d.patch({name = t})
		menus.keep()
		_may(), "", 0)
	f.text_submitted.connect(func(_t: String) -> void: _go(1))
	v.add_child(f)

func _species(v: Container) -> void:
	var s := d.species()
	_one(v, "Species", "species", _named(d.options.species), d.draft.species_id, d.choose_species)
	if d.lineages(): _one(v, s.ancestry_label if s.get("ancestry_label") else "Lineage", "lineage", _named(d.lineages()), d.draft.lineage, func(id: String) -> void: d.patch({lineage = id}))
	if s.sizes.size() > 1: _one(v, "Size", "size", _titled(s.sizes), d.draft.size, func(id: String) -> void: d.patch({size = id}))
	# Character Creation: Choose Languages, rules/SRD_CC_v5.2.pdf
	_title(v, "Languages")
	_note(v, "Common is included. Choose two additional standard languages.")
	for i: int in [1, 2]:
		var other: Variant = d.draft.languages[3 - i]
		_one(v, "Standard language %d" % i, "language_%d" % i, d.options.languages.filter(func(l: String) -> bool: return l != "common").map(func(l: String) -> Array: return [l, HeroDraft.title(l), l == other]), d.draft.languages[i], func(id: String) -> void: d.choose_language(i, id))

func _class(v: Container) -> void:
	var k := d.klass()
	_one(v, "Class", "class", _named(d.options.classes.filter(func(c: Dictionary) -> bool: return c.selectable)), d.draft.class_id, d.choose_class, "", (WIDE - 40) / 6)      # two rows of six
	if HeroDraft.list(k, "divine_orders"): _one(v, "Divine Order", "divine_order", _named(k.divine_orders), d.draft.divine_order, func(id: String) -> void: d.patch({divine_order = id}))
	if HeroDraft.list(k, "primal_orders"): _one(v, "Primal Order", "primal_order", _named(k.primal_orders), d.draft.primal_order, func(id: String) -> void: d.patch({primal_order = id}))
	if HeroDraft.list(k, "fighting_styles").any(func(s: Dictionary) -> bool: return s.selectable): _one(v, "Fighting Style", "fighting_style", _named(k.fighting_styles), d.draft.fighting_style, func(id: String) -> void: d.patch({fighting_style = id}))
	var most := HeroDraft.count(k, "mastery_count")
	if most:
		_title(v, "Weapon Mastery — choose %d" % most)
		_note(v, "These choices unlock mastery properties when you use those weapons.")
		var now := d.masteries()
		_many(v, "mastery", HeroDraft.list(k, "mastery_options").map(func(w: String) -> Array: return [w, w.replace("_", " "), w in now, not w in now and now.size() >= most]), d.turn_mastery, 6)
	if k.get("magic_missile_split"): _many(v, "missile", [["split", "Split Magic Missile across targets", d.draft.magic_missile_split, false]], func(_id: String) -> void: d.patch({magic_missile_split = not d.draft.magic_missile_split}), 3)
	_note(v, "Choose spells on the Spells step. Recommendations are editable; current combat limitations are shown beside each spell." if k.cantrip_count or k.prepare_count else "This class does not choose spells at creation.")

func _background(v: Container) -> void:
	var now := d.background()
	var a: Dictionary = d.draft.background_asi
	var cards := Ui.row(8)
	for b: Dictionary in d.options.backgrounds:
		var on: bool = b.id == now.id
		var e := Entry.new("Pick_background_" + b.id, (WIDE - 24) / 4, func() -> void:      # also when it is the one: then its increases and the skills begin anew, as in the browser version
			d.choose_background(b.id)
			_changed(), on)
		e.head(b.name).say(" · ".join(b.abilities.map(func(x: String) -> String: return HeroDraft.SHORT[x]))).say(", ".join(b.skills.map(HeroDraft.title)), 16, NOTE)
		e.set_meta("group", "background")
		e.set_meta("pick", b.id)
		cards.add_child(e)
	v.add_child(cards)
	var box := Ui.column(8)
	_title(box, "What %s changes" % now.name)
	var abilities := ", ".join(now.abilities.map(HeroDraft.title))
	for r: Array in [["Ability scores", "Used in combat", abilities + ". Assign +2 and +1 to two of them, or +1 to all three. Applied after the Scores step."],
		["Skills", "Used for supported skill checks", " and ".join(now.skills.map(HeroDraft.title))],
		["Tool", "Stored", now.tool_name if now.get("tool_name") else HeroDraft.title(now.tool)],
		["Origin feat", "Implemented in combat" if now.feat_wired else "Stored — effect not implemented", now.feat_name if now.get("feat_name") else HeroDraft.title(now.feat)],
		["Starting gear", "Inventory or gold", "%s, or %d gp. Chosen on the Equipment step." % [", ".join(_gear(now)), now.equipment_b_gp]]]:
		var line := Ui.row(18)
		var left := Ui.column(-3)
		left.custom_minimum_size.x = 270
		left.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		left.add_child(Ui.label(r[0], 18, Ui.TEXT, Ui.strong()))
		left.add_child(Ui.label(r[1], 15, Color("#9C8F76")))
		line.add_child(left)
		line.add_child(Ui.words(r[2], WIDE - 340, 18))
		box.add_child(line)
	v.add_child(menus._inset(box))
	_one(v, "Ability increases", "increases", [["plus2_plus1", "+2 and +1"], ["plus1_all", "+1 to all three"]], a.mode, d.choose_increases)
	if a.mode == "plus2_plus1": for k: String in ["plus2", "plus1"]: _one(v, "+2" if k == "plus2" else "+1", k, _titled(now.abilities), a.get(k), func(id: String) -> void: d.choose_increase(k, id))
	else: _note(v, "+1 to %s." % abilities)

static func _gear(b: Dictionary) -> Array: return b.equipment_a_names if HeroDraft.list(b, "equipment_a_names") else b.equipment_a.map(HeroDraft.title)

## Character Creation: Generate Your Scores (Point Cost), rules/SRD_CC_v5.2.pdf
func _scores(v: Container) -> void:
	var line := Ui.row(24)
	var left := Ui.label("%d / %d points remaining" % [d.left(), d.options.point_buy_points], 24, Ui.ACCENT, Ui.display())
	left.accessibility_live = AccessibilityServer.LIVE_POLITE
	line.add_child(left)
	line.add_child(Ui.button("Reset to class suggestion", "ResetScores", func() -> void:
		d.reset_scores()
		_changed(), "small"))
	v.add_child(line)
	_note(v, "Use + and − to allocate your points. Base scores range from 8 to 15; higher scores cost more. Your %s bonuses are included in the final score." % d.background().name)
	var grid := GridContainer.new()
	grid.columns = 5
	grid.add_theme_constant_override("h_separation", 26)
	grid.add_theme_constant_override("v_separation", 10)
	const COLUMNS := [240, 190, 110, 110, 110]
	var cell := func(text: String, i: int, size_ := 20, colour := Ui.TEXT, font: Font = null) -> Label:
		var l := Ui.label(text, size_, colour, font)
		l.custom_minimum_size.x = COLUMNS[i]
		if i: l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		return l
	for i in 5: grid.add_child(cell.call(["Ability", "Base", "Bonus", "Final", "Modifier"][i], i, 16, Ui.SOFT))
	for a: String in d.options.abilities:
		var score := int(d.scores()[a])
		var end := d.final_score(a)
		grid.add_child(cell.call(HeroDraft.words(a), 0, 20, Ui.TEXT, Ui.strong()))
		var base := Ui.row(10)
		base.alignment = BoxContainer.ALIGNMENT_CENTER
		for by: int in [-1, 1]:
			if by > 0:
				var n := Ui.label(str(score), 22, Ui.TEXT, Ui.strong())
				n.accessibility_name = "%s base score %d" % [a, score]
				n.custom_minimum_size.x = 34
				n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
				base.add_child(n)
			var b := Ui.button("+" if by > 0 else "−", ("More_" if by > 0 else "Less_") + a, func() -> void:
				d.change_score(a, by)
				_changed(), "small", ("Increase " if by > 0 else "Decrease ") + a)
			b.disabled = not d.may_change(a, by)
			b.custom_minimum_size = Vector2(44, 40)
			b.add_theme_font_size_override("font_size", 22)
			b.set_meta("group", "scores")
			base.add_child(b)
		grid.add_child(base)
		grid.add_child(cell.call("+%d" % (end - score) if end > score else "—", 2, 20, AMBER))
		var last: Label = cell.call(str(end), 3, 22, Ui.TEXT, Ui.strong())
		last.accessibility_name = "%s final score %d" % [a, end]
		grid.add_child(last)
		grid.add_child(cell.call(HeroSheet.signed(HeroSheet.modifier(end)), 4))
	v.add_child(grid)
	_note(v, "Spend all %d points to continue. Changing class keeps your allocation; Reset applies the current class suggestion." % d.options.point_buy_points)

func _look(v: Container) -> void: page.draw(v)

func _skills(v: Container) -> void:
	var k := d.klass()
	var given: Array = d.background().skills
	var now := d.picks("class_skills")
	var most := HeroDraft.count(k, "skill_count")
	_note(v, "Background gives %s. Choose %d from the class list (%d/%d). Leave empty to use a default set, shown on Confirm. Hide, Search, and mill checks roll these." % [" and ".join(given.map(HeroDraft.title)), most, now.size(), most])
	if d.draft.species_id == "elf": _one(v, "Keen Senses", "keen", _titled(d.options.keen_senses_skills if HeroDraft.list(d.options, "keen_senses_skills") else ["insight", "perception", "survival"]), d.draft.get("keen_senses_skill", "perception"), func(id: String) -> void: d.patch({keen_senses_skill = id, expertise_skills = []}))
	_title(v, "Class skills — %d/%d" % [now.size(), most])
	_many(v, "skill", k.skill_list.map(func(s: String) -> Array: return [s, HeroDraft.title(s), s in now or s in given, s in given or not s in now and now.size() >= most]), d.turn_skill)
	if d.draft.class_id == "rogue":
		var more: Variant = d.draft.get("rogue_language")
		_one(v, "Thieves’ Cant — additional language", "rogue_language", [["", "Choose later"]] + _titled(HeroDraft.list(d.options, "rogue_languages").filter(func(l: String) -> bool: return l != "thieves_cant" and not l in d.draft.languages)), more if more else "", func(id: String) -> void: d.patch({rogue_language = id}))
		_note(v, "Thieves’ Cant is automatic. Choose another language, or choose later.")
	var experts := HeroDraft.count(k, "expertise_count")
	if experts:
		var chosen := d.picks("expertise_skills")
		_title(v, "Expertise — %d/%d" % [chosen.size(), experts])
		_note(v, "Expertise: choose %d skills you are proficient in. Stealth and Sleight of Hand are the recommended pair." % experts)
		_many(v, "expertise", d.known_skills().map(func(s: String) -> Array: return [s, HeroDraft.title(s), s in chosen, not s in chosen and chosen.size() >= experts]), func(id: String) -> void: d.patch({expertise_skills = HeroDraft.turned(d.picks("expertise_skills"), id)}))

func _equipment(v: Container) -> void:
	var k := d.klass()
	var b := d.background()
	var pack := HeroDraft.by_id(k.equipment_details, d.draft.class_equipment)
	_one(v, "Class package", "class_equipment", k.equipment_packages.map(func(p: String) -> Array: return [p, "Package " + p]), d.draft.class_equipment, func(id: String) -> void: d.patch({class_equipment = id}))
	_note(v, ", ".join(pack.items) if pack else "Package details unavailable; retry loading options.", Color("#E2D6BC"))
	_note(v, "Class starting gold: %s gp. Final equipment and AC appear on Confirm." % (str(int(pack.gold_gp)) if pack else "—"))
	_one(v, "Background package", "background_equipment", [["A", "A — starting gear"], ["B", "B — %d gp" % b.equipment_b_gp]], d.draft.background_equipment, func(id: String) -> void: d.patch({background_equipment = id}))
	_note(v, "%d gp added to starting gold." % b.equipment_b_gp if d.draft.background_equipment == "B" else "Added to inventory: %s." % ", ".join(_gear(b)))

func _spells(v: Container) -> void:
	if spell_error:
		_note(v, spell_error, Menus.RED)
		v.add_child(_left(Ui.button("Retry spell choices", "RetrySpells", func() -> void:
			_ask_spells()
			menus.draw())))
		return
	var w := d.view()
	if w.is_empty():
		_note(v, "Loading spell choices…")
		return
	var always := HeroDraft.list(w, "always_prepared")
	if always: _note(v, "Always prepared in addition to your choices: %s." % ", ".join(always.map(func(x: String) -> String: return x.replace("_", " "))))
	for o: Dictionary in HeroDraft.list(w, "always_prepared_options"): if o.get("limitation"): _note(v, "%s: %s" % [o.label, o.limitation], AMBER)
	var lists := d.spell_lists()
	_note(v, w.rules if lists else "This class does not select spells.", Color("#D9CDB1"))
	var gift := d.gift()
	var got: Dictionary = d.gift_now() if gift else {}
	var tabs: Array = lists.map(func(l: Array) -> Array: return [l[0], "%s %d/%d" % [l[1], d.picks(l[0]).size(), l[2]]])
	if gift: tabs.append(["gift", "%s %d/3" % [gift.label, got.cantrips.size() + int(got.level_1_spell != "")]])
	if tabs.is_empty(): return
	if not tabs.any(func(t: Array) -> bool: return t[0] == _list): _list = tabs[0][0]
	var line := Ui.row(8, true)
	line.accessibility_name = "Spell lists"
	for t: Array in tabs:
		var b := Ui.choice(t[1], "List_" + t[0], t[0] == _list, func() -> void:
			_list = t[0]
			menus.draw())
		b.custom_minimum_size.y = 44
		b.add_theme_font_size_override("font_size", 19)
		b.set_meta("group", "lists")
		line.add_child(b)
	v.add_child(line)
	if _list == "gift":
		_gift(v, gift, got)
		return
	_note(v, "Uncheck a selected spell to replace it. Review each list before continuing.")
	var best: Array = HeroDraft.list(w.recommended, "cantrips") + HeroDraft.list(w.recommended, "prepared")
	if w.options.any(func(o: Dictionary) -> bool: return o.get("limitation") and o.id in best): _note(v, "This class has fewer fully supported spells than required choices. Recommendations include unfinished spells after the supported ones; their limitations are listed below.", AMBER)
	v.add_child(_left(Ui.button("Use recommended choices", "UseRecommended", func() -> void:
		d.use_recommended()
		_changed(), "small")))
	var mine: Array = lists.filter(func(l: Array) -> bool: return l[0] == _list)[0]
	var most: int = mine[2]
	var now := d.picks(_list)
	var elsewhere := d.gift_spells()
	var may: bool = _list in w.editable_fields
	var field := _list
	_cards(v, field, mine[1], d.spell_pool(field).map(func(o: Dictionary) -> Dictionary:
		var on: bool = o.id in now
		var there: bool = o.id in elsewhere
		var outside: bool = field == "prepared" and HeroDraft.count(w, "spellbook_count") > 0 and not o.id in d.picks("spellbook")
		return {spell = o, on = on, off = not may or outside or there and not on or not on and now.size() >= most,
			more = ["Already chosen via Magic Initiate." if there and not on else "", "Conflicts with Magic Initiate — uncheck to replace." if there and on else "", "Add to your spellbook first." if outside else ""]}), func(id: String) -> void: d.turn_spell(field, id))

## Spells side by side: what they do, what does not work yet, why one cannot be taken.
func _cards(v: Container, group: String, title: String, all: Array, turn: Callable, ring := false) -> void:
	var grid := GridContainer.new()
	grid.columns = 2
	for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 8)
	for c: Dictionary in all:
		var o: Dictionary = c.spell
		var e := Entry.new("Tick_%s_%s" % [group, o.id], (WIDE - 8) / 2, func() -> void: if not (ring and c.on):
			turn.call(o.id)
			_changed(), c.on, c.off)
		e.with_box(ring).head(o.label + ("  ·  Spell level %d" % o.level if o.level > 0 else ""), 19).say(o.description, 17)
		if o.get("limitation"): e.say("Currently unavailable in combat: " + o.limitation, 16, AMBER)
		for m: String in c.more: e.say(m, 16, AMBER)
		e.accessibility_name = "%s: %s" % [title, o.label]
		e.set_meta("group", group)
		e.set_meta("pick", o.id)
		grid.add_child(e)
	v.add_child(grid)

## The spells that come with some backgrounds.
func _gift(v: Container, g: Dictionary, now: Dictionary) -> void:
	var taken := d.class_spells()
	_note(v, "Choose your spellcasting ability, two cantrips, and one always-prepared level-1 spell (1 free cast per Long Rest, plus any owned spell slots). Cannot duplicate class spells.", Color("#D9CDB1"))
	v.add_child(_left(Ui.button("Use recommended Magic Initiate", "UseRecommendedGift", func() -> void:
		d.patch({magic_initiate = d.usual_gift()})
		_changed(), "small")))
	var free := func(k: String) -> int: return g[k].filter(func(o: Dictionary) -> bool: return not o.id in taken).size()
	if free.call("cantrips") < 2 or free.call("level_1_spells") < 1: _note(v, "Not enough distinct wired %s spells remain alongside this class build. Choose another background or class option." % HeroDraft.title(g.spell_list), Menus.RED)
	_one(v, "Spellcasting ability", "gift_ability", _titled(g.abilities), now.ability, func(id: String) -> void: d.change_gift({ability = id}), g.label + " spellcasting ability")
	var card := func(o: Dictionary, on: bool, full: bool) -> Dictionary: return {spell = o, on = on, off = o.id in taken or full and not on, more = ["Already chosen in class spells."] if o.id in taken else []}
	_title(v, "%s cantrips — %d/2" % [g.label, now.cantrips.size()])
	_cards(v, "gift_cantrips", g.label + " cantrip", g.cantrips.map(func(o: Dictionary) -> Dictionary: return card.call(o, o.id in now.cantrips, now.cantrips.size() >= 2)), func(id: String) -> void: d.change_gift({cantrips = HeroDraft.turned(now.cantrips, id)}))
	_title(v, "%s level-1 spell — %d/1" % [g.label, int(now.level_1_spell != "")])
	_cards(v, "gift_level_1", g.label + " level-1 spell", g.level_1_spells.map(func(o: Dictionary) -> Dictionary: return card.call(o, o.id == now.level_1_spell, false)), func(id: String) -> void: d.change_gift({level_1_spell = id}), true)

## The hero on the left and the portraits on the right roll each for themselves: there may be many portraits.
func _confirm(v: Container) -> void:
	const PICTURES := 562.0
	const TEXT := WIDE - PICTURES - 48
	var two := Ui.row(20)
	two.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(two)
	var part := func(name_: String, wide: float) -> VBoxContainer:
		var s := ScrollContainer.new()
		s.name = name_
		s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		s.size_flags_vertical = Control.SIZE_EXPAND_FILL
		s.custom_minimum_size.x = wide + 16
		var inner := MarginContainer.new()
		for k: String in ["left", "top", "bottom"]: inner.add_theme_constant_override("margin_" + k, 4)
		var c := Ui.column(10)
		c.custom_minimum_size.x = wide
		inner.add_child(c)
		s.add_child(inner)
		two.add_child(s)
		return c
	var left: VBoxContainer = part.call("HeroPart", TEXT)
	var shown := preview if preview else _last
	if preview_error:
		_note(left, preview_error, Menus.RED, TEXT)
		left.add_child(_left(Ui.button("Retry review", "RetryReview", func() -> void:
			_ask_preview()
			menus.draw())))
	elif shown.is_empty(): _note(left, "Reviewing character…", NOTE, TEXT)
	else: left.add_child(HeroSheet.build(shown.record, TEXT, shown.get("armor_class")))
	var right: VBoxContainer = part.call("PortraitPart", PICTURES)
	_title(right, "Portrait")
	_note(right, "The portrait does not change your equipped items or stats.", NOTE, PICTURES)
	if portrait_error:
		_note(right, portrait_error, Menus.RED, PICTURES)
		right.add_child(_left(Ui.button("Try again", "RetryPortraits", _ask_portraits, "small")))
	var grid := GridContainer.new()
	grid.columns = 4
	for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 8)
	var chosen: Variant = d.draft.get("appearance_kind")
	for r: Dictionary in [{kind = null, label = "Suggested for your species and class"}] + portraits:
		var on: bool = r.kind == chosen
		var p := Picture.new(r.label, Ui.picture("portraits", _suggested if r.kind == null else r.kind), on, func() -> void: if not on:
			d.patch({appearance_kind = r.kind})
			_changed())
		p.name = ("Portrait_%s" % (r.kind if r.kind else "suggested")).validate_node_name()
		p.set_meta("group", "portraits")
		p.set_meta("pick", r.kind)
		grid.add_child(p)
	right.add_child(grid)

## One portrait to choose, with its name below.
class Picture extends Button:
	var label: String
	var picture: Texture2D
	var on: bool
	func _init(label_: String, picture_: Texture2D, on_: bool, press: Callable) -> void:
		label = label_
		picture = picture_
		on = on_
		accessibility_name = label
		tooltip_text = label
		custom_minimum_size = Vector2(134, 214)
		toggle_mode = true
		set_pressed_no_signal(on)
		set_meta("on", on)
		pressed.connect(press)
		toggled.connect(func(_x: bool) -> void: set_pressed_no_signal(on))
		for k: String in ["normal", "hover", "pressed"]: add_theme_stylebox_override(k, Ui.box(Color("#3B2A13") if on else Color("#181410") if k == "normal" else Color("#2A2119"), Ui.ACCENT if on else Color("#4A3D2F") if k == "normal" else Color("#8D7348"), 0))
	func _draw() -> void:
		var r := Rect2(7, 7, size.x - 14, 150)
		if picture: Entry.draw_portrait(self, picture, r)
		else: draw_rect(r, Color("#120E0B"))
		var p := TextParagraph.new()
		p.width = size.x - 12
		p.max_lines_visible = 3
		p.text_overrun_behavior = TextServer.OVERRUN_TRIM_WORD_ELLIPSIS
		p.alignment = HORIZONTAL_ALIGNMENT_CENTER
		p.add_string(label, Ui.strong() if on else Ui.plain(), 15)
		p.draw(get_canvas_item(), Vector2(6, 160), Color("#F4E6C6") if on else Color("#C5B291"))
