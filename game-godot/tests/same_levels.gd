extends Node
## Second half of tests/same_levels.mjs: another party of the same heroes rises with the real controls of the Godot version, choice by choice, and everything is compared with the browser version.
## What only Godot says: the box is named by its group for a screen reader; the way out by key.
const ONLY_HERE := ["^Esc$", "^Spell lists$", "^Level-up steps$"]
const NAMES := {"Decide later": "CloseLevelContent", "Close": "CloseLevelContent", "Continue to choices": "LevelGo", "Apply choices": "LevelConfirm", "Applying…": "LevelConfirm", "Confirm choices": "PrepareConfirm", "Cancel": "ClosePrepareContent",
	"1 · Review gains": "Level_step_gains", "2 · Make choices": "Level_step_choices", "Use recommended choices": "UseRecommended", "Dismiss level-up notification": "CloseRisen"}
var link := Link.new()
var battle := Battle.new()
var game: Node = load("res://scripts/game.gd").new()      ## only its way of sending
var hud: Hud
var sums := {looks = 0, choices = 0, sent = 0, answers = 0, texts = 0, "texts of the browser" = 0}
var slowest := 0.0
var _faults := {}
var _said := {}
var _sent := {}
var _open := false      ## the answer of the server has to wait

func _ready() -> void:
	get_window().size = Vector2i(1920, 1080)
	var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[-1]))
	var c: Dictionary = all["case"]
	add_child(link)
	add_child(battle)
	hud = battle.hud
	battle.sounds.muted = true
	link.url = all.url
	game.link = link
	game.battle = battle
	link.changed.connect(battle.show_state)
	link.fresh.connect(battle.forget)
	link.refused.connect(hud.say)
	battle.wish.connect(func(a: Dictionary, pb: Dictionary) -> void:
		_sent = a
		game.send(a, pb))
	var why := await link.enter("/parties/%s/adventures" % c.party, {scenario_id = "hollowbeck", revision = c.revision}, "does not start")
	if why: _fault("the adventure does not start: " + why)
	for s: Dictionary in c.steps: await _step(s)
	for t: String in _faults: print("FAULT ", t, "" if _faults[t] < 2 else "   (%d times)" % _faults[t])
	sums["slowest page ms"] = snappedf(slowest, .1)
	print("SUM ", JSON.stringify(sums))
	game.free()
	get_tree().quit(1 if _faults else 0)

func _fault(text: String) -> void: _faults[text] = _faults.get(text, 0) + 1

func _sheet() -> Sheet: return hud.level if hud.level.visible else hud.prepare if hud.prepare.visible else null
func _button(name_: String) -> Button: return hud.root.find_child(NAMES.get(name_, "LevelConfirm" if name_.begins_with("Confirm level") else "ChooseSpells" if name_.begins_with("Choose spells") else name_), true, false)
func _press(b: BaseButton, what: String) -> void:
	if b == null or b.disabled or not b.is_visible_in_tree(): _fault("%s cannot be pressed" % what)
	else: b.pressed.emit()
	await get_tree().process_frame

func _step(s: Dictionary) -> void:
	var what: Array = s.do
	var at := "%s, %s" % [s.want.sheet if s.want.sheet else "no sheet", " ".join(what)]
	match what[0]:
		"open": await _press(hud.root.find_child("Level_" + what[1], true, false), at)
		"press": await _press(_button(what[1]), at)
		"pick":
			sums.choices += 1
			var b := _find(what[1], what[2])
			if b == null: for t: String in _tabs().map(func(x: Button) -> StringName: return x.name):
				(hud.root.find_child(t, true, false) as Button).pressed.emit()
				b = _find(what[1], what[2])
				if b: break
			await _press(b, at)
		"world":
			link.act({type = "world", action_id = what[1]})
			await _answer()
		"send":
			sums.sent += 1
			_sent = {}
			await _press(_button(what[1]), at)
			_same(at + ", sent", _sent, s.sent)
			if game._sent > 0: _look(s.wait, at + ", waiting")      # the server has not answered yet
			else: _fault("%s: the answer was there too early to look" % at)
			await _answer()
			if s.get("refused") and not hud.root.find_children("Refused", "Label", true, false).any(func(l: Label) -> bool: return l.text == Metric.of(s.refused)): _fault("%s: does not say why it was refused: %s" % [at, s.refused])
	if s.get("state"):
		sums.answers += 1
		var now := link.state
		_same(at + ", then", {advancement = now.advancement, spell_choices = now.spell_choices, party = now.party, told = now.world.log_new, money = now.world.currency_display, day = now.world.clock_day, xp = now.world.party_xp}, s.state)
	await get_tree().process_frame
	_look(s.want, at)

func _answer() -> void:
	for i in 600:
		await get_tree().process_frame
		if game._sent == 0 and not link.get_children().any(func(n: Node) -> bool: return n is HTTPRequest and not n.is_queued_for_deletion()): break
	await get_tree().process_frame

func _same(what: String, a: Variant, b: Variant) -> void:
	if a is Dictionary and b is Dictionary:
		for k: String in a: _same(what + " " + k, a[k], b.get(k, "nothing"))
		for k: String in b: if not a.has(k): _same(what + " " + k, "nothing", b[k])
		return
	var x := JSON.stringify(Link.whole(a), "", true)
	var y := JSON.stringify(Link.whole(b), "", true)
	if x != y: _fault("%s: %s, there %s" % [what, x.left(300), y.left(300)])

# ---------------------------------------------------------------- what is on the screen
static func plain(t: String) -> String: return " ".join(t.replace("\n", " ").split(" ", false))
func _tabs() -> Array: return _sheet().find_children("List_*", "Button", true, false) if _sheet() else []

