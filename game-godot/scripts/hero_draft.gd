class_name HeroDraft extends RefCounted
## A hero in the making: what is chosen at first, what changes with another species, class or background, and when the player may go on.
## Line by line from CharacterCreator.tsx, SpellPicker.tsx, ScoreAllocation.tsx and lib/scores.ts, so that both versions send the server the same hero; tests/same_heroes.mjs compares them for all twelve classes.
## All choices, limits, costs and reasons come from the server (/meta/character-options, /meta/spell-options, /characters/preview).
const STEPS := [["name", "Name"], ["species", "Species"], ["look", "Appearance"], ["class", "Class"], ["background", "Background"], ["scores", "Scores"], ["skills", "Skills"], ["equipment", "Equipment"], ["spells", "Spells"], ["confirm", "Confirm"]]
const SHORT := {strength = "STR", dexterity = "DEX", constitution = "CON", intelligence = "INT", wisdom = "WIS", charisma = "CHA"}
const MOST := 20      ## no score gets higher by a background
var options := {}
var draft := fresh()
var step := 0
var spells := {}      ## {key, view}: the spell lists of the server, and for which class and order they are
var spell_key := ""      ## for which class and order the recommendations were taken over

static func fresh() -> Dictionary:
	return {name = "", species_id = "human", lineage = null, size = "medium", background_id = "soldier", background_asi = {mode = "plus2_plus1", plus2 = "strength", plus1 = "constitution"},
		class_id = "fighter", score_method = "point_buy", scores = null, skills = [], class_skills = [], expertise_skills = [], keen_senses_skill = "perception", languages = ["common", "elvish", "dwarvish"],
		class_equipment = "A", background_equipment = "A", cantrips = [], prepared = [], granted_abilities = [], loadout_id = "", divine_order = "", primal_order = "", fighting_style = "", subclass = "", magic_missile_split = false, look = HeroLook.start("human") if HeroLook.may("human") else null}

# ---------------------------------------------------------------- half finished heroes
func keep() -> Dictionary: return {draft = draft, step = step, spell_key = spell_key}

func take_kept(kept: Variant) -> void:
	if not kept is Dictionary or not kept.get("draft") is Dictionary: return
	var d: Dictionary = kept.draft
	if not d.get("name") is String or not d.get("class_id") is String or d.class_id == "" or not d.get("background_asi") is Dictionary or not (kept.get("step") is float or kept.get("step") is int): return
	draft = fresh().merged(d, true)
	if d.has("look") or draft.species_id != "human": draft.look = HeroLook.clean(d.look) if HeroLook.may(draft.species_id) and HeroLook.good(d.get("look")) else HeroLook.start(draft.species_id) if HeroLook.may(draft.species_id) else null
	step = clampi(int(kept.step), 0, STEPS.size() - 1)
	spell_key = kept.spell_key if kept.get("spell_key") is String else ""

# ---------------------------------------------------------------- what the server offers
static func by_id(all: Variant, id: Variant) -> Dictionary:
	if all is Array: for x: Dictionary in all: if x.get("id") == id: return x
	return {}
func species() -> Dictionary: return by_id(options.get("species"), draft.species_id)
func klass() -> Dictionary: return by_id(options.get("classes"), draft.class_id)
func background() -> Dictionary: return by_id(options.get("backgrounds"), draft.background_id)
static func list(d: Dictionary, k: String) -> Array: return d[k] if d.get(k) is Array else []
static func count(d: Dictionary, k: String) -> int: return int(d[k]) if d.get(k) != null else 0
func picks(k: String) -> Array: return list(draft, k)

func patch(update: Dictionary) -> void: draft.merge(update, true)

func take_options(o: Dictionary) -> void:
	options = o
	var k := klass()
	draft.score_method = "point_buy"
	if draft.scores == null and k.get("suggested_scores"): draft.scores = (k.suggested_scores as Dictionary).duplicate()
	if not draft.fighting_style: draft.fighting_style = _style(k)
	if not draft.divine_order: draft.divine_order = _first(k, "divine_orders", "")
	if not draft.primal_order: draft.primal_order = _first(k, "primal_orders", "")

static func _first(d: Dictionary, k: String, without: Variant) -> Variant: return d[k][0].id if list(d, k) else without
static func _style(k: Dictionary) -> String:
	for s: Dictionary in list(k, "fighting_styles"): if s.get("selectable"): return s.id
	return ""

## The class and order whose spells are asked for.
func key() -> String: return "%s:%s:%s" % [draft.class_id, draft.divine_order, draft.primal_order]
func take_spells(for_: String, view: Dictionary) -> void:
	spells = {key = for_, view = view}
	if spell_key == for_: return
	spell_key = for_
	patch(view.recommended.duplicate(true))
func view() -> Dictionary: return spells.view if spells.get("key") == key() else {}

# ---------------------------------------------------------------- one choice changes others
func lineages() -> Array:
	var s := species()
	return list(s, "lineages") if list(s, "lineages") else list(s, "ancestries")

