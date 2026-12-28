extends Node3D
## Pictures of heroes with bodies of their own.   godot --path game-godot --resolution 1920x1080 res://tests/heroes.tscn -- --shot picture.png [--row classes|bodies|faces|colours|map] [--pose attack] [--moment .5] [--species elf] [--close] [--apart 1.3] [--near n [--whole]] [--without Head] [--light dusk] [--drawn fighter]
var stage := Stage.new()
var people: Array[Actor] = []

func _ready() -> void:
	HeroShape.folder = "user://figures_of_tests"
	add_child(stage)
	var a := Cli.read()
	stage.lay_ground(30, 12, func(px: float, pz: float) -> Array: return [.5 * Stage.patchy(px * .3, pz * .3), 0, 0, 0], 0)
	if a.has("light"): stage.light(a.light)
	seed(int(a.get("seed", "3")))
	var species: String = a.get("species", "human")
	var row := []      # [look, class]
	match a.get("row", "classes"):
		"classes":
			var starts := []
			for s: String in HeroLook.SPECIES: for b: String in HeroLook.bodies(s): starts.append([s, b])
			for c: String in HeroLook.card().classes:
				var s: Array = starts[row.size() % starts.size()]
				var l := HeroLook.start(s[0], s[1])
				if row.size() >= starts.size(): for part: String in ["body", "face", "hair", "beard", "colours"]: l = HeroLook.chance(l, part, s[0])
				row.append([l, c])
		"bodies": for b: String in HeroLook.bodies(species): for h: float in [-1.0, 0.0, 1.0]: for w: float in [-1.0, 0.0, 1.0]:
			var l := HeroLook.start(species, b)
			l.merge({height = h, build = w}, true)
			row.append([l, a.get("class", "")])
		"faces": for b: String in HeroLook.bodies(species): for i in 5:
			var l := HeroLook.start(species, b)
			if i: for part: String in ["face", "hair", "beard", "colours"]: l = HeroLook.chance(l, part, species)
			row.append([l, a.get("class", "")])
		"colours": for c: String in HeroLook.SKINS.values():
			var l := HeroLook.start(species)
			l.merge({skin = c, eyes = HeroLook.EYES.values()[row.size() % 9], hair_colour = HeroLook.card().colours.values()[row.size() % HeroLook.card().colours.size()]}, true)
			row.append([l, a.get("class", "")])
		"armors":
			for armor: String in ["leather", "studded_leather", "chain_shirt", "chain_mail"]:
				for b: Array in [["human", "male"], ["elf", "female"], ["dwarf", "dwarf"]]:
					var l := HeroLook.start(b[0], b[1])
					var sp := HeroGear.resolve_hands("longsword", "shield", "fighter")
					sp.outfit = HeroGear.outfit(armor, "fighter", b[1])
					row.append([l, sp])
		"weapons":
			var pairs := [
				["greataxe", ""], ["greatsword", ""], ["longbow", ""], ["light_crossbow", ""],
				["longsword", ""], ["longsword", "shield"], ["shortsword", ""], ["scimitar", ""],
				["dagger", "dagger"], ["handaxe", "handaxe"], ["mace", "shield"], ["club", ""],
				["flail", "shield"], ["spear", ""], ["javelin", "shield"], ["quarterstaff", ""],
				["sickle", "shield"], ["scimitar", "handaxe"],
			]
			var slice_from := int(a.get("from_idx", "0"))
			var slice_to := mini(pairs.size(), int(a.get("to_idx", str(pairs.size()))))
			for idx in range(slice_from, slice_to):
				var pr: Array = pairs[idx]
				var b: Array = [["human", "male"], ["elf", "female"], ["dwarf", "dwarf"]][idx % 3]
				var l := HeroLook.start(b[0], b[1])
				var sp := HeroGear.resolve_hands(pr[0], pr[1], "fighter")
				sp.outfit = HeroGear.outfit(["leather", "studded_leather", "chain_shirt", "chain_mail"][idx % 4], "fighter", b[1])
				row.append([l, sp])
		"unarmored":
			var cls_list := ["barbarian", "bard", "cleric", "druid", "fighter", "monk", "paladin", "ranger", "rogue", "sorcerer", "warlock", "wizard"]
			for idx in cls_list.size():
				var c: String = cls_list[idx]
				var b: Array = [["human", "male"], ["elf", "female"], ["dwarf", "dwarf"]][idx % 3]
				var l := HeroLook.start(b[0], b[1])
				var sp := HeroGear.resolve_hands("", "", c)
				sp.outfit = HeroGear.outfit("", c, b[1])
				row.append([l, sp])
	if a.get("row") == "map": _as_on_the_map()
	var start := Time.get_ticks_msec()
	for r: Array in row:
		var out_name: String = r[1].outfit if r[1] is Dictionary else HeroModel.outfit_of(r[1])
		var made := HeroShape.finished(r[0], out_name, 8)
		var t := Time.get_ticks_msec()
		people.append(HeroModel.new(r[0], r[1], made))
		print("%s %s: %d ms, put together %d ms" % [r[0].body, out_name if out_name else str(r[1]), Time.get_ticks_msec() - start, Time.get_ticks_msec() - t])
		start = Time.get_ticks_msec()
	if a.has("drawn"): people.append(Kinds.make(a.drawn, "3d"))
	var apart := float(a.get("apart", "1.3"))
	if people.is_empty(): apart = .9
	for i in people.size():
		var p := people[i]
		p.position.x = (i - (people.size() - 1) / 2.0) * apart
		add_child(p)
		p.hold_pose(a.get("pose", "idle"))
		if a.has("moment"): (p as Model).player.seek(float(a.moment), true)
		p.update(0)
		if a.has("without"): for m in (p as Model).meshes: if m.name == a.without: m.hide()
	var cam := Camera3D.new()
	add_child(cam)
	cam.fov = 20
	if a.has("close"):
		cam.position = Vector3(float(a.get("from", "0")), 1.72, people.size() * apart * 1.65)
		cam.look_at(Vector3(float(a.get("from", "0")), 1.62, 0))
	else:
		cam.position = Vector3(float(a.get("from", "0")), 1.9, maxi(people.size(), 9) * apart * 1.72)
		cam.look_at(Vector3(float(a.get("from", "0")), .95, 0))
	if a.has("near"):
		var tall := people[int(a.near)].tall
		cam.position = Vector3(people[int(a.near)].position.x + .35, tall * (.98 if not a.has("whole") else .6), 2.0 if not a.has("whole") else 6.4)
		cam.look_at(Vector3(people[int(a.near)].position.x, tall * (.9 if not a.has("whole") else .5), 0))
	cam.current = true
	for i in 20: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a.get("shot", "user://heroes.png"))
	get_tree().quit()

