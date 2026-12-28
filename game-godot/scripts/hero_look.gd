class_name HeroLook
## Body, face, hair and colours of a hero: what there is to choose, what one begins with, chance.  A look is a plain dictionary, as the server keeps it (HeroLook in engine-backend/models.py):
## {body, face, height, build, sliders, hair, beard, hair_colour, skin, eyes}.  Numbers and names as in workshop-3d/character-creator/creator.js.
const SPECIES := ["human", "elf", "dwarf"]      ## the others keep the figure of their portrait for now
const SKIN := "#d3a585"      ## the skin as it was made; all others are factors of it
const SKINS := {Porcelain = "#ecc9b2", Fair = "#e0b698", Warm = SKIN, Tan = "#bf8c68", Olive = "#ae8560", Bronze = "#9a6a48", Brown = "#7d5238", "Deep brown" = "#603d2a", Ebony = "#46302a", Ashen = "#a9a49c"}
const EYES := {"Dark brown" = "#3c2415", Brown = "#6b4224", Amber = "#a56a22", Hazel = "#7d6a35", Green = "#4f7a45", Blue = "#4577a3", "Ice blue" = "#93b7c9", Gray = "#79858a", Violet = "#6f568f"}
const ELF := {ear_point = 1.0, eye_tilt = .4}      ## every elf has these to begin with
const STARTS := {
	human = {
		male = {face = "male", height = 0.0, build = 0.0, sliders = {}, hair = "swept", beard = "stubble", hair_colour = "#4d3a2f", skin = SKIN, eyes = "#6b4224"},
		female = {face = "female", height = 0.0, build = 0.0, sliders = {}, hair = "ponytail", beard = null, hair_colour = "#7c4a30", skin = SKIN, eyes = "#4f7a45"}},
	elf = {
		male = {face = "male", height = .3, build = -.7, sliders = {face_long = .2, face_full = -.2, age = -1.0, jaw = -.7, brow_ridge = -.7, brow_mild = .5, cheekbones = .5, lips = .3, mouth_mild = .3, nose_wide = -.4, ear_point = 1.0, eye_tilt = .4}, hair = "long", beard = null, hair_colour = "#c6a26c", skin = SKIN, eyes = "#79858a"},
		female = {face = "female", height = 0.0, build = -.55, sliders = {face_full = -.3, cheekbones = .3, ear_point = 1.0, eye_tilt = .4}, hair = "braid", beard = null, hair_colour = "#4d3a2f", skin = SKIN, eyes = "#a56a22"}},
	dwarf = {
		dwarf = {face = "dwarf", height = 0.0, build = 0.0, sliders = {}, hair = "braids", beard = "great", hair_colour = "#93482a", skin = SKIN, eyes = "#4577a3"}}}
const SHAPES := ["small", "tall", "thin", "strong", "small_thin", "small_strong", "tall_thin", "tall_strong"]
static var _card := {}

## What tools/import_bodies.py brought in, or {}: then there are no bodies to choose, and heroes look like their portrait.
static func card() -> Dictionary:
	if _card.is_empty() and FileAccess.file_exists("res://heroes/heroes.json"): _card = JSON.parse_string(FileAccess.get_file_as_string("res://heroes/heroes.json"))
	return _card
static func may(species: String) -> bool: return species in SPECIES and not card().is_empty()
static func bodies(species: String) -> Array: return STARTS[species].keys()
static func start(species: String, body := "") -> Dictionary:
	var all: Dictionary = STARTS[species]
	var b: String = body if all.has(body) else all.keys()[0]
	return {body = b}.merged((all[b] as Dictionary).duplicate(true))

## The same hero with another body.  As long as nothing about the head was chosen, the head of that body comes along.
static func other_body(l: Dictionary, species: String, body: String) -> Dictionary:
	var fresh := start(species, body)
	return fresh if _untouched(l, species) else l.merged({body = body}, true)

