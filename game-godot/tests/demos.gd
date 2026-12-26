extends SceneTree
## Opens every demonstration of the server once and shows it, without a window:
##   godot --headless --path game-godot --script res://tests/demos.gd
## Every unit has to stand on its tile, and Godot must not report a script error (look for "SCRIPT ERROR" above).
func _initialize() -> void:
	await process_frame      # Kinds has to be there first; that is why Battle is loaded late and without its name
	go()

func go() -> void:
	var host := Host.new()
	var link := Link.new()
	root.add_child(host)
	root.add_child(link)
	host.start({data = OS.get_temp_dir().path_join("godot-demos-test")})
	link.move_to(await host.ready_at)
	var battle: Node = load("res://scripts/battle.gd").new()
	root.add_child(battle)
	var why := [""]
	link.refused.connect(func(text: String) -> void: why[0] = text)
	link.fresh.connect(battle.forget)
	link.changed.connect(battle.show_state)
	var text := FileAccess.get_file_as_string(ProjectSettings.globalize_path("res://../engine-backend/demo_catalog.py"))
	var bad := 0
	var n := 0
	var find := RegEx.create_from_string("'(\\w+)': '")
	for m in find.search_all(text.get_slice("SPECIAL_DEMOS = {", 1).get_slice("}", 0)):
		var name_ := m.get_string(1)
		n += 1
		if not await link.begin(name_ + "_demo=true"):
			bad += 1
			print("FAULT refused: ", name_, ": ", why[0])
			continue
		for i in 3: await process_frame
		for u: Dictionary in link.state.units:
			if u.get("concealed", false): continue
			var f: Node3D = battle.figures.get(u.id)
			if f == null or f.unit.kind != u.kind or not Link.playback_of(link.state) and Vector2(f.position.x, f.position.z).distance_to(Vector2(battle.spot(u, u.position.x, u.position.y).x, battle.spot(u, u.position.x, u.position.y).z)) > .01:
				bad += 1
				print("FAULT ", name_, ": ", u.id, " is missing or stands wrong ", f.position if f else "missing", " instead of ", battle.spot(u, u.position.x, u.position.y))
	print("%d demonstrations, %s" % [n, "%d faults" % bad if bad else "all good"])
	quit(1 if bad else 0)
