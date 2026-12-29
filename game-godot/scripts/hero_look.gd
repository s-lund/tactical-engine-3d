class_name HeroLook
## Body, face, hair and colours of a hero: what there is to choose, what one begins with, chance.  A look is a plain dictionary, as the server keeps it (HeroLook in engine-backend/models.py):
## {body, face, height, build, sliders, hair, beard, hair_colour, skin, eyes}.  Numbers and names as in workshop-3d/character-creator/creator.js.
const SPECIES := ["human", "elf", "dwarf", "goliath", "orc", "tiefling"]      ## species with 3D playable bodies; the others keep the figure of their portrait
const BODY_NAMES := {male = "Male", female = "Female", dwarf = "Dwarf"}
const SKIN := "#d3a585"      ## the skin as it was made; all others are factors of it
const SKINS := {Porcelain = "#ecc9b2", Fair = "#e0b698", Warm = SKIN, Tan = "#bf8c68", Olive = "#ae8560", Bronze = "#9a6a48", Brown = "#7d5238", "Deep brown" = "#603d2a", Ebony = "#46302a", Ashen = "#a9a49c"}
const GOLIATH_SKINS := {Granite = "#7d8388", Slate = "#69747e", Frost = "#8fa4b2", "Cloud Ash" = "#b4bac0", Obsidian = "#4b4e54", Basalt = "#5a5652", "Ochre Stone" = "#8c7a64", "Ember Ash" = "#6e5650"}
const ORC_SKINS := {Moss = "#5c6e4e", Olive = "#6d7a52", Sage = "#72806a", "Slate Green" = "#5a6e5c", Pine = "#475842", "Ash Gray" = "#787a74", Umber = "#6b5b4a", Ochre = "#857450"}
const TIEFLING_SKINS := {Crimson = "#9e2b2b", Burgundy = "#732630", Russet = "#9c4a36", Plum = "#6a3e63", "Dusk Violet" = "#5a4a6e", Charcoal = "#4c4a4e", Obsidian = "#36343a", Ash = "#9a9490", Bronze = "#9a6a48", Warm = SKIN}
const HORN_COLOURS := {Obsidian = "#2c2a2e", Charcoal = "#4a4644", "Dark Horn" = "#5c483c", Bone = "#b8aa94", "Crimson Dark" = "#632626", Bronze = "#7a5a42"}
const MARKING_COLOURS := {Chalk = "#c8ccd0", Charcoal = "#2c2e32", "Slate Blue" = "#4d6b80", Ochre = "#9c7a48", Ember = "#9e4a32", "Frost White" = "#dce8f0", Moss = "#526450"}
const SCAR_COLOURS := {"Pale Scar" = "#9a8678", "Old Scar" = "#7c685c", "Reddened" = "#8c5246", "Darkened" = "#3c342e"}
const EYES := {"Dark brown" = "#3c2415", Brown = "#6b4224", Amber = "#a56a22", Hazel = "#7d6a35", Green = "#4f7a45", Blue = "#4577a3", "Ice blue" = "#93b7c9", Gray = "#79858a", Violet = "#6f568f"}
const ORC_EYES := {Amber = "#a56a22", Ochre = "#b88832", "Rust Red" = "#9c3a28", Gold = "#c89b32", "Dark brown" = "#3c2415", Hazel = "#7d6a35", Gray = "#79858a"}
const SOLID_EYES := {Gold = "#d4a63a", Black = "#1a181a", White = "#d8d6d0", Silver = "#aeb8c2", Red = "#b82e28", Amber = "#c87a24", Violet = "#7c52a8"}
const ELF := {ear_point = 1.0, eye_tilt = .4}      ## every elf has these to begin with
const GOLIATH_SLIDERS := {brow_ridge = .45, jaw = .5, cheekbones = .4, chin_out = .25}
const ORC_SLIDERS := {brow_ridge = .65, brow_mild = -.45, jaw = .6, underbite = .65, nose_wide = .45, nose_flat = .45, ear_point = .45}
const TIEFLING_SLIDERS := {ear_point = .65, eye_tilt = .35}
const STARTS := {
	human = {
		male = {face = "male", height = 0.0, build = 0.0, sliders = {}, hair = "swept", beard = "stubble", hair_colour = "#4d3a2f", skin = SKIN, eyes = "#6b4224"},
		female = {face = "female", height = 0.0, build = 0.0, sliders = {}, hair = "ponytail", beard = null, hair_colour = "#7c4a30", skin = SKIN, eyes = "#4f7a45"}},
	elf = {
		male = {face = "male", height = .3, build = -.7, sliders = {face_long = .2, face_full = -.2, age = -1.0, jaw = -.7, brow_ridge = -.7, brow_mild = .5, cheekbones = .5, lips = .3, mouth_mild = .3, nose_wide = -.4, ear_point = 1.0, eye_tilt = .4}, hair = "long", beard = null, hair_colour = "#c6a26c", skin = SKIN, eyes = "#79858a"},
		female = {face = "female", height = 0.0, build = -.55, sliders = {face_full = -.3, cheekbones = .3, ear_point = 1.0, eye_tilt = .4}, hair = "braid", beard = null, hair_colour = "#4d3a2f", skin = SKIN, eyes = "#a56a22"}},
	dwarf = {
		dwarf = {face = "dwarf", height = 0.0, build = 0.0, sliders = {}, hair = "braids", beard = "great", hair_colour = "#93482a", skin = SKIN, eyes = "#4577a3"}},
	# Character Origins -> Character Species -> Goliath (rules/SRD_CC_v5.2.pdf, pp. 85-86): Medium (~7-8 ft), Giant Ancestry.
	goliath = {
		male = {face = "male", height = .45, build = .65, sliders = {brow_ridge = .45, jaw = .5, cheekbones = .4, chin_out = .25}, hair = null, beard = null, hair_colour = "#35302e", skin = "#7d8388", eyes = "#79858a", markings = "lithic_bands", marking_colour = "#2c2e32"},
		female = {face = "female", height = .55, build = .65, sliders = {brow_ridge = .35, jaw = .35, cheekbones = .45, chin_out = .2}, hair = null, beard = null, hair_colour = "#35302e", skin = "#7d8388", eyes = "#79858a", markings = "lithic_bands", marking_colour = "#2c2e32"}},
	# Character Origins -> Character Species -> Orc (rules/SRD_CC_v5.2.pdf, p. 86): Medium (~6-7 ft).
	orc = {
		male = {face = "male", height = .35, build = .55, sliders = {brow_ridge = .65, brow_mild = -.45, jaw = .6, underbite = .65, nose_wide = .45, nose_flat = .45, ear_point = .45}, hair = "undercut", beard = "stubble", hair_colour = "#35302e", skin = "#5c6e4e", eyes = "#a56a22", tusks = "prominent"},
		female = {face = "female", height = .35, build = .55, sliders = {brow_ridge = .55, brow_mild = -.35, jaw = .5, underbite = .55, nose_wide = .40, nose_flat = .40, ear_point = .45}, hair = "braids", beard = null, hair_colour = "#35302e", skin = "#6d7a52", eyes = "#a56a22", tusks = "prominent"}},
	# Character Origins -> Character Species -> Tiefling (rules/SRD_CC_v5.2.pdf, p. 86): Medium or Small, Fiendish Legacy (no tails).
	tiefling = {
		male = {face = "male", height = 0.0, build = -.15, sliders = {ear_point = .65, eye_tilt = .35}, hair = "swept", beard = null, hair_colour = "#35302e", skin = "#9e2b2b", eyes = "#d4a63a", horns = "swept_back", horn_colour = "#2c2a2e", eye_style = "solid"},
		female = {face = "female", height = 0.0, build = -.15, sliders = {ear_point = .65, eye_tilt = .35}, hair = "parted", beard = null, hair_colour = "#35302e", skin = "#9e2b2b", eyes = "#d4a63a", horns = "swept_back", horn_colour = "#2c2a2e", eye_style = "solid"}}}
