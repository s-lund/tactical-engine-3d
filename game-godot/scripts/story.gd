class_name Story extends VBoxContainer
## What the story says and offers (WorldHUD.tsx): a column on the right, beside the picture of the place or over the map of a fight.  Order and texts as in the browser version;
## only what is said and what has just happened lies below the picture while there is no fight, so that it is in sight together with the choices.
const WIDE := 456.0
const NARROW := 384.0      ## in a fight
const TOLD := 860.0      ## what lies below the picture
var hud: Hud
var battle: Battle
var saved := ""      ## what became of saving, or how the party came here
var saving := false
var below := HBoxContainer.new()      ## below the picture
var scroll := ScrollContainer.new()
var prompt: Part
var talk: Part
var news: Part
var choices: Part
var blocks := {}      ## name -> Part
var wide := WIDE
var fights := false
const PIECES := ["Prepare", "Gear", "File", "Here", "Witnesses", "Map", "Talk", "Choices", "Light", "Spells", "News", "Log", "Quest", "Page", "Purse"]
var _all := Ui.column(8)
var _open := {}      ## what is unfolded
var _log_at: Control

func _init(hud_: Hud, name_ := "Story", pieces := PIECES) -> void:
	hud = hud_
	battle = hud.battle
	name = name_
	visible = false
	mouse_filter = MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 8)
	prompt = Part.new(hud, "Prompt" if name_ == "Story" else name_ + "Head")
	prompt.add_theme_constant_override("margin_left", 4)      # as wide as the boxes below it
	prompt.add_theme_constant_override("margin_right", 24)
	add_child(prompt)
	scroll.name = name_ + "Column"
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_vertical = SIZE_EXPAND_FILL
	scroll.mouse_filter = MOUSE_FILTER_PASS
	add_child(scroll)
	var inner := MarginContainer.new()      # room for the line around what has the keyboard, and for the bar
	for k: String in ["left", "top", "bottom"]: inner.add_theme_constant_override("margin_" + k, 4)
	inner.add_theme_constant_override("margin_right", 14)
	inner.mouse_filter = MOUSE_FILTER_IGNORE
	inner.add_child(_all)
	scroll.add_child(inner)
	below.name = "Told" if name_ == "Story" else name_ + "Told"
	below.visible = false
	below.alignment = BoxContainer.ALIGNMENT_CENTER
	below.add_theme_constant_override("separation", 10)
	below.mouse_filter = MOUSE_FILTER_IGNORE
	for k: String in pieces:
		if k == "Log":
			_log_at = MarginContainer.new()
			_log_at.mouse_filter = MOUSE_FILTER_IGNORE
			_all.add_child(_log_at)
			continue
		var p := Part.new(hud, name + k)
		blocks[k] = p
		_all.add_child(p)
	talk = blocks.get("Talk")
	news = blocks.get("News")
	choices = blocks.Choices

## Talk and news lie in the column during a fight, otherwise below the picture.
func _arrange() -> void:
	for p: Part in [talk, news]:
		var to: Node = _all if fights else below
		if p.get_parent() == to: continue
		p.get_parent().remove_child(p)
		to.add_child(p)
	if fights:
		_all.move_child(talk, blocks.Map.get_index() + 1)
		_all.move_child(news, blocks.Spells.get_index() + 1)
	for p: Part in [talk, news]: p.size_flags_vertical = SIZE_FILL if fights else SIZE_SHRINK_END

