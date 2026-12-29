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
	var row := []      # [look, class_or_spec, species, size]
	match a.get("row", "classes"):
		"classes":
			var starts := []
			for s: String in HeroLook.SPECIES: for b: String in HeroLook.bodies(s): starts.append([s, b])
			for c: String in HeroLook.card().classes:
				var s: Array = starts[row.size() % starts.size()]
				var l := HeroLook.start(s[0], s[1])
				if row.size() >= starts.size(): for part: String in ["body", "face", "hair", "beard", "colours"]: l = HeroLook.chance(l, part, s[0])
				row.append([l, c, s[0], "medium"])
		"bodies": for b: String in HeroLook.bodies(species): for h: float in [-1.0, 0.0, 1.0]: for w: float in [-1.0, 0.0, 1.0]:
			var l := HeroLook.start(species, b)
			l.merge({height = h, build = w}, true)
			row.append([l, a.get("class", ""), species, a.get("size", "medium")])
		"faces": for b: String in HeroLook.bodies(species): for i in 5:
			var l := HeroLook.start(species, b)
			if i: for part: String in ["face", "hair", "beard", "colours"]: l = HeroLook.chance(l, part, species)
			row.append([l, a.get("class", ""), species, a.get("size", "medium")])
		"colours":
			var sp_skins := HeroLook.skins_for(species)
			var sp_eyes := HeroLook.eyes_for(species, species == "tiefling")
			for c: String in sp_skins.values():
				var l := HeroLook.start(species)
				l.merge({skin = c, eyes = sp_eyes.values()[row.size() % sp_eyes.size()], hair_colour = HeroLook.card().colours.values()[row.size() % HeroLook.card().colours.size()]}, true)
				row.append([l, a.get("class", ""), species, a.get("size", "medium")])
		"ancestries":
			for anc: String in ["stone", "frost", "fire", "storm", "cloud", "hill"]:
				var b := "male" if row.size() % 2 == 0 else "female"
				var l := HeroLook.start("goliath", b, anc)
				row.append([l, a.get("class", "barbarian"), "goliath", "medium"])
		"lineup":
			row.append([HeroLook.start("dwarf", "dwarf"), "fighter", "dwarf", "medium"])
			row.append([HeroLook.start("human", "male"), "fighter", "human", "medium"])
			row.append([HeroLook.start("goliath", "female", "frost"), "barbarian", "goliath", "medium"])
			row.append([HeroLook.start("goliath", "male", "stone"), "barbarian", "goliath", "medium"])
		"goliath_outfits":
			for cls_name: String in ["barbarian", "fighter", "paladin", "cleric", "wizard"]:
				var anc: String = ["stone", "fire", "frost", "storm", "cloud"][row.size() % 5]
				var b := "male" if row.size() % 2 == 0 else "female"
				row.append([HeroLook.start("goliath", b, anc), cls_name, "goliath", "medium"])
		"orc_sliders":
			var cases := [
				{tusks = "small", sliders = {underbite = 0.3, nose_flat = 0.2}},
				{tusks = "prominent", sliders = {underbite = 1.0, jaw = 1.0, brow_ridge = 0.8, nose_flat = 0.8}},
				{tusks = "curved", sliders = {underbite = 1.0, mouth_wide = 1.0, chin_out = 1.0, nose_flat = 1.0}},
				{tusks = "notched", sliders = {underbite = 0.8, jaw = 0.8, chin_out = 0.6}, markings = "scar_brow", marking_colour = "#9a8678"},
				{body = "female", face = "female", tusks = "prominent", sliders = {underbite = 0.7, nose_flat = 0.5, ear_point = 0.6}, markings = "scar_cheek", marking_colour = "#9a8678"},
			]
			for cs: Dictionary in cases:
				var b: String = cs.get("body", "male")
				var l := HeroLook.start("orc", b)
				l.merge(cs, true)
				row.append([l, "barbarian", "orc", "medium"])
		"orc_beards":
			for bd: String in ["stubble", "goatee", "forked", "three_braids", "full"]:
				var l := HeroLook.start("orc", "male")
				l.beard = bd
				l.tusks = ["prominent", "curved", "notched", "prominent", "curved"][row.size() % 5]
				row.append([l, "barbarian", "orc", "medium"])
		"orc_skins":
			for sk: String in ["#5c6e4e", "#5a6e5c", "#787a74", "#6b5b4a"]:
				var b := "male" if row.size() % 2 == 0 else "female"
				var l := HeroLook.start("orc", b)
				l.skin = sk
				l.markings = ["scar_cheek", "scar_brow", "scar_crossed", "scar_cheek"][row.size() % 4]
				l.marking_colour = "#9a8678"
				row.append([l, "barbarian", "orc", "medium"])
		"orc_poses":
			for pair: Array in [["fighter", "attack"], ["barbarian", "defend"], ["warlock", "hit"], ["fighter", "down"]]:
				var b := "male" if row.size() % 2 == 0 else "female"
				var l := HeroLook.start("orc", b)
				row.append([l, pair[0], "orc", "medium", pair[1]])
		"tiefling_horns":
			var combos := [
				["swept_back", "parted", "female", "infernal", "#2c2a2e"],
				["ram_curled", "split_fringe", "male", "chthonic", "#b8aa94"],
				["gazelle_ridged", "windblown", "female", "infernal", "#632626"],
				["short_crown", "braided_crown", "female", "abyssal", "#4a4644"],
				["wide_bull", "long", "male", "abyssal", "#5c483c"],
				["broken", "short", "male", "chthonic", "#7a5a42"],
			]
			for cb: Array in combos:
				var l := HeroLook.start("tiefling", cb[2], cb[3])
				l.horns = cb[0]
				l.hair = cb[1]
				l.horn_colour = cb[4]
				row.append([l, "bard", "tiefling", "medium"])
		"tiefling_legacies":
			for pair: Array in [["infernal", "female"], ["abyssal", "male"], ["chthonic", "female"], ["infernal", "male"]]:
				var l := HeroLook.start("tiefling", pair[1], pair[0])
				if pair[0] == "infernal" and pair[1] == "male":
					l.erase("eye_style")
					l.eyes = "#a56a22"
				row.append([l, "warlock", "tiefling", "medium"])
		"tiefling_sizes":
			row.append([HeroLook.start("tiefling", "female", "infernal"), "bard", "tiefling", "small"])
			row.append([HeroLook.start("tiefling", "male", "abyssal"), "warlock", "tiefling", "small"])
			row.append([HeroLook.start("dwarf", "dwarf"), "fighter", "dwarf", "medium"])
			row.append([HeroLook.start("tiefling", "female", "chthonic"), "bard", "tiefling", "medium"])
			row.append([HeroLook.start("human", "male"), "fighter", "human", "medium"])
		"armors":
			for armor: String in ["leather", "studded_leather", "chain_shirt", "chain_mail"]:
				for b: Array in [["human", "male"], ["elf", "female"], ["dwarf", "dwarf"]]:
					var l := HeroLook.start(b[0], b[1])
					var sp := HeroGear.resolve_hands("longsword", "shield", "fighter")
					sp.outfit = HeroGear.outfit(armor, "fighter", b[1])
					row.append([l, sp, b[0], "medium"])
		"goliath_armors":
			# All 4 game armors on male (normal & max bulk +1/+1) and female Goliath, plus high-collar/hood-down/back-prop class outfits.
			for cfg: Array in [
				["male", "stone", "leather", "longsword", "shield", 0.0, 0.0],
				["male", "fire", "studded_leather", "greataxe", "", 1.0, 1.0],
				["male", "frost", "chain_shirt", "flail", "shield", 0.5, 1.0],
				["male", "storm", "chain_mail", "greatsword", "", 1.0, 1.0],
				["female", "cloud", "leather", "longbow", "", 0.0, 0.0],
				["female", "hill", "studded_leather", "handaxe", "handaxe", 0.5, 0.8],
				["female", "stone", "chain_shirt", "spear", "shield", 0.0, 0.5],
				["female", "frost", "chain_mail", "longsword", "shield", 1.0, 1.0],
			]:
				var l := HeroLook.start("goliath", cfg[0], cfg[1])
				l.height = cfg[5]
				l.build = cfg[6]
				var sp := HeroGear.resolve_hands(cfg[3], cfg[4], "fighter")
				sp.outfit = HeroGear.outfit(cfg[2], "fighter", cfg[0])
				row.append([l, sp, "goliath", "medium"])
		"goliath_collars":
			for cfg: Array in [
				["male", "stone", "sorcerer", "quarterstaff", "", 1.0, 1.0],
				["female", "frost", "druid", "quarterstaff", "", 0.5, 0.8],
				["male", "fire", "bard", "longsword", "", 1.0, 1.0],
				["male", "storm", "barbarian", "greataxe", "", 1.0, 1.0],
				["female", "cloud", "wizard", "quarterstaff", "", 0.0, 0.5],
				["male", "hill", "warlock", "light_crossbow", "", 1.0, 1.0],
				["male", "stone", "monk", "quarterstaff", "", 1.0, 1.0],
			]:
				var l := HeroLook.start("goliath", cfg[0], cfg[1])
				l.height = cfg[5]
				l.build = cfg[6]
				var sp := HeroGear.resolve_hands(cfg[3], cfg[4], cfg[2])
				sp.outfit = HeroGear.outfit("", cfg[2], cfg[0])
				row.append([l, sp, "goliath", "medium"])
		"tiefling_armors":
			# Medium & Small Tiefling across all 4 armors + high-collar sorcerer, lute-back bard, hood-down druid, fur-mantle barbarian with widest/swept/curled/tall horns.
			for cfg: Array in [
				["female", "infernal", "medium", "swept_back", "leather", "", "longbow", ""],
				["male", "abyssal", "medium", "wide_bull", "studded_leather", "", "greatsword", ""],
				["female", "chthonic", "medium", "ram_curled", "chain_shirt", "", "flail", "shield"],
				["male", "infernal", "medium", "gazelle_ridged", "chain_mail", "", "longsword", "shield"],
				["male", "abyssal", "medium", "ram_curled", "", "sorcerer", "quarterstaff", ""],
				["female", "infernal", "medium", "swept_back", "", "bard", "dagger", "dagger"],
				["female", "chthonic", "medium", "wide_bull", "", "druid", "quarterstaff", ""],
				["male", "infernal", "medium", "ram_curled", "", "barbarian", "greataxe", ""],
			]:
				var l := HeroLook.start("tiefling", cfg[0], cfg[1])
				l.horns = cfg[3]
				var sp := HeroGear.resolve_hands(cfg[6], cfg[7], cfg[5] if cfg[5] != "" else "fighter")
				sp.outfit = HeroGear.outfit(cfg[4], cfg[5] if cfg[5] != "" else "fighter", cfg[0])
				row.append([l, sp, "tiefling", cfg[2]])
		"tiefling_small_armors":
			for cfg: Array in [
				["female", "infernal", "swept_back", "leather", "", "longbow", ""],
				["male", "abyssal", "wide_bull", "studded_leather", "", "greatsword", ""],
				["female", "chthonic", "ram_curled", "chain_shirt", "", "mace", "shield"],
				["male", "infernal", "gazelle_ridged", "chain_mail", "", "longsword", "shield"],
				["male", "abyssal", "ram_curled", "", "sorcerer", "quarterstaff", ""],
				["female", "infernal", "swept_back", "", "bard", "dagger", "dagger"],
				["female", "chthonic", "wide_bull", "", "druid", "quarterstaff", ""],
			]:
				var l := HeroLook.start("tiefling", cfg[0], cfg[1])
				l.horns = cfg[2]
				var sp := HeroGear.resolve_hands(cfg[5], cfg[6], cfg[4] if cfg[4] != "" else "fighter")
				sp.outfit = HeroGear.outfit(cfg[3], cfg[4] if cfg[4] != "" else "fighter", cfg[0])
				row.append([l, sp, "tiefling", "small"])
		"orc_armors":
			for cfg: Array in [
				["male", "prominent", "full", "leather", "", "handaxe", "handaxe"],
				["male", "curved", "forked", "studded_leather", "", "greataxe", ""],
				["male", "notched", "three_braids", "chain_shirt", "", "flail", "shield"],
				["male", "prominent", "stubble", "chain_mail", "", "greatsword", ""],
				["female", "curved", null, "chain_mail", "", "longsword", "shield"],
				["male", "curved", "full", "", "sorcerer", "quarterstaff", ""],
				["female", "prominent", null, "", "druid", "longbow", ""],
			]:
				var l := HeroLook.start("orc", cfg[0])
				l.tusks = cfg[1]
				if cfg[2] != null: l.beard = cfg[2]
				l.height = 0.8
				l.build = 0.8
				var sp := HeroGear.resolve_hands(cfg[5], cfg[6], cfg[4] if cfg[4] != "" else "fighter")
				sp.outfit = HeroGear.outfit(cfg[3], cfg[4] if cfg[4] != "" else "fighter", cfg[0])
				row.append([l, sp, "orc", "medium"])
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
				row.append([l, sp, b[0], "medium"])
		"unarmored":
			var cls_list := ["barbarian", "bard", "cleric", "druid", "fighter", "monk", "paladin", "ranger", "rogue", "sorcerer", "warlock", "wizard"]
			for idx in cls_list.size():
				var c: String = cls_list[idx]
				var b: Array = [["human", "male"], ["elf", "female"], ["dwarf", "dwarf"]][idx % 3]
				var l := HeroLook.start(b[0], b[1])
				var sp := HeroGear.resolve_hands("", "", c)
				sp.outfit = HeroGear.outfit("", c, b[1])
				row.append([l, sp, b[0], "medium"])
	if a.get("row") == "map": _as_on_the_map()
	var start := Time.get_ticks_msec()
	for r: Array in row:
		var out_name: String = r[1].outfit if r[1] is Dictionary else HeroModel.outfit_of(r[1])
		var sp_id: String = r[2] if r.size() > 2 else "human"
		var sz_id: String = r[3] if r.size() > 3 else "medium"
		var made := HeroShape.finished(r[0], out_name, 8, sp_id, sz_id)
		var t := Time.get_ticks_msec()
		people.append(HeroModel.new(r[0], r[1], made, "", sp_id, sz_id))
		print("%s/%s %s: %d ms, put together %d ms" % [sp_id, r[0].body, out_name if out_name else str(r[1]), Time.get_ticks_msec() - start, Time.get_ticks_msec() - t])
		start = Time.get_ticks_msec()
	if a.has("drawn"): people.append(Kinds.make(a.drawn, "3d"))
	var apart := float(a.get("apart", "1.3"))
	var span := people.size()
	if people.is_empty():
		apart = 1.15
		span = get_children().filter(func(n: Node) -> bool: return n is Figure).size()
	var yaw_rad := deg_to_rad(float(a.get("yaw", "0")))
	for i in people.size():
		var p := people[i]
		p.position.x = (i - (people.size() - 1) / 2.0) * apart
		p.heading = yaw_rad
		add_child(p)
		p.hold_pose(row[i][4] if i < row.size() and row[i].size() > 4 else a.get("pose", "idle"))
		if a.has("moment"): (p as Model).player.seek(float(a.moment), true)
		p.update(0)
		if a.has("without"): for m in (p as Model).meshes: if m.name == a.without: m.hide()
	var cam := Camera3D.new()
	add_child(cam)
	cam.fov = 20
	if a.has("close"):
		var max_tall := 1.72
		for p in people: max_tall = maxf(max_tall, p.tall)
		cam.position = Vector3(float(a.get("from", "0")), max_tall * 0.94, people.size() * apart * 1.65)
		cam.look_at(Vector3(float(a.get("from", "0")), max_tall * 0.88, 0))
	else:
		cam.position = Vector3(float(a.get("from", "0")), 1.9, maxi(span, 9) * apart * 1.72)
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

