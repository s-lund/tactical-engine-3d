class_name Signs extends Control
## Small signs over the figures: spells and conditions the server lists, a bar for hit points, and what the way to the tile under the mouse costs (UnitStatusIcons.tsx, PathPreview.tsx).
const ICON := 21.0
const MOST := 3
const LIKE := {in_sunlight = "daylight", amphibious = "water_breathing", dragon_fire_res = "protection_from_energy", dragon_anchor_bolts = "magic_weapon", ww_acid_res = "protection_from_energy", ww_viz_alloy_edge = "magic_weapon", frightful_presence = "fear", sf_fire_ward = "protection_from_energy", fire_ward = "protection_from_energy", sf_silver_edge = "magic_weapon", silver_moon_edge = "magic_weapon", sf_giant_bane = "shield_of_faith", giant_bane_footing = "shield_of_faith", sf_bog_waders = "longstrider", marsh_waders = "longstrider", weretiger_curse = "bestow_curse", hill_giant_trash_lob = "poison_spray", pirate_charm = "charm_person", poisoned = "poison_spray", charmed = "charm_person", prone = "cunning_strike_trip", gw_viz_flask = "protection_from_energy", stardell_mist_ward = "protection_from_energy", gw_antivenom = "protection_from_poison", ashdown_antivenom = "protection_from_poison", gw_ash_ward = "magic_weapon", grey_ash_ward = "magic_weapon", gw_alkali_lime = "shield_of_faith", alkali_ooze_ward = "shield_of_faith", burning = "burning_hands", grappled = "entangle", restrained = "web", nw_moon_salts = "protection_from_evil_and_good", moon_ward_salts = "protection_from_evil_and_good", nw_pixie_bells = "calm_emotions", pixie_honey_bells = "calm_emotions", nw_ant_balm = "protection_from_energy", formic_ant_balm = "protection_from_energy", nw_cold_iron_pitch = "flame_blade", pitch_flame_brand = "flame_blade", horrific_visage = "fear", frightened = "turn_undead", stone_golem_slow = "slow", slowed = "slow", ci_antitoxin_tonic = "protection_from_poison", thoth_antitoxin_draught = "protection_from_poison", ci_thoth_sun_lens = "daylight", thoth_solar_prism = "daylight", ci_vault_anchor_ward = "protection_from_evil_and_good", vault_anchor_charm = "protection_from_evil_and_good", ci_alchemist_tinder = "flame_blade", alchemical_fire_flasks = "flame_blade", fire_aversion = "fear", ci_str_drain = "ray_of_enfeeblement", ci_adhesive_grapple = "entangle", ci_vampire_grapple = "entangle", assassin_poison = "poison_spray"}      ## conditions without a picture of their own that have the one of a spell
var battle: Battle
var _pictures := {}

func _init(battle_: Battle) -> void:
	battle = battle_
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)

func _picture(id: Variant) -> Texture2D:
	var k: String = id if id is String else ""
	if not _pictures.has(k): _pictures[k] = Ui.picture("icons", k) if k else null
	return _pictures[k]

## The effects worth a sign.  That somebody lies there, one can see.
static func told(u: Dictionary, hp: int) -> Array:
	var list: Array = u.effects if u.get("effects") is Array else []
	return list if hp > 0 else list.filter(func(e: Dictionary) -> bool: return not (e.label as String).to_lower() in ["dead", "downed", "prone", "unconscious", "incapacitated"])

func step(_dt: float) -> void: queue_redraw()

func _draw() -> void:
	if battle.state.is_empty(): return
	var foes := Clicks.targets(battle.state) if not battle.acting else {}
	var cam := battle.stage.camera
	var font := Ui.strong()
	for f: Figure in battle.figures.values():
		if f.scenery or not battle.marks.sees(Vector2i(int(f.unit.position.x), int(f.unit.position.y))): continue
		var u := f.unit
		var list := told(u, f.hp)
		var bar: bool = f.hp > 0 and (f == battle.hovered or (battle.state.get("armed_action_id") != null and foes.has(f.id)) or (u.controller == "ai" and f.hp < u.hp_max))
		if list.is_empty() and not bar: continue
		var at := cam.unproject_position(f.top()) / _scale()
		if bar:
			var box := Rect2(at.x - 23, at.y - 6, 46, 6)
			draw_rect(box, Color("#15120F"))
			draw_rect(Rect2(box.position + Vector2(1, 1), Vector2(44 * clampf(float(f.hp) / maxf(1, u.hp_max), 0, 1), 4)), Color("#B8372A") if u.controller == "ai" else Color("#8DB07A"))
			draw_rect(box, Color("#3A3128"), false, 1)
			at.y -= 9
		if list.is_empty(): continue
		var n := mini(MOST, list.size())
		var more := list.size() - n
		var wide := n * (ICON + 2) + (20 if more else 0)
		var x := at.x - wide / 2
		for i in n:
			var r := Rect2(x + i * (ICON + 2), at.y - ICON, ICON, ICON)
			draw_rect(r, Color("#15120F"))
			var p := _picture(list[i].icon if list[i].get("icon") else LIKE.get(list[i].get("id")))
			if p: draw_texture_rect(p, r.grow(-1), false)
			else: draw_string(font, r.position + Vector2(0, 15), (list[i].label as String).left(2).to_upper(), HORIZONTAL_ALIGNMENT_CENTER, ICON, 12, Look.TEXT)
			draw_rect(r, Color("#5A4A38"), false, 1)
		if more: draw_string_outline(font, Vector2(x + wide - 18, at.y - 5), "+%d" % more, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, 4, Color("#0D0B0A"))
		if more: draw_string(font, Vector2(x + wide - 18, at.y - 5), "+%d" % more, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Look.TEXT)
	if battle.marks.goal != Vector3.INF and battle.way_costs:
		var at := cam.unproject_position(battle.marks.goal + Vector3(0, .5, 0)) / _scale()
		var size_ := font.get_string_size(battle.way_costs, HORIZONTAL_ALIGNMENT_LEFT, -1, 15) + Vector2(14, 4)
		var r := Rect2(at - size_ / 2, size_)
		draw_rect(r, Color("#15120F", .92))
		draw_rect(r, Color("#3A3128"), false, 1)
		draw_string(font, r.position + Vector2(7, size_.y - 7), battle.way_costs, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Look.TEXT)

func _scale() -> float: return 1.0      # the camera already counts in the units of the controls