const LINEAGE_STARTS := {
	goliath = {
		stone = {skin = "#7d8388", markings = "lithic_bands", marking_colour = "#2c2e32"},
		frost = {skin = "#8fa4b2", markings = "frost_shards", marking_colour = "#dce8f0"},
		fire  = {skin = "#6e5650", markings = "ember_veins",  marking_colour = "#9e4a32"},
		storm = {skin = "#69747e", markings = "storm_arcs",   marking_colour = "#dce8f0"},
		cloud = {skin = "#b4bac0", markings = "cloud_swirls", marking_colour = "#4d6b80"},
		hill  = {skin = "#8c7a64", markings = "hill_stripes", marking_colour = "#2c2e32"},
	},
	tiefling = {
		infernal = {skin = "#9e2b2b", horns = "swept_back", horn_colour = "#2c2a2e", eyes = "#d4a63a", eye_style = "solid", sliders = {ear_point = .65, eye_tilt = .35}},
		abyssal  = {skin = "#4c4a4e", horns = "wide_bull",  horn_colour = "#5c483c", eyes = "#b82e28", eye_style = "solid", sliders = {ear_point = .65, eye_tilt = .35, brow_ridge = .3}},
		chthonic = {skin = "#6a3e63", horns = "ram_curled", horn_colour = "#b8aa94", eyes = "#aeb8c2", eye_style = "solid", sliders = {ear_point = .65, eye_tilt = .35, face_full = -.25}},
	}}
