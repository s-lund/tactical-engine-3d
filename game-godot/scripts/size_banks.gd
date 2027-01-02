extends RefCounted

const NOTES := {
	holms = ["Story   ·   Greywoods 0409",
		"Oozes from the ruined keep have reached the terraced fields of Strangeholms.",
		"A gap in the orchard fence follows the path to the keep. The drain marks the source of the seepage and gives no passage.",
		"The hurdles and oak block movement and offer half cover. The oozes can pass through the gap or around either end."],
	ashdown = ["Story   ·   Greywoods 0608",
		"Snakes lie in wait by the timber ford.",
		"Spare logs lie beside the path and a fallen trunk lies inland. The ford marks the edge of the fight. It adds no crossing.",
		"The logs block movement and offer half cover. The constrictor fits between the stacks and the trunk."],
	tave = ["Story   ·   Southern Frontier 1709",
		"Under a full moon, weretigers emerge from the channels onto the crest around the black monolith.",
		"The two flankers approach from different banks. The slab stands beyond the crest.",
		"The tracks are marks in the mud. The floor stays open, with no new cover or water squares."],
}

const MODELS := {
	"holms-west-fence": "hazel_hurdle", "holms-west-gap": "hazel_hurdle",
	"holms-east-gap": "hazel_hurdle", "holms-east-fence": "hazel_hurdle",
	"holms-tree": "copper_oak", "ashdown-timber": "timber_stack",
	"ashdown-stack": "timber_stack", "ashdown-log": "flood_log",
}

## Translate each cluster from its 14×12 bank to the new shoreline or wall.
## Keep the original meshes at their measured sizes.
static func arrange(site: String, source: Array, extra: Vector2) -> Array:
	var groups := source.duplicate(true)
	for group: Array in groups:
		var name_: String = group[0]
		for i in range(2,group.size()):
			var part: Array = group[i]
			var x: float = part[1]
			var z: float = part[2]
			var shift := Vector2.ZERO
			if absf(x) >= 10.5: shift.x = signf(x)*extra.x
			if absf(z) >= 9.: shift.y = signf(z)*extra.y
			match name_:
				"Keep terrace","Black monolith","Upper terraces","Trench wall":
					shift = Vector2(0.,-extra.y-.64)
				"Snake bank":
					shift = Vector2(0.,-extra.y-1.08)
				"North hollow","Picket kettle","Sealed cube","Viz eggs","River terrace":
					shift = Vector2(0.,-extra.y)
				"Hazel hurdles","Apple harvest":
					# The original field fence sits just inside the old edge.
					shift = Vector2(extra.x+2.35,0.)
				"West field":
					shift = Vector2(-extra.x-.74,extra.y+1.1)
				"Thorn bank","Western pines":
					shift = Vector2(-extra.x-.68,0.)
				"Old orchard","Rocky point":
					shift = Vector2(extra.x+.58,-extra.y-.88)
				"Overhanging birch":
					shift = Vector2(extra.x+.94,-extra.y-.75)
				"Timber ford","Ranger marker","Log landing":
					shift = Vector2(extra.x+.94,0.)
				"Fallen timber":
					shift = Vector2(-extra.x-.65,0.)
					if part[0] == "fern_cobble": shift.x -= 2.
				"Tidal channel":
					shift = Vector2(extra.x+.48,0.)
				"Moon lilies","Reed beds":
					shift = Vector2(-extra.x-.4,0.)
				"Flagship bow","Sea fans":
					shift = Vector2(-extra.x-.78,0.)
				"Rubble bed","Wreck line","Lower garden","Eastern vent":
					shift += shift.sign()*.68
				"Clay dens","Bubbling fissure":
					shift = Vector2(-extra.x,0.)
				"Inside bend":
					shift = Vector2(-extra.x,-extra.y)
				"South inlet":
					shift = Vector2(0.,extra.y+(.99 if part[0] == "bent_scrub" else .4))
				"Gallery walls":
					if absf(x) > 10.5: shift.y = 0.
				"Leeward thorns":
					if absf(x) > 10.5 and z > -9.7: shift.y = 0.
			part[1] = x+shift.x
			part[2] = z+shift.y
	# Extend continuous banks across the new span with the same library pieces.
	match site:
		"holms":
			groups[1].append_array([["laid_hedge",-19.51,-2.61,81], ["pollard_oak",-20.7,-10.9,37],
				["berry_shrub",-19.46,-12.49,26]])
			groups[3].append_array([["hazel_hurdle",18.85,7.37,-90], ["hazel_hurdle",18.85,10.26,-90]])
		"ashdown":
			# The creek follows the ford. Leave a dry approach on the other side.
			groups[5][2][0] = "umbrella_pine"
			groups[4].append_array([["twin_birch",-12.4,-20.4,19], ["bent_scrub",-10.72,-20.3,75]])
			groups[2].append_array([["cattails",21.85,13.3,30], ["river_sedge",21.63,11.31,8]])
		"trench":
			for side in [-1,1]:
				var flank: Array = groups[0 if side < 0 else 2]
				# Rock shelves run along the walls. Gaps frame the vent mouths.
				var stagger: float = side*.67
				for z in [-14.45,-9.62,8.24,13.07]:
					flank.append(["grotto_ledge",side*16.36,z+stagger,side*90.+z*.32,-.86])
				flank.append(["split_boulder",side*15.46,10.38+stagger,side*9.,-.45])
				flank.append(["basalt_boulder",side*15.73,-12.5+stagger,side*39.,-.42])
				flank.append(["basalt_boulder",side*15.99,-6.76+stagger,side*17.,-.66])
		"rednut":
			groups[0].append_array([["rednut_tree",-19.72,8.48,63], ["rednut_tree",-20.13,-9.6,167],
				["river_sedge",-19.53,-7.,20], ["cotton_reeds",-19.52,6.32,21]])
		"thornbrush":
			groups[2].append_array([["blackthorn",-14.63,10.93,94], ["briar_hedge",-14.79,-11.72,77],
				["blackthorn",-12.05,-14.65,-4], ["bent_scrub",-15.84,9.25,8]])
		"cove":
			for z in [12.,-13.]:
				groups[1].append(["split_boulder",-15.8,z,57,-.27])
				groups[1].append(["basalt_boulder",-16.3,z+2.18,-25,-.68])
				groups[1].append(["lichen_cobble",-14.81,z+.93,15])
				groups[2].append(["drowned_scrub",14.95,z,18])
		"brood":
			for side in [-1,1]:
				groups[3].append_array([["clay_rib",side*11.74,-10.8,side*92],
					["clay_rib",side*11.8,11.22,side*87], ["basalt_boulder",side*13.47,-12.19,-21]])
	return groups
