class_name HeroGear
## Maps server equipment (armor, weapon sets, shield, carried lights, dropped state) to 3D outfits, holds, and held meshes.
## Rules and item ids follow engine-backend/gear.py, srd/equipment.py, and srd/carried_light.py.

const ARMORS := {
	leather = "as_elf_rogue",
	studded_leather = "studded",
	chain_shirt = "tunic_mail",
	chain_mail = "mail_gambeson",
}
const UNARMORED := {
	barbarian = "as_barbarian",
	bard = "bard",
	cleric = "tunic",
	druid = "woodland_druid",
	fighter = "tunic",
	monk = "monk",
	paladin = "tunic",
	ranger = "tunic",
	rogue = "tunic",
	sorcerer = "sorcerer",
	warlock = "coven_warlock",
	wizard = "as_mage",
}
const LIGHTS := ["torch", "hooded_lantern", "lamp"]
const TWO_HANDS := ["greataxe", "greatsword", "longbow", "shortbow", "light_crossbow"]
const VERSATILE := ["longsword", "spear", "quarterstaff"]
const CASTERS := ["bard", "cleric", "druid", "sorcerer", "warlock", "wizard"]
const SINGLE_EDGED := ["handaxe", "scimitar", "sickle"]
const BLUNT_AXE := ["mace", "club", "handaxe"]
const POLE := ["spear", "javelin", "quarterstaff"]
const HEAVY_DUAL := ["handaxe", "mace", "club", "flail", "spear", "javelin", "quarterstaff"]

## Server item id -> workshop held mesh name (or "" for unmodeled lights / empty).
static func mesh_of(item: String, hand := "main", two_handed := false) -> String:
	match item:
		"greataxe": return "axe_two_handed"
		"greatsword": return "sword_great"
		"longbow", "shortbow": return "bow_long"
		"light_crossbow": return "crossbow_light"
		"longsword": return "sword_long" if two_handed else "sword_arming"
		"shortsword": return "sword_short"
		"scimitar": return "scimitar"
		"dagger": return "dagger_parrying" if hand == "off" else "dagger_long"
		"handaxe": return "axe_hand"
		"mace": return "mace_flanged"
		"club": return "club"
		"flail": return "flail"
		"spear": return "spear_winged"
		"javelin": return "javelin"
		"quarterstaff": return "staff_quarter"
		"sickle": return "sickle"
		"shield": return "shield_round"
	return ""

static func _str(v: Variant) -> String: return v if v is String else ""

## Normalized equipment dictionary {armor, sets: [{main_hand, off_hand}, ...], active}.
## Reads campaign.equipment or world.equipment when present; falls back to the saved hero record (sandbox).
static func equipped_of(state: Dictionary, record: Dictionary) -> Dictionary:
	var eq: Dictionary = {}
	var id := _str(record.get("id"))
	var rows: Array = []
	if state.has("campaign") and state.campaign is Dictionary and state.campaign.get("equipment") is Array:
		rows = state.campaign.equipment
	elif state.get("world") is Dictionary and state.world.get("equipment") is Array:
		rows = state.world.equipment
	for row: Variant in rows:
		if row is Dictionary and _str(row.get("id")) == id and row.get("equipped") is Dictionary:
			eq = row.equipped
			break
	if eq.is_empty() and record.get("equipped") is Dictionary:
		eq = record.equipped
	return normalize(eq)

static func normalize(eq: Dictionary) -> Dictionary:
	var armor := _str(eq.get("armor"))
	var raw_sets: Variant = eq.get("weapon_sets")
	var sets: Array = []
	if raw_sets is Array and not raw_sets.is_empty():
		for s: Variant in raw_sets:
			if s is Dictionary:
				sets.append({main_hand = _str(s.get("main_hand")), off_hand = _str(s.get("off_hand"))})
	else:
		sets.append({main_hand = _str(eq.get("weapon")), off_hand = "shield" if eq.get("shield", false) else ""})
	while sets.size() < 2:
		sets.append({main_hand = "", off_hand = ""})
	var active := clampi(int(eq.get("active_set", 0)), 0, sets.size() - 1)
	return {armor = armor, sets = sets, active = active}

## Outfit name in heroes.json for worn armor, or class clothes when unarmored.
static func outfit(armor: String, class_id: String, body: String) -> String:
	if ARMORS.has(armor): return ARMORS[armor]
	if class_id == "druid" and body == "dwarf": return "tunic"      # dwarf woodland_druid cloak is broken in workshop-3d
	return UNARMORED.get(class_id, "tunic")

static func _lies(u: Dictionary) -> bool:
	var c: Array = u.get("conditions", []) if u.get("conditions") is Array else []
	return u.get("hp", 1) <= 0 or u.get("dead", false) or "unconscious" in c or "prone" in c