func show_state(s: Dictionary) -> void:
	var w: Dictionary = s.world if s.get("world") is Dictionary else {}
	visible = not w.is_empty()
	fights = s.get("mode") != "explore"
	below.visible = visible and not fights
	hud.log_box.stand_in(_log_at if visible else null)
	if not visible: return
	wide = NARROW if fights else WIDE
	custom_minimum_size.x = wide + 18
	_arrange()
	var asks: Variant = w.get("utility_prompt") if not fights else null
	var new_place: bool = blocks.Here.visible and blocks.Here._shows is Array and blocks.Here._shows[1] != w.location_id
	prompt.build([asks] if asks is Dictionary else null, _prompt.bind(asks))
	var waits := Level.Prepare.waits(s)
	blocks.Prepare.build([waits.name] if waits and hud.prepare.put_off and not hud.level.visible else null, func() -> void: blocks.Prepare.add_child(Ui.button("Choose spells — " + waits.name, "ChooseSpells", hud.prepare.again, "gold")))
	blocks.Gear.build([Gear.title(w), wide], _gear.bind(w))
	blocks.File.build([fights, s.get("can_save"), saving, saved], _file.bind(s))
	blocks.Here.build([w.title, w.location_id, w.location_name, w.get("clock_day"), w.description, fights], _here.bind(w))
	var eyes := Clicks.list(w, "reactions")
	blocks.Witnesses.build([eyes] if eyes and not fights else null, _witnesses.bind(eyes))
	blocks.Map.build([w.site_map] if w.get("site_map") is Dictionary and not fights else null, _map.bind(w.get("site_map")))
	talk.build([w.dialogue, fights] if w.get("dialogue") is Dictionary else null, _talk.bind(w.get("dialogue")))
	var by := {light = [], utility_spell = [], utility_prompt = [], "" = []}
	for a: Dictionary in w.actions: by[a.verb if by.has(a.verb) else ""].append(a)
	choices.build([by[""], fights] if by[""] else null, _choices.bind(by[""]))
	blocks.Light.build([by.light, _open.has("Light"), fights] if by.light else null, _folded.bind("Light", "Light and supplies", "Cast a light spell or unpack and equip a held torch or lantern. Fuel and spell durations advance during travel, rests and combat.", by.light))
	blocks.Spells.build([by.utility_spell, _open.has("Spells")] if by.utility_spell and not fights else null, _folded.bind("Spells", "Utility spells & features", "Cast prepared exploration spells, cantrips and rituals, or channel exploration class features. Rituals take 10 minutes without spending a spell slot.", by.utility_spell))
	var new := Clicks.list(w, "log_new")
	news.build([new, w.get("log_new_heading"), fights] if new else null, _news.bind(new, w.get("log_new_heading")))
	blocks.Quest.build([w.quests[0], w.title, fights] if w.quests else null, _quest.bind(w))
	var page := Ui.picture("pages", w.get("document_page"))
	blocks.Page.build([w.document_page, w.get("document_text"), fights] if page else null, _page.bind(page, w.get("document_text")))
	blocks.Purse.build(["currency", "currency_label", "currency_display", "inventory", "wand", "stashes", "party_conditions"].map(func(k: String) -> Variant: return w.get(k)) + [fights, _open.has("Stashes")], _purse.bind(w))
	if new_place: scroll.scroll_vertical = 0

func forget() -> void:
	_open.clear()
	saved = ""
	saving = false

## Where the keyboard begins: at the first thing that can be chosen.
func home() -> Control:
	for p: Part in [prompt, choices, blocks.Map, blocks.File]:
		var all: Array[Control] = []
		Hud._gather(p, all)
		if p == prompt and all.size() > 1: return all[1]      # not "Cancel"
		if all: return all[0]
	return hud.map

## The map of the site the party is at, or {}.
func site(s: Dictionary) -> Dictionary: return s.world.site_map if s.get("mode") == "explore" and s.get("world") is Dictionary and s.world.get("site_map") is Dictionary else {}
func travel(id: String) -> void: _do(id)
## Only in the campaign: what is chosen outside a fight, and who speaks first.
func sends(_intent: Dictionary) -> void: pass
func greet() -> void: pass

