extends Node
## Live windowed Vulkan QA for Wave 3 dedicated stand-ins (`breastplate`, `breastplate_plus1`, `ring_mail`,
## all 7 wands, and `rod_of_resurrection`) across HeroStand try-on, Trade/Inventory UI, and 3D battle-map lineups.
##
##   godot_console --path game-godot --resolution 1600x900 res://tests/live_wave3_gear.tscn \
##     -- --url http://127.0.0.1:18472 --campaign <id> --out <shots_dir> --figures <fig_dir>

var link := Link.new()
var battle := Battle.new()
var args := {}
var faults := 0

func _fault(msg: String) -> void:
	faults += 1
	printerr("WAVE3_QA_FAIL: " + msg)

func _check(cond: bool, msg: String) -> void:
	if not cond: _fault(msg)

func _ready() -> void:
	args = Cli.read()
	Ui.fit(get_window())
	var out_dir: String = args.get("out", ProjectSettings.globalize_path("user://live_wave3_shots"))
	var fig_dir: String = args.get("figures", ProjectSettings.globalize_path("user://live_wave3_figures"))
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
	print("WAVE3_QA: HeroStand ready for %s (%dms)" % [label, Time.get_ticks_msec() - t0])

func _shot(out_dir: String, fname: String) -> void:
	for _i in range(6):
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var path := out_dir.path_join(fname)
	get_viewport().get_texture().get_image().save_png(path)
	print("WAVE3_QA_SHOT: " + path)

func _settle(frames := 12) -> void:
	for _i in frames:
		battle.step(1.0 / 30.0)
		await get_tree().process_frame

func _focus_heroes(zoom := 190.0, yaw := -3.0 * PI / 4.0) -> void:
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

