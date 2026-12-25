extends Node3D
## The clearing of workshop-3d/battle-map with everything in the same places, to compare the look of both.
##   godot --path game-godot res://scenes/clearing.tscn -- --shot file.png [--light dusk] [--drawn] [--zoom z] [--at x,z] [--thin .3]
const W := 14
const H := 12
const FIGURES := {fighter = [[7, 8]], barbarian = [[5, 7]], cleric = [[9, 8]], elf_rogue = [[4, 9]], ranger = [[10, 10]], mage = [[7, 10]]}
const FOES := {troll = [[3, 3]], orc_warrior = [[6, 4]], goblin_spear = [[8, 4], [10, 6]], goblin_club_shield = [[4, 5]], goblin_shaman = [[7, 2]], wild_shape_wolf = [[9, 3]]}
const THINGS := [["oak_tree", 1, 1, 1], ["pine_tree", 0, 4, 1], ["pine_tree", 4, 0, 1], ["birch_tree", 13, 7, 1], ["huge_boulder", 1, 7, 2], ["cracked_menhir", 11, 2, 1], ["cracked_menhir", 8, 0, 1], ["mossy_cobble", 12, 4, 1], ["mossy_cobble", 3, 7, 1], ["grain_sacks", 12, 9, 1], ["thorny_hedge", 1, 10, 1], ["thorny_hedge", 2, 11, 1], ["round_shrub", 13, 1, 1], ["dead_scrub", 6, 6, 1], ["dead_scrub", 11, 11, 1]]
const LANTERNS := [[11.5, 8.5, 3], [10.5, 3.5, 7]]
var stage := Stage.new()
var actors: Array[Actor] = []
var lamps: Array[Lamp] = []

static func at(x: float, y: float) -> Vector3: return Vector3((x - (W - 1) / 2.0) * Kinds.TILE, 0, (y - (H - 1) / 2.0) * Kinds.TILE)

func put(kind: String, p: Vector3, heading: float, patch: float) -> Actor:
	var a := Kinds.make(kind)
	a.position = p
	a.heading = heading
	add_child(a)
	a.update(0)
	actors.append(a)
	var c := Stage.contact(patch)
	c.position += p
	add_child(c)
	return a

func _ready() -> void:
	seed(7)
	add_child(stage)
	var args := Cli.read()
	if args.has("drawn"): Kinds.figures_drawn = true
	stage.light(args.get("light", "dusk"))
	stage.lay_ground(W, H, Stage.clearing)
	stage.ground_look.set_shader_parameter("grid", .3)
	for k: String in FIGURES: for p: Array in FIGURES[k]: put(k, at(p[0], p[1]), PI * 1.08, .55)
	for k: String in FOES: for p: Array in FOES[k]: put(k, at(p[0], p[1]), 0, .95 if k == "troll" else .5)
	for i in THINGS.size():
		var t: Array = THINGS[i]
		put(t[0], at(t[1] + (t[3] - 1) / 2.0, t[2] + (t[3] - 1) / 2.0), (0 if t[0] == "huge_boulder" else i * 5 % 8) * PI / 4, 1.5 if (t[0] as String).ends_with("tree") else 2.0 if t[3] > 1 else .8)
	for l: Array in LANTERNS:
		var a := put("hanging_lantern", at(l[0], l[1]) + Vector3(0, .02, 0), l[2] * PI / 4, .3)
		var lamp := Lamp.new(stage)
		add_child(lamp)
		lamp.position = a.muzzle("flame")
		lamps.append(lamp)
	stage.yaw_to = deg_to_rad(float(args.get("yaw", "135")))
	stage.zoom_to = float(args.get("zoom", "0"))
	if stage.zoom_to == 0: stage.zoom_to = minf(get_viewport().get_visible_rect().size.x / 22.5, get_viewport().get_visible_rect().size.y / 13.6)
	stage.target_to = Vector3(1, 0, -.1)
	if args.has("at"): stage.target_to = Vector3(float(args.at.split(",")[0]), float(args.at.split(",")[2]) if args.at.count(",") > 1 else 0.0, float(args.at.split(",")[1]))
	stage.look(0)
	if args.has("thin"): for a in actors: if Kinds.is_scenery(a.kind): a.see(float(args.thin))
	if args.has("shot"):
		set_process(false)
		for a in actors: a.update(0)
		for i in 4: await get_tree().process_frame
		await Cli.save(get_viewport(), args.shot)
		get_tree().quit()

func _process(dt: float) -> void:
	stage.look(dt)
	for a in actors: a.update(dt)

func _unhandled_input(e: InputEvent) -> void: stage.steer(e)