## Fetches a specific merchant view via GET /campaigns/{id}/merchant?shop_id=... without disrupting state polling.
func fetch_merchant(campaign_id: String, shop_id := "") -> Dictionary:
	var parent := battle.get_parent()
	var lk: Variant = parent.get("link") if parent else null
	if not lk is Link or (lk as Link).url == "" or campaign_id == "": return {}
	var path := "/campaigns/%s/merchant" % campaign_id.uri_encode()
	if shop_id != "": path += "?shop_id=" + shop_id.uri_encode()
	var a: Dictionary = await (lk as Link).ask(HTTPClient.METHOD_GET, path, null, Link.LONG)
	if a.get("ok", false) and a.get("data") is Dictionary: return a.data
	return {}

func _do(id: String) -> void: hud.act.emit(Clicks.world(id))

func _unfold(what: String) -> void:
	if _open.has(what): _open.erase(what)
	else: _open[what] = true
	hud.keep_focus(show_state.bind(battle.state))

# ---------------------------------------------------------------- the pieces
func _box(p: Part, border := Ui.BORDER, fill := Color(Ui.PANEL, .95)) -> VBoxContainer:
	var b := PanelContainer.new()
	b.add_theme_stylebox_override("panel", Ui.box(fill, border, 13))
	p.add_child(b)
	var v := Ui.column(5)
	b.add_child(v)
	return v

func _inside() -> float: return wide - 28

static func _small(text: String, colour := Ui.SOFT) -> Label: return Ui.label(text.to_upper(), 14, colour, Ui.strong())

## A choice with the reason why it cannot be made, or what it leads to.
func _choice(p: Part, a: Dictionary, long: float, reason := true, picture: Texture2D = null) -> Entry:
	var e := Entry.new("Do_" + a.id, long, _do.bind(a.id), false, not a.enabled)
	if picture: e.with_picture(picture, Vector2(34, 34))
	e.head(a.label, 18)
	if reason and a.get("reason"): e.say(a.reason, 16, Color("#D8A689") if not a.enabled else Color("#C5B291"))
	e.mouse_filter = MOUSE_FILTER_PASS      # so that the wheel still moves the column
	p.waits(e, a.enabled)
	return e

func _prompt(q: Dictionary) -> void:
	var v := _box(prompt, Color("#7C86C9"), Color("#1B1D33", .98))
	var line := Ui.row(10)
	var t := Ui.words(q.title, _inside() - 100, 19, Color("#DDE2FF"))
	t.add_theme_font_override("font", Ui.strong())
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	line.add_child(t)
	line.add_child(prompt.waits(Ui.button("Cancel", "PromptCancel", _do.bind(q.cancel_action_id), "small")))
	v.add_child(line)
	v.add_child(Ui.words(q.description, _inside(), 17, Color("#C4CAEE")))
	var list := ScrollContainer.new()
	list.name = "PromptList"
	list.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	list.follow_focus = hud.by_keyboard
	var all := Ui.column(5)
	for o: Dictionary in q.options:
		var e := _choice(prompt, o, _inside() - 14)
		e.set_meta("group", "prompt")
		e.size_flags_horizontal = SIZE_EXPAND_FILL
		all.add_child(e)
	all.size_flags_horizontal = SIZE_EXPAND_FILL
	list.add_child(all)
	list.custom_minimum_size.y = 60
	var fit := func() -> void: if is_instance_valid(list): list.custom_minimum_size.y = minf(all.get_combined_minimum_size().y, hud.root.size.y * .4)
	all.minimum_size_changed.connect(fit)
	fit.call_deferred()
	v.add_child(list)

func _gear(w: Dictionary) -> void:
	var b := Ui.button(Gear.title(w), "OpenGear", func() -> void: hud.gear.open())
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	if Clicks.list(w, "loot_sources"): b.add_theme_color_override("font_color", Color("#E8C57B"))
	blocks.Gear.add_child(blocks.Gear.waits(b))

