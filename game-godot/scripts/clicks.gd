class_name Clicks
## What a click, a key or a button means, line by line from the browser version, so that both versions send the same choices:
## tiles from map-visualizer/lib/arena-pointer.ts, right click and portraits from app/hooks/useArenaInput.ts, buttons from app/page.tsx.  tests/same_choices.mjs compares them.
## Works only with the lists of the server.
## Answer for a place or a portrait: {action} to send (after {first}, if there is one), {inspect: id} to look at somebody or {inspect: null} to stop that, {say: text}, or {}.
## Answer for a button: the action, or {} if there is nothing to send.

## A choice in the story, or one about equipment.
static func world(id: String) -> Dictionary: return {type = "world", action_id = id}

static func has(tiles: Variant, x: int, y: int) -> bool:
	if tiles is Array:
		for t: Dictionary in tiles: if t.x == x and t.y == y: return true
	return false

static func list(s: Dictionary, what: String) -> Array: return s[what] if s.get(what) is Array else []

static func targets(s: Dictionary) -> Dictionary:
	var r := {}
	for a: Dictionary in list(s, "attackable_unit_ids"): r[a.unit_id] = a
	return r

static func unit(s: Dictionary, id: Variant) -> Dictionary:
	if id != null: for u: Dictionary in s.units: if u.id == id: return u
	return {}

static func me(s: Dictionary) -> Dictionary: return unit(s, s.get("selected_unit_id"))

static func unit_on(s: Dictionary, x: int, y: int, wanted := {}) -> Dictionary:
	var first := {}
	for u: Dictionary in s.units:
		if x < u.position.x or y < u.position.y or x >= u.position.x + u.get("footprint_w", 1) or y >= u.position.y + u.get("footprint_h", 1): continue
		if wanted.has(u.id): return u
		if first.is_empty(): first = u
	return first

static func option(s: Dictionary, id: Variant) -> Dictionary:
	if id != null: for a: Dictionary in list(s, "combat_actions"): if a.id == id: return a
	return {}

static func armed(s: Dictionary) -> Dictionary: return option(s, s.get("armed_action_id"))

# ---------------------------------------------------------------- places
## height: the height in feet chosen for flying, or null.
static func tile(s: Dictionary, x: int, y: int, height: Variant = null) -> Dictionary:
	if s.get("arena") == "room": return {walk = {x = x, y = y}} if has(s.reachable_tiles, x, y) else {}
	var foes := targets(s)
	var ready_: Variant = s.get("armed_action_id")
	var placing: bool = s.deployment_pending
	var on := unit_on(s, x, y, foes if ready_ and not placing else {})
	var who: Variant = s.get("selected_unit_id")
	var to := {x = x, y = y}
	if placing:
		if who and has(s.deployment_targets, x, y): return {action = {type = "deploy", unit_id = who, target = to}}
		if on.get("controller") == "player": return {action = {type = "deselect"} if on.id == who else {type = "select", unit_id = on.id}}
		return {}
	if not ready_ and height != null and who:
		for m: Dictionary in list(s, "flight_moves"): if m.x == x and m.y == y and m.height_feet == height: return {inspect = null, action = fly(s, m)}
	var how := option(s, ready_)
	if ready_ and who and how.get("target_filter") == "area":
		if ready_ == "sleep" and s.get("area_target") and on and foes.has(on.id): return {action = {type = "cast", unit_id = who, ability_id = ready_, target_id = on.id}}
		if has(s.get("area_aim_tiles"), x, y): return {action = {type = "cast", unit_id = who, ability_id = ready_, target = to}}
		return {}
	var use := func(id: String) -> Dictionary:
		if how.get("group") == "attack": return {inspect = null, action = {type = "attack", unit_id = who, target_id = id, attack_id = ready_}}
		return {inspect = null, action = {type = "cast", unit_id = who, ability_id = ready_, target_id = id}}
	var let_go := {action = disarm(s)} if who and ready_ else {}
	if s.get("arena") == "quiet_cast" and not (ready_ and on and foes.has(on.id)): return let_go if on.is_empty() else {}      # outside a fight only the spell counts
	if on and who and on.id == who:
		if ready_ and foes.has(who): return use.call(who)
		return {inspect = null, first = let_go.get("action"), action = {type = "deselect"}}
	if on.get("controller") == "player":
		if ready_ and foes.has(on.id) and who: return use.call(on.id)
		if s.initiative_order and on.id != s.active_unit_id: return {inspect = on.id}
		return {inspect = null, action = {type = "select", unit_id = on.id}}
	if ready_:
		if on and foes.has(on.id) and who: return use.call(on.id)
		if on.is_empty() and has(s.get("ability_tiles"), x, y) and who: return {inspect = null, action = {type = "cast", unit_id = who, ability_id = ready_, target = to}}
		if has(s.reachable_tiles, x, y): return {say = "Choose a target, or click empty ground to cancel."}
		return let_go if on.is_empty() else {}
	if on.get("controller") == "ai":
		var can := list(s, "combat_actions").any(func(a: Dictionary) -> bool: return a.group == "attack" and a.enabled)
		if who and foes.has(on.id) and can: return {inspect = null, action = {type = "attack", unit_id = who, target_id = on.id}}
		return {inspect = on.id}
	if has(s.reachable_tiles, x, y) and who and not (height != null and list(s, "flight_moves")): return {inspect = null, action = {type = "move", unit_id = who, target = to}}
	return {}

