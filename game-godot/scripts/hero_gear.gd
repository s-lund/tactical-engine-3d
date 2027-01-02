class_name HeroGear
## Maps server equipment (armor, head, cloak, weapon sets, shield, carried lights, dropped state) to 3D outfits, per-slot layers, holds, held meshes, and magic shader FX.
## Reads content/items/registry.json visuals dynamically via HeroLook.card().registry_visuals, with legacy fallbacks.
## Rules and item ids follow engine-backend/gear.py, srd/equipment.py, and srd/carried_light.py.

const ARMORS := {
	padded = "gambeson",
	leather = "as_elf_rogue",
	studded_leather = "studded",
	hide = "hide",
	chain_shirt = "tunic_mail",
	scale_mail = "scale",
	breastplate = "breastplate_steel",
	half_plate = "half_plate",
	ring_mail = "ring_mail_coat",
	chain_mail = "mail_gambeson",
	splint = "splint",
	plate = "harness",
	isle_wizard_robe = "wizard_of_the_isle",
	naomi_raiment = "naomi",
	lake_king_scale = "lake_king",
	shelleater_shell_armor = "shelleater_chief",
	brass_plate_armor = "cee_three",
	kinkaris_chain_mail = "kinkaris",
	suduk_chain_mail = "king_suduk",
	gmung_hide_vest = "shaman_gmung",
	assassin_doublet = "honorable_assassin",
	warlord_half_plate = "hobgoblin_warlord",
	centaur_breastplate = "centaur_trooper",
	dryad_garb = "dryad",
	kobold_fang_harness = "kobold_warrior",
	salamander_girdle_bracers = "salamander",
}
const SHIELDS := ["shield", "shield_buckler", "shield_heater", "shield_kite", "shield_shell", "shield_heater_warlord", "shield_kobold"]
const LIGHT_MESHES := ["torch", "lantern_hooded", "lamp_oil"]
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
const TWO_HANDS := ["greataxe", "greatsword", "maul", "greatclub", "glaive", "halberd", "longbow", "shortbow", "light_crossbow", "bow_recurve", "bow_woodland"]
const HEAVY_2H_AXE := ["greataxe", "maul", "greatclub"]
const POLEARM_2H := ["glaive", "halberd"]
const BOWS := ["longbow", "shortbow", "bow_recurve", "bow_woodland"]
const STAVES := ["quarterstaff", "staff_orrery", "staff_emerald", "staff_skull", "staff_blossom", "staff_lily"]
const SPEARS := ["spear", "trident", "spear_shelleater", "spear_hunting", "spear_magma"]
const VERSATILE := ["longsword", "battleaxe", "warhammer", "war_pick", "spear", "trident", "quarterstaff", "staff_orrery", "staff_emerald", "staff_skull", "staff_blossom", "staff_lily", "spear_shelleater", "spear_hunting", "spear_magma", "cleaver_orc", "hammer_hobgoblin"]
const CASTERS := ["bard", "cleric", "druid", "sorcerer", "warlock", "wizard"]
const SINGLE_EDGED := ["handaxe", "scimitar", "sickle", "blade_assassin", "dagger_assassin", "shortblade_kobold"]
const BLUNT_AXE := ["mace", "club", "handaxe", "battleaxe", "warhammer", "war_pick", "morningstar", "cleaver_orc", "hammer_hobgoblin"]
const POLE := ["spear", "trident", "javelin", "quarterstaff", "glaive", "halberd", "staff_orrery", "staff_emerald", "staff_skull", "staff_blossom", "staff_lily", "spear_shelleater", "spear_hunting", "spear_magma"]
const HEAVY_DUAL := ["handaxe", "battleaxe", "warhammer", "war_pick", "morningstar", "mace", "club", "flail", "spear", "trident", "javelin", "quarterstaff", "cleaver_orc", "hammer_hobgoblin", "staff_orrery", "staff_emerald", "staff_skull", "staff_blossom", "staff_lily", "spear_shelleater", "spear_hunting", "spear_magma"]