func _file(s: Dictionary) -> void:
	var v := Ui.column(6)
	var line := Ui.row(8)
	line.add_child(Ui.button("Menu", "StoryMenu", func() -> void: if not battle.acting or battle.stuck: hud.menu.emit()))
	if not fights and s.get("saved_party_id") and s.get("scenario_id") in ["drowned_mill", "hollowbeck"]:
		line.add_child(blocks.File.waits(Ui.button("Road", "StoryRoad", func() -> void: if not battle.acting or battle.stuck: hud.leave_road.emit(), "", "Return to the Ash valley road"), not saving))
	var b := Ui.button("Saving…" if saving else "Save", "Save", func() -> void: hud.save.emit())
	b.tooltip_text = "Cannot save during combat" if fights else "Write this explore checkpoint" if s.get("can_save") else "No active save slot"
	line.add_child(blocks.File.waits(b, s.get("can_save", false) and not saving))
	v.add_child(line)
	if saved:
		var l := Ui.words(saved, wide, 16, Color("#D2C5AC"))
		l.name = "Saved"
		l.accessibility_live = AccessibilityServer.LIVE_POLITE
		v.add_child(l)
	blocks.File.add_child(v)

func _here(w: Dictionary) -> void:
	var v := _box(blocks.Here)
	var t := Ui.words(w.title, _inside(), 23, Ui.ACCENT)
	t.add_theme_font_override("font", Ui.display())
	v.add_child(t)
	var line := Ui.row(10)
	var at := Ui.label(w.location_name, 19, Ui.TEXT, Ui.strong())
	at.size_flags_horizontal = SIZE_EXPAND_FILL
	at.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	line.add_child(at)
	if w.get("clock_day") != null: line.add_child(Ui.label("Day %d" % w.clock_day, 17, Color("#C5B291")))
	v.add_child(line)
	v.add_child(_small("Description"))
	v.add_child(Ui.words(w.description, _inside(), 17, Color("#E2D6BC")))

func _witnesses(eyes: Array) -> void:
	var v := _box(blocks.Witnesses, Color("#8D6B33"))
	v.add_child(_small("Witness alertness", Color("#E8C57B")))
	for e: Dictionary in eyes:
		var line := Ui.row(8, true)
		line.custom_minimum_size.x = _inside()
		line.add_child(Ui.label(e.witness_name, 17, Ui.TEXT, Ui.strong()))
		line.add_child(Ui.chip((e.alert_level as String).to_upper(), {hostile = ["#983F2B", "#301511", "#F1B2A0"], alerted = ["#A8622B", "#33200F", "#F0C08E"]}.get(e.alert_level, ["#8D6B33", "#2D2212", "#E8C57B"]), 14))
		if e.get("refused_dialogue"): line.add_child(Ui.chip("Refuses dialogue", ["#7E3424", "#281210", "#E9A897"], 14))
		v.add_child(line)
		if e.get("note"): v.add_child(Ui.words(e.note, _inside(), 16, Color("#B0A287")))

func _map(m: Dictionary) -> void:
	blocks.Map.accessibility_name = "Illustrated site map"
	var v := _box(blocks.Map, Ui.BORDER, Color("#171510"))
	var line := Ui.row(8)
	var names := Ui.column(-2)
	names.size_flags_horizontal = SIZE_EXPAND_FILL
	names.add_child(Ui.label(m.title, 18, Color("#E8C57B"), Ui.display()))
	names.add_child(Ui.label(m.perspective, 15, Color("#A89B83")))
	line.add_child(names)
	var b := Ui.button("Expand", "ExpandMap", func() -> void: hud.large_map.open(), "small", "Expand site map")
	b.size_flags_vertical = SIZE_SHRINK_CENTER
	line.add_child(blocks.Map.waits(b))
	v.add_child(line)
	v.add_child(_site(blocks.Map, SiteMap.new(m, _inside(), _do)))

static func _site(p: Part, map: SiteMap, free := true) -> SiteMap:
	if map.board.get_child_count(): p.waits(map.board.get_child(0), free)
	return map

