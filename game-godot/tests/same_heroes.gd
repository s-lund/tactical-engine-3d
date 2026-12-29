extends Node
## Second half of tests/same_heroes.mjs: makes the same heroes with the real controls of the Godot version and compares every step with the browser version.
const NAMES := {"cantrips": "cantrips", "spellbook": "spellbook", "prepared": "prepared spells", "gift_cantrips": " cantrip", "gift_level_1": " level-1 spell", "portraits": "portrait"}      ## what a list is called there; the two of a background follow its name
## What only the browser says, and why.
const ONLY_THERE := {
	"creator": ["Indexed art", "Request custom art", "Appearance", "Character appearance", ", idle South preview", "Idle South preview.", " portrait",      # one chooses a portrait here, and custom art is left out
		"Spell lists"],      # there also where there is no list
	"party": ["✓ "],      # here a box that is ticked
	"parties": ["Choose an adventure", "The Lanis survey", "Carry XP, coins, gear and remaining resources.", "The previous adventure stays saved."],      # adventures are buttons here, not a list to unfold; Blackmarsh comes with step 7
}
## What only Godot says: the way through the steps, why Next is locked, how many are chosen, what a screen reader needs, how to leave the game, and what cannot be started yet (step 7).
const ONLY_HERE := ["^(Name|Species|Appearance|Class|Background|Scores|Skills|Equipment|Spells|Confirm|›|Esc)$", "^Step \\d+ of \\d+$", "^\\w+ (base|final) score \\d+$", "^(Class skills|Expertise) — \\d/\\d$",
	"^Choose \\d (class|expertise) skills, or clear them all( for the default set)?\\.$", "^Spend all \\d+ points to continue\\.$", "^Fill every spell list to continue\\.$", "^The portrait does not change your equipped items or stats\\.$", "^Portrait$", "^Magic Initiate \\(\\w+\\) \\d/3$", "^(Quit|Try again|The current fight will not be kept\\.|(This adventure|The Blackmarsh campaign) cannot be played in this version yet\\.)$", "^(Review|Rename)( party)?( (Aud|Berin Olt|Cala|The Wayfarers))?$", "^Finish Magic Initiate \\(\\w+\\) to continue\\.$",
	# Road to the Castle (DESIGN.md §7): Godot gets the road screen first; browser road screen comes later.
	"^The Road to Castle Blackmarsh$", "^Begin in Southland along the river Ash:.*$", "^The road north$"]
var link := Link.new()
var menus: Menus
var sums := {looks = 0, choices = 0, lists = 0, texts = 0, "texts of the browser" = 0, heroes = 0, screens = 0}
var bad := 0
var slowest := 0.0
var _said := {}
var _faults := {}
var _sent: Variant

func _ready() -> void:
	HeroShape.folder = "user://figures_of_tests"
	get_window().size = Vector2i(1920, 1080)
	var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[-1]))
	add_child(link)
	link.url = all.url
	menus = Menus.new(link)
	add_child(menus)
	if Menus.NOTICE != all.notice: _fault("the credits are not the text of NOTICE")
	if Menus.BLACKMARSH not in all.notices: _fault("the credit for Blackmarsh is not the text of NOTICE")
	menus.server_ready()
	var mine := int(OS.get_cmdline_user_args()[0])      # several of us side by side
	for i in all.cases.size(): if i % int(OS.get_cmdline_user_args()[1]) == mine: await _hero(all.cases[i])
	if mine == 0: await _menus(all)
	for t: String in _faults: print("FAULT ", t, "" if _faults[t] < 2 else "   (%d times)" % _faults[t])
	sums.slowest_page_ms = snappedf(slowest, .1)
	print("SUM ", JSON.stringify(sums))
	get_tree().quit(1 if bad else 0)

func _fault(text: String) -> void:
	bad += 1
	_faults[text] = _faults.get(text, 0) + 1

func _quiet() -> void:      # until every answer is there
	var still := 0
	while still < 2:
		await get_tree().process_frame
		still = 0 if link.get_children().any(func(n: Node) -> bool: return n is HTTPRequest and not n.is_queued_for_deletion()) else still + 1

# ---------------------------------------------------------------- what is on the screen
func _controls() -> Dictionary:      # list -> [[name, chosen, cannot be chosen, control]]
	var r := {}
	for b: Node in menus.root.find_children("*", "BaseButton", true, false):
		var g: String = b.get_meta("group", "")
		if g in ["", "lists"]: continue
		var on: bool = b.on if b is Entry or b is Creator.Picture else b.get_meta("on", false)
		var name_: String = b.says[0] if b is Entry else b.accessibility_name
		if g in ["mastery", "missile", "skill", "expertise", "scores", "background"]: pass
		elif NAMES.has(g): g = (menus.creator.d.gift().label.to_lower() if NAMES[g].begins_with(" ") else "") + NAMES[g]
		else: g = "spellcasting ability" if g == "gift_ability" else b.get_parent().accessibility_name.to_lower()
		if not r.has(g): r[g] = []
		r[g].append([name_.get_slice("  ·  Spell level", 0), on, b.disabled, b])
	return r

