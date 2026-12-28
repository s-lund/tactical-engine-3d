class_name GreywoodsShire extends Region
## Greywoods, Stardell Falls & the Halfling Shire, levels 5 to 9 (GreywoodsShireArcWorkspace.tsx): Greenton & Sack Market, Strangeholms & Mayor Holbein's Studio, and Ashdown & the Retired Rangers; then Stardell Falls & the Rock-Carved Temple of Silvanus behind the falls, the Greywoods Planar Fire Breach, and the Rednut River Snake Dens.
const EMERALD := ["#10B981", "#0C1410", "#D1FAE5"]
const CYAN := ["#22D3EE", "#083344", "#CFFAFE"]
const SLATE := ["#94A3B8", "#0F172A", "#F1F5F9"]
const ORANGE := ["#FB923C", "#431407", "#FFEDD5"]
const LIME := ["#84CC16", "#1A2E05", "#ECFCCB"]
const GOLD := ["#5E5245", "#14100D", "#F0D49A"]
const NEUTRAL := ["#5E5245", "#14100D", "#E2D6BC"]
const SITES := {
	"0610_greenton_sack" = "0610 Greenton & Sack Market",
	"0409_strangeholms" = "0409 Strangeholms (Holbein)",
	"0608_ashdown" = "0608 Ashdown (Retired Rangers)",
	"0804_stardell_falls" = "0804 Stardell Falls & Silvanus",
	"0605_planar_fire_breach" = "0605 Planar Fire Breach",
	"0302_rednut_snake_dens" = "0302 Rednut River Snake Dens",
}
const STATUSES := {
	unresolved = "Unresolved",
	briefed = "Briefed",
	dispute_mediated = "Scales Mediated",
	extortion_broken = "Extortion Broken",
	warrant_sealed = "Warrant Sealed",
	debriefed = "Chronicle Sealed",
	seepage_sealed = "Seepage Sealed",
	oozes_purged = "Oozes Purged",
	watch_mustered = "Watch Mustered",
	creek_snakes_cleared = "Creek Cleared",
	audience_held = "Court Audience Held",
	temple_visited = "Silvanus Temple Visited",
	viz_pact_sealed = "Viz Pact Sealed",
	sluice_sealed = "Rift Sealed (Sluice)",
	vanguard_broken = "Flame Host Broken",
	convoy_guided = "Barges Guided",
	brood_cleared = "Brood Cleared",
}
const PAINTING := {
	uncommissioned = "Uncommissioned",
	requested = "Commission Accepted",
	sketched_at_falls = "Zenith Sketched at Falls",
	delivered = "Delivered to Holbein",
}

func tags(r: Dictionary) -> Array:
	var all: Array = [
		["%s · Part %s · Hex %s" % [r.title, (r.slice as String).right(1), r.hex_code], EMERALD],
		["%s gp · %s XP" % [Metric.write(r.party_gp), Metric.write(r.party_xp)], GOLD],
		["Rations: %dd · Shared Viz: %d" % [int(r.rations_days), int(r.viz_total)], NEUTRAL],
	]
	if r.location_id == "loc.bmgw.stardell_falls_0804":
		if r.get("stardell_view") == "temple_behind_falls": all.append(["Behind the Falls · Temple of Silvanus", CYAN])
		else: all.append(["Twin Grey-Stone Towers & 40-ft Falls", SLATE])
	if r.get("rumor03_closed"): all.append(["Rumor 03 Confirmed (Planar Rift)", ORANGE])
	if r.get("rumor04_refuted"): all.append(["Rumor 04 Refuted", GREEN])
	if r.get("viz_flask_armed"): all.append(["Stardell Mist-Flask Armed", CYAN])
	if r.get("antivenom_armed"): all.append(["Ashdown Antivenom Armed", LIME])
	if r.get("ash_ward_armed"): all.append(["Grey Ash-Ward Armed", AMBER])
	if r.get("alkali_lime_armed"): all.append(["Holbein Quicklime Kit Armed", SLATE])
	return all

func chart() -> String: return "Greywoods, Stardell Falls & Halfling Shire"
func tabs() -> Array: return [["sites", "Sites & Viz"], ["factions", "Factions & lore"], ["clocks", "Clocks & map"]]
func ending(r: Dictionary) -> Array: return ["Greywoods & Halfling Shire Chronicle", r.ending_text] if r.get("ending_text") else []

func groups(r: Dictionary) -> Array:
	var of := func(kind: String) -> Array: return r.actions.filter(func(a: Dictionary) -> bool: return a.category == kind)
	return [
		["Tactical preparation", of.call("prep")],
		["Stardell Falls & Temple of Silvanus", of.call("sanctuary")],
		["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not a.category in ["prep", "sanctuary", "supply", "rest"])],
		["Greenton & Sack outfitter", of.call("supply")],
		["Shire, Greywoods & Rednut routes", r.travel_legs],
		["Rest", of.call("rest")],
	]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"sites":
			heading(to, "Greywoods & Shire Ledger (6 Sites)")
			var s := card(to)
			for k: String in r.site_status:
				var st: String = str(r.site_status[k])
				pair(s, SITES.get(k, k.replace("_", " ")), STATUSES.get(st, HeroDraft.words(st)))
			heading(to, "Stardell Viz, Holbein Painting & Stock")
			var g := card(to)
			small(g, "Shared Viz: %d · Silvanus Sanctuary: %s" % [int(r.viz_total), "Visited" if r.get("silvanus_temple_visited") else "Unvisited"], Color("#E2D6BC"))
			var paint := str(r.get("holbein_painting_status", "uncommissioned"))
			small(g, "Holbein Commission: %s" % PAINTING.get(paint, HeroDraft.words(paint)), Color("#CFC2A6"))
			small(g, "Rumor 03 (Planar Rift): %s · Rumor 04: %s" % ["Confirmed TRUE" if r.get("rumor03_closed") else "Open", "Refuted FALSE" if r.get("rumor04_refuted") else "Open"], Color("#CFC2A6"))
			var stock: Array[String] = []
			for k: String in r.supply_stock:
				if int(r.supply_stock[k]) > 0: stock.append("%s ×%d" % [HeroDraft.words(k), int(r.supply_stock[k])])
			small(g, "Stock: " + " · ".join(stock) if stock else "No Shire or Stardell field kits stocked yet (Mist-Flask, Antivenom, Grey Ash-Ward, Quicklime Kit).", Color("#CFC2A6") if stock else Color("#B0A287"))
		"factions":
			factions(to, r.factions)
			knowledge(to, "Greywoods & Shire Intelligence", r.knowledge)
		"clocks":
			clocks(to, "Hook-triggered clocks", r.clocks, false, Color("#10B981"))
			map(to, r.map_url, "Greywoods, Stardell Falls and Halfling Shire regional map", chart())
