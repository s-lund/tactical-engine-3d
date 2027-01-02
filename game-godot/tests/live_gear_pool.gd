extends Node
## Live windowed visual check for all 14 new Phase 2 outfits and 18 new held weapons/shields.
## Runs against a dedicated isolated rules server (never port 8000, never engine-backend/data).
##   godot --path game-godot --resolution 1920x1080 res://tests/live_gear_pool.tscn -- --data <temp> --out <shots>

var host := Host.new()
var link := Link.new()
var battle := Battle.new()
var args := {}
var faults := 0

func _fault(msg: String) -> void:
	faults += 1
	print("FAULT: " + msg)

func _check(cond: bool, msg: String) -> void:
	if not cond: _fault(msg)

func _ready() -> void:
	args = Cli.read()
	Ui.fit(get_window())
	var data_dir: String = args.get("data", ProjectSettings.globalize_path("user://live_gear_pool_data"))
	HeroShape.folder = data_dir.trim_suffix("/") + "_figures"
	DirAccess.make_dir_recursive_absolute(data_dir)
	DirAccess.make_dir_recursive_absolute(args.get("out", data_dir + "_shots"))
	add_child(host)
	add_child(link)
	add_child(battle)
	battle.sounds.muted = true
	battle.set_process(false)
	host.ready_at.connect(_run)
	host.failed.connect(func(why: String) -> void:
		_fault("host failed: " + why)
		get_tree().quit(1))
	host.start({data = data_dir})

func _settle(frames := 10) -> void:
	for i in frames:
		battle.step(1.0 / 30.0)
		await get_tree().process_frame

func _shot(file_name: String) -> void:
	await _settle(14)
	await RenderingServer.frame_post_draw
	var out_dir: String = args.get("out", ProjectSettings.globalize_path("user://live_gear_pool_shots"))
	var path := out_dir.path_join(file_name)
	get_viewport().get_texture().get_image().save_png(path)
	print("SHOT: " + path)

func _focus_heroes(zoom := 175.0, yaw := -3.0 * PI / 4.0) -> void:
	var sum := Vector3.ZERO
	var n := 0
	for f: Figure in battle.figures.values():
		if not f.scenery and f.unit.controller == "player":
			sum += f.position
			n += 1
	if n > 0:
		battle.stage.target_to = sum / n + Vector3(0, 0.9, 0)
		battle.stage.zoom_to = zoom
		battle.stage.yaw_to = yaw
		battle.stage.look(0)

func _long_hair_look(species: String, body: String, lineage: Variant = null) -> Dictionary:
	var l := HeroLook.start(species, body, lineage)
	var hairs: Array = HeroLook.card().hair.keys()
	for pref: String in ["long", "shoulder", "braid", "wavy", "mid"]:
		for k: String in hairs:
			if pref in k.to_lower():
				l.hair = k
				return l
	if not hairs.is_empty(): l.hair = hairs[0]
	return l

func _show_lineup(party_ids: Array, gear_rows: Array, file_name: String, zoom := 175.0, yaw := -3.0 * PI / 4.0) -> void:
	var err := await link.start("sandbox", party_ids)
	_check(err == "", "sandbox start failed for %s: %s" % [file_name, err])
	if err != "": return
	var sim := link.state.duplicate(true)
	sim.world = {equipment = gear_rows}
	battle.forget()
	battle.show_state(sim)
	battle.hud.visible = false
	await _settle(12)
	for row: Dictionary in gear_rows:
		var f: Figure = battle.figures.get(row.id)
		_check(f != null and f.actor is HeroModel, "%s: missing HeroModel for %s" % [file_name, row.id])
		if f != null and f.actor is HeroModel:
			var hm := f.actor as HeroModel
			var want_outfit := HeroGear.outfit(row.equipped.armor, "fighter", "male")
			_check(hm.outfit_name == want_outfit, "%s: %s outfit=%s want=%s" % [file_name, row.id, hm.outfit_name, want_outfit])
			print("%s -> %s: outfit=%s gear=%s" % [file_name, row.id, hm.outfit_name, hm.gear_key])
	_focus_heroes(zoom, yaw)
	await _shot(file_name)

func _eq_row(id: String, armor: String, main_h: Variant, off_h: Variant = null) -> Dictionary:
	return {
		id = id,
		equipped = {
			armor = armor,
			active_set = 0,
			weapon_sets = [{main_hand = main_h, off_hand = off_h}, {main_hand = null, off_hand = null}],
		},
	}

