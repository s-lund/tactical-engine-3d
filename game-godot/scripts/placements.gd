extends "res://scripts/scenery.gd"
## Freeze a real battle at its opening state. No network, input to the battle or save data.
const SOURCE := "res://build/encounters.json"
const TITLES := ["Drowned Mill", "Desecrated Row", "Mine entrance", "Dig floor", "Pen guard", "Old crypt",
	"Holms Ridge", "Ashdown Creek", "Tave Marshes",
	"Imperial Fleet", "Azure Trial", "Crystal Trench",
	"Rednut River Snake Dens", "Thornbrush Island", "Sunken Blood-Scriptorium",
	"Muncaester Wagons", "Shingle Supply Cove", "Ant Queen’s Chamber",
	"Egbert’s Farm", "Scytheback’s Silver Mines", "Daur Anthar Viz-Forge"]
const BAY := preload("res://scripts/smoking_bay_scenery.gd")
var brief := VBoxContainer.new()
var explain := true
const ROOMS := preload("res://scripts/hollowbeck_scenery.gd")
const REGIONS := preload("res://scripts/region_scenery.gd")
const CYAN := Color("#73e4d8")
var battle := Battle.new()
var openings: Array
var clustered := true
var beside := true
var entries: Array[Dictionary]
var overlay := MeshInstance3D.new()
var original := false
var guides := false
var show_figures := true

func _setup_viewer() -> void:
	stage = battle.stage
	land = battle.land
	battle.process_mode = Node.PROCESS_MODE_DISABLED
	add_child(battle)
	_controls()
	menu.add_theme_constant_override("separation",1 if get_viewport().size.y < 780 else 4)
	ui.add_child(brief)
	display.add_child(overlay)
	overlay.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _ready() -> void:
	_setup_viewer()
	if not FileAccess.file_exists(SOURCE):
		push_error("Run game-godot/placements.cmd to prepare encounter states.")
		get_tree().quit(1)
		return
	openings = JSON.parse_string(FileAccess.get_file_as_string(SOURCE))
	var args := Cli.read()
	clustered = not args.has("previous")
	beside = not args.has("behind")
	if openings.size() != TITLES.size() or not openings[6].has("resized") or not openings.back().has("nearest"):
		push_error("Refresh the encounter openings with placements.cmd.")
		get_tree().quit(1)
		return
	for opening: Dictionary in openings:
		if opening.has("campaign"): opening.live = Link.shown(opening.campaign, {})
		if opening.has("open_floor"):
			opening.previous_floor = Link.shown(opening.campaign.merged({combat = opening.open_floor},true), {})
	_show(int(args.get("map", 1 if args.has("shots") else 7))-1)
	_apply_options(args)

func _apply_options(args: Dictionary) -> void:
	if args.has("guides"): _guides()
	if args.has("alone"): _figures()
	if args.has("item"): _inspect(entries[int(args.item)-1].hint.feature_id)
	if args.has("original"): _before()
	if args.has("check"): _check()
	elif args.has("shots"): _shots(args.shots, args.has("map"))

func _show(index: int) -> void:
	page = posmod(index, openings.size())
	original = false
	focus = ""
	land.regional_art = true
	land.forget()
	_load_layout()
	_inspect("")

func _resized() -> bool:
	return openings[page].has("resized")

func _size(s: Dictionary) -> String:
	return "%d×%d" % [s.width,s.height]

func _site() -> String:
	if _regional_comparison(): return openings[page].site
	return _bay() if _bay() else REGIONS.site_for(_opening())

func _regional_comparison() -> bool:
	return openings[page].has("site")

func _has_routes() -> bool:
	return openings[page].has("routes")

func _bay() -> String:
	return openings[page].get("bay","")

func _previous() -> bool:
	return not clustered and openings[page].has("previous")

func _layout_key() -> String:
	if _has_routes(): return "previous_floor" if original else "live"
	if _previous(): return "previous"
	if not beside and openings[page].has("behind"): return "behind"
	return "live"

func _opening() -> Dictionary:
	return openings[page][_layout_key()]

func _load_layout() -> void:
	var previous := _layout_key() != "live"
	get_window().title = "Encounter placement · " + TITLES[page] + (" · Previous layout" if previous else " · Live layout")
	if _resized(): get_window().title += " " + _size(_opening())
	battle.scenery.use_packing = not _previous()
	# Changing grid dimensions calls Battle.fit. Keep the comparison at
	# the viewer's focus, zoom and lateral offset across both floors.
	var centre := stage.target_to
	var zoom := stage.zoom_to
	var aside := stage.aside
	battle.show_state(_opening())
	if REGIONS.wide(_site()) or _resized():
		stage.target_to = centre
		stage.zoom_to = zoom
		stage.aside = aside
		stage.look(0)
	battle.hud.hide()
	battle.marks.show_state(battle.state, true)
	entries = battle.scenery.rows.duplicate()
	_draw_guides()

func _focus_anchor(fallback := Vector3.ZERO) -> Vector3:
	for row in entries:
		if row.hint.feature_id == focus: return row.get("target", row.centre)
	return fallback

func _layout(use_cluster: bool, at_side := beside) -> void:
	if not openings[page].has("previous") or (use_cluster == clustered and at_side == beside): return
	var last := _focus_anchor()
	clustered = use_cluster
	beside = at_side
	_load_layout()
	# Compare the entire map from the same camera, or track the inspected item.
	stage.target_to += _focus_anchor() - last
	stage.look(0)
	if original:
		original = false
		_before()
	else:
		_present()
		_menu()

