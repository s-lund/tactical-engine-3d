extends Node
## Shows states of the game without a server and saves pictures (tests/states.py writes such states):
##   godot --path game-godot res://tests/look.tscn -- --states <folder> --only room_,fixture_f5 --out <folder> [--time night] [--turn 1] [--zoom 90] [--at x,y] [--after 1.5] [--bare] [--moments .05,.2,.5]
## --after: seconds that pass before the picture.  --time: another light than the one that belongs to the place (morning, dusk, night, room, rain, sea).  --bare: without the controls.  --moments: seconds after a blow of the state has landed, one picture for each.
var battle := Battle.new()

func _ready() -> void:
	seed(3)
	var a := Cli.read()
	if a.has("size"): get_window().size = Vector2i(int(a.size.get_slice("x", 0)), int(a.size.get_slice("x", 1)))
	add_child(battle)
	battle.set_process(false)
	battle.land.wish_time = a.get("time", "")
	battle.sounds.muted = true
	battle.hud.visible = not a.has("bare")
	var files := Array(DirAccess.get_files_at(a.states)).filter(func(f: String) -> bool: return f.ends_with(".json") and Array((a.get("only", "") as String).split(",")).any(func(x: String) -> bool: return f.begins_with(x)))
	for file: String in files:
		var s: Dictionary = JSON.parse_string(FileAccess.get_file_as_string((a.states as String).path_join(file)))
		battle.forget()
		battle.show_state(s)
		battle.stage.yaw_to = PI / 4 + int(a.get("turn", "0")) * PI / 2
		battle.show_state(s)
		if a.has("zoom"): battle.stage.zoom_to = float(a.zoom)
		if a.has("at"): battle.stage.target_to = battle.land.on(float(a.at.get_slice(",", 0)), float(a.at.get_slice(",", 1)))
		battle.stage.look(0)
		battle.land.step(0)
		if a.has("moments"):
			await _moments(a, file.get_basename())
			continue
		var left := float(a.get("after", "1.0"))
		while left > 0:
			battle.step(minf(left, 1 / 30.0))
			left -= 1 / 30.0
			if int(left * 30) % 5 == 0: await get_tree().process_frame
		for i in 3: await get_tree().process_frame
		await Cli.save(get_viewport(), (a.out as String).path_join(file.get_basename() + (a.get("tag", "") as String) + ".jpg"))
	get_tree().quit()

func _moments(a: Dictionary, file: String) -> void:
	var before := battle.log_blows.size()
	for i in 200:
		battle.step(1 / 60.0)
		await get_tree().process_frame
		if battle.log_blows.size() > before: break
	var t := 0.0
	var n := 0
	for m: String in (a.moments as String).split(","):
		while t < float(m):
			battle.step(1 / 60.0)
			t += 1 / 60.0
			await get_tree().process_frame
		n += 1
		await Cli.save(get_viewport(), (a.out as String).path_join("%s-%d%s.jpg" % [file, n, a.get("tag", "")]))