static func _str(v: Variant) -> String: return v if v is String else ""

## Dynamic visual entry from heroes.json registry_visuals (sourced from content/items/registry.json).
const VISUAL_ALIASES := {wand_magic_missiles = "wand_of_magic_missiles"}

static func visual_of(item_id: String) -> Dictionary:
	if item_id == "": return {}
	var key: String = VISUAL_ALIASES.get(item_id, item_id)
	var rv: Variant = HeroLook.card().get("registry_visuals")
	if rv is Dictionary and rv.has(key) and rv[key] is Dictionary: return rv[key]
	return {}

## Active shader_fx dictionary for an item, or {} when mundane/none.
static func shader_fx_of(item_id: String) -> Dictionary:
	var vis := visual_of(item_id)
	var fx: Variant = vis.get("shader_fx")
	if fx is Dictionary and _str(fx.get("preset")) not in ["", "none"]: return fx
	return {}

## Whether an item's 3D material is non-metallic (wood/bone/cloth/shell) so magic shaders tint the full piece.
static func non_metallic_of(item_id: String) -> bool:
	var vis := visual_of(item_id)
	if bool(vis.get("non_metallic", false)): return true
	var mr: Variant = vis.get("mesh_ref")
	return mr is Dictionary and bool(mr.get("non_metallic", false))

static var _nm_cache_ver := ""
static var _nm_cache := {}

## Lookup non_metallic hint by (mesh_kind, mesh_id) dynamically from heroes.json registry_visuals.
static func mesh_non_metallic(kind: String, mesh_id: String) -> bool:
	if mesh_id == "": return false
	var c := HeroLook.card()
	var ver := str(c.get("version", ""))
	if ver != _nm_cache_ver:
		_nm_cache_ver = ver
		_nm_cache = {}
		var rv: Variant = c.get("registry_visuals")
		if rv is Dictionary:
			for vis: Variant in rv.values():
				if not vis is Dictionary: continue
				var mr: Variant = vis.get("mesh_ref")
				if not mr is Dictionary: continue
				if bool(vis.get("non_metallic", false)) or bool(mr.get("non_metallic", false)):
					var mk := _str(mr.get("kind"))
					var mid := _str(mr.get("id"))
					if mk != "" and mid != "": _nm_cache["%s:%s" % [mk, mid]] = true
	return bool(_nm_cache.get("%s:%s" % [kind, mesh_id], false))

static func _base_of(item_id: String) -> String:
	var b := _str(visual_of(item_id).get("base_weapon"))
	return b if b != "" else item_id

static func _category_of(item_id: String) -> String: return _str(visual_of(item_id).get("category"))

static func is_shield(item_id: String) -> bool:
	if item_id == "": return false
	return item_id in SHIELDS or _category_of(item_id) == "shield"

static func is_wand(item_id: String) -> bool:
	if item_id == "": return false
	return _category_of(item_id) == "wand" or item_id.begins_with("wand_")

static func is_rod(item_id: String) -> bool:
	if item_id == "": return false
	return _category_of(item_id) == "rod" or item_id.begins_with("rod_")

static func is_two_handed(item_id: String) -> bool:
	if item_id == "": return false
	if item_id in TWO_HANDS: return true
	var vis := visual_of(item_id)
	return bool(vis.get("two_handed", false)) or _base_of(item_id) in TWO_HANDS

static func is_bow(item_id: String) -> bool: return item_id in BOWS or _base_of(item_id) in BOWS

static func is_staff(item_id: String) -> bool:
	if item_id == "": return false
	if item_id in STAVES: return true
	return _category_of(item_id) == "staff" or _base_of(item_id) in STAVES