func _before() -> void:
	original = not original
	var current_light := stage.time
	# The previous 14×12 boards in this batch already had scenery.
	land.regional_art = not original or _resized()
	if _has_routes(): land.forget()
	if _resized():
		# Follow a shared feature. For a live-only obstacle retain the
		# same world-space view in both directions.
		var anchor := _focus_anchor(Vector3.INF)
		_load_layout()
		if anchor.is_finite():
			stage.target_to += _focus_anchor(anchor)-anchor
			stage.look(0)
	elif original and not REGIONS.wide(_site()):
		battle.show_state(_opening().merged({scenery_placements = []}, true))
		battle.hud.hide()
		battle.marks.show_state(battle.state, true)
		if _has_routes():
			get_window().title = "Encounter placement · " + TITLES[page] + " · Previous layout"
			_draw_guides()
	else:
		_load_layout()
	if _site(): stage.light(current_light)
	if _site() == "tave": REGIONS.moonlight(stage)
	if _bay(): BAY.light(stage,_bay())
	_present()
	_menu()

func _present() -> void:
	stage.ground_look.set_shader_parameter("grid", .22 if grid else 0.)
	# Raised masonry and water sit above the ground shader's grid.
	battle.marks.look.set_shader_parameter("grid", (.35 if land.heights else .15) if grid else 0.)
	overlay.visible = guides
	for f: Figure in battle.figures.values():
		f.visible = f.scenery or show_figures
		if f.ring: f.ring.hide()
		for sign_node: Node3D in f.signs.values(): sign_node.hide()
		f.set_height(land)
		f.update(0)

func _inspect(key: String) -> void:
	focus = key
	_present()
	_frame()
	_menu()

func _margins() -> float:
	var screen := get_viewport().get_visible_rect().size
	var left := width+24. if ui.visible else 0.
	var right := clampf(screen.x*.204,233.,312.)+24. if _has_routes() and ui.visible and explain else 0.
	stage.aside = (right-left)*.5
	return screen.x-left-right-42.

func _frame() -> void:
	if not openings or not stage: return
	var screen := get_viewport().get_visible_rect().size
	width = clampf(screen.x*.19, 222., 288.)
	var available := _margins()
	stage.up = deg_to_rad(38.)
	stage.yaw_to = deg_to_rad(18.)
	stage.target_to = Vector3.UP*.25
	var size := Vector2(land.w, land.h) * Kinds.TILE
	var across := size.x*.95 + size.y*.31 + 1.5
	var high := (size.y*.95 + size.x*.31)*sin(stage.up) + 2.8
	if page >= 3:
		across += 1.65
		high += 1.1
		stage.target_to.y = 1.04
		if _resized():
			# Fit both openings to one scale, including the banks on all four sides.
			var live: Dictionary = openings[page].live
			var extent := Vector2(live.width,live.height)*Kinds.TILE
			stage.up = deg_to_rad(43.)
			stage.yaw_to = deg_to_rad(-9. if _site() in ["ashdown","cove","garden","thornbrush"] else 10.)
			stage.target_to = Vector3(-1.5 if _site() in ["fleet","rednut"] else 0.,1.15,-.8)
			across = extent.x+extent.y*.18+10.
			high = (extent.y+extent.x*.18)*sin(stage.up)+8.
		elif REGIONS.wide(_site()):
			stage.yaw_to = deg_to_rad({farm = 10., silver = -8., forge = 8.}[_site()])
			stage.up = deg_to_rad(43.)
			stage.target_to = Vector3(0.,1.,-1.6 if _site() == "silver" else -.65)
			across = 49. if _site() != "forge" else 46.5
			high = 36.
		elif _site() == "scriptorium":
			stage.yaw_to = deg_to_rad(14.)
			stage.up = deg_to_rad(41.)
			stage.target_to = Vector3(0.,1.15,-.52)
			across = 30.
			high = 22.
		elif battle.state.world.encounter_id == "encounter.ghoul":
			stage.yaw_to = deg_to_rad(36.)
			high += 1.60
	for row in entries:
		if row.hint.feature_id != focus: continue
		var point: Vector3 = row.get("target", row.centre)
		stage.target_to = point + Vector3.UP*.63
		stage.yaw_to += row.yaw
		stage.up = deg_to_rad(26.)
		across = 5.7
		high = 3.9
		if row.has("span"):
			across = row.span
			high = maxf(3.9, row.height+1.65)
			stage.target_to = point + Vector3.UP*maxf(.44,row.height*.48)
			stage.yaw_to = row.yaw + deg_to_rad(13.)
			if row.get("model") == "breached_drain":
				stage.target_to = point + Vector3(-.25,1.33,-.28)
				stage.up = deg_to_rad(28.)
				high = 9.5
			elif row.get("model") == "claw_tracks":
				stage.target_to = (row.parts[0].origin+row.parts[1].origin)*.5
				stage.up = deg_to_rad(61.)
				stage.yaw_to = deg_to_rad(-38.)
				across = 7.3
			elif row.get("model") == "timber_stack":
				stage.yaw_to = deg_to_rad(25.)
			elif row.get("model") == "glass_ribs":
				stage.yaw_to = deg_to_rad(61.)
				stage.up = deg_to_rad(32.)
			elif row.get("model") == "rednut_tree":
				across = 10.5
			elif row.get("model") in ["scriptorium_table","broken_sty","tipped_coop","wrecked_tub","field_wall"]:
				stage.up = deg_to_rad(40.)
			elif row.get("model") in ["cask_rack","ash_pit","brood_clutch"]:
				stage.up = deg_to_rad(46.)
				if row.model == "cask_rack": stage.yaw_to += PI
	stage.zoom_to = minf(available/across, (screen.y-60)/high)
	stage.look(0)