## Applies live combat overlays (Fear dropped_held_items, Drop/Heat Metal/Suggestion dropped_weapon, carried_light).
static func hands_of(set_: Dictionary, unit: Dictionary = {}) -> Dictionary:
	var main := _str(set_.get("main_hand"))
	var off := _str(set_.get("off_hand"))
	var dropped_items: Variant = unit.get("dropped_held_items")
	if dropped_items is Array and not dropped_items.is_empty():
		for d: Variant in dropped_items:
			if not d is Dictionary: continue
			var slot := _str(d.get("held_slot"))
			var item_id := _str(d.get("item_id"))
			if slot == "main_hand": main = ""
			elif slot in ["off_hand", "shield"]: off = ""
			elif slot == "light":
				if main == item_id: main = ""
				if off == item_id: off = ""
	if unit.get("dropped_weapon", false) and not _lies(unit):
		main = ""
	var lit := Look.lit(unit)
	var cl: Dictionary = unit.get("carried_light", {}) if unit.get("carried_light") is Dictionary else {}
	var lit_item := _str(cl.get("item")) if lit else ""
	var hooded := lit and lit_item == "hooded_lantern" and int(cl.get("bright", 1)) == 0
	var light_bone := ""
	if lit:
		if off in LIGHTS and (lit_item == "" or off == lit_item): light_bone = "hand_l"
		elif main in LIGHTS and (lit_item == "" or main == lit_item): light_bone = "hand_r"
		else: light_bone = "hand_l" if main != "" else "hand_r"
	return {main = main, off = off, lit = lit, lit_item = lit_item, hooded = hooded, light_bone = light_bone}

## Resolves any legal (main_hand, off_hand) pair onto one of the 18 complete 9/9 workshop holds + right/left held meshes.
static func resolve_hands(main: String, off: String, class_id: String, lit_main_torch := false) -> Dictionary:
	var m_vis := "" if main in LIGHTS else main
	var o_vis := "" if off in LIGHTS else off
	var off_busy := off != ""
	var hold := "unarmed_slam"
	var right := ""
	var left := ""
	var flip_l := false
	var shift_r := 0.0
	var shift_l := 0.0

	if m_vis == "" and o_vis == "":
		hold = "unarmed_cast" if (class_id in CASTERS and not lit_main_torch) else "unarmed_slam"
	elif m_vis in TWO_HANDS:
		match m_vis:
			"greataxe":
				hold = "axe"
				right = "axe_two_handed"
			"greatsword":
				hold = "greatsword"
				right = "sword_great"
			"longbow", "shortbow":
				hold = "bow"
				left = "bow_long"
			"light_crossbow":
				hold = "crossbow"
				right = "crossbow_light"
	elif m_vis != "" and o_vis == "":
		if not off_busy and m_vis in VERSATILE:
			match m_vis:
				"quarterstaff":
					hold = "quarterstaff"
					right = "staff_quarter"
				"spear":
					hold = "spear"
					right = "spear_winged"
				"longsword":
					hold = "sword_long"
					right = "sword_long"
		elif m_vis == "flail":
			hold = "flail_round_shield"
			right = "flail"
		elif m_vis in POLE:
			hold = "spear_palm"
			right = mesh_of(m_vis, "main", false)
			if m_vis == "javelin": shift_r = .114
		else:
			hold = "scimitar"
			right = mesh_of(m_vis, "main", false)
	elif m_vis != "" and o_vis == "shield":
		left = "shield_round"
		if m_vis == "flail":
			hold = "flail_round_shield"
			right = "flail"
		elif m_vis in BLUNT_AXE:
			hold = "morningstar_shield"
			right = mesh_of(m_vis, "main", false)
		elif m_vis in POLE:
			hold = "trident_shield"
			right = mesh_of(m_vis, "main", false)
			if m_vis == "javelin": shift_r = .134
		else:
			hold = "sword_shield"
			right = mesh_of(m_vis, "main", false)
	elif m_vis != "" and o_vis != "":
		right = mesh_of(m_vis, "main", false)
		left = mesh_of(o_vis, "off", false)
		if m_vis in ["dagger", "sickle"] and o_vis in ["dagger", "sickle"]:
			hold = "daggers"
			flip_l = o_vis in SINGLE_EDGED
		elif m_vis in HEAVY_DUAL or o_vis in HEAVY_DUAL:
			hold = "handaxes"
		else:
			hold = "sword_dagger"
			flip_l = o_vis in SINGLE_EDGED
	elif m_vis == "" and o_vis == "shield":
		hold = "sword_shield"
		left = "shield_round"
	else:      # off-hand weapon only
		left = mesh_of(o_vis, "off", false)
		if o_vis in HEAVY_DUAL:
			hold = "handaxes"
		else:
			hold = "daggers"
			flip_l = o_vis in SINGLE_EDGED

	var key := "%s|%s|%s|%d|%.3f|%.3f" % [hold, right, left, int(flip_l), shift_r, shift_l]
	return {hold = hold, right = right, left = left, flip_l = flip_l, shift_r = shift_r, shift_l = shift_l, key = key}

## Full resolution for a hero (record + optional live state & unit).
static func resolve(record: Dictionary, state: Dictionary = {}, unit: Dictionary = {}) -> Dictionary:
	var eq := equipped_of(state, record)
	var class_id := _str(record.get("class_id"))
	var body := _str(record.get("look", {}).get("body")) if record.get("look") is Dictionary else "male"
	var active_set: Dictionary = eq.sets[eq.active]
	var h := hands_of(active_set, unit)
	var spec := resolve_hands(h.main, h.off, class_id, h.lit and h.main == "torch")
	spec.outfit = outfit(eq.armor, class_id, body)
	spec.light_bone = h.light_bone
	spec.hooded = h.hooded
	spec.equipped = eq
	return spec