static func is_spear(item_id: String) -> bool: return item_id in SPEARS or _base_of(item_id) in SPEARS
static func is_polearm_2h(item_id: String) -> bool: return item_id in POLEARM_2H or _base_of(item_id) in POLEARM_2H
static func is_heavy_2h_axe(item_id: String) -> bool: return item_id in HEAVY_2H_AXE or _base_of(item_id) in HEAVY_2H_AXE

static func is_versatile(item_id: String) -> bool:
	if item_id == "": return false
	if item_id in VERSATILE: return true
	var vis := visual_of(item_id)
	return bool(vis.get("versatile", false)) or _base_of(item_id) in VERSATILE

static func is_single_edged(item_id: String) -> bool: return item_id in SINGLE_EDGED or _base_of(item_id) in SINGLE_EDGED
static func is_blunt_axe(item_id: String) -> bool: return item_id in BLUNT_AXE or _base_of(item_id) in BLUNT_AXE
static func is_pole(item_id: String) -> bool: return is_spear(item_id) or is_staff(item_id) or item_id in POLE or _base_of(item_id) in POLE

static func is_heavy_dual(item_id: String) -> bool:
	return item_id in LIGHTS or is_wand(item_id) or is_rod(item_id) or is_blunt_axe(item_id) or is_pole(item_id) or _base_of(item_id) == "flail" or item_id in HEAVY_DUAL

## Server item id -> workshop held mesh name (or "" for empty/unmodeled).
static func mesh_of(item: String, hand := "main", two_handed := false) -> String:
	if item == "": return ""
	var vis := visual_of(item)
	var mr: Variant = vis.get("mesh_ref")
	if mr is Dictionary and _str(mr.get("kind")) == "held":
		var mid := _str(mr.get("id"))
		if mid != "":
			if mid == "sword_arming" and two_handed: return "sword_long"
			if mid == "dagger_long" and hand == "off": return "dagger_parrying"
			return mid
	match item:
		"greataxe": return "axe_two_handed"
		"greatsword": return "sword_great"
		"maul": return "maul"
		"greatclub": return "club"
		"glaive": return "glaive"
		"halberd": return "halberd"
		"longbow": return "bow_long"
		"shortbow": return "bow_short"
		"bow_recurve": return "bow_recurve"
		"bow_woodland": return "bow_woodland"
		"light_crossbow": return "crossbow_light"
		"longsword": return "sword_long" if two_handed else "sword_arming"
		"shortsword": return "sword_short"
		"rapier": return "rapier"
		"scimitar": return "scimitar"
		"dagger": return "dagger_parrying" if hand == "off" else "dagger_long"
		"blade_assassin": return "blade_assassin"
		"dagger_assassin": return "dagger_assassin"
		"shortblade_kobold": return "shortblade_kobold"
		"handaxe": return "axe_hand"
		"battleaxe": return "axe_broad"
		"warhammer": return "hammer_war"
		"war_pick": return "pick_war"
		"morningstar": return "morningstar"
		"cleaver_orc": return "cleaver_orc"
		"hammer_hobgoblin": return "hammer_hobgoblin"
		"mace": return "mace_flanged"
		"club": return "club"
		"flail": return "flail"
		"spear": return "spear_winged"
		"trident": return "trident"
		"spear_shelleater": return "spear_shelleater"
		"spear_hunting": return "spear_hunting"
		"spear_magma": return "spear_magma"
		"javelin": return "javelin"
		"quarterstaff": return "staff_quarter"
		"staff_orrery": return "staff_orrery"
		"staff_emerald": return "staff_emerald"
		"staff_skull": return "staff_skull"
		"staff_blossom": return "staff_blossom"
		"staff_lily": return "staff_lily"
		"sickle": return "sickle"
		"shield": return "shield_round"
		"shield_buckler": return "shield_buckler"
		"shield_heater": return "shield_heater"
		"shield_kite": return "shield_kite_chevron"
		"shield_shell": return "shield_shell"
		"shield_heater_warlord": return "shield_heater_warlord"
		"shield_kobold": return "shield_kobold"
		"torch": return "torch"
		"hooded_lantern": return "lantern_hooded"
		"lamp": return "lamp_oil"
	return ""