func _grid() -> void:
	grid = not grid
	_present()
	_menu()

func _guides() -> void:
	guides = not guides
	if guides: grid = true
	_present()
	_menu()

func _figures() -> void:
	show_figures = not show_figures
	_present()
	_menu()

func _layout_options() -> void:
	if _has_routes():
		_label("PREVIOUS LAYOUT" if original else "LIVE LAYOUT", 14, GOLD)
	elif _site(): _label("LIVE LAYOUT", 14, GOLD)
	if openings[page].has("previous"):
		var preview := _layout_key() != "live"
		_label("PREVIEW     ·     C" if preview else "LIVE LAYOUT     ·     C", 14, GOLD)
		var layouts := HBoxContainer.new()
		menu.add_child(layouts)
		_button(layouts, "Previous", _layout.bind(false), not clustered)
		_button(layouts, "Clustered", _layout.bind(true), clustered)
		if clustered and openings[page].has("behind"):
			var guard := HBoxContainer.new()
			menu.add_child(guard)
			_button(guard, "By guard", _layout.bind(true, true), beside)
			_button(guard, "Behind guard", _layout.bind(true, false), not beside)
	var compare := HBoxContainer.new()
	menu.add_child(compare)
	var labels := ["Previous","Live"] if _has_routes() else ["Original art","Placed art"]
	if REGIONS.wide(_site()) or _resized():
		labels = ["Old "+_size(openings[page].previous_floor),"Live "+_size(openings[page].live)]
	_button(compare, labels[0], _compare.bind(true), original)
	_button(compare, labels[1], _compare.bind(false), not original)

func _menu() -> void:
	for child in menu.get_children():
		menu.remove_child(child)
		child.queue_free()
	menu.position = Vector2(18, 18)
	menu.size = Vector2(width, 0)
	var sets := GridContainer.new()
	sets.columns = 4
	menu.add_child(sets)
	var first := page - page%3
	for group in range(0,TITLES.size(),3):
		_button(sets, "%d–%d" % [group+1,group+3], _show.bind(group), first == group)
		sets.get_child(-1).add_theme_font_size_override("font_size", 14)
	for i in range(first, first+3): _button(menu, "%d    %s" % [i+1, TITLES[i]], _show.bind(i), page == i)
	menu.add_spacer(false).custom_minimum_size.y = 5
	_layout_options()
	_button(menu, "Whole map", _inspect.bind(""), focus.is_empty())
	for row in entries:
		var name_: String = row.get("title", Kinds.title(row.model)) if row.has("model") else "Skipped"
		var title := name_ if _site() else "%d, %d    %s" % [row.tile.x, row.tile.y, name_]
		_button(menu, title, _inspect.bind(row.hint.feature_id), focus == row.hint.feature_id)
		if row.reason: _label(row.reason, 15, Color("#f2997d"))
	var tools := HBoxContainer.new()
	menu.add_child(tools)
	_button(tools, "Pause" if spin else "Orbit", _spin, spin)
	_button(tools, "Grid", _grid, grid)
	_button(tools, "Guides", _guides, guides)
	_button(menu, "Hide figures" if show_figures else "Show figures", _figures)
	var turn := HBoxContainer.new()
	menu.add_child(turn)
	_button(turn, "‹   Q", _turn.bind(-1))
	_button(turn, "Reset", _frame)
	_button(turn, "E   ›", _turn.bind(1))
	if guides:
		if _has_routes(): _label("White    Sample route", 15, IVORY)
		if _show_bases():
			if battle.state.cover_tiles or entries.any(func(row: Dictionary) -> bool: return row.has("cells")):
				_label("Gold    Cover tile", 15, GOLD)
			if entries: _label("Teal    Base and facing", 15, CYAN)
	if _regional_comparison():
		for child in menu.get_children():
			if child is Button: child.add_theme_font_size_override("font_size", 15 if get_viewport().size.y < 760 else 16)
	_help(get_viewport().get_visible_rect().size)
	_brief()

func _messages() -> Array:
	var site := _site()
	var info: Dictionary = openings[page]
	var notes: Array
	if REGIONS.wide(site): notes = REGIONS.FARM_MINES_FORGE.NOTES[site]
	elif REGIONS.WAGONS_COVE_WARRENS.NOTES.has(site): notes = REGIONS.WAGONS_COVE_WARRENS.NOTES[site]
	elif REGIONS.SHIRE_CASTLE.NOTES.has(site): notes = REGIONS.SHIRE_CASTLE.NOTES[site]
	elif _bay(): notes = BAY.NOTES[site]
	else: notes = REGIONS.BANKS.NOTES[site]
	var effect: String = notes[3] if notes.size() > 3 else "The obstacles block movement and offer half cover."
	var title := "Inferred placement"
	var trip := "Route cost in squares"
	if _resized():
		title += "   ·   "+_size(info.live)+"   ·   %.0f × %.0f m" % [info.live.width*Kinds.TILE,info.live.height*Kinds.TILE]
		effect += " Cover changes on %d/%d opening lines. All targets stay visible." % [info.changed,info.pairs]
		trip = "Shortest hero approach in squares"
	else:
		effect += " Cover changes on %d/%d opening lines from enemies and %d/%d from heroes." % [info.changed, info.pairs, info.returning, info.pairs]
		if REGIONS.wide(site):
			trip = "Shortest approach in squares\nPrevious %.2f   ·   Live %.2f" % info.nearest + "\n\nSample route in squares"
	trip += "\nPrevious %.2f   ·   Live %.2f" % info.costs
	if info.has("open_cost") and info.obstacles:
		trip += "\nOpen "+_size(info.live)+" floor   %.2f" % info.open_cost
	trip += "\n\nF   Show route and footprints\nTab   Compare layouts"
	return [notes[0],notes[1],title,notes[2],"Tactical effect",effect,trip]

