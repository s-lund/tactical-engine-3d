extends RefCounted
## Offsets are in metres from the centre of the server arena.
## The first model in each group sets the inspection camera.
const FARM_MINES_FORGE := preload("res://scripts/farm_mines_forge_scenery.gd")
const SHIRE_CASTLE := preload("res://scripts/shire_castle_scenery.gd")
const WAGONS_COVE_WARRENS := preload("res://scripts/wagons_cove_warrens_scenery.gd")
const BANKS := preload("res://scripts/size_banks.gd")
# Match the exact server opening. The 14×12 comparison uses the original banks.
const RESIZED := {
	holms = Vector2i(24,24), ashdown = Vector2i(24,24), tave = Vector2i(18,18),
	fleet = Vector2i(24,24), garden = Vector2i(18,16), trench = Vector2i(18,24),
	rednut = Vector2i(24,24), thornbrush = Vector2i(18,18),
	wagons = Vector2i(24,18), cove = Vector2i(18,24), brood = Vector2i(14,16),
}
const SITES := {
	ostrobard = {"encounter.bmo.1503_hippogriffs": "farm"},
	dragon_mountain = {"encounter.bmdm.1902_silver_mines": "silver"},
	western_wilds = {"encounter.bmww.0105_daur_anthar_guardian": "forge"},
	borders = {"encounter.bmb1.troll_wagon_pack": "wagons"},
	vasan = {"encounter.bmv.supply_guards": "cove"},
	northeast_wilds = {"encounter.bmnw.2401_ant_queen_chamber": "brood"},
	greywoods_shire = {
		"encounter.bmgw.0302_rednut_snakes": "rednut",
		"encounter.bmgw.0409_strangeholms_oozes": "holms",
		"encounter.bmgw.0608_ashdown_creek": "ashdown",
	},
	castle_intrigue = {
		"encounter.bmci.thornbrush_boars": "thornbrush",
		"encounter.bmci.deep_vault_scriptorium": "scriptorium",
	},
	southern_frontier = {"encounter.bmsf.1709_weretiger_monolith": "tave"},
	smoking_bay = {
		"encounter.bmsb.1112_wreck": "fleet",
		"encounter.bmsb.2416_azure_trial": "garden",
		"encounter.bmsb.2714_skeleton": "trench",
	},
}
const LIGHT := {holms = "dusk", ashdown = "morning", tave = "night", fleet = "sea", garden = "sea", trench = "sea",
	rednut = "dusk", thornbrush = "dusk", scriptorium = "room",
	wagons = "dusk", cove = "dusk", brood = "room",
	farm = "dusk", silver = "dusk", forge = "room"}

static func wide(site: String) -> bool:
	return site in ["farm","silver","forge"]

