class_name Legacy extends Region
## Atacyl's legacy, levels 5 to 8 (LegacyArcWorkspace.tsx): Mara Venn's commission in the castle, the conclave on the bluff with its sun-shutters, the coven in the marsh.
## It begins in the castle and uses three of the castle's places as its own: temple, gate and inn.
const ROOMS := ["loc.bml.gatehouse", "loc.bml.scriptorium", "loc.bml.barracks", "loc.bml.sanctum"]
## How the party stands to the rumor.  The browser version also says what is true about it before the party has found out.
const HEARD := {unheard = "Not heard yet", rumor_heard = "Heard", verified_true = "Confirmed", refuted_false = "Proved false", witnessed = "Seen"}

func tags(r: Dictionary) -> Array: return [["Atacyl’s Legacy", AMBER], ["Rumor 13: " + _heard(r).to_lower(), BLUE]] + ([["Coven ward: " + _ward(r), GREEN]] if r.coven_ward_boon else [])
func chart() -> String: return "Bluff Conclave & Coven Marsh Sanctuary"
func tabs() -> Array: return [["shutters", "Sun-shutters & ward"], ["scrolls", "Temple scrolls"], ["map", "Conclave map"]]
func indoors(r: Dictionary) -> bool: return r.location_id in ROOMS

func groups(r: Dictionary) -> Array:
	var of := func(kinds: Array) -> Array: return r.actions.filter(func(a: Dictionary) -> bool: return a.category in kinds)
	return [["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not a.category in ["shutter", "ward", "combat", "rest", "retreat", "scroll_shop"])], ["Sun-shutters", of.call(["shutter"])], ["Fight", of.call(["ward", "combat"])], ["Rest and retreat", of.call(["rest", "retreat"])], ["Travel routes", r.local_exits], ["Temple scrolls", of.call(["scroll_shop"])]]

func warns(r: Dictionary) -> Array:
	if r.restoration_needed_heroes.is_empty(): return []
	return ["Maximum hit points lost to Life Drain", ", ".join(r.restoration_needed_heroes.map(func(h: Dictionary) -> String: return "%s (−%d)" % [h.name, h.hp_max_reduction])) + ". Restored at the Temple of Thor (120 gp), at the Coven Shrine (60 gp), or by a long rest at the Scholar’s Inn."]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"shutters":
			heading(to, "Skylight sun-shutters")
			for x: Dictionary in r.shutters:
				var v := card(to)
				pair(v, plain(x.location), "Open · sunlight" if x.opened else "Closed · DC %d" % x.dc)
				if x.heroes_on_cooldown: small(v, "Tried already, until a short rest: " + ", ".join(x.heroes_on_cooldown), Color("#D8A689"))
			heading(to, "Coven Marsh-Ward Charm")
			small(card(to), "Parley with Elder Maren Vael at the Coven Shrine to earn an Aura of Life ward for one fight." if not r.coven_ward_boon else "Active for the fight: %s." % plain(r.active_ward_encounter) if r.get("active_ward_encounter") else "Used up." if r.coven_ward_consumed else "Ready. It can be activated before a fight in the conclave.", Color("#CFC2A6"))
			heading(to, "Rumor 13")
			var v := card(to)
			v.add_child(Ui.label(_heard(r), 16, HEAD))
			if r.rumor13_status == "refuted_false": small(v, "Sir Autse Darkheart commands the conclave alone.", Color("#CFC2A6"))
		"scrolls":
			# "Spell Scroll", rules/SRD_CC_v5.2.pdf: only a spell on the reader's own list can be read; the check is for one of a higher level than the reader can cast.
			small(to, "Only a hero with the spell on their class list can read a scroll. If its level is higher than they can cast, they need an ability check, DC 10 + the spell’s level.")
			for x: Dictionary in r.scroll_shop:
				var v := card(to)
				pair(v, x.label, "%s gp · %d in stock" % [Gear.number(x.price_gp), x.stock])
				small(v, "Can read it: " + ", ".join(x.eligible_heroes) if x.eligible_heroes else "Nobody in the party has this spell on their class list.")
		"map":
			map(to, r.map_url, "Map of the conclave and the coven’s marsh", chart())
			heading(to, "Encounters")
			for e: String in r.encounters: pair(card(to), plain(e), HeroDraft.words(r.encounters[e]))

static func _heard(r: Dictionary) -> String: return HEARD.get(r.rumor13_status, HeroDraft.words(r.rumor13_status))
## The server counts the charm as used from the moment it is activated: while it still waits for its fight, it is active.
static func _ward(r: Dictionary) -> String: return "active" if r.get("active_ward_encounter") else "used up" if r.coven_ward_consumed else "ready"
