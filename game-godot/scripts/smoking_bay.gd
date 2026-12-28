class_name SmokingBay extends Region
## Smoking Bay Exploration & Viz, levels 8 to 12 (SmokingBayArcWorkspace.tsx): Castle Blackmarsh Harbor & Viz Club, King Neptar's Funeral, Western Bay Maelstrom, Sunken Imperial Fleet, Ochre Lagoon & Search Ship; then Moonlit Mermaid Isle, Six Submerged Viz Pillars, Azure King's Grottos, Foaming Trench & Crystalline Skeleton, and Sheltered Bay's Sleeping Dragon Turtle.
const TEAL := ["#2F7F7D", "#0E2020", "#B5F2EC"]
const INDIGO := ["#5C5FA8", "#171738", "#D2D6FF"]
const ORANGE := ["#C2622E", "#33180A", "#FFD6B8"]
const NEUTRAL := ["#5E5245", "#14100D", "#F0D49A"]
const SITES := {
	"1107_neptar" = "1107 Neptar",
	"0909_maelstrom" = "0909 Maelstrom",
	"1112_imperial_fleet" = "1112 Imperial Fleet",
	"1816_ochre_lagoon" = "1816 Ochre Lagoon",
	"2618_ochre_ship" = "2618 Ochre Ship",
	"2114_mermaids" = "2114 Mermaids",
	"2410_pillars" = "2410 Pillars",
	"2416_azure_grottos" = "2416 Azure Grottos",
	"2714_crystalline" = "2714 Crystalline",
	"1914_dragon_turtle" = "1914 Dragon Turtle",
}

func tags(r: Dictionary) -> Array:
	var moon := "" if r.is_full_moon else " · %dd to Full" % int(r.days_until_full_moon)
	var all: Array = [
		["%s · Part %s · Hex %s" % [r.title, (r.slice as String).right(1), r.hex_code], TEAL],
		["Day %d · %s (%d%%)%s" % [int(r.campaign_day), r.lunar_phase, int(r.lunar_illumination_pct), moon], AMBER if r.is_full_moon else TEAL],
		["Viz: %d · Pillars %d/6" % [int(r.viz_total), int(r.pillars_infused)], INDIGO],
		["%s gp · %s XP" % [Metric.write(r.party_gp), Metric.write(r.party_xp)], NEUTRAL],
	]
	if int(r.depth_feet) > 0:
		all.append(["Depth %d ft · %s" % [int(r.depth_feet), "Water Breathing Active" if r.water_breathing_active else "Held Breath"], GREEN if r.water_breathing_active else ORANGE])
	return all

func chart() -> String: return "Smoking Bay"
func tabs() -> Array: return [["viz", "Viz, lunar & sites"], ["factions", "Factions & lore"], ["clocks", "Clocks & chart"]]

func cautions(r: Dictionary) -> Array:
	var w: Array = Clicks.list(r, "dive_warnings")
	return ["Underwater readiness", w] if w else []

func groups(r: Dictionary) -> Array:
	var of := func(kind: String) -> Array: return r.actions.filter(func(a: Dictionary) -> bool: return a.category == kind)
	return [
		["Underwater prep & Viz casting", of.call("prep")],
		["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not a.category in ["prep", "rest"])],
		["Maritime charters", r.travel_legs],
		["Rest", of.call("rest")],
	]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"viz":
			var v := card(to)
			var head := Ui.words("Viz Ledger: %d Viz · %s" % [int(r.viz_total), r.pillar_tier_title], wide - 20, 17, Color("#E0E7FF"))
			head.add_theme_font_override("font", Ui.strong())
			v.add_child(head)
			small(v, "Viz Club: " + ("Member" if r.viz_club_member else "Invited (fee waived)" if r.viz_club_invited else "Non-member (1,000 gp fee)"))
			var forms: Dictionary = r.get("viz_by_form", {})
			if forms:
				var parts: Array[String] = []
				for k: String in forms: parts.append("%s (%d)" % [k.replace("_", " "), int(forms[k])])
				small(v, "Forms: " + " · ".join(parts), Color("#C7D2FE"))
			heading(to, "Smoking Bay Site Ledger (10 Hexes)")
			var s := card(to)
			for k: String in r.site_status: pair(s, SITES.get(k, k.replace("_", " ")), HeroDraft.words(r.site_status[k]))
		"factions":
			factions(to, r.factions)
			knowledge(to, "Rumors & verified lore", r.knowledge)
		"clocks":
			clocks(to, "Hook-triggered clocks", r.clocks, true, Color("#14B8A6"))
			map(to, r.map_url, "Smoking Bay chart", chart())
