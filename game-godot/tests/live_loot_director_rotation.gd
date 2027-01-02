extends Node
## Live windowed Vulkan QA for Party-Fitted Major Loot Director & Rotating Merchant Stock.
##   Godot_v4.7.2-stable_win64_console.exe --path game-godot --resolution 1600x900 \
##     res://tests/live_loot_director_rotation.tscn -- \
##     --url http://127.0.0.1:18482 --campaign <id> --out <shots_dir> --figures <fig_dir> \
##     --python <py_exe> --seeder <seed_py> --data-dir <data_dir>

var link := Link.new()
var battle := Battle.new()
var args := {}
var faults := 0

func _fault(msg: String) -> void:
	faults += 1
	printerr("LOOT_QA_FAIL: " + msg)

func _check(cond: bool, msg: String) -> void:
	if not cond: _fault(msg)

func _ready() -> void:
	args = Cli.read()
	Ui.fit(get_window())
	var out_dir: String = args.get("out", ProjectSettings.globalize_path("user://live_loot_shots"))
	var fig_dir: String = args.get("figures", ProjectSettings.globalize_path("user://live_loot_figures"))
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
	print("LOOT_QA: HeroStand ready for %s (%dms)" % [label, Time.get_ticks_msec() - t0])

func _shot(out_dir: String, fname: String) -> void:
	for _i in range(6):
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var path := out_dir.path_join(fname)
	get_viewport().get_texture().get_image().save_png(path)
	print("LOOT_QA_SHOT: " + path)

func _rotating_ids(shop: Dictionary) -> Array[String]:
	var out: Array[String] = []
	for o: Dictionary in Clicks.list(shop, "offers"):
		if bool(o.get("rotating", false)):
			out.append(str(o.get("item", "")))
	return out

func _pick_try_on_rotating(shop: Dictionary, prefer_new_from: Array[String] = []) -> Dictionary:
	var offers := Clicks.list(shop, "offers")
	# Query HeroGear.visual_of(iid) for real 3D mesh_ref + shader_fx from Godot's heroes manifest!
	for pass_idx in range(4):
		for o: Dictionary in offers:
			if not bool(o.get("rotating", false)): continue
			var iid := str(o.get("item", ""))
			if not prefer_new_from.is_empty() and iid in prefer_new_from: continue
			var locked := str(o.get("locked_reason", "") if o.get("locked_reason") != null else "") != ""
			var vis := HeroGear.visual_of(iid)
			var mr: Variant = vis.get("mesh_ref")
			var has_mesh := mr is Dictionary and str((mr as Dictionary).get("kind", "none")) != "none"
			var fx := HeroGear.shader_fx_of(iid)
			var has_fx := not fx.is_empty()
			if pass_idx == 0 and (locked or not has_mesh or not has_fx): continue
			if pass_idx == 1 and (locked or not has_mesh): continue
			if pass_idx == 2 and not has_mesh: continue
			return o
	return {}