const OPT_NAMES := ["markings", "tusks", "horns", "eye_style"]
const OPT_COLOURS := ["marking_colour", "horn_colour"]
const SHAPES := ["small", "tall", "thin", "strong", "small_thin", "small_strong", "tall_thin", "tall_strong"]
static var _card := {}

## What tools/import_bodies.py brought in, or {}: then there are no bodies to choose, and heroes look like their portrait.
static func card() -> Dictionary:
	if _card.is_empty() and FileAccess.file_exists("res://heroes/heroes.json"): _card = JSON.parse_string(FileAccess.get_file_as_string("res://heroes/heroes.json"))
	return _card
static func may(species: String) -> bool: return species in SPECIES and not card().is_empty()
static func bodies(species: String) -> Array: return STARTS[species].keys()

# Character Origins -> Character Species (rules/SRD_CC_v5.2.pdf, pp. 85-86):
# Goliath Medium ~7-8 ft (1.16x body, 0.93x head), Orc Medium ~6-7 ft (1.05x body),
# Tiefling Medium ~4-7 ft (1.0x) or Small ~3-4 ft (0.72x body, 1.10x head).
static func scale_of(species: String, size := "medium") -> float:
	match species:
		"goliath": return 1.16
		"orc": return 1.05
		"tiefling": return 0.72 if size == "small" else 1.0
	return 1.0

static func head_scale_of(species: String, size := "medium") -> float:
	if species == "goliath": return 0.93
	if species == "tiefling" and size == "small": return 1.10
	return 1.0

static func skin_desat(species: String) -> float:
	match species:
		"goliath": return 0.85
		"orc": return 0.80
		"tiefling": return 0.85
	return 0.0

static func has_tusks(species: String) -> bool: return species == "orc"
static func has_horns(species: String) -> bool: return species == "tiefling"

static func markings_for(species: String) -> Array:
	var out := []
	var all: Dictionary = card().get("markings", {})
	for k: String in all:
		var sp: Array = all[k].get("species", [])
		if sp.is_empty() or species in sp: out.append(k)
	return out

static func skins_for(species: String) -> Dictionary:
	if species == "goliath": return GOLIATH_SKINS
	if species == "orc": return ORC_SKINS
	if species == "tiefling": return TIEFLING_SKINS
	return SKINS

static func eyes_for(species: String, solid := false) -> Dictionary:
	if species == "tiefling" and solid: return SOLID_EYES
	if species == "orc": return ORC_EYES
	return EYES

static func marking_colours_for(species: String) -> Dictionary: return SCAR_COLOURS if species == "orc" else MARKING_COLOURS

