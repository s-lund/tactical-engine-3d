extends Node
## Live non-headless visual playtest for decoupled player portraits across every Godot render site:
## Creator Confirm (34 portraits), Party Select, Saved Parties, Battle HUD (Party Bar + Initiative Ribbon + Inspect Panel + 3D/fallback map figures),
## and Blackmarsh Campaign Explore (Party Bar + Camp Hero Sheet + Progression/Level-up Sheet).
## Always uses an isolated rules server and temp data directory (never port 8000, never engine-backend/data).
##   godot --path game-godot --resolution 1920x1080 res://tests/live_portraits.tscn -- --data <temp> --out <shots>

var host := Host.new()
var link := Link.new()
var battle := Battle.new()
var menus: Menus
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
	var data_dir: String = args.get("data", ProjectSettings.globalize_path("user://live_portraits_data"))
	HeroShape.folder = data_dir.trim_suffix("/") + "_figures"
	DirAccess.make_dir_recursive_absolute(data_dir)
	DirAccess.make_dir_recursive_absolute(args.get("out", data_dir + "_shots"))
	add_child(host)
	add_child(link)
	add_child(battle)
	battle.sounds.muted = true
	battle.set_process(false)
	battle.visible = false
	battle.hud.visible = false
	menus = Menus.new(link)
	add_child(menus)
	host.ready_at.connect(_run)
	host.failed.connect(func(why: String) -> void:
		_fault("host failed: " + why)
		get_tree().quit(1))
	host.start({data = data_dir})

func _quiet() -> void:
	var still := 0
	while still < 4:
		await get_tree().process_frame
		still = 0 if link.get_children().any(func(n: Node) -> bool: return n is HTTPRequest and not n.is_queued_for_deletion()) or menus.busy else still + 1

func _settle(frames := 10) -> void:
	for i in frames:
		if battle.visible: battle.step(1.0 / 30.0)
		await get_tree().process_frame