## Normalized equipment dictionary {armor, head, cloak, sets: [{main_hand, off_hand}, ...], active}.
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
	var head := _str(eq.get("head"))
	var cloak := _str(eq.get("cloak"))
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
	return {armor = armor, head = head, cloak = cloak, sets = sets, active = active}

## Outfit name in heroes.json for worn armor, or class clothes when unarmored.
static func outfit(armor: String, class_id: String, body: String) -> String:
	if armor != "":
		var vis := visual_of(armor)
		var mr: Variant = vis.get("mesh_ref")
		if mr is Dictionary and _str(mr.get("kind")) == "outfit":
			var oid := _str(mr.get("id"))
			if oid != "": return oid
		if ARMORS.has(armor): return ARMORS[armor]
	if class_id == "druid" and body == "dwarf": return "tunic"      # dwarf woodland_druid cloak is broken in workshop-3d
	return UNARMORED.get(class_id, "tunic")

## Per-slot 3D layering spec for HeroShape: {head_piece, hide_hair, cloak_piece, armor_fx, head_fx, cloak_fx}.
static func slots_of(eq: Dictionary) -> Dictionary:
	var armor_id := _str(eq.get("armor"))
	var head_id := _str(eq.get("head"))
	var cloak_id := _str(eq.get("cloak"))
	var head_piece := ""
	var hide_hair := false
	if head_id != "":
		var hmr: Variant = visual_of(head_id).get("mesh_ref")
		if hmr is Dictionary and _str(hmr.get("kind")) == "head":
			head_piece = _str(hmr.get("id"))
			hide_hair = bool(hmr.get("hide_hair", false))
	var cloak_piece := ""
	if cloak_id != "":
		var cmr: Variant = visual_of(cloak_id).get("mesh_ref")
		if cmr is Dictionary and _str(cmr.get("kind")) == "cloak":
			cloak_piece = _str(cmr.get("id"))
	return {
		head_piece = head_piece,
		hide_hair = hide_hair,
		cloak_piece = cloak_piece,
		armor_fx = shader_fx_of(armor_id),
		head_fx = shader_fx_of(head_id),
		cloak_fx = shader_fx_of(cloak_id),
		armor_non_metallic = non_metallic_of(armor_id),
		head_non_metallic = non_metallic_of(head_id),
		cloak_non_metallic = non_metallic_of(cloak_id),
	}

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

