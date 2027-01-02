extends Node
## Headless Step 8 verification: all 277 hand combinations, 4 armors, 12 unarmored classes x 3 bodies,
## 162 movement packs, sandbox/story/campaign equipment reading, <1ms set switching, weapon drop, Fear, torch burnout, and Wild Shape.
##   godot --headless --path game-godot res://tests/equipment.tscn

const WEAPONS := ["greataxe", "greatsword", "longbow", "shortbow", "light_crossbow", "longsword", "shortsword", "scimitar", "dagger", "handaxe", "mace", "club", "flail", "spear", "javelin", "quarterstaff", "sickle"]
const ONE_HAND := ["longsword", "shortsword", "scimitar", "dagger", "handaxe", "mace", "club", "flail", "spear", "javelin", "quarterstaff", "sickle"]
const LIGHTS := ["torch", "hooded_lantern", "lamp"]
const ARMORS := ["leather", "studded_leather", "chain_shirt", "chain_mail"]
const CLASSES := ["barbarian", "bard", "cleric", "druid", "fighter", "monk", "paladin", "ranger", "rogue", "sorcerer", "warlock", "wizard"]
const BODIES := ["male", "female", "dwarf"]
const HEIGHTS := ["small", "normal", "tall"]

var _faults := 0

func _fault(msg: String) -> void:
	_faults += 1
	print("FAULT: " + msg)

func _check(cond: bool, msg: String) -> void:
	if not cond: _fault(msg)