## [list, name, chosen, cannot be chosen, control]
func _controls() -> Array:
	var r := []
	if _sheet() == null: return r
	var titles := {land = "Circle of the Land"}
	for l: Array in SpellPick.LISTS: titles[l[0]] = l[1]
	if hud.level.visible: for g: Dictionary in hud.level.d.view.choices: titles[g.id] = g.label
	for b: BaseButton in _sheet().find_children("*", "Button", true, false):
		if not b.has_meta("pick"): continue
		var first := (b.name as String).begins_with("Decide_")
		var list: String = "choose now" if first else titles[b.get_meta("group")]
		var name_: String = titles[b.get_meta("pick")] if first else b.says[0].get_slice("  ·  Spell level", 0) if b is Entry else b.text
		r.append([plain(list).to_lower(), plain(name_).to_lower(), b.on if b is Entry else b.get_meta("on"), b.disabled, b])
	return r

func _find(list: String, name_: String) -> BaseButton:
	for c: Array in _controls(): if c[0] == list and c[1] == name_: return c[4]
	return null

func _read(from: Node) -> void:
	for c: Control in from.find_children("*", "Control", true, false):
		if not c.is_visible_in_tree(): continue
		if c is Entry: for t: String in c.says + [c.accessibility_name]: _said[plain(t)] = true
		else: for t: String in [c.get("text") if c.get("text") is String else "", c.tooltip_text] + ([c.accessibility_name] if not c is Label else []): _said[plain(t)] = true

func _look(want: Dictionary, at: String) -> void:
	sums.looks += 1
	_said = {}
	var began := Time.get_ticks_usec()
	hud.show_state(battle.state)
	slowest = maxf(slowest, (Time.get_ticks_usec() - began) / 1000.0)
	for n: Node in [_sheet(), hud.risen]: if n: _read(n)
	var lists := {}
	for c: Array in _controls(): lists[c[0] + "|" + c[1]] = c
	var names := _tabs().map(func(b: Button) -> String: return b.text)
	if names.size() > 1: for i in names.size():
		_tabs()[i].pressed.emit()
		for c: Array in _controls(): lists[c[0] + "|" + c[1]] = c
		_read(_sheet())
	_same(at + ", sheet", _sheet().panel.accessibility_name if _sheet() else null, want.sheet)
	if _sheet() and not hud.root.get_global_rect().encloses(_sheet().panel.get_global_rect()): _fault("%s: the sheet does not fit into the window: %s" % [at, _sheet().panel.get_global_rect()])
	_same(at + ", lists of spells", names, want.tabs)
	for w: Array in want.lists:
		var c: Variant = lists.get(w[0] + "|" + w[1])
		if c == null: _fault("%s: %s / %s is missing" % [at, w[0], w[1]])
		elif c[2] != w[2] or c[3] != w[3]: _fault("%s: %s / %s: chosen %s, locked %s; there %s, %s" % [at, w[0], w[1], c[2], c[3], w[2], w[3]])
		lists.erase(w[0] + "|" + w[1])
	for k: String in lists: _fault("%s: %s is only here" % [at, k])
	for w: Array in want.levels:
		var b: Array = hud.party.find_children("Level_*", "Button", true, false).filter(func(x: Button) -> bool: return x.accessibility_name == w[0])
		if b.is_empty(): _fault("%s: no button %s" % [at, w[0]])
		else: _same(at + ", button at the portrait", [b[0].text, b[0].tooltip_text, b[0].disabled], w.slice(1))
	if hud.party.find_children("Level_*", "Button", true, false).size() != want.levels.size(): _fault(at + ": another number of buttons at the portraits")
	var there := {}
	for w: Array in want.buttons: there[w[0]] = w[1]
	for k: String in NAMES.keys() + ["Confirm level 2", "Confirm level 3", "Confirm level 4", "Confirm level 5"]:
		if k in ["Use recommended choices", "Dismiss level-up notification"]: continue
		var b := _button(k)
		var here: bool = b != null and b.is_visible_in_tree() and b.text == k
		if here != there.has(k): _fault("%s: button %s is %s" % [at, k, "only here" if here else "only there"])
		elif here and b.disabled != there[k]: _fault("%s: button %s is %s" % [at, k, "locked only here" if b.disabled else "locked only there"])
	var wait := hud.story.find_child("ChooseSpells", true, false) as Button
	_same(at + ", spells that wait", wait.text if wait and wait.is_visible_in_tree() else null, want.wait)
	_texts(want.said, at)

## Every text of one side has to be there on the other, as a whole or as part of a longer one.
func _texts(said: Array, at: String) -> void:
	var here := " | ".join(_said.keys()).to_lower()
	for t: String in said:
		sums["texts of the browser"] += 1
		if t.begins_with("Choose spells — ") or t in ["Spell lists", "Level-up steps", "×", "Choose land", "Circle of the Land"] or t.ends_with(" portrait"): continue
		if not _in(t, here): _fault("text only in the browser: %s   (%s)" % [t, at.get_slice(",", 0)])
	var others := plain(" ".join(said)).to_lower()
	for t: String in _said:
		sums.texts += 1
		if t and not _in(t, others) and not ONLY_HERE.any(func(x: String) -> bool: return RegEx.create_from_string(x).search(t) != null): _fault("text only in Godot: %s   (%s)" % [t, at.get_slice(",", 0)])
static func _in(t: String, all: String) -> bool:
	return plain(t).to_lower() in all or Array(plain(t).replace(" — ", " · ").replace("• ", "").split(" · ")).all(func(p: String) -> bool: return p.strip_edges().to_lower() in all)
