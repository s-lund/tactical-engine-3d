extends Node
## Live windowed Vulkan QA for Wave 2 declarative workshop gear:
##   1) Trade at Dax's Emporium with Wave 2 2D icons + live 3D HeroStand try-on (sun_guard_plate)
##   2) Real HTTP Staged Barter buy + Equipment/Gear 3D HeroStand (sun_guard_plate + bearded_battleaxe + shield_sunhammer)
##   3) Real HTTP Equip standalone helm_basalt_horned + marcher_ridged_cuirass + dedicated greatclub (club_brute_tree)
##   4) 3D Hero Lineup A (sun_guard, bard beret, coven_warlock hood, sea_king crown + harpoon + azure shield)
##   5) 3D Hero Lineup B (darkheart_armored + bastard sword, autarch_elana + dane axe, marcher + helm_basalt_horned + greatclub, templar + ember spear + turtle shield)
##
##   godot_console --path game-godot --resolution 1600x900 res://tests/live_wave2_gear.tscn \
##     -- --url http://127.0.0.1:18462 --campaign <id> --out <shots_dir> --figures <fig_dir>

var link := Link.new()
var battle := Battle.new()
var args := {}
var faults := 0

func _fault(msg: String) -> void:
	faults += 1
	printerr("WAVE2_QA_FAIL: " + msg)

func _check(cond: bool, msg: String) -> void:
	if not cond: _fault(msg)

func _ready() -> void:
	args = Cli.read()
	Ui.fit(get_window())
	var out_dir: String = args.get("out", ProjectSettings.globalize_path("user://live_wave2_shots"))
	var fig_dir: String = args.get("figures", ProjectSettings.globalize_path("user://live_wave2_figures"))
	HeroShape.folder = fig_dir
	DirAccess.make_dir_recursive_absolute(out_dir)
	DirAccess.make_dir_recursive_absolute(fig_dir)
	add_child(link)
	add_child(battle)
	battle.visible = true
	battle.hud.visible = true
	battle.sounds.muted = true
	battle.set_process(false)
	call_deferred("_run", out_dir)

func _wait_stand(stand: HeroStand, label: String) -> void:
	if not is_instance_valid(stand): return
	var t0 := Time.get_ticks_msec()
	while stand.busy() and Time.get_ticks_msec() - t0 < 25000:
		await get_tree().create_timer(0.1).timeout
	for _i in range(8):
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	print("WAVE2_QA: HeroStand ready for %s (%dms)" % [label, Time.get_ticks_msec() - t0])

func _shot(out_dir: String, fname: String) -> void:
	for _i in range(6):
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var path := out_dir.path_join(fname)
	get_viewport().get_texture().get_image().save_png(path)
	print("WAVE2_QA_SHOT: " + path)

func _settle(frames := 12) -> void:
	for _i in frames:
		battle.step(1.0 / 30.0)
		await get_tree().process_frame

func _focus_heroes(zoom := 165.0, yaw := -3.0 * PI / 4.0) -> void:
	var sum := Vector3.ZERO
	var n := 0
	for f: Figure in battle.figures.values():
		if not f.scenery and f.unit.controller == "player":
			sum += f.position
			n += 1
	if n > 0:
		battle.stage.target_to = sum / n + Vector3(0, 0.92, 0)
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

func _eq_row(id: String, armor: String, main_h: Variant, off_h: Variant = null, head_slot: Variant = null) -> Dictionary:
	return {
		id = id,
		equipped = {
			armor = armor,
			head = head_slot,
			active_set = 0,
			weapon_sets = [{main_hand = main_h, off_hand = off_h}, {main_hand = null, off_hand = null}],
		},
	}

func _show_lineup(out_dir: String, party_ids: Array, gear_rows: Array, fname: String, zoom := 165.0, yaw := -3.0 * PI / 4.0) -> void:
	var err := await link.start("sandbox", party_ids)
	_check(err == "", "sandbox start failed for %s: %s" % [fname, err])
	if err != "": return
	var sim := link.state.duplicate(true)
	if not sim.has("title"): sim.title = ""
	if not sim.has("log"): sim.log = []
	sim.world = {equipment = gear_rows}
	battle.forget()
	battle.show_state(sim)
	battle.hud.visible = false
	await _settle(14)
	for row: Dictionary in gear_rows:
		var f: Figure = battle.figures.get(row.id)
		_check(f != null and f.actor is HeroModel, "%s: missing HeroModel for %s" % [fname, row.id])
		if f != null and f.actor is HeroModel:
			var hm := f.actor as HeroModel
			print("%s -> %s: outfit=%s gear=%s" % [fname, row.id, hm.outfit_name, hm.gear_key])
	_focus_heroes(zoom, yaw)
	await _settle(10)
	await _shot(out_dir, fname)