func _show_lineup(out_dir: String, party_ids: Array, gear_rows: Array, fname: String, zoom := 190.0, yaw := -3.0 * PI / 4.0) -> void:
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
	var backend: String = args.get("url", "http://127.0.0.1:18472")
	var cid: String = args.get("campaign", "")
	if cid == "":
		_fault("Missing --campaign <id>")
		get_tree().quit(2)
		return
	link.move_to(backend)
	print("WAVE3_QA: Connecting to %s campaign=%s" % [backend, cid])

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

	var fid := str(cv.equipment[0].id)
	var wid := str(cv.equipment[1].id) if cv.equipment.size() > 1 else fid
	var cid_h := str(cv.equipment[2].id) if cv.equipment.size() > 2 else fid
	for row: Dictionary in cv.equipment:
		var nm := str(row.get("name", ""))
		if nm == "Alden": fid = str(row.id)
		elif nm == "Elara": wid = str(row.id)
		elif nm == "Bram": cid_h = str(row.id)

	# 1) Dax's Emporium: verify breastplate & ring_mail icons + HeroStand try-on breastplate
	var tr: Camp.Trade = battle.hud.camp.trade
	tr.buyer = fid
	tr.open_shop("shop.bmu.dax")
	await get_tree().create_timer(0.4).timeout
	await _wait_stand(tr._stand, "dax_init")
	var shop_dax: Dictionary = tr._resolve_shop(cv)
	var dax_offers := {}
	for o: Dictionary in Clicks.list(shop_dax, "offers"):
		dax_offers[str(o.get("item", ""))] = o
	for iid: String in ["breastplate", "ring_mail"]:
		_check(dax_offers.has(iid), "Dax missing %s" % iid)
		if dax_offers.has(iid):
			_check(ItemGrid.icon_of(dax_offers[iid]) != null, "Missing Godot icon for %s" % iid)
	if dax_offers.has("breastplate"):
		tr.stage_buy(dax_offers["breastplate"], 1)
		tr._refresh_cart_ui()
		tr._refresh_try_on(dax_offers["breastplate"])
		tr._refresh_inspector(dax_offers["breastplate"], "shop")
		await _wait_stand(tr._stand, "dax_breastplate")
		await _shot(out_dir, "01_godot_trade_dax_breastplate.png")
	if dax_offers.has("ring_mail"):
		tr.clear_cart()
		tr.stage_buy(dax_offers["ring_mail"], 1)
		tr._refresh_cart_ui()
		tr._refresh_try_on(dax_offers["ring_mail"])
		tr._refresh_inspector(dax_offers["ring_mail"], "shop")
		await _wait_stand(tr._stand, "dax_ringmail")
		await _shot(out_dir, "02_godot_trade_dax_ringmail.png")
	tr.clear_cart()

	# Buy breastplate + ring_mail over real HTTP
	if dax_offers.has("breastplate") and dax_offers.has("ring_mail"):
		tr.stage_buy(dax_offers["breastplate"], 1)
		tr.stage_buy(dax_offers["ring_mail"], 1)
		var b_intent := tr.barter_intent(str(shop_dax.get("id", "shop.bmu.dax")), fid)
		var rb := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = b_intent}, Link.LONG)
		_check(rb.get("ok", false) and rb.get("data") is Dictionary, "Barter breastplate+ring_mail failed: %s" % str(rb))
		if rb.get("ok", false) and rb.get("data") is Dictionary:
			cv = rb.data
		tr.clear_cart()

	# 2) Thil's Emporium: verify new 3D wand icons + HeroStand try-on with live elemental FX
	st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
	battle.state = st
	tr.buyer = wid
	tr.selected_shop = "shop.bm.emporium"
	await tr._request_shop(cv, "shop.bm.emporium")
	await get_tree().create_timer(0.4).timeout
	await _wait_stand(tr._stand, "emp_init")
	var shop_emp: Dictionary = tr._resolve_shop(cv)
	_check(str(shop_emp.get("id", "")) == "shop.bm.emporium", "Expected shop.bm.emporium, got %s" % str(shop_emp.get("id", "")))
	var emp_offers := {}
	for o: Dictionary in Clicks.list(shop_emp, "offers"):
		emp_offers[str(o.get("item", ""))] = o
	var preview_wand := ""
	for cand: String in ["wand_of_fireballs", "wand_of_lightning_bolts", "wand_of_magic_missiles", "wand_of_web", "wand_of_the_war_mage_plus3", "wand_of_the_war_mage_plus2", "wand_of_the_war_mage_plus1", "arcane_crystal_focus"]:
		if emp_offers.has(cand):
			_check(ItemGrid.icon_of(emp_offers[cand]) != null, "Missing Godot icon for %s" % cand)
			if preview_wand == "": preview_wand = cand
	_check(preview_wand != "", "Emporium had none of the Wave 3 wands/focuses (offers=%d)" % emp_offers.size())
	if preview_wand != "":
		tr._refresh_try_on(emp_offers[preview_wand])
		tr._refresh_inspector(emp_offers[preview_wand], "shop")
		await _wait_stand(tr._stand, "emp_wand_" + preview_wand)
		await _shot(out_dir, "03_godot_trade_emporium_wand.png")

	# 3) Temple: switch to shop.bm.temple and preview Rod of Resurrection (or carried rod if not stocked)
	tr.buyer = cid_h
	tr.selected_shop = "shop.bm.temple"
	await tr._request_shop(cv, "shop.bm.temple")
	await get_tree().create_timer(0.4).timeout
	await _wait_stand(tr._stand, "temple_init")
	var shop_tem: Dictionary = tr._resolve_shop(cv)
	_check(str(shop_tem.get("id", "")) == "shop.bm.temple", "Expected shop.bm.temple, got %s" % str(shop_tem.get("id", "")))
	var tem_offers := {}
	for o: Dictionary in Clicks.list(shop_tem, "offers"):
		tem_offers[str(o.get("item", ""))] = o
	if tem_offers.has("rod_of_resurrection"):
		_check(ItemGrid.icon_of(tem_offers["rod_of_resurrection"]) != null, "Missing icon for rod_of_resurrection")
		tr._refresh_try_on(tem_offers["rod_of_resurrection"])
		tr._refresh_inspector(tem_offers["rod_of_resurrection"], "shop")
		await _wait_stand(tr._stand, "temple_rod")
		await _shot(out_dir, "04_godot_trade_temple_rod.png")
	else:
		tr._refresh_try_on({item = "rod_of_resurrection", id = "rod_of_resurrection"})
		await _wait_stand(tr._stand, "temple_rod_carried")
		await _shot(out_dir, "04_godot_trade_temple_rod.png")
	tr.close()

	# 4) Inventory / Gear screen: equip breastplate on Fighter & preview +1 breastplate on HeroStand
	var eq_bp := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = {type = "equip", hero = fid, slot = "armor", item = "breastplate"}}, Link.LONG)
	_check(eq_bp.get("ok", false) and eq_bp.get("data") is Dictionary, "Equip breastplate failed: %s" % str(eq_bp))
	if eq_bp.get("ok", false) and eq_bp.get("data") is Dictionary:
		cv = eq_bp.data
	st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
	battle.state = st
	battle.hud.gear.who = fid
	battle.hud.show_state(st)
	battle.hud.gear.open()
	await get_tree().create_timer(0.4).timeout
	var bp1_item := {id = "breastplate_plus1", name = "Breastplate, +1"}
	for r: Dictionary in cv.equipment:
		if str(r.id) == fid:
			for it: Dictionary in Clicks.list(r, "carried"):
				if str(it.get("id", "")) == "breastplate_plus1":
					bp1_item = it
					break
	battle.hud.gear._refresh_try_on(st, bp1_item)
	battle.hud.gear._refresh_inspector(st, bp1_item)
	await _wait_stand(battle.hud.gear._stand, "gear_breastplate_plus1_tryon")
	await _shot(out_dir, "05_godot_gear_breastplate_plus1_tryon.png")
	battle.hud.gear.close()

	# 5) 3D Multi-Hero Lineup showcasing ALL Wave 3 sculpts + live elemental/arcane/radiant shader FX!
	var lineup_specs := [
		{key = "hm_f", name = "Alden", species_id = "human", lineage = null, class_id = "fighter", look = HeroLook.start("human", "male")},
		{key = "dw_c", name = "Bram", species_id = "dwarf", lineage = null, class_id = "cleric", look = HeroLook.start("dwarf", "dwarf")},
		{key = "ef_w", name = "Elara", species_id = "elf", lineage = "high_elf", class_id = "wizard", look = HeroLook.start("elf", "female")},
		{key = "hf_k", name = "Mora", species_id = "human", lineage = null, class_id = "warlock", look = HeroLook.start("human", "female")},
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

	var wave3_rows := [
		_eq_row(ids.hm_f, "breastplate_plus1", "rod_of_resurrection", "shield_heater"),
		_eq_row(ids.dw_c, "ring_mail", "wand_of_fireballs", "wand_of_the_war_mage_plus3"),
		_eq_row(ids.ef_w, "breastplate", "wand_of_magic_missiles", "wand_of_lightning_bolts"),
		_eq_row(ids.hf_k, "ring_mail", "wand_of_web", "wand_of_the_war_mage_plus1"),
	]
	await _show_lineup(out_dir, [ids.hm_f, ids.dw_c, ids.ef_w, ids.hf_k], wave3_rows, "06_godot_wave3_lineup_front.png", 190.0, -3.0 * PI / 4.0)
	await _show_lineup(out_dir, [ids.hm_f, ids.dw_c, ids.ef_w, ids.hf_k], wave3_rows, "07_godot_wave3_lineup_rear.png", 190.0, PI / 4.0)

	Roster.finish()
	if faults > 0:
		get_tree().quit(10)
		return
	print("LIVE_WAVE3_GODOT_QA_PASS")
	get_tree().quit(0)