static func base_sliders(species: String) -> Dictionary:
	if species == "elf": return ELF.duplicate()
	if species == "goliath": return GOLIATH_SLIDERS.duplicate()
	if species == "orc": return ORC_SLIDERS.duplicate()
	if species == "tiefling": return TIEFLING_SLIDERS.duplicate()
	return {}

static func start(species: String, body := "", lineage: Variant = null) -> Dictionary:
	var all: Dictionary = STARTS[species]
	var b: String = body if all.has(body) else all.keys()[0]
	var r: Dictionary = {body = b}.merged((all[b] as Dictionary).duplicate(true))
	if lineage is String and LINEAGE_STARTS.get(species, {}).has(lineage):
		var extra: Dictionary = LINEAGE_STARTS[species][lineage]
		for k: String in extra:
			if k == "sliders": r.sliders = (r.sliders as Dictionary).merged(extra.sliders, true)
			else: r[k] = extra[k]
	return r

## The same hero with another body.  As long as nothing about the head was chosen, the head of that body comes along.
static func other_body(l: Dictionary, species: String, body: String, lineage: Variant = null) -> Dictionary:
	var fresh := start(species, body, lineage)
	return fresh if _untouched(l, species, lineage) else l.merged({body = body}, true)

static func _untouched(l: Dictionary, species: String, lineage: Variant = null) -> bool:
	if not STARTS.has(species) or not STARTS[species].has(l.body): return false
	var was := start(species, l.body, lineage)
	for k: String in ["face", "sliders", "hair", "beard", "hair_colour", "skin", "eyes"] + OPT_NAMES + OPT_COLOURS:
		if l.get(k) != was.get(k): return false
	return true

## Another species: what was chosen stays, as far as the new one has it; species-only traits clear cleanly.
static func other_species(l: Variant, was: String, now: String, old_lineage: Variant = null, new_lineage: Variant = null) -> Variant:
	if not may(now): return null
	if not good(l) or _untouched(l, was, old_lineage): return start(now, l.body if good(l) else "", new_lineage)
	var r: Dictionary = l.duplicate(true)
	if not r.body in bodies(now): r.body = start(now, "", new_lineage).body
	for k: String in ELF:
		if now == "elf": r.sliders[k] = r.sliders.get(k, ELF[k])
		elif r.sliders.get(k) == ELF[k]: r.sliders.erase(k)
	if not has_tusks(now): r.erase("tusks")
	elif not r.has("tusks"): r.tusks = "prominent"
	if not has_horns(now):
		r.erase("horns")
		r.erase("horn_colour")
	elif not r.has("horns"):
		r.horns = "swept_back"
		r.horn_colour = "#2c2a2e"
	if now != "tiefling": r.erase("eye_style")
	elif not r.has("eye_style"): r.eye_style = "solid"
	if r.get("markings") is String and not r.markings in markings_for(now):
		r.erase("markings")
		r.erase("marking_colour")
	return r

## Another ancestry or fiendish legacy: updates defaults while untouched, keeps custom player edits.
static func other_lineage(l: Variant, species: String, old_lineage: Variant, new_lineage: Variant) -> Variant:
	if not may(species) or not good(l): return l
	if _untouched(l, species, old_lineage): return start(species, l.body, new_lineage)
	return l

## Medium <-> Small size change (Tiefling): look fields stay unchanged; HeroShape/HeroModel scale by size.
static func other_size(l: Variant, _species: String, _size: String) -> Variant: return l

## Is this a look we can build?  From another version, or a file written by hand, it may not be.
static func good(l: Variant) -> bool:
	if not l is Dictionary or card().is_empty(): return false
	var c := card()
	if not (c.types.has(l.get("body")) and c.faces.has(l.get("face")) and l.get("height") is float and l.get("build") is float and l.get("sliders") is Dictionary and ["hair_colour", "skin", "eyes"].all(func(k: String) -> bool: return l.get(k) is String and Color.html_is_valid(l[k]))): return false
	for k: String in OPT_NAMES:
		var v: Variant = l.get(k)
		if v != null and not (v is String and v != ""): return false
	for k: String in OPT_COLOURS:
		var v: Variant = l.get(k)
		if v != null and not (v is String and Color.html_is_valid(v)): return false
	return true