func choose_species(id: String) -> void:
	var s := by_id(options.species, id)
	var first: Variant = _first(s, "lineages", _first(s, "ancestries", null))
	patch({look = HeroLook.other_species(draft.get("look"), draft.species_id, id), species_id = id, lineage = first, size = s.sizes[0] if list(s, "sizes") else "medium", rogue_language = "", expertise_skills = []})

## The first or second language besides Common.
func choose_language(slot: int, id: String) -> void:
	var all: Array = draft.languages.duplicate()
	all[slot] = id
	var more: Variant = draft.get("rogue_language")
	var change := {languages = all}
	if (more if more else "") in all: change.rogue_language = ""
	elif draft.has("rogue_language"): change.rogue_language = more
	patch(change)

func choose_class(id: String) -> void:
	var k := by_id(options.classes, id)
	patch({class_id = id, scores = draft.scores if draft.get("scores_edited") or not k.get("suggested_scores") else (k.suggested_scores as Dictionary).duplicate(), class_skills = [], skills = [], rogue_language = "", expertise_skills = [], class_equipment = "A",
		spellbook = [], cantrips = [], prepared = [], granted_abilities = [], loadout_id = k.default_loadout_id if k.get("default_loadout_id") else "", divine_order = _first(k, "divine_orders", ""), mastery_weapons = null, primal_order = _first(k, "primal_orders", ""),
		fighting_style = _style(k), magic_missile_split = k.get("magic_missile_split") == true})

func masteries() -> Array: return draft.mastery_weapons if draft.get("mastery_weapons") is Array else list(klass(), "mastery_recommended")
func turn_mastery(id: String) -> void: patch({mastery_weapons = turned(masteries(), id)})
static func turned(all: Array, id: String) -> Array: return all.filter(func(x: String) -> bool: return x != id) if id in all else all + [id]

func choose_background(id: String) -> void:
	var b := by_id(options.backgrounds, id)
	patch({background_id = id, class_skills = [], skills = [], expertise_skills = [], background_asi = {mode = "plus2_plus1", plus2 = b.abilities[0], plus1 = b.abilities[1]}, origin_feat = b.feat, magic_initiate = null})

func choose_increases(mode: String) -> void: patch({background_asi = (draft.background_asi as Dictionary).merged({mode = mode}, true)})
## slot: "plus2" or "plus1".  Both never lie on the same ability.
func choose_increase(slot: String, ability: String) -> void:
	var other := "plus1" if slot == "plus2" else "plus2"
	var there: Variant = draft.background_asi.get(other)
	if there == ability: for a: String in background().abilities: if a != ability:
		there = a
		break
	patch({background_asi = (draft.background_asi as Dictionary).merged({slot: ability, other: there}, true)})

func turn_skill(id: String) -> void:
	var next := turned(picks("class_skills"), id)
	var known := next + list(background(), "skills")
	patch({class_skills = next, expertise_skills = picks("expertise_skills").filter(func(x: String) -> bool: return x in known)})

## What a rogue can be an expert in.
func known_skills() -> Array:
	var r := []
	for s: String in picks("class_skills") + list(background(), "skills") + ([draft.keen_senses_skill if draft.get("keen_senses_skill") else "perception"] if draft.species_id == "elf" else []): if not s in r: r.append(s)
	return r

# ---------------------------------------------------------------- scores
func scores() -> Dictionary: return draft.scores if draft.get("scores") is Dictionary else klass().suggested_scores
func cost(score: float) -> Variant: return options.point_buy_costs.get(str(int(score)))
## What the scores cost, or null if one of them cannot be bought.
func spent() -> Variant:
	var sum := 0.0
	if not draft.get("scores") is Dictionary: return null
	for a: String in options.abilities:
		var c: Variant = cost(draft.scores.get(a, -1))
		if c == null: return null
		sum += c
	return sum
func left() -> int: return int(options.point_buy_points - (spent() if spent() != null else 0.0))
func may_change(ability: String, by: int) -> bool:
	var now: Variant = cost(scores()[ability])
	var next: Variant = cost(scores()[ability] + by)
	return now != null and next != null and left() >= next - now
func change_score(ability: String, by: int) -> void: patch({scores = scores().merged({ability: scores()[ability] + by}, true), scores_edited = true})
func reset_scores() -> void: patch({scores = (klass().suggested_scores as Dictionary).duplicate(), scores_edited = true})
func bonus(ability: String) -> int:
	var a: Dictionary = draft.background_asi
	if a.mode == "plus1_all": return 1 if ability in list(background(), "abilities") else 0
	return 2 if a.get("plus2") == ability else 1 if a.get("plus1") == ability else 0
func final_score(ability: String) -> int: return mini(MOST, int(scores()[ability]) + bonus(ability))

# ---------------------------------------------------------------- spells
const LISTS := [["cantrips", "Cantrips", "cantrip_count"], ["spellbook", "Spellbook", "spellbook_count"], ["prepared", "Prepared spells", "prepare_count"]]      ## the other lists of SpellPicker.tsx are for later levels (step 6)

