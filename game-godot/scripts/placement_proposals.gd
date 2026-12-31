extends RefCounted
## Only the offline placement viewer loads these layouts. The comparison
## generator supplies all solid footprints, facings, paths and cover counts.
const NOTES := {
	rednut = [
		"Story    ·    Greywoods 0302",
		"Rednut trees hang over the amber river. Constrictors and swarms nest in the clay on the inside bend.",
		"A flood stranded a trunk across the approach. Both constrictors fit around either end. The dens offer no passage. Smoking them is a separate convoy choice.",
		"The trunk and tree block movement and offer half cover."],
	thornbrush = [
		"Story    ·    Thornbrush Island",
		"Boars cut trails through blackthorn above the shale. One crate washed ashore bearing Abrams’s brand.",
		"Both giant boars fit through the fork in the trail. The A over a wave is an imagined house mark. Recovering the freight is part of the island quest. The crate adds no loot action.",
		"Thorns block movement and offer half cover. They deal no damage."],
	scriptorium = [
		"Story    ·    Deeper Undercastle",
		"Distilled Viz glimmers in glass retorts. The stone room is dry. The courtyard mirror shafts are shut.",
		"The wall bays and writing table are inferred. Both aisles stay open. The papers and glass add no actions or loot. Opening the shutters is a noncombat choice. No sun lens is active here.",
		"The table blocks movement and offers half cover."],
}
# Metres outside the 21 × 18 m floor. Each group's first part faces the
# camera on focus. Water and trodden paths are ground finishes only.
const BANKS := {
	rednut = [
		["Clay dens", 9., ["clay_den",-12.72,-3.22,85], ["clay_den",-12.72,2.25,95],
			["river_sedge",-11.88,-5.35,76], ["cattails",-13.66,.08,41],
			["river_sedge",-11.82,4.27,95], ["fern_cobble",-11.57,-.41,90]],
		["Inside bend", 12., ["rednut_tree",-12.12,-7.41,70], ["rednut_tree",-8.47,-10.65,178],
			["cattails",-13.3,-8.77,83], ["river_sedge",-12.46,-10.55,53],
			["cotton_reeds",-13.7,-6.11,21], ["bent_scrub",-10.27,-10.76,-38],
			["fern_cobble",-7.26,-9.92,12], ["wild_rose",-6.,-10.42,-23]],
		["Autumn grove", 11., ["rednut_tree",4.81,-10.39,8], ["copper_oak",8.6,-11.4,93],
			["rednut_tree",12.53,-6.8,-60], ["wild_rose",6.4,-10.6,15],
			["fern_cobble",11.62,-4.83,65], ["bent_scrub",12.05,-3.45,105],
			["rednut_tree",-7.11,10.72,119], ["cotton_reeds",-13.33,7.99,48],
			["fern_cobble",-9.09,10.17,43], ["bent_scrub",-5.56,10.32,-22],
			["copper_oak",12.53,5.22,218], ["wild_rose",11.92,7.03,-109],
			["fern_cobble",11.64,3.98,-60],
			["river_sedge",-12.52,10.22,-47], ["cattails",-13.33,8.94,58]],
	],
	thornbrush = [
		["Abrams’s freight", 6.4, ["abrams_freight",11.5,-1.7,-63], ["bent_scrub",11.86,-3.08,-64],
			["fern_cobble",11.56,-.39,-118], ["river_sedge",12.35,.2,67]],
		["Windward shale", 12., ["basalt_boulder",12.74,4.73,-87,-.68],
			["split_boulder",12.53,2.25,-104,-.87], ["basalt_boulder",13.08,7.11,65,-.97],
			["bent_scrub",12.42,8.98,7], ["basalt_boulder",12.87,-6.61,-41,-.49],
			["split_boulder",12.84,-8.75,19,-.84], ["briar_hedge",10.01,-10.25,-5]],
		["Leeward thorns", 11., ["blackthorn",-11.69,-2.,90], ["briar_hedge",-12.,.67,71],
			["blackthorn",-11.64,3.18,98], ["blackthorn",-11.83,5.99,81],
			["bent_scrub",-12.39,7.99,137], ["blackthorn",-12.06,-4.64,61],
			["blackthorn",-11.93,-7.29,115], ["wild_rose",-11.68,-9.51,90],
			["blackthorn",-9.5,-10.1,-8], ["briar_hedge",-6.94,-10.32,197],
			["blackthorn",-4.28,-10.32,3], ["blackthorn",-1.62,-10.08,-8],
			["briar_hedge",1.01,-10.1,7], ["blackthorn",3.5,-10.43,24],
			["wild_rose",5.68,-10.29,-8], ["blackthorn",7.58,-10.35,169],
			["blackthorn",-13.11,-7.87,26], ["briar_hedge",-13.49,-5.7,103],
			["blackthorn",-14.09,-3.9,63], ["blackthorn",-13.12,-2.36,95],
			["briar_hedge",-14.18,.21,35], ["blackthorn",-12.98,3.45,47],
			["blackthorn",-13.34,5.6,-53], ["briar_hedge",-13.11,7.66,11],
			["blackthorn",-11.05,-11.76,33], ["blackthorn",-8.56,-11.68,151],
			["blackthorn",-5.72,-11.48,-9], ["briar_hedge",-4.16,-12.63,98],
			["blackthorn",-.75,-11.56,8], ["briar_hedge",1.94,-11.65,-22],
			["blackthorn",6.6,-11.73,15], ["blackthorn",8.99,-11.69,-13],
			["briar_hedge",-7.56,10.18,176], ["blackthorn",-5.12,10.17,183],
			["blackthorn",6.42,10.29,166], ["briar_hedge",8.87,10.55,193]],
	],
	scriptorium = [
		["Closed shutters", 7.6, ["mirror_shaft",0.,-9.62,0], ["mirror_shaft",-6.,-9.62,0],
			["mirror_shaft",6.,-9.62,0]],
		["Retort bays", 6.3, ["retort_bay",3.,-9.62,0], ["retort_bay",-3.,-9.62,0],
			["retort_bay",-9.,-9.62,0], ["retort_bay",9.,-9.62,0]],
		["West return", 10., ["mirror_shaft",-11.11,-5.69,90], ["retort_bay",-11.11,-8.69,90],
			["retort_bay",-11.11,-2.69,90]],
		["East return", 10., ["mirror_shaft",11.11,-5.69,-90], ["retort_bay",11.11,-8.69,-90],
			["retort_bay",11.11,-2.69,-90]],
	],
}

