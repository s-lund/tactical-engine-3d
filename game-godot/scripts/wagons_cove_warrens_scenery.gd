extends RefCounted
## Visible server objects on the road, at the picket and in the warrens.
## Only the outside groups and ground finishes use local coordinates in metres.
const MODELS := {
	"wagons-overturned-wagon": "upturned_wagon", "wagons-broken-axle": "splintered_wagon",
	"wagons-east-wagon": "upturned_wagon",
	"cove-long-screen": "driftwood_screen", "cove-water-and-oars": "cask_rack",
	"cove-shore-screen": "driftwood_screen", "cove-pork-barrels": "cask_rack",
	"brood-central-rib": "clay_rib", "brood-east-rib": "clay_rib", "brood-west-rib": "clay_rib",
}
const NOTES := {
	wagons = [
		"Story    ·    Borders 0702",
		"Four Muncaester wagons lie upside down on the muddy bend. Two trolls tear at the wreckage beside a smoking firepit.",
		"Three wagons block the road and one lies on the verge. The broken axles and painted emblems are imagined. The pit can’t burn the trolls.",
		"The three road wrecks block movement and offer half cover. Both trolls fit around either end of the middle wagon."],
	cove = [
		"Story    ·    Vasan 2015",
		"Guards patrol the shingle by a smoking kettle. Driftwood screens shelter water casks, pork barrels and spare ash oars.",
		"The pickets have lashed two screens at right angles. The guards can turn between the screens. Sabotage and bluffing are separate choices before combat.",
		"Screens and stores block movement and offer half cover. The casks and kettle add no loot or actions."],
	brood = [
		"Story    ·    Northeast 2401",
		"The ants built their chamber around a black metal cube three metres across. Its door is shut. One egg in twenty glimmers with blue-white Viz.",
		"Three low clay ridges divide the floor. The cube sits against the far wall. Harvesting eggs and examining the door are separate campaign choices.",
		"The ridges block movement and offer half cover. The queen fits on either side. The eggs light no squares."],
}