func _talk(d: Dictionary) -> void:
	var long := _inside() if fights else _told()
	var v := _box(talk, Ui.STRONG, Color(Ui.PANEL, .97))
	var line := Ui.row(14)
	v.add_child(line)
	var stem: String = (d.speaker as String).trim_prefix("actor.").trim_prefix("creature.")
	var pic := Ui.picture("people", d.speaker_name)
	if pic == null and stem == "kessel": pic = Ui.picture("portraits", stem)
	if pic:
		var face := Face.new(pic, Vector2(66, 88) if fights else Vector2(105, 140))
		face.accessibility_name = d.speaker_name + " portrait"
		line.add_child(face)
		long -= face.custom_minimum_size.x + 14
	var words := Ui.column(4)
	words.add_child(Ui.label(d.speaker_name, 21, Ui.ACCENT, Ui.display()))
	var t := Ui.words(d.text, long, 17 if fights else 19, Color("#E2D6BC"))
	t.name = "Said"
	t.accessibility_live = AccessibilityServer.LIVE_POLITE
	words.add_child(t)
	line.add_child(words)

func _choices(all: Array) -> void:
	var v: VBoxContainer
	if fights: v = _box(choices)      # over the map
	else:
		v = Ui.column(6)
		choices.add_child(v)
	for a: Dictionary in all:
		var e := _choice(choices, a, _inside() if fights else wide, not fights)
		e.set_meta("group", "choices")
		if fights:
			for k: String in ["normal", "disabled"]: e.add_theme_stylebox_override(k, Ui.box(Color("#1B2B33"), Color("#54707C"), 0))
		v.add_child(e)

func _folded(what: String, title: String, about: String, all: Array) -> void:
	var fold := Ui.fold(title, "Fold" + what, _open.has(what), _unfold.bind(what))
	if not _open.has(what):
		blocks[what].add_child(fold)
		return
	var v := _box(blocks[what], Color("#6B4A22") if what == "Light" else Color("#4B4F86"), Color("#17130F", .97))
	v.add_theme_constant_override("separation", 6)
	v.add_child(fold)
	v.add_child(Ui.words(about, _inside(), 16, Color("#B0A287")))
	for a: Dictionary in all:
		var id: String = a.id
		var e := _choice(blocks[what], a, _inside(), true, Ui.picture("icons", id.get_slice(":", 1)) if id.begins_with("spell-w5:") else null)
		e.set_meta("group", what)
		v.add_child(e)

func _news(all: Array, heading: Variant) -> void:
	var long := _inside() if fights else _told()
	var v := _box(news, Color("#A88B58"), Color(Ui.PANEL, .97))
	if heading is String and heading.strip_edges(): v.add_child(_first(Ui.chip(heading.strip_edges(), ["#657982", "#1B2B33", "#D5E4EA"], 15)))
	var list := ScrollContainer.new()
	list.name = "NewsList"
	list.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var lines := Ui.column(7)
	for t: String in all:
		var l := Ui.words(t, long, 17 if fights else 19, Color("#F0E4CA"))
		l.accessibility_live = AccessibilityServer.LIVE_POLITE
		lines.add_child(l)
	list.add_child(lines)
	list.custom_minimum_size.x = long + 12
	var most := 240.0 if fights else hud.root.size.y * .42
	var fit := func() -> void:
		if not is_instance_valid(list): return
		var high := lines.get_combined_minimum_size().y
		list.custom_minimum_size.y = minf(high, most)
		list.focus_mode = FOCUS_ALL if high > most else FOCUS_NONE      # so that the arrows can roll it
	lines.minimum_size_changed.connect(fit)
	fit.call_deferred()
	v.add_child(list)

## Below the picture both share the room.
func _told() -> float:
	var w: Dictionary = battle.state.world
	var room := hud.place.size.x - Place.LEFT - hud.place.right - 2 * Place.EDGE - 40
	return minf(TOLD, room / 2 - 25 if w.get("dialogue") is Dictionary and Clicks.list(w, "log_new") else room)

static func _first(c: Control) -> Control:
	c.size_flags_horizontal = SIZE_SHRINK_BEGIN
	return c