static func place(battle: Battle, info: Dictionary) -> Array[Dictionary]:
	var rows: Array[Dictionary] = []
	for unit: Dictionary in battle.state.units:
		if not info.models.has(unit.id): continue
		var key: String = info.models[unit.id]
		var at := battle.spot(unit,unit.position.x,unit.position.y,battle.feet(unit))
		var yaw := Figure.angle(unit.facing)
		var tile := Vector2i(unit.position.x,unit.position.y)
		var row := {hint = {feature_id = unit.id, anchor = "unit"}, title = unit.name,
			tile = tile, centre = battle.land.on(tile.x,tile.y), target = at, origin = at,
			model = key, height = 0., yaw = yaw, span = 7. if key != "blackthorn" else 5.3,
			parts = [], cells = Battle.tiles_of(unit), reason = ""}
		rows.append(row)
		var card: Dictionary = Kinds.models.get(key,{})
		if not card.has("fit") or not ResourceLoader.exists("res://models/%s/%s.glb" % [key,key]):
			row.reason = "Missing " + key
			continue
		row.height = card.height_m
		row.parts.append({key = key, id = unit.id, origin = at, yaw = yaw, ground = card.fit.ground})
		battle.figures[unit.id].dress_scenery(row)
	for group in Land.REGIONS.clusters(battle.land,info.site,BANKS[info.site]):
		for part: Dictionary in group.parts:
			battle.scenery._place(part.id, part.key, part.origin, part.yaw, true)
		rows.append(group)
	if info.site != "scriptorium": _outdoors(battle.land,info.site)
	return rows

