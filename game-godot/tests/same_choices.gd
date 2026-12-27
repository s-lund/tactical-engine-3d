extends Node
## Second half of tests/same_choices.mjs (as a scene, so that everything of the game is there): shows the same states with the real controls (Hud and Battle) and asks them what the browser's own code was asked.
## Buttons are compared by what a screen reader calls them, whether they can be pressed, and what they send.  Local ones (lists, help, sound) send nothing in both.
var battle := Battle.new()
var sent: Array = []
var bad := 0
var sums := {}
var _from := ""
var _seen := ""      ## every text the controls have shown for this state, one after the other, without spaces
var _lacking := {}      ## what only the browser says -> where


func _ready() -> void:
	get_window().size = Vector2i(1920, 1080)
	add_child(battle)
	battle.set_process(false)
	battle.sounds.muted = true
	battle.wish.connect(func(a: Dictionary, _p: Dictionary) -> void: sent.append(a))
	await get_tree().process_frame
	var cases: Array = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[-1]))
	for c: Dictionary in cases: await _compare(c)
	for t: String in _lacking: print("FAULT texts, only in the browser: \"%s\" (%d times, %s)" % [t, _lacking[t][1], _lacking[t][0]])
	print("SUM ", JSON.stringify(sums))
	get_tree().quit(1 if bad else 0)

## The same order of keys and whole numbers on both sides.
func _text(v: Variant) -> String: return JSON.stringify(Link.whole(JSON.parse_string(JSON.stringify(v))), "", true)

func same(kind: String, what: String, want: Variant, got: Variant) -> void:
	sums[kind] = sums.get(kind, 0) + 1
	var a := _text(want)
	var b := _text(got)
	if a == b: return
	bad += 1
	sums["differ"] = sums.get("differ", 0) + 1
	if bad <= 12: print("FAULT %s, %s %s\n      browser %s\n      godot   %s" % [_from, kind, what, a.left(700), b.left(700)])

func _compare(c: Dictionary) -> void:
	_from = c.from
	var s: Dictionary = c.state
	var want: Dictionary = c.want
	battle.forget()
	battle.acting = false
	battle.outcome = ""
	battle.stay = true      # the panel at the end of a fight is only in the Godot version
	battle.height = null
	battle.focus = {}
	battle.show_state(s)
	battle.hud.story.visible = false      # the column of an adventure has a test of its own, same_story.mjs
	battle.acting = false
	_seen = ""
	_look()
	sums["states"] = sums.get("states", 0) + 1
	_tiles(s, want.answers, null)
	for i: int in want.right.size():
		var r := Clicks.right(s, i % int(s.width), i / int(s.width))
		same("right clicks", "on tile %d,%d" % [i % int(s.width), i / int(s.width)], want.right[i], {sends = [r.action] if r.get("action") else [], looks = r.get("inspect") if r.has("inspect") else "same"})
	for u: Dictionary in Clicks.list(s, "party"):
		var r := Clicks.portrait(s, u.id)
		same("portraits", u.id, want.portraits[u.id], {sends = [r.action] if r.get("action") else [], looks = r.get("inspect") if r.has("inspect") else "same"})
	for list: String in want.panels: await _panel(s, list, want.panels[list])
	for h: String in want.heights:
		battle.fly_at(float(h))
		_look()
		_buttons("height " + h, want.heights[h].buttons)
		_tiles(s, want.heights[h].answers, float(h))
		battle.fly_at(null)
	for id: String in want.targets: _target(id, want.targets[id], Preview.of(Clicks.targets(s)[id]))
	_keys(s, want)
	if s.get("armed_action_id") and s.get("selected_unit_id"):
		same("texts", "what to do", want.guide if want.guide else "", Clicks.guide(s))
		same("texts", "chance", want.chance if want.chance else "", Clicks.chance(s))
	_words(s, want)

func _tiles(s: Dictionary, want: Array, height: Variant) -> void:
	for i: int in want.size():
		var r := Clicks.tile(s, i % int(s.width), i / int(s.width), height)
		var got := {actions = [], inspect = r.get("inspect") if r.has("inspect") else "same", say = r.get("say")}
		for k: String in ["first", "action"]: if r.get(k): got.actions.append(r[k])
		same("clicks", "on tile %d,%d%s" % [i % int(s.width), i / int(s.width), "" if height == null else " at %d ft" % height], want[i], got)