func _quest(w: Dictionary) -> void:
	var q: Dictionary = w.quests[0]
	var v := _box(blocks.Quest, Color("#8D6B33"))
	var t := Ui.words("Failed" if q.failed else "Complete" if q.complete else q.title if q.get("title") else w.title, _inside(), 19, Color("#E8C57B"))
	t.add_theme_font_override("font", Ui.display())
	v.add_child(t)
	for o: Dictionary in q.objectives:
		var line := Ui.row(8)
		var sign_ := Ui.label("✓" if o.done else "○", 17, Ui.HEAL if o.done else Color("#A89B83"), Ui.strong())
		sign_.size_flags_vertical = SIZE_SHRINK_BEGIN
		sign_.custom_minimum_size.x = 18
		line.add_child(sign_)
		line.add_child(Ui.words(o.summary, _inside() - 26, 17, Color("#D9CDB1")))
		v.add_child(line)

func _page(pic: Texture2D, text: Variant) -> void:
	var v := _box(blocks.Page)
	var line := Ui.row(12)
	line.add_child(Face.new(pic, Vector2(100, 140), true))
	if text is String: line.add_child(Ui.words(text, _inside() - 112, 16, Color("#D9CDB1")))
	v.add_child(line)

func _purse(w: Dictionary) -> void:
	var v := _box(blocks.Purse, Color("#5E5245"))
	var shown: Variant = w.get("currency_display")
	var money := Ui.row(6)
	money.add_child(Ui.label(("Shared purse" if shown else w.currency_label if w.get("currency_label") else "Silver") + ":", 17, Color("#C5B291")))
	money.add_child(Ui.label(shown if shown else str(int(w.currency)), 17, Ui.TEXT, Ui.strong()))
	v.add_child(money)
	var stock := Ui.row(6, true)
	stock.custom_minimum_size.x = _inside()
	stock.add_child(Ui.label("Party stock:", 17, Color("#C5B291")))
	if w.inventory.is_empty(): stock.add_child(Ui.label("empty", 17, Color("#C5B291")))
	for i: Dictionary in w.inventory:
		var p := PanelContainer.new()
		var b := Ui.box(Color("#1E1A16"), Color("#5E5245"), 6)
		b.content_margin_top = 1
		b.content_margin_bottom = 1
		p.add_theme_stylebox_override("panel", b)
		var one := Ui.row(5)
		var pic := Ui.picture("items", i.id)
		if pic: one.add_child(Face.new(pic, Vector2(24, 24), true, false))
		one.add_child(Ui.label("%s ×%d" % [i.name, i.qty] if i.qty > 1 else i.name, 16, Color("#D9CDB1")))
		p.add_child(one)
		stock.add_child(p)
	v.add_child(stock)
	if w.get("wand") is Dictionary: _wand(v, w.wand)
	if Clicks.list(w, "stashes"): _stashes(v, w.stashes)
	if w.party_conditions: v.add_child(Ui.words(", ".join(w.party_conditions), _inside(), 17, Color("#E9A46A")))

func _line(v: VBoxContainer) -> void:
	var l := ColorRect.new()
	l.color = Color("#4A3D2F")
	l.custom_minimum_size.y = 1
	v.add_child(l)

func _wand(v: VBoxContainer, wand: Dictionary) -> void:
	_line(v)
	v.add_child(Ui.words("Wand of Magic Missiles · %d/7 charges" % wand.charges, _inside(), 17, Ui.TEXT))
	v.add_child(Ui.words("Bearer: " + (wand.bearer_name if wand.get("bearer_name") else "Unassigned — choose a bearer"), _inside(), 17))
	v.add_child(Ui.words("Any class can use it. Change bearers during exploration. Charges recover at dawn.", _inside(), 15, Color("#A89B83")))
	var who := _few(wand.actions, "wand")
	who.accessibility_name = "Wand bearer"
	v.add_child(who)

func _few(actions: Array, group: String) -> Container:
	var line := Ui.row(6, true)
	line.custom_minimum_size.x = _inside()
	for a: Dictionary in actions:
		var b := Ui.button(a.label, "Do_" + a.id, _do.bind(a.id), "small")
		if a.get("reason"): b.tooltip_text = a.reason
		b.set_meta("group", group)
		line.add_child(blocks.Purse.waits(b, a.enabled))
	return line