func _shot(file_name: String) -> void:
	await _settle(12)
	await RenderingServer.frame_post_draw
	var out_dir: String = args.get("out", ProjectSettings.globalize_path("user://live_portraits_shots"))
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
	menus.server_ready()
	await _quiet()
	print("Live portrait playtest server at " + url)

	# 1. Creator Confirm step: verify all 34 portraits, scroll smoothly, select standalone Tiefling Fighter portrait
	menus.go("create")
	await _quiet()
	var d := menus.creator.d
	d.draft.name = "Vex"
	d.choose_species("tiefling")
	d.choose_class("warlock")
	d.choose_background("sage")
	d.step = HeroDraft.STEPS.size() - 1
	menus.creator._ask_spells()
	await _quiet()
	menus.creator._ask_preview()
	await _quiet()
	menus.draw()
	await _quiet()
	_check(menus.creator.portraits.size() == 34, "Expected 34 portraits from /meta/portraits, got %d" % menus.creator.portraits.size())
	for p: Dictionary in menus.creator.portraits:
		var pid: String = str(p.get("id", ""))
		_check(Ui.picture("portraits", pid) != null, "Missing Godot texture for portrait " + pid)
	await _shot("01_creator_confirm_top.png")

	# Click standalone Tiefling Fighter portrait and scroll PortraitPart through middle and bottom so all 20 standalone portraits are shown
	var btn := menus.root.find_child("Portrait_tiefling_male_fighter", true, false) as BaseButton
	_check(btn != null, "Missing Portrait_tiefling_male_fighter button")
	if btn: btn.pressed.emit()
	await _quiet()
	_check(menus.creator.d.draft.get("portrait") == "tiefling_male_fighter" and menus.creator.d.draft.get("appearance_kind") == null, "Standalone portrait draft state mismatch")
	_check(menus.creator.preview.record.get("portrait") == "tiefling_male_fighter" and menus.creator.preview.record.kind == "mage", "Standalone portrait preview mismatch")
	var scroll := menus.root.find_child("PortraitPart", true, false) as ScrollContainer
	if scroll: scroll.scroll_vertical = 560
	await _shot("01b_creator_confirm_mid.png")
	if scroll: scroll.scroll_vertical = 9999
	await _shot("02_creator_confirm_bottom.png")

	# 2. Create 6 heroes exercising the newest standalone portraits (conventional + gap-pluggers) across 3D HeroLook and fallback (look=null) figures
	var goliath_f_look := HeroLook.start("goliath", "female")
	var orc_f_look := HeroLook.start("orc", "female")
	var elf_f_look := HeroLook.start("elf", "female")
	var specs := [
		{name = "Alden", species_id = "human", lineage = null, class_id = "wizard", background_id = "sage", portrait = "human_male_wizard", look = HeroLook.start("human", "male")},
		{name = "Kora", species_id = "goliath", lineage = "frost", class_id = "monk", background_id = "acolyte", portrait = "goliath_female_monk", look = goliath_f_look},
		{name = "Vrak", species_id = "orc", lineage = null, class_id = "barbarian", background_id = "soldier", portrait = "orc_female_barbarian", look = orc_f_look},
		{name = "Malor", species_id = "tiefling", lineage = "abyssal", class_id = "fighter", background_id = "soldier", portrait = "tiefling_male_fighter", look = null},
		{name = "Lyra", species_id = "elf", lineage = "high_elf", class_id = "sorcerer", background_id = "sage", portrait = "elf_female_sorcerer", look = elf_f_look},
		{name = "Mirek", species_id = "human", lineage = null, class_id = "warlock", background_id = "sage", portrait = "human_male_warlock", look = null},
	]
	var created := {}
	for sp: Dictionary in specs:
		var body := {
			name = sp.name, species_id = sp.species_id, lineage = sp.lineage, size = sp.get("size", "medium"),
			class_id = sp.class_id, background_id = sp.background_id,
			class_equipment = "A", background_equipment = "A",
			portrait = sp.portrait, look = sp.look,
		}
		var a := await link.ask(HTTPClient.METHOD_POST, "/characters", body)
		_check(a.ok and a.data is Dictionary, "Create %s failed: %s" % [sp.name, a.error])
		if a.ok:
			created[sp.name] = a.data
			_check(a.data.get("portrait") == sp.portrait, "%s portrait not saved: %s" % [sp.name, a.data.get("portrait")])
	if faults > 0:
		_finish()
		return

	var main_party := [created.Alden.id, created.Kora.id, created.Vrak.id, created.Malor.id]
	menus.refresh()
	await _quiet()
	menus.scenario = "blackmarsh_opening"
	menus.party_name = "Iron & Ash"
	menus.party_ids = main_party.duplicate()
	menus.go("party")
	await _quiet()
	await _shot("03_party_select.png")

	var pa := await link.ask(HTTPClient.METHOD_POST, "/parties", {name = "Iron & Ash", character_ids = main_party})
	_check(pa.ok and pa.data is Dictionary, "Create party failed: %s" % pa.error)
	var party_data: Dictionary = pa.data
	menus.refresh()
	await _quiet()
	menus.go("parties")
	await _quiet()
	await _shot("04_saved_parties.png")

	# 3. Live Sandbox Battle: Party Bar + Initiative Ribbon + Inspect Panel + 3D/fallback figures
	await Roster.ask(link)
	menus.close()
	battle.visible = true
	battle.hud.visible = true
	var err := await link.start("sandbox", main_party)
	_check(err == "", "Sandbox start failed: " + err)
	battle.show_state(link.state)
	await _settle(8)

	# Confirm deployment so Initiative Ribbon populates and Right-click Inspector is active
	var ok_deploy := await link.act({type = "confirm_deployment"})
	_check(ok_deploy, "Confirm deployment failed")
	for _t in 12:
		if link.state.get("initiative_ties") is Array and not (link.state.initiative_ties as Array).is_empty():
			var tie_group: Array = link.state.initiative_ties[0]
			await link.act({type = "initiative_order", unit_ids = tie_group})
			continue
		var pd = link.state.get("pending_decision")
		if pd is Dictionary and not pd.is_empty():
			var opts: Array = pd.get("options", [])
			if not opts.is_empty():
				await link.act({type = "decide", decision_id = pd.id, option_id = opts[-1].id})
				continue
		break
	# Settle any opening enemy playback if enemies won initiative
	for _i in 12:
		var pb := Link.playback_of(link.state)
		if pb.is_empty(): break
		await link.act({type = "settle_move" if pb.get("kind") == "move" else "settle_combat"}, pb)
	battle.show_state(link.state)
	await _settle(8)

	var f_alden: Figure = battle.figures.get(created.Alden.id)
	var f_kora: Figure = battle.figures.get(created.Kora.id)
	var f_vrak: Figure = battle.figures.get(created.Vrak.id)
	var f_malor: Figure = battle.figures.get(created.Malor.id)
	_check(f_alden != null and f_alden.actor is HeroModel, "Human Alden with HeroLook should render as 3D HeroModel")
	_check(f_kora != null and f_kora.actor is HeroModel, "Goliath Kora with HeroLook should render as 3D HeroModel")
	_check(f_vrak != null and f_vrak.actor is HeroModel, "Orc Vrak with HeroLook should render as 3D HeroModel")
	_check(f_malor != null and not (f_malor.actor is HeroModel), "Tiefling Malor without HeroLook should render fallback figure")

	battle.inspected = created.Malor.id
	battle.hud.show_state(battle.state)
	await _shot("05_battle_hud_party_order_inspect.png")

	_focus_heroes(135.0)
	battle.inspected = created.Kora.id
	battle.hud.show_state(battle.state)
	await _shot("06_battle_hud_inspect_3d_closeup.png")

	# 4. Live Blackmarsh Campaign Explore: Party Bar + Camp Hero Sheet + Level-up / Progression Sheet
	battle.inspected = ""
	err = await link.enter("/campaigns", {scenario_id = "blackmarsh_opening", party_id = party_data.id, party_revision = party_data.revision}, "Campaign start failed")
	_check(err == "", "Blackmarsh campaign start failed: " + err)
	battle.forget()
	battle.show_state(link.state)
	await _settle(8)

	battle.hud.camp.who.show_hero(created.Vrak.id)
	await _shot("07_campaign_explore_camp_who.png")

	battle.hud.camp.who.close()
	battle.hud.level.begin(created.Alden.id)
	await _shot("08_campaign_level_sheet.png")
	battle.hud.level.close()

	_finish()

func _finish() -> void:
	Roster.finish()
	if host.pid > 0: OS.kill(host.pid)
	host.set_process(false)
	print("live_portraits: %s (%d faults)" % ["PASS" if faults == 0 else "FAIL", faults])
	get_tree().quit(1 if faults else 0)