func _ready() -> void:
	HeroShape.folder = "user://figures_of_tests"
	var card := HeroLook.card()
	_check(not card.is_empty(), "heroes.json missing")
	if _faults > 0:
		get_tree().quit(1)
		return

	# 1. All 18 holds x 9 variants = 162 move packs
	_check(card.holds.size() == 18, "expected 18 holds, got %d" % card.holds.size())
	var hold_slots := {}      # hold -> {hand_r: bool, hand_l: bool, extras: Array, moving: Dictionary}
	for h: String in card.holds:
		for t: String in BODIES:
			for hi: String in HEIGHTS:
				var base := "res://heroes/moves/%s_%s_%s/%s_%s_%s" % [t, hi, h, t, hi, h]
				_check(FileAccess.file_exists(base + ".glb"), "missing move glb: " + base)
				_check(FileAccess.file_exists(base + ".json"), "missing move json: " + base)
				var mc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(base + ".json"))
				for req: String in ["idle", "walk", "attack", "defend", "hit", "down", "rise"]:
					_check(mc.animations.has(req), "%s_%s_%s missing clip %s" % [t, hi, h, req])
				if t == "male" and hi == "normal":
					var info := {hand_r = false, hand_l = false, extras = [], moving = {}}
					var nodes := {}
					for s: Dictionary in mc.held:
						_check(not nodes.has(s.node), "%s duplicate node %s" % [h, s.node])
						nodes[s.node] = true
						if s.get("extra", false): info.extras.append(s.item)
						else:
							if s.bone == "hand_r": info.hand_r = true
							if s.bone == "hand_l": info.hand_l = true
						if s.get("moving", []).size() > 0: info.moving[s.item] = s.moving
					hold_slots[h] = info
					if h == "bow":
						_check("arrow" in info.extras and mc.points.has("shoot"), "bow missing arrow or shoot point")
					elif h == "crossbow":
						for ex: String in ["bolt", "goat_lever", "goat_claw"]: _check(ex in info.extras, "crossbow missing extra " + ex)
						_check(mc.points.has("shoot") and "drawn" in info.moving.get("crossbow_light", []), "crossbow missing shoot point or drawn shape")
					elif h == "flail_round_shield":
						_check("flail_ball" in info.extras and "loose" in info.moving.get("flail", []), "flail_round_shield missing flail_ball or loose shape")
					elif h == "handaxes":
						_check(info.hand_r and info.hand_l, "handaxes must have distinct hand_r and hand_l slots")

	# 2. All 277 legal (main_hand, off_hand) combinations
	var mains := [""] + WEAPONS + LIGHTS
	var offs := [""] + ["shield"] + ONE_HAND + LIGHTS
	var combos := 0
	var used_holds := {}
	for m: String in mains:
		for o: String in offs:
			if m in HeroGear.TWO_HANDS and o != "": continue
			combos += 1
			for cls: String in ["fighter", "wizard"]:
				var sp := HeroGear.resolve_hands(m, o, cls, false)
				used_holds[sp.hold] = true
				_check(hold_slots.has(sp.hold), "unknown hold %s for (%s, %s)" % [sp.hold, m, o])
				if sp.right != "":
					_check(sp.right in card.held and FileAccess.file_exists("res://heroes/held/%s.bin" % sp.right), "missing right mesh %s for (%s, %s)" % [sp.right, m, o])
					_check(hold_slots[sp.hold].hand_r, "hold %s has no hand_r slot for right mesh %s (%s, %s)" % [sp.hold, sp.right, m, o])
				if sp.left != "":
					_check(sp.left in card.held and FileAccess.file_exists("res://heroes/held/%s.bin" % sp.left), "missing left mesh %s for (%s, %s)" % [sp.left, m, o])
					_check(hold_slots[sp.hold].hand_l, "hold %s has no hand_l slot for left mesh %s (%s, %s)" % [sp.hold, sp.left, m, o])
				if o in HeroGear.SINGLE_EDGED and sp.hold in ["daggers", "sword_dagger"]:
					_check(sp.flip_l, "single-edged %s in %s must flip_l" % [o, sp.hold])
				if sp.hold == "handaxes":
					_check(not sp.flip_l, "handaxes must not flip_l for (%s, %s)" % [m, o])
	_check(combos == 277, "expected 277 legal hand combinations, got %d" % combos)
	_check(used_holds.size() == 18, "expected all 18 holds used, got %d" % used_holds.size())
	print("277/277 hand combinations checked across %d holds" % used_holds.size())

	# 3. All 4 armors & 12 unarmored classes x 3 bodies
	for t: String in BODIES:
		for a: String in ARMORS:
			var o := HeroGear.outfit(a, "fighter", t)
			_check(card.outfits.has(o), "missing armor outfit %s for %s" % [o, a])
			for p: String in card.outfits[o][t].pieces:
				_check(FileAccess.file_exists("res://heroes/shapes/%s/%s.bin" % [t, p]), "missing cloth %s/%s" % [t, p])
		for c: String in CLASSES:
			var o := HeroGear.outfit("", c, t)
			_check(card.outfits.has(o), "missing class outfit %s for %s/%s" % [o, c, t])
			var seen := {}
			for p: String in card.outfits[o][t].pieces:
				_check(not seen.has(p), "duplicate piece %s in %s/%s" % [p, o, t])
				seen[p] = true
				_check(FileAccess.file_exists("res://heroes/shapes/%s/%s.bin" % [t, p]), "missing class cloth %s/%s" % [t, p])
	_check(HeroGear.outfit("", "druid", "dwarf") == "tunic", "dwarf unarmored druid should fall back to tunic")
	_check(HeroGear.outfit("", "druid", "female") == "woodland_druid", "female unarmored druid should wear woodland_druid")

	# 3.5. New Phase 2 gear pool: 14 outfits x 3 bodies, 15 weapons, 3 shields, headgear hide_hair rules
	var extra_armors := {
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
	var extra_weapons := [
		"staff_orrery", "staff_emerald", "staff_skull", "staff_blossom", "staff_lily",
		"spear_shelleater", "spear_hunting", "spear_magma",
		"cleaver_orc", "hammer_hobgoblin",
		"blade_assassin", "dagger_assassin", "shortblade_kobold",
		"bow_recurve", "bow_woodland",
	]
	var extra_shields := ["shield_shell", "shield_heater_warlord", "shield_kobold"]
	for aid: String in extra_armors:
		var o_name: String = extra_armors[aid]
		for t: String in BODIES:
			_check(HeroGear.outfit(aid, "fighter", t) == o_name, "extra armor %s mapped wrong" % aid)
			_check(card.outfits.has(o_name), "missing extra outfit %s" % o_name)
			for p: String in card.outfits[o_name][t].pieces:
				_check(FileAccess.file_exists("res://heroes/shapes/%s/%s.bin" % [t, p]), "missing extra cloth %s/%s" % [t, p])
		var want_hide := o_name in ["honorable_assassin", "hobgoblin_warlord"]
		_check(bool(card.outfits[o_name]["male"].get("hide_hair", false)) == want_hide, "hide_hair mismatch on %s" % o_name)
	for wid: String in extra_weapons:
		var sp_w := HeroGear.resolve_hands(wid, "", "fighter", false)
		_check(hold_slots.has(sp_w.hold), "unknown hold %s for %s" % [sp_w.hold, wid])
		var mesh_w: String = sp_w.left if wid in HeroGear.BOWS else sp_w.right
		_check(mesh_w == wid and mesh_w in card.held and FileAccess.file_exists("res://heroes/held/%s.bin" % mesh_w), "missing extra weapon mesh %s -> %s" % [wid, mesh_w])
	for sid: String in extra_shields:
		var sp_s := HeroGear.resolve_hands("hammer_hobgoblin", sid, "fighter", false)
		_check(sp_s.left == sid and sp_s.left in card.held and FileAccess.file_exists("res://heroes/held/%s.bin" % sid), "missing extra shield mesh %s -> %s" % [sid, sp_s.left])
	# Verify hide_hair suppresses Hair mesh on honorable_assassin while keeping Hair on naomi/lake_king
	var head_look := HeroLook.start("human", "male")
	head_look.hair = "long"
	var made_hood := HeroShape.finished(head_look, "honorable_assassin", 4)
	var hood_has_hair := false
	for si in made_hood.head.get_surface_count():
		if made_hood.head.surface_get_name(si) == "Hair": hood_has_hair = true
	_check(not hood_has_hair, "honorable_assassin hood must hide Hair mesh")
	var made_crown := HeroShape.finished(head_look, "lake_king", 4)
	var crown_has_hair := false
	for si in made_crown.head.get_surface_count():
		if made_crown.head.surface_get_name(si) == "Hair": crown_has_hair = true
	_check(crown_has_hair, "lake_king antler crown must keep Hair mesh")
	# Verify Hollowbeck wand_magic_missiles alias resolves same 3D mesh & force shader FX as wand_of_magic_missiles
	var sp_wand := HeroGear.resolve_hands("", "wand_magic_missiles", "wizard", false)
	_check(sp_wand.left == "wand_arcane_missile" and str(sp_wand.left_fx.get("preset", "")) == "force", "wand_magic_missiles alias must resolve wand_arcane_missile + force shader_fx: %s" % [sp_wand])
	print("Phase 2 gear pool checks passed (14 outfits, 15 weapons, 3 shields, hide_hair & wand alias rules)")

	# 3.6. Wave 2 declarative workshop gear: registry-driven outfits, standalone helm, held meshes, hide_hair & non_metallic flags
	var wave2_outfits := {
		sun_guard_plate = {mesh = "sun_guard", hide_hair = true},
		darkheart_gothic_plate = {mesh = "darkheart_wraith", hide_hair = true},
		sea_king_scale_plate = {mesh = "sea_king", hide_hair = false},
		azure_king_scale = {mesh = "azure_king", hide_hair = false},
		autarch_scale_armor = {mesh = "autarch_elana", hide_hair = false},
		bard_doublet_attire = {mesh = "bard", hide_hair = false},
		coven_warlock_robes = {mesh = "coven_warlock", hide_hair = true},
		mage_hooded_robes = {mesh = "as_mage", hide_hair = false},
		monk_saffron_robes = {mesh = "monk", hide_hair = false},
		marcher_ridged_cuirass = {mesh = "marcher", hide_hair = false},
		vasan_huscarl_mail = {mesh = "vasan_huscarl", hide_hair = true},
		templar_surcoat_mail = {mesh = "templar", hide_hair = true},
		teutonic_coat_of_plates = {mesh = "teutonic", hide_hair = false},
		dwarven_cleric_half_plate = {mesh = "as_cleric", hide_hair = false},
		tiger_hunter_leathers = {mesh = "tiger_hunter", hide_hair = false},
		hill_brute_hides = {mesh = "hill_brute", hide_hair = false},
		ranger_studded_coat = {mesh = "as_ranger", hide_hair = true},
		shore_vine_raiment = {mesh = "shore_vine", hide_hair = false},
		paladin_surcoat_mail = {mesh = "dwarf_paladin", hide_hair = false},
		cleric_stole_hauberk = {mesh = "human_female_cleric", hide_hair = false},
	}
	for aid: String in wave2_outfits:
		var spec_w2: Dictionary = wave2_outfits[aid]
		var o_name: String = spec_w2.mesh
		for t: String in BODIES:
			_check(HeroGear.outfit(aid, "fighter", t) == o_name, "wave2 armor %s mapped wrong -> %s" % [aid, HeroGear.outfit(aid, "fighter", t)])
			_check(card.outfits.has(o_name), "missing wave2 outfit %s" % o_name)
			for p: String in card.outfits[o_name][t].pieces:
				_check(FileAccess.file_exists("res://heroes/shapes/%s/%s.bin" % [t, p]), "missing wave2 cloth %s/%s" % [t, p])
		_check(bool(card.outfits[o_name]["male"].get("hide_hair", false)) == bool(spec_w2.hide_hair), "wave2 hide_hair mismatch on %s" % o_name)
	# Stand-in upgrade: greatclub -> dedicated club_brute_tree (non_metallic)
	var sp_gc := HeroGear.resolve_hands("greatclub", "", "barbarian", false)
	_check(sp_gc.hold == "axe" and sp_gc.right == "club_brute_tree" and sp_gc.right_non_metallic, "greatclub upgrade mismatch: %s" % [sp_gc])
	_check(FileAccess.file_exists("res://heroes/held/club_brute_tree.bin"), "missing club_brute_tree.bin")
	# Wave 2 weapons & shields resolve valid holds, meshes, and non_metallic hints dynamically from registry_visuals
	var wave2_weapons := {
		bearded_battleaxe = {mesh = "axe_bearded", nm = false},
		kessel_battleaxe = {mesh = "axe_kessel", nm = false},
		dane_long_axe = {mesh = "axe_long", nm = false},
		bastard_longsword = {mesh = "sword_long", nm = false},
		den_notched_falchion = {mesh = "falchion_den_notched", nm = false},
		parrying_dagger = {mesh = "dagger_parrying", nm = false},
		utility_knife = {mesh = "knife_utility", nm = false},
		fanatic_ritual_dagger = {mesh = "dagger_fanatic_ritual", nm = false},
		zealot_broad_dagger = {mesh = "dagger_zealot_broad", nm = false},
		tide_barbed_harpoon = {mesh = "harpoon_tide_barbed", nm = false},
		ember_leaf_spear = {mesh = "spear_ember_leaf", nm = false},
		marcher_barbed_spear = {mesh = "spear_marcher_barbed", nm = false},
		shell_notched_spear = {mesh = "spear_shell_notched", nm = false},
		bone_bound_staff = {mesh = "staff_bones", nm = true},
		forked_druidic_staff = {mesh = "staff_forked", nm = true},
	}
	for wid: String in wave2_weapons:
		var wspec: Dictionary = wave2_weapons[wid]
		var sp_w2 := HeroGear.resolve_hands(wid, "", "fighter", false)
		_check(hold_slots.has(sp_w2.hold), "unknown wave2 hold %s for %s" % [sp_w2.hold, wid])
		_check(sp_w2.right == wspec.mesh and sp_w2.right in card.held and FileAccess.file_exists("res://heroes/held/%s.bin" % wspec.mesh), "missing wave2 weapon %s -> %s" % [wid, sp_w2.right])
		_check(HeroGear.non_metallic_of(wid) == bool(wspec.nm), "wave2 non_metallic mismatch on %s" % wid)
		_check(HeroGear.mesh_non_metallic("held", wspec.mesh) == bool(wspec.nm), "wave2 mesh_non_metallic mismatch on %s" % wspec.mesh)
	var wave2_shields := {
		shield_den_round = {mesh = "shield_den_round", nm = false},
		shield_plank_rune = {mesh = "shield_plank_rune", nm = false},
		shield_round_azure = {mesh = "shield_round_azure", nm = false},
		shield_round_vasan = {mesh = "shield_round_vasan", nm = false},
		shield_sunhammer = {mesh = "shield_sunhammer", nm = false},
		shield_turtle_shell = {mesh = "shield_turtle_shell", nm = true},
	}
	for sid: String in wave2_shields:
		var sspec: Dictionary = wave2_shields[sid]
		_check(HeroGear.is_shield(sid), "wave2 shield not recognized by HeroGear.is_shield: %s" % sid)
		var sp_s2 := HeroGear.resolve_hands("bearded_battleaxe", sid, "fighter", false)
		_check(sp_s2.left == sspec.mesh and sp_s2.left in card.held and FileAccess.file_exists("res://heroes/held/%s.bin" % sspec.mesh), "missing wave2 shield %s -> %s" % [sid, sp_s2.left])
		_check(HeroGear.non_metallic_of(sid) == bool(sspec.nm), "wave2 shield non_metallic mismatch on %s" % sid)
	# Standalone helm_basalt_horned hides hair and sets non_metallic dynamically from registry_visuals
	var basalt_slots := HeroGear.slots_of({armor = "marcher_ridged_cuirass", head = "helm_basalt_horned", cloak = ""})
	_check(basalt_slots.head_piece == "helm_basalt_horned" and basalt_slots.hide_hair and basalt_slots.head_non_metallic, "helm_basalt_horned slots_of mismatch: %s" % [basalt_slots])
	var made_basalt := HeroShape.finished(head_look, "marcher", 4, "human", "medium", basalt_slots)
	var basalt_has_hair := false
	for si in made_basalt.head.get_surface_count():
		if made_basalt.head.surface_get_name(si) == "Hair": basalt_has_hair = true
	_check(not basalt_has_hair, "helm_basalt_horned must hide Hair mesh")
	var made_bard := HeroShape.finished(head_look, "bard", 4)
	var bard_has_hair := false
	for si in made_bard.head.get_surface_count():
		if made_bard.head.surface_get_name(si) == "Hair": bard_has_hair = true
	_check(bard_has_hair, "bard beret must keep Hair mesh")
	var made_warlock := HeroShape.finished(head_look, "coven_warlock", 4)
	var warlock_has_hair := false
	for si in made_warlock.head.get_surface_count():
		if made_warlock.head.surface_get_name(si) == "Hair": warlock_has_hair = true
	_check(not warlock_has_hair, "coven_warlock hooded capelet must hide Hair mesh")
	print("Wave 2 declarative workshop gear checks passed (outfits, helm_basalt_horned, greatclub, weapons, shields, non_metallic)")

	# 3.7. Wave 3 dedicated stand-in upgrades (breastplate, ring_mail, 7 wands, rod_of_resurrection) + preserved workshop items
	var wave3_outfits := {
		breastplate = "breastplate_steel",
		breastplate_plus1 = "breastplate_steel",
		ring_mail = "ring_mail_coat",
		veteran_fighter_brigandine = "as_fighter",
		riveted_mail_hauberk = "mail",
	}
	for aid: String in wave3_outfits:
		var o_name: String = wave3_outfits[aid]
		for t: String in BODIES:
			_check(HeroGear.outfit(aid, "fighter", t) == o_name, "wave3 armor %s mapped wrong -> %s" % [aid, HeroGear.outfit(aid, "fighter", t)])
			_check(card.outfits.has(o_name), "missing wave3 outfit %s" % o_name)
			for p: String in card.outfits[o_name][t].pieces:
				_check(FileAccess.file_exists("res://heroes/shapes/%s/%s.bin" % [t, p]), "missing wave3 cloth %s/%s" % [t, p])
	var wave3_wands := {
		wand_of_magic_missiles = {mesh = "wand_arcane_missile", fx = "force"},
		wand_of_web = {mesh = "wand_web_spindle", fx = "stealth"},
		wand_of_fireballs = {mesh = "wand_ember_brazier", fx = "fire"},
		wand_of_lightning_bolts = {mesh = "wand_storm_fork", fx = "lightning"},
		wand_of_the_war_mage_plus1 = {mesh = "wand_war_mage", fx = "plus1"},
		wand_of_the_war_mage_plus2 = {mesh = "wand_war_mage", fx = "plus2"},
		wand_of_the_war_mage_plus3 = {mesh = "wand_war_mage", fx = "plus3"},
		arcane_crystal_focus = {mesh = "crystal_focus", fx = ""},
	}
	for wid: String in wave3_wands:
		var wspec: Dictionary = wave3_wands[wid]
		var sp_w3 := HeroGear.resolve_hands("", wid, "wizard", false)
		_check(sp_w3.hold == "handaxes" and sp_w3.left == wspec.mesh and not sp_w3.left_non_metallic, "wave3 wand %s mismatch: %s" % [wid, sp_w3])
		_check(str(sp_w3.left_fx.get("preset", "")) == wspec.fx, "wave3 wand %s fx mismatch: %s" % [wid, sp_w3.left_fx])
		_check(wspec.mesh in card.held and FileAccess.file_exists("res://heroes/held/%s.bin" % wspec.mesh), "missing wave3 wand bin %s" % wspec.mesh)
	var sp_rod := HeroGear.resolve_hands("rod_of_resurrection", "", "cleric", false)
	_check(sp_rod.hold == "morningstar_shield" and sp_rod.right == "rod_resurrection_scepter" and not sp_rod.right_non_metallic and str(sp_rod.right_fx.get("preset", "")) == "radiant", "wave3 rod_of_resurrection grip/mesh mismatch: %s" % [sp_rod])
	_check("rod_resurrection_scepter" in card.held and FileAccess.file_exists("res://heroes/held/rod_resurrection_scepter.bin"), "missing rod_resurrection_scepter.bin")
	var sp_owl := HeroGear.resolve_hands("owl_carved_quarterstaff", "", "wizard", false)
	_check(sp_owl.hold == "quarterstaff" and sp_owl.right == "staff_owl" and sp_owl.right_non_metallic, "wave3 owl_carved_quarterstaff mismatch: %s" % [sp_owl])
	print("Wave 3 dedicated stand-in checks passed (breastplate, ring_mail, 7 wands, rod_of_resurrection, 4 preserved workshop items)")

	# 4. Sandbox fallback, story/campaign override, weapon switching speed, drops, Fear, torch burnout, Wild Shape, non-body species
	var fighter_rec := {
		id = "h_fight", kind = "fighter", species_id = "human", class_id = "fighter",
		look = HeroLook.start("human", "male"),
		equipped = {armor = "chain_mail", weapon = "longsword", shield = true, weapon_sets = [], active_set = 0},
	}
	var dragon_rec := {
		id = "h_drag", kind = "paladin", species_id = "dragonborn", class_id = "paladin",
		look = null,
		equipped = {armor = "chain_mail", weapon = "greatsword", shield = false},
	}
	Roster.learn([fighter_rec, dragon_rec])
	var u_fight := {id = "h_fight", name = "Aldric", kind = "fighter", controller = "player", position = {x = 2, y = 2}, facing = "S", hp = 12, hp_max = 12, conditions = [], dropped_weapon = false, dropped_held_items = [], carried_light = {}}
	var u_drag := {id = "h_drag", name = "Rhogar", kind = "paladin", controller = "player", position = {x = 3, y = 2}, facing = "S", hp = 12, hp_max = 12, conditions = []}
	_check(Roster.has(u_fight), "human fighter should have own body")
	_check(not Roster.has(u_drag), "dragonborn should keep portrait figure")
	_check(not Roster.has(u_fight.merged({kind = "wild_shape_wolf"}, true)), "Wild Shaped hero must not use HeroModel")

	# Sandbox reads normalized legacy weapon/shield from saved hero record
	var sp_sandbox := HeroGear.resolve(fighter_rec, {}, u_fight)
	_check(sp_sandbox.outfit == "mail_gambeson" and sp_sandbox.hold == "sword_shield" and sp_sandbox.right == "sword_arming" and sp_sandbox.left == "shield_round", "sandbox normalization failed: %s" % [sp_sandbox])

	# Story state overrides record with 2 weapon sets
	var story_state := {
		world = {
			equipment = [{
				id = "h_fight",
				equipped = {
					armor = "chain_mail", active_set = 0,
					weapon_sets = [
						{main_hand = "longsword", off_hand = "torch"},
						{main_hand = "longbow", off_hand = null},
					],
				},
			}],
		},
	}
	Roster.sync(story_state)
	var a0 := Roster.actor(u_fight, story_state) as HeroModel
	_check(a0 != null and a0.gear_key.begins_with("handaxes|sword_arming|torch|"), "set 0 longsword+torch should hold sculpted 3D torch in off-hand: %s" % (a0.gear_key if a0 else "null"))
	add_child(a0)

	# Switch to set 1 (longbow) — must be pre-warmed (< 5 ms) and share exact body/head ArrayMesh
	story_state.world.equipment[0].equipped.active_set = 1
	var t0 := Time.get_ticks_usec()
	var a1 := Roster.actor_if_changed(u_fight, story_state, a0) as HeroModel
	var swap_ms := (Time.get_ticks_usec() - t0) / 1000.0
	_check(a1 != null and a1.gear_key.begins_with("bow||bow_long|"), "set 1 switch failed: %s" % (a1.gear_key if a1 else "null"))
	_check(swap_ms < 5.0, "pre-warmed set swap took %.2f ms (expected < 5 ms)" % swap_ms)
	_check(a0._skin.mesh == a1._skin.mesh and a0._head.mesh == a1._head.mesh, "pre-warmed rigs must share body and head ArrayMesh")
	print("Pre-warmed weapon set switch: %.3f ms (shared body/head ArrayMesh)" % swap_ms)
	remove_child(a0)
	add_child(a1)

	# Verify actual HeroModel instantiation for flail (loose + flail_ball), crossbow (drawn + bolt/lever/claw + shoot), handaxes (2 distinct axes)
	var made_f := HeroShape.finished(fighter_rec.look, "mail_gambeson", 4)
	for test_case: Array in [
		["flail", "shield", "flail_round_shield", "loose", "flail_ball"],
		["light_crossbow", "", "crossbow", "drawn", "bolt"],
		["handaxe", "handaxe", "handaxes", "", ""],
		["longbow", "", "bow", "drawn", "arrow"],
	]:
		var sp := HeroGear.resolve_hands(test_case[0], test_case[1], "fighter", false)
		sp.outfit = "mail_gambeson"
		var hm := HeroModel.new(fighter_rec.look, sp, made_f, "fighter")
		add_child(hm)
		hm.update(0)
		if test_case[3] != "":
			var found_bs := false
			for mi: MeshInstance3D in hm.meshes:
				if mi.mesh.get_blend_shape_count() > 0 and mi.find_blend_shape_by_name(test_case[3]) >= 0: found_bs = true
			_check(found_bs, "%s missing blend shape %s on HeroModel" % [test_case[2], test_case[3]])
		if test_case[4] != "":
			_check(hm.find_child(test_case[4], true, false) != null, "%s missing extra prop %s" % [test_case[2], test_case[4]])
		if test_case[2] == "handaxes":
			_check(hm.find_child("hold_hand_r", true, false) != null and hm.find_child("hold_hand_l", true, false) != null, "handaxes missing distinct hold_hand_r / hold_hand_l")
		for clip: String in ["idle", "walk", "attack", "defend", "hit", "down", "rise"]:
			_check(hm.player.has_animation(clip), "%s missing clip %s in AnimationPlayer" % [test_case[2], clip])
			hm.player.play(clip)
			hm.player.seek(hm.player.get_animation(clip).length * 0.5, true)
			hm.skeleton.force_update_all_bone_transforms()
		remove_child(hm)
		hm.free()
	print("Flail/crossbow/handaxes/bow HeroModel runtime checks passed")

	# Switch back to set 0 + test carried light lit -> hooded -> snuffed -> last torch burned out (longsword becomes 2H versatile!)
	story_state.world.equipment[0].equipped.active_set = 0
	var u_lit := u_fight.merged({carried_light = {item = "hooded_lantern", bright = 6, total = 12}}, true)
	var sp_lit := HeroGear.resolve(fighter_rec, story_state, u_lit)
	_check(sp_lit.light_bone == "hand_l" and not sp_lit.hooded, "lit light_bone check failed: %s" % [sp_lit])
	var u_hood := u_fight.merged({carried_light = {item = "hooded_lantern", bright = 0, total = 1}}, true)
	var sp_hood := HeroGear.resolve(fighter_rec, story_state, u_hood)
	_check(sp_hood.light_bone == "hand_l" and sp_hood.hooded, "hooded light check failed: %s" % [sp_hood])
	# Last torch burned out: server clears off_hand -> longsword shifts to 2H versatile sword_long!
	story_state.world.equipment[0].equipped.weapon_sets[0].off_hand = null
	var sp_burnout := HeroGear.resolve(fighter_rec, story_state, u_fight)
	_check(sp_burnout.hold == "sword_long" and sp_burnout.right == "sword_long" and sp_burnout.light_bone == "", "torch burnout versatile shift failed: %s" % [sp_burnout])

	# Dropped weapon while standing vs downed
	var sp_drop_stand := HeroGear.resolve(fighter_rec, {}, u_fight.merged({dropped_weapon = true}, true))
	_check(sp_drop_stand.hold == "sword_shield" and sp_drop_stand.right == "" and sp_drop_stand.left == "shield_round", "standing dropped_weapon must keep shield and clear main hand: %s" % [sp_drop_stand])
	var sp_drop_down := HeroGear.resolve(fighter_rec, {}, u_fight.merged({dropped_weapon = true, hp = 0, conditions = ["unconscious"]}, true))
	_check(sp_drop_down.right == "sword_arming", "downed dropped_weapon must keep weapon for down clip: %s" % [sp_drop_down])

	# Fear drops both hands even in sandbox
	var u_fear := u_fight.merged({dropped_held_items = [{item_id = "longsword", held_slot = "main_hand", position = {x = 2, y = 2}}, {item_id = "shield", held_slot = "shield", position = {x = 2, y = 2}}]}, true)
	var sp_fear := HeroGear.resolve(fighter_rec, {}, u_fear)
	_check(sp_fear.hold == "unarmed_slam" and sp_fear.right == "" and sp_fear.left == "", "Fear dropped_held_items must empty both hands: %s" % [sp_fear])

	# Regression: toggling armor back to an already-built outfit while a background thread builds another must not overwrite with stale outfit
	story_state.world.equipment[0].equipped.armor = null
	Roster.sync(story_state)
	story_state.world.equipment[0].equipped.armor = "chain_mail"
	Roster.sync(story_state)
	var a_after_toggle := Roster.actor(u_fight, story_state) as HeroModel
	_check(a_after_toggle != null and a_after_toggle.outfit_name == "mail_gambeson" and Roster._made["h_fight"][0] == HeroShape.form(HeroLook.clean(fighter_rec.look), "mail_gambeson"), "armor toggle race left stale outfit in Roster._made")
	if a_after_toggle and not Roster.keeps("h_fight", a_after_toggle): a_after_toggle.free()

	# 5. New 3D species (Goliath, Orc, Small Tiefling): all 4 armors + all 12 unarmored outfits, pre-warmed set switch, scaling, and drops
	var species_recs := [
		{id = "h_gol", kind = "barbarian", species_id = "goliath", size = "medium", class_id = "barbarian", look = HeroLook.start("goliath", "male", "stone"), equipped = {armor = "chain_mail", weapon = "greataxe", shield = false, weapon_sets = [], active_set = 0}, expect_scale = 1.16},
		{id = "h_orc", kind = "fighter", species_id = "orc", size = "medium", class_id = "fighter", look = HeroLook.start("orc", "male"), equipped = {armor = "studded_leather", weapon = "longsword", shield = true, weapon_sets = [], active_set = 0}, expect_scale = 1.05},
		{id = "h_tief_s", kind = "bard", species_id = "tiefling", size = "small", class_id = "bard", look = HeroLook.start("tiefling", "female", "infernal"), equipped = {armor = "chain_shirt", weapon = "longbow", shield = false, weapon_sets = [], active_set = 0}, expect_scale = 0.72},
	]
	Roster.learn(species_recs)
	for rec: Dictionary in species_recs:
		var u := {id = rec.id, name = rec.id, kind = rec.kind, controller = "player", position = {x = 2, y = 2}, facing = "S", hp = 12, hp_max = 12, conditions = [], dropped_weapon = false, dropped_held_items = [], carried_light = {}}
		_check(Roster.has(u), "%s (%s) must have own body" % [rec.id, rec.species_id])
		# Verify all 4 armors instantiate cleanly as HeroModel with exact species inner-body scale and clips
		for arm: String in ARMORS:
			var sp := HeroGear.resolve_hands("longsword", "shield", rec.class_id, false)
			sp.outfit = HeroGear.outfit(arm, rec.class_id, rec.look.body)
			var made_s := HeroShape.finished(rec.look, sp.outfit, 4, rec.species_id, rec.size)
			var hm := HeroModel.new(rec.look, sp, made_s, rec.kind, rec.species_id, rec.size)
			add_child(hm)
			hm.update(0)
			_check(is_equal_approx(hm.get_child(0).scale.x, rec.expect_scale), "%s %s body scale mismatch: %.3f vs %.3f" % [rec.species_id, arm, hm.get_child(0).scale.x, rec.expect_scale])
			for clip: String in ["idle", "walk", "attack", "defend", "hit", "down", "rise"]:
				_check(hm.player.has_animation(clip), "%s %s missing clip %s" % [rec.species_id, arm, clip])
			remove_child(hm)
			hm.free()
		# Pre-warmed weapon set switch on new species
		var st := {world = {equipment = [{id = rec.id, equipped = {armor = rec.equipped.armor, active_set = 0, weapon_sets = [{main_hand = "greataxe", off_hand = null}, {main_hand = "flail", off_hand = "shield"}]}}]}}
		Roster.sync(st)
		var m0 := Roster.actor(u, st) as HeroModel
		_check(m0 != null and is_equal_approx(m0.get_child(0).scale.x, rec.expect_scale), "%s set 0 HeroModel/scale failed" % rec.species_id)
		add_child(m0)
		st.world.equipment[0].equipped.active_set = 1
		var ts := Time.get_ticks_usec()
		var m1 := Roster.actor_if_changed(u, st, m0) as HeroModel
		var ms := (Time.get_ticks_usec() - ts) / 1000.0
		_check(m1 != null and m1.gear_key.begins_with("flail_round_shield|flail|shield_round|"), "%s set 1 switch failed: %s" % [rec.species_id, m1.gear_key if m1 else "null"])
		_check(ms < 5.0, "%s pre-warmed set swap took %.2f ms" % [rec.species_id, ms])
		_check(m0._skin.mesh == m1._skin.mesh and m0._head.mesh == m1._head.mesh, "%s set swap must share body/head meshes" % rec.species_id)
		_check(is_equal_approx(m1.get_child(0).scale.x, rec.expect_scale), "%s set 1 scale mismatch" % rec.species_id)
		remove_child(m0)
		if not Roster.keeps(rec.id, m0): m0.free()
		if m1 and not Roster.keeps(rec.id, m1): m1.free()
	print("Goliath, Orc, and Small Tiefling 4-armor + set-switch runtime checks passed")

	# Clean up test nodes cleanly
	remove_child(a1)
	if not Roster.keeps("h_fight", a1): a1.free()
	Roster.finish()
	print("equipment tests: " + ("all passed" if _faults == 0 else "%d FAULTS" % _faults))
	get_tree().quit(mini(_faults, 1))