func _run(out_dir: String) -> void:
	var backend: String = args.get("url", "http://127.0.0.1:18462")
	var cid: String = args.get("campaign", "")
	if cid == "":
		_fault("Missing --campaign <id>")
		get_tree().quit(2)
		return
	link.move_to(backend)
	print("WAVE2_QA: Connecting to %s campaign=%s" % [backend, cid])

	# 1) Resume campaign over REAL HTTP & load roster
	var res_cv := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/resume", {})
	_check(res_cv.get("ok", false) and res_cv.get("data") is Dictionary and (res_cv.data as Dictionary).has("id"), "Resume failed: %s" % str(res_cv))
	if faults > 0:
		get_tree().quit(3)
		return
	await Roster.ask(link)
	var cv: Dictionary = res_cv.data
	var st := {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
	battle.state = st
	battle.hud.show_state(st)
	await get_tree().create_timer(0.3).timeout

	# Pick Fighter (Alden) as buyer
	var fighter_row := {}
	for row: Dictionary in cv.equipment:
		if str(row.get("name", "")) == "Alden":
			fighter_row = row
			break
	if fighter_row.is_empty(): fighter_row = cv.equipment[0]
	var fid := str(fighter_row.id)

	# 2) Open Trade at Dax's Emporium -> Verify Wave 2 offers & 2D icons -> Live 3D Try-On sun_guard_plate
	var tr: Camp.Trade = battle.hud.camp.trade
	tr.buyer = fid
	tr.open_shop("shop.bmu.dax")
	await get_tree().create_timer(0.4).timeout
	await _wait_stand(tr._stand, "trade_initial")
	var shop_now: Dictionary = tr._resolve_shop(cv)
	var offer_by_item := {}
	for o: Dictionary in Clicks.list(shop_now, "offers"):
		offer_by_item[str(o.get("item", ""))] = o

	var want_buy := ["sun_guard_plate", "bearded_battleaxe", "shield_sunhammer", "helm_basalt_horned", "marcher_ridged_cuirass", "greatclub"]
	for iid: String in want_buy:
		_check(offer_by_item.has(iid), "Dax missing Wave 2 offer: %s" % iid)
		if offer_by_item.has(iid):
			_check(ItemGrid.icon_of(offer_by_item[iid]) != null, "Missing Godot 2D icon for Wave 2 item: %s" % iid)
	if faults > 0:
		get_tree().quit(4)
		return

	# Stage buying Wave 2 showcase set and try-on sun_guard_plate on HeroStand
	for iid: String in ["sun_guard_plate", "bearded_battleaxe", "shield_sunhammer", "helm_basalt_horned"]:
		tr.stage_buy(offer_by_item[iid], 1)
	tr._refresh_cart_ui()
	tr._refresh_try_on(offer_by_item["sun_guard_plate"])
	tr._refresh_inspector(offer_by_item["sun_guard_plate"], "shop")
	await _wait_stand(tr._stand, "trade_try_on_sun_guard")
	await _shot(out_dir, "01_godot_trade_dax_sun_guard.png")

	# Commit barter over REAL HTTP
	var b_intent := tr.barter_intent(str(shop_now.get("id", "shop.bmu.dax")), fid)
	var res_barter := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = b_intent}, Link.LONG)
	_check(res_barter.get("ok", false) and res_barter.get("data") is Dictionary and int(res_barter.data.get("revision", 0)) > int(cv.revision), "Barter 1 failed: %s" % str(res_barter))
	if faults > 0:
		get_tree().quit(5)
		return
	cv = res_barter.data
	tr.clear_cart()

	# Also buy marcher_ridged_cuirass + greatclub in a second barter (sell pack/greatsword for capacity headroom)
	st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
	battle.state = st
	battle.hud.show_state(st)
	await tr._request_shop(cv, "shop.bmu.dax")
	await get_tree().create_timer(0.3).timeout
	var shop2: Dictionary = tr._resolve_shop(cv)
	var o2 := {}
	for o: Dictionary in Clicks.list(shop2, "offers"): o2[str(o.get("item", ""))] = o
	_check(o2.has("marcher_ridged_cuirass") and o2.has("greatclub"), "Dax shop2 missing marcher_ridged_cuirass/greatclub (got %d offers)" % o2.size())
	if faults > 0:
		get_tree().quit(6)
		return
	var f_row2 := {}
	for r: Dictionary in cv.equipment:
		if str(r.id) == fid: f_row2 = r
	for si: Dictionary in tr._hero_grid_items(shop2, f_row2, fid):
		if str(si.get("item", si.get("id", ""))) in ["dungeoneers_pack", "greatsword"]:
			tr.stage_sell(si, 1)
	tr.stage_buy(o2["marcher_ridged_cuirass"], 1)
	tr.stage_buy(o2["greatclub"], 1)
	var b2_intent := tr.barter_intent(str(shop2.get("id", "shop.bmu.dax")), fid)
	var res_b2 := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = b2_intent}, Link.LONG)
	_check(res_b2.get("ok", false) and res_b2.get("data") is Dictionary and int(res_b2.data.get("revision", 0)) > int(cv.revision), "Barter 2 failed: %s" % str(res_b2))
	if faults > 0:
		get_tree().quit(6)
		return
	cv = res_b2.data
	tr.clear_cart()
	tr.close()

	# 3) Equip sun_guard_plate + bearded_battleaxe + shield_sunhammer over REAL HTTP -> Open Gear sheet + HeroStand!
	for payload: Dictionary in [
		{type = "equip", hero = fid, slot = "armor", item = "sun_guard_plate"},
		{type = "equip", hero = fid, slot = "head", item = null},
		{type = "equip", hero = fid, slot = "main_hand", item = "bearded_battleaxe", preset = 0},
		{type = "equip", hero = fid, slot = "off_hand", item = "shield_sunhammer", preset = 0},
	]:
		var ri := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = payload}, Link.LONG)
		_check(ri.get("ok", false) and ri.get("data") is Dictionary and (ri.data as Dictionary).has("revision"), "Equip 1 failed %s -> %s" % [str(payload), str(ri)])
		if faults > 0:
			get_tree().quit(7)
			return
		cv = ri.data

	st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
	battle.state = st
	battle.hud.gear.who = fid
	battle.hud.show_state(st)
	battle.hud.gear.open()
	await get_tree().create_timer(0.4).timeout
	battle.hud.gear._refresh_try_on(st, {})
	for r: Dictionary in cv.equipment:
		if str(r.id) == fid:
			for it: Dictionary in Clicks.list(r, "carried"):
				if str(it.get("id", "")) == "sun_guard_plate":
					battle.hud.gear._refresh_inspector(st, it)
					break
	await _wait_stand(battle.hud.gear._stand, "gear_sun_guard_inspected")
	await _shot(out_dir, "02_godot_gear_sun_guard_axe_shield.png")

	# 4) Equip marcher_ridged_cuirass + standalone helm_basalt_horned + upgraded greatclub (club_brute_tree) over REAL HTTP!
	for payload: Dictionary in [
		{type = "equip", hero = fid, slot = "armor", item = "marcher_ridged_cuirass"},
		{type = "equip", hero = fid, slot = "head", item = "helm_basalt_horned"},
		{type = "equip", hero = fid, slot = "off_hand", item = null, preset = 0},
		{type = "equip", hero = fid, slot = "main_hand", item = "greatclub", preset = 0},
	]:
		var ri := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = payload}, Link.LONG)
		_check(ri.get("ok", false) and ri.get("data") is Dictionary and (ri.data as Dictionary).has("revision"), "Equip 2 failed %s -> %s" % [str(payload), str(ri)])
		if faults > 0:
			get_tree().quit(8)
			return
		cv = ri.data

	st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
	battle.state = st
	battle.hud.gear.who = fid
	battle.hud.show_state(st)
	await get_tree().create_timer(0.4).timeout
	battle.hud.gear._refresh_try_on(st, {})
	for r: Dictionary in cv.equipment:
		if str(r.id) == fid:
			for it: Dictionary in Clicks.list(r, "carried"):
				if str(it.get("id", "")) == "helm_basalt_horned":
					battle.hud.gear._refresh_inspector(st, it)
					break
	await _wait_stand(battle.hud.gear._stand, "gear_basalt_inspected")
	await _shot(out_dir, "03_godot_gear_basalt_helm_greatclub.png")
	battle.hud.gear.close()

	# 5) 3D Multi-Hero Lineups on real battle map verifying hair/helm/beret/hood/bun & weapon/shield attachment
	var lineup_specs := [
		{key = "hm_f", name = "Varek", species_id = "human", lineage = null, class_id = "fighter", look = _long_hair_look("human", "male")},
		{key = "ef_b", name = "Lyra", species_id = "elf", lineage = "high_elf", class_id = "bard", look = _long_hair_look("elf", "female")},
		{key = "hf_w", name = "Mora", species_id = "human", lineage = null, class_id = "warlock", look = _long_hair_look("human", "female")},
		{key = "dw_c", name = "Torin", species_id = "dwarf", lineage = null, class_id = "cleric", look = _long_hair_look("dwarf", "dwarf")},
	]
	var ids := {}
	for sp: Dictionary in lineup_specs:
		var a := await link.ask(HTTPClient.METHOD_POST, "/characters", {
			name = sp.name, species_id = sp.species_id, lineage = sp.lineage, size = "medium",
			class_id = sp.class_id, background_id = "soldier",
			class_equipment = "A", background_equipment = "A", look = sp.look,
		})
		_check(a.ok and a.data is Dictionary, "create %s failed: %s" % [sp.key, a.error])
		if a.ok: ids[sp.key] = a.data.id
	if faults > 0:
		Roster.finish()
		get_tree().quit(9)
		return
	await Roster.ask(link)

	# Lineup A: sun_guard_plate (closed helm hides hair) + bearded_battleaxe + shield_sunhammer,
	#           bard_doublet_attire (beret keeps hair) + parrying_dagger,
	#           coven_warlock_robes (hooded capelet hides hair) + forked_druidic_staff,
	#           sea_king_scale_plate (open crown keeps hair) + tide_barbed_harpoon + shield_round_azure
	await _show_lineup(
		out_dir,
		[ids.hm_f, ids.ef_b, ids.hf_w, ids.dw_c],
		[
			_eq_row(ids.hm_f, "sun_guard_plate", "bearded_battleaxe", "shield_sunhammer"),
			_eq_row(ids.ef_b, "bard_doublet_attire", "parrying_dagger"),
			_eq_row(ids.hf_w, "coven_warlock_robes", "forked_druidic_staff"),
			_eq_row(ids.dw_c, "sea_king_scale_plate", "tide_barbed_harpoon", "shield_round_azure"),
		],
		"04_godot_wave2_lineup_front.png", 160.0, -3.0 * PI / 4.0
	)

	# Lineup B: darkheart_gothic_plate (greathelm hides hair) + bastard_longsword + shield_round_vasan,
	#           autarch_scale_armor (keep_head=false strips bun) + dane_long_axe,
	#           marcher_ridged_cuirass + standalone helm_basalt_horned (hides hair) + greatclub (club_brute_tree),
	#           templar_surcoat_mail (helm hides hair) + ember_leaf_spear + shield_turtle_shell
	await _show_lineup(
		out_dir,
		[ids.hm_f, ids.ef_b, ids.hf_w, ids.dw_c],
		[
			_eq_row(ids.hm_f, "darkheart_gothic_plate", "bastard_longsword", "shield_round_vasan"),
			_eq_row(ids.ef_b, "autarch_scale_armor", "dane_long_axe"),
			_eq_row(ids.hf_w, "marcher_ridged_cuirass", "greatclub", null, "helm_basalt_horned"),
			_eq_row(ids.dw_c, "templar_surcoat_mail", "ember_leaf_spear", "shield_turtle_shell"),
		],
		"05_godot_wave2_lineup_dark_nordic.png", 160.0, -3.0 * PI / 4.0
	)

	Roster.finish()
	if faults > 0:
		get_tree().quit(10)
		return
	print("LIVE_WAVE2_GODOT_QA_PASS")
	get_tree().quit(0)
