class_name Record extends Part
## What has happened, in the words of the server (CombatLogPanel.tsx).  Can be folded, and can show one kind of line only.
const KINDS := {All = [], Attacks = ["attack", "damage", "sneak", "downed"], Spells = ["spell", "save", "buff"], Healing = ["heal"]}
const HIGH := 236.0
var folded := false
var only := "All"
var text := RichTextLabel.new()
var _head := Label.new()
var _fold: Button
var _choices := {}
var _entries: Array = []

func _init(hud_: Hud, name_: String) -> void:
	super(hud_, name_)
	var p := PanelContainer.new()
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
	visible = not s.deployment_pending and not Clicks.list(s, "initiative_ties")
	var now := Clicks.list(s, "combat_log")
	if now == _entries and text.text != "": return
	_entries = now
	_write()

func _write() -> void:
	var lines := _entries.filter(func(e: Dictionary) -> bool: return only == "All" or e.kind in KINDS[only])
	_head.text = "Log (%d)" % lines.size() if lines else "Log"
	text.text = "\n".join(lines.slice(-200).map(func(e: Dictionary) -> String: return e.text)) if lines else "No entries yet."
