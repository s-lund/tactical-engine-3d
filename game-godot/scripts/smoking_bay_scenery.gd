extends RefCounted
## The campaign owns obstacle positions, facing and occupied cells. The banks
## and small fragments of debris are dressing outside the standing positions.
const MODELS := {
	"fleet-frames": "galley_frames", "fleet-port": "sealed_cargo", "fleet-hold": "sealed_cargo",
	"garden-west": "coral_bommie", "garden-east": "coral_bommie",
	"trench-ribs": "glass_ribs", "trench-spine": "crystal_spine", "trench-drift": "crystal_spine",
}
const NOTES := {
	fleet = ["1112   ·   Sunken Imperial Fleet",
		"The serpent coils through a galley’s ribs. Sealed crates, ingots and coins have spilled from the hold.",
		"The broken flank follows the bow’s axis. Cargo marks the breach and leaves a wide passage to the east."],
	garden = ["2416   ·   Azure King’s grotto",
		"The king’s court lies among terraced grottos and coral gardens tended by merfolk.",
		"Two reef heads frame the trial. Their staggered edges leave a three-square central lane. The garden continues up the ledges."],
	trench = ["2714   ·   Crystalline trench",
		"Crystal ribs and vertebrae are drawing together in the mud. Iridescent bubbles rise above them.",
		"The bones trace one spine with a narrow gap to swim through. I placed vents in the rock to show where the bubbles rise."],
}
const BANKS := {
	fleet = [
		["Flagship bow", 12., ["galley_bow",-14.04,.76,180], ["sea_plumes",-11.29,1.99,36],
			["cup_coral",-11.41,-.49,5], ["sealed_cargo",-11.45,2.77,-21]],
		["Wreck line", 14., ["galley_bow",3.8,-12.1,172], ["galley_frames",-2.47,-11.38,173],
			["sea_plumes",1.33,-10.03,-48], ["fan_coral",6.72,-9.86,21],
			["galley_frames",11.99,-5.18,68], ["cup_coral",11.27,-7.76,0]],
		["Rubble bed", 8., ["split_boulder",11.74,4.35,-39], ["staghorn_coral",11.11,2.84,-18],
			["sea_plumes",11.56,6.17,83], ["cup_coral",10.93,6.97,21],
			["sea_plumes",-7.51,9.79,73], ["cup_coral",-8.63,9.69,49]],
	],
	garden = [
		["Upper terraces", 16., ["grotto_ledge",-2.5,-11.43,-7], ["grotto_ledge",2.26,-11.58,209,-.58],
			["coral_bommie",6.31,-10.52,-13], ["fan_coral",.33,-9.67,-12],
			["sea_plumes",-3.8,-9.55,9], ["brain_coral",4.58,-9.71,29], ["cup_coral",3.26,-9.44,-24]],
		["Sea fans", 13., ["sea_plumes",-11.22,-3.45,82], ["grotto_ledge",-12.95,-5.10,247,-.97],
			["grotto_ledge",-12.84,.36,93], ["fan_coral",-11.49,-1.69,63],
			["staghorn_coral",-11.1,1.15,32], ["cup_coral",-11.23,2.38,-17], ["fan_coral",-11.47,3.8,98]],
		["Lower garden", 13., ["scroll_coral",11.5,2.35,-94], ["grotto_ledge",13.09,.24,-78,-.31],
			["sea_plumes",11.36,-1.35,-109], ["coral_bommie",11.93,4.33,136],
			["brain_coral",11.52,6.31,5], ["fan_coral",10.06,9.95,142],
			["staghorn_coral",8.65,9.62,19], ["cup_coral",7.56,9.83,-11],
			["staghorn_coral",-6.91,9.84,-52], ["fan_coral",-8.09,9.84,136]],
	],
	trench = [
		["Bubbling fissure", 10., ["vent_field",-11.82,1.21,86], ["vent_field",-11.69,-2.,73],
			["basalt_boulder",-13.16,-5.07,-38], ["basalt_boulder",-12.94,4.2,38]],
		["Trench wall", 17., ["basalt_boulder",-.13,-10.98,5], ["basalt_boulder",-2.58,-10.45,-17,-.76],
			["split_boulder",-4.63,-10.95,32], ["basalt_boulder",2.42,-11.2,75,-.53],
			["vent_field",4.9,-9.95,11], ["basalt_boulder",7.67,-10.73,-5]],
		["Eastern vent", 10., ["vent_field",11.81,-3.38,-68], ["basalt_boulder",12.3,-.87,-21],
			["split_boulder",11.96,1.23,51], ["vent_field",11.44,3.62,-95],
			["split_boulder",-.27,10.64,24], ["basalt_boulder",2.03,10.56,13]],
	],
}

static func fit(battle: Battle, unit: Dictionary) -> Dictionary:
	var key: String = MODELS[unit.id]
	var cell := Vector2i(unit.position.x, unit.position.y)
	var at := battle.spot(unit,cell.x,cell.y,battle.feet(unit))
	var yaw := Figure.angle(unit.facing)
	var row := {hint = {feature_id = unit.id, anchor = "unit"}, title = unit.name,
		tile = cell, centre = battle.land.on(cell.x,cell.y), target = at, origin = at,
		model = key, height = 0., yaw = yaw, span = maxf(5.,unit.footprint_w*2.7),
		parts = [], cells = Battle.tiles_of(unit), reason = ""}
	var card: Dictionary = Kinds.models.get(key,{})
	if not card.has("fit") or not ResourceLoader.exists("res://models/%s/%s.glb" % [key,key]):
		row.reason = "Missing " + key
		return row
	row.height = card.height_m
	row.parts.append({key = key, id = unit.id, origin = at, yaw = yaw, ground = card.fit.ground})
	return row

