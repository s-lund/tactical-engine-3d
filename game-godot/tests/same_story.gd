extends Node
## Second half of tests/same_story.mjs (as a scene, so that everything of the game is there): shows the same states of an adventure with the real controls and compares them with what the browser's own components show, offer and send.
## A button of the browser version has to be there with the same words, equally locked or not, and send the same; nothing may be there that the browser version does not have.  Buttons are pressed even when they are locked, to learn what they would send.
const FOLDS := ["Light", "Spells", "Stashes"]
## Only in the browser version: lists are unfolded here with a button of their own.
const THERE := ["Give one to…"]
## Only in the Godot version.  The rest of a fight is compared by tests/same_choices.mjs.
const NEW := ["Attacks", "Spells", "Healing", "All", "No entries yet.", "Click to inspect · Double-click to equip/use", "Order:", "Equipped:", "Previewing:", "Attuned ", "Carry ", "Mundane", "Common", "Uncommon", "Rare", "Very Rare", "Legendary", "Artifact", "Slot ", "Currently Equipped", "Hover or select", "No carried items match this filter."]
const LOCAL := ["OpenGear", "FoldLight", "FoldSpells", "FoldStashes", "LogFold", "CloseGearContent", "StoryRoad"]
var battle := Battle.new()
var hud: Hud
var sent: Array = []
var bad := 0
var sums := {}
var _from := ""
var _seen := ""
var _texts := {}      ## every text of the Godot version for this state
var _gears := {}      ## the things of a hero that were looked at -> [buttons, what was seen]: they change seldom, and to unfold everything takes long

func _ready() -> void:
	get_window().size = Vector2i(1920, 1080)
	add_child(battle)
	hud = battle.hud
	battle.set_process(false)
	battle.sounds.muted = true
	hud.gear.all_open = true
	battle.wish.connect(func(a: Dictionary, _p: Dictionary) -> void: sent.append(a))
	await get_tree().process_frame
	for c: Dictionary in JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[-1])): await _compare(c)
	print("SUM ", JSON.stringify(sums))
	get_tree().quit(1 if bad else 0)

func fault(text: String) -> void:
	bad += 1
	sums["differ"] = sums.get("differ", 0) + 1
	if bad <= 14: print("FAULT %s: %s" % [_from, text])

func same(kind: String, what: String, want: Variant, got: Variant) -> void:
	sums[kind] = sums.get(kind, 0) + 1
	var a := JSON.stringify(Link.whole(JSON.parse_string(JSON.stringify(want))), "", true)
	var b := JSON.stringify(Link.whole(JSON.parse_string(JSON.stringify(got))), "", true)
	if a != b: fault("%s %s\n      browser %s\n      godot   %s" % [kind, what, a.left(500), b.left(500)])

static func _plain(t: String) -> String:
	for x: String in [" ", "\n", "\t", "·", "—"]: t = t.replace(x, "")
	return t.to_lower()