func _stashes(v: VBoxContainer, all: Array) -> void:
	_line(v)
	v.add_child(Ui.fold("Personal stashes", "FoldStashes", _open.has("Stashes"), _unfold.bind("Stashes")))
	if not _open.has("Stashes"): return
	v.add_child(Ui.words("Four individual items per character. Shared stock is used first. Stashes save immediately and travel with the character." + (" Transfers are available outside combat." if fights else " Move one item at a time."), _inside(), 16, Color("#B0A287")))
	for s: Dictionary in all:
		var whose := Ui.label("%s · %d/%d" % [s.name, s.items.size(), s.capacity], 18, Ui.TEXT, Ui.strong())
		whose.accessibility_name = s.name + "'s stash"
		v.add_child(whose)
		if s.items.is_empty(): v.add_child(Ui.label("Empty", 16, Color("#C5B291")))
		for i: int in s.items.size(): v.add_child(Ui.words("%d. %s" % [i + 1, s.items[i].name], _inside(), 16, Color("#D9CDB1")))
		if not fights and s.actions: v.add_child(_few(s.actions, "stash " + s.character_id))

## A picture in a frame: the upper part of a portrait, or all of it.
class Face extends Control:
	var picture: Texture2D
	var whole: bool
	var framed: bool
	func _init(p: Texture2D, size_: Vector2, whole_ := false, framed_ := true) -> void:
		picture = p
		whole = whole_
		framed = framed_
		custom_minimum_size = size_
		size_flags_vertical = SIZE_SHRINK_BEGIN
		mouse_filter = MOUSE_FILTER_IGNORE
	func _draw() -> void:
		if not whole:
			Entry.draw_portrait(self, picture, Rect2(Vector2.ZERO, custom_minimum_size))
			return
		var k := minf(custom_minimum_size.x / picture.get_width(), custom_minimum_size.y / picture.get_height())
		var r := Rect2((custom_minimum_size - picture.get_size() * k) / 2, picture.get_size() * k)
		draw_texture_rect(picture, r, false)
		if framed: draw_rect(r, Color("#5A4A38"), false, 1)

## The same map, as large as the window allows.
class LargeMap extends Sheet:
	func _init(hud_: Hud) -> void: super(hud_, "LargeMap", "Expanded site map")
	func _show(s: Dictionary) -> void:
		var r := Region.of(s.campaign) if s.has("campaign") and s.mode == "explore" else {}
		if r and hud.district.region:      # the painted map of a region
			part.build([r.map_url, hud.root.size], _chart.bind(r))
			return
		var m := hud.story.site(s)
		if m.is_empty():
			close()
			return
		part.build([m, hud.root.size], _build.bind(m, s))
	func _chart(r: Dictionary) -> void:
		var v := Ui.column(10)
		part.add_child(v)
		head(v, hud.district.region.chart(), "", "Close", "Close expanded region map")
		var pic := Ui.asset(r.map_url)
		if pic == null: return
		var k := minf(hud.root.size.x * .86 / pic.get_width(), (hud.root.size.y - 200) / pic.get_height())
		v.add_child(Camp.Shot.new(pic, pic.get_size() * k))
	func _build(m: Dictionary, s: Dictionary) -> void:
		panel.accessibility_name = m.title + " expanded map"
		var v := Ui.column(10)
		part.add_child(v)
		head(v, m.title, m.perspective, "Close", "Close expanded site map")
		var ratio: float = m.aspect_ratio if m.get("aspect_ratio") else 1.5
		var wide := minf(minf(1200, hud.root.size.x * .94), (hud.root.size.y - 260) * ratio)
		v.add_child(Story._site(part, SiteMap.new(m, wide, func(id: String) -> void:
			close()
			hud.story.travel(id), true), not hud.questions.open() and (not s.has("campaign") or District.open(s.campaign))))
