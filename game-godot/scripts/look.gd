class_name Look
## Colours by kind of damage and what a creature leaves on the ground.  Values and order of the rules as in map-visualizer/lib/look.config.ts and combatChoreography.ts.
const DAMAGE := {radiant = "#F0D27A", fire = "#E07A34", cold = "#A3C6D3", necrotic = "#7FA06A", psychic = "#A58BC9", lightning = "#C9D8F0", acid = "#9BB04A", force = "#B9A8E0", poison = "#6F8F3A", thunder = "#8FA3B8", heal = "#8DB07A", reed = "#8A7F57"}
const TORCH := Color("#ff9a4c")
const EMBER := Color("#FF6A1A")
const TEXT := Color("#D9CDB1")
const PALE := Color("#9C8F76")
const HURT := Color("#D0503A")
## Vibrant elemental melee impact VFX tints for magic-weapon hits (Fire, Cold, Lightning, Radiant, Force, Acid, Thunder).
const MELEE_ELEMENT := {
	fire = "#FF5A26",       # Fire orange-red
	cold = "#7AD7F0",       # Cold ice-blue
	lightning = "#4CEEFF",  # Lightning electric-cyan
	radiant = "#F7D56C",    # Radiant gold
	force = "#B68AFF",      # Force violet
	acid = "#5CE06B",       # Acid emerald
	thunder = "#7E8CFF",    # Thunder indigo
}
const _BY := [
	["radiant", ["radiant", "sacred", "guiding", "spirit_guardians", "daylight", "sun_blade", "sun blade", "sunblade", "holy_water", "holy water", "holy_aura", "rod_of_resurrection"]],
	["fire", ["fire", "burn", "flame", "heat", "flame_tongue", "flame tongue", "flametongue", "alchemists_fire", "circlet_of_blasting", "wand_of_fireballs"]],
	["cold", ["cold", "frost", "ice", "sleet", "frost_brand", "frost brand", "frostbrand"]],
	["necrotic", ["necrotic", "chill", "vampiric", "drain"]],
	["lightning", ["lightning", "shock", "javelin_of_lightning", "wand_of_lightning_bolts"]],
	["thunder", ["thunder", "shatter", "thunderous"]],
	["acid", ["acid", "bolzak_acid"]],
	["poison", ["poison", "stinking", "sickness"]],
	["psychic", ["psychic", "mockery", "mind"]],
	["force", ["force", "magic_missile", "eldritch", "energy_bow", "energy bow", "wand_of_magic_missiles", "staff_of_power", "staff_of_striking"]],
	["heal", ["heal", "cure", "second_wind", "lay_on_hands", "potion_healing", "potion_greater_healing", "potion_superior_healing", "potion_supreme_healing", "staff_of_healing", "elixir_of_health", "vitality"]],
	["reed", ["bludgeon"]],
]

