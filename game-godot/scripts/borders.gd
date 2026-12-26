class_name Borders extends Region
## Rangers and disputed borders, levels 5 to 7 (BordersArcWorkspace.tsx): Fishing Island, Inuacus Keep, Blackoak and the lost caravan; then the ruined keep, Sigrun's march and Jorvik.
const SIGRUN := "force.bm.0107.sigrun"

func tags(r: Dictionary) -> Array: return [["Rangers & Disputed Borders · Part %s" % (r.slice as String).right(1), AMBER], ["Arc XP %d · %s gp" % [r.party_xp, Gear.number(r.party_gp)], ["#5E5245", "#14100D", "#E2D6BC"]]]
func next_part(r: Dictionary) -> String: return "advance_borders_slice2" if r.can_advance_slice2 else ""
func force() -> String: return SIGRUN
func chart() -> String: return "Blackmarsh Disputed Borders"
func tabs() -> Array: return [["factions", "Factions"], ["clocks", "Clocks & signals"], ["camp", "Camp & map"]]

func groups(r: Dictionary) -> Array:
	var camps := func(a: Dictionary) -> bool: return a.category == "camp"
	return [["Actions", r.actions.filter(func(a: Dictionary) -> bool: return not camps.call(a))], ["Local movement", r.local_exits], ["Regional travel", r.travel_legs], ["Wilderness camp rest", r.actions.filter(camps)]]

func page(r: Dictionary, to: VBoxContainer) -> void:
	match tab:
		"factions":
			factions(to, r.factions, true)
			_reports(r, to)
			knowledge(to, "Knowledge & rumors", r.knowledge)
		"clocks":
			clocks(to, "Away-time clocks", r.clocks)
			heading(to, "Signal towers")
			for x: Dictionary in r.signals:
				var v := card(to)
				pair(v, "Hex %s Beacon" % x.origin_hex, HeroDraft.words(x.status))
				small(v, "Relays: %s%s" % [", ".join(x.relay_destinations), " · Arrived: " + ", ".join(x.arrived_destinations) if x.arrived_destinations else ""])
			_march(r, to)
		"camp": _camp(r, to)

## Who was told what: the server names both by id, and lists their names elsewhere.
func _reports(r: Dictionary, to: VBoxContainer) -> void:
	if r.witness_reports.is_empty(): return
	heading(to, "Witness reports")
	for x: Dictionary in r.witness_reports:
		var v := card(to)
		pair(v, named(r.factions, "faction_id", x.recipient_faction, "name"), HeroDraft.words(x.stance))
		small(v, named(r.knowledge, "knowledge_id", x.subject_id, "summary"), Color("#CFC2A6"))
static func named(all: Array, key: String, id_: String, what: String) -> String:
	for x: Dictionary in all: if x[key] == id_: return x[what]
	return plain(id_)

## Of the forces the server lists for every region only Sigrun's belong here.
func _march(r: Dictionary, to: VBoxContainer) -> void:
	for f: Dictionary in r.large_forces:
		if f.force_id != SIGRUN: continue
		heading(to, "Sigrun’s march")
		var v := card(to)
		pair(v, "%d brigands" % f.nominal_force_size, "Resolved (%s)" % HeroDraft.words(f.outcome if f.get("outcome") else "broken").to_lower() if f.resolved else "%d/3 stages complete" % f.completed_stages.size())
		small(v, "Morale disruption: %d%s" % [f.morale_disruption, " · Signal warned" if f.signal_warned else ""])

func _camp(r: Dictionary, to: VBoxContainer) -> void:
	var c: Dictionary = r.camp
	var v := card(to)
	pair(v, "Provisions: %dd rations · %dd water" % [c.rations_days, c.water_days], "")
	var all: Array = []
	if c.tiny_hut_active: all.append(["Tiny Hut", GREEN])
	if c.rope_trick_active: all.append(["Rope Trick", GREEN])
	if c.alarm_active: all.append(["Alarm (%s)" % (c.alarm_mode if c.get("alarm_mode") else "audible"), AMBER])
	if c.goodberries_available > 0: all.append(["Goodberry ×%d" % c.goodberries_available, GREEN])
	if c.create_food_active: all.append(["Create Food & Water", BLUE])
	if all: chips(v, all)
	else: small(v, "No camp spells active (standard watch).")
	if c.get("last_camp_note"): small(v, c.last_camp_note, Color("#CFC2A6"))
	map(to, r.map_url, "Blackmarsh Disputed Borders Regional Map", chart())
