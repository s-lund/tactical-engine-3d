class_name SiteMap extends VBoxContainer
## The map of a site: what is known of it, where the party is, where it can go with a click (SiteMap.tsx).  Paints the server's places and ways; works out no route.
const LEVELS := {"Upper floor" = "↑", "Visible upper storey" = "↑", "Above the drift" = "↑", "Lower floor" = "↓", "Below ground" = "↓", "Deep workings" = "↓"}
var map: Dictionary
var travels: Callable      ## the action of the place that was clicked
var by := {}      ## id -> place
var chosen := {}      ## the one the lines below are about
var busy := false
var board := Board.new()
var _large := false
var _name := Ui.label("", 18, Color("#E8C57B"), Ui.display())
var _level := Ui.label("", 15, Color("#D2C5AC"))
var _about: Label
var _held := ""

## high: how high the picture may get at most; then it is narrower than the lines below it.
func _init(map_: Dictionary, wide: float, travels_: Callable, large := false, high := INF) -> void:
	map = map_
	travels = travels_
	_large = large
	name = "SiteMapLarge" if large else "SiteMap"
	mouse_filter = MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 6)
	for n: Dictionary in map.nodes: by[n.id] = n
	var ratio: float = map.aspect_ratio if map.get("aspect_ratio") else 1.5
	board.of = self
	var across := minf(wide, high * ratio)
	board.custom_minimum_size = Vector2(across, across / ratio)
	board.size_flags_horizontal = SIZE_SHRINK_CENTER
	board.accessibility_name = "Site map"
	board.clip_contents = false
	add_child(board)
	var part: float = map.marker_size / 100.0 if map.get("marker_size") else .11 if large else .14
	for n: Dictionary in map.nodes:
		var m := Mark.new(self, n, maxf((28 if large or high == INF else 18) if map.get("marker_size") else 44, across * part))
		m.position = Vector2(n.x, n.y) / 100 * board.custom_minimum_size - m.size / 2
		board.add_child(m)
	var line := Ui.row(10)
	_name.size_flags_horizontal = SIZE_EXPAND_FILL
	line.add_child(_name)
	line.add_child(_level)
	add_child(line)
	_about = Ui.words("", wide, 16, Color("#D2C5AC"))
	_about.custom_minimum_size.y = 0 if large else 42      # room for two lines, so that nothing moves below the mouse
	_about.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	_about.accessibility_live = AccessibilityServer.LIVE_POLITE
	add_child(_about)
	var signs := Ui.words("◇ Known    ● Visited    ✓ Cleared    ┄ Blocked passage", wide, 14, Color("#A89B83"))
	signs.mouse_filter = MOUSE_FILTER_PASS
	signs.tooltip_text = "Cleared means visited with its encounter resolved. Loot and conversations may remain."
	add_child(signs)
	hold("")

## The place under the mouse or the keyboard, or else the one the party is at.
func hold(id: String) -> void:
	_held = id
	chosen = by.get(id, {})
	if chosen.is_empty(): for n: Dictionary in map.nodes: if n.current: chosen = n
	if chosen.is_empty() and map.nodes: chosen = map.nodes[0]
	_name.text = chosen.get("name", "")
	_level.text = chosen.get("level", "")
	_about.text = told(chosen, busy)
	board.queue_redraw()
	for m: Control in board.get_children(): m.queue_redraw()

## While somebody acts nobody travels; the places can still be looked at.
func wait(on: bool) -> void:
	if busy == on: return
	busy = on
	hold(_held)

func let(id: String) -> void: if _held == id: hold("")

static func told(n: Dictionary, busy_: bool) -> String:
	if n.is_empty(): return ""
	var r: String = "You are here" if n.current else ("Travel unavailable" if busy_ else "Click to travel") if n.get("travel_action") else n.travel_reason if n.get("travel_reason") else ""
	r += " · Cleared" if n.cleared else " · Visited" if n.visited else " · Layout known" if n.get("mapped") else " · Known"
	return r + (" · %s-deep water" % n.water if n.get("water") and n.water != "none" else "")

static func says(n: Dictionary) -> String: return "%s — %s%s, %s" % [n.name, "current location, " if n.current else "", "cleared" if n.cleared else "visited" if n.visited else "known", n.level]

