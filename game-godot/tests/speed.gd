extends Node
## How long a frame takes with 13 figures in 3D on the map of a fight.  Needs a visible window:
##   godot --path game-godot res://tests/speed.tscn -- [--size 2560x1440] [--drawn] [--heroes] [--walk] [--state file.json] [--time rain] [--times 4] [--without actors|scenery|ground|shadow|finish|msaa]
const KINDS := ["fighter", "mage", "cleric", "elf_rogue", "goblin_shaman", "goblin_club_shield", "goblin_spear", "goblin_club_shield", "orc_warrior", "troll", "ranger", "barbarian", "wild_shape_wolf"]
const THINGS := [["round_shrub", 5, 14, 1], ["thorny_hedge", 13, 8, 1], ["mossy_cobble", 3, 12, 1], ["cracked_menhir", 11, 12, 1], ["huge_boulder", 4, 7, 2], ["oak_tree", 7, 9, 2], ["birch_tree", 4, 10, 1], ["pine_tree", 10, 10, 1], ["dead_scrub", 11, 11, 1]]
var battle := Battle.new()
var times := {step = [], frame = [], gpu = [], cpu = []}
var n := 0
var began := 0

func _ready() -> void:
	HeroShape.folder = "user://figures_of_tests"
	seed(3)
	var args := Cli.read()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	if args.has("size"): get_window().size = Vector2i(int(args.size.get_slice("x", 0)), int(args.size.get_slice("x", 1)))
	Kinds.figures_drawn = args.has("drawn")
	var units := []
	var without: PackedStringArray = args.get("without", "").split(",")
	if not "actors" in without:
		for i in KINDS.size(): units.append({id = "u%d" % i, name = KINDS[i], kind = KINDS[i], controller = "ai" if i > 3 else "player", position = {x = 2 + i % 5 * 2.0, y = 2 + i / 5 * 3.0}, facing = ["S", "E", "N", "W"][i % 4], hp = 10, hp_max = 10, armor_class = 12, action_available = true, bonus_available = true})
		if args.has("heroes"):      # the four players with bodies of their own
			Roster.learn(range(4).map(func(k: int) -> Dictionary:
				units[k].kind = "fighter"
				return {id = "u%d" % k, kind = "fighter", species_id = ["human", "elf", "dwarf", "human"][k], class_id = ["fighter", "ranger", "barbarian", "wizard"][k], look = HeroLook.start(["human", "elf", "dwarf", "human"][k], ["male", "female", "dwarf", "female"][k])}))
	if not "scenery" in without:
		for t: Array in THINGS: units.append({id = t[0], name = t[0], kind = t[0], controller = "scenery", position = {x = t[1], y = t[2]}, facing = "S", hp = 1, hp_max = 1, footprint_w = t[3], footprint_h = t[3], armor_class = 1})
	add_child(battle)
	battle.set_process(false)
	var tiles := []
	for x in 15: for y in 15: tiles.append({x = x, y = y})
	battle.show_state({session_instance = "x", width = 15, height = 15, units = units, visible_tiles = tiles, discovered_tiles = tiles, reachable_tiles = tiles.slice(60, 120), attackable_unit_ids = [], deployment_pending = false, deployment_tiles = [], deployment_targets = [], selected_unit_id = null, active_unit_id = null, active_side = "player", initiative_order = [], initiative_ties = [], combat_actions = [], combat_log = [], round_number = 1, state_revision = 1, reachable_routes = {}, armed_action_id = null})
	if args.has("state"):      # one of the states of tests/states.py instead
		battle.land.wish_time = args.get("time", "")
		battle.forget()
		battle.show_state(JSON.parse_string(FileAccess.get_file_as_string(args.state)))
	if "ground" in without: battle.stage.ground.visible = false
	if "shadow" in without: battle.stage.sun.shadow_enabled = false
	if "finish" in without: battle.stage.world.compositor = null
	if "msaa" in without: get_viewport().msaa_3d = Viewport.MSAA_DISABLED
	if args.has("walk"): for f: Figure in battle.figures.values(): if not f.scenery: f.actor.walk(true)
	for i in int(args.get("times", "1")) - 1:      # draws the whole picture several times in a frame: shows what is possible although the screen shows fewer
		var s := SubViewport.new()
		s.size = get_window().size
		s.world_3d = get_viewport().world_3d
		s.msaa_3d = get_viewport().msaa_3d
		s.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		var c := battle.stage.camera.duplicate() as Camera3D
		s.add_child(c)
		add_child(s)
		c.global_transform = battle.stage.camera.global_transform
		c.make_current()
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)

func _process(dt: float) -> void:
	var t0 := Time.get_ticks_usec()
	battle.step(dt)
	n += 1
	if n < 60: return
	if began == 0: began = Time.get_ticks_msec()
	var v := get_viewport().get_viewport_rid()
	times.step.append((Time.get_ticks_usec() - t0) / 1000.0)
	times.frame.append(dt * 1000)
	times.gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(v))
	times.cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(v) + RenderingServer.get_frame_setup_time_cpu())
	if Time.get_ticks_msec() - began > 6000:
		var line := "%s: " % get_window().size
		for k: String in times:
			times[k].sort()
			line += "%s middle %.2f, 95%% %.2f   " % [k, times[k][times[k].size() / 2], times[k][int(times[k].size() * .95)]]
		print(line, " = %d frames a second, draw calls %d" % [roundi(1000.0 / times.frame[times.frame.size() / 2]), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
		get_tree().quit()
