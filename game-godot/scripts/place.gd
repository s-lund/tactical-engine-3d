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
var _people: Array[Dictionary] = []      ## who is there, over the picture (campaign): {name, picture}
var _told: Control      ## what lies over the lower part of the picture
var _tags := Ui.row(8, true)      ## what is said in the upper corner of the picture of a region
var _tagged: Array = []

func _init() -> void:
	name = "Place"
	visible = false
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)
	resized.connect(queue_redraw)
	add_child(_tags)

func show_state(s: Dictionary) -> void:
	var w: Dictionary = s.world if s.get("world") is Dictionary else {}
	var url: Variant = Region.of(s.campaign).get("scene_url", s.campaign.scene.get("background_url")) if s.has("campaign") else null
	var key: String = url if url is String else w.location_art if w.get("location_art") is String else ""
	_dark = w.get("dark_without_light", false)
	if not s.has("campaign"): guests([], null)
	if key != _key:
		_was = _now if visible else null
		_now = Ui.asset(url) if url else Ui.picture("places", key)
		_key = key
		_new = 1.0 if Settings.calm or _was == null else 0.0
	queue_redraw()

func step(dt: float) -> void:
	if not visible or _new >= 1: return
	_new = minf(1, _new + dt * 3)
	queue_redraw()

## Those who are at a place of the campaign (DistrictScene.tsx), above what is told there.
func portraits(scene: Dictionary, told: Control) -> void:
	guests(scene.portraits.keys().map(func(id: String) -> Dictionary: return {name = scene.portrait_names.get(id, District.plain(id)), picture = Ui.asset(scene.portraits[id])}), told)

## rows: {name, picture}.  tags: [text, colours], in the upper corner.
func guests(rows: Array, told: Control, tags: Array = []) -> void:
	_told = told
	_people.assign(rows)
	if tags != _tagged:
		_tagged = tags
		Ui.clear(_tags)
		for t: Array in tags: _tags.add_child(Ui.chip(t[0], t[1], 16))
	accessibility_name = ", ".join(_people.map(func(p: Dictionary) -> String: return p.name))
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
	_tags.position = r.position + Vector2(14, 12)
	var tw := maxf(0, r.size.x - 28)
	if not is_equal_approx(_tags.custom_minimum_size.x, tw):
		_tags.custom_minimum_size.x = tw
		_tags.size.x = tw
	if _people.is_empty(): return
	var low := minf(r.end.y, _told.global_position.y - global_position.y if _told and _told.is_visible_in_tree() else INF) - 14
	var x := r.position.x + 18
	for p in _people:
		var name_ := TextParagraph.new()      # a title and a name take two lines
		name_.width = 112
		name_.alignment = HORIZONTAL_ALIGNMENT_CENTER
		name_.max_lines_visible = 2
		name_.add_string(p.name, Ui.strong(), 16)
		var high := name_.get_size().y + 4
		var f := Rect2(x, low - 160 - high, 120, 160)
		draw_rect(f.grow(5), Color(0, 0, 0, .35))
		if p.picture: Entry.draw_portrait(self, p.picture, f)
		draw_rect(f, Color("#A8916A"), false, 1)
		draw_rect(Rect2(f.position.x, f.end.y, f.size.x, high), Color(.05, .045, .04, .92))
		name_.draw(get_canvas_item(), Vector2(f.position.x + 4, f.end.y + 2), Color("#F0E0BC"))
		x += 134
