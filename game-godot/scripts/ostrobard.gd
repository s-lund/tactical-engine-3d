class_name Ostrobard extends Region
## Ostrobard Heartland & Dragonbane, levels 5 to 10 (OstrobardArcWorkspace.tsx): Muncaester & Duke Caedwine, Wedmor, Centaur Rustlers, Egbert's Farm; then Camden Iron Mines, Ethanfeld & Dragonbane Company, and the Dragonbone Foothills.
const INDIGO := ["#5C5FA8", "#171738", "#D2D6FF"]
const ORANGE := ["#C2622E", "#33180A", "#FFD6B8"]
const NEUTRAL := ["#5E5245", "#14100D", "#E2D6BC"]
const SITES := {"1305_muncaester" = "1305 Muncaester", "1002_wedmor" = "1002 Wedmor", "1103_centaurs" = "1103 Centaurs", "1503_egberts_farm" = "1503 Egbert’s Farm", "1302_camden_mines" = "1302 Camden Mines", "1506_ethanfeld" = "1506 Ethanfeld", "1706_roc_basin" = "1706 Roc Basin"}

func tags(r: Dictionary) -> Array:
	var all: Array = [
		["%s · Part %s · Hex %s" % [r.title, (r.slice as String).right(1), r.hex_code], AMBER],
		["%s gp · %s XP" % [Metric.write(r.party_gp), Metric.write(r.party_xp)], ["#5E5245", "#14100D", "#F0D49A"]],
		["Rations: %dd" % r.rations_days, NEUTRAL],
	]
	if r.get("pyrocantha_armed"): all.append(["Pyrocantha Salve (+1 AC)", GREEN])
	if r.get("feather_charm_armed"): all.append(["Feather-Fall Charm Ready", BLUE])
	if r.get("camden_cold_iron_forged"): all.append(["Camden Cold Iron (+1 Atk)", INDIGO])
	if r.get("roc_distraction_active"): all.append(["Dragonbane Ridge Flare Active (1 Roc Isolated)", ORANGE])
	return all

func chart() -> String: return "Ostrobard Heartland & Dragonbane"
func tabs() -> Array: return [["sites", "Sites & gear"], ["factions", "Factions & lore"], ["clocks", "Clocks & map"]]
func ending(r: Dictionary) -> Array: return ["Heartland Warrant Sealed", r.ending_text] if r.get("ending_text") else []

func groups(r: Dictionary) -> Array:
	var of := func(kind: String) -> Array: return r.actions.filter(func(a: Dictionary) -> bool: return a.category == kind)
	return [
		["Tactical preparation", of.call("prep")],
		["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not a.category in ["prep", "supply", "rest"])],
		["Quartermaster & supplies", of.call("supply")],
		["River & overland routes", r.travel_legs],
		["Rest", of.call("rest")],
	]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"sites":
			heading(to, "Ostrobard Heartland Ledger (7 Hexes)")
			var s := card(to)
			for k: String in r.site_status: pair(s, SITES.get(k, k.replace("_", " ")), HeroDraft.words(r.site_status[k]))
			heading(to, "Carried Supplies & Readiness")
			var g := card(to)
			var stock: Array[String] = []
			for k: String in r.supply_stock:
				if int(r.supply_stock[k]) > 0: stock.append("%s ×%d" % [HeroDraft.words(k), int(r.supply_stock[k])])
			small(g, " · ".join(stock) if stock else "No special Ostrobard supplies carried yet (Rednut lure, Pyrocantha salve, Dragonbane flares).", Color("#E2D6BC") if stock else Color("#B0A287"))
			small(g, "Dragonbane volley: %s · Cold iron: %s" % ["Staged on 1706 ridge" if r.dragonbane_volley_enlisted else "Not enlisted", "Forged" if r.camden_cold_iron_forged else "Unforged"])
		"factions":
			factions(to, r.factions)
			knowledge(to, "Rumors & Verified Lore", r.knowledge)
		"clocks":
			clocks(to, "Hook-triggered clocks", r.clocks)
			map(to, r.map_url, "Ostrobard Heartland & Dragonbane regional map", chart())