func _brief() -> void:
	for child in brief.get_children():
		brief.remove_child(child)
		child.queue_free()
	brief.visible = _has_routes()
	if not brief.visible: return
	var screen := get_viewport().get_visible_rect().size
	var w := clampf(screen.x*.204,233.,312.)
	brief.position = Vector2(screen.x-w-18,18)
	brief.size = Vector2(w,0)
	_button(brief, "Story and tactics    ·    B", _explain, explain)
	if not explain: return
	var messages := _messages()
	for i in messages.size():
		var line := Label.new()
		line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		line.text = messages[i]
		line.add_theme_font_override("font",FACE)
		line.add_theme_font_size_override("font_size",16 if screen.y>=760 else 14)
		line.add_theme_color_override("font_color",GOLD if i in [0,2,4] else IVORY)
		line.add_theme_stylebox_override("normal",_box(PANEL,12,7))
		brief.add_child(line)

func _explain() -> void:
	explain = not explain
	_brief()
	_margins()
	stage.look(0)

func _compare(before: bool) -> void:
	if original != before: _before()

func _turn(direction: int) -> void:
	stage.yaw_to += PI*.5*direction

func _process(dt: float) -> void:
	super(dt)
	land.step(dt)
	battle.lights.step(dt)
	battle.marks.step(dt)
	for f: Figure in battle.figures.values(): f.update(dt)
	_visibility(dt)

func _visibility(dt: float) -> void:
	if show_figures and focus.is_empty():
		battle._thin(dt)
	else:
		for a: Actor in battle.scenery.edges.values(): a.see(1.)
		for f: Figure in battle.figures.values():
			if f.scenery: f.actor.see(1.)

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		match e.keycode:
			KEY_C: _layout(not clustered)
			KEY_TAB: _before()
			KEY_F: _guides()
			KEY_B:
				if _has_routes(): _explain()
			KEY_H:
				super(e)
				_margins()
			KEY_L:
				super(e)
				if _site() == "tave": REGIONS.moonlight(stage)
				if _bay(): BAY.light(stage,_bay())
			_: super(e)
		return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and not e.pressed and not dragged:
		var best := INF
		var key := ""
		for row in entries:
			if not row.has("model"): continue
			for part: Dictionary in row.get("parts",[row]):
				var height: float = Kinds.models[part.get("key",row.model)].height_m
				var at := stage.camera.unproject_position(part.origin + Vector3.UP*height*.43)
				var d := at.distance_to(e.position)
				if d < best and d < stage.zoom*.94:
					best = d
					key = row.hint.feature_id
		if key: _inspect(key)
		return
	super(e)

func _show_bases() -> bool:
	return not (_has_routes() and original and not _resized())

func _draw_guides() -> void:
	var mesh := ImmediateMesh.new()
	var ink := StandardMaterial3D.new()
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ink.vertex_color_use_as_albedo = true
	ink.vertex_color_is_srgb = true
	ink.no_depth_test = true
	ink.render_priority = 12
	mesh.surface_begin(Mesh.PRIMITIVE_LINES, ink)
	if _has_routes():
		var path: Array = openings[page].routes[0 if original else 1]
		var last := Vector3.ZERO
		for cell: Array in path:
			var here := land.on(cell[0],cell[1])+Vector3.UP*.13
			if last != Vector3.ZERO:
				for offset: float in [-.019,0.,.019]:
					var d := Vector3.UP.cross(here-last).normalized()*offset
					_segment(mesh,last+d,here+d,Color.WHITE)
			_rect(mesh,here,[-.072,-.072,.072,.072],0,IVORY)
			last = here
	for row in entries:
		if not _show_bases(): break
		var centre: Vector3 = row.centre + Vector3.UP*.04
		var half := Kinds.TILE*.5
		for cell: Dictionary in row.get("cells",[]):
			_rect(mesh,land.on(cell.x,cell.y)+Vector3.UP*.09,[-half,-half,half,half],0.,GOLD)
		if row.has("cover_tile"):
			centre = land.on(row.cover_tile.x,row.cover_tile.y) + Vector3.UP*.04
		if not row.has("parts") or row.has("cover_tile"):
			_rect(mesh, centre, [-half, -half, half, half], 0., GOLD)
		if not row.has("model"):
			_segment(mesh, centre-Vector3(.4, 0, .4), centre+Vector3(.4, 0, .4), Color.TOMATO)
			_segment(mesh, centre-Vector3(.4, 0, -.4), centre+Vector3(.4, 0, -.4), Color.TOMATO)
			continue
		for part: Dictionary in row.get("parts",[row]):
			var lift := .35 if row.hint.anchor == "deck" else .05
			if part.get("key") == "moon_lilies": lift += Land.DEPTHS.ankle
			var base: Vector3 = part.origin
			# The front wall is shown in section. Mark its footprint at
			# floor level even when the mesh continues below the surface.
			if _bay() or REGIONS.wide(_site()): base.y = 0.
			_rect(mesh, base + Vector3.UP*lift, part.ground, part.get("yaw", row.yaw), CYAN)
		var d := Vector3.BACK.rotated(Vector3.UP, row.yaw)
		var tip: Vector3 = row.target + Vector3.UP*.06 + d*.64
		_segment(mesh, tip - d*.64, tip, CYAN)
		for side in [-1, 1]:
			_segment(mesh, tip, tip - d.rotated(Vector3.UP, side*.56)*.18, CYAN)
	mesh.surface_end()
	overlay.mesh = mesh