## Colours of spells where they strike (ImpactVfx.tsx).
const IMPACT := {
	burning_hands = "#e77e37", thunderwave = "#8ebed6", shatter = "#b1c2d3", acid_splash = "#93b844", faerie_fire = "#b49bdd", flaming_sphere = "#f97316", gust_of_wind = "#7dd3fc", moonbeam = "#e2e8f0", silence = "#a78bfa",
	spike_growth = "#a16207", calm_emotions = "#fcd34d", enlarge_reduce = "#86efac", warding_bond = "#93c5fd", resistance = "#d97706", shillelagh = "#22c55e", true_strike = "#fde047", bane = "#dc2626", divine_favor = "#facc15",
	expeditious_retreat = "#38bdf8", grease = "#78350f", hideous_laughter = "#c084fc", ice_knife = "#67e8f9", longstrider = "#7dd3fc", sanctuary = "#fef08a", darkness = "#4c1d95", darkvision = "#38bdf8", heat_metal = "#ef4444",
	suggestion = "#e879f9", jump = "#34d399", prayer_of_healing = "#86efac", levitate = "#a5b4fc", lands_aid = "#a855f7", wild_companion = "#4ade80", find_familiar = "#93c5fd", goodberry = "#f87171", feather_fall = "#cbd5e1",
	unseen_servant = "#94a3b8", help = "#f59e0b", spirit_guardians = "#fde047", lightning_bolt = "#38bdf8", hypnotic_pattern = "#d946ef", sleet_storm = "#bae6fd", stinking_cloud = "#84cc16", call_lightning = "#60a5fa",
	haste = "#f59e0b", counterspell = "#818cf8", slow = "#94a3b8", dispel_magic = "#c4b5fd", vampiric_touch = "#991b1b", beacon_of_hope = "#fef08a", protection_from_energy = "#2dd4bf", daylight = "#fef9c3", bestow_curse = "#7e22ce",
	find_steed = "#facc15", conjure_animals = "#4ade80", wind_wall = "#bae6fd", blink = "#a5f3fc", plant_growth = "#16a34a", animate_dead = "#6b21a8", magic_circle = "#93c5fd", gaseous_form = "#cbd5e1", remove_curse = "#fde68a",
	major_image = "#c084fc", speak_with_plants = "#86efac", water_breathing = "#38bdf8", water_walk = "#7dd3fc", tongues = "#fbbf24", nondetection = "#94a3b8", meld_into_stone = "#a8a29e", glyph_of_warding = "#f59e0b",
	animate_objects = "#fbbf24", telekinesis = "#38bdf8", freezing_sphere = "#bae6fd", tactical_master = "#f59e0b", tireless = "#34d399", natural_recovery_cast = "#4ade80", sorcery_incarnate = "#c084fc",
	exhale_dragon_breath_acid = "#93b844", exhale_dragon_breath_cold = "#b9e6f2", exhale_dragon_breath_fire = "#e77e37", exhale_dragon_breath_lightning = "#b9b6ff", exhale_dragon_breath_poison = "#a6ba60", abjure_foes = "#facc15",
	divine_intervention = "#fef08a", tireless_temp_hp = "#4ade80", natural_recovery = "#34d399", brutal_strike = "#dc2626", aura_of_life = "#4ade80", death_ward = "#fde68a", freedom_of_movement = "#38bdf8", stoneskin = "#a8a29e",
	arcane_eye = "#818cf8", banishment = "#c084fc", charm_monster = "#f472b6", confusion = "#d946ef", blight = "#65a30d", fire_shield = "#fb923c", ice_storm = "#bae6fd", vitriolic_sphere = "#84cc16", black_tentacles = "#581c87",
	dimension_door = "#60a5fa", greater_invisibility = "#cbd5e1", guardian_of_faith = "#fef08a", phantasmal_killer = "#9333ea", polymorph = "#22c55e", resilient_sphere = "#7dd3fc", wall_of_fire = "#f97316",
	greater_restoration = "#fef9c3", mass_cure_wounds = "#86efac", raise_dead = "#fef08a", dispel_evil_and_good = "#fde047", cloudkill = "#a3e635", cone_of_cold = "#67e8f9", flame_strike = "#fb923c", insect_plague = "#ca8a04",
	contagion = "#65a30d", dominate_person = "#e11d48", hold_monster = "#f59e0b", wall_of_force = "#a5f3fc", legend_lore = "#93c5fd", summon_dragon = "#f97316", tree_stride = "#22c55e", wall_of_stone = "#9ca3af",
	blade_barrier = "#e2e8f0", chain_lightning = "#38bdf8", circle_of_death = "#7e22ce", disintegrate = "#4ade80", harm = "#991b1b", heal = "#fef08a", sunbeam = "#fef9c3", true_seeing = "#fde047", eyebite = "#7e22ce",
	globe_of_invulnerability = "#a5b4fc", irresistible_dance = "#e879f9", wall_of_thorns = "#15803d", eldritch_blast = "#c084fc", hex = "#7e22ce", hellish_rebuke = "#f97316", phantasmal_force = "#d946ef",
	contact_other_plane = "#818cf8", geas = "#eab308", magical_cunning = "#a855f7", pact_of_the_blade = "#c084fc", fiendish_resilience = "#dc2626", martial_arts_strike = "#fbbf24", flurry_of_blows = "#f59e0b",
	patient_defense = "#93c5fd", step_of_the_wind = "#67e8f9", uncanny_metabolism = "#fde047", stunning_strike = "#facc15", wholeness_of_body = "#4ade80", breath_weapon = "#f97316", draconic_flight = "#fb923c",
	stonecunning = "#a8a29e", clouds_jaunt = "#cbd5e1", storms_thunder = "#38bdf8", large_form = "#f59e0b", adrenaline_rush = "#ef4444", spell_scroll = "#fde68a",
	intimidating_presence = "#dc2626", natures_sanctuary = "#4ade80", nature_magician = "#34d399", quivering_palm = "#a855f7", superior_defense = "#38bdf8", holy_nimbus = "#fef08a",
	natures_veil = "#22c55e", dragon_wings = "#ef4444", overchannel = "#60a5fa", merge_with_shadows = "#7c3aed", hurl_through_hell = "#dc2626", stroke_of_luck = "#facc15", blink_steps = "#818cf8",
	finger_of_death = "#4ade80", forcecage = "#67e8f9", etherealness = "#bae6fd", fire_storm = "#f97316", power_word_stun = "#facc15", dominate_monster = "#c084fc",
	befuddlement = "#a855f7", sunburst = "#fef9c3", power_word_heal = "#fde68a", power_word_kill = "#dc2626", wish = "#e0f2fe", weird = "#9333ea",
	foresight = "#fef08a", meteor_swarm = "#fb923c", mass_heal = "#fef9c3",
	arcane_sword = "#38bdf8", conjure_celestial = "#fef08a", delayed_blast_fireball = "#fb923c", divine_word = "#fde047", prismatic_spray = "#e879f9",
	regenerate = "#4ade80", resurrection = "#fef9c3", reverse_gravity = "#818cf8", antimagic_field = "#94a3b8", antipathy_sympathy = "#f472b6",
	earthquake = "#d97706", glibness = "#facc15", holy_aura = "#fef08a", incendiary_cloud = "#f97316", maze = "#a855f7", mind_blank = "#67e8f9",
	tsunami = "#0284c7", prismatic_wall = "#f472b6", storm_of_vengeance = "#38bdf8", time_stop = "#e0f2fe", true_resurrection = "#fef9c3",
	flame_tongue_longsword = "#ff5a26", flame_tongue_greatsword = "#ff5a26", frost_brand_longsword = "#7ad7f0", frost_brand_greatsword = "#7ad7f0",
	sun_blade = "#f7d56c", energy_bow = "#b68aff", javelin_of_lightning = "#4ceeff", thunderous_greatclub = "#7e8cff",
	wand_of_fireballs = "#ff5a26", wand_of_lightning_bolts = "#4ceeff", wand_of_magic_missiles = "#b68aff", wand_of_web = "#cbd5e1",
	staff_of_healing = "#86efac", staff_of_power = "#b68aff", staff_of_striking = "#b68aff", rod_of_resurrection = "#f7d56c",
	circlet_of_blasting = "#ff5a26", potion_greater_healing = "#86efac", potion_superior_healing = "#86efac", potion_supreme_healing = "#86efac",
	elixir_of_health = "#86efac", alchemists_fire = "#ff5a26", holy_water = "#f7d56c"}