static func arrange(land: Land, site: String) -> Array[Dictionary]:
	var groups := Land.REGIONS.clusters(land,site,BANKS[site])
	for row in groups:
		# Frame the central stretch of each terrace rather than its first fan.
		if site == "garden" and row.parts.size() >= 3:
			row.target = (row.parts[0].origin + row.parts[2].origin)*.5
			if row.model == "scroll_coral": row.target = row.parts[0].origin
	return groups

static func light(stage: Stage, site: String) -> void:
	if stage.time != "sea": return
	stage.sun.light_energy = (4.25 if site == "trench" else 5.2)/PI
	stage.sun.light_color = Color("#99d3ed" if site == "trench" else "#b1e4dc")
	RenderingServer.global_shader_parameter_set("own_light", Vector3(.26,.39,.425))
	RenderingServer.global_shader_parameter_set("sky_light", Vector3(.24,.42,.49))
	RenderingServer.global_shader_parameter_set("ground_light", Vector3(.065,.14,.16))

static func seabed(land: Land, site: String) -> void:
	light(land.stage,site)
	# Keep the distant seabed beyond the corners even on a wide orbit.
	var plane := land.stage.ground.mesh as PlaneMesh
	plane.size *= 3.
	var mat := land.stage.ground_look
	var size: Vector2 = mat.get_shader_parameter("size")
	var layers: Texture2DArray = mat.get_shader_parameter("albedo_layers")
	mat.shader = preload("res://shaders/reef_floor.gdshader")
	mat.set_shader_parameter("albedo_layers", layers)
	mat.set_shader_parameter("size",size)
	mat.set_shader_parameter("half_map",Vector2(land.w,land.h)*Kinds.TILE*.5)
	mat.set_shader_parameter("bank",true)
	mat.set_shader_parameter("depth_fade",{"fleet":.60,"garden":.49,"trench":.12}[site])
	var mask := Image.create(int(size.x*2),int(size.y*2),false,Image.FORMAT_RGBA8)
	var more := Image.create(mask.get_width(),mask.get_height(),false,Image.FORMAT_R8)
	for j in mask.get_height():
		var z := (j+.5)/2.-size.y*.5
		for i in mask.get_width():
			var x := (i+.5)/2.-size.x*.5
			var n := Land.fbm(x*.28,z*.27,734)
			var sand := .63+.25*n
			var moss := .15
			var silt := .25
			match site:
				"fleet":
					sand -= .35*(1.-smoothstep(.2,2.,absf(z-.8+.42*sin(x))))*(1.-smoothstep(-2.,4.,x))
					moss = smoothstep(.44,.9,n)*.72
				"garden":
					var path := 1.-smoothstep(.82,3.6,absf(x-.78*sin(z*.56)))
					moss = (.35+.47*n)*(1.-path)
					sand = .43+.55*path
				"trench":
					var seam := absf(z+.23*x-.26+1.23*(n-.45))
					silt = .48+.38*(1.-smoothstep(.08,1.36,seam))
					sand = .1+.26*n
					moss = .06
			mask.set_pixel(i,j,Color(1.-sand*.63,0,moss,silt))
			more.set_pixel(i,j,Color(sand,0,0))
	mat.set_shader_parameter("mask", ImageTexture.create_from_image(mask))
	mat.set_shader_parameter("more", ImageTexture.create_from_image(more))
	land.stage.ground.add_child(land._pebbles(func(_x: float,_z: float) -> Array: return [.15,0.,0.,.16]))
	if site == "fleet": _splinters(land.stage.ground)

static func _splinters(ground: Node3D) -> void:
	# Flush, partly buried splinters carry the line of the keel across the gap.
	var rng := RandomNumberGenerator.new()
	rng.seed = 1112
	var dark := StandardMaterial3D.new()
	dark.albedo_color = Color("#704931")
	dark.roughness = .95
	for i in 22:
		var beam := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(rng.randf_range(.27,1.55),.078,rng.randf_range(.052,.163))
		beam.mesh = box
		beam.material_override = dark
		beam.position = Vector3(rng.randf_range(-10.93,-4.41),-.024,rng.randfn(.64,.62))
		beam.rotation = Vector3(.03,rng.randfn(.05,.21),.029)
		ground.add_child(beam)

static func bubbles(actor: Actor) -> void:
	var particles := GPUParticles3D.new()
	var process := ParticleProcessMaterial.new()
	process.direction = Vector3.UP
	process.spread = 6.
	process.initial_velocity_min = .44
	process.initial_velocity_max = 1.15
	process.gravity = Vector3(.045,.15,0)
	process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	process.emission_box_extents = Vector3(.94,.1,.19)
	process.scale_min = .4
	process.scale_max = 1.52
	var globe := SphereMesh.new()
	globe.radius = .049
	globe.height = .098
	globe.radial_segments = 8
	globe.rings = 4
	var glaze := StandardMaterial3D.new()
	glaze.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glaze.albedo_color = Color(.43,.88,.94,.46)
	glaze.roughness = .08
	globe.material = glaze
	particles.draw_pass_1 = globe
	particles.process_material = process
	particles.position.y = .34
	particles.amount = 46
	particles.lifetime = 3.1
	particles.preprocess = 3.
	particles.visibility_aabb = AABB(Vector3(-2,-.5,-2), Vector3(4,6,4))
	particles.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	actor.add_child(particles)