## The lists this class has: [field, title, how many].
func spell_lists() -> Array: return LISTS.map(func(l: Array) -> Array: return [l[0], l[1], count(view(), l[2])]).filter(func(l: Array) -> bool: return l[2] > 0)
func spell_pool(field: String) -> Array:
	var v := view()
	return list(v, "options").filter(func(o: Dictionary) -> bool: return (o.level == 0) == (field == "cantrips") and not (field == "prepared" and o.id in list(v, "always_prepared")))
func turn_spell(field: String, id: String) -> void:
	var out: bool = id in picks(field)
	patch({cantrips = picks("cantrips"), prepared = picks("prepared"), spellbook = picks("spellbook")}.merged({field: turned(picks(field), id)}, true))
	if field == "spellbook" and out: draft.prepared = picks("prepared").filter(func(x: String) -> bool: return x != id)
func use_recommended() -> void: patch(view().recommended.duplicate(true))
func _spells_done() -> bool:
	var v := view()
	return v.size() > 0 and LISTS.all(func(l: Array) -> bool: return picks(l[0]).size() == count(v, l[2])) and count(v, "savant_count") == 0 and list(v, "land_options").is_empty() and list(v, "warrior_options").is_empty()

## The spells of a background: which list, or {} if the background gives none.
func gift() -> Dictionary:
	var of: Variant = {magic_initiate_cleric = "cleric", magic_initiate_druid = "druid", magic_initiate_wizard = "wizard"}.get(background().get("feat"))
	return options.magic_initiate_options[of] if of and options.get("magic_initiate_options") and options.magic_initiate_options.get(of) else {}
func class_spells() -> Array: return picks("cantrips") + picks("prepared") + picks("spellbook") + (list(spells.view, "always_prepared") if spells else [])
func usual_gift() -> Dictionary:
	var g := gift()
	var taken := class_spells()
	var free := func(k: String) -> Array:      # first those that work in a fight
		var all: Array = g[k].filter(func(o: Dictionary) -> bool: return not o.id in taken)
		return (all.filter(func(o: Dictionary) -> bool: return not o.get("limitation")) + all.filter(func(o: Dictionary) -> bool: return true if o.get("limitation") else false)).map(func(o: Dictionary) -> String: return o.id)
	var level_1: Array = free.call("level_1_spells")
	return {spell_list = g.spell_list, ability = g.default_ability, cantrips = free.call("cantrips").slice(0, 2), level_1_spell = level_1[0] if level_1 else ""}
## What is chosen from it, or null.
func gift_now() -> Variant:
	var g := gift()
	if g.is_empty(): return null
	return draft.magic_initiate if draft.get("magic_initiate") is Dictionary and draft.magic_initiate.spell_list == g.spell_list else usual_gift()
func change_gift(update: Dictionary) -> void: patch({magic_initiate = (gift_now() as Dictionary).merged(update, true)})
func _gift_done() -> bool:
	var g: Variant = gift_now()
	if g == null: return true
	var taken := class_spells()
	return g.cantrips.size() == 2 and g.cantrips[0] != g.cantrips[1] and g.level_1_spell != "" and not g.level_1_spell in taken and not g.cantrips.any(func(x: String) -> bool: return x in taken)
func gift_spells() -> Array:
	var g: Variant = gift_now()
	return [] if g == null else (g.cantrips + [g.level_1_spell]).filter(func(x: String) -> bool: return x != "")

# ---------------------------------------------------------------- going on
## What is still missing on this step, "" if nothing is.
func missing() -> String:
	match STEPS[step][0]:
		"name": if draft.name.strip_edges() == "": return "Name is required."
		"background":
			var a: Dictionary = draft.background_asi
			if a.mode != "plus1_all" and (not a.get("plus2") or not a.get("plus1") or a.plus2 == a.plus1): return "Choose two different abilities."
		"scores": if spent() != options.point_buy_points: return "Spend all %d points to continue." % options.point_buy_points
		"skills":
			var most := count(klass(), "skill_count")
			if picks("class_skills") and picks("class_skills").size() != most: return "Choose %d class skills, or clear them all for the default set." % most
			var experts := count(klass(), "expertise_count")
			if picks("expertise_skills") and picks("expertise_skills").size() != experts: return "Choose %d expertise skills, or clear them all." % experts
		"spells":
			if view().is_empty(): return "Loading spell choices…"
			if not _spells_done(): return "Fill every spell list to continue."
			if not _gift_done(): return "Finish %s to continue." % gift().label
	return ""

## What the server gets.
func hero() -> Dictionary: return draft.merged({magic_initiate = gift_now()}, true)

# ---------------------------------------------------------------- names
## "sleight_of_hand" -> "Sleight of Hand"
static func title(id: Variant) -> String: return (" " + words(id) + " ").replace(" Of ", " of ").replace(" And ", " and ").strip_edges()
## "sleight_of_hand" -> "Sleight Of Hand", as the summary of a hero writes it (characterLabel).
static func words(id: Variant) -> String:
	var r := ""
	var inside := false
	for c: String in (id as String).replace("_", " ") if id is String else "":
		r += c if inside else c.to_upper()
		inside = c.to_lower() != c.to_upper() or c.is_valid_int()
	return r