func _run(out_dir: String) -> void:
	var backend: String = args.get("url", "http://127.0.0.1:18482")
	var cid: String = args.get("campaign", "")
	var py_exe: String = args.get("python", "")
	var seeder: String = args.get("seeder", "")
	var data_dir: String = args.get("data-dir", "")
	if cid == "":
		_fault("Missing --campaign <id>")
		get_tree().quit(2)
		return
	link.move_to(backend)
	print("LOOT_QA: Connecting to %s campaign=%s" % [backend, cid])

	# 1) Resume campaign over REAL HTTP
	var res_cv := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/resume", {})
	_check(res_cv.get("ok", false) and res_cv.get("data") is Dictionary and (res_cv.data as Dictionary).has("id"), "Resume failed: %s" % str(res_cv))
	if faults > 0:
		get_tree().quit(3)
		return
	var cv: Dictionary = res_cv.data
	var st := {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
	battle.state = st
	battle.hud.show_state(st)
	await get_tree().create_timer(0.3).timeout

	# 2) Open Camp.Trade at Dax's Emporium (Day 0) -> Verify Rotating Curios chip, tuned 4,800 gp purse & 3D try-on!
	var tr: Camp.Trade = battle.hud.camp.trade
	tr.open_shop("shop.bmu.dax")
	await tr._request_shop(cv, "shop.bmu.dax")
	await get_tree().create_timer(0.4).timeout
	await _wait_stand(tr._stand, "trade_dax_day0")
	var shop0: Dictionary = tr._resolve_shop(cv)
	var rot0 := _rotating_ids(shop0)
	_check(rot0.size() > 0, "Expected rotating curios in Dax Day 0 stock")
	_check(int(shop0.get("max_gold_gp", 0)) == 4800, "Expected tuned Tier-2 Dax purse 4800 gp, got %s" % str(shop0.get("max_gold_gp")))
	print("LOOT_QA: Dax Day 0 offers=%d rotating=%d gold=%s/%s restock=%s" % [
		Clicks.list(shop0, "offers").size(), rot0.size(),
		str(shop0.get("gold_gp")), str(shop0.get("max_gold_gp")), str(shop0.get("days_until_refresh"))
	])
	var try0 := _pick_try_on_rotating(shop0)
	_check(not try0.is_empty(), "Expected 3D rotating curio to preview at Dax Day 0")
	if not try0.is_empty():
		tr._refresh_try_on(try0)
		tr._refresh_inspector(try0, "shop")
		await _wait_stand(tr._stand, "trade_dax_day0_tryon")
	await _shot(out_dir, "01_godot_trade_dax_day0_rotating.png")

	# 3) Advance campaign +4 days across Tier-2 restock interval -> reload Dax over real HTTP -> verify fresh rotating curios!
	if py_exe != "" and seeder != "" and data_dir != "":
		var out_lines := []
		var rc := OS.execute(py_exe, [seeder, "--data-dir", data_dir, "--mode", "advance-days", "--campaign", cid, "--days", "4"], out_lines, true)
		_check(rc == 0, "advance-days helper failed rc=%d out=%s" % [rc, str(out_lines)])
		var res_cv2 := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/resume", {})
		_check(res_cv2.get("ok", false) and res_cv2.get("data") is Dictionary, "Resume after +4 days failed: %s" % str(res_cv2))
		if faults > 0:
			get_tree().quit(4)
			return
		cv = res_cv2.data
		st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
		battle.state = st
		battle.hud.show_state(st)
		await tr._request_shop(cv, "shop.bmu.dax")
		await get_tree().create_timer(0.4).timeout
		var shop4: Dictionary = tr._resolve_shop(cv)
		var rot4 := _rotating_ids(shop4)
		var new_count := 0
		for rid: String in rot4:
			if not (rid in rot0):
				new_count += 1
		print("LOOT_QA: Dax Day 4 offers=%d rotating=%d newly_rotated_in=%d" % [Clicks.list(shop4, "offers").size(), rot4.size(), new_count])
		_check(new_count > 0, "Expected fresh rotating curios after +4 campaign days!")
		var try4 := _pick_try_on_rotating(shop4, rot0)
		if not try4.is_empty():
			tr._refresh_try_on(try4)
			tr._refresh_inspector(try4, "shop")
			await _wait_stand(tr._stand, "trade_dax_day4_tryon")
		await _shot(out_dir, "02_godot_trade_dax_after_restock.png")

	# 4) Close Trade -> Identify, Attune (if needed), and Equip the newly awarded party-fitted victory magic item on its hero!
	tr.close()
	var drop_hero_id := ""
	var drop_item := {}
	var wizard_id := ""
	for eq_row: Dictionary in Clicks.list(cv, "equipment"):
		var hid := str(eq_row.get("id", ""))
		if "elara" in hid.to_lower() or "wizard" in str(eq_row.get("name", "")).to_lower():
			wizard_id = hid
		for it: Dictionary in Clicks.list(eq_row, "carried"):
			if not bool(it.get("identified", true)):
				drop_hero_id = hid
				drop_item = it
				break
	if wizard_id == "" and Clicks.list(cv, "equipment").size() > 1:
		wizard_id = str(Clicks.list(cv, "equipment")[1].get("id", ""))

	_check(drop_hero_id != "" and not drop_item.is_empty(), "Expected unidentified party-fitted victory drop in party inventory")
	if faults > 0:
		get_tree().quit(5)
		return
	var drop_id := str(drop_item.get("id", ""))
	var drop_inst := str(drop_item.get("instance_id", ""))
	print("LOOT_QA: Party-fitted victory drop -> hero=%s item=%s inst=%s" % [drop_hero_id, drop_id, drop_inst])

	# Identify via Wizard's Identify spell over live HTTP!
	var res_id := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {
		revision = int(cv.revision),
		intent = {type = "identify_item", hero = wizard_id, owner_hero = drop_hero_id, item = drop_id, instance_id = drop_inst, method = "spell"},
	}, Link.LONG)
	_check(res_id.get("ok", false) and res_id.get("data") is Dictionary and (res_id.data as Dictionary).has("revision"), "Identify failed: %s" % str(res_id))
	if faults > 0:
		get_tree().quit(6)
		return
	cv = res_id.data

	# Find revealed item row (check slot & attunement)
	var revealed := {}
	for eq_row: Dictionary in Clicks.list(cv, "equipment"):
		if str(eq_row.get("id", "")) != drop_hero_id: continue
		for it: Dictionary in Clicks.list(eq_row, "carried"):
			if str(it.get("instance_id", "")) == drop_inst or str(it.get("id", "")) == drop_id:
				revealed = it
				break
	_check(not revealed.is_empty() and bool(revealed.get("identified", false)), "Expected identified item row after Identify spell")
	if bool(revealed.get("requires_attunement", false)):
		var res_att := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {
			revision = int(cv.revision),
			intent = {type = "attune", hero = drop_hero_id, item = drop_id, instance_id = drop_inst},
		}, Link.LONG)
		_check(res_att.get("ok", false) and res_att.get("data") is Dictionary, "Attune failed: %s" % str(res_att))
		if res_att.get("ok", false): cv = res_att.data

	# Equip the revealed party-fitted magic item into its first legal slot over live HTTP!
	var eq_slot := ""
	for eq_row: Dictionary in Clicks.list(cv, "equipment"):
		if str(eq_row.get("id", "")) != drop_hero_id: continue
		var legal := Gear._equippable_slots_for(eq_row, drop_id)
		if not legal.is_empty():
			eq_slot = legal[0]
			break
	if eq_slot == "":
		eq_slot = str(revealed.get("slot", "") if revealed.get("slot") != null else "")
		if eq_slot == "ring": eq_slot = "ring_left"
		elif eq_slot == "weapon": eq_slot = "main_hand"
	if eq_slot != "":
		var eq_intent := {type = "equip", hero = drop_hero_id, slot = eq_slot, item = drop_id}
		if eq_slot in ["main_hand", "off_hand"]:
			eq_intent["preset"] = 0
		var res_eq := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {
			revision = int(cv.revision),
			intent = eq_intent,
		}, Link.LONG)
		_check(res_eq.get("ok", false) and res_eq.get("data") is Dictionary, "Equip failed: %s" % str(res_eq))
		if res_eq.get("ok", false): cv = res_eq.data

	# Open Gear sheet on the recipient hero -> wait for 3D HeroStand with shader FX -> capture PNG!
	st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
	battle.state = st
	battle.hud.gear.who = drop_hero_id
	battle.hud.show_state(st)
	battle.hud.gear.open()
	await get_tree().create_timer(0.4).timeout
	for eq_row: Dictionary in Clicks.list(cv, "equipment"):
		if str(eq_row.get("id", "")) != drop_hero_id: continue
		for it: Dictionary in Clicks.list(eq_row, "carried"):
			if str(it.get("id", "")) == drop_id:
				battle.hud.gear._refresh_inspector(st, it)
				battle.hud.gear._refresh_try_on(st, it)
				break
	await _wait_stand(battle.hud.gear._stand, "gear_party_fitted_magic_3d")
	await _shot(out_dir, "03_godot_gear_party_fitted_3d.png")

	print("LOOT_QA_DONE: faults=%d" % faults)
	get_tree().quit(0 if faults == 0 else 1)