func _rect(mesh: ImmediateMesh, at: Vector3, bounds: Array, yaw: float, colour: Color) -> void:
	var corners := [Vector3(bounds[0], 0, bounds[1]), Vector3(bounds[2], 0, bounds[1]),
		Vector3(bounds[2], 0, bounds[3]), Vector3(bounds[0], 0, bounds[3])]
	for i in 4:
		_segment(mesh, at+corners[i].rotated(Vector3.UP, yaw), at+corners[(i+1)%4].rotated(Vector3.UP, yaw), colour)

func _segment(mesh: ImmediateMesh, a: Vector3, b: Vector3, colour: Color) -> void:
	mesh.surface_set_color(colour)
	mesh.surface_add_vertex(a)
	mesh.surface_add_vertex(b)

func _shots(folder: String, single: bool) -> void:
	set_process(false)
	var args := Cli.read()
	var shire_castle := args.has("shire-castle") or args.has("proposals")
	var wagons := args.has("wagons-cove-warrens") or args.has("review-16")
	var wide := args.has("farm-mines-forge") or args.has("review-19")
	var batch := args.has("review") or args.has("bay") or shire_castle or wagons or wide
	var first := (12 if shire_castle else 9 if args.has("bay") else 6 if args.has("review") else page) if not single else page
	if not single and wagons: first = 15
	if not single and wide: first = 18
	var limit := first+1 if single else first+3 if batch else openings.size()
	for i in range(first, limit):
		if args.has("resized") and not openings[i].has("resized"): continue
		if not single:
			_show(i)
			if args.has("original"): _before()
		if args.has("details") and _site() and entries:
			for index in {"holms":[0,3,4] if original else [1,4,5], "ashdown":[0,1,2] if original else [0,2,3], "tave":[0,1,3],
					"farm":[0,1,5], "silver":[0,1,6], "forge":[0,1,5],
					"wagons":[0,1,4], "cove":[0,1,4], "brood":[0,3,4],
					"rednut":[0,1,2], "thornbrush":[0,6,8], "scriptorium":[0,1,2],
					"fleet":[0,1,3], "garden":[0,2,3], "trench":[0,1,3]}[_site()]:
				_inspect(entries[index].hint.feature_id)
				_present()
				_visibility(1.)
				for tick in 5: await get_tree().process_frame
				await Cli.save(get_viewport(), folder.path_join("map_%d_item%d.jpg" % [i+1, index+1]))
			continue
		var start := stage.yaw_to
		for j in int(args.get("views", 4)):
			stage.yaw_to = start+j*PI/2
			stage.look(0)
			_present()
			_visibility(1.)
			for tick in 5: await get_tree().process_frame
			await Cli.save(get_viewport(), folder.path_join("map_%d_%d.jpg" % [i+1, j]))
	get_tree().quit()

func _check_room() -> bool:
	var before := entries.duplicate(true)
	var state := battle.state.duplicate(true)
	var cover := Land.set_of(state.cover_tiles)
	var camera := stage.camera.transform
	var placed := {}
	var counts := {}
	var picks := {}
	var ok := true
	var actors := battle.scenery.edges.duplicate()
	battle.show_state(_opening())
	battle.hud.hide()
	ok = ok and battle.scenery.edges == actors and battle.scenery.rows == before
	for row in entries:
		if row.reason or not row.parts:
			push_error(row.title + " " + row.reason)
			return false
		if row.has("cover_tile"): placed[row.cover_tile] = true
		picks[row.tile] = battle.tile_under(stage.camera.unproject_position(row.centre))
		for part: Dictionary in row.parts:
			var a: Actor = battle.scenery.edges[part.id]
			ok = ok and a.global_position.is_equal_approx(part.origin) and is_equal_approx(a.heading,row.yaw)
			counts[part.key] = int(counts.get(part.key,0))+1
			if part.key in ["iron_door","chain_wall"]:
				var north := land.place(4,0).z-Kinds.TILE*.5
				ok = ok and is_equal_approx(a.position.z,north-ROOMS.PEN_INSET)
				ok = ok and is_equal_approx(a.position.y,ROOMS.KERB_HEIGHT)
				if part.key == "iron_door":
					ok = ok and is_equal_approx(a.position.x,land.place(4,2).x)
			if row.hint.anchor == "deck":
				for dx in [-.75,.75]:
					var tile := land.tile_at(a.position.x+dx,a.position.z)
					ok = ok and land.raised.has(tile) and is_equal_approx(land.floor_of(tile),.30)
				continue
			# Check the complete silhouette against every standing centre, including
			# the two interactions, both sides of the door and all deployment tiles.
			var b: Array = Kinds.models[part.key].fit.extent
			for y in land.h:
				for x in land.w:
					var p := (land.place(x,y)-a.position).rotated(Vector3.UP,-row.yaw)
					var d := Vector2(p.x-clampf(p.x,b[0],b[2]),p.z-clampf(p.z,b[1],b[3]))
					if d.length() < battle.scenery.CLEAR:
						push_error("%s too close to %s" % [part.key, Vector2i(x,y)])
						ok = false
	print(TITLES[page],"  ",counts)
	ok = ok and placed.size() == cover.size() and cover.has_all(placed.keys())
	match state.world.encounter_id:
		"encounter.dig_floor":
			ok = ok and counts.pit_bench == 1 and counts.shale_crib == 3 and counts.haul_ramp == 5
		"encounter.pen_guard":
			ok = ok and counts.iron_door == 1 and counts.chain_wall == 2 and counts.straw_pallet == 4 and counts.powder_kegs == 1
		"encounter.ghoul":
			ok = ok and counts.vault_bay == 4 and counts.empty_crypt_shelves == 2
			ok = ok and counts.shrouded_shelves == 1 and counts.reliquary_box == 1 and cover.is_empty()
	_before()
	ok = ok and battle.scenery.edges.is_empty() and stage.camera.transform == camera
	for row in entries:
		ok = ok and picks[row.tile] == battle.tile_under(stage.camera.unproject_position(row.centre))
	_before()
	ok = ok and entries == before and battle.state == state and stage.camera.transform == camera
	_guides()
	_figures()
	for row in entries:
		_inspect(row.hint.feature_id)
		var start := stage.yaw_to
		for j in 4:
			_turn(1)
			stage.look(0)
			ok = ok and is_equal_approx(stage.yaw_to, start+(j+1)*PI/2)
	_figures()
	_guides()
	_inspect("")
	return ok