## The same with only what exists: unknown styles and sliders are left out, and unset optional keys stay omitted.
static func clean(l: Dictionary) -> Dictionary:
	var c := card()
	var r := l.duplicate(true)
	for k: String in ["height", "build"]: r[k] = clampf(r[k], -1, 1)
	r.sliders = {}
	for k: String in l.sliders: if c.sliders.has(k) and l.sliders[k]: r.sliders[k] = clampf(l.sliders[k], 0 if c.sliders[k].get("one_way") else -1, 1)
	if not (r.get("hair") is String and c.hair.has(r.hair)): r.hair = null
	if not (r.get("beard") is String and c.beards.has(r.beard) and r.face in c.beards[r.beard].faces): r.beard = null
	if r.get("markings") is String and c.get("markings", {}).has(r.markings):
		if not (r.get("marking_colour") is String and Color.html_is_valid(r.marking_colour)): r.marking_colour = "#2c2e32"
	else:
		r.erase("markings")
		r.erase("marking_colour")
	if not (r.get("tusks") is String and c.get("attachments", {}).get("tusks", {}).has(r.tusks)): r.erase("tusks")
	if r.get("horns") is String and c.get("attachments", {}).get("horns", {}).has(r.horns):
		if not (r.get("horn_colour") is String and Color.html_is_valid(r.horn_colour)): r.horn_colour = "#2c2a2e"
	else:
		r.erase("horns")
		r.erase("horn_colour")
	if r.get("eye_style") != "solid": r.erase("eye_style")
	return r

# ---------------------------------------------------------------- height and build
## How much each shape key counts at this place on the two dials.
static func weights(h: float, b: float) -> Dictionary:
	var w := {small = maxf(-h, 0), tall = maxf(h, 0), thin = maxf(-b, 0), strong = maxf(b, 0)}
	for x: String in ["small", "tall"]: for y: String in ["thin", "strong"]: w[x + "_" + y] = w[x] * w[y]
	return w
## How much each of the nine measured bodies of a type counts.
static func nine(h: float, b: float) -> Dictionary:
	var r := {}
	var H := {small = maxf(-h, 0), normal = 1 - absf(h), tall = maxf(h, 0)}
	var B := {thin = maxf(-b, 0), normal = 1 - absf(b), strong = maxf(b, 0)}
	for x: String in H: for y: String in B: if H[x] * B[y] > 0: r[x + "_" + y] = H[x] * B[y]
	return r
static func centimetres(l: Dictionary, species := "human", size := "medium") -> int:
	var s := 0.0
	var n := nine(l.height, l.build)
	for k: String in n: s += n[k] * card().types[l.body].sizes[k].height
	return roundi(s * scale_of(species, size))
static func hold(h: float) -> String: return "small" if h < -.5 else "tall" if h > .5 else "normal"

# ---------------------------------------------------------------- colours
## Factors (linear) on the skin as it was made.  Dark ones a little greyer: multiplied with warm skin under warm light they would turn red.
static func tone(skin: String) -> Vector3:
	var a := Color(skin).srgb_to_linear()
	var b := Color(SKIN).srgb_to_linear()
	var f := Vector3(minf(1.7, a.r / b.r), minf(1.7, a.g / b.g), minf(1.7, a.b / b.b))
	var l := .21 * f.x + .72 * f.y + .07 * f.z
	return f + .5 * clampf(1 - l, 0, 1) * (Vector3(l, l, l) - f)

## Species-aware skin factor: identical to tone() when skin_desat == 0.0, otherwise luminance-normalized against the desaturated face base so cool/olive/crimson hues never clamp or drift warm.
static func tone_for(skin: String, species: String, base_rgb: Vector3) -> Vector3:
	var d := skin_desat(species)
	if d <= 0.0: return tone(skin)
	var a := Color(skin).srgb_to_linear()
	var ref := Color(SKIN).srgb_to_linear()
	var luma_ref := 0.2126 * ref.r + 0.7152 * ref.g + 0.0722 * ref.b
	var luma_mean := 0.2126 * base_rgb.x + 0.7152 * base_rgb.y + 0.0722 * base_rgb.z
	var base_head := base_rgb.lerp(Vector3.ONE * luma_mean, d)
	var desired := Vector3(a.r, a.g, a.b) * (luma_mean / maxf(luma_ref, 0.001))
	return Vector3(
		clampf(desired.x / maxf(base_head.x, 0.001), 0.0, 2.5),
		clampf(desired.y / maxf(base_head.y, 0.001), 0.0, 2.5),
		clampf(desired.z / maxf(base_head.z, 0.001), 0.0, 2.5),
	)

