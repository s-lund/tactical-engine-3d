class_name Corner extends Part
## Top left: what is being played, sound, less movement, help and the way to the menu (AudioControls.tsx, HelpOverlay.tsx), and whom the player is looking at (the inspector); all as in BattleHUD.tsx.
var _tools: Part
var _who: Part
var _goods: Part      ## light and supplies during a fight of the campaign
var _region: Part      ## a fight that belongs to a region: what it is and the way out of it
var _unpacked := false
var _more: Part      ## volumes
var _below := Control.new()      ## room for a long order of turns
var open := false
var _mute: Button
var _gear: Button

func _init(hud_: Hud, name_: String) -> void:
	super(hud_, name_)
	var v := Ui.column(6)
	add_child(v)
	_tools = Part.new(hud, "Tools")
	_more = Part.new(hud, "Volumes", "Audio and motion preferences")
	_goods = Part.new(hud, "BattleSupplies", "Light & supplies")
	_region = Part.new(hud, "RegionFight", "Regional encounter status")
	_who = Part.new(hud, "Inspector")
	_below.mouse_filter = MOUSE_FILTER_IGNORE
	for p: Part in [_tools, _more, _region, _goods, _who]:
		p.size_flags_horizontal = SIZE_SHRINK_BEGIN
		v.add_child(p)
		if p == _tools: v.add_child(_below)
	visible = true

func show_state(s: Dictionary) -> void:
	visible = s.get("mode") != "explore" and s.get("arena") != "room"
	var told: bool = s.get("world") is Dictionary or s.get("arena") in ["quiet_cast", "object_round"]      # no way to the menu from here
	_tools.build([title(s), told], _build_tools.bind(title(s), told))
	_show_volumes()
	var goods := Clicks.list(s.campaign, "services") if s.get("arena") == "combat" else []
	_goods.build([goods, _unpacked, hud.root.size.y] if goods else null, _build_goods.bind(goods))
	var far: Variant = s.campaign.get("regional_arcs") if s.get("arena") == "combat" else null
	var duel: Variant = far.get("active_combat") if far is Dictionary else null
	_region.build([duel, s.get("underwater"), s.get("underwater_depth_feet")] if duel is Dictionary else null, func() -> void: Region.fight(_region, duel, s))
	var u := Clicks.unit(s, battle.inspected) if battle.inspected else {}
	var f: Figure = battle.figures.get(u.get("id", ""))
	_who.build([u, f.hp if f else 0] if u and not s.deployment_pending else null, _inspect.bind(u, f))

## Goes below the order of turns where that is so long that both would meet.
func step() -> void:
	var meets: bool = hud.order.visible and hud.top.position.x < position.x + 430
	_below.visible = meets
	_below.custom_minimum_size.y = maxf(0, hud.top.position.y + hud.order.size.y - position.y - _tools.size.y - 4) if meets else 0.0

## As app/page.tsx names it.
static func title(s: Dictionary) -> String:
	if s.has("campaign"): return "Blackmarsh"
	if not s.get("world") is Dictionary: return "Player team sandbox"
	return s.world.title if s.world.get("title") else "Adventure"

func _build_tools(title_: String, told: bool) -> void:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Ui.box(Ui.PANEL, Ui.BORDER, 9, 8))
	var all := Ui.column(6)
	p.add_child(all)
	var t := Ui.words(title_, 208, 18, Color("#E2D6BC"))
	t.name = "Title"
	t.add_theme_font_override("font", Ui.display())
	all.add_child(t)
	var row := Ui.row(6)
	all.add_child(row)
	_mute = Ui.button("", "Mute", func() -> void:
		Settings.muted = not Settings.muted
		Settings.write()
		_paint_mute(), "small")
	_mute.custom_minimum_size = Vector2(38, 34)
	_mute.draw.connect(_draw_mute)
	row.add_child(_mute)
	_gear = Ui.button("⚙", "Sound", func() -> void: volumes(not open), "small", "Audio and motion settings")
	_gear.tooltip_text = "Audio & motion settings"
	_gear.custom_minimum_size = Vector2(38, 34)
	row.add_child(_gear)
	var help := Ui.button("?", "Help", func() -> void: hud.help.open(), "small", "Combat help and shortcuts")
	help.tooltip_text = "Combat help & shortcuts"
	help.custom_minimum_size = Vector2(38, 34)
	row.add_child(help)
	if told:      # the way to the menu lies in the column of the story, or there is none in the middle of a cast
		_tools.add_child(p)
		_paint_mute()
		return
	var gap := Control.new()
	gap.size_flags_horizontal = SIZE_EXPAND_FILL
	gap.mouse_filter = MOUSE_FILTER_IGNORE
	row.add_child(gap)
	var menu := Ui.button("Menu", "Menu", func() -> void: if not battle.acting or battle.stuck: hud.menu.emit(), "small")      # like the browser version: not while something moves
	menu.custom_minimum_size.y = 34
	row.add_child(menu)
	_tools.add_child(p)
	_paint_mute()