const GROUPS := {
	holms = [
		["Keep terrace", 15.6, ["breached_drain",-5.1,-11.9,0], ["bent_scrub",.37,-11.63,-17],
			["berry_shrub",-1.02,-9.78,-21], ["fern_cobble",.84,-11.15,-47]],
		["Thorn bank", 9., ["wild_rose",-11.28,-8.49,58], ["split_boulder",-12.02,-9.71,79],
			["laid_hedge",-11.34,-6.79,73], ["fern_cobble",-10.98,-5.12,88]],
		["Old orchard", 11.6, ["copper_oak", 6.29,-10.38,-19], ["pollard_oak", 11.98,-8.19,-70],
			["berry_shrub", 4.68,-9.56,12], ["wild_rose", 11.51,-6.27,-48], ["laid_hedge", 9.18,-9.53,5]],
		["Hazel hurdles", 7., ["hazel_hurdle", 9.,1.5,-90], ["hazel_hurdle",9.,4.45,-90],
			["hazel_hurdle",10.47,5.98,0], ["wild_rose",11.16,4.84,-79]],
		["Apple harvest", 5.4, ["orchard_baskets", 11.28,1.14,-82], ["sack_cart",11.64,-.77,91],
			["hazel_hurdle", 10.47,-2.98,180], ["laid_hedge",11.23,-4.43,-74]],
		["West field", 9.8, ["pollard_oak",-12.15,5.57,81], ["laid_hedge",-10.96,7.15,75],
			["wild_rose",-9.77,9.73,150], ["hazel_hurdle",-7.51,9.,177], ["hazel_hurdle",-4.57,9.,180]],
	],
	ashdown = [
		["Timber ford", 8.6, ["corduroy_ford",12.94,1.5,0], ["fern_cobble",15.54,2.81,-50],
			["river_sedge",11.45,3.01,80], ["cattails",12.14,3.91,18], ["golden_reeds",14.95,-.57,-20]],
		["Ranger marker", 5.7, ["ranger_blaze",10.55,0.,-47], ["fern_cobble",11.32,-.69,-36],
			["river_sedge",11.78,-1.69,0], ["berry_shrub",10.95,-2.98,0]],
		["Log landing", 7.1, ["timber_stack",10.96,6.42,-86], ["timber_stack",12.52,7.23,-85],
			["bent_scrub",10.88,9.24,252], ["twin_birch",17.75,4.14,0]],
		["Overhanging birch", 11., ["river_birch",15.10,-6.38,159], ["umbrella_pine",8.16,-11.45,3],
			["split_boulder",10.54,-10.58,21], ["cattails",11.43,-4.49,42], ["river_sedge",12.16,-5.7,0]],
		["Snake bank", 9.6, ["fallen_birch",-3.61,-9.89,-4], ["fern_cobble",-1.27,-9.67,170],
			["hollow_oak",-6.91,-11.19,-10], ["twin_birch",-.24,-11.3,-1], ["berry_shrub",-5.78,-9.58,-40]],
		["Western pines", 12., ["snow_pine",-12.9,-4.44,90], ["umbrella_pine",-14.9,-8.5,75],
			["twin_birch",-12.14,-.38,-74], ["split_boulder",-11.77,-2.1,88], ["fern_cobble",-10.86,-.11,18]],
		["Fallen timber", 8.9, ["fallen_birch",-11.64,5.44,82], ["wild_rose",-11.86,3.44,44],
			["twin_birch",-12.37,6.94,90], ["fern_cobble",-9.33,9.19,40]],
	],
	tave = [
		["Black monolith", 11.4, ["skyfall_monolith",-1.51,-10.78,0], ["basalt_boulder",-4.9,-10.59,39],
			["split_boulder",1.56,-10.35,-26], ["fern_cobble",2.89,-9.55,-4], ["bent_scrub",-6.8,-9.67,0]],
		["Tracks in silt", 4.7, ["claw_tracks",4.72,-3.28,-128], ["claw_tracks",6.81,-1.66,-126]],
		["Tidal channel", 8.6, ["drowned_scrub",11.64,1.67,-48], ["cattails",11.89,2.89,0],
			["golden_reeds",11.26,.17,-53], ["cotton_reeds",11.63,-1.13,0],
			["river_sedge",11.15,-.58,152], ["moon_lilies",13.63,2.34,67]],
		["Moon lilies", 5.6, ["moon_lilies",-12.98,-3.54,53], ["moon_lilies",-14.69,-2.11,-70],
			["cattails",-11.47,-4.26,0], ["river_sedge",-11.28,-5.64,0], ["marsh_irises",-11.08,-3.07,0],
			["drowned_scrub",-16.61,.64,28], ["golden_reeds",-16.73,-1.23,0], ["river_sedge",-15.98,-.53,35]],
		["Reed beds", 8.4, ["cotton_reeds",-10.98,5.73,52], ["golden_reeds",-11.53,4.68,-44],
			["drowned_scrub",-12.24,3.73,97], ["cattails",-11.65,6.47,80], ["marsh_irises",-10.83,7.29,20],
			["river_sedge",-11.41,8.01,0], ["moon_lilies",-12.93,6.05,9]],
		["Rocky point", 8.5, ["basalt_boulder",8.89,-10.41,-52], ["cattails",7.04,-10.29,0],
			["fern_cobble",10.27,-9.43,-49], ["marsh_irises",11.34,-8.22,72], ["river_sedge",11.08,-6.94,12],
			["split_boulder",12.35,-14.53,-28], ["cotton_reeds",10.21,-13.95,-81], ["cattails",10.92,-13.56,-8]],
		["South inlet", 7., ["marsh_irises",6.81,9.85,100], ["cotton_reeds",8.14,10.22,0],
			["river_sedge",5.91,9.57,-64], ["moon_lilies",6.9,11.87,43], ["bent_scrub",9.99,9.65,46],
			["fern_cobble",-5.72,14.4,136], ["river_sedge",-4.63,14.68,6], ["cattails",-3.31,13.89,90]],
	],
}

