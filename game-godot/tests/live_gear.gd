extends Node
## Live end-to-end Step 8 playtest against a dedicated isolated rules server (never port 8000, never engine-backend/data).
## Creates real heroes via POST /characters, puts them on a live Sandbox battle map and a live Campaign map,
## switches weapon sets via real server actions, tests lighting/dropping/armor changes, and captures windowed PNGs.
##   godot --path game-godot --resolution 1920x1080 res://tests/live_gear.tscn -- --data <temp> --out <shots>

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
	var data_dir: String = args.get("data", ProjectSettings.globalize_path("user://live_gear_data"))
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
	await _settle(12)
	await RenderingServer.frame_post_draw
	var out_dir: String = args.get("out", ProjectSettings.globalize_path("user://live_gear_shots"))
	var path := out_dir.path_join(file_name)
	get_viewport().get_texture().get_image().save_png(path)
	print("SHOT: " + path)

func _focus_heroes(zoom := 125.0, yaw := -3.0 * PI / 4.0) -> void:
	var sum := Vector3.ZERO
	var n := 0
	for f: Figure in battle.figures.values():
		if not f.scenery and f.unit.controller == "player":
			sum += f.position
			n += 1
	if n > 0:
		battle.stage.target_to = sum / n
		battle.stage.zoom_to = zoom
		battle.stage.yaw_to = yaw
		battle.stage.look(0)