func _build_goods(all: Array) -> void:
	var fold := Ui.fold("Light & supplies", "FoldGoods", _unpacked, func() -> void:
		_unpacked = not _unpacked
		hud.keep_focus(show_state.bind(battle.state)))
	fold.custom_minimum_size.x = 226
	var v := Ui.column(6)
	_goods.add_child(v)
	v.add_child(fold)
	if not _unpacked: return
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", Ui.box(Ui.PANEL, Ui.BORDER, 9, 8))
	v.add_child(p)
	var list := ScrollContainer.new()
	list.name = "GoodsList"
	list.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	list.follow_focus = hud.by_keyboard
	var col := Ui.column(5)
	for x: Dictionary in all: col.add_child(Camp.line(_goods, "Serve_" + x.id, x.label, x.enabled, func() -> void: hud.act.emit({type = "intent", intent = x.intent}), 330, "goods", x.get("reason"), Ui.picture("icons", x.get("icon"))))
	list.add_child(col)
	p.add_child(list)
	var fit := func() -> void: if is_instance_valid(list): list.custom_minimum_size = Vector2(344, minf(col.get_combined_minimum_size().y, hud.root.size.y * .45))
	col.minimum_size_changed.connect(fit)
	fit.call_deferred()

func _paint_mute() -> void:
	_mute.accessibility_name = "Unmute audio" if Settings.muted else "Mute audio"
	_mute.tooltip_text = "Unmute soundscape" if Settings.muted else "Mute soundscape"
	_mute.queue_redraw()

func _draw_mute() -> void:
	var c := _mute.size / 2 - Vector2(10, 10)
	var k := Color("#E08A68") if Settings.muted else Ui.TEXT
	_mute.draw_polyline([c + Vector2(3, 8), c + Vector2(6, 8), c + Vector2(10, 4.5), c + Vector2(10, 15.5), c + Vector2(6, 12), c + Vector2(3, 12), c + Vector2(3, 8)], k, 1.7, true)
	if Settings.muted:
		_mute.draw_line(c + Vector2(13, 7), c + Vector2(17, 13), k, 1.7, true)
		_mute.draw_line(c + Vector2(17, 7), c + Vector2(13, 13), k, 1.7, true)
		return
	_mute.draw_arc(c + Vector2(10.5, 10), 4.4, -.8, .8, 12, k, 1.7, true)
	_mute.draw_arc(c + Vector2(10.5, 10), 7.6, -.8, .8, 12, k, 1.7, true)

func volumes(on: bool) -> void:
	open = on
	_show_volumes()
	if on: hud.go_to("Volume_all")
	elif _gear: _gear.grab_focus(not _gear.has_focus(true) and not hud.by_keyboard)

func _show_volumes() -> void: _more.build(["volumes"] if open else null, _build_volumes)

func _build_volumes() -> void:
	var p := PanelContainer.new()
	_more.add_child(p)
	var v := Ui.column(8)
	p.add_child(v)
	var head := Ui.row(10)
	var t := Ui.label("Sound & Motion", 19, Ui.ACCENT, Ui.display())
	t.size_flags_horizontal = SIZE_EXPAND_FILL
	head.add_child(t)
	head.add_child(Ui.close_button("CloseSound", volumes.bind(false), "Close audio settings"))
	v.add_child(head)
	for r: Array in [["Master", "all"], ["Combat SFX", "effects"], ["Ambience", "around"]]:
		var now: float = {all = Settings.all, effects = Settings.effects, around = Settings.around}[r[1]]
		var line := Ui.row(8)
		var l := Ui.label(r[0], 17)
		l.size_flags_horizontal = SIZE_EXPAND_FILL
		line.add_child(l)
		var n := Ui.label("%d%%" % roundi(now * 100), 17, Ui.SOFT)
		line.add_child(n)
		v.add_child(line)
		var h := HSlider.new()
		h.name = "Volume_" + r[1]
		h.accessibility_name = r[0]
		h.max_value = 100
		h.step = 1
		h.custom_minimum_size = Vector2(250, 20)
		h.set_value_no_signal(roundf(now * 100))
		h.value_changed.connect(func(x: float) -> void:
			match r[1]:
				"all": Settings.all = x / 100
				"effects": Settings.effects = x / 100
				"around": Settings.around = x / 100
			n.text = "%d%%" % roundi(x)
			Settings.write())
		v.add_child(h)
	v.add_child(calm_switch("Reduce motion", "Calm"))

static func calm_switch(text: String, name_: String) -> CheckBox:
	var c := CheckBox.new()
	c.name = name_
	c.text = text
	c.accessibility_name = text
	c.button_pressed = Settings.calm
	c.add_theme_font_size_override("font_size", 17)
	for k: String in ["normal", "hover", "pressed", "hover_pressed"]: c.add_theme_stylebox_override(k, StyleBoxEmpty.new())
	c.toggled.connect(func(on: bool) -> void:
		Settings.calm = on
		Settings.write())
	return c

func _inspect(u: Dictionary, f: Figure) -> void:
	var p := PanelContainer.new()
	_who.add_child(p)
	var row := Ui.row(12)
	p.add_child(row)
	var pic := Ui.picture("portraits", u.kind)
	if pic:
		var t := TextureRect.new()
		t.texture = pic
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		t.custom_minimum_size = Vector2(66, 88)
		t.size_flags_vertical = SIZE_SHRINK_BEGIN
		row.add_child(t)
	var v := Ui.column(3)
	row.add_child(v)
	v.add_child(Ui.words("Inspecting " + u.name, 250, 19, Ui.TEXT))
	v.add_child(Ui.label("HP %d / %d" % [f.hp if f else int(u.hp), u.hp_max], 17, Color("#D9CDB1"), Ui.strong()))
	if u.get("hp_max_reduction"): v.add_child(Vitals.loss(u.hp_max_reduction))
	if Clicks.list(u, "effects"): v.add_child(Vitals.effects(u.effects, 250))
	v.add_child(Ui.words("Left-click in range to attack · Right-click any creature to inspect." if u.controller == "ai" else "Right-click empty ground to dismiss.", 250, 15, Color("#B0A287")))
