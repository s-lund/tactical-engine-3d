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
	print("LIVE_GODOT_QA_PASS")
	get_tree().quit(0)