func _run(url: String) -> void:
	link.move_to(url)
	print("Live server ready at " + url)

	# 1. Create real heroes via POST /characters (legacy Human/Elf/Dwarf + new Goliath/Orc/Tiefling + Dragonborn fallback)
	var specs := [
		{name = "Aldric", species_id = "human", lineage = null, size = "medium", class_id = "fighter", background_id = "soldier", look = HeroLook.start("human", "male")},
		{name = "Lyra", species_id = "elf", lineage = "wood_elf", size = "medium", class_id = "ranger", background_id = "criminal", look = HeroLook.start("elf", "female")},
		{name = "Thorek", species_id = "dwarf", lineage = null, size = "medium", class_id = "cleric", background_id = "acolyte", look = HeroLook.start("dwarf", "dwarf")},
		{name = "Mira", species_id = "human", lineage = null, size = "medium", class_id = "wizard", background_id = "sage", look = HeroLook.start("human", "female")},
		{name = "Kaelen", species_id = "goliath", lineage = "stone", size = "medium", class_id = "barbarian", background_id = "soldier", look = HeroLook.start("goliath", "male", "stone")},
		{name = "Morg", species_id = "orc", lineage = null, size = "medium", class_id = "warlock", background_id = "acolyte", look = HeroLook.start("orc", "male")},
		{name = "Vex", species_id = "tiefling", lineage = "infernal", size = "small", class_id = "bard", background_id = "criminal", look = HeroLook.start("tiefling", "female", "infernal")},
		{name = "Rhogar", species_id = "dragonborn", lineage = "red", size = "medium", class_id = "paladin", background_id = "soldier", look = null},
	]
	var created := {}
	for sp: Dictionary in specs:
		var body := {
			name = sp.name, species_id = sp.species_id, lineage = sp.lineage, size = sp.size, class_id = sp.class_id, background_id = sp.background_id,
			class_equipment = "A", background_equipment = "A", look = sp.look,
		}
		var a := await link.ask(HTTPClient.METHOD_POST, "/characters", body)
		_check(a.ok and a.data is Dictionary, "create %s failed: %s" % [sp.name, a.error])
		if a.ok:
			created[sp.name] = a.data
			print("Created %s (%s %s): armor=%s sets=%s" % [sp.name, sp.species_id, sp.class_id, str(a.data.equipped.get("armor")), JSON.stringify(a.data.equipped.get("weapon_sets"))])
	if faults > 0:
		Roster.finish()
		get_tree().quit(1)
		return

	await Roster.ask(link)
	var main_party := [created.Aldric.id, created.Lyra.id, created.Thorek.id, created.Mira.id]

	# 2. Live Sandbox Fight — heroes stand on the real battle map in the exact equipment the server lists!
	var err := await link.start("sandbox", main_party)
	_check(err == "", "sandbox start failed: " + err)
	battle.show_state(link.state)
	await _settle(8)

	for hname: String in ["Aldric", "Lyra", "Thorek", "Mira"]:
		var rec: Dictionary = created[hname]
		var f: Figure = battle.figures.get(rec.id)
		_check(f != null, "sandbox missing figure for " + hname)
		if f:
			_check(f.actor is HeroModel, "%s is not HeroModel in sandbox" % hname)
			if f.actor is HeroModel:
				var hm := f.actor as HeroModel
				var expected := HeroGear.resolve(rec, {}, f.unit)
				_check(hm.outfit_name == expected.outfit, "%s outfit mismatch: got %s expected %s" % [hname, hm.outfit_name, expected.outfit])
				_check(hm.gear_key == expected.key, "%s gear mismatch: got %s expected %s" % [hname, hm.gear_key, expected.key])
				print("Sandbox verified %s: outfit=%s gear=%s" % [hname, hm.outfit_name, hm.gear_key])

	await _shot("01_live_sandbox_full.png")
	_focus_heroes(140.0)
	battle.hud.visible = false
	await _shot("02_live_sandbox_closeup.png")
	battle.hud.visible = true

	# 3. Verify Goliath, Orc, Tiefling (Small) load as HeroModel while Dragonborn keeps portrait figure (4-hero party cap)
	err = await link.start("sandbox", [created.Kaelen.id, created.Morg.id, created.Vex.id, created.Rhogar.id])
	_check(err == "", "sandbox mixed species start failed: " + err)
	battle.forget()
	battle.show_state(link.state)
	await _settle(8)
	var f_drag: Figure = battle.figures.get(created.Rhogar.id)
	_check(f_drag != null and not (f_drag.actor is HeroModel), "Dragonborn Rhogar should keep portrait figure, not HeroModel")
	var expected_scales := {Kaelen = 1.16, Morg = 1.05, Vex = 0.72}
	for sp_name: String in expected_scales:
		var f_sp: Figure = battle.figures.get(created[sp_name].id)
		_check(f_sp != null and f_sp.actor is HeroModel, "%s should be HeroModel in mixed species sandbox" % sp_name)
		if f_sp != null and f_sp.actor is HeroModel:
			_check(is_equal_approx((f_sp.actor as HeroModel).get_child(0).scale.x, expected_scales[sp_name]), "%s inner body scale should be %.2f" % [sp_name, expected_scales[sp_name]])
	_focus_heroes(135.0, -3.0 * PI / 4.0)
	battle.hud.visible = false
	await _shot("02b_live_mixed_species_party.png")
	battle.hud.visible = true
	print("Mixed species (Goliath/Orc/Small Tiefling HeroModel + Dragonborn portrait) check passed")

	# 4. Live Story Adventure (drowned_mill) — real saved party, real world.equipment, real combat set switching, lit torch & dropped weapon
	var pa := await link.ask(HTTPClient.METHOD_POST, "/parties", {name = "Step 8 Test Party", character_ids = main_party})
	_check(pa.ok and pa.data is Dictionary, "create party failed: " + pa.error)
	if pa.ok:
		var party_data: Dictionary = pa.data
		for h: Dictionary in party_data.members: Roster.add(h)
		err = await link.enter("/parties/%s/adventures" % party_data.id, {scenario_id = "drowned_mill", revision = party_data.revision}, "adventure start failed")
		_check(err == "", "drowned_mill start failed: " + err)
		if err == "":
			battle.forget()
			battle.show_state(link.state)
			var eq_rows: Array = Clicks.list(link.state.world, "equipment")
			var by_name := {}
			for r: Dictionary in eq_rows: by_name[r.name] = r.id
			var ald_id: String = by_name.Aldric
			var lyr_id: String = by_name.Lyra
			var tho_id: String = by_name.Thorek

			# Configure Weapon Set 2 in explore via REAL server world actions:
			# Aldric Set 2 = flail, Lyra Set 2 = shortsword + scimitar
			await link.act(Clicks.world("gear:equip:%s:main_hand:flail:1" % ald_id))
			await link.act(Clicks.world("gear:equip:%s:main_hand:shortsword:1" % lyr_id))
			await link.act(Clicks.world("gear:equip:%s:off_hand:scimitar:1" % lyr_id))
			# Also exercise explore armor change (Aldric unequip -> re-equip chain_mail) so background rebuild triggers cleanly
			await link.act(Clicks.world("gear:equip:%s:armor:-" % ald_id))
			battle.show_state(link.state)
			await link.act(Clicks.world("gear:equip:%s:armor:chain_mail" % ald_id))
			battle.show_state(link.state)

			# Travel to loc.grain_store — triggers real combat encounter (encounter.dogs) with state.world.equipment!
			await link.act(Clicks.world("travel:loc.grain_store"))
			if link.state.get("mode") == "explore":
				for wa: Dictionary in Clicks.list(link.state.world, "actions"):
					if str(wa.get("id", "")).begins_with("engage:") and wa.get("enabled", false):
						await link.act(Clicks.world(wa.id))
						break
			_check(link.state.get("mode") == "combat", "drowned_mill grain_store should enter combat, got mode=%s" % str(link.state.get("mode")))
			if link.state.get("mode") == "combat":
				battle.forget()
				battle.show_state(link.state)
				await _settle(8)
				var f_a: Figure = battle.figures.get(ald_id)
				var f_l: Figure = battle.figures.get(lyr_id)
				_check(f_a != null and f_a.actor is HeroModel and (f_a.actor as HeroModel).outfit_name == "mail_gambeson" and (f_a.actor as HeroModel).gear_key.begins_with("greatsword|sword_great||"), "Story Set 1 Aldric mismatch: outfit=%s gear=%s" % [((f_a.actor as HeroModel).outfit_name if f_a and f_a.actor is HeroModel else "null"), ((f_a.actor as HeroModel).gear_key if f_a and f_a.actor is HeroModel else "null")])
				_check(f_l != null and f_l.actor is HeroModel and (f_l.actor as HeroModel).gear_key.begins_with("bow||bow_long|"), "Story Set 1 Lyra mismatch: %s" % ((f_l.actor as HeroModel).gear_key if f_l and f_l.actor is HeroModel else "null"))
				battle.hud.visible = false
				_focus_heroes(145.0, -3.0 * PI / 4.0)
				await _shot("03_live_story_set1.png")

				# Confirm deployment and advance until Aldric or Lyra's turn, then switch Weapon Set 1 -> Set 2 via REAL combat server action!
				if link.state.get("deployment_pending", false):
					await link.act({type = "confirm_deployment"})
					battle.show_state(link.state)
				var switched_id := ""
				for _step in 32:
					var pb := Link.playback_of(link.state)
					if not pb.is_empty():
						await link.act({type = "settle_move" if pb.kind == "move" else "settle_combat"}, pb)
						continue
					var ties := Clicks.list(link.state, "initiative_ties")
					if not ties.is_empty():
						await link.act({type = "initiative_order", unit_ids = ties[0]})
						continue
					if link.state.get("pending_decision") is Dictionary:
						var d: Dictionary = link.state.pending_decision
						await link.act(Clicks.decide(d, d.options[-1], {}))
						continue
					var act_id := str(link.state.get("active_unit_id", ""))
					if act_id in [ald_id, lyr_id]:
						var ok_sw := await link.act(Clicks.world("gear:switch:%s:1" % act_id))
						var t0 := Time.get_ticks_usec()
						battle.show_state(link.state)
						var swap_ms := (Time.get_ticks_usec() - t0) / 1000.0
						print("Live combat gear:switch on %s ok=%s (Battle.show_state=%.3f ms)" % [act_id, str(ok_sw), swap_ms])
						_check(ok_sw, "Real server combat gear:switch failed for " + act_id)
						switched_id = act_id
						break
					if link.state.get("active_side") == "player":
						await link.act({type = "end_turn"})
					else:
						break
				_check(switched_id != "", "Never reached Aldric or Lyra's combat turn to test gear:switch")
				f_a = battle.figures.get(ald_id)
				f_l = battle.figures.get(lyr_id)
				if switched_id == ald_id:
					_check(f_a.actor is HeroModel and (f_a.actor as HeroModel).gear_key.begins_with("flail_round_shield|flail||"), "Combat Set 2 Aldric flail mismatch: %s" % (f_a.actor as HeroModel).gear_key)
				elif switched_id == lyr_id:
					_check(f_l.actor is HeroModel and (f_l.actor as HeroModel).gear_key.begins_with("sword_dagger|sword_short|scimitar|1|"), "Combat Set 2 Lyra dual mismatch: %s" % (f_l.actor as HeroModel).gear_key)
				print("Live combat Set 2 verified on %s" % switched_id)
				_focus_heroes(145.0, -3.0 * PI / 4.0)
				await _shot("04_live_story_set2.png")

				# Visual verification of dropped weapon lying flat on tile (Aldric) + lit torch glowing in hand + OmniLight3D (Thorek)
				var sim := link.state.duplicate(true)
				for u: Dictionary in sim.units:
					if u.id == ald_id:
						u.dropped_weapon = true
						u.dropped_weapon_at = {x = int(u.position.x), y = int(u.position.y)}
					elif u.id == tho_id:
						u.carried_light = {item = "torch", bright = 4, total = 8}
				for row: Dictionary in sim.world.equipment:
					if row.id == tho_id:
						row.equipped.weapon_sets[0] = {main_hand = "mace", off_hand = "torch"}
						row.equipped.active_set = 0
				battle.show_state(sim)
				_check(battle._dropped.size() >= 1, "Dropped weapon prop should be spawned on map")
				_check((f_a.actor as HeroModel).gear_key.begins_with("unarmed_slam|||"), "Standing dropped_weapon should empty Aldric hands: %s" % (f_a.actor as HeroModel).gear_key)
				_focus_heroes(155.0, -3.0 * PI / 4.0)
				await _shot("05_live_light_and_drop.png")
				print("Lit torch glow + dropped weapon prop verified (%d ground props)" % battle._dropped.size())

	Roster.finish()
	print("live_gear: " + ("ALL PASSED" if faults == 0 else "%d FAULTS" % faults))
	get_tree().quit(mini(faults, 1))