func _panel(s: Dictionary, list: String, want: Array) -> void:
	var hud: Node = battle.hud
	if list in ["Actions", "Abilities", "Spells"]: hud.dock.open(list, -1)
	elif list.begins_with("shares"):
		for a: Dictionary in s.pending_decision.allocations:
			var field: LineEdit = hud.root.find_child(("Share_" + a.unit_id as String).validate_node_name(), true, false)
			field.text = str(0 if list.ends_with("none") else int(a.maximum) if list.ends_with("most") else int(a.maximum) + 1)
			field.text_changed.emit(field.text)
	elif list == "last earlier":
		var ups: Array = hud.questions.find_children("Earlier_*", "Button", true, false).filter(func(b: Button) -> bool: return not b.disabled)
		(ups[-1] as Button).pressed.emit()
	_look()
	_buttons("list " + list, want)
	if list in ["Actions", "Abilities", "Spells"]: hud.dock.open("")

## Every button on the screen that sends something or cannot be pressed.
func _buttons(where: String, want: Array) -> void:
	var hud: Node = battle.hud
	var from: Node = hud.questions if hud.questions.open() else hud.root
	var mine := {}
	var hands: Button = hud.root.find_child("Hands", true, false)
	if hands and not hud.dock._hands_open:
		hands.pressed.emit()
		_look()
	for b: Button in from.find_children("*", "Button", true, false):
		if not b.is_visible_in_tree() or hud.party.is_ancestor_of(b) or b.name in [&"Tab_Actions", &"Tab_Abilities", &"Tab_Spells", &"ClosePanel", &"Hands", &"Mute", &"Sound", &"Help", &"LogFold", &"Menu", &"TurnLeft", &"TurnRight"] or ["Level_", "Height_", "About_", "Log_", "Less_", "More_"].any(func(x: String) -> bool: return (b.name as String).begins_with(x)): continue
		var off: bool = b.disabled or b is Card and not b.usable
		sent.clear()
		battle.inspected = "before"
		if not off and not (b.name as String).begins_with("Earlier_"): b.pressed.emit()
		battle.acting = false
		mine[b.accessibility_name] = {off = off, sends = sent.duplicate(), looks = "same" if battle.inspected == "before" else null}
	battle.inspected = ""
	var theirs := {}
	for w: Dictionary in want:
		if w.has("list") and w.list != "Spell slot": continue
		if w.off or w.sends or (w.name as String).begins_with("Move ") and w.name.ends_with(" earlier"): theirs[w.name] = {off = w.off, sends = w.sends, looks = w.looks}
	for name_: String in theirs: same("buttons", "\"%s\" in %s" % [name_, where], theirs[name_], mine.get(name_, "is missing"))
	for name_: String in mine: if not theirs.has(name_): same("buttons", "\"%s\" in %s" % [name_, where], "is missing", mine[name_])

func _target(id: String, want: Dictionary, got: Dictionary) -> void:
	same("previews", id, {mode = want.mode, action = want.actionName, big = want.primaryNumber, about = want.primaryCaption, tone = want.primaryTone, roll = want.rollSummary if want.rollSummary else "", effect = want.effectLine if want.effectLine else "", range = want.rangeLabel if want.rangeLabel else "", damage = want.damageType, badges = want.badges.map(func(b: Dictionary) -> Array: return [b.label, b.tone])},
		{mode = got.mode, action = got.action, big = got.big, about = got.about, tone = got.tone, roll = got.roll, effect = got.effect, range = got.range, damage = got.damage, badges = got.badges})