## Only the server's active regional combat identifies the site. A generic
## marsh, another fight in the same hex or a changed arena uses normal terrain.
static func site_for(s: Dictionary) -> String:
	if s.get("arena") != "combat" or not s.get("campaign") is Dictionary: return ""
	var region: Variant = s.campaign.get("regional_arcs")
	if not region is Dictionary or not region.get("active_combat") is Dictionary: return ""
	var fight: Dictionary = region.active_combat
	if fight.get("arc") != region.get("active_arc"): return ""
	var site: String = SITES.get(fight.get("arc"), {}).get(fight.get("encounter_id"), "")
	var size := Vector2i(s.width,s.height)
	var standard := Vector2i(24,24) if wide(site) else Vector2i(14,12)
	if not site or (size != standard and size != RESIZED.get(site,standard)): return ""
	if (fight.get("arc") == "smoking_bay") != bool(s.get("underwater", false)): return ""
	if s.get("water_tiles") or s.get("void_tiles") or s.get("elevation_tiles") or s.get("support_heights_feet"): return ""
	return site

static func fit(battle: Battle, unit: Dictionary, key: String) -> Dictionary:
	var cell := Vector2i(unit.position.x, unit.position.y)
	var at := battle.spot(unit,cell.x,cell.y,battle.feet(unit))
	var yaw := Figure.angle(unit.facing)
	var span := maxf(5.,unit.footprint_w*2.7)
	if wide(battle.land.site):
		span = 7.6 if maxi(unit.footprint_w,unit.footprint_h) == 3 else 5.4
	if SHIRE_CASTLE.BANKS.has(battle.land.site): span = 5.3 if key == "blackthorn" else 7.
	if WAGONS_COVE_WARRENS.BANKS.has(battle.land.site):
		span = 7.8 if unit.footprint_w == 3 or unit.footprint_h == 3 else 5.6
	var row := {hint = {feature_id = unit.id, anchor = "unit"}, title = unit.name,
		tile = cell, centre = battle.land.on(cell.x,cell.y), target = at, origin = at,
		model = key, height = 0., yaw = yaw, span = span,
		parts = [], cells = Battle.tiles_of(unit), reason = ""}
	var card: Dictionary = Kinds.models.get(key,{})
	if not card.has("fit") or not ResourceLoader.exists("res://models/%s/%s.glb" % [key,key]):
		row.reason = "Missing " + key
		return row
	row.height = card.height_m
	row.parts.append({key = key, id = unit.id, origin = at, yaw = yaw, ground = card.fit.ground})
	return row

static func arrange(land: Land, site: String) -> Array[Dictionary]:
	if wide(site): return clusters(land,site,FARM_MINES_FORGE.banks(site))
	if Land.BAY.BANKS.has(site): return Land.BAY.arrange(land,site)
	if SHIRE_CASTLE.BANKS.has(site): return clusters(land,site,SHIRE_CASTLE.BANKS[site])
	if WAGONS_COVE_WARRENS.BANKS.has(site): return clusters(land,site,WAGONS_COVE_WARRENS.BANKS[site])
	return clusters(land, site, GROUPS[site])

