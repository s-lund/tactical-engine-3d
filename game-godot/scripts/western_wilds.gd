class_name WesternWilds extends Region
## Western Wilds & Oldan Hold, levels 6 to 11 (WesternWildsArcWorkspace.tsx): Oldan Hold & Northern Company Hall, White Mountain Boar Valley, King Graptar's Pendar Crags, Cruk's Grove & the Sword of Law, The Three Sisters Islets, and The Lake King's Reed Court; then Daur Anthar (Gamli Norreshield's Viz-Forge), Ruchill Burn Conclave (Bridged Gorge), and Black Dragon Mother & Child Fen.
const LIME := ["#65A30D", "#1A2E05", "#ECFCCB"]
const SKY := ["#0EA5E9", "#082F49", "#E0F2FE"]
const INDIGO := ["#5C5FA8", "#171738", "#D2D6FF"]
const GOLD := ["#5E5245", "#14100D", "#F0D49A"]
const NEUTRAL := ["#5E5245", "#14100D", "#E2D6BC"]
const ROOMS := ["loc.bmww.daur_anthar_0105"]
const SITES := {
	"0217_oldan_hold" = "0217 Oldan Hold",
	"0318_boar_valley" = "0318 Boar Valley",
	"0211_pendar_crags" = "0211 Pendar Crags",
	"0413_kobold_grove" = "0413 Kobold Grove",
	"0415_nixie_islands" = "0415 Three Sisters",
	"0515_lake_king_court" = "0515 Lake King's Court",
	"0105_daur_anthar" = "0105 Daur Anthar",
	"0616_ruchill_burn" = "0616 Ruchill Burn",
	"0214_black_dragon_fen" = "0214 Black Dragon Fen",
}
const STATUSES := {
	unresolved = "Unresolved",
	briefed = "Briefed",
	banquet_honored = "Banquet Honored",
	debriefed = "Chronicle Sealed",
	trail_cleared = "Trail Cleared",
	herd_culled = "Herd Culled",
	usurper_split = "Guards Split",
	graptar_slain = "Graptar Slain",
	grove_truce = "Grove Truce",
	cruk_defeated = "Cruk Defeated",
	sisters_escorted = "Sisters Escorted",
	sisters_defeated = "Sisters Defeated",
	reunion_accord = "Reunion Accord",
	lake_king_defeated = "Court Cleared",
	terran_accord = "Terran Accord",
	guardian_slain = "Guardian Slain",
	gorge_crossed = "Gorge Crossed",
	stealth_vaulted = "Vault Harvested",
	bridge_cleared = "Bridge Cleared",
	tribute_distracted = "Tribute Parley",
	young_slain = "Young Slain",
	adult_slain = "Mother Slain",
	both_slain = "Both Slain",
}

func tags(r: Dictionary) -> Array:
	var all: Array = [
		["%s · Part %s · Hex %s" % [r.title, (r.slice as String).right(1), r.hex_code], AMBER],
		["%s gp · %s XP" % [Metric.write(r.party_gp), Metric.write(r.party_xp)], GOLD],
		["Rations: %dd · Shared Viz: %d" % [int(r.rations_days), int(r.viz_total)], NEUTRAL],
	]
	if r.get("acid_resistance_armed"): all.append(["Acid Resistance Armed", LIME])
	if r.get("thunder_bomb_armed"): all.append(["Thunder-Chime Bomb Primed", SKY])
	if r.get("viz_alloy_edge_armed"): all.append(["Viz-Alloy / +1 Edge", INDIGO])
	if r.get("sword_of_law_blessing"): all.append(["Sword of Law Blessing", AMBER])
	if r.get("ruchill_0616_crossed"): all.append(["0616 Gorge Bridged (%s)" % (r.ruchill_0616_cross_method as String).replace("_", " "), GREEN])
	return all

func chart() -> String: return "Western Wilds & Oldan Hold"
func tabs() -> Array: return [["sites", "Sites & Viz"], ["factions", "Factions & lore"], ["clocks", "Clocks & map"]]
func indoors(r: Dictionary) -> bool: return r.location_id in ROOMS
func ending(r: Dictionary) -> Array: return ["Western Wilds & Northern Company Chronicle", r.ending_text] if r.get("ending_text") else []

func groups(r: Dictionary) -> Array:
	var of := func(kind: String) -> Array: return r.actions.filter(func(a: Dictionary) -> bool: return a.category == kind)
	return [
		["Tactical preparation", of.call("prep")],
		["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not a.category in ["prep", "viz", "supply", "rest"])],
		["Oldan Hold Viz market & Bolzak craft", of.call("viz")],
		["Oldan Hold quartermaster", of.call("supply")],
		["Western frontier routes", r.travel_legs],
		["Rest", of.call("rest")],
	]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"sites":
			heading(to, "Western Wilds Ledger (9 Sites)")
			var s := card(to)
			for k: String in r.site_status:
				var st: String = str(r.site_status[k])
				pair(s, SITES.get(k, k.replace("_", " ")), STATUSES.get(st, HeroDraft.words(st)))
			heading(to, "Shared Viz Ledger & Gear")
			var g := card(to)
			var forms: Array[String] = []
			var by_form: Dictionary = r.get("viz_by_form", {})
			for k: String in by_form:
				if int(by_form[k]) > 0: forms.append("%s ×%d" % [HeroDraft.words(k), int(by_form[k])])
			small(g, "Raw Viz: %d (%d sold at 200 gp/Viz)%s" % [int(r.viz_total), int(r.viz_sold), " · " + ", ".join(forms) if forms else ""], Color("#E2D6BC"))
			var craft: Array = Clicks.list(r, "bolzak_commissions_owned")
			if craft:
				small(g, "Bolzak Craft: " + " · ".join(craft.map(func(c: String) -> String: return HeroDraft.words(c))), Color("#BFEBD3"))
			var stock: Array[String] = []
			for k: String in r.supply_stock:
				if int(r.supply_stock[k]) > 0: stock.append("%s ×%d" % [HeroDraft.words(k), int(r.supply_stock[k])])
			small(g, "Stock: " + " · ".join(stock) if stock else "No Oldan Hold market consumables stocked yet (Acid-Ward Elixir, Thunder-Chime Bomb, Gorge Pitons, Cold-Iron Chime).", Color("#E2D6BC") if stock else Color("#B0A287"))
		"factions":
			factions(to, r.factions)
			knowledge(to, "Rumors & Verified Lore", r.knowledge)
		"clocks":
			clocks(to, "Hook-triggered clocks", r.clocks)
			map(to, r.map_url, "Western Wilds and Oldan Hold regional map", chart())