static func plain(t: String) -> String: return " ".join(t.replace("\n", " ").split(" ", false))
func _read(from: Node) -> void:
	for c: Control in from.find_children("*", "Control", true, false):
		if not c.is_visible_in_tree(): continue
		if c is Entry: for t: String in c.says + [c.accessibility_name]: _said[plain(t)] = true
		elif c is LineEdit: for t: String in [c.accessibility_name, c.placeholder_text]: _said[plain(t)] = true
		else: for t: String in [c.get("text") if c.get("text") is String else "", c.accessibility_name, c.accessibility_description, c.tooltip_text]: _said[plain(t)] = true
	_said.erase("")

func _tabs() -> Array: return menus.root.find_children("List_*", "Button", true, false)
func _press(b: BaseButton) -> void:
	if b == null or b.disabled: _fault("%s cannot be pressed" % [b])
	else: b.pressed.emit()
	await _quiet()

func _look(want: Dictionary, at: String) -> void:
	sums.looks += 1
	var began := Time.get_ticks_usec()
	menus.draw()
	slowest = maxf(slowest, (Time.get_ticks_usec() - began) / 1000.0)
	_said = {}
	_read(menus.root)
	var lists := _controls()
	var names := _tabs().map(func(b: Button) -> String: return b.text)
	if names.size() > 1: for i in names.size():
		_tabs()[i].pressed.emit()
		lists.merge(_controls(), true)
		_read(menus.root)
	var step: String = HeroDraft.STEPS[menus.creator.d.step][1]
	if step != want.step: _fault("%s: step %s, there %s" % [at, step, want.step])
	var next := menus.root.find_child("CreateDone" if step == "Confirm" else "Next", true, false) as Button
	if (next != null and not next.disabled) != want.next: _fault("%s: Next is %s" % [at, "locked only here" if want.next else "locked only there"])
	if step == "Spells":
		var there: Array = want.tabs
		if names.filter(func(t: String) -> bool: return not t.begins_with("Magic Initiate")) != there: _fault("%s: lists %s, there %s" % [at, names, there])
	for k: String in want.lists:
		sums.lists += 1
		var here: Array = lists.get(k, [])
		if k == "portrait":
			var extra := here.filter(func(c: Array) -> bool: return c[3].get_meta("standalone", false))
			if extra.any(func(c: Array) -> bool: return c[1] or c[2]): _fault("%s: standalone portraits should stay selectable and unselected" % at)
			here = here.filter(func(c: Array) -> bool: return not c[3].get_meta("standalone", false))
		var a := _names(here)
		var b := _names(want.lists[k])
		if a != b: _fault("%s: %s, here %d: %s, there %d: %s" % [at, k, a.size(), _apart(a, b), b.size(), _apart(b, a)])
	for k: String in lists: if not want.lists.has(k): _fault("%s: only here: %s" % [at, k])
	_texts(want.said, "creator", at)

func _names(l: Array) -> Array: return l.map(func(c: Array) -> String: return "%s%s%s" % [plain(c[0]).to_lower(), " [chosen]" if c[1] else "", " [cannot be]" if c[2] else ""])
static func _apart(a: Array, b: Array) -> String: return ", ".join(a.filter(func(x: String) -> bool: return not x in b).slice(0, 12))

## Every text of one side has to be there on the other, as a whole or as part of a longer one.
func _texts(there: Array, what: String, at: String) -> void:
	var here := " | ".join(_said.keys()).to_lower()
	for t: String in there:
		sums["texts of the browser"] += 1
		if plain(t).to_lower() in here or _parts(t).all(func(p: String) -> bool: return p.to_lower() in here): continue
		if ONLY_THERE.get(what, []).any(func(x: String) -> bool: return x in t): continue
		_fault("text only in the browser (%s): %s" % [at.get_slice(",", 1).strip_edges(), t])
	var standalone_labels := {}
	for p: Dictionary in menus.creator.portraits:
		if p.get("kind") == null and p.get("label"): standalone_labels[plain(p.label).to_lower()] = true
	var others := plain(" ".join(there)).to_lower()
	for t: String in _said:
		sums.texts += 1
		if t.to_lower() in others or _parts(t).all(func(p: String) -> bool: return p.to_lower() in others): continue
		if standalone_labels.has(t.to_lower()): continue
		if ONLY_HERE.any(func(x: String) -> bool: return RegEx.create_from_string(x).search(t) != null): continue
		_fault("text only in Godot (%s): %s" % [at.get_slice(",", 1).strip_edges(), t])