static func named(all: Dictionary, colour: String) -> String:
	var k: Variant = all.find_key(colour)
	return str(k) if k != null else "Own color"

# ---------------------------------------------------------------- chance
static func _bell(wide: float) -> float: return clampf((randf() + randf() + randf() - 1.5) * wide, -1, 1)
static func _round(x: float) -> float: return roundf(x * 50) / 50
## Rolls one part anew: "body", "face", "hair", "beard" or "colours".
static func chance(l: Dictionary, part: String, species: String) -> Dictionary:
	var c := card()
	var r := l.duplicate(true)
	match part:
		"body":
			var h := _round(_bell(1.3))
			var b := _round(_bell(1.3))
			if species == "goliath":
				h = _round(clampf(0.35 + _bell(0.9), -0.4, 1.0))
				b = _round(clampf(0.45 + _bell(0.9), -0.2, 1.0))
			elif species == "orc":
				h = _round(clampf(0.25 + _bell(0.9), -0.5, 1.0))
				b = _round(clampf(0.40 + _bell(0.9), -0.2, 1.0))
			r.merge({height = h, build = b}, true)
		"face":
			r.sliders = base_sliders(species)
			for k: String in c.sliders: if not c.sliders[k].get("one_way") and not r.sliders.has(k) and randf() < .75:
				var v := _round(_bell(.95))
				if v: r.sliders[k] = v
			if has_tusks(species):
				var tk: Array = c.get("attachments", {}).get("tusks", {}).keys()
				if not tk.is_empty(): r.tusks = tk.pick_random()
			if has_horns(species):
				var hr: Array = c.get("attachments", {}).get("horns", {}).keys()
				if not hr.is_empty():
					r.horns = hr.pick_random()
					if not r.has("horn_colour"): r.horn_colour = HORN_COLOURS.values().pick_random()
			var mks := markings_for(species)
			if not mks.is_empty():
				if species == "goliath":
					if randf() < .15:
						r.erase("markings")
						r.erase("marking_colour")
					else:
						r.markings = mks.pick_random()
						if not r.has("marking_colour"): r.marking_colour = MARKING_COLOURS.values().pick_random()
				elif species == "orc":
					if randf() < .55:
						r.erase("markings")
						r.erase("marking_colour")
					else:
						r.markings = mks.pick_random()
						r.marking_colour = SCAR_COLOURS.values().pick_random()
		"hair":
			var bald_p := .60 if species == "goliath" else .06
			r.hair = null if randf() < bald_p else c.hair.keys().pick_random()
		"beard":
			var beard_p := .92 if species == "dwarf" else .1 if species == "elf" else .25 if species == "goliath" else .6
			r.beard = c.beards.keys().pick_random() if c.faces[r.face].beards and randf() < beard_p else null
		"colours":
			var skins := skins_for(species).values()
			var skin_pool := skins.slice(0, 9) if species in ["human", "elf", "dwarf"] else skins
			if species == "tiefling":
				if randf() < .82: r.eye_style = "solid"
				else: r.erase("eye_style")
			var eyes_pool := eyes_for(species, r.get("eye_style") == "solid").values()
			if species in ["human", "elf", "dwarf"]: eyes_pool = eyes_pool.slice(0, 8)
			r.merge({skin = skin_pool.pick_random(), eyes = eyes_pool.pick_random(), hair_colour = c.colours.values().pick_random()}, true)
			if r.get("markings") is String: r.marking_colour = marking_colours_for(species).values().pick_random()
			if r.get("horns") is String: r.horn_colour = HORN_COLOURS.values().pick_random()
	return r
