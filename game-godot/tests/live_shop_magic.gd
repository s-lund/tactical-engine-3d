extends Node
## Live integrated Vulkan QA for SRD 5.2.1 Trade (Staged Barter Cart, Merchant Switcher,
## Buyback), live 3D HeroStand Try-On, and Equipment/Inventory (Identify, Attune, layered
## Helmet + Cloak + Flame Tongue 3D gear with metallic-masked magic shaders).
##   godot_console --path game-godot --resolution 1600x900 res://tests/live_shop_magic.tscn \
##     -- --url http://127.0.0.1:18422 --campaign <id> --out <shots_dir> --figures <fig_dir>

var link := Link.new()
var battle := Battle.new()
var args := {}
var faults := 0

func _fault(msg: String) -> void:
	faults += 1
	printerr("LIVE_QA_FAIL: " + msg)

func _check(cond: bool, msg: String) -> void:
	if not cond: _fault(msg)

func _ready() -> void:
	args = Cli.read()
	Ui.fit(get_window())
	var out_dir: String = args.get("out", ProjectSettings.globalize_path("user://live_shop_magic_shots"))
	var fig_dir: String = args.get("figures", ProjectSettings.globalize_path("user://live_shop_magic_figures"))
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
	while stand.busy() and Time.get_ticks_msec() - t0 < 20000:
		await get_tree().create_timer(0.1).timeout
	for _i in range(8):
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	print("LIVE_QA: HeroStand ready for %s (%dms)" % [label, Time.get_ticks_msec() - t0])

func _shot(out_dir: String, fname: String) -> void:
	for _i in range(4):
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var path := out_dir.path_join(fname)
	get_viewport().get_texture().get_image().save_png(path)
	print("LIVE_QA_SHOT: " + path)

