class_name Record extends Part
## What has happened, in the words of the server (CombatLogPanel.tsx).  Can be folded, and can show one kind of line only.  In an adventure it is a part of the story's column and begins with the lines of the story.
const KINDS := {All = [], Attacks = ["attack", "damage", "sneak", "downed"], Spells = ["spell", "save", "buff"], Healing = ["heal"]}
const HIGH := 236.0
var folded := false
var only := "All"
var text := RichTextLabel.new()
var _head := Label.new()
var _fold: Button
var _choices := {}
var _entries: Array = []
var _written: Array = []      ## the lines that stand there
var _box := PanelContainer.new()

func _init(hud_: Hud, name_: String) -> void:
	super(hud_, name_)
	var p := _box
	p.add_theme_stylebox_override("panel", Ui.box(Color(Ui.PANEL, .86), Ui.BORDER, 12, 8))
	add_child(p)
	var v := Ui.column(6)
	p.add_child(v)
	var row := Ui.row(5)
	_head = Ui.label("Log", 18, Ui.ACCENT, Ui.display())
	_head.size_flags_horizontal = SIZE_EXPAND_FILL
	row.add_child(_head)
	for k: String in KINDS:
		_choices[k] = Ui.button(k, "Log_" + k, _choose.bind(k), "small")
		row.add_child(_choices[k])
	_fold = Ui.button("", "LogFold", func() -> void:
		folded = not folded
		_lay(), "small", "Collapse combat log")
	row.add_child(_fold)
	v.add_child(row)
	text.name = "LogText"
	text.scroll_following = true
	text.focus_mode = FOCUS_ALL
	text.accessibility_name = "Log"
	text.custom_minimum_size = Vector2(390, HIGH - 50)
	text.add_theme_font_size_override("normal_font_size", 17)
	text.add_theme_color_override("default_color", Color("#D9CDB1"))
	text.add_theme_constant_override("line_separation", 2)
	v.add_child(text)
	_lay()
	_choose(only)

## Lies in the column of the story, or, with null, on its own at the right.
func stand_in(column: Control) -> void:
	var to: Control = column if column else hud.root
	if get_parent() == to: return
	get_parent().remove_child(self)
	if column: to.add_child(self)
	else:
		hud._place(self, PRESET_TOP_RIGHT, Vector2(-14, 14))
		hud.root.move_child(self, hud.dock.get_index())

func _choose(k: String) -> void:
	only = k
	for c: String in _choices:
		var b: Button = _choices[c]
		b.button_pressed = false
		for s: String in ["normal", "hover"]: b.add_theme_stylebox_override(s, Ui.box(Color("#4B381B") if c == k else Color("#181410") if s == "normal" else Color("#3A2B1D"), Ui.ACCENT if c == k or s == "hover" else Color("#4A3D2F"), 8))
		b.set_meta("on", c == k)
	_write()

func _lay() -> void:
	text.visible = not folded
	for b: Button in _choices.values(): b.visible = not folded
	_fold.icon = Ui.drawn("<path d='%s' fill='#EDE5D2'/>" % ("M9 5 L17 12 L9 19 Z" if folded else "M5 9 L19 9 L12 17 Z"))
	_fold.accessibility_name = "Expand combat log" if folded else "Collapse combat log"
	_fold.tooltip_text = _fold.accessibility_name
	reset_size.call_deferred()

func show_state(s: Dictionary) -> void:
	if s.get("arena") in ["", "room"]:      # a place of the campaign, or its room map
		visible = false
		return
	visible = not s.deployment_pending and not Clicks.list(s, "initiative_ties")
	var told: bool = s.get("world") is Dictionary
	text.custom_minimum_size.x = hud.story.wide - 20 if told else 390.0
	var now: Array = (s.world.log.map(func(t: String) -> Dictionary: return {kind = "story", text = t}) if told else []) + Clicks.list(s, "combat_log")
	if told: visible = now.size() > 0
	if now == _entries and text.get_total_character_count() > 0: return
	_entries = now
	_write()

func _write() -> void:
	var lines := _entries.filter(func(e: Dictionary) -> bool: return only == "All" or e.kind in KINDS[only])
	_head.text = "Log (%d)" % lines.size() if lines else "Log"
	var now := lines.map(func(e: Dictionary) -> String: return e.text)
	if _written and now.size() >= _written.size() and now.slice(0, _written.size()) == _written:      # only what is new: a long story has hundreds of lines
		if now.size() > _written.size(): text.add_text("\n" + "\n".join(now.slice(_written.size()).map(Metric.of)))
	else:      # not text.text = …: that does nothing if the fight before began with the same line, and its other lines would stay
		text.clear()
		text.add_text("\n".join(now.map(Metric.of)) if now else "No entries yet.")
	text.set_meta("original_text", "\n".join(now) if now else "No entries yet.")
	_written = now
