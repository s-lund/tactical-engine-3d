class_name Defeat extends Part
## Every hero is down in a fight of the story: the fight can be given up, after one more question (app/page.tsx).  Nothing has to be answered; turns can go on.
var _sure := false

func show_state(s: Dictionary) -> void:
	var d: Variant = s.get("accept_defeat") if s.get("mode") == "combat" else null
	if not d is Dictionary: _sure = false
	build([d, _sure, s.get("save_id") != null] if d is Dictionary else null, _build.bind(s, d))

## A turn was ended instead.
func leave() -> void: _sure = false

func _turn(on: bool) -> void:
	_sure = on
	hud.keep_focus(show_state.bind(battle.state))
	hud.go_to("ConcedeCancel" if on else "Concede")

func _build(s: Dictionary, d: Dictionary) -> void:
	var p := PanelContainer.new()
	p.size_flags_horizontal = SIZE_SHRINK_CENTER
	p.add_theme_stylebox_override("panel", Ui.box(Color(Ui.PANEL, .98), Ui.THREAT, 18, 12))
	add_child(p)
	var v := Ui.column(12)
	p.add_child(v)
	var ask := "Every hero is down. You may keep ending turns, %sor concede this fight." % ("open Menu to load a save, " if s.get("save_id") else "")
	var l := Ui.words(d.confirmation if _sure else ask, 460, 18, Color("#E2D6BC"))
	l.accessibility_live = AccessibilityServer.LIVE_ASSERTIVE
	v.add_child(l)
	var line := Ui.row(10)
	v.add_child(line)
	if not _sure:
		line.add_child(waits(Ui.button(d.label, "Concede", _turn.bind(true), "rust")))
		return
	line.add_child(waits(Ui.button("Confirm", "ConcedeConfirm", func() -> void:
		_sure = false
		hud.act.emit({type = "accept_defeat", confirmed = true}), "rust")))
	line.add_child(waits(Ui.button("Cancel", "ConcedeCancel", _turn.bind(false))))