func _run(url: String) -> void:
	link.move_to(url)
	print("Live gear pool server ready at " + url)

	var specs := [
		{key = "male_wiz", name = "Aldric", species_id = "human", lineage = null, class_id = "wizard", look = _long_hair_look("human", "male")},
		{key = "fem_elf", name = "Naomi", species_id = "elf", lineage = "wood_elf", class_id = "sorcerer", look = _long_hair_look("elf", "female")},
		{key = "fem_hum", name = "Sylva", species_id = "human", lineage = null, class_id = "druid", look = _long_hair_look("human", "female")},
		{key = "dwarf_pal", name = "Thorek", species_id = "dwarf", lineage = null, class_id = "paladin", look = _long_hair_look("dwarf", "dwarf")},
		{key = "orc_war", name = "Kinkar", species_id = "orc", lineage = null, class_id = "fighter", look = _long_hair_look("orc", "male")},
		{key = "gol_bar", name = "Suduk", species_id = "goliath", lineage = "stone", class_id = "barbarian", look = _long_hair_look("goliath", "male", "stone")},
	]
	var ids := {}
	for sp: Dictionary in specs:
		var a := await link.ask(HTTPClient.METHOD_POST, "/characters", {
			name = sp.name, species_id = sp.species_id, lineage = sp.lineage, size = "medium",
			class_id = sp.class_id, background_id = "soldier",
			class_equipment = "A", background_equipment = "A", look = sp.look,
		})
		_check(a.ok and a.data is Dictionary, "create %s failed: %s" % [sp.key, a.error])
		if a.ok: ids[sp.key] = a.data.id
	if faults > 0:
		Roster.finish()
		get_tree().quit(1)
		return
	await Roster.ask(link)

	# Shot 1: Casters & Nature (isle_wizard_robe + staff_orrery, naomi_raiment + staff_emerald, dryad_garb + staff_blossom, isle_wizard_robe + staff_lily)
	await _show_lineup(
		[ids.male_wiz, ids.fem_elf, ids.fem_hum, ids.dwarf_pal],
		[
			_eq_row(ids.male_wiz, "isle_wizard_robe", "staff_orrery"),
			_eq_row(ids.fem_elf, "naomi_raiment", "staff_emerald"),
			_eq_row(ids.fem_hum, "dryad_garb", "staff_blossom"),
			_eq_row(ids.dwarf_pal, "isle_wizard_robe", "staff_lily"),
		],
		"01_casters_nature.png", 170.0, -3.0 * PI / 4.0
	)

	# Shot 2: Stealth & Light (assassin_doublet hood+blades, shelleater_shell_armor+spear+shield, kobold_fang_harness+shortblade+shield, salamander+magma spear)
	await _show_lineup(
		[ids.male_wiz, ids.gol_bar, ids.dwarf_pal, ids.fem_hum],
		[
			_eq_row(ids.male_wiz, "assassin_doublet", "blade_assassin", "dagger_assassin"),
			_eq_row(ids.gol_bar, "shelleater_shell_armor", "spear_shelleater", "shield_shell"),
			_eq_row(ids.dwarf_pal, "kobold_fang_harness", "shortblade_kobold", "shield_kobold"),
			_eq_row(ids.fem_hum, "salamander_girdle_bracers", "spear_magma"),
		],
		"02_stealth_light.png", 170.0, -3.0 * PI / 4.0
	)

	# Shot 3: Medium & Heavy Leaders (warlord crested helm+hammer+heater shield, lake_king antler crown+hunting spear, centaur+bow_recurve, brass_plate+bow_woodland)
	await _show_lineup(
		[ids.orc_war, ids.male_wiz, ids.fem_elf, ids.dwarf_pal],
		[
			_eq_row(ids.orc_war, "warlord_half_plate", "hammer_hobgoblin", "shield_heater_warlord"),
			_eq_row(ids.male_wiz, "lake_king_scale", "spear_hunting"),
			_eq_row(ids.fem_elf, "centaur_breastplate", "bow_recurve"),
			_eq_row(ids.dwarf_pal, "brass_plate_armor", "bow_woodland"),
		],
		"03_leaders_heavy.png", 170.0, -3.0 * PI / 4.0
	)

	# Shot 4: Orcish Warband & Dwarf checks (kinkaris tightened cowl+cleaver, suduk+hammer, gmung+skull staff, dwarf warlord crested helm)
	await _show_lineup(
		[ids.orc_war, ids.gol_bar, ids.dwarf_pal, ids.fem_hum],
		[
			_eq_row(ids.orc_war, "kinkaris_chain_mail", "cleaver_orc"),
			_eq_row(ids.gol_bar, "suduk_chain_mail", "hammer_hobgoblin"),
			_eq_row(ids.dwarf_pal, "gmung_hide_vest", "staff_skull"),
			_eq_row(ids.fem_hum, "warlord_half_plate", "cleaver_orc"),
		],
		"04_orc_warband.png", 170.0, -3.0 * PI / 4.0
	)

	# Shot 5: Opposite 3/4 view focusing on headgear & tightened cowl
	await _show_lineup(
		[ids.male_wiz, ids.orc_war, ids.fem_elf, ids.gol_bar],
		[
			_eq_row(ids.male_wiz, "assassin_doublet", "blade_assassin", "dagger_assassin"),
			_eq_row(ids.orc_war, "kinkaris_chain_mail", "cleaver_orc"),
			_eq_row(ids.fem_elf, "naomi_raiment", "staff_emerald"),
			_eq_row(ids.gol_bar, "lake_king_scale", "spear_hunting"),
		],
		"05_headgear_cowl_profile.png", 155.0, PI / 4.0
	)

	Roster.finish()
	print("live_gear_pool: " + ("ALL PASSED" if faults == 0 else "%d FAULTS" % faults))
	get_tree().quit(mini(faults, 1))
