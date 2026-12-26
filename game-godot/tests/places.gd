extends Node
## Pictures of places and sheets of the campaign, from states of a server that were written down:   G --path game-godot res://tests/places.tscn -- <file with CampaignViews> <folder> 1920x1080 5 28:Trade 7:Who
## After the number of a state: a sheet by its title, Trade, Who, Map, Hooks, or the name of a button to press (Do_…, Tab_…).
func _ready() -> void: go.call_deferred()
func go() -> void:
	var tree := get_tree()
	var root := get_window()
	var a := OS.get_cmdline_user_args()
	Settings.calm = true
	root.size = Vector2i(int(a[2].get_slice("x", 0)), int(a[2].get_slice("x", 1)))
	Ui.fit(root)
	var views: Array = JSON.parse_string(FileAccess.get_file_as_string(a[0]))
	var b := Battle.new()
	root.add_child(b)
	b.sounds.muted = true
	b.hud.act.connect(func(x: Dictionary) -> void: print("ACT ", JSON.stringify(x)))
	for what: String in a.slice(3):
		var v: Dictionary = views[int(what.get_slice(":", 0))]
		b.show_state(Link.shown(v, {}))
		for s in b.hud.sheets: s.close()
		var panel := what.get_slice(":", 1) if ":" in what else ""
		if panel == "Who": b.hud.camp.who.show_hero(v.party[1].unit.id)
		elif panel == "Trade": b.hud.camp.trade.open()
		elif panel == "Map": b.hud.large_map.open()
		elif panel == "Hooks": b.hud.story._unfold("Hooks")
		elif panel.begins_with("Do_") or panel.begins_with("Tab_"): (b.hud.root.find_child(panel.validate_node_name(), true, false) as Button).pressed.emit()
		elif panel: b.hud.camp.show_panel(panel)
		for i in 12: await tree.process_frame
		RenderingServer.force_draw()
		var file := "%s/%s_%s.png" % [a[1], a[2], what.validate_filename().replace(" ", "_").replace("&", "").replace(":", "_")]
		root.get_texture().get_image().save_png(file)
		print(file)
	tree.quit()