static func _parts(t: String) -> Array: return Array(plain(t).replace("  ·  ", " · ").replace(" — ", " · ").split(" · ")).map(func(p: String) -> String: return p.strip_edges())

# ---------------------------------------------------------------- the heroes
func _hero(c: Dictionary) -> void:
	menus.create_return = "menu"
	menus.go("create")
	await _quiet()
	var before := menus.heroes.size()
	for s: Dictionary in c.steps:
		var what: Array = s.do
		var at := "%s, %s, %s" % [c.wish.class, s.want.step, what]
		match what[0]:
			"name":
				var f := menus.root.find_child("HeroName", true, false) as LineEdit
				f.text = what[1]
				f.text_changed.emit(what[1])
			"press":
				await _press(menus.root.find_child({"Next": "Next", "Previous": "Previous", "Reset to class suggestion": "ResetScores", "Use recommended choices": "UseRecommended", "Use recommended Magic Initiate": "UseRecommendedGift"}[what[1]], true, false))
				if menus.creator._step() == "look": await _press(menus.root.find_child(what[1], true, false))      # body and face: only here
			"pick":
				sums.choices += 1
				var b := _find(what[1], what[2])
				if b == null: for t: Button in _tabs():
					menus.root.find_child(t.name, true, false).pressed.emit()
					b = _find(what[1], what[2])
					if b: break
				if b == null: _fault("%s: not here" % at)
				else: await _press(b)
		await _look(s.want, at)
	_sent = Link.whole(JSON.parse_string(JSON.stringify(menus.creator.d.hero())))
	await _press(menus.root.find_child("CreateDone", true, false))
	for i in 200:
		if menus.heroes.size() > before: break
		await get_tree().process_frame
	if menus.screen != "menu" or menus.heroes.size() == before:
		_fault("%s: not stored: %s" % [c.wish.class, menus.error])
		menus.creator.d = menus.creator._anew()
		return
	var own: bool = _sent.species_id in HeroLook.SPECIES
	if own != HeroLook.good(menus.heroes[-1].get("look")): _fault("%s: a look of its own is %s" % [c.wish.class, "missing" if own else "there"])
	_sent.erase("look")      # the browser version knows none
	_same("%s, sent" % c.wish.class, _sent, Link.whole(c.sent))
	var made: Dictionary = Link.whole(menus.heroes[-1])
	var there: Dictionary = Link.whole(c.stored)
	for r: Dictionary in [made, there]: for k: String in ["id", "look"]: r.erase(k)
	_same("%s, stored" % c.wish.class, made, there)
	sums.heroes += 1

func _find(list: String, name_: String) -> BaseButton:
	for c: Array in _controls().get(list, []): if plain(c[0]).to_lower() == plain(name_).to_lower(): return c[3]
	return null

func _same(what: String, a: Variant, b: Variant) -> void:
	if a is Dictionary and b is Dictionary:
		for k: String in a: _same(what + " " + k, a[k], b.get(k, "nothing"))
		for k: String in b: if not a.has(k): _same(what + " " + k, "nothing", b[k])
	elif JSON.stringify(a, "", true) != JSON.stringify(b, "", true): _fault("%s: %s, there %s" % [what, JSON.stringify(a), JSON.stringify(b)])

# ---------------------------------------------------------------- the menus
func _menus(all: Dictionary) -> void:
	await _quiet()
	for k: String in all.lists: menus.set(k, all.lists[k])
	menus.loaded = true
	for name_: String in all.screens:
		sums.screens += 1
		var want: Dictionary = all.screens[name_]
		link.state = {scenario_id = "sandbox"} if name_ == "menu, a fight waits" else {}
		menus.fail("Failed to load menu" if name_ == "menu, a fight waits" else "", menus.refresh)
		menus.saves = [] if name_ in ["menu", "load, none"] else all.lists.saves
		menus.expeditions = []
		menus.parties = [] if name_ == "parties, none" else all.lists.parties
		menus.scenario = "sandbox" if name_ == "party" else null
		menus.party_ids = all.lists.heroes.slice(0, 2).map(func(h: Dictionary) -> String: return h.id) if name_ == "party" else []
		menus.screen = name_.get_slice(",", 0)
		_said = {}
		menus._open = {}
		menus.draw()
		_read(menus.root)
		var buttons := {}
		for b: Button in menus.root.find_children("*", "Button", true, false): buttons[(b.says[0] if b is Entry else b.accessibility_name).to_lower()] = b.disabled
		for h: Dictionary in all.lists.heroes: for id: String in [h.id, "p " + h.id]: menus._open[id] = true
		menus._open["name p"] = true
		menus.draw()
		_read(menus.root)
		_texts(want.said, name_, "," + name_)
		for b: Array in want.buttons: if buttons.has(b[0].to_lower()) and buttons[b[0].to_lower()] != b[1]: _fault("%s: button %s is %s" % [name_, b[0], "locked only there" if b[1] else "locked only here"])
