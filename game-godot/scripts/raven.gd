class_name Raven extends Region
## Raven Pressure & Resistance, levels 6 to 10 (RavenArcWorkspace.tsx): Bedewald's Wessex Keep, Rinisar's camp, and the Hydra Tide-Cave; then Bateaters, Kinkaris's Tribute Place, King Suduk's Bloodcrushers, and Autarch Elana's Raven Sanctuary.
const NEUTRAL := ["#5E5245", "#14100D", "#E2D6BC"]
const ROOMS := ["loc.bmr.hydra_cave", "loc.bmr.tribute_hall", "loc.bmr.elana_sanctum"]
const SUPPLIES := {
	"item.oil_flask" = "Oil Flask (+5 Fire)",
	"item.alchemists_fire" = "Alchemist's Fire (1d4 + Burn)",
	"item.torch" = "Lit Torches",
	"item.potion_healing" = "Healing Potions",
}
const DOCS := {
	"item.bmr.rinisar_dispatch" = "Rinisar's Hydra-Drive Dispatch",
	"item.bmr.kinkaris_double_ledger" = "Kinkaris's Dual Tribute Ledger",
	"item.bmr.scytheback_cipher" = "Raven-Scytheback Alliance Cipher",
}

func tags(r: Dictionary) -> Array:
	var all: Array = [
		["Raven Pressure · " + ("Part 1 (L6–8)" if r.slice == "slice1" else "Part 2 (L8–10)"), AMBER],
		["Arc XP %d · %s gp" % [r.party_xp, Gear.number(r.party_gp)], NEUTRAL],
		["Rumor 12: %s" % HeroDraft.words(r.rumor12_status).to_lower(), NEUTRAL],
	]
	if r.slice == "slice2": all.append(["HQ Levers %d/3" % r.active_hq_levers, GREEN])
	return all

func next_part(r: Dictionary) -> String: return "advance_raven_slice2" if r.get("can_advance_slice2", false) else ""
func chart() -> String: return "Blackmarsh Northern Reach"
func tabs() -> Array: return [["operations", "Fire stores & ops"], ["factions", "Factions & lore"], ["clocks", "Clocks & map"]]
func indoors(r: Dictionary) -> bool: return r.location_id in ROOMS

func quests(r: Dictionary) -> Array:
	var all: Array = []
	for q: String in r.get("quests", {}):
		if r.quests[q] != "unavailable": all.append("%s: %s" % [plain(q), HeroDraft.words(r.quests[q]).to_lower()])
	return all

func groups(r: Dictionary) -> Array:
	var rest := func(a: Dictionary) -> bool: return a.category == "rest"
	return [
		["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not rest.call(a))],
		["Travel routes", r.travel_legs],
		["Wessex & field rest", r.actions.filter(rest)],
	]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"operations":
			_stores(r, to)
			if r.slice == "slice2": _levers(r, to)
			_hydra_drive(r, to)
			_evidence(r, to)
		"factions":
			factions(to, r.factions, true)
			knowledge(to, "Knowledge & rumors", r.knowledge)
		"clocks":
			clocks(to, "Regional clocks", r.clocks)
			map(to, r.map_url, "Blackmarsh Raven Pressure & Resistance Frontier Map", chart())
			if r.get("encounters"):
				heading(to, "Encounters")
				for e: String in r.encounters: pair(card(to), plain(e), HeroDraft.words(r.encounters[e]))

func _stores(r: Dictionary, to: VBoxContainer) -> void:
	heading(to, "Wessex Fire & Relief Stores")
	var v := card(to)
	var had := false
	for k: String in r.get("shared_consumables", {}):
		var qty := int(r.shared_consumables[k])
		if qty <= 0: continue
		had = true
		pair(v, SUPPLIES.get(k, plain(k)), "×%d" % qty)
	if not had: small(v, "No extra Fire gear requisitioned — commission Bedewald at 1602 Wessex Keep to unlock half-price oil, torches, and Alchemist's Fire.")

## Server truth for the three 1807 levers (raven_operations.py): matches active_hq_levers, unlike the browser view which checks tier > 0 and omits Kinkaris.
func _levers(r: Dictionary, to: VBoxContainer) -> void:
	heading(to, "1807 HQ Bounded Levers (%d/3)" % r.active_hq_levers)
	small(to, "Bounded tactical ops")
	var k_res: String = r.get("kinkaris_resolution", "unresolved")
	var levers := [
		[
			"1. Tribute Network (1911 / 2109 / 2207)",
			k_res != "unresolved" and (r.get("bateaters_halted", false) or r.get("bloodcrushers_halted", false) or r.get("suduk_allied", false)),
			"2109 Kinkaris: %s%s · 2207 Suduk: %s" % [
				k_res.replace("_", " "),
				" · Skimming ledger proven" if r.get("kinkaris_skimming_known", false) else "",
				"allied" if r.get("suduk_allied", false) else "halted" if r.get("bloodcrushers_halted", false) else "active",
			],
		],
		[
			"2. Orc Slave Uprising (1807 Stockade)",
			int(r.get("slave_revolt_tier", 0)) >= 3,
			"Tier %d/3 staged revolt readiness" % int(r.get("slave_revolt_tier", 0)),
		],
		[
			"3. Raven Council Split (1807 Ravines)",
			bool(r.get("raven_council_split", false)),
			"Shadow-Wing & Ash-Spear commanders divided" if r.get("raven_council_split", false) else "Shadow-Wing & Ash-Spear coalition intact",
		],
	]
	for lv: Array in levers:
		var v := card(to)
		pair(v, lv[0], "Ready" if lv[1] else "Pending")
		small(v, lv[2])

func _hydra_drive(r: Dictionary, to: VBoxContainer) -> void:
	var v := card(to)
	pair(v, "Hydra Drive Status", HeroDraft.words(r.hydra_drive_status))
	var notes: Array[String] = ["%d/%d hr window" % [roundi(r.hydra_drive_elapsed_rounds / 600.0), roundi(r.hydra_drive_deadline_rounds / 600.0)]]
	if r.get("fact_rinisar_split"): notes.append("Rinisar camp disrupted")
	notes.append("Drive plot broken" if r.get("fact_hydra_drive_broken") else "Monitoring northern marsh")
	small(v, " · ".join(notes))

func _evidence(r: Dictionary, to: VBoxContainer) -> void:
	var held_ids: Array = Clicks.list(r, "documents_collected")
	if held_ids.is_empty(): return
	var v := card(to)
	v.add_child(Ui.label("Captured Evidence", 17, Color("#F0E0BC"), Ui.strong()))
	var text := "Held: " + ", ".join(held_ids.map(doc_name))
	var sent_ids: Array = Clicks.list(r, "documents_delivered")
	if sent_ids: text += " · Delivered: " + ", ".join(sent_ids.map(doc_name))
	small(v, text, Color("#CFC2A6"))

static func doc_name(id_: String) -> String: return DOCS.get(id_, plain(id_))
