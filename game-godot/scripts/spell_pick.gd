class_name SpellPick
## The lists of spells one chooses from, for a new hero, a new level and after a rest (SpellPicker.tsx).
## What there is, how many and what is recommended comes from the server (SpellChoiceView); what is chosen goes back to it as it is (SpellSelection).
const AMBER := Color("#E0A95C")
const NOTE := Color("#B0A287")
const LISTS := [["cantrips", "Cantrips"], ["spellbook", "Spellbook"], ["prepared", "Prepared spells"], ["savant", "Evocation Savant"], ["warrior_cantrips", "Fighting Style cantrips"]]

static func most(view: Dictionary, field: String) -> int:
	match field:
		"cantrips": return HeroDraft.count(view, "cantrip_count")
		"prepared": return HeroDraft.count(view, "prepare_count")
		"warrior_cantrips": return 2 if HeroDraft.list(view, "warrior_options") else 0
	return HeroDraft.count(view, field + "_count")

## The lists there are: [field, title, how many].
static func lists(view: Dictionary) -> Array: return LISTS.map(func(l: Array) -> Array: return [l[0], l[1], most(view, l[0])]).filter(func(l: Array) -> bool: return l[2] > 0)

## The list that is open at first.
static func first(view: Dictionary) -> String:
	if new_warrior(view): return "warrior_cantrips"
	if view.context == "level" and most(view, "spellbook"): return "spellbook"
	if view.context == "rest": return "prepared"
	return "cantrips" if most(view, "cantrips") else "spellbook" if most(view, "spellbook") else "prepared"

## Cantrips that come with a fighting style are chosen for the first time.
static func new_warrior(view: Dictionary) -> bool:
	return HeroDraft.list(view, "warrior_options").size() > 0 and HeroDraft.list(view.current if view.get("current") is Dictionary else {}, "warrior_cantrips").is_empty()

static func land_of(now: Dictionary) -> String: return HeroDraft.list(now, "land")[0] if HeroDraft.list(now, "land") else ""
static func _of_land(view: Dictionary, land: String) -> Array: return HeroDraft.list(view.land_spells, land) if view.get("land_spells") is Dictionary else []

## What can be in a list.
static func pool(view: Dictionary, now: Dictionary, field: String) -> Array:
	var always: Array = HeroDraft.list(view, "always_prepared") + _of_land(view, land_of(now)).map(func(o: Dictionary) -> String: return o.id)
	var warrior := HeroDraft.list(view, "warrior_options")
	return HeroDraft.list(view, "options").filter(func(o: Dictionary) -> bool:
		match field:
			"savant": return o.id in HeroDraft.list(view, "savant_options") and not o.id in HeroDraft.list(now, "spellbook")
			"warrior_cantrips": return o.id in warrior
			"cantrips": return o.level == 0 and not o.id in warrior
			"spellbook": return o.level > 0 and not o.id in HeroDraft.list(now, "savant")
		return o.level > 0 and not o.id in always)

## The choice with this spell taken or left; what leaves the spellbook cannot stay prepared.
static func turned(now: Dictionary, field: String, id: String) -> Dictionary:
	var next := now.duplicate()
	next[field] = HeroDraft.turned(HeroDraft.list(now, field), id)
	if field in ["spellbook", "savant"] and id in HeroDraft.list(now, field): next.prepared = HeroDraft.list(now, "prepared").filter(func(x: String) -> bool: return x != id)
	return next

## Another land: its spells are always prepared and need no place among the others.
static func to_land(view: Dictionary, now: Dictionary, land: String) -> Dictionary:
	var given := _of_land(view, land).map(func(o: Dictionary) -> String: return o.id)
	return now.merged({land = [land], prepared = HeroDraft.list(now, "prepared").filter(func(x: String) -> bool: return not x in given)}, true)

static func done(view: Dictionary, now: Dictionary) -> bool:
	return LISTS.all(func(l: Array) -> bool: return HeroDraft.list(now, l[0]).size() == most(view, l[0])) and HeroDraft.list(now, "land").size() == (1 if HeroDraft.list(view, "land_options") else 0)

