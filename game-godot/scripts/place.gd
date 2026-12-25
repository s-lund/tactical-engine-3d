class_name Place extends Control
## The painted picture of the place the party is at, while there is no fight (LocationViewport.tsx): almost black where nobody carries a light.
const LEFT := 124.0      ## room for the portraits
const BELOW := 176.0      ## and for what is told below the picture
const EDGE := 14.0
var right := 500.0      ## room for the story
var _now: Texture2D
var _was: Texture2D
var _key := ""
var _dark := false
var _new := 1.0      ## how much of the new picture is there already

func _init() -> void:
	name = "Place"
	visible = false
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)
	resized.connect(queue_redraw)

func show_state(s: Dictionary) -> void:
	var w: Dictionary = s.world
	var key: String = w.location_art if w.get("location_art") is String else ""
	_dark = w.get("dark_without_light", false)
	if key != _key:
		_was = _now if visible else null
		_now = Ui.picture("places", key)
		_key = key
		_new = 1.0 if Settings.calm or _was == null else 0.0
	queue_redraw()

func step(dt: float) -> void:
	if not visible or _new >= 1: return
	_new = minf(1, _new + dt * 3)
	queue_redraw()

## Where the picture is.
func frame() -> Rect2:
	var room := Vector2(size.x - LEFT - right - EDGE, size.y - 2 * EDGE - BELOW)
	var of := _now.get_size() if _now else Vector2(3, 2)
	var k := minf(room.x / of.x, room.y / of.y)
	return Rect2(Vector2(LEFT + (room.x - of.x * k) / 2, EDGE), of * k)

func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("#0E0D0C"))
	var r := frame()
	var light := .15 if _dark else 1.0
	if _was and _new < 1: draw_texture_rect(_was, r, false, Color(light, light, light))
	if _now: draw_texture_rect(_now, r, false, Color(light, light, light, _new))
	draw_rect(r, Color("#4A3D2F"), false, 1)