## Pictures, what has been seen inside, and the ways.
class Board extends Control:
	var of: SiteMap
	var inside: Texture2D
	var outside: Texture2D
	func _ready() -> void:
		mouse_filter = MOUSE_FILTER_IGNORE
		inside = Ui.picture("maps", of.map.art)
		outside = Ui.asset(of.map.art_url) if of.map.get("art_url") else Ui.picture("maps", "village" if of.map.art == "village" else of.map.art + "-exterior")
	func _part(x: float, y: float, w: float, h: float, whole: Vector2) -> Rect2: return Rect2(Vector2(x, y) / 100 * whole, Vector2(w, h) / 100 * whole)
	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		draw_rect(r, Color("#171510"))
		if outside: draw_texture_rect(Ui.thumbnail(outside, size.x), r, false)
		if inside: for p: Dictionary in of.map.reveals: draw_texture_rect_region(inside, _part(p.x, p.y, p.width, p.height, size), _part(p.x, p.y, p.width, p.height, inside.get_size()))
		draw_rect(r, Color(0, 0, 0, .2))
		for e: Dictionary in of.map.edges:
			if not of.by.has(e.a) or not of.by.has(e.b): continue
			var a: Dictionary = of.by[e.a]
			var b: Dictionary = of.by[e.b]
			var way := PackedVector2Array([Vector2(a.x, a.y) / 100 * size])
			for v: Array in e.via: way.append(Vector2(v[0], v[1]) / 100 * size)
			way.append(Vector2(b.x, b.y) / 100 * size)
			var k := size.x / 470 * (.4 if of.map.get("art_url") else 1.0)      # the maps of the campaign are finer
			draw_polyline(way, Color("#17130E"), 6 * k, true)
			var colour := Color("#E49C67") if e.blocked else Color("#F8D993") if of.chosen.get("id") in [a.id, b.id] else Color("#D3C3A0")
			for i in way.size() - 1:
				if e.blocked: draw_dashed_line(way[i], way[i + 1], colour, 2.4 * k, 7 * k)
				else: draw_line(way[i], way[i + 1], colour, 2.4 * k, true)
			if not of.map.get("art_url"): for i in range(1, way.size() - 1):
				var door := Rect2(way[i] - Vector2(7, 6.5) * k, Vector2(14, 13) * k)
				draw_rect(door, Color("#211A10"))
				draw_rect(door, Color("#F8D993"), false, 1.6 * k)
		draw_rect(r, Color("#5A4A38"), false, 1)

## One place on the map.
class Mark extends Button:
	var of: SiteMap
	var n: Dictionary
	var _picture: Texture2D
	func _init(of_: SiteMap, n_: Dictionary, wide: float) -> void:
		of = of_
		n = n_
		name = ("%s_%s" % ["Place" if not of._large else "LargePlace", n.id]).validate_node_name()
		accessibility_name = SiteMap.says(n)
		set_meta("group", "site map")
		set_meta("goes", n.travel_action if n.get("travel_action") else "")
		size = Vector2(wide, wide / 1.15)
		for k: String in ["normal", "hover", "pressed", "disabled"]: add_theme_stylebox_override(k, StyleBoxEmpty.new())
		mouse_default_cursor_shape = CURSOR_POINTING_HAND if n.get("travel_action") else CURSOR_ARROW
		var own: bool = n.get("mapped", false) and of.map.art == "mill"
		_picture = Ui.picture("maps", "unexplored-hollow") if n.art_source == "unknown" else Ui.thumbnail(Ui.asset(n.image_url), wide) if n.get("image_url") else Ui.picture("places", n.art) if own and n.get("art") else null
		mouse_entered.connect(of.hold.bind(n.id))
		mouse_exited.connect(of.let.bind(n.id))
		focus_entered.connect(of.hold.bind(n.id))
		focus_exited.connect(of.let.bind(n.id))
		pressed.connect(func() -> void: if n.get("travel_action") and not of.busy: of.travels.call(n.travel_action))
	## The arrows go from place to place in the order of the list, so that every one is reached wherever it lies.
	func _gui_input(e: InputEvent) -> void:
		var way := 1 if e.is_action_pressed("ui_right", true) or e.is_action_pressed("ui_down", true) else -1 if e.is_action_pressed("ui_left", true) or e.is_action_pressed("ui_up", true) else 0
		if way == 0: return
		var all := get_parent().get_children()
		(all[posmod(get_index() + way, all.size())] as Control).grab_focus()
		accept_event()
	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		var on: bool = of.chosen.get("id") == n.id
		draw_rect(r.grow(5 if on else 3), Color(.98, .75, .14, .3) if on else Color(0, 0, 0, .45))
		draw_rect(r, Color("#1C1917"))
		var bright := Color(1.25, 1.25, 1.25)
		if _picture:      # as wide or as high as it has to be to fill the frame
			var whole := _picture.get_size()
			var k := minf(whole.x / size.x, whole.y / size.y)
			draw_texture_rect_region(_picture, r, Rect2((whole - size * k) / 2, size * k), Color.WHITE if n.art_source == "unknown" else bright)
		else:
			var t: Texture2D = of.board.inside if n.art_source == "interior" else of.board.outside
			var cut := Vector2(n.art_width, n.art_height)
			if of.map.get("art_url"):      # a whole quarter of a town on so few pixels would be noise: only the place itself
				cut *= minf(1, 10 / cut.x)
				t = Ui.thumbnail(t, size.x * 100 / cut.x)
			if t: draw_texture_rect_region(t, r, Rect2((Vector2(n.art_x, n.art_y) - cut / 2) / 100 * t.get_size(), cut / 100 * t.get_size()), bright)
		draw_rect(r, Color("#FBBF24") if n.current else Color("#FEF3C7") if on else Color("#8DA995") if n.cleared else Color("#A8997D"), false, 2)
		if not n.level in ["Ground", "Interior unknown"]:
			draw_rect(Rect2(0, -9, 18, 18), Color(.05, .045, .04, .95))
			Ui.write(self, LEVELS.get(n.level, "↔"), Vector2(0, -10), 18, 15, Color("#FEF3C7"), Ui.strong(), true)
		if n.visited:
			var c := size - Vector2(1, 1)
			draw_circle(c, 10, Color("#292524"), true, -1, true)
			draw_circle(c, 8.6, Color("#A7F3D0") if n.cleared else Color("#E7E5E4"), true, -1, true)
			if n.cleared: draw_polyline([c + Vector2(-4, 0), c + Vector2(-1, 3.4), c + Vector2(4.4, -3.6)], Color("#022C22"), 2.2, true)
			else: draw_circle(c, 3.6, Color("#1C1917"), true, -1, true)