## The right button: look at somebody, put the weapon or spell away.
static func right(s: Dictionary, x: int, y: int) -> Dictionary:
	if s.deployment_pending or s.get("arena") == "room": return {}
	var on := unit_on(s, x, y)
	var let_go := disarm(s) if s.get("armed_action_id") and s.get("selected_unit_id") else {}
	if on and not on.get("concealed", false) and on.controller in ["ai", "player"]:
		if on.controller == "player" and on.id == s.get("selected_unit_id"): return {inspect = null, action = let_go}
		return {inspect = on.id}
	return {action = let_go} if let_go else {inspect = null}

static func portrait(s: Dictionary, id: String) -> Dictionary:
	if unit(s, id).get("controller") != "player" or s.get("arena") == "object_round": return {}
	var who: Variant = s.get("selected_unit_id")
	if s.get("armed_action_id") and targets(s).has(id) and who and armed(s).get("group") == "spell": return {inspect = null, action = {type = "cast", unit_id = who, ability_id = s.armed_action_id, target_id = id}}
	if s.get("arena") == "quiet_cast": return {inspect = null}
	if s.get("initiative_order") and id != s.get("active_unit_id"): return {inspect = id}
	return {inspect = null, action = {type = "deselect"} if who == id else {type = "select", unit_id = id}}

# ---------------------------------------------------------------- buttons
static func button(s: Dictionary, a: Dictionary) -> Dictionary:
	var who: Variant = s.get("selected_unit_id")
	if who == null or not a.get("enabled", true): return {}
	match a.group:
		"attack", "spell":
			if a.group == "spell" and (a.id == "thaumaturgy" or a.get("target_filter") in ["none", "self"]): return {type = "cast", unit_id = who, ability_id = a.id}
			return {type = "arm", unit_id = who, action_id = null if s.get("armed_action_id") == a.id else a.id}
		"hide":
			if a.id == "cunning_hide": return {type = "cunning_hide", unit_id = who}
			return {type = "hide", unit_id = who, primal_knowledge = a.id == "hide_strength"}
		"search": return {type = "search", unit_id = who, primal_knowledge = a.id == "search_strength"}
	return {type = a.group, unit_id = who}

static func disarm(s: Dictionary) -> Dictionary: return {type = "arm", unit_id = s.selected_unit_id, action_id = null} if s.get("selected_unit_id") else {}

static func _cast(s: Dictionary, more: Dictionary) -> Dictionary:
	if s.get("selected_unit_id") == null or s.get("armed_action_id") == null: return {}
	return {type = "cast", unit_id = s.selected_unit_id, ability_id = s.armed_action_id}.merged(more)

static func slot(s: Dictionary, level: int) -> Dictionary: return _cast(s, {slot_level = level})

static func confirm(s: Dictionary, colour := "") -> Dictionary:
	if not (s.get("cast_requires_confirmation") or armed(s).get("target_filter") == "area" or _limit(s) > 1 or s.get("armed_action_id") in ["bless", "charm_person", "animal_friendship"]): return {}
	return _cast(s, {confirm = true, effect_color = colour} if colour else {confirm = true})

static func aim_height(s: Dictionary, feet: int) -> Dictionary: return _cast(s, {target = s.area_target, target_height_feet = feet}) if s.get("armed_action_id") == "fireball" and s.get("area_target") else {}

static func condition(s: Dictionary, which: String) -> Dictionary: return {type = "cast", unit_id = s.selected_unit_id, ability_id = "blindness_deafness", target_id = s.selected_target_ids[0], condition = which} if s.get("selected_unit_id") and list(s, "selected_target_ids") else {}

static func skill(s: Dictionary, which: String) -> Dictionary: return _cast(s, {target_id = s.selected_target_ids[0], skill = which}) if s.get("armed_action_id") == "guidance" and list(s, "selected_target_ids") else {}

static func fly(s: Dictionary, m: Dictionary) -> Dictionary: return {type = "flight_move", unit_id = s.selected_unit_id, target = {x = m.x, y = m.y, height_feet = m.height_feet}}

static func weapons(s: Dictionary, set_: int) -> Dictionary:
	if s.get("selected_unit_id") and s.has("campaign"): return {type = "intent", intent = {type = "switch_weapons", hero = s.selected_unit_id, preset = set_}}
	return {type = "world", action_id = "gear:switch:%s:%d" % [s.selected_unit_id, set_]} if s.get("selected_unit_id") else {}