const BANKS := {
	wagons = [
		["Fourth wagon", 7.7, ["splintered_wagon",-12.98,5.6,18],
			["bent_scrub",-12.34,7.96,32], ["fern_cobble",-11.78,3.54,44],
			["berry_shrub",-12.72,2.4,-12], ["briar_hedge",-13.16,.52,82]],
		["Smoking firepit", 6., ["ash_pit",11.87,2.31,0],
			["lichen_cobble",11.68,.7,24], ["bent_scrub",12.5,4.21,165],
			["wild_rose",13.93,2.75,27]],
		["North hollow", 13., ["briar_hedge",-.92,-10.25,-8], ["bent_scrub",1.3,-10.42,16],
			["copper_oak",-4.,-11.18,26], ["fern_cobble",-2.54,-9.98,4],
			["berry_shrub",-6.6,-10.62,18], ["twin_birch",-9.82,-10.59,39],
			["briar_hedge",-8.8,-10.05,4], ["briar_hedge",5.04,-10.26,14],
			["copper_oak",8.2,-11.17,-14], ["wild_rose",9.58,-10.36,5],
			["fern_cobble",3.42,-9.99,13]],
		["Roadside brush", 10., ["twin_birch",-12.52,-4.47,-12], ["briar_hedge",-11.88,-2.14,84],
			["fern_cobble",-11.61,-4.88,11], ["bent_scrub",-12.51,-6.69,106],
			["berry_shrub",12.12,-7.42,52], ["twin_birch",13.56,-8.51,23], ["briar_hedge",12.1,7.18,81],
			["fern_cobble",11.71,5.35,32], ["bent_scrub",7.21,10.36,192],
			["berry_shrub",9.56,10.51,0], ["briar_hedge",-7.07,10.18,13],
			["lichen_cobble",-4.89,10.03,-17], ["bent_scrub",-8.97,10.1,-13]],
	],
	cove = [
		["Picket kettle", 6.4, ["shore_kettle",5.73,-10.49,-19], ["lichen_cobble",4.22,-9.94,-4],
			["bent_scrub",7.34,-10.36,153], ["drowned_scrub",8.93,-10.61,18]],
		["Shingle ridge", 12., ["split_boulder",-12.66,-3.39,38,-.19],
			["basalt_boulder",-13.15,-6.51,-2,-.12], ["lichen_cobble",-11.78,-1.27,34],
			["burnt_scrub",-11.74,-5.24,57], ["bent_scrub",-11.84,.06,88],
			["split_boulder",-12.67,3.36,-11,-.54], ["drowned_scrub",-12.08,5.29,67],
			["lichen_cobble",-11.73,2.12,45], ["bent_scrub",-12.74,7.43,127],
			["basalt_boulder",-9.7,-11.26,28,-.38], ["split_boulder",-7.29,-10.99,-23,-.33],
			["bent_scrub",-4.82,-10.03,-7], ["lichen_cobble",-3.,-10.14,28]],
		["Waterline", 10., ["drowned_scrub",12.,-.26,-79], ["lichen_cobble",11.46,1.31,10],
			["lichen_cobble",11.67,-1.74,46], ["split_boulder",12.71,6.12,16,-.81],
			["drowned_scrub",12.19,-7.09,12], ["burnt_scrub",11.52,4.41,26],
			["split_boulder",8.56,11.02,23,-.59], ["bent_scrub",6.57,10.24,192],
			["lichen_cobble",4.48,10.,22], ["drowned_scrub",-7.75,10.64,39]],
	],
	brood = [
		["Sealed cube", 8.7, ["sealed_cube",0.,-11.18,0]],
		["Viz eggs", 6., ["brood_clutch",-2.21,-11.1,90], ["brood_clutch",2.21,-11.1,-90],
			["brood_clutch",0.,-13.4,180]],
		["River terrace", 12., ["clay_rib",-5.3,-10.16,7], ["clay_rib",-3.51,-10.72,94],
			["basalt_boulder",-5.16,-11.96,29], ["split_boulder",-7.86,-11.27,9],
			["clay_rib",-8.13,-9.93,-8], ["clay_rib",-10.47,-10.5,-25],
			["clay_rib",4.4,-10.29,-13], ["basalt_boulder",5.76,-11.73,18],
			["clay_rib",7.07,-10.14,174], ["split_boulder",8.67,-11.22,9],
			["clay_rib",9.92,-10.03,13], ["basalt_boulder",3.42,-13.47,-5],
			["split_boulder",-3.61,-13.63,38], ["basalt_boulder",-9.77,-12.57,-13]],
		["Gallery walls", 10., ["clay_rib",-11.68,-3.83,91],
			["clay_rib",-11.64,-6.73,79], ["basalt_boulder",-13.03,-8.6,12],
			["split_boulder",-13.1,-4.49,34], ["clay_rib",-11.6,-1.09,77],
			["clay_rib",-11.86,1.78,-82], ["clay_rib",-11.62,4.58,99],
			["split_boulder",-12.59,7.03,9,-.35], ["clay_rib",-11.84,8.48,75],
			["clay_rib",11.78,-8.34,-73], ["basalt_boulder",13.,-5.73,12],
			["clay_rib",11.6,-5.68,86], ["clay_rib",11.77,-2.93,72],
			["split_boulder",12.93,-.95,9], ["clay_rib",11.63,-.23,-84],
			["clay_rib",11.91,2.57,116], ["clay_rib",11.65,5.27,-88],
			["clay_rib",11.66,8.19,77], ["clay_rib",9.3,10.32,-14],
			["clay_rib",-9.43,10.35,23], ["clay_rib",-6.81,10.08,3],
			["basalt_boulder",-13.42,.51,-35], ["split_boulder",-13.46,3.54,8],
			["basalt_boulder",13.18,2.96,26], ["split_boulder",13.22,7.17,37]],
	],
}

static func raise_wall(wall: Actor, at: Vector3) -> void:
	# Taller fluting towards the back. Only perimeter pieces get this treatment.
	wall.scale.y = 1. + .8*smoothstep(-6.,10.,-at.z) + .21*sin(at.x+at.z)

