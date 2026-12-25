class_name Clicks
## What a click on a tile means: map-visualizer/lib/arena-pointer.ts, line by line, so that both versions send the same choices.
## Works only with the lists of the server.  Answer: {action} to send (after {first}, if there is one), {inspect: id} to look at somebody, {say: text}, or {}.

static func has(list: Variant, x: int, y: int) -> bool:
	if list is Array:
		for t: Dictionary in list: if t.x == x and t.y == y: return true
	return false

static func targets(s: Dictionary) -> Dictionary:
	var r := {}
	for a: Dictionary in s.get("attackable_unit_ids", []): r[a.unit_id] = a
	return r

static func unit_on(s: Dictionary, x: int, y: int, wanted := {}) -> Dictionary:
	var first := {}
	for u: Dictionary in s.units:
		if x < u.position.x or y < u.position.y or x >= u.position.x + u.get("footprint_w", 1) or y >= u.position.y + u.get("footprint_h", 1): continue
		if wanted.has(u.id): return u
		if first.is_empty(): first = u
	return first

static func option(s: Dictionary, id: Variant) -> Dictionary:
	for a: Dictionary in s.get("combat_actions", []): if a.id == id: return a
	return {}

static func tile(s: Dictionary, x: int, y: int) -> Dictionary:
	var foes := targets(s)
	var armed: Variant = s.get("armed_action_id")
	var placing: bool = s.deployment_pending
	var on := unit_on(s, x, y, foes if armed and not placing else {})
	var me: Variant = s.get("selected_unit_id")
	var to := {x = x, y = y}
	if placing:
		if me and has(s.deployment_targets, x, y): return {action = {type = "deploy", unit_id = me, target = to}}
		if on.get("controller") == "player": return {action = {type = "deselect"} if on.id == me else {type = "select", unit_id = on.id}}
		return {}
	var how := option(s, armed)
	if armed and me and how.get("target_filter") == "area":
		if armed == "sleep" and s.get("area_target") and on and foes.has(on.id): return {action = {type = "cast", unit_id = me, ability_id = armed, target_id = on.id}}
		if has(s.get("area_aim_tiles"), x, y): return {action = {type = "cast", unit_id = me, ability_id = armed, target = to}}
		return {}
	var use := func(id: String) -> Dictionary:
		if how.get("group") == "attack": return {action = {type = "attack", unit_id = me, target_id = id, attack_id = armed}}
		return {action = {type = "cast", unit_id = me, ability_id = armed, target_id = id}}
	var disarm := {action = {type = "arm", unit_id = me, action_id = null}} if me and armed else {}
	if on and me and on.id == me:
		if armed and foes.has(me): return use.call(me)
		return {first = disarm.get("action"), action = {type = "deselect"}}
	if on.get("controller") == "player":
		if armed and foes.has(on.id) and me: return use.call(on.id)
		if s.initiative_order and on.id != s.active_unit_id: return {inspect = on.id}
		return {action = {type = "select", unit_id = on.id}}
	if armed:
		if on and foes.has(on.id) and me: return use.call(on.id)
		if on.is_empty() and has(s.get("ability_tiles"), x, y) and me: return {action = {type = "cast", unit_id = me, ability_id = armed, target = to}}
		if has(s.reachable_tiles, x, y): return {say = "Choose a target, or click empty ground to cancel."}
		return disarm if on.is_empty() else {}
	if on.get("controller") == "ai":
		var can: bool = s.combat_actions.any(func(a: Dictionary) -> bool: return a.group == "attack" and a.enabled)
		if me and foes.has(on.id) and can: return {action = {type = "attack", unit_id = me, target_id = on.id}}
		return {inspect = on.id}
	if has(s.reachable_tiles, x, y) and me: return {action = {type = "move", unit_id = me, target = to}}
	return {}

## A button of the action bar (BattleHUD.tsx, page.tsx).
static func button(s: Dictionary, a: Dictionary) -> Dictionary:
	var me: Variant = s.get("selected_unit_id")
	if me == null or not a.get("enabled", true): return {}
	if a.group == "attack" or a.group == "spell":
		if a.group == "spell" and (a.id == "thaumaturgy" or a.get("target_filter") in ["none", "self"]): return {type = "cast", unit_id = me, ability_id = a.id}
		return {type = "arm", unit_id = me, action_id = null if s.get("armed_action_id") == a.id else a.id}
	return {type = a.group, unit_id = me}