static func clusters(land: Land, site: String, layout: Array) -> Array[Dictionary]:
	if land.bank_margin != Vector2.ZERO:
		layout = BANKS.arrange(site, layout, land.bank_margin)
	var groups: Array[Dictionary] = []
	for cluster: Array in layout:
		var origin := Vector3(cluster[2][1],0,cluster[2][2])
		var near := land.tile_at(origin.x,origin.z).clamp(Vector2i.ZERO,Vector2i(land.w-1,land.h-1))
		var id := "%s/%s" % [site, String(cluster[0]).to_snake_case()]
		var group := {hint = {feature_id = id, anchor = "bank"}, title = cluster[0], span = cluster[1],
			tile = near, centre = land.on(near.x, near.y), target = origin, yaw = deg_to_rad(cluster[2][3]),
			model = cluster[2][0], height = 0., parts = [], reason = ""}
		for i in range(2,cluster.size()):
			var item: Array = cluster[i]
			var key: String = item[0]
			var card: Dictionary = Kinds.models.get(key,{})
			if not card.has("fit") or not Kinds.shown_in_3d(key) or not ResourceLoader.exists("res://models/%s/%s.glb" % [key,key]):
				group.reason = "Missing " + key
				continue
			# Optional vertical offset lets a rock shelf descend into the seabed.
			var part := {id = "%s/%d" % [id,i], key = key, origin = Vector3(item[1],item[4] if item.size()>4 else 0.,item[2]),
				yaw = deg_to_rad(item[3]), ground = card.fit.ground}
			if i == 2: group.height = card.height_m
			group.parts.append(part)
		groups.append(group)
	return groups

static func moonlight(stage: Stage) -> void:
	# The rite takes place at full moon. Keep the cooler night palette but
	# let the shadowed side of the slab read against the knoll.
	if stage.time != "night": return
	stage.sun.light_energy = 3.8/PI
	stage.sun.light_color = Color("#b5d9ff")
	RenderingServer.global_shader_parameter_set("own_light", Vector3(.255,.32,.43))
	RenderingServer.global_shader_parameter_set("sky_light", Vector3(.18,.26,.38))
	RenderingServer.global_shader_parameter_set("ground_light", Vector3(.054,.065,.09))

# Distance in metres to the water's edge. Both shores of the creek run under
# the last two sleepers of the ford. The tidal channels skirt the rocky crest.
static func _bank(site: String, x: float, z: float, margin := Vector2.ZERO) -> float:
	if site == "ashdown":
		x -= margin.x + (.94 if margin.x else 0.)
		var bend := .55*sin((z-1.5)*.57)+.46*sin((z-1.5)*.84)+4.22*smoothstep(2.6,6.4,z)
		var width := 1.77+.22*sin(z*1.1)+.84*exp(-pow((z-4.55)/1.31,2.))
		return maxf(10.80-x, absf(x-12.94-bend)-width)
	# Move each channel out with its bank. The rock at the monolith stays put along X.
	x -= signf(x)*margin.x*smoothstep(6.,10.5+margin.x,absf(x))
	z -= signf(z)*margin.y*smoothstep(5.,9.+margin.y,absf(z))
	var out := Vector2(maxf(absf(x)-10.5,0.),maxf(absf(z)-9.,0.))
	var point := maxf(0.,1.-absf(x+1.5)*.19) if z < 0 else 0.
	var channel := 1.02 + .59*sin(x*1.28+z*.63)+.34*sin(z*1.62-x*.6) + point*3.84
	channel += 1.6*smoothstep(6.5,10.5,absf(x))*smoothstep(5.5,9.,absf(z))
	# Mud flats beyond the main channel, irregular even at the mask boundary.
	var islet := maxf(1.63-Vector2((x-11.8)*.46,z+14.25).length(),
		1.91-Vector2(x+16.9,(z-1.4)*.36).length())
	islet = maxf(islet,1.52-Vector2((x+5.)*.41,z-14.56).length())
	return maxf(maxf(.38,channel)-out.length(), islet+.26*sin(x*1.35+z*.66))