func _run(out_dir: String) -> void:
	var backend: String = args.get("url", "http://127.0.0.1:18422")
	var cid: String = args.get("campaign", "")
	if cid == "":
		_fault("Missing --campaign <id>")
		get_tree().quit(2)
		return
	link.move_to(backend)
	print("LIVE_QA: Connecting to %s campaign=%s" % [backend, cid])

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

	# 2) Open Camp.Trade at Dax's Emporium, live 3D Try-On Flame Tongue, stage Buy (+2 Longsword) + Sell (+1 Dagger)
	var tr: Camp.Trade = battle.hud.camp.trade
	tr.open_shop("shop.bmu.dax")
	await get_tree().create_timer(0.4).timeout
	await _wait_stand(tr._stand, "trade_initial")
	var shop_now: Dictionary = tr._resolve_shop(cv)
	var hero_row: Dictionary = cv.equipment[0]
	var hero_id := str(hero_row.id)
	var try_item := {}
	for o: Dictionary in Clicks.list(shop_now, "offers"):
		if str(o.get("item", "")) == "longsword_plus2":
			tr.stage_buy(o, 1)
		if str(o.get("item", "")) in ["flame_tongue_longsword", "flame_tongue_greatsword"]:
			try_item = o
	if try_item.is_empty():
		for o: Dictionary in Clicks.list(shop_now, "offers"):
			if str(o.get("item", "")) == "longsword_plus2":
				try_item = o
	for si: Dictionary in tr._hero_grid_items(shop_now, hero_row, hero_id):
		if str(si.get("item", si.get("id", ""))) == "dagger_plus1":
			tr.stage_sell(si, 1)
			break
	tr._refresh_cart_ui()
	if not try_item.is_empty():
		tr._refresh_try_on(try_item)
		tr._refresh_inspector(try_item, "shop")
	await _wait_stand(tr._stand, "trade_try_on")
	await _shot(out_dir, "01_godot_trade_dax_barter.png")

	# 3) Commit REAL Barter intent over HTTP!
	var b_intent := tr.barter_intent(str(shop_now.get("id", "shop.bmu.dax")), hero_id)
	var res_barter := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = b_intent}, Link.LONG)
	_check(res_barter.get("ok", false) and res_barter.get("data") is Dictionary and int(res_barter.data.get("revision", 0)) > int(cv.revision), "Live barter HTTP failed: %s" % str(res_barter))
	if faults > 0:
		get_tree().quit(4)
		return
	cv = res_barter.data
	tr.clear_cart()
	st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
	battle.state = st
	battle.hud.show_state(st)
	print("LIVE_QA: Barter committed! Party gold now=%s gp" % str(cv.view.currency_gp))

	# 4) Switch to Thil's Emporium via REAL GET /campaigns/{id}/merchant?shop_id=shop.bm.emporium!
	tr.selected_shop = "shop.bm.emporium"
	await tr._request_shop(cv, "shop.bm.emporium")
	await get_tree().create_timer(0.3).timeout
	var emp_shop: Dictionary = tr._resolve_shop(cv)
	_check(str(emp_shop.get("id", "")) == "shop.bm.emporium", "Expected shop.bm.emporium, got %s" % str(emp_shop.get("id", "")))
	if faults > 0:
		get_tree().quit(5)
		return
	for o: Dictionary in Clicks.list(emp_shop, "offers"):
		if str(o.get("category", "")) in ["wondrous", "weapon", "armor"]:
			tr._refresh_try_on(o)
			tr._refresh_inspector(o, "shop")
			break
	await _wait_stand(tr._stand, "emporium_try_on")
	await _shot(out_dir, "02_godot_trade_emporium_live.png")

	# 5) Close Trade -> Identify (Spell) + Attune + Equip Great Helm (hides hair!) + Cloak of Elvenkind + Flame Tongue over live HTTP!
	tr.close()
	var fid := str(cv.equipment[0].id)
	var wid := str(cv.equipment[1].id)
	var ft_inst := ""
	for it: Dictionary in Clicks.list(cv.equipment[0], "carried"):
		if str(it.get("id", "")) == "flame_tongue_longsword":
			ft_inst = str(it.get("instance_id", ""))
	for payload: Dictionary in [
		{type = "identify_item", hero = wid, owner_hero = fid, item = "flame_tongue_longsword", instance_id = ft_inst, method = "spell"},
		{type = "attune", hero = fid, item = "flame_tongue_longsword", instance_id = ft_inst},
		{type = "equip", hero = fid, slot = "head", item = "helm_great"},
		{type = "equip", hero = fid, slot = "cloak", item = "cloak_of_elvenkind"},
		{type = "equip", hero = fid, slot = "main_hand", item = "flame_tongue_longsword", preset = 0},
	]:
		var res_i := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = payload}, Link.LONG)
		_check(res_i.get("ok", false) and res_i.get("data") is Dictionary and (res_i.data as Dictionary).has("revision"), "Intent failed %s -> %s" % [str(payload), str(res_i)])
		if faults > 0:
			get_tree().quit(6)
			return
		cv = res_i.data

	st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
	battle.state = st
	battle.hud.show_state(st)
	battle.hud.gear.open()
	await get_tree().create_timer(0.4).timeout
	await _wait_stand(battle.hud.gear._stand, "gear_equipped_3d")
	# Select Flame Tongue in carried grid so its inspector + side-by-side comparison renders cleanly!
	for it: Dictionary in Clicks.list(cv.equipment[0], "carried"):
		if str(it.get("id", "")) == "flame_tongue_longsword":
			battle.hud.gear._refresh_inspector(st, it)
			battle.hud.gear._refresh_try_on(st, it)
			break
	await _wait_stand(battle.hud.gear._stand, "gear_flame_tongue_selected")
	await _shot(out_dir, "03_godot_gear_live_3d.png")

	# 6) If wizard carries Hollowbeck wand_magic_missiles, verify 3D Gear equip + Barter Sell/Buyback over live HTTP!
	var wand_carried := {}
	for it: Dictionary in Clicks.list(cv.equipment[1], "carried"):
		if str(it.get("id", "")) == "wand_magic_missiles":
			wand_carried = it
			break
	if not wand_carried.is_empty():
		_check(int(wand_carried.get("charges", -1)) == 5 and int(wand_carried.get("max_charges", -1)) == 7, "Expected wand_magic_missiles 5/7 charges, got %s" % str(wand_carried))
		_check(int(wand_carried.get("sell_gp", 0)) == 200, "Expected wand_magic_missiles sell_gp=200, got %s" % str(wand_carried.get("sell_gp")))
		_check("wand_of_magic_missiles" in str(wand_carried.get("icon_url", "")) and ItemGrid.icon_of(wand_carried) != null, "Expected wand icon_url + Godot webp icon, got %s" % str(wand_carried.get("icon_url")))
		var vis := HeroGear.visual_of("wand_magic_missiles")
		var mref: Dictionary = vis.get("mesh_ref", {}) if vis.get("mesh_ref") is Dictionary else {}
		var sfx: Dictionary = vis.get("shader_fx", {}) if vis.get("shader_fx") is Dictionary else {}
		_check(str(mref.get("id", "")) == "wand_arcane_missile" and str(sfx.get("preset", "")) == "force", "Expected wand_arcane_missile+force visual for wand_magic_missiles, got %s" % str(vis))
		# Equip wand_magic_missiles into Off Hand over real HTTP
		var res_eq := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = {type = "equip", hero = wid, slot = "off_hand", item = "wand_magic_missiles", preset = 0}}, Link.LONG)
		_check(res_eq.get("ok", false) and res_eq.get("data") is Dictionary and (res_eq.data as Dictionary).has("revision"), "Live equip wand_magic_missiles failed: %s" % str(res_eq))
		if faults > 0:
			get_tree().quit(7)
			return
		cv = res_eq.data
		st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
		battle.state = st
		battle.hud.gear.who = wid
		battle.hud.show_state(st)
		await get_tree().create_timer(0.3).timeout
		for it: Dictionary in Clicks.list(cv.equipment[1], "carried"):
			if str(it.get("id", "")) == "wand_magic_missiles":
				battle.hud.gear._refresh_inspector(st, it)
				battle.hud.gear._refresh_try_on(st, it)
				break
		await _wait_stand(battle.hud.gear._stand, "gear_elara_wand_3d")
		await _shot(out_dir, "04_godot_gear_wand_live_3d.png")

		# 7) Unequip wand_magic_missiles -> Sell at Dax's Emporium -> Inspect in Buyback -> Buy back over live HTTP!
		var res_un := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = {type = "equip", hero = wid, slot = "off_hand", item = null, preset = 0}}, Link.LONG)
		_check(res_un.get("ok", false) and res_un.get("data") is Dictionary and (res_un.data as Dictionary).has("revision"), "Live unequip wand_magic_missiles failed: %s" % str(res_un))
		if faults > 0:
			get_tree().quit(8)
			return
		cv = res_un.data
		battle.hud.gear.close()
		st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
		battle.state = st
		battle.hud.show_state(st)
		tr.buyer = wid
		tr.merchant_tab = "stock"
		tr.clear_cart()
		tr.open_shop("shop.bmu.dax")
		await tr._request_shop(cv, "shop.bmu.dax")
		await get_tree().create_timer(0.3).timeout
		_check(is_instance_valid(tr._confirm_btn) and tr._confirm_btn.disabled, "Confirm Barter must start disabled on empty cart")
		var dax_shop: Dictionary = tr._resolve_shop(cv)
		var wand_sale := {}
		for si: Dictionary in tr._hero_grid_items(dax_shop, cv.equipment[1], wid):
			if str(si.get("item", si.get("id", ""))) == "wand_magic_missiles":
				wand_sale = si
				break
		_check(not wand_sale.is_empty() and bool(wand_sale.get("_sellable", false)) and int(wand_sale.get("price_gp", 0)) == 200, "Expected sellable wand_magic_missiles for 200 gp, got %s" % str(wand_sale))
		if faults > 0:
			get_tree().quit(9)
			return
		tr.stage_sell(wand_sale, 1)
		tr._refresh_cart_ui()
		_check(is_instance_valid(tr._confirm_btn) and not tr._confirm_btn.disabled, "Confirm Barter must enable when wand_magic_missiles sell is staged")
		var sell_intent := tr.barter_intent(str(dax_shop.get("id", "shop.bmu.dax")), wid)
		var res_sell := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = sell_intent}, Link.LONG)
		_check(res_sell.get("ok", false) and res_sell.get("data") is Dictionary and (res_sell.data as Dictionary).has("revision"), "Live sell wand_magic_missiles failed: %s" % str(res_sell))
		if faults > 0:
			get_tree().quit(10)
			return
		cv = res_sell.data
		tr.clear_cart()
		tr.merchant_tab = "buyback"
		st = {mode = "explore", campaign = cv, units = [], deployment_pending = false, log = [], combat_log = []}
		battle.state = st
		battle.hud.show_state(st)
		await tr._request_shop(cv, "shop.bmu.dax")
		await get_tree().create_timer(0.3).timeout
		var dax_after: Dictionary = tr._resolve_shop(cv)
		var bb_wand := {}
		for o: Dictionary in Clicks.list(dax_after, "buyback"):
			if str(o.get("item", "")) == "wand_magic_missiles":
				bb_wand = o
				break
		_check(not bb_wand.is_empty() and int(bb_wand.get("charges", -1)) == 5 and int(bb_wand.get("max_charges", -1)) == 7, "Expected wand_magic_missiles (5/7) in Buyback, got %s" % str(bb_wand))
		if faults > 0:
			get_tree().quit(11)
			return
		tr.stage_buy(bb_wand, 1)
		tr._refresh_cart_ui()
		tr._refresh_try_on(bb_wand)
		tr._refresh_inspector(bb_wand, "shop")
		await _wait_stand(tr._stand, "trade_wand_buyback_try_on")
		await _shot(out_dir, "05_godot_trade_wand_barter_buyback.png")
		# Commit buyback over live HTTP and assert Elara recovers 5/7 charges!
		var bb_intent := tr.barter_intent(str(dax_after.get("id", "shop.bmu.dax")), wid)
		var res_bb := await link.ask(HTTPClient.METHOD_POST, "/campaigns/" + cid + "/intent", {revision = int(cv.revision), intent = bb_intent}, Link.LONG)
		_check(res_bb.get("ok", false) and res_bb.get("data") is Dictionary and (res_bb.data as Dictionary).has("revision"), "Live buyback wand_magic_missiles failed: %s" % str(res_bb))
		if faults > 0:
			get_tree().quit(12)
			return
		cv = res_bb.data
		var recovered := {}
		for it: Dictionary in Clicks.list(cv.equipment[1], "carried"):
			if str(it.get("id", "")) == "wand_magic_missiles":
				recovered = it
				break
		_check(not recovered.is_empty() and int(recovered.get("charges", -1)) == 5, "Expected Elara to recover wand_magic_missiles with 5 charges, got %s" % str(recovered))
		print("LIVE_QA: Hollowbeck wand_magic_missiles 3D equip + sell + 5/7 buyback verified!")

	if faults > 0:
		get_tree().quit(13)
		return
	print("LIVE_GODOT_QA_PASS")
	get_tree().quit(0)