func _compare(c: Dictionary) -> void:
	var s: Dictionary = c.state
	var want: Dictionary = c.want
	var w: Dictionary = s.world
	_from = "%s, %s" % [c.from, w.location_id]
	sums["states"] = sums.get("states", 0) + 1
	battle.forget()
	battle.acting = false
	_seen = ""
	_texts.clear()
	for k: String in FOLDS: hud.story._open[k] = true
	battle.show_state(s)
	battle.acting = false
	hud.show_state(s)
	same("spells", "a choice that waits lies over it", s.mode == "explore" and s.get("spell_choices") and s.spell_choices.size() > 0, hud.prepare.visible)      # tests/same_levels.mjs looks at the choice itself
	_look(hud.story)
	_look(hud.story.below)
	var mine := _pressed(hud.story) + _pressed(hud.story.below)
	mine.append_array(await _gear(s))
	_match("button", want.buttons, mine)
	if want.get("large"):
		hud.large_map.open()
		_look(hud.large_map)
		_match("large map, button", want.large, _pressed(hud.large_map, false))
		hud.large_map.close()
		var sheet := hud.root.find_child("SiteMap", true, false) as SiteMap
		for id: String in want.told: same("places", id, want.told[id], SiteMap.told(sheet.by[id], false))
	else: same("places", "a map", want.has("told"), hud.root.find_child("SiteMap", true, false) != null)
	for n: Array in want.party:
		var b: Array = hud.party.find_children("*", "Button", true, false).filter(func(x: Button) -> bool: return x.accessibility_name == n[0])
		if not s.get("pending_decision"): same("portraits", n[0], n[1], b[0].disabled if b else "is missing")      # under a question neither version lets one press them
		if n[2] != null: same("levels", n[0], [n[2], n[3]], [b[0].text, b[0].tooltip_text] if b else [])
	var exploring: bool = s.mode == "explore"
	same("pictures", "of the place", want.picture, {key = hud.place._key if hud.place.visible and hud.place._now else null, dark = hud.place.visible and hud.place._dark})
	var shown: Array = []
	for n: Node in [hud.story, hud.story.below]: for f: Node in n.find_children("*", "", true, false):
		if f is Story.Face: shown.append(f.picture)
		elif f is Entry and f.picture: shown.append(f.picture)
	for kind: String in want.pictures: for id: String in want.pictures[kind]: same("pictures", "%s %s" % [kind, id], true, Ui.picture(kind, id) in shown)
	same("pictures", "how many", want.images, shown.size())
	_defeat(s, want.defeat)
	_words(want.said, w)
	# while the server is asked or somebody acts
	battle.acting = true
	hud.show_state(s)
	var locked := _pressed(hud.story, true)
	locked.append_array(await _gear(s))
	for b: Array in want.busy: if b[2]:
		sums["while busy"] = sums.get("while busy", 0) + 1
		if b[1] and locked.any(func(m: Dictionary) -> bool: return m.sends == b[2] and not m.off): fault("\"%s\" can be pressed while somebody acts" % b[0])
	battle.acting = false
	hud.story.saving = true
	hud.story.saved = "Saved."
	hud.show_state(s)
	var save := hud.root.find_child("Save", true, false) as Button
	same("saving", "the button", want.saving, [save.text, save.disabled])
	same("saving", "the note", true, (hud.root.find_child("Saved", true, false) as Label).text == "Saved.")
	hud.story.forget()
	if exploring: same("places", "no map of a fight", false, battle.visible or hud.dock.visible or hud.order.visible)

## Every button below this, with what it would send.
func _pressed(from: Node, own := true) -> Array:
	var r: Array = []
	for b: Button in from.find_children("*", "Button", true, false):
		if b.name in LOCAL.map(func(x: String) -> StringName: return StringName(x)) or (b.name as String).begins_with("Log_") or not _shown(b): continue
		var off := b.disabled
		var names: Array = [b.accessibility_name, b.text]
		if b is Entry: names.append("".join(b.says))
		if b is SiteMap.Mark: off = b.of.busy or b.get_meta("goes") == ""
		sent.clear()
		var acts := battle.acting
		battle.acting = false
		if not b.name in [&"ExpandMap", &"CloseLargeMapContent"] and (own or not b is SiteMap.Mark): b.pressed.emit()
		elif b is SiteMap.Mark and b.get_meta("goes"): sent.append(Clicks.world(b.get_meta("goes")))      # pressing it would close the sheet
		battle.acting = acts
		r.append({names = names.map(func(x: String) -> String: return _plain(x)), off = off, sends = sent.map(func(a: Dictionary) -> Variant: return a.action_id if a.get("type") == "world" else a)})
	return r

func _shown(c: Control) -> bool: return c.is_visible_in_tree()

## Everything of every hero, with every list unfolded once; a hero whose things have not changed is not asked again.
func _gear(s: Dictionary) -> Array:
	var r: Array = []
	var g := hud.gear
	var rows := Clicks.list(s.world, "equipment")
	g.open()
	_look(g)
	r.append_array(_plainly(g, ["Loot_", "Take_"]))
	for row: Dictionary in rows:
		var key := JSON.stringify([row, rows.map(func(x: Dictionary) -> String: return x.name), battle.acting])
		if not _gears.has(key):
			sums["equipment"] = sums.get("equipment", 0) + 1
			var before := _seen.length()
			g.who = row.id
			g._open = ""
			g.show_state(s)
			_look(g)
			var mine := _plainly(g, ["Switch_", "Drop_"])
			for b: Button in g.find_children("*", "Button", true, false): if b.has_meta("sends") and b.get_meta("sends"): mine.append({names = [_plain(b.accessibility_name)], off = b.disabled, sends = [b.get_meta("sends")]})
			await get_tree().process_frame      # what is put off to the end of the frame must not pile up
			_gears[key] = [mine, _seen.substr(before)]
		else: _seen += _gears[key][1]
		r.append_array(_gears[key][0])
		if battle.acting: break      # one hero is enough to see that all is locked
	g.close()
	return r