const STYLE := {column = "#c9a227", heal = "#86efac", buff = "#eab308", sound = "#94a3b8"}
static func impact(asset: Variant, style: String) -> Color: return Color(IMPACT.get(asset, STYLE.get(style, STYLE.sound)))

static func text(v: Variant) -> String: return (v as String).to_lower() if v is String else ""
static func kind_of_damage(damage: Variant, ability: Variant = "") -> String:
	for s: String in [text(damage), text(ability)]:
		if s == "": continue
		for r: Array in _BY: for w: String in r[1]: if w in s: return r[0]
	return ""
static func damage(type: Variant, ability: Variant = "") -> Color:
	var k := kind_of_damage(type, ability)
	if MELEE_ELEMENT.has(k): return Color(MELEE_ELEMENT[k])
	return Color(DAMAGE[k]) if k else TEXT

## Detects the elemental melee damage kind (fire/cold/lightning/radiant/force/acid/thunder) from playback or recent combat log lines.
static func elemental_melee_kind(pb: Dictionary, combat_log: Array = []) -> String:
	var direct := kind_of_damage(pb.get("damage_type"), pb.get("ability_id"))
	if MELEE_ELEMENT.has(direct): return direct
	var atk := kind_of_damage(pb.get("attack_name"), "")
	if MELEE_ELEMENT.has(atk): return atk
	var results: Variant = pb.get("target_results")
	if results is Array:
		for h: Variant in results:
			if h is Dictionary:
				var tk := kind_of_damage(h.get("damage_type"), "")
				if MELEE_ELEMENT.has(tk): return tk
	if not combat_log.is_empty():
		var atk_name := text(pb.get("attack_name"))
		var start := maxi(0, combat_log.size() - 8)
		for i in range(combat_log.size() - 1, start - 1, -1):
			var row: Variant = combat_log[i]
			if not row is Dictionary: continue
			var line := text(row.get("text"))
			if line == "": continue
			if not ("extra " in line or (atk_name != "" and atk_name in line)): continue
			for elem: String in ["fire", "cold", "lightning", "radiant", "force", "acid", "thunder"]:
				if ("extra " + elem in line) or (elem + " damage" in line):
					return elem
	return ""

## Returns the elemental melee impact VFX tint color for a magic-weapon hit, or Color.TRANSPARENT for non-elemental hits.
static func elemental_melee_tint(pb: Dictionary, combat_log: Array = []) -> Color:
	var k := elemental_melee_kind(pb, combat_log)
	return Color(MELEE_ELEMENT[k]) if MELEE_ELEMENT.has(k) else Color.TRANSPARENT

## Resolves the best combat impact tint for a playback step, preferring elemental melee magic-weapon hits when present.
static func damage_for_playback(pb: Dictionary, combat_log: Array = []) -> Color:
	var tint := elemental_melee_tint(pb, combat_log)
	if tint.a > 0.0: return tint
	return damage(pb.get("damage_type"), pb.get("ability_id"))

## blood, bone, ichor, debris or ash
static func trace(creature: Variant, kind: String) -> String:
	var c := text(creature)
	if "specter" in kind: return "ash"
	if c == "undead" or ["skeleton", "wight", "zombie", "ghoul"].any(func(x: String) -> bool: return x in kind): return "bone"
	if "spider" in kind or c in ["monstrosity", "ooze"]: return "ichor"
	if c in ["object", "construct"] or kind in ["authored_object", "monster_web"] or "awakened_tree" in kind: return "debris"
	return "blood"

static func lit(u: Dictionary) -> bool:
	var l: Variant = u.get("carried_light")
	return l is Dictionary and not l.is_empty() and l.get("lit", true)
static func effect(u: Dictionary, id: String) -> Dictionary:      ## a spell that works on this unit; "Concentrating: ..." is only a note about its caster
	for e: Dictionary in u.get("effects", []) if u.get("effects") is Array else []:
		if e.get("id") == id and not text(e.get("label")).begins_with("concentrating"): return e
	return {}
