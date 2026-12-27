class_name Vasan extends Region
## Vasan Raiders & Thingstead, levels 6 to 10 (VasanArcWorkspace.tsx): Ysby, Tavis's Shrine, Kostbera's Hut, Giant-Crab Shoals, Supply Cove, and Egil Longhair's fleet; then Castle Taldane, Daretop, Gamla, and the Thingstead council.
const EGIL := "force.bm.1406.egil_fleet"
const NEUTRAL := ["#5E5245", "#14100D", "#E2D6BC"]
const ROOMS := ["loc.bmv.taldane_hall"]
const TONES := {
	slain = Color("#FCA5A5"),
	passed = Color("#A8A29E"),
	yielded = Color("#6EE7B7"),
	truced = Color("#6EE7B7"),
	sober = Color("#6EE7B7"),
	stabilized = Color("#6EE7B7"),
}

func tags(r: Dictionary) -> Array:
	return [
		["%s · %s" % [r.title, "Part 1 (L6–8)" if r.slice == "slice1" else "Part 2 (L8–10)"], AMBER],
		["Party XP %s · %s gp · Rations %d d" % [Metric.write(r.party_xp), Gear.number(r.party_gp), int(r.rations_days)], NEUTRAL],
	]

func force() -> String: return EGIL
func chart() -> String: return "Eastern Grey Sea & Sheltered Bay"
func tabs() -> Array: return [["politics", "Succession & fleet"], ["factions", "Factions & lore"], ["clocks", "Clocks & chart"]]
func indoors(r: Dictionary) -> bool: return r.location_id in ROOMS
func ending(r: Dictionary) -> Array: return ["", r.ending_text] if r.get("ending_text") and r.ending_text != r.description else []

func groups(r: Dictionary) -> Array:
	var is_rest_or_shop := func(a: Dictionary) -> bool: return a.category in ["rest", "shop"]
	return [
		["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not is_rest_or_shop.call(a))],
		["Coastal charters", r.travel_legs],
		["Rest & provisions", r.actions.filter(is_rest_or_shop)],
	]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"politics":
			_succession(r, to)
			_fleet(r, to)
			var omens: Array = Clicks.list(r, "omens_read")
			if omens:
				small(to, "Kostbera's omens read: " + ", ".join(omens.map(func(o: String) -> String: return o.replace("_", " "))))
		"factions":
			factions(to, r.factions)
			knowledge(to, "Knowledge & rumors", r.knowledge)
		"clocks":
			clocks(to, "Hook-triggered clocks", r.clocks, true)
			map(to, r.map_url, "Vasan coast chart", chart())

func _succession(r: Dictionary, to: VBoxContainer) -> void:
	var v := card(to)
	var outcome: String = r.get("succession_outcome", "unresolved")
	pair(v, "Succession & claimants", "Thingstead undecided" if outcome == "unresolved" else HeroDraft.words(outcome))
	var statuses: Dictionary = r.get("npc_status", {})
	for who: String in statuses:
		var st: String = str(statuses[who])
		var line := Ui.row(8)
		var l := Ui.words(who, 0, 17, Color("#F0E0BC"))
		l.add_theme_font_override("font", Ui.strong())
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		line.add_child(l)
		var n := Ui.label(HeroDraft.words(st), 16, TONES.get(st, Color("#D6D3D1")))
		n.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		line.add_child(n)
		v.add_child(line)
	small(v, "Daretop grain: %s · Royal signet: %s" % [HeroDraft.words(r.get("grain_pledge", "undecided")), HeroDraft.words(r.get("signet_status", "unknown"))])

func _fleet(r: Dictionary, to: VBoxContainer) -> void:
	for f: Dictionary in Clicks.list(r, "large_forces"):
		if f.force_id != EGIL: continue
		var v := card(to)
		v.add_child(Ui.words("1406 Egil's fleet (%d warriors, bounded stages)" % int(f.nominal_force_size), wide - 20, 17, Color("#F0E0BC")))
		var parts: Array[String] = ["Stages %d/3" % f.completed_stages.size(), "Morale disruption %d" % int(f.morale_disruption)]
		if f.get("signal_warned"): parts.append("Coast warned")
		if f.get("resolved"): parts.append((str(f.outcome) if f.get("outcome") else "resolved").replace("_", " "))
		small(v, " · ".join(parts))
