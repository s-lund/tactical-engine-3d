class_name SouthernFrontier extends Region
## Southern Frontier & Swamp Monolith, levels 6 to 10 (SouthernFrontierArcWorkspace.tsx): Norbury Castle & Sir Dennis Langre, Westwall Hill Giant Steading, and Smuggler Fishing Isles; then Chimera Nesting Island, Shelleater Kobold Clans Coast, and the Full-Moon Weretiger Monolith in the Tave Marshes.
const ORANGE := ["#EA580C", "#431407", "#FFEDD5"]
const SLATE := ["#94A3B8", "#0F172A", "#F1F5F9"]
const SKY := ["#0EA5E9", "#082F49", "#E0F2FE"]
const INDIGO := ["#818CF8", "#1E1B4B", "#E0E7FF"]
const GOLD := ["#5E5245", "#14100D", "#F0D49A"]
const NEUTRAL := ["#5E5245", "#14100D", "#E2D6BC"]
const SITES := {
	"1518_norbury_castle" = "1518 Norbury Castle",
	"1217_hill_giant_steading" = "1217 Hill Giant Steading",
	"1306_smuggler_isles" = "1306 Smuggler Isles",
	"1014_chimera_island" = "1014 Chimera Island",
	"1609_shelleater_clans" = "1609 Shelleater Clans",
	"1709_weretiger_monolith" = "1709 Weretiger Monolith",
}
const STATUSES := {
	unresolved = "Unresolved",
	briefed = "Briefed",
	maracan_audited = "Dispatches Audited",
	charter_sealed = "Charter Sealed",
	debriefed = "Chronicle Sealed",
	herd_stampeded = "Raids Disrupted",
	giants_slain = "Steading Broken",
	channel_truce = "Channel Truce",
	excise_report = "Excise Filed",
	cove_raided = "Cove Raided",
	smoke_salvaged = "Hoard Salvaged",
	chimerae_slain = "Brood Broken",
	clans_arbitrated = "Clans Arbitrated",
	ambush_broken = "Ambush Broken",
	monolith_accord = "Monolith Accord",
	weretigers_defeated = "Rite-Keepers Routed",
}

func tags(r: Dictionary) -> Array:
	var moon := " · Full Moon Active" if r.is_full_moon else " · %dd to Full Moon" % int(r.days_until_full_moon)
	var all: Array = [
		["%s · Part %s · Hex %s" % [r.title, (r.slice as String).right(1), r.hex_code], AMBER],
		["%s gp · %s XP" % [Metric.write(r.party_gp), Metric.write(r.party_xp)], GOLD],
		["Rations: %dd · Shared Viz: %d" % [int(r.rations_days), int(r.viz_total)], NEUTRAL],
		["Day %d · %s (%d%%)%s" % [int(r.campaign_day), r.lunar_phase, int(r.lunar_illumination_pct), moon], INDIGO if r.is_full_moon else NEUTRAL],
	]
	if r.get("fire_ward_armed"): all.append(["Fire-Ward Oil Armed", ORANGE])
	if r.get("silver_edge_armed"): all.append(["Silvered Moon-Oil Armed", SLATE])
	if r.get("giant_bane_armed"): all.append(["Giant-Bane Kit Armed", AMBER])
	if r.get("bog_waders_armed"): all.append(["Bog-Waders Armed", GREEN])
	if r.get("smuggler_tide_chart_owned"): all.append(["Smuggler Tide Chart", SKY])
	return all

func chart() -> String: return "Southern Frontier & Swamp Monolith"
func tabs() -> Array: return [["sites", "Sites & lunar"], ["factions", "Factions & lore"], ["clocks", "Clocks & map"]]
func ending(r: Dictionary) -> Array: return ["Southern Frontier & Swamp Monolith Chronicle", r.ending_text] if r.get("ending_text") else []

func groups(r: Dictionary) -> Array:
	var of := func(kind: String) -> Array: return r.actions.filter(func(a: Dictionary) -> bool: return a.category == kind)
	return [
		["Tactical preparation", of.call("prep")],
		["28-day lunar calendar & rites", of.call("lunar")],
		["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not a.category in ["prep", "lunar", "supply", "rest"])],
		["Norbury Castle quartermaster", of.call("supply")],
		["Southern Frontier & Tave routes", r.travel_legs],
		["Rest", of.call("rest")],
	]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"sites":
			heading(to, "Southern Frontier Ledger (6 Sites)")
			var s := card(to)
			for k: String in r.site_status:
				var st: String = str(r.site_status[k])
				pair(s, SITES.get(k, k.replace("_", " ")), STATUSES.get(st, HeroDraft.words(st)))
			heading(to, "Lunar Calendar, Monolith Stone & Stock")
			var g := card(to)
			small(g, "Phase: %s (%d%%) · Shared Viz: %d" % [r.lunar_phase, int(r.lunar_illumination_pct), int(r.viz_total)], Color("#E2D6BC"))
			small(g, "1309 Stone Link: %s · All-Race Rites: %s" % ["Verified (Mountain That Fell)" if r.get("mountain_1309_stone_linked") else "Unexamined", "Witnessed" if r.get("all_races_weretigers_witnessed") else "Unwitnessed"], Color("#CFC2A6"))
			var stock: Array[String] = []
			for k: String in r.supply_stock:
				if int(r.supply_stock[k]) > 0: stock.append("%s ×%d" % [HeroDraft.words(k), int(r.supply_stock[k])])
			small(g, "Stock: " + " · ".join(stock) if stock else "No Norbury Castle supplies stocked yet (Fire-Ward Oil, Silvered Moon-Oil, Giant-Bane Kit, Bog-Waders).", Color("#CFC2A6") if stock else Color("#B0A287"))
		"factions":
			factions(to, r.factions)
			knowledge(to, "Frontier Intelligence & Monolith Lore", r.knowledge)
		"clocks":
			clocks(to, "Hook-triggered clocks", r.clocks)
			map(to, r.map_url, "Southern Frontier and Tave Marshes regional map", chart())