func _press(code: Key) -> void:
	var key := InputEventKey.new()
	key.keycode = code
	key.pressed = true
	_unhandled_input(key)

func _check_placement() -> bool:
	var info: Dictionary = openings[page]
	var before := entries.duplicate(true)
	var occupied := {}
	var site := _site()
	var ok := true
	var current: Dictionary = info.live
	var other: Dictionary = info.previous_floor
	var latest := REGIONS.WAGONS_COVE_WARRENS.BANKS.has(site)
	var banks: Array
	var models: Dictionary
	if REGIONS.wide(site):
		banks = REGIONS.FARM_MINES_FORGE.banks(site)
		models = REGIONS.FARM_MINES_FORGE.MODELS
		ok = land.w == 24 and land.h == 24 and other.width == 14 and other.height == 12
		ok = ok and REGIONS.site_for(other).is_empty()
	elif REGIONS.GROUPS.has(site):
		banks = REGIONS.GROUPS[site]
		models = REGIONS.BANKS.MODELS
	elif _bay():
		banks = BAY.BANKS[site]
		models = BAY.MODELS
	elif latest:
		banks = REGIONS.WAGONS_COVE_WARRENS.BANKS[site]
		models = REGIONS.WAGONS_COVE_WARRENS.MODELS
	else:
		banks = REGIONS.SHIRE_CASTLE.BANKS[site]
		models = REGIONS.SHIRE_CASTLE.MODELS
	if _resized():
		ok = ok and Vector2i(land.w,land.h) == REGIONS.RESIZED[site] and other.width == 14 and other.height == 12
		ok = ok and REGIONS.site_for(other) == site and land.bank_margin != Vector2.ZERO
		ok = ok and info.nearest[1] > info.nearest[0] and info.costs[1] >= info.open_cost
		var wrong := current.duplicate(true)
		wrong.width += 1
		ok = ok and REGIONS.site_for(wrong).is_empty()
	var actors := battle.scenery.edges.duplicate()
	var ground := stage.ground
	var props := {}
	for id in info.obstacles: props[id] = battle.figures[id].actor
	battle.show_state(_opening())
	battle.hud.hide()
	ok = ok and battle.state == current and site == info.site and land.site == site and stage.time == REGIONS.LIGHT[site]
	ok = ok and entries.size() == info.obstacles.size()+banks.size()
	ok = ok and battle.scenery.rows == before and actors == battle.scenery.edges and stage.ground == ground
	for id in props:
		var figure: Figure = battle.figures[id]
		ok = ok and figure.actor == props[id] and figure.actor.kind == models[id]
	if latest or REGIONS.wide(site):
		for f: Figure in battle.figures.values():
			if not f.actor is Model:
				push_error("Missing 3D model for " + f.unit.kind)
				ok = false
	var zone := Land.set_of(battle.state.deployment_tiles)
	var count := 0
	var crates := 0
	var counts := {}
	var features := {}
	if site in ["scriptorium", "brood", "forge"]: ok = ok and stage.time == "room" and land.water.is_empty()
	for row in entries:
		if row.reason or not row.parts:
			push_error(row.title + " " + row.reason)
			return false
		ok = ok and not features.has(row.hint.feature_id)
		features[row.hint.feature_id] = true
		for part: Dictionary in row.parts:
			counts[part.key] = counts.get(part.key,0)+1
			# Test off-centre silhouettes around their actual origins. Tall
			# canopies, rib tips and leaves may extend past their bases.
			var b: Array = Kinds.models[part.key].fit.extent
			if part.key in ["rednut_tree","copper_oak","twin_birch","river_birch","umbrella_pine","pollard_oak",
					"glass_ribs","river_sedge","marsh_irises","golden_reeds","cotton_reeds","cattails","hollow_oak"]:
				b = part.ground
			var offset := (Vector2(b[0]+b[2],b[1]+b[3])*.5).rotated(-part.yaw)
			var size := Vector2(b[2]-b[0],b[3]-b[1])*.5
			var axis := Vector2.RIGHT.rotated(part.yaw).abs()
			var reach := Vector2(size.dot(axis),size.dot(Vector2(axis.y,axis.x)))
			if row.has("cells"):
				var f: Figure = battle.figures[part.id]
				var half := Vector2(f.span)*Kinds.TILE*.5-offset.abs()
				ok = ok and f.scenery and f.actor.kind == part.key and f.unit.cover_degree == "half"
				ok = ok and f.position.is_equal_approx(row.target) and is_equal_approx(f.actor.heading,row.yaw)
				if reach.x > half.x or reach.y > half.y:
					push_error("Outside solid footprint " + part.id)
					ok = false
				for cell: Dictionary in row.cells:
					var tile := Vector2i(cell.x,cell.y)
					ok = ok and not occupied.has(tile) and not zone.has(tile)
					ok = ok and battle.tile_under(stage.camera.unproject_position(land.on(tile.x,tile.y))) == tile
					occupied[tile] = true
			else:
				var actor: Actor = battle.scenery.edges[part.id]
				count += 1
				if part.key == "abrams_freight": crates += 1
				ok = ok and actor.kind == part.key and actor.position.is_equal_approx(part.origin) and is_equal_approx(actor.heading,part.yaw)
				var point := Vector2(part.origin.x,part.origin.z)
				if site in ["ashdown","tave"] and part.key in ["moon_lilies","timber_stack","corduroy_ford"]:
					var bank := REGIONS._bank(site,point.x,point.y,land.bank_margin)
					if part.key == "moon_lilies": ok = ok and bank < 0.
					if part.key == "timber_stack": ok = ok and bank > .68
					if part.key == "corduroy_ford":
						ok = ok and bank < 0.
						for end in [-2.45,2.45]:
							ok = ok and REGIONS._bank(site,point.x+end,point.y,land.bank_margin) > 0.
				if part.key == "claw_tracks": continue
				var inner := (point+offset).abs()-reach
				if inner.x < land.w*Kinds.TILE*.5 and inner.y < land.h*Kinds.TILE*.5:
					push_error("Bank reaches the grid " + part.id)
					ok = false
	ok = ok and crates == (1 if site == "thornbrush" else 0) and count == battle.scenery.edges.size()
	if site == "holms": ok = ok and info.obstacles.size() == 5
	if site == "ashdown": ok = ok and info.obstacles.size() == 3 and not counts.has("snow_pine")
	if site == "tave": ok = ok and info.obstacles.is_empty()
	if site == "wagons": ok = ok and counts.upturned_wagon+counts.splintered_wagon == 4 and counts.ash_pit == 1
	if site == "cove": ok = ok and counts.shore_kettle == 1 and counts.driftwood_screen == 2 and counts.cask_rack == 2
	if site == "brood": ok = ok and counts.sealed_cube == 1 and counts.brood_clutch == 3
	if site == "farm": ok = ok and counts.broken_sty == 1 and counts.tipped_coop == 2
	if site == "silver": ok = ok and counts.blocked_adit == 1 and counts.wrecked_tub == 2
	if site == "forge": ok = ok and counts.cold_anvil == 1 and counts.viz_seam == 1 and counts.forge_bay == 22
	for cell: Array in info.routes[1]: ok = ok and not occupied.has(Vector2i(cell[0],cell[1]))
	if REGIONS.GROUPS.has(site):
		# An unrelated battle on the same grid must invalidate both art layers.
		var unrelated := current.duplicate(true)
		unrelated.campaign.regional_arcs.active_combat.encounter_id = "encounter.unrelated"
		battle.show_state(unrelated)
		ok = ok and land.site.is_empty() and battle.scenery.edges.is_empty() and stage.ground != ground
		battle.show_state(current)
		ok = ok and battle.scenery.rows == before and land.site == site
	if not ok: push_error("Placement or tile picking failed in " + site)
	var initial_guides := guides
	var initial_figures := show_figures
	var initial_notes := explain
	_press(KEY_F)
	_figures()
	for row in entries:
		_inspect(row.hint.feature_id)
		var heading := stage.yaw_to
		for i in 4:
			_press(KEY_E)
			stage.look(0)
		ok = ok and is_equal_approx(stage.yaw_to,heading+TAU)
	if _resized(): _inspect("")
	_press(KEY_B)
	var heading := stage.yaw_to
	var distance := stage.zoom_to
	var drag := InputEventMouseMotion.new()
	drag.button_mask = MOUSE_BUTTON_MASK_LEFT
	drag.position = Vector2(640,360)
	drag.relative = Vector2(34,12)
	_unhandled_input(drag)
	var wheel := InputEventMouseButton.new()
	wheel.button_index = MOUSE_BUTTON_WHEEL_UP
	wheel.pressed = true
	_unhandled_input(wheel)
	stage.look(0)
	ok = ok and stage.yaw_to != heading and stage.zoom_to > distance
	dragged = false
	var view := stage.camera.transform
	var zoom := stage.camera.size
	_press(KEY_TAB)
	ok = ok and battle.state == other
	if _resized():
		ok = ok and land.site == site and land.bank_margin == Vector2.ZERO and not battle.scenery.edges.is_empty()
		var old_cells := {}
		for unit: Dictionary in other.units:
			if unit.controller != "scenery": continue
			ok = ok and battle.scenery.by_unit.has(unit.id)
			for cell: Dictionary in Battle.tiles_of(unit): old_cells[Vector2i(cell.x,cell.y)] = true
		for cell: Array in info.routes[0]: ok = ok and not old_cells.has(Vector2i(cell[0],cell[1]))
	else:
		ok = ok and battle.scenery.edges.is_empty() and land.site.is_empty()
	ok = ok and stage.camera.transform == view and stage.camera.size == zoom
	ok = ok and guides != initial_guides and explain != initial_notes
	for id in info.obstacles:
		ok = ok and battle.figures.has(id) == (_resized() and site not in ["holms","ashdown"])
	_press(KEY_TAB)
	ok = ok and entries == before and battle.state == current and stage.camera.transform == view
	ok = ok and stage.camera.size == zoom and show_figures != initial_figures
	_press(KEY_B)
	_press(KEY_F)
	_figures()
	_press(KEY_ESCAPE)
	ok = ok and focus.is_empty()
	print(TITLES[page],"  ",occupied.size()," blocked cells, ",count," perimeter models, ", "passed" if ok else "FAILED")
	return ok

