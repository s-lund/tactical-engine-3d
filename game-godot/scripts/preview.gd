class_name Preview
## What an attack or a spell would do to somebody, as the card by the mouse says it (map-visualizer/lib/targetPreview.ts, line by line).  Every number comes from the server.
const TONES := {high = "#8DB07A", heal = "#8DB07A", medium = "#E6C26E", low = "#E08A68", neutral = "#E2D6BC"}
const BADGES := {positive = ["#5B774D", "#1E2A1A", "#A9CC95"], negative = ["#983F2B", "#301511", "#F1B2A0"], warn = ["#8D6B33", "#2D2212", "#E8C57B"], neutral = ["#5E5245", "#1E1A16", "#D2C5AC"]}      # border, ground, letters

static func _tone(p: float) -> String: return "high" if p >= 75 else "medium" if p >= 45 else "low"
static func _range(a: Variant, b: Variant, of: String) -> String:
	if a == null or b == null: return ""
	return "%d %s" % [a, of] if a == b else "%d–%d %s" % [a, b, of]
static func _number(a: Dictionary, k: String) -> int: return int(a[k]) if a.get(k) != null else 0
static func _text(a: Dictionary, k: String) -> String: return (a[k] as String).strip_edges() if a.get(k) is String else ""

## {mode, action, big, about, tone, roll, effect, range, damage, badges: [[text, tone]]}
static func of(a: Dictionary) -> Dictionary:
	var badges := []
	if a.get("advantage"): badges.append(["Advantage", "positive"])
	elif a.get("disadvantage"): badges.append(["Disadvantage", "negative"])
	var cover := _number(a, "cover_bonus")
	if cover > 0 and a.get("cover_degree") == "half": badges.append(["Half Cover (+%d)" % cover, "neutral"])
	elif cover > 0 and a.get("cover_degree") == "three_quarters": badges.append(["3/4 Cover (+%d)" % cover, "warn"])
	if a.get("sneak_formula"): badges.append(["Sneak " + a.sneak_formula, "positive"])
	elif a.get("sneak_applied") or Clicks.sneaks(a): badges.append(["Sneak Attack", "positive"])
	var trait_: Array = {resistant = ["Resistant (½)", "warn"], vulnerable = ["Vulnerable (2×)", "positive"], immune = ["Immune (0)", "negative"]}.get(a.get("damage_trait"), [])
	if trait_: badges.append(trait_)
	var damage := _text(a, "damage_type").to_lower()
	var line: String = a.damage_formula + (" " + damage if damage and damage != "elemental" else "") if a.get("damage_formula") else ""
	var much := _range(a.get("damage_min"), a.get("damage_max"), "dmg")
	var heal: String = a.heal_formula + " HP" if a.get("heal_formula") else ""
	var heals := _range(a.get("heal_min"), a.get("heal_max"), "HP")
	var r := {action = _text(a, "attack_name") if _text(a, "attack_name") else "Attack", badges = badges, effect = line, range = much, damage = damage, roll = ""}
	if a.get("save_dc") != null and a.get("save_ability"):
		var fails: Variant = a.get("save_fail_chance")
		r.merge({mode = "save", big = "%d%%" % fails if fails != null else "DC %d" % a.save_dc, about = "FAIL SAVE" if fails != null else a.save_ability + " SAVE", tone = _tone(fails) if fails != null else "medium"})
		r.roll = "%s DC %d%s" % [a.save_ability, a.save_dc, " · Half on save" if a.get("save_half_on_success") else ""]
	elif heal or heals: r.merge({mode = "heal", big = "HEAL", about = "RESTORE", tone = "heal", effect = heal, range = heals, damage = "radiant"}, true)
	elif a.hit_chance == 100 and _number(a, "attack_bonus") == 0 and (line or much): r.merge({mode = "auto_hit", big = "100%", about = "AUTO HIT", tone = "high", roll = "Automatic hit"}, true)
	elif a.hit_chance > 0 or line:
		r.merge({mode = "attack", big = "%d%%" % a.hit_chance, about = "TO HIT", tone = _tone(a.hit_chance)})
		r.roll = "d20" + Clicks.signed(_number(a, "attack_bonus")) + (" vs AC %d" % a.target_ac if a.get("target_ac") != null else "")
	else: r.merge({mode = "utility", big = "TARGET", about = "EFFECT", tone = "neutral", effect = "", range = "", damage = ""}, true)
	return r

## What a click would do now.
static func hint(mode: String, armed: bool, area: bool) -> String:
	if area: return "Click Confirm to cast"
	if not armed: return "Left-click to attack"
	return "Click to cast" if mode in ["heal", "utility"] else "Click to strike"