static func decide(d: Dictionary, option_: Dictionary, shares: Dictionary) -> Dictionary: return {type = "decide", decision_id = d.id, option_id = option_.id, allocations = shares}

# ---------------------------------------------------------------- what the player is told while a weapon or spell is ready
## Spells over an area that may be cast although nobody stands in it (lib/empty-area-abilities.ts).
const EMPTY_AREA := ["fog_cloud", "entangle", "web", "grease", "darkness", "silence", "spike_growth", "flaming_sphere", "move_flaming_sphere", "gust_of_wind", "redirect_gust_of_wind", "moonbeam", "move_moonbeam", "dancing_lights", "move_dancing_lights", "minor_illusion",
	"silent_image", "move_silent_image", "sleet_storm", "stinking_cloud", "daylight", "find_steed", "steed_fey_step", "conjure_animals", "move_conjure_animals", "wind_wall", "plant_growth", "animate_dead", "magic_circle", "major_image", "move_major_image", "summon_dragon",
	"dragon_breath", "dimension_door", "tree_stride_step", "arcane_eye", "arcane_eye_scout", "mislead_move", "move_earth", "move_earth_next", "wall_of_fire", "wall_of_stone", "wall_of_force", "wall_of_ice", "attack_ice", "wall_of_thorns", "blade_barrier", "black_tentacles",
	"confusion", "vitriolic_sphere", "mass_cure_wounds", "cone_of_cold", "flame_strike", "animate_objects", "circle_of_death", "sunbeam", "sunbeam_bolt", "freezing_sphere", "freezing_sphere_hurl", "ice_storm", "cloudkill", "insect_plague", "guardian_of_faith", "breath_weapon",
	"control_water", "faithful_hound", "faithful_hound_move", "giant_insect", "stone_shape", "arcane_hand", "conjure_elemental", "conjure_fey", "conjure_fey_command", "passwall", "secret_chest_recall",
	"natures_sanctuary", "forcecage", "fire_storm", "sunburst", "weird", "meteor_swarm", "blink_steps"]

static func _limit(s: Dictionary, without := 1) -> int: return int(s.cast_target_limit) if s.get("cast_target_limit") != null else without

static func sneaks(a: Dictionary) -> bool: return a.get("sneak_applied") == true or list(a, "implicit_effects").any(func(e: Dictionary) -> bool: return e.id == "sneak_attack")

## What to do now (targetingLabel).
static func guide(s: Dictionary) -> String:
	var a: Variant = s.get("armed_action_id")
	var filter: Variant = armed(s).get("target_filter")
	if a == null: return ""
	if s.get("cast_requires_confirmation"): return "Select targets, then Confirm. Esc cancels."
	if a == "bless": return "Click up to %d allies, then Confirm. Empty ground or Esc cancels." % _limit(s, 3)
	if a == "guidance": return "Click an ally, then choose a skill. Empty ground or Esc cancels."
	if a == "misty_step" or filter == "empty_tile": return "Click a highlighted empty tile. Esc cancels."
	if armed(s).get("group") != "spell": return "Choose a target — click its tile. Empty ground or Esc cancels."
	if filter == "area": return "Choose an area on the map, then Confirm. Esc cancels."
	return "Choose a target — click that creature's tile. Empty ground or Esc cancels."

static func signed(n: float) -> String: return ("+%d" if n >= 0 else "%d") % int(n)

## What the first target is up against (toHitLabel).
static func chance(s: Dictionary) -> String:
	if s.get("armed_action_id") == null: return ""
	if armed(s).get("target_filter") == "area": return "Area preview — review targets, then Confirm"
	var all := list(s, "attackable_unit_ids")
	if all.is_empty(): return ""
	var a: Dictionary = all[0]
	var u := me(s)
	var name_: String = a.attack_name if a.get("attack_name") != null else u.attack_name if u.get("attack_name") != null else "Attack"
	if a.get("save_dc") != null and a.get("save_ability"): return "%s %s vs DC %d" % [name_, a.save_ability, a.save_dc]
	if a.hit_chance == 100: return name_ + " — automatic hit"
	if a.hit_chance == 0 and s.armed_action_id != "mace": return name_ + " — click a highlighted creature"
	var bonus: Variant = a.attack_bonus if a.get("attack_bonus") != null else u.get("attack_bonus")
	var more := (" · Disadvantage" if a.get("disadvantage") == true else "") + (" · Sneak Attack if this hit connects" if sneaks(a) else "")
	return "%s d20%s%s (%d%%)%s" % [name_, signed(bonus if bonus != null else 0.0), " vs AC %d" % a.target_ac if a.get("target_ac") != null else "", a.hit_chance, more]