func _check() -> void:
	var ok := true
	var expected := [
		["loft_sacks", "harvest_sacks", "harvest_sacks", "loft_sacks"],
		["sun_headstone", "split_headstone", "shrine_headstone", "spire_headstone", "wheel_headstone"],
		["adit_ore_box", "adit_chest", "tool_crate"],
	]
	for i in openings.size():
		_show(i)
		if _regional_comparison():
			ok = _check_placement() and ok
			await get_tree().process_frame
			continue
		if i >= 3:
			ok = _check_room() and ok
			await get_tree().process_frame
			continue
		var models := entries.map(func(r: Dictionary) -> String: return r.get("model", r.reason))
		print(TITLES[i], "  ", models)
		if models != expected[i]:
			push_error("Missing or unexpected scenery on " + TITLES[i])
			get_tree().quit(1)
			return
		if _layout_key() == "live":
			# The meshes sit closer together than the centres of their cover tiles.
			for j in [[0, 2], [], [1]][i]:
				var a: Vector3 = entries[j].origin
				var b: Vector3 = entries[j+1].origin
				ok = ok and a.distance_to(b) < Kinds.TILE
		var first := entries[0].hint.feature_id as String
		var camera := stage.camera.transform
		var layout_key := InputEventKey.new()
		layout_key.keycode = KEY_C
		layout_key.pressed = true
		var before := entries.duplicate()
		_unhandled_input(layout_key)
		ok = ok and (before == entries) == (i == 1) and stage.camera.transform == camera
		_unhandled_input(layout_key)
		ok = ok and before == entries
		if openings[i].has("behind"):
			var first_layout := clustered
			var initial_side := beside
			_layout(true, true)
			var right := Land.set_of(battle.state.cover_tiles)
			_layout(true, false)
			var left := Land.set_of(battle.state.cover_tiles)
			ok = ok and right.has(Vector2i(7, 3)) and not right.has(Vector2i(5, 3))
			ok = ok and left.has(Vector2i(5, 3)) and not left.has(Vector2i(7, 3))
			_layout(first_layout, initial_side)
			ok = ok and before == entries and stage.camera.transform == camera
		if i != 1:
			_inspect(first)
			var delta := stage.target_to - _focus_anchor()
			_layout(not clustered)
			ok = ok and focus == first and delta.is_equal_approx(stage.target_to - _focus_anchor())
			_layout(not clustered)
			_inspect("")
		var cells := Land.set_of(battle.state.cover_tiles)
		ok = ok and entries.all(func(r: Dictionary) -> bool: return cells.has(r.tile))
		var where := stage.camera.transform
		var initial := battle.figures.size()
		var applied := battle.scenery.rows.duplicate()
		var picks := {}
		for row in entries:
			picks[row.tile] = battle.tile_under(stage.camera.unproject_position(row.centre))
		_before()
		ok = ok and battle.scenery.edges.is_empty() and battle.scenery.by_unit.is_empty()
		for row in entries:
			ok = ok and picks[row.tile] == battle.tile_under(stage.camera.unproject_position(row.centre))
			if row.hint.anchor == "unit":
				ok = ok and battle.figures[row.hint.unit_id].actor.kind == "grain_sacks"
		_before()
		ok = ok and battle.figures.size() == initial and stage.camera.transform == where and applied == battle.scenery.rows
		_figures()
		for f: Figure in battle.figures.values(): ok = ok and f.visible == f.scenery
		_figures()
		_guides()
		for row in entries:
			_inspect(row.hint.feature_id)
			var start := stage.yaw_to
			for j in 4:
				var key := InputEventKey.new()
				key.keycode = KEY_E
				key.pressed = true
				_unhandled_input(key)
				stage.look(0)
				ok = ok and is_equal_approx(stage.yaw_to, start + (j+1)*PI/2)
			if row.hint.anchor == "unit":
				var f: Figure = battle.figures[row.hint.unit_id]
				ok = ok and f.actor.kind == row.get("model") and is_equal_approx(f.position.y, .90)
				ok = ok and f.actor.get_child(0).global_position.is_equal_approx(row.origin)
			else:
				var a: Actor = battle.scenery.edges.get(row.hint.feature_id)
				ok = ok and a and a.position.is_equal_approx(row.origin)
				if not a: continue
				var z: float = absf(row.centre.z - a.position.z)
				var bounds: Array = Kinds.models[a.kind].fit.extent
				ok = ok and z - bounds[3] >= battle.scenery.CLEAR and Kinds.TILE-z + bounds[1] >= battle.scenery.CLEAR
				# A void on the adjoining side must remove only this edge.
				var other := land.tile_at(row.target.x, row.target.z*2-row.centre.z)
				land.pit[other] = true
				battle.scenery.refresh(battle, battle.state)
				ok = ok and not battle.scenery.edges.has(row.hint.feature_id)
				land.pit.erase(other)
				battle.scenery.refresh(battle, battle.state)
				ok = ok and applied == battle.scenery.rows
		_inspect("")
		await get_tree().process_frame
	print("Encounter placement check ", "passed" if ok else "FAILED")
	get_tree().quit(0 if ok else 1)