static func ground(land: Land, site: String) -> void:
	if wide(site):
		FARM_MINES_FORGE.ground(land,site)
		return
	if WAGONS_COVE_WARRENS.BANKS.has(site):
		WAGONS_COVE_WARRENS.ground(land,site)
		return
	if site in ["rednut", "thornbrush"]:
		SHIRE_CASTLE.ground(land,site)
		return
	if site == "scriptorium": return
	# Blend moss, silt, flagstone and earth without changing movement or water tiles.
	var extra := land.bank_margin
	var stage := land.stage
	var mat := stage.ground_look
	var size: Vector2 = mat.get_shader_parameter("size")
	var mask := Image.create(int(size.x*3),int(size.y*3),false,Image.FORMAT_RGBA8)
	var more := Image.create(mask.get_width(),mask.get_height(),false,Image.FORMAT_R8)
	for j in mask.get_height():
		var z := (j+.5)/3.-size.y*.5
		for i in mask.get_width():
			var x := (i+.5)/3.-size.x*.5
			var n := Land.fbm(x*.21,z*.21,63)
			var k := Color(0,0,0,0)
			var path := 0.
			match site:
				"holms":
					# The footpath ends at the stair. Only the stain below the
					# grating runs toward the oozes.
					var trail := absf(x+8.645-10.2*smoothstep(-8.-extra.y,9.+extra.y,z))
					path = (1.-smoothstep(.38,1.49,trail))*smoothstep(-10.,-8.,z+extra.y)
					var apron := Vector2(x+8.645,z+9.+extra.y).length()
					k.g = (1.-smoothstep(.9,2.4,apron))*(.66+.36*n)
					path *= 1.-k.g
					k.b = smoothstep(.44,.8,n)
					k.r = (1.-smoothstep(.35,1.8,absf(x+5.1-.58*maxf(0.,z+9.+extra.y))))*smoothstep(3.,7.,-z-extra.y)
				"ashdown":
					var toward := absf(z-1.5-.077*pow(maxf(9.8+extra.x-x,0.),2.))
					path = 1.-smoothstep(.56,2.1,toward)
					k.b = (.43+.52*n)*(1.-path)
					k.r = 1.-smoothstep(.35,2.06,_bank(site,x,z,extra))
					k.a = k.r*.82
				"tave":
					var margin := _bank(site,x,z,extra)
					var tracks := absf(z+.76-.77*(x-8.))
					var silt := (1.-smoothstep(.38,1.66,tracks))*smoothstep(2.,4.,x)
					k.r = lerpf(.41+.4*n,1.,silt)
					k.g = (1.-smoothstep(1.,5.,Vector2(x+1.5,z+10.+extra.y).length()))*.42
					k.b = .6*smoothstep(.35,.76,n)*(1.-silt)
					k.a = maxf(1.-smoothstep(-.4,1.32,margin),.63*smoothstep(.48,.81,n)*(1.-silt))
			mask.set_pixel(i,j,k)
			more.set_pixel(i,j,Color(path,0,0))
	mat.set_shader_parameter("mask",ImageTexture.create_from_image(mask))
	mat.set_shader_parameter("more",ImageTexture.create_from_image(more))
	# Exclude the river and the worn path from the bank grass.
	var paint := func(x: float,z: float) -> Array:
		var px := int((x+size.x*.5)*3.)
		var py := int((z+size.y*.5)*3.)
		var c := mask.get_pixel(px,py)
		return [maxf(more.get_pixel(px,py).r,c.r*.55),c.g,c.b,c.a]
	stage.ground.add_child(stage._tufts(2600,land.w,land.h,paint,23))
	stage.ground.add_child(land._pebbles(paint))
	if site != "holms": _water(stage.ground,site,extra)

static func _water(ground: Node3D,site: String,extra: Vector2) -> void:
	var water := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	var look := ShaderMaterial.new()
	var half := Vector2(19.,16.) + extra
	if extra.x and site == "ashdown": half.x += 5. # Include both banks through the last bend.
	var span := 2.*half+Vector2(3,3)
	var where := Image.create(int(span.x*6),int(span.y*6),false,Image.FORMAT_R8)
	for j in where.get_height():
		var z := (j+.5)/6.-span.y*.5
		for i in where.get_width():
			var x := (i+.5)/6.-span.x*.5
			var d := _bank(site,x,z,extra)
			var wet := 1.-smoothstep(-.26,.26,d)
			where.set_pixel(i,j,Color(wet,0,0))
	look.shader = preload("res://shaders/water.gdshader")
	look.render_priority = -8
	look.set_shader_parameter("half_map",half)
	look.set_shader_parameter("where",ImageTexture.create_from_image(where))
	plane.size = span+Vector2(24,24)
	water.mesh = plane
	water.material_override = look
	water.position.y = Land.DEPTHS.ankle
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ground.add_child(water)