## The same hero as the server may describe it: well, invisible, lying, dead, enlarged, reduced, turned into a wolf, changed back.
func _as_on_the_map() -> void:
	Roster.learn([{id = "me", kind = "druid", species_id = "elf", class_id = "druid", look = HeroLook.start("elf", "female")}, {id = "old", kind = "fighter", species_id = "orc", class_id = "fighter", look = null}])
	var u := {id = "me", name = "Me", kind = "druid", controller = "player", position = {x = 0.0, y = 0.0}, facing = "S", hp = 9, hp_max = 9, conditions = []}
	var i := 0
	for change: Dictionary in [{}, {conditions = ["invisible"]}, {conditions = ["prone"]}, {hp = 0, conditions = ["unconscious"]}, {conditions = ["enlarged"]}, {conditions = ["reduced"]}, {kind = "wild_shape_wolf"}, {}, {id = "old", kind = "fighter"}]:
		var now := u.merged(change, true)
		var f := Figure.new(now, stage)
		add_child(f)
		f.position.x = (i - 4) * 1.2
		var own: bool = f.actor is HeroModel
		if own != (now.kind == "druid"): print("FAULT %s: %s" % [change, "a figure of its own" if own else "the figure of the portrait"])
		for n in 30: f.update(.05)
		i += 1
	print("on the map: %d looked at" % i)