static func ground(land: Land, site: String) -> void:
	var extra := land.bank_margin
	var stage := land.stage
	var size: Vector2 = stage.ground_look.get_shader_parameter("size")
	var mask := Image.create(int(size.x*4),int(size.y*4),false,Image.FORMAT_RGBA8)
	var more := Image.create(mask.get_width(),mask.get_height(),false,Image.FORMAT_R8)
	var wet := Image.create(mask.get_width(),mask.get_height(),false,Image.FORMAT_RGBA8)
	for j in mask.get_height():
		var z := (j+.5)/4.-size.y*.5
		for i in mask.get_width():
			var x := (i+.5)/4.-size.x*.5
			var n := Land.fbm(x*.28,z*.28,706)
			var earth := .86
			var surface := Color(.36,0,0,0)
			if site == "wagons":
				var lane := absf(z+.32*x-1.09*cos(.39*x)+.38*n)
				var road := 1.-smoothstep(2.1,4.3,lane+1.36*n)
				var rut := 1.-smoothstep(.1,.44,absf(lane-1.07))
				earth = road*.43
				surface = Color(road*.82,0,(1.-road)*(.54+n*.54),road*(.22+.33*n)+rut*.67)
			elif site == "cove":
				var shore := 13.35+extra.x-x-minf(1.94,.027*z*z)+.27*sin(z*1.63)+.25*n
				var sea := 1.-smoothstep(-.21,.21,shore)
				earth = .68+.29*n
				surface = Color(.39+.32*n,0,0,1.-smoothstep(.27,3.25,shore))
				wet.set_pixel(i,j,Color(sea,sea,sea,sea*.12))
			else:
				var lane := absf(absf(x+.61*sin(z*.94))-3.2)
				earth = .54+.41*smoothstep(.43,2.36,lane+n)
				surface = Color(.67+n*.27,0,0,0)
			mask.set_pixel(i,j,surface)
			more.set_pixel(i,j,Color(earth,0,0))
	stage.ground_from(size,Vector2(land.w,land.h)*Kinds.TILE*.5,mask,more)
	stage.ground.layers = 3
	var paint := func(x: float,z: float) -> Array:
		var c := mask.get_pixel(int((x+size.x*.5)*4.),int((z+size.y*.5)*4.))
		return [c.r,c.g,c.b,c.a]
	if site == "wagons": stage.ground.add_child(stage._tufts(4300,land.w,land.h,paint,702))
	stage.ground.add_child(land._pebbles(paint))
	if site == "cove":
		_shingle(stage.ground,extra)
		var water := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = size+Vector2(24,24)
		var look := ShaderMaterial.new()
		look.shader = preload("res://shaders/water.gdshader")
		look.render_priority = -8
		look.set_shader_parameter("half_map",(size-Vector2(3,3))*.5)
		look.set_shader_parameter("where",ImageTexture.create_from_image(wet))
		water.mesh = plane
		water.material_override = look
		water.position.y = Land.DEPTHS.ankle
		water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		stage.ground.add_child(water)
	if site != "brood": _smoke(stage.ground, Vector3(11.87+extra.x,.31,2.31) if site == "wagons" else Vector3(5.73,.85,-10.49-extra.y))

static func _shingle(ground: Node3D,extra: Vector2) -> void:
	# A broken high-water line beyond the board and a second seam along
	# the landward ridge. The ground inside the arena stays unobstructed.
	var stone := SphereMesh.new()
	stone.radial_segments = 6
	stone.rings = 3
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = true
	mat.albedo_color = Color("#797674")
	mat.roughness = .86
	stone.material = mat
	var beach := MultiMesh.new()
	beach.transform_format = MultiMesh.TRANSFORM_3D
	beach.use_colors = true
	beach.mesh = stone
	beach.instance_count = 3100
	var rng := RandomNumberGenerator.new()
	rng.seed = 2015
	var palette := [Color("#8f877c"), Color("#5d5956"), Color("#978779"), Color("#bcaf9c"), Color("#58575a")]
	for i in beach.instance_count:
		var z := rng.randf_range(-11.5-extra.y,11.5+extra.y)
		var x := 12.63-minf(1.48,.027*z*z)+.27*sin(z*1.63)+rng.randfn(0,.48)
		if i%4 == 0: x = -11.77+.42*sin(z*1.4)+rng.randfn(0,.55)
		x = signf(x)*(maxf(10.73,absf(x))+extra.x)
		var patch := .66+.19*sin(z*1.73)+.15*sin(z*3.1)
		var w := (.053+.31*pow(rng.randf(),2.))*patch
		var axes := Basis(Vector3.UP,rng.randf()*TAU).scaled_local(Vector3(w,w*.18,w*.69))
		beach.set_instance_transform(i,Transform3D(axes,Vector3(x,.012,z)))
		beach.set_instance_color(i,palette[rng.randi_range(0,4)])
	var mesh := MultiMeshInstance3D.new()
	mesh.multimesh = beach
	ground.add_child(mesh)

static func _smoke(ground: Node3D, at: Vector3) -> void:
	# A thin wisp at the verge. No flame, light or effect on the combat grid.
	var plume := CPUParticles3D.new()
	var puff := SphereMesh.new()
	puff.radius = .31
	puff.height = .62
	puff.radial_segments = 10
	puff.rings = 5
	var ash := ShaderMaterial.new()
	ash.shader = Shader.new()
	ash.shader.code = """
shader_type spatial;
render_mode unshaded, depth_draw_never;
void fragment() {
	float falloff = max(dot(NORMAL, VIEW), 0.0);
	ALBEDO = COLOR.rgb;
	ALPHA = COLOR.a * pow(falloff, 3.5);
}
"""
	puff.material = ash
	plume.mesh = puff
	plume.position = at
	plume.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	plume.amount = 54
	plume.lifetime = 3.8
	plume.preprocess = 3.8
	plume.direction = Vector3.UP
	plume.spread = 12.
	plume.initial_velocity_min = .58
	plume.initial_velocity_max = .83
	plume.gravity = Vector3(.21,.02,-.04)
	plume.scale_amount_min = .58
	plume.scale_amount_max = 1.48
	plume.color_ramp = Gradient.new()
	plume.color_ramp.colors = PackedColorArray([Color(.72,.67,.59,.13),Color(.81,.8,.76,0.)])
	ground.add_child(plume)