# ---------------------------------------------------------------- on the screen
## All of it.  change gets the new choice, open the name of a list; elsewhere: spells that come with Magic Initiate; more: one more list as [name, title, how it is drawn].
static func draw(into: Container, view: Dictionary, now: Dictionary, list: String, wide: float, change: Callable, open: Callable, elsewhere := [], more := []) -> void:
	var note := func(text: String, colour := NOTE, size := 18) -> void: into.add_child(Ui.words(text, wide, size, colour))
	var always := HeroDraft.list(view, "always_prepared")
	if always: note.call("Always prepared in addition to your choices: %s." % ", ".join(always.map(func(x: String) -> String: return x.replace("_", " "))))
	for o: Dictionary in HeroDraft.list(view, "always_prepared_options"): if o.get("limitation"): note.call("%s: %s" % [o.label, o.limitation], AMBER)
	if HeroDraft.list(view, "land_options"): _land(into, view, now, wide, change)
	var all := lists(view)
	var spells := most(view, "cantrips") > 0 or most(view, "prepared") > 0
	note.call(view.rules if spells else "This class does not select spells.", Color("#D9CDB1"))
	var tabs := Ui.row(8, true)
	tabs.custom_minimum_size.x = wide
	tabs.accessibility_name = "Spell lists"
	for t: Array in all.map(func(l: Array) -> Array: return [l[0], "%s %d/%d" % [l[1], HeroDraft.list(now, l[0]).size(), l[2]]]) + ([more] if more else []):
		var b := Ui.choice(t[1], "List_" + t[0], t[0] == list, open.bind(t[0]))
		b.custom_minimum_size.y = 44
		b.add_theme_font_size_override("font_size", 19)
		b.set_meta("group", "lists")
		tabs.add_child(b)
	if tabs.get_child_count() == 0: return
	into.add_child(tabs)
	if more and list == more[0]:
		more[2].call()
		return
	if spells:
		note.call("Uncheck a selected spell to replace it. Review each list before continuing.")
		var best: Array = HeroDraft.list(view.recommended, "cantrips") + HeroDraft.list(view.recommended, "prepared")
		if view.context == "creation" and view.options.any(func(o: Dictionary) -> bool: return o.get("limitation") and o.id in best): note.call("This class has fewer fully supported spells than required choices. Recommendations include unfinished spells after the supported ones; their limitations are listed below.", AMBER)
		var b := Ui.button("Use recommended choices", "UseRecommended", func() -> void: change.call((view.recommended as Dictionary).duplicate(true)), "small")
		b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		into.add_child(b)
	for l: Array in all: if l[0] == list:
		var mine := HeroDraft.list(now, list)
		var book := HeroDraft.list(now, "spellbook") + HeroDraft.list(now, "savant")
		var may: bool = list in view.editable_fields
		cards(into, list, l[1], pool(view, now, list).map(func(o: Dictionary) -> Dictionary:
			var on: bool = o.id in mine
			var there: bool = o.id in elsewhere
			var outside: bool = list == "prepared" and most(view, "spellbook") > 0 and not o.id in book
			return {spell = o, on = on, off = not may or outside or there and not on or not on and mine.size() >= l[2],
				more = ["Already chosen via Magic Initiate." if there and not on else "", "Conflicts with Magic Initiate — uncheck to replace." if there and on else "", "Add to your spellbook first." if outside else ""]}), wide, func(id: String) -> void: change.call(turned(now, list, id)))

## Circle of the Land, and what the land gives.
static func _land(into: Container, view: Dictionary, now: Dictionary, wide: float, change: Callable) -> void:
	var here := land_of(now)
	into.add_child(Ui.label("Circle of the Land" + ("" if here else " — Choose land"), 20, Ui.ACCENT, Ui.strong()))
	var line := Ui.row(8, true)
	line.custom_minimum_size.x = wide
	line.accessibility_name = "Circle of the Land"
	for land: String in view.land_options:
		var b := Ui.choice(HeroDraft.words(land), "Land_" + land, land == here, func() -> void: if land != here: change.call(to_land(view, now, land)))
		b.disabled = not "land" in view.editable_fields
		b.custom_minimum_size = Vector2(110, 40)
		b.set_meta("group", "land")
		b.set_meta("pick", land)
		line.add_child(b)
	into.add_child(line)
	for o: Dictionary in _of_land(view, here): into.add_child(Ui.words("•  " + o.label + (" — " + o.limitation if o.get("limitation") else ""), wide, 17, AMBER if o.get("limitation") else Color("#D9CDB1")))

## Spells side by side: what they do, what does not work yet, why one cannot be taken.  all: [{spell, on, off, more}]; turn gets the id.
static func cards(into: Container, group: String, title: String, all: Array, wide: float, turn: Callable, ring := false) -> void:
	var grid := GridContainer.new()
	grid.columns = 2
	for k: String in ["h_separation", "v_separation"]: grid.add_theme_constant_override(k, 8)
	for c: Dictionary in all:
		var o: Dictionary = c.spell
		var e := Entry.new("Tick_%s_%s" % [group, o.id], (wide - 8) / 2, func() -> void: if not (ring and c.on): turn.call(o.id), c.on, c.off)
		e.with_box(ring).head(o.label + ("  ·  Spell level %d" % o.level if o.level > 0 else ""), 19).say(o.description, 17)
		if o.get("limitation"): e.say("Currently unavailable in combat: " + o.limitation, 16, AMBER)
		for m: String in c.more: e.say(m, 16, AMBER)
		e.accessibility_name = "%s: %s" % [title, o.label]
		e.set_meta("group", group)
		e.set_meta("pick", o.id)
		grid.add_child(e)
	into.add_child(grid)