func _keys(s: Dictionary, want: Dictionary) -> void:
	const CODES := {ArrowRight = KEY_RIGHT, ArrowLeft = KEY_LEFT, ArrowUp = KEY_UP, ArrowDown = KEY_DOWN, Enter = KEY_ENTER, " " = KEY_SPACE, "[" = KEY_BRACKETLEFT, "]" = KEY_BRACKETRIGHT, x = KEY_X, Tab = KEY_TAB}
	battle.focus = {}
	for k: Dictionary in want.keys:
		var e := InputEventKey.new()
		e.keycode = CODES[k.key]
		e.pressed = true
		sent.clear()
		var used: bool = battle.key(e)
		battle.acting = false
		var at := Keys.tile_of(s, battle.focus)
		var says: String = battle.hud._cue_text.text if battle.hud.cue.visible else ""
		same("keys", k.key, {used = k.used, tile = k.tile, unit = k.unit, sends = k.sends, says = k.says}, {used = used, tile = [at.x, at.y] if at.x >= 0 else null, unit = battle.focus.at.get("id") if battle.focus else null, sends = sent.duplicate(), says = says})
		if says: same("texts", "keys", want.hint, battle.hud._cue_hint.text)

static func _plain(t: String) -> String:
	for x: String in [" ", "\n", "\t", "·", "—"]: t = t.replace(x, "")
	return t.to_lower()

## Pressing every button in the browser has also opened the volumes and the help, folded the log and looked at a hero.
func _open_all(s: Dictionary, said: Array) -> void:
	var hud: Node = battle.hud
	if "Sound & Motion" in said:
		hud.corner.volumes(true)
		hud.help.open()
		_look()
		hud.help.close()
		hud.corner.volumes(false)
	if "Expand combat log" in said:
		var fold: Button = hud.root.find_child("LogFold", true, false)
		for i in 2:
			fold.pressed.emit()
			_look()
	for u: Dictionary in s.units:
		if not "Inspecting " + u.name in said: continue
		battle.inspected = u.id
		hud.corner.show_state(s)
		_look()
	battle.inspected = ""
	hud.corner.show_state(s)

## Only in the browser version: heights are buttons here, not a list with a first line.
const THERE := ["Choose a height"]
## Every text on the controls has to be somewhere in the browser version too, except those that are new here (the title is there also while the heroes are placed) or that both write on the map (numbers, death saves).
const NEW := ["Turn:", "Attacks", "Spells", "Healing", "All", "No entries yet.", "Turn"]
func _words(s: Dictionary, want: Dictionary) -> void:
	var there := _plain(want.words)
	for l: Node in battle.hud.root.find_children("*", "Label", true, false):
		if not l.is_visible_in_tree() or l.text == "" or s.get("world") and battle.hud.log_box.is_ancestor_of(l) or battle.hud.cue.is_ancestor_of(l) or battle.hud.banner.is_ancestor_of(l) or battle.hud.card.is_ancestor_of(l) or battle.hud.numbers.is_ancestor_of(l) or l == battle.hud.note or l.name == &"Title" and (s.deployment_pending or Clicks.list(s, "initiative_ties")) or l.text in NEW or l.text.length() < 2: continue
		same("texts", "\"%s\"" % l.text, true, _plain(l.text) in there)
	_open_all(s, want.said)
	for t: String in want.said:
		if t.length() < 2 or THERE.any(func(x: String) -> bool: return t.begins_with(x)) or t == "Menu" and s.get("world"): continue      # in an adventure it is in the column of the story
		sums["texts of the browser"] = sums.get("texts of the browser", 0) + 1
		if _plain(t) in _seen: continue
		bad += 1
		_lacking[t] = [_lacking[t][0] if _lacking.has(t) else _from, _lacking[t][1] + 1 if _lacking.has(t) else 1]

## Collects what stands on the controls, what a screen reader says and what appears under the mouse.
func _look() -> void:
	if battle.hud.help.visible: _read(battle.hud.help)
	_read(battle.hud.root)

func _read(from: Node) -> void:
	for c: Control in from.find_children("*", "Control", true, false):
		if not c.is_visible_in_tree(): continue
		for t: String in [c.get("text") if c.get("text") is String else "", c.get("placeholder_text") if c is LineEdit else "", c.get_meta("original_text", c.get_parsed_text()) if c is RichTextLabel else "", c.accessibility_name, c.accessibility_description, c.tooltip_text]: _seen += _plain(t)
