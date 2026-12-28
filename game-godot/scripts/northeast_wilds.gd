class_name NortheastWilds extends Region
## Northeast Wilds & Crimson Hills, levels 7 to 11 (NortheastWildsArcWorkspace.tsx): Crimson Hills Ravine & Trapped Taldane Berserkers and the Pixie Village canopy platforms; then the Full-Moon Cursed Black-Stone Castle and the Giant Ant Warrens & Buried Cube.
const ROSE := ["#F43F5E", "#191314", "#FFE4E6"]
const INDIGO := ["#818CF8", "#1E1B4B", "#E0E7FF"]
const CYAN := ["#22D3EE", "#083344", "#CFFAFE"]
const LIME := ["#84CC16", "#1A2E05", "#ECFCCB"]
const ORANGE := ["#FB923C", "#431407", "#FFEDD5"]
const GOLD := ["#5E5245", "#14100D", "#F0D49A"]
const NEUTRAL := ["#5E5245", "#14100D", "#E2D6BC"]
const SITES := {
	"2306_crimson_hills" = "2306 Crimson Hills Ravine",
	"2203_pixie_village" = "2203 Pixie Village",
	"2201_black_stone_castle" = "2201 Black-Stone Castle",
	"2401_ant_warrens_cube" = "2401 Ant Warrens & Cube",
}
const STATUSES := {
	unresolved = "Unresolved",
	scouted_rumor18_refuted = "Scouted (Rumor 18 Refuted)",
	parley_relieved = "Relieved (Parley)",
	combat_relieved = "Relieved (Battle)",
	warrant_sealed = "March Warrant Sealed",
	chronicle_sealed = "Chronicle Sealed",
	observed = "Canopy Observed",
	riddle_truce = "Pixie Riddle Truce",
	canopy_broken = "Canopy Cleared",
	inspected = "Ruins Inspected",
	consecrated_banished = "Curse Consecrated",
	host_banished = "Curse Host Banished",
	surveyed = "Warrens Surveyed",
	pollen_infiltrated = "Eggs Culled (Pollen)",
	queen_slain = "Queen Slain",
	sealed_assayed = "Cube Assayed (Sealed)",
	sentinel_defeated = "Cube Sentinel Defeated",
}

func tags(r: Dictionary) -> Array:
	var moon := " · Full Moon Active" if r.is_full_moon else " · %dd to Full Moon" % int(r.days_until_full_moon)
	var all: Array = [
		["%s · Part %s · Hex %s" % [r.title, (r.slice as String).right(1), r.hex_code], ROSE],
		["%s gp · %s XP" % [Metric.write(r.party_gp), Metric.write(r.party_xp)], GOLD],
		["Rations: %dd · Shared Viz: %d" % [int(r.rations_days), int(r.viz_total)], NEUTRAL],
		["Day %d · %s (%d%%)%s" % [int(r.campaign_day), r.lunar_phase, int(r.lunar_illumination_pct), moon], INDIGO if r.is_full_moon else NEUTRAL],
	]
	if r.location_id == "loc.bmnw.ant_warrens_2401":
		if r.get("warren_view") == "queens_chamber": all.append(["Queen's Chamber · Buried 10'×10'×10' Cube", CYAN])
		else: all.append(["Half-Mile River-Valley Ant Warrens", AMBER])
	if r.get("rumor18_refuted"): all.append(["Rumor 18 Refuted (20/20)", GREEN])
	if r.get("pixie_pollen_musk_owned"): all.append(["Pixie Pollen-Musk", LIME])
	if r.get("moon_salts_armed"): all.append(["Moon-Ward Salts Armed", INDIGO])
	if r.get("pixie_bells_armed"): all.append(["Silvered Bells Armed", GREEN])
	if r.get("ant_balm_armed"): all.append(["Formic Ant-Balm Armed", CYAN])
	if r.get("cold_iron_pitch_armed"): all.append(["Pitch-Torch Brand Armed", ORANGE])
	return all

func chart() -> String: return "Northeast Wilds & Crimson Hills"
func tabs() -> Array: return [["sites", "Sites & Viz"], ["factions", "Factions & lore"], ["clocks", "Clocks & map"]]
func ending(r: Dictionary) -> Array: return ["Northeast Wilds & Crimson Hills Chronicle", r.ending_text] if r.get("ending_text") else []
func indoors(r: Dictionary) -> bool: return r.location_id == "loc.bmnw.ant_warrens_2401"

func groups(r: Dictionary) -> Array:
	var of := func(kind: String) -> Array: return r.actions.filter(func(a: Dictionary) -> bool: return a.category == kind)
	return [
		["Tactical preparation", of.call("prep")],
		["28-day lunar calendar & curse", of.call("lunar")],
		["Queen's Chamber & Buried 10' Cube", of.call("chamber")],
		["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not a.category in ["prep", "lunar", "chamber", "supply", "rest"])],
		["Crimson Hills field outfitter", of.call("supply")],
		["Crimson Hills & wild north routes", r.travel_legs],
		["Rest", of.call("rest")],
	]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"sites":
			heading(to, "Northeast Wilds Ledger (4 Sites)")
			var s := card(to)
			for k: String in r.site_status:
				var st: String = str(r.site_status[k])
				pair(s, SITES.get(k, k.replace("_", " ")), STATUSES.get(st, HeroDraft.words(st)))
			heading(to, "Lunar Calendar, 1-in-20 Egg Viz & Stock")
			var g := card(to)
			small(g, "Phase: %s (%d%%) · Shared Viz: %d" % [r.lunar_phase, int(r.lunar_illumination_pct), int(r.viz_total)], Color("#E2D6BC"))
			small(g, "Ant Eggs Sorted: %d (1-in-20 → +%d Viz) · Rumor 18: %s" % [int(r.get("ant_eggs_sorted", 0)), int(r.get("ant_egg_viz_yielded", 0)), "Refuted FALSE" if r.get("rumor18_refuted") else "Open"], Color("#CFC2A6"))
			small(g, "2201 Raven Log: %s · 1309/1709 Stone Link: %s" % ["Recovered" if r.get("castle_raven_log_recovered") else "Unfound", "Verified" if r.get("castle_stone_linked") else "Unassayed"], Color("#CFC2A6"))
			var stock: Array[String] = []
			for k: String in r.supply_stock:
				if int(r.supply_stock[k]) > 0: stock.append("%s ×%d" % [HeroDraft.words(k), int(r.supply_stock[k])])
			small(g, "Stock: " + " · ".join(stock) if stock else "No field kits stocked yet (Moon-Ward Salts, Silvered Bells, Formic Ant-Balm, Pitch-Torch Brand).", Color("#CFC2A6") if stock else Color("#B0A287"))
		"factions":
			factions(to, r.factions)
			knowledge(to, "Crimson Hills & Wild North Lore", r.knowledge)
		"clocks":
			clocks(to, "Hook-triggered clocks", r.clocks, false, Color("#F43F5E"))
			map(to, r.map_url, "Northeast Wilds and Crimson Hills regional map", chart())