static func _untouched(l: Dictionary, species: String) -> bool:
	if not STARTS.has(species) or not STARTS[species].has(l.body): return false
	var was: Dictionary = STARTS[species][l.body]
	return ["face", "sliders", "hair", "beard", "hair_colour", "skin", "eyes"].all(func(k: String) -> bool: return l[k] == was[k])

## Another species: what was chosen stays, as far as the new one has it; elves have pointed ears.
static func other_species(l: Variant, was: String, now: String) -> Variant:
	if not may(now): return null
	if not good(l) or _untouched(l, was): return start(now, l.body if good(l) else "")
	var r: Dictionary = l.duplicate(true)
	if not r.body in bodies(now): r.body = start(now).body
	for k: String in ELF:
		if now == "elf": r.sliders[k] = r.sliders.get(k, ELF[k])
		elif r.sliders.get(k) == ELF[k]: r.sliders.erase(k)
	return r

## Is this a look we can build?  From another version, or a file written by hand, it may not be.
static func good(l: Variant) -> bool:
	if not l is Dictionary or card().is_empty(): return false
	var c := card()
	return c.types.has(l.get("body")) and c.faces.has(l.get("face")) and l.get("height") is float and l.get("build") is float and l.get("sliders") is Dictionary and ["hair_colour", "skin", "eyes"].all(func(k: String) -> bool: return l.get(k) is String and Color.html_is_valid(l[k]))

## The same with only what exists: unknown styles and sliders are left out.
static func clean(l: Dictionary) -> Dictionary:
	var c := card()
	var r := l.duplicate(true)
	for k: String in ["height", "build"]: r[k] = clampf(r[k], -1, 1)
	r.sliders = {}
	for k: String in l.sliders: if c.sliders.has(k) and l.sliders[k]: r.sliders[k] = clampf(l.sliders[k], 0 if c.sliders[k].get("one_way") else -1, 1)
	if not (r.get("hair") is String and c.hair.has(r.hair)): r.hair = null
	if not (r.get("beard") is String and c.beards.has(r.beard) and r.face in c.beards[r.beard].faces): r.beard = null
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
static func centimetres(l: Dictionary) -> int:
	var s := 0.0
	var n := nine(l.height, l.build)
	for k: String in n: s += n[k] * card().types[l.body].sizes[k].height
	return roundi(s)
static func hold(h: float) -> String: return "small" if h < -.5 else "tall" if h > .5 else "normal"

# ---------------------------------------------------------------- colours
## Factors (linear) on the skin as it was made.  Dark ones a little greyer: multiplied with warm skin under warm light they would turn red.
static func tone(skin: String) -> Vector3:
	var a := Color(skin).srgb_to_linear()
	var b := Color(SKIN).srgb_to_linear()
	var f := Vector3(minf(1.7, a.r / b.r), minf(1.7, a.g / b.g), minf(1.7, a.b / b.b))
	var l := .21 * f.x + .72 * f.y + .07 * f.z
	return f + .5 * clampf(1 - l, 0, 1) * (Vector3(l, l, l) - f)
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
		"body": r.merge({height = _round(_bell(1.3)), build = _round(_bell(1.3))}, true)
		"face":
			r.sliders = ELF.duplicate() if species == "elf" else {}
			for k: String in c.sliders: if not c.sliders[k].get("one_way") and not r.sliders.has(k) and randf() < .75:
				var v := _round(_bell(.95))
				if v: r.sliders[k] = v
		"hair": r.hair = null if randf() < .06 else c.hair.keys().pick_random()
		"beard":
			r.beard = c.beards.keys().pick_random() if c.faces[r.face].beards and randf() < (.92 if species == "dwarf" else .1 if species == "elf" else .6) else null
		"colours": r.merge({skin = SKINS.values().slice(0, 9).pick_random(), eyes = EYES.values().slice(0, 8).pick_random(), hair_colour = c.colours.values().pick_random()}, true)
	return r
