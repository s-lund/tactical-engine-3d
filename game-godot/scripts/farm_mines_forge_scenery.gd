extends RefCounted
## The server owns every solid footprint on these 24 × 24 floors.
## The perimeter groups use metres from the centre of the arena.
const MODELS := {
	"farm-broken-pigsty": "broken_sty",
	"farm-west-coop": "tipped_coop",
	"farm-east-coop": "tipped_coop",
	"farm-west-pen": "hazel_hurdle",
	"farm-east-pen": "hazel_hurdle",
	"silver-glazed-foundation": "fused_footing",
	"silver-spilled-ore-cart": "wrecked_tub",
	"silver-west-return": "fused_footing",
	"silver-west-cart": "wrecked_tub",
	"silver-east-foundation": "fused_footing",
	"silver-east-return": "fused_footing",
	"forge-cold-anvil": "cold_anvil",
	"forge-west-tool-bench": "pit_bench",
	"forge-east-tool-bench": "pit_bench",
	"forge-west-workbench": "pit_bench",
	"forge-east-workbench": "pit_bench",
}

const NOTES := {
	farm = [
		"Story    ·    Ostrobard 1503",
		"Nine hippogriffs have torn through Egbert’s muddy yard. His neighbours watch from behind a low wall. Four beasts enter this fight.",
		"The sty splits the yard. A coop lies toppled against each pen. The flock can sweep in through either gap.",
		"The sty, coops and hurdles block movement and offer half cover. Mud costs no extra movement."],
	silver = [
		"Story    ·    Dragon Mountain 1902",
		"Scytheback burned this silver town. A wyvern and manticore circle over shattered ore carts. A Raven satchel lies by a post.",
		"The haul road bends past two burnt buildings. The satchel rests by the blocked mine. Survey it outside combat. The tunnel offers no exit.",
		"Carts and footings block movement and offer half cover. The glass deals no damage."],
	forge = [
		"Story    ·    Western Wilds 0105",
		"Viz glimmers in the cracked wall of Gamli’s cold forge. The tale describes one guardian. A second elemental joins it in battle.",
		"Two rows of smiths’ benches flank the great anvil. The pit and sealed arches are out of play. The seam gives no light or loot.",
		"The anvil and benches block movement and offer half cover. Both elementals fit down either aisle."],
}

static func _farm() -> Array:
	var wall := ["Neighbours’ wall", 14., ["field_wall",0.,-18.55,0]]
	var west := ["West fence", 13.]
	var east := ["Feed corner", 11., ["harvest_sacks",19.49,-15.99,0],
		["harvest_sacks",20.61,-15.62,13], ["timber_stack",19.86,-13.21,-90]]
	for side in [-1,1]:
		for i in range(1,5):
			wall.append(["field_wall",side*4.32*i,-18.55,0])
		# The gate, ruts and gaps in the hurdle runs share the same approach.
		var fence: Array = west if side == -1 else east
		for i in 13:
			if (side == -1 and i in [7,8]) or (side == 1 and i in [4,5]): continue
			var hurdle := ["hazel_hurdle",side*18.55,-16.74+i*2.8,-side*90]
			if side == -1 and i == 3: fence.insert(2,hurdle) # focus the intact stretch
			else: fence.append(hurdle)
		for i in 4:
			fence.append(["hazel_hurdle",side*(17.12-i*2.88),18.33,180])
	wall.append_array([["copper_oak",-12.31,-21.6,21], ["twin_birch",-6.43,-20.4,11],
		["twin_birch",8.44,-21.42,107], ["copper_oak",12.39,-22.87,-18]])
	west.append_array([["copper_oak",-22.31,-10.03,-11], ["twin_birch",-20.13,-6.14,48],
		["twin_birch",-20.14,13.43,37], ["bent_scrub",-19.61,11.86,90]])
	east.append_array([["twin_birch",20.42,5.86,10], ["copper_oak",22.13,10.05,31]])
	return [wall,west,east]

static func _mines() -> Array:
	var cut := ["Adit and satchel", 11., ["blocked_adit",0.,-21.64,0]]
	# Two burnt footprints along the street. Return the ends between
	# parallel runs, leaving the missing length on the street side.
	var groups := [cut]
	for side in [-1,1]:
		var z := -5.42 if side == -1 else 6.37
		var house := ["West ruin" if side == -1 else "East ruin", 18.]
		for i in [-1,1]:
			house.append(["fused_footing",side*21.31,z+i*4.77,0 if i == 1 else 180])
			house.append(["fused_footing",side*23.93,z+i*2.16,side*90])
		house.append(["fused_footing",side*18.69,z+side*2.16,-side*90])
		groups.append(house)
	return groups

static func _hall() -> Array:
	var wall := ["Viz seam", 18., ["viz_seam",0.,-18.92,0]]
	var groups := [wall]
	for side in [-1,1]:
		for x in [10.5,16.5]:
			wall.append(["forge_bay",side*x,-18.92,0])
		var run := ["West arcade" if side == -1 else "East arcade", 13.]
		for z in [-3.,3.,-9.,9.,-15.,15.]:
			run.append(["forge_bay",side*18.92,z,-side*90])
		# Show the near wall in section so deployment remains visible.
		for x in [4.5,10.5,16.5]:
			run.append(["forge_bay",side*x,18.92,180,-2.61])
		groups.append(run)
	return groups