## The same hero as the server may describe it: well, invisible, lying, dead, enlarged, reduced, turned into a wolf, changed back, plus Goliath/Orc/Tiefling & null-look fallback.
func _as_on_the_map() -> void:
	Roster.learn([
		{id = "me", kind = "druid", species_id = "elf", class_id = "druid", look = HeroLook.start("elf", "female")},
		{id = "gol", kind = "barbarian", species_id = "goliath", class_id = "barbarian", size = "medium", look = HeroLook.start("goliath", "male", "stone")},
		{id = "orc1", kind = "fighter", species_id = "orc", class_id = "fighter", size = "medium", look = HeroLook.start("orc", "male")},
		{id = "tief", kind = "bard", species_id = "tiefling", class_id = "bard", size = "small", look = HeroLook.start("tiefling", "female", "infernal")},
		{id = "old", kind = "fighter", species_id = "orc", class_id = "fighter", look = null},
	])
	var u := {id = "me", name = "Me", kind = "druid", controller = "player", position = {x = 0.0, y = 0.0}, facing = "S", hp = 9, hp_max = 9, conditions = []}
	var cases := [
		{}, {conditions = ["invisible"]}, {conditions = ["prone"]}, {hp = 0, conditions = ["unconscious"]},
		{conditions = ["enlarged"]}, {conditions = ["reduced"]}, {kind = "wild_shape_wolf"},
		{id = "gol", kind = "barbarian"}, {id = "gol", kind = "barbarian", conditions = ["enlarged"]}, {id = "gol", kind = "barbarian", conditions = ["invisible"]},
		{id = "orc1", kind = "fighter"}, {id = "tief", kind = "bard"}, {id = "old", kind = "fighter"},
	]
	var i := 0
	for change: Dictionary in cases:
		var now := u.merged(change, true)
		var f := Figure.new(now, stage)
		add_child(f)
		f.position.x = (i - (cases.size() - 1) / 2.0) * 1.15
		var own: bool = f.actor is HeroModel
		var expect_own: bool = now.id != "old" and now.kind != "wild_shape_wolf"
		if own != expect_own: print("FAULT %s: %s" % [change, "a figure of its own" if own else "the figure of the portrait"])
		for n in 30: f.update(.05)
		i += 1
	print("on the map: %d looked at" % i)
