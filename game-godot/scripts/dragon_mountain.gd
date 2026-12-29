class_name DragonMountain extends Region
## Dragon Alliances & the Mountain, levels 10 to 12 (DragonMountainArcWorkspace.tsx): Ethanfeld Trailhead, Scytheback's Ruined Settlement & Silver Mines, and Dragonbone Caverns; then Naomi's Island, The Mountain That Fell's Cliff Perimeter & Flyer Slopes, and the Wizard's Southwest Isle & Brass Observatory.
const ORANGE := ["#C2622E", "#33180A", "#FFD6B8"]
const INDIGO := ["#5C5FA8", "#171738", "#D2D6FF"]
const RED := ["#B53333", "#321010", "#FECACA"]
const NEUTRAL := ["#5E5245", "#14100D", "#E2D6BC"]
const ROOMS := ["loc.bmdm.scytheback_caverns_2105"]
const SITES := {
	"1506_ethanfeld" = "1506 Ethanfeld",
	"1902_silver_mines" = "1902 Silver Mines",
	"2105_scytheback" = "2105 Scytheback",
	"1307_naomi_island" = "1307 Naomi's Island",
	"1309_slopes_viz" = "1309 Slopes & Viz",
	"1309_wizards_isle" = "1309 Wizard's Isle",
}
const STATUSES := {
	unresolved = "Unresolved",
	briefed = "Briefed",
	slice1_reported = "Part 1 Reported",
	debriefed = "Chronicle Sealed",
	stealth_reclaimed = "Stealth Reclaimed",
	combat_reclaimed = "Cleared in Battle",
	raven_pact_broken = "Raven Pact Broken",
	raven_pact_disrupted = "Raven Pact Severed",
	staging = "Staging Base",
	tribute_parley = "Northern Truce",
	young_dragon_slain = "Sub-Adult Slain",
	dakack_slain = "Dakack Slain",
	scytheback_slain = "Scytheback Slain",
	parley_accord = "Parley Accord",
	combat_cleared = "Cleared in Battle",
	perimeter_unscaled = "Cliff Unscaled",
	stealth_harvested = "Viz Harvested",
	escort_accord = "Escort Accord",
	defiance_victory = "Observatory Taken",
}

func tags(r: Dictionary) -> Array:
	var all: Array = [
		["%s · Part %s · Hex %s" % [r.title, (r.slice as String).right(1), r.hex_code], AMBER],
		["%s gp · %s XP" % [Metric.write(r.party_gp), Metric.write(r.party_xp)], ["#5E5245", "#14100D", "#F0D49A"]],
		["Rations: %dd · Viz: %d" % [int(r.rations_days), int(r.viz_collected)], NEUTRAL],
	]
	if r.get("fire_resistance_armed"): all.append(["Fire Resistance Armed", ORANGE])
	if r.get("anchor_bolts_armed"): all.append(["Silvered Anchor-Bolts (+1 Atk)", INDIGO])
	if r.get("dragon_scale_ward_owned"): all.append(["Dragon-Scale Ward", RED])
	if r.get("naomi_tide_chart_owned"): all.append(["Naomi's 1309 Tide-Chart", GREEN])
	if r.get("slopes_1309_ascended"): all.append(["1309 Cliff Anchored (%s)" % (r.slopes_1309_ascent_method as String).replace("_", " "), BLUE])
	return all

func chart() -> String: return "Dragonbone Peaks & Smoking Bay"
func tabs() -> Array: return [["sites", "Sites & gear"], ["factions", "Factions & lore"], ["clocks", "Clocks & map"]]
func indoors(r: Dictionary) -> bool: return r.location_id in ROOMS
func ending(r: Dictionary) -> Array: return ["Dragonbone & Mountain Chronicle Sealed", r.ending_text] if r.get("ending_text") else []

func groups(r: Dictionary) -> Array:
	var of := func(kind: String) -> Array: return r.actions.filter(func(a: Dictionary) -> bool: return a.category == kind)
	return [
		["Tactical preparation", of.call("prep")],
		["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not a.category in ["prep", "supply", "rest"])],
		["Ethanfeld outfitter & supplies", of.call("supply")],
		["Dragonbone & Smoking Bay routes", r.travel_legs],
		["Rest", of.call("rest")],
	]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"sites":
			heading(to, "Dragonbone & Mountain Ledger (6 Sites)")
			var s := card(to)
			for k: String in r.site_status:
				var st: String = str(r.site_status[k])
				pair(s, SITES.get(k, k.replace("_", " ")), STATUSES.get(st, HeroDraft.words(st)))
			heading(to, "Expedition Gear & Cross-Arc Intel")
			var g := card(to)
			var stock: Array[String] = []
			for k: String in r.supply_stock:
				if int(r.supply_stock[k]) > 0: stock.append("%s ×%d" % [HeroDraft.words(k), int(r.supply_stock[k])])
			small(g, " · ".join(stock) if stock else "No special Ethanfeld supplies stocked yet (Fire-Resistance Draught, Anchor-Bolts, Cliff Piton Kit, Smoke-Ward Incense).", Color("#E2D6BC") if stock else Color("#B0A287"))
			var intel: Array[String] = []
			if r.get("raven_cipher_known"): intel.append("1807 Raven Cipher")
			if r.get("fallen_dragon_known"): intel.append("1706 Fallen Young Dragon")
			if r.get("sapphire_bond_known"): intel.append("2416 Sapphire Bond")
			small(g, "Cross-arc intel: " + (" · ".join(intel) if intel else "None carried yet"))
			small(g, "Rumor 6 (Wizard riddle): " + ("Refuted FALSE at 1309" if r.get("riddle_06_refuted") else "Unverified tavern tale"))
		"factions":
			factions(to, r.factions)
			knowledge(to, "Rumors & Verified Lore", r.knowledge)
		"clocks":
			clocks(to, "Hook-triggered clocks", r.clocks)
			map(to, r.map_url, "Dragon Alliances and the Mountain regional map", chart())