static func banks(site: String) -> Array:
	match site:
		"farm": return _farm()
		"silver": return _mines()
		"forge": return _hall()
	return []

static func ground(land: Land, site: String) -> void:
	var stage := land.stage
	if site == "forge":
		_bedrock(stage.ground_look)
		return
	var size: Vector2 = stage.ground_look.get_shader_parameter("size")
	var mask := Image.create(int(size.x*4),int(size.y*4),false,Image.FORMAT_RGBA8)
	var more := Image.create(mask.get_width(),mask.get_height(),false,Image.FORMAT_R8)
	for j in mask.get_height():
		var z := (j+.5)/4.-size.y*.5
		for i in mask.get_width():
			var x := (i+.5)/4.-size.x*.5
			var n := Land.fbm(x*.28,z*.28,1503)
			var earth := 0.
			var surface: Color
			if site == "farm":
				# Dark ruts fork around the sty. Keep the grass layer outside the yard.
				var path := absf(x+.61+.47*sin(z*.49))
				var bend := 1.1+3.26*(1.-smoothstep(2.,14.,absf(z)))
				var rut := 1.-smoothstep(.15,.64,absf(absf(path-bend)-.65)+.13*n)
				var yard := 1.-smoothstep(19.2,22.3,maxf(absf(x),absf(z))+n)
				var wet := .12+.52*n+.45*rut
				earth = .45*yard
				surface = Color(.92*yard,0,.32*(1.-yard),wet*yard)
			else:
				var road := 1.-smoothstep(1.42,3.8,absf(x-.28-3.59*exp(-z*z/55.))+n)
				var street := smoothstep(-16.,-8.,z)*(1.-road)
				var paving := street*clampf(.35+.61*n,0,1)
				var ruins := absf(z-(-5.42 if x < 0. else 6.37))
				var ash := smoothstep(17.2,19.1,absf(x))*(1.-smoothstep(4.,6.,ruins))
				earth = .32+road*.58
				surface = Color(.79-.21*road,paving*(1.-ash),0,.22*n+.61*ash)
			mask.set_pixel(i,j,surface)
			more.set_pixel(i,j,Color(earth,0,0))
	stage.ground_look.set_shader_parameter("mask",ImageTexture.create_from_image(mask))
	stage.ground_look.set_shader_parameter("more",ImageTexture.create_from_image(more))
	stage.ground_look.set_shader_parameter("has_painted",false)

static func _bedrock(look: ShaderMaterial) -> void:
	# Blend two projections as for rough ground, without the regular
	# paving joints. Keep the existing room's grid and visibility.
	# Years of hammer scale darken the rock at the tool stations. The
	# walking lanes between them remain pale, rough, unworked stone.
	var size: Vector2 = look.get_shader_parameter("size")
	var mask := Image.create(int(size.x*3),int(size.y*3),false,Image.FORMAT_RGBA8)
	for j in mask.get_height():
		var z := (j+.5)/3.-size.y*.5
		for i in mask.get_width():
			var x := (i+.5)/3.-size.x*.5
			var n := Land.fbm(x*.46,z*.46,105)
			var bench := Vector2((absf(x)-9.)*.72,absf(z)-3.75).length()
			var anvil := Vector2(x,z).length()*.65
			var edge := 18.-maxf(absf(x),absf(z))
			var stain := 1.-smoothstep(.85,3.8,minf(edge,minf(bench,anvil))+1.2*n)
			mask.set_pixel(i,j,Color(1,0,0,.24*n+stain*.52))
	look.set_shader_parameter("mask",ImageTexture.create_from_image(mask))
	look.set_shader_parameter("indoors",false)
	look.set_shader_parameter("has_painted",false)
	var noise := FastNoiseLite.new()
	noise.seed = 105
	noise.frequency = .021
	noise.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	noise.domain_warp_enabled = true
	noise.domain_warp_amplitude = 14.
	var bump := noise.get_seamless_image(256,256)
	var tint := Gradient.new()
	tint.colors = PackedColorArray([Color("#464954"),Color("#676977"),Color("#565a68"),Color("#817775")])
	tint.offsets = PackedFloat32Array([0.,.48,.81,1.])
	var colour := Image.create(256,256,false,Image.FORMAT_RGBA8)
	for y in 256:
		for x in 256:
			colour.set_pixel(x,y,tint.sample(bump.get_pixel(x,y).r))
	bump.bump_map_to_normal_map(1.22)
	var rough := Image.create(256,256,false,Image.FORMAT_RGBA8)
	rough.fill(Color(.91,.53,0,1))
	for pair in [["albedo_layers",colour],["normal_layers",bump],["rough_layers",rough]]:
		var layer: Image = pair[1]
		layer.convert(Image.FORMAT_RGBA8)
		layer.generate_mipmaps()
		var maps: Array[Image] = []
		for i in 6: maps.append(layer)
		var texture := Texture2DArray.new()
		texture.create_from_images(maps)
		look.set_shader_parameter(pair[0],texture)