## Resolves any legal (main_hand, off_hand) pair onto one of the 18 complete 9/9 workshop holds + right/left held meshes + shader FX.
static func resolve_hands(main: String, off: String, class_id: String, lit_main_torch := false) -> Dictionary:
	var m_vis := main
	var o_vis := off
	var off_busy := off != ""
	var hold := "unarmed_slam"
	var right := ""
	var left := ""
	var flip_l := false
	var roll_r := 0.0
	var roll_l := 0.0
	var shift_r := 0.0
	var shift_l := 0.0

	if m_vis == "" and o_vis == "":
		hold = "unarmed_cast" if (class_id in CASTERS and not lit_main_torch) else "unarmed_slam"
	elif is_two_handed(m_vis):
		if is_bow(m_vis):
			hold = "bow"
			left = mesh_of(m_vis, "off", true)
		elif is_polearm_2h(m_vis):
			hold = "spear"
			right = mesh_of(m_vis, "main", true)
		elif is_heavy_2h_axe(m_vis):
			hold = "axe"
			right = mesh_of(m_vis, "main", true)
		elif _base_of(m_vis) == "light_crossbow":
			hold = "crossbow"
			right = mesh_of(m_vis, "main", true)
		else:
			hold = "greatsword"
			right = mesh_of(m_vis, "main", true)
	elif m_vis != "" and o_vis == "":
		if m_vis in LIGHTS or is_wand(m_vis):
			hold = "handaxes"
			right = mesh_of(m_vis, "main", false)
		elif not off_busy and (is_versatile(m_vis) or is_staff(m_vis)):
			if is_staff(m_vis):
				hold = "quarterstaff"
				right = mesh_of(m_vis, "main", true)
			elif is_spear(m_vis):
				hold = "spear"
				right = mesh_of(m_vis, "main", true)
			elif is_blunt_axe(m_vis):
				hold = "morningstar_shield"
				right = mesh_of(m_vis, "main", false)
			else:
				hold = "sword_long"
				right = mesh_of(m_vis, "main", true)
		elif _base_of(m_vis) == "flail":
			hold = "flail_round_shield"
			right = mesh_of(m_vis, "main", false)
		elif is_pole(m_vis):
			hold = "spear_palm"
			right = mesh_of(m_vis, "main", false)
			if _base_of(m_vis) == "javelin": shift_r = .114
		elif _base_of(m_vis) == "morningstar" or is_rod(m_vis):
			hold = "morningstar_shield"
			right = mesh_of(m_vis, "main", false)
		else:
			hold = "scimitar"
			right = mesh_of(m_vis, "main", false)
	elif m_vis != "" and is_shield(o_vis):
		left = mesh_of(o_vis, "off", false)
		if _base_of(m_vis) == "flail":
			hold = "flail_round_shield"
			right = mesh_of(m_vis, "main", false)
		elif is_blunt_axe(m_vis) or m_vis in LIGHTS or is_wand(m_vis) or is_rod(m_vis):
			hold = "morningstar_shield"
			right = mesh_of(m_vis, "main", false)
		elif is_pole(m_vis):
			hold = "trident_shield"
			right = mesh_of(m_vis, "main", false)
			if _base_of(m_vis) == "javelin": shift_r = .134
		else:
			hold = "sword_shield"
			right = mesh_of(m_vis, "main", false)
	elif m_vis != "" and o_vis != "":
		right = mesh_of(m_vis, "main", false)
		left = mesh_of(o_vis, "off", false)
		if _base_of(m_vis) in ["dagger", "sickle"] and _base_of(o_vis) in ["dagger", "sickle"] and not (m_vis in LIGHTS or o_vis in LIGHTS or is_wand(m_vis) or is_wand(o_vis)):
			hold = "daggers"
			flip_l = is_single_edged(o_vis)
		elif is_heavy_dual(m_vis) or is_heavy_dual(o_vis):
			hold = "handaxes"
		else:
			hold = "sword_dagger"
			flip_l = is_single_edged(o_vis)
	elif m_vis == "" and is_shield(o_vis):
		hold = "sword_shield"
		left = mesh_of(o_vis, "off", false)
	else:      # off-hand weapon, wand, or light only
		left = mesh_of(o_vis, "off", false)
		if is_heavy_dual(o_vis):
			hold = "handaxes"
		else:
			hold = "daggers"
			flip_l = is_single_edged(o_vis)

	# Upright orientation for 3D torches, lanterns, and oil lamps held in handaxes / morningstar_shield grips.
	if right in LIGHT_MESHES: roll_r = PI * 0.46
	if left in LIGHT_MESHES: roll_l = PI * 0.46
	var right_fx := {} if right == "" else shader_fx_of(m_vis)
	var left_fx := {} if left == "" else (shader_fx_of(m_vis) if is_bow(m_vis) else shader_fx_of(o_vis))
	var right_non_metallic := false if right == "" else non_metallic_of(m_vis)
	var left_non_metallic := false if left == "" else (non_metallic_of(m_vis) if is_bow(m_vis) else non_metallic_of(o_vis))
	var r_preset := _str(right_fx.get("preset"))
	var l_preset := _str(left_fx.get("preset"))
	var key := "%s|%s|%s|%d|%.3f|%.3f" % [hold, right, left, int(flip_l), shift_r, shift_l]
	if roll_r != 0.0 or roll_l != 0.0 or r_preset != "" or l_preset != "":
		key += "|%.3f|%.3f|%s|%s" % [roll_r, roll_l, r_preset, l_preset]
	return {hold = hold, right = right, left = left, flip_l = flip_l, roll_r = roll_r, roll_l = roll_l, shift_r = shift_r, shift_l = shift_l, right_fx = right_fx, left_fx = left_fx, right_non_metallic = right_non_metallic, left_non_metallic = left_non_metallic, key = key}

