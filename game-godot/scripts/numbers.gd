class_name Numbers extends Control
## Numbers and words that rise from whoever was struck (DamageNumbers.tsx, lib/look.config.ts).
const LASTS := 1.15
const FADES := .35
var stage: Stage
var _all: Array[Dictionary] = []

func _init(stage_: Stage) -> void:
	stage = stage_
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)

func say(at: Vector3, text: String, colour: Color, big := false, below := "", lasts := LASTS) -> void:
	var l := Label.new()
	l.text = text + ("\n" + below if below else "")
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_override("font", Ui.display())
	l.add_theme_font_size_override("font_size", 40 if big else 30)
	l.add_theme_color_override("font_color", colour)
	l.add_theme_color_override("font_outline_color", Color("#0D0B0A"))
	l.add_theme_constant_override("outline_size", 9)
	l.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(l)
	var high := 0
	for n in _all: if n.at.distance_to(at) < .5 and n.age < .5: high += 1
	_all.append({label = l, at = at, age = 0.0, lasts = lasts, high = high, big = big})

func step(dt: float) -> void:
	for i in range(_all.size() - 1, -1, -1):
		var n := _all[i]
		n.age += dt
		if n.age >= n.lasts:
			n.label.queue_free()
			_all.remove_at(i)
			continue
		var t: float = n.age / n.lasts
		var l: Label = n.label
		var pop: float = 1 + .28 * sin(n.age / .14 * PI) if n.big and n.age < .14 else .85 + .15 * n.age / .09 if n.age < .09 else 1.0
		l.scale = Vector2.ONE * pop
		l.pivot_offset = l.size / 2
		l.position = stage.camera.unproject_position(n.at) - l.size / 2 - Vector2(0, 40 * (1 - pow(1 - t, 3)) + 30 * n.high)
		l.modulate.a = clampf((n.lasts - n.age) / FADES, 0, 1)