static func _shore(site: String, x: float, z: float) -> float:
	if site == "rednut":
		return x + 14.36 - minf(3.13,.027*z*z) + .17*sin(z*1.65)
	return 12.96 - x + .56*sin(z*.56) + .18*sin(z*1.87)

static func _trail(x: float, z: float) -> float:
	# Two broad gaps between the fork and the hooked spurs, with a branch
	# running past the upper ends of the thickets to the strand.
	var fork := 1.15+1.93*(1.-smoothstep(2.2,6.7,absf(z-.79)))
	var paths := absf(absf(x+.21+.45*sin(.96*z))-fork)
	var cross := absf(z+2.49+.79*cos(.76*x))
	var around := absf(x+8.62+.51*sin(.78*z)+.92*cos(.53*z))
	return minf(paths,minf(cross,around+.27))

static func _outdoors(land: Land, site: String) -> void:
	var stage := land.stage
	var size: Vector2 = stage.ground_look.get_shader_parameter("size")
	var mask := Image.create(int(size.x*3),int(size.y*3),false,Image.FORMAT_RGBA8)
	var more := Image.create(mask.get_width(),mask.get_height(),false,Image.FORMAT_R8)
	var wet := Image.create(mask.get_width(),mask.get_height(),false,Image.FORMAT_RGBA8)
	for j in mask.get_height():
		var z := (j+.5)/3.-size.y*.5
		for i in mask.get_width():
			var x := (i+.5)/3.-size.x*.5
			var n := Land.fbm(x*.28,z*.28,302)
			var bank := _shore(site,x,z)
			var clay := 1.-smoothstep(.72,5.2,bank+n*1.45)
			var trail := absf(z-1.6-.41*x-1.32*sin(x*.56)) if site == "rednut" else _trail(x,z)
			var dirt := 1.-smoothstep(.38,2.05,trail+n*.61)
			var moss := (.45+.56*n)*(1.-dirt)*(1.-clay)
			mask.set_pixel(i,j,Color(clay,0,moss,1.-smoothstep(-.4,1.,bank)))
			more.set_pixel(i,j,Color(maxf(dirt,clay*.68),0,0))
			var river := 1.-smoothstep(-.25,.25,bank)
			wet.set_pixel(i,j,Color(river,river,river,river*(.055+.135*n)))
	stage.ground_from(size,Vector2(land.w,land.h)*Kinds.TILE*.5,mask,more)
	stage.ground.layers = 3
	var paint := func(x: float,z: float) -> Array:
		var px := int((x+size.x*.5)*3.)
		var py := int((z+size.y*.5)*3.)
		var c := mask.get_pixel(px,py)
		return [more.get_pixel(px,py).r,c.g,c.b,c.a]
	stage.ground.add_child(stage._tufts(3600,land.w,land.h,paint,302))
	stage.ground.add_child(land._pebbles(paint))
	var water := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = size+Vector2(24,24)
	var look := ShaderMaterial.new()
	look.shader = preload("res://shaders/water.gdshader")
	look.render_priority = -8
	look.set_shader_parameter("half_map",(size-Vector2(3,3))*.5)
	var shore := ImageTexture.create_from_image(wet)
	look.set_shader_parameter("where",shore)
	if site == "rednut":
		# The amber wash uses the same bank mask as the moving water.
		var amber := StandardMaterial3D.new()
		amber.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		amber.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		amber.albedo_color = Color("#a7641b")
		amber.albedo_texture = shore
		amber.texture_repeat = false
		amber.uv1_scale = Vector3(plane.size.x/size.x,plane.size.y/size.y,1.)
		amber.uv1_offset = (Vector3.ONE-amber.uv1_scale)*.5
		amber.render_priority = -7
		look.next_pass = amber
	water.mesh = plane
	water.material_override = look
	water.position.y = Land.DEPTHS.ankle
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	stage.ground.add_child(water)