static func _finish_resolve(spec: Dictionary, eq: Dictionary, class_id: String, body: String, light_bone: String, hooded: bool) -> Dictionary:
	spec.outfit = outfit(eq.armor, class_id, body)
	var slots := slots_of(eq)
	spec.slots = slots
	spec.head_piece = slots.head_piece
	spec.hide_hair = slots.hide_hair
	spec.cloak_piece = slots.cloak_piece
	spec.armor_fx = slots.armor_fx
	spec.head_fx = slots.head_fx
	spec.cloak_fx = slots.cloak_fx
	spec.light_bone = light_bone
	spec.hooded = hooded
	spec.equipped = eq
	return spec

## Full resolution for a hero (record + optional live state & unit).
static func resolve(record: Dictionary, state: Dictionary = {}, unit: Dictionary = {}) -> Dictionary:
	var eq := equipped_of(state, record)
	var class_id := _str(record.get("class_id"))
	var body := _str(record.get("look", {}).get("body")) if record.get("look") is Dictionary else "male"
	var active_set: Dictionary = eq.sets[eq.active]
	var h := hands_of(active_set, unit)
	var spec := resolve_hands(h.main, h.off, class_id, h.lit and h.main == "torch")
	return _finish_resolve(spec, eq, class_id, body, h.light_bone, h.hooded)

## Resolves a hero dress spec with temporary preview overrides for live 3D try-on (e.g. hovered shop/equipment items).
## overrides accepts slot keys (armor, head, cloak, main_hand, off_hand) and/or {item_id = "..."} for automatic slot inference.
static func preview(record: Dictionary, state: Dictionary = {}, overrides: Dictionary = {}) -> Dictionary:
	var eq := equipped_of(state, record).duplicate(true)
	var sets: Array = eq.sets
	var act: Dictionary = sets[eq.active].duplicate(true)
	var ov := overrides.duplicate(true)
	if ov.has("item_id"):
		var iid := _str(ov.get("item_id"))
		var vis := visual_of(iid)
		var mr: Variant = vis.get("mesh_ref")
		var kind := _str(mr.get("kind")) if mr is Dictionary else ""
		var slot := _str(vis.get("slot"))
		if kind == "outfit" or slot == "armor": ov.armor = iid
		elif kind == "head" or slot == "head": ov.head = iid
		elif kind == "cloak" or slot == "cloak": ov.cloak = iid
		elif kind == "held":
			if slot == "off_hand" or is_shield(iid) or is_wand(iid) or iid in LIGHTS: ov.off_hand = iid
			else: ov.main_hand = iid
	if ov.has("armor"): eq.armor = _str(ov.armor)
	if ov.has("head"): eq.head = _str(ov.head)
	if ov.has("cloak"): eq.cloak = _str(ov.cloak)
	if ov.has("main_hand"):
		act.main_hand = _str(ov.main_hand)
		if is_two_handed(act.main_hand): act.off_hand = ""
	if ov.has("off_hand"):
		act.off_hand = _str(ov.off_hand)
		if act.off_hand != "" and is_two_handed(act.main_hand): act.main_hand = ""
	sets[eq.active] = act
	eq.sets = sets
	var class_id := _str(record.get("class_id"))
	var body := _str(record.get("look", {}).get("body")) if record.get("look") is Dictionary else "male"
	var spec := resolve_hands(act.main_hand, act.off_hand, class_id, false)
	return _finish_resolve(spec, eq, class_id, body, "", false)
