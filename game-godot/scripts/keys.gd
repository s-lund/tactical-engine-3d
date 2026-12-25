class_name Keys
## The keyboard on the battle map: map-visualizer/lib/arena-focus.ts and arena-keyboard.ts, line by line.  tests/same_choices.mjs compares both.
## Arrows and brackets go from one place the server allows to the next, Enter does what a click on it would do.  Nothing here decides what is allowed.
## A place: {x, y} for a tile, {id} for somebody.  A focus: {about, at}: the place, and the situation it belongs to; in another situation it counts no longer.

const WORDS := {deploy = "Place", area = "Aim", target = "Target"}

## What can be chosen now, always in the same order: tiles by rows, then people.  Whoever stands on several tiles counts once.
## height: while one is chosen for flying, the tiles that can be reached at this height; the browser version has no way there with the keyboard.
static func stops(s: Dictionary, height: Variant = null) -> Dictionary:
	if s.is_empty(): return {mode = "none", about = "", list = []}
	var about := func(mode: String) -> String: return "|".join([s.get("session_instance"), s.get("mode"), s.get("active_unit_id"), s.get("selected_unit_id"), mode, s.get("armed_action_id")].map(func(v: Variant) -> String: return v if v is String else ""))
	if s.deployment_pending: return {mode = "deploy", about = about.call("deploy"), list = _tiles(Clicks.list(s, "deployment_targets"), {})}
	var who: Array = []
	var covered := {}
	for id: String in Clicks.targets(s):
		var u := Clicks.unit(s, id)
		if u.is_empty(): continue
		who.append(u)
		for t: Dictionary in Battle.tiles_of(u): covered[Vector2i(t.x, t.y)] = true
	who.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.position.y < b.position.y if a.position.y != b.position.y else a.position.x < b.position.x if a.position.x != b.position.x else a.id < b.id)
	var mode := "move"
	var tiles := Clicks.list(s, "reachable_tiles") + Clicks.list(s, "strike_tiles")
	if s.get("armed_action_id"):
		mode = "area" if Clicks.armed(s).get("target_filter") == "area" else "target"
		tiles = Clicks.list(s, "area_aim_tiles" if mode == "area" else "ability_tiles")
	elif height != null and Clicks.list(s, "flight_moves"): tiles = s.flight_moves.filter(func(m: Dictionary) -> bool: return m.height_feet == height)
	return {mode = mode, about = about.call(mode), list = _tiles(tiles, covered) + who.map(func(u: Dictionary) -> Dictionary: return {id = u.id})}

static func _tiles(from: Array, without: Dictionary) -> Array:
	var seen := without.duplicate()
	var r := []
	for t: Dictionary in from:
		var p := Vector2i(int(t.x), int(t.y))
		if seen.has(p): continue
		seen[p] = true
		r.append({x = p.x, y = p.y})
	r.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.y < b.y if a.y != b.y else a.x < b.x)
	return r

## The focus, if it still counts, or {}.
static func still(focus: Dictionary, now: Dictionary) -> Dictionary: return focus if focus and focus.about == now.about and focus.at in now.list else {}

static func next(focus: Dictionary, s: Dictionary, way: int, height: Variant = null) -> Dictionary:
	var now := stops(s, height)
	var n: int = now.list.size()
	if n == 0: return {}
	focus = still(focus, now)
	return {about = now.about, at = now.list[posmod(now.list.find(focus.at) + way, n) if focus else 0 if way > 0 else n - 1]}

## "next", "previous", "activate" or "".
static func command(e: InputEventKey) -> String:
	if e.ctrl_pressed or e.alt_pressed or e.meta_pressed: return ""
	if e.keycode in [KEY_RIGHT, KEY_DOWN, KEY_BRACKETRIGHT] or e.unicode == 93: return "next"      # brackets by the letter too: on many keyboards they are typed with another key
	if e.keycode in [KEY_LEFT, KEY_UP, KEY_BRACKETLEFT] or e.unicode == 91: return "previous"
	return "activate" if e.keycode in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE] else ""

## What a key does.  quiet: somebody is acting, or a question is open.  Answer: {used: the key belongs to the map, focus, tile: to be clicked}
static func press(e: InputEventKey, focus: Dictionary, s: Dictionary, quiet: bool, height: Variant = null) -> Dictionary:
	var what := command(e)
	focus = still(focus, stops(s, height))
	if what == "": return {used = false, focus = focus}
	if e.echo or quiet or s.is_empty(): return {used = true, focus = focus}
	if what == "activate":
		var t := tile_of(s, focus)
		return {used = t.x >= 0, focus = focus, tile = t}
	return {used = true, focus = next(focus, s, 1 if what == "next" else -1, height)}

## The tile a click would go to; for somebody large the first of theirs.
static func tile_of(s: Dictionary, focus: Dictionary) -> Vector2i:
	if focus.is_empty(): return Vector2i(-1, -1)
	if focus.at.has("x"): return Vector2i(focus.at.x, focus.at.y)
	var u := Clicks.unit(s, focus.at.id)
	return Vector2i(int(u.position.x), int(u.position.y)) if u else Vector2i(-1, -1)

## What the focus is on, if the party sees it: {unit, tile, span, label}, or {}.
static func seen(s: Dictionary, focus: Dictionary) -> Dictionary:
	if focus.is_empty(): return {}
	var fog: bool = s.get("visible_tiles") is Array
	var at := tile_of(s, focus)
	if focus.at.has("x"): return {} if fog and not Clicks.has(s.visible_tiles, at.x, at.y) else {unit = false, tile = at, span = Vector2i.ONE, label = "Tile (%d, %d)" % [at.x, at.y]}
	var u := Clicks.unit(s, focus.at.id)
	if u.is_empty() or u.get("concealed", false) or (fog and not Battle.tiles_of(u).any(func(t: Dictionary) -> bool: return Clicks.has(s.visible_tiles, t.x, t.y))): return {}
	return {unit = true, tile = at, span = Vector2i(u.get("footprint_w", 1), u.get("footprint_h", 1)), label = u.name if u.name else u.id}

static func told(s: Dictionary, focus: Dictionary, mode: String) -> String:
	var t := seen(s, focus)
	if t.is_empty(): return ""
	return {deploy = "Deploy focus: ", area = "Area aim: ", target = "Target focus: ", move = "Target focus: " if t.unit else "Move focus: "}.get(mode, "") + t.label

static func hint(mode: String) -> String: return "←/→ or [/] Cycle · Enter %s · Q/E Rotate · Esc %s" % [WORDS.get(mode, "Select"), "Cancel" if mode in ["target", "area"] else "Clear"]