func _plainly(g: Gear, which: Array) -> Array:
	var r: Array = []
	for b: Button in g.find_children("*", "Button", true, false):
		if not which.any(func(x: String) -> bool: return (b.name as String).begins_with(x)): continue
		sent.clear()
		var acts := battle.acting
		battle.acting = false
		b.pressed.emit()
		battle.acting = acts
		r.append({names = [_plain(b.text)], off = b.disabled, sends = sent.map(func(a: Dictionary) -> Variant: return a.action_id)})
	return r

func _match(kind: String, want: Array, mine: Array) -> void:
	var left := mine.duplicate()
	for b: Dictionary in want:
		sums["buttons"] = sums.get("buttons", 0) + 1
		var name_ := _plain(b.name)
		var at := -1
		for i in left.size(): if at < 0 and left[i].sends == b.sends and name_ in left[i].names: at = i
		if at < 0:
			var near: Array = left.filter(func(m: Dictionary) -> bool: return m.sends == b.sends and b.sends or name_ in m.names)
			fault("%s \"%s\" (sends %s, locked %s) is missing; nearest: %s" % [kind, b.name, b.sends, b.off, near.slice(0, 2)])
			continue
		if left[at].off != b.off: fault("%s \"%s\": locked %s in the browser, %s in Godot" % [kind, b.name, b.off, left[at].off])
		left.remove_at(at)
	for m: Dictionary in left: fault("%s %s (sends %s) is only in Godot" % [kind, m.names[0], m.sends])

func _defeat(s: Dictionary, want: Variant) -> void:
	same("defeat", "is asked", want != null, hud.defeat.visible)
	if want == null or not hud.defeat.visible: return
	var labels := func() -> String: return (hud.defeat.find_children("*", "Label", true, false)[0] as Label).text
	var press := func(n: String) -> Array:
		sent.clear()
		(hud.defeat.find_child(n, true, false) as Button).pressed.emit()
		battle.acting = false
		return sent.duplicate()
	_look(hud.defeat)
	same("defeat", "question", want.first.text, labels.call())
	same("defeat", "button", want.first.buttons.map(func(b: Dictionary) -> String: return b.name), hud.defeat.find_children("*", "Button", true, false).map(func(b: Button) -> String: return b.text))
	same("defeat", "sends nothing yet", [], press.call("Concede"))
	_look(hud.defeat)
	same("defeat", "really", want.sure.text, labels.call())
	same("defeat", "Cancel", want.sure.buttons[1].sends, press.call("ConcedeCancel"))
	same("defeat", "back again", want.first.text, labels.call())
	press.call("Concede")
	same("defeat", "Confirm", want.sure.buttons[0].sends, press.call("ConcedeConfirm"))
	hud.defeat.leave()
	hud.defeat.show_state(s)

## Collects what stands there, what a screen reader says and what appears under the mouse.
func _look(from: Node) -> void:
	for c: Control in from.find_children("*", "Control", true, false):
		if not _shown(c): continue
		var all: Array = [c.get("text") if c.get("text") is String else "", c.get_meta("original_text", c.get_parsed_text()) if c is RichTextLabel else "", c.accessibility_name, c.tooltip_text]
		if c is Entry: all.append("".join(c.says))
		for t: String in all: _seen += _plain(t) + "|"
		if c is Label and c.text.strip_edges().length() > 1: _texts[c.text] = true

func _words(said: Array, w: Dictionary) -> void:
	_look(hud.party)
	if hud.party.find_children("*", "Button", true, false).any(func(b: Button) -> bool: return b is Party.Portrait and b.is_down()): _seen += _plain("DOWN") + "|"      # drawn, not a label
	var there := _plain("".join(said)) + _plain(hud.log_box.text.get_meta("original_text", hud.log_box.text.get_parsed_text()))
	for t: String in said:
		if t.length() < 2 or THERE.any(func(x: String) -> bool: return t.begins_with(x)): continue
		sums["texts"] = sums.get("texts", 0) + 1
		var weight := RegEx.create_from_string("^(.* · )(\\d+\\.\\d)( / \\d+ lb)$").search(t)      # 109.05 is written as 109.0 there and as 109.1 here
		if weight and _plain("%s%.1f%s" % [weight.get_string(1), weight.get_string(2).to_float() + .1, weight.get_string(3)]) in _seen: continue
		if _plain(t) in _seen: continue
		if " · " in t and Array(t.split(" · ", false)).all(func(p: String) -> bool: return _plain(p) in _seen): continue
		fault("text only in the browser: \"%s\"" % t.left(160))
	for t: String in _texts:
		if NEW.any(func(x: String) -> bool: return t == x or t.begins_with(x)): continue
		sums["texts"] = sums.get("texts", 0) + 1
		if not _plain(t) in there: fault("text only in Godot: \"%s\"" % t.left(160))
