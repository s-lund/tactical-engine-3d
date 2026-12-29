class_name CastleIntrigue extends Region
## Castle Blackmarsh Intrigue & Deeper Undercastle, levels 6 to 10 (CastleIntrigueArcWorkspace.tsx): Castle Blackmarsh's six establishments and the three outer Grey Sea isles; then the unsealed Deeper Undercastle vaults (Construct Gallery, Sunken Blood-Scriptorium, and Sealed Viz Crucible) and Governor Tyrilas's Civic Accord.
const TITLE := ["#C2923A", "#16120D", "#FEF3C7"]
const GOLD := ["#5E5245", "#14100D", "#F0D49A"]
const VIZ := ["#5E5245", "#14100D", "#A5F3FC"]
const SKY := ["#38BDF8", "#082F49", "#E0F2FE"]
const VIOLET := ["#A78BFA", "#2E1065", "#EDE9FE"]
const YELLOW := ["#FACC15", "#422006", "#FEF9C3"]
const ORANGE := ["#FB923C", "#431407", "#FFEDD5"]
const ROOMS := ["loc.bmci.honorable_men_cellar", "loc.bmci.deep_vault_gallery", "loc.bmci.deep_vault_scriptorium", "loc.bmci.deep_vault_crucible"]
const SITES := {
	merry_legs_hall = "Merry Legs Banquet Hall",
	temple_of_thoth = "Temple of Thoth Library",
	emporium_arcane = "Emporium of the Strange & Arcane",
	abrams_caravan_quarter = "Abrams Wharves & Adventurers' Yard",
	honorable_men_cellar = "Company of Honorable Men Cellars",
	driftwood_isle = "Driftwood Isle Shipwreck Spit",
	thornbrush_island = "Thornbrush Island Bramble Maze",
	sandstone_island = "Sandstone Island Smuggler Chasms",
	deep_vault_gallery = "Deeper Undercastle — Construct Gallery",
	deep_vault_scriptorium = "Deeper Undercastle — Blood-Scriptorium",
	deep_vault_crucible = "Deeper Undercastle — Sealed Viz Crucible",
}
const STATUSES := {
	unresolved = "Unresolved",
	briefed = "Hearth Briefed",
	alcove_traced = "Alcove Whisperers Traced",
	tally_deciphered = "Vault Tally Deciphered",
	seal_authenticated = "Royal Seal Verified",
	thil_consulted = "Thil Consulted",
	rare_signet_claimed = "Rare Signet Claimed",
	ledger_audited = "Caravan Ledger Audited",
	coaster_chartered = "Coaster Chartered",
	truce_pact = "Civic Truce Sealed",
	raided_combat = "Cellar Raided",
	royal_seal_recovered = "Royal Seal Recovered",
	trails_calmed = "Boars Skirted",
	boars_cleared = "Boars Cleared",
	chasms_infiltrated = "Chasms Infiltrated",
	smugglers_cleared = "Smugglers Cleared",
	passphrase_bound = "Constructs Bound",
	combat_cleared = "Cleared in Battle",
	mirror_banished = "Banished by Daylight",
	stabilized_shutdown = "Crucible Stabilized",
	sentinel_defeated = "Sentinel Defeated",
	accord_sealed = "Civic Accord Sealed",
}

func tags(r: Dictionary) -> Array:
	var where := "Deeper Undercastle" if (r.location_id as String).begins_with("loc.bmci.deep_vault_") else ("Grey Sea" if r.hex_code == "Grey Sea" else "Castle Blackmarsh")
	var all: Array = [
		["%s · %s" % [r.title, where], TITLE],
		["%s gp · %s XP" % [Metric.write(r.party_gp), Metric.write(r.party_xp)], GOLD],
		["Shared Viz: %d%s" % [int(r.viz_total), " · Viz Club Member" if r.get("viz_club_member") else ""], VIZ],
	]
	if r.get("abrams_charter_active"): all.append(["Abrams Coaster Chartered", SKY])
	if r.get("royal_seal_recovered"): all.append(["Royal Seal Verified" if r.get("royal_seal_verified") else "Grand Kingdom Royal Seal", AMBER])
	if r.get("deep_vault_wax_key_owned"): all.append(["Deep Vaults Unsealed" if r.get("deep_vault_unsealed") else "Wax Deep-Vault Key", VIOLET])
	if r.get("antitoxin_armed"): all.append(["Antitoxin Tonic Armed", GREEN])
	if r.get("sun_lens_armed"): all.append(["Solar-Prism Lantern Armed", YELLOW])
	if r.get("vault_anchor_armed"): all.append(["Vault-Anchor Charm Armed", VIOLET])
	if r.get("alchemist_tinder_armed"): all.append(["Alchemical Fire-Flasks Armed", ORANGE])
	return all

func chart() -> String: return "Castle Blackmarsh Quarters, Outer Grey Sea Isles & Deeper Undercastle"
func tabs() -> Array: return [["sites", "Sites & stock"], ["factions", "Factions & lore"], ["clocks", "Clocks & map"]]
func ending(r: Dictionary) -> Array: return ["Castle Blackmarsh Civic Accord", r.ending_text] if r.get("ending_text") else []
func indoors(r: Dictionary) -> bool: return r.location_id in ROOMS

func groups(r: Dictionary) -> Array:
	var of := func(kinds: Array) -> Array: return r.actions.filter(func(a: Dictionary) -> bool: return a.category in kinds)
	return [
		["Tactical preparation", of.call(["prep"])],
		["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not a.category in ["prep", "supply", "viz", "accord", "rest"])],
		["Establishment supplies & Viz Club", of.call(["supply", "viz"])],
		["Governor Tyrilas's Civic Accord", of.call(["accord"])],
		["Quarters, Grey Sea & Deep Vault routes", r.travel_legs],
		["Rest", of.call(["rest"])],
	]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"sites":
			heading(to, "Establishments, Isles & Deep Vaults")
			var s := card(to)
			for k: String in r.site_status:
				var st: String = str(r.site_status[k])
				pair(s, SITES.get(k, k.replace("_", " ")), STATUSES.get(st, HeroDraft.words(st)))
			heading(to, "Shared Viz, Seals & Field Stock")
			var g := card(to)
			small(g, "Shared Viz: %d · Viz Club: %s" % [int(r.viz_total), "Member" if r.get("viz_club_member") else "Non-Member"], Color("#E2D6BC"))
			var seal := "Verified at Thoth" if r.get("royal_seal_verified") else ("Recovered" if r.get("royal_seal_recovered") else "Unfound")
			small(g, "Royal Seal: %s · Wax Vault Key: %s" % [seal, "Owned" if r.get("deep_vault_wax_key_owned") else "Unfound"], Color("#CFC2A6"))
			var stock: Array[String] = []
			for k: String in r.supply_stock:
				if int(r.supply_stock[k]) > 0: stock.append("%s ×%d" % [HeroDraft.words(k), int(r.supply_stock[k])])
			small(g, "Stock: " + " · ".join(stock) if stock else "No field kits stocked yet (Antitoxin Tonic, Solar-Prism Lantern, Vault-Anchor Charm, Alchemical Fire-Flasks).", Color("#CFC2A6") if stock else Color("#B0A287"))
		"factions":
			factions(to, r.factions)
			knowledge(to, "Castle Quarters, Grey Sea & Vault Lore", r.knowledge)
		"clocks":
			clocks(to, "Hook-triggered clocks", r.clocks, false, Color("#D09A3A"))
			map(to, r.map_url, "Castle Blackmarsh Quarters, Grey Sea Isles, and Deeper Undercastle map", chart())
