class_name Link extends Node
## Talks to the rules server as map-visualizer/lib/sessionTransport.ts and lib/api.ts do:
##   every request names the session; changing ones also the state they are about, and go out one at a time;
##   after a broken connection the same request is sent once more under the same number, so nothing happens twice;
##   an answer older than what is known already is dropped.
## In the Blackmarsh campaign the server answers with the whole campaign.  Which part of it is on the screen, and by which way a choice goes back, is as in lib/arena-selection.ts and lib/campaign.ts;
##   state is then that part, in the shape every other fight or place has, with the campaign itself under "campaign".
## Nothing about the rules is decided here.

signal changed(state: Dictionary)      ## a newer state of the game
signal fresh      ## the next state belongs to a new fight: nothing of the old one stays (the server gives both the same session name)
signal refused(text: String)      ## the server says why something cannot be done

var url := ""
var session := new_id()
const LONG := 120.0      ## seconds the campaign may think: a fight there can take many turns of the enemies at once
var state := {}
var campaign := {}      ## the campaign that is played, as the server gave it, or {}
var room := {}      ## the room map the player has opened: {hero, action}; or {}
var incarnation := ""
var revision := 0
var latest := 0.0      ## seconds the last answer took
var spoil := 0      ## for tests: that many answers get lost on the way
var _known := false
var _old := {}      ## incarnations that are over
var _old_games := {}
var _next := 0
var _now := 0
signal _free

var _asks := 0
var _since := 0
## For how many seconds an answer has been waited for, 0 if none is.
func waits() -> float: return (Time.get_ticks_msec() - _since) / 1000.0 if _asks > 0 else 0.0

static func new_id() -> String:
	var b := Crypto.new().generate_random_bytes(16)
	b[6] = b[6] & 0x0f | 0x40
	b[8] = b[8] & 0x3f | 0x80
	var h := b.hex_encode()
	return "-".join([h.substr(0, 8), h.substr(8, 4), h.substr(12, 4), h.substr(16, 4), h.substr(20)])

## JSON knows only one kind of number, Godot reads it as float.  The server wants whole numbers back as whole numbers.
static func whole(v: Variant) -> Variant:
	if v is float and v == floorf(v) and absf(v) < 1e15: return int(v)
	if v is Dictionary:
		var r := {}
		for k in v: r[k] = whole(v[k])
		return r
	if v is Array: return v.map(whole)
	if v is Vector2i: return {x = v.x, y = v.y}
	return v

func _once(method: int, path: String, headers: PackedStringArray, body: String, limit: float) -> Dictionary:
	var r := HTTPRequest.new()
	r.timeout = limit
	add_child(r)
	var bad := r.request(url + path, headers, method, body)
	if bad != OK:
		r.queue_free()
		return {code = 0}
	var a: Array = await r.request_completed
	r.queue_free()
	if spoil > 0:
		spoil -= 1
		return {code = 0}
	if a[0] != HTTPRequest.RESULT_SUCCESS: return {code = 0}
	var h := {}
	for line: String in a[2]:
		var at := line.find(":")
		if at > 0: h[line.left(at).to_lower()] = line.substr(at + 1).strip_edges()
	return {code = a[1], head = h, data = JSON.parse_string((a[3] as PackedByteArray).get_string_from_utf8())}

func _observe(answer: Dictionary) -> void:
	var inc: String = answer.get("head", {}).get("x-game-incarnation", "")
	var rev: String = answer.get("head", {}).get("x-state-revision", "")
	if inc == "" or not rev.is_valid_int() or _old.has(inc): return
	if inc != incarnation:
		if incarnation != "": _old[incarnation] = true
		revision = int(rev)
	else: revision = maxi(revision, int(rev))
	incarnation = inc

## Sends a request.  Answer: {ok, code, data, error}; code 0 = no connection.
func ask(method: int, path: String, body: Variant = null, limit := 15.0) -> Dictionary:
	if not _known and path != "/game/state":
		var first := await ask(HTTPClient.METHOD_GET, "/game/state", null, 10)
		if not first.ok: return first
	var changing := method != HTTPClient.METHOD_GET and not path.ends_with("/characters/preview")
	var head := {"X-Game-Session": session}
	if body != null: head["Content-Type"] = "application/json"
	var text := "" if body == null else JSON.stringify(whole(body))
	var about := incarnation
	if changing:
		head["X-Request-Id"] = new_id()
		var mine := _next
		_next += 1
		while _now != mine: await _free
		head["X-Game-Incarnation"] = about
		head["If-Match"] = str(revision if about == incarnation else 0)      # never carries a wish over a restart of the server
	var lines := PackedStringArray()
	for k: String in head: lines.append(k + ": " + str(head[k]))
	var began := Time.get_ticks_usec()
	if _asks == 0: _since = Time.get_ticks_msec()
	_asks += 1
	var a := await _once(method, path, lines, text, limit)
	if a.code == 0 and changing: a = await _once(method, path, lines, text, limit)
	_asks -= 1
	latest = (Time.get_ticks_usec() - began) / 1e6
	_observe(a)
	if a.code == 200: _known = true
	if changing:
		_now += 1
		_free.emit()
	if a.code == 0: return {ok = false, code = 0, data = null, error = "The game server does not answer."}
	if a.code >= 400: return {ok = false, code = a.code, data = a.data, error = _why(a.data)}
	return {ok = true, code = a.code, data = a.data, error = ""}

## Some refusals of the regions are only a code, "finish_active_arc_combat_first": the ones a player can meet in plain words, any other with spaces.
const CODES := {finish_active_arc_combat_first = "Finish this fight or withdraw from it first.", clock_already_expired = "It is too late for that.", sigrun_clock_expired_defend_blackoak_palisade = "It is too late for that. Defend the palisade at Blackoak instead.", unsupported_slice2_destination = "The party cannot travel there from here.",
	retreat_only_from_0918_conclave = "The party cannot withdraw from this fight.", ward_boon_invalid_encounter = "The charm does not work here. Save it for a fight further inside the conclave.", partial_recon_requires_bluff_and_interior_or_coven_intel = "That is not enough for a report. Mara Venn also needs what the coven knows about the conclave.",
	carry_capacity_exceeded = "That hero is carrying too much to take this.", hero_must_short_rest_before_retry = "Take a short rest before trying sabotage again.", hydra_seal_requires_fire_source = "Someone in the party needs fire magic, oil, alchemist's fire, or a torch.",
	vasan_slice1_coastal_raiders_unresolved = "Settle the coastal raiders crisis before moving on to part 2.", egil_raid_already_executed_at_sunrise = "It is too late; Egil's sunrise raid has already passed.", egil_vanguard_first = "Break or slip past Egil's vanguard before facing his command.", truce_requires_sabotaged_2015_and_coastal_warning = "Ruin the supply-cove stores and hear Tavis's warning before demanding a truce.", parley_requires_daretop_egil_or_signet_leverage = "Secure Daretop's grain, break Egil's fleet, or sober King Ragnar before parleying with Yngvar.", signet_haggle_already_failed = "The jeweler will not haggle again.", insufficient_gp = "The party does not have enough gold for that.", insufficient_rations_for_kostbera = "You need 2 days of rations or 20 gp for Kostbera's omen.", insufficient_gp_for_kostbera = "You need 2 days of rations or 20 gp for Kostbera's omen.", scroll_class_ineligible = "Nobody in the party can cast that spell from a scroll.", scroll_out_of_stock = "Tavis has no more scrolls of that spell left.", kalfvald_already_deceased_from_expired_clock = "Chief Kalfvald has already passed.", daretop_accord_requires_both_claimants_alive = "Both King Ragnar and Chief Yngvar must be alive for the Daretop accord.", daretop_accord_requires_non_rebellion_grain_stance = "Daretop's grain cannot be pledged to rebellion for the accord.",
	insufficient_gp_for_charter = "The party does not have enough gold for that charter.", insufficient_gp_for_lunar_wait = "The party does not have enough gold for the charter upkeep while waiting for the full moon.", no_potion_water_breathing_in_stock = "The party has no Draught of Water Breathing left.", insufficient_viz = "The party does not have enough Viz for that.", viz_club_invitation_not_earned = "The party has not earned an explorer invitation to The Viz Club yet.", insufficient_gp_for_viz_club = "The party does not have enough gold for The Viz Club entrance fee.", viz_club_membership_required = "That commission requires Viz Club membership.", permanent_item_already_owned = "The party already owns that item.", requires_2410_pillar_tier2_or_neptar_bearings_for_stealth = "You need King Neptar's bearings or four infused Viz pillars before salvaging the maelstrom.", diplomatic_accord_requires_1816_ochre_logs = "Recover the Ochre scout ledger from the sunken lagoon before proposing an accord.", full_moon_required_at_2114 = "The crystal pool turns seashells into Viz only under the full moon.", all_six_pillars_already_infused = "All six submerged pillars are already infused.", azure_court_standing_too_low_for_treaty = "The Azure Court does not trust the party enough for a treaty yet.", sealing_2714_requires_all_six_2410_pillars = "All six submerged pillars must be infused before sealing the crystalline skeleton.", insufficient_gp_for_dragon_turtle_tribute = "The party does not have enough gold for the Dragon Turtle's tribute.",
	must_ascend_1309_perimeter_first = "Scale the basalt cliff perimeter of The Mountain That Fell first.", long_rest_requires_fortified_haven = "You can take a long rest only at Ethanfeld or on a peaceful Naomi's Island.", naomi_island_not_yet_peaceful = "Settle things with Sorceress Naomi before taking a long rest on her island.", no_fire_resistance_draught_in_stock = "The party has no Fire-Resistance Draught left.", no_silvered_anchor_bolts_in_stock = "The party has no Silvered Anchor-Bolts left.", stealth_mining_requires_survey_or_piton_kit = "Survey the burned silver ruins or bring a Cliff Piton Kit first.", disrupt_pact_requires_intel_or_scouting = "Scout the cavern vents or bring Raven Sanctuary or Dragonbone Foothills proof first.", naomi_parley_requires_composure_or_ward = "The party lacks the composure or Smoke-Ward Incense needed to resist the dryads' glamour.", slice1_unresolved_nothing_to_report = "Settle the burned silver mines or Dragonbone Caverns before filing a report with Lord Ingwold.", wizard_isle_1309_still_unresolved = "Conclude your meeting on the Wizard's Isle before sealing the full chronicle.",
	western_wilds_slice2_not_unlocked = "Unlock the deep Western Wilds charts at Oldan Hold before traveling there.", no_direct_route = "There is no direct trail from here to that destination.", insufficient_charter_gp = "The party does not have enough gold for that skiff passage.", supplies_only_at_oldan_hold = "Those expedition supplies are sold only at Oldan Hold.", viz_trade_only_at_oldan_hold = "Lord Mazardan buys Viz only at Oldan Hold.", viz_commission_only_at_oldan_hold = "Bolzak Ironmasters take Viz commissions only at Oldan Hold.", bolzak_commission_already_owned = "The party already owns that Bolzak commission.", no_acid_ward_elixir_available = "The party has no Bolzak Acid-Ward Elixir left.", no_thunder_chime_bomb_available = "The party has no Dwarven Thunder-Chime Bomb left.", scout_pendar_0211_first = "Scout King Graptar's Pendar palisades first.", escort_three_sisters_0415_first = "Escort the Three Nixie Sisters from their islets before proposing a reunion.", need_two_western_deeds_for_banquet = "Complete at least two western deeds before attending the Annual Explorers' Banquet.", study_daur_anthar_tablets_first = "Transcribe Gamli Norreshield's Viz-metallurgy tablets first.", cross_ruchill_gorge_0616_first = "Cross the Ruchill Burn gorge bridges first.", recon_black_dragon_fen_0214_first = "Scout the Black Dragon Fen from the windward reeds first.", complete_at_least_one_slice2_expedition_first = "Settle at least one deep Western Wilds site before sealing the chronicle.",
	southern_frontier_slice2_locked = "Seal the Deep-Marsh Survey Charter at Norbury Castle before traveling there.", no_southern_frontier_route = "There is no direct route from here to that destination.", must_be_at_norbury_castle_1518 = "Return to Norbury Castle for that.", must_be_at_hill_giant_steading_1217 = "Travel to the Westwall Hill Giant Steading for that.", must_be_at_smuggler_isles_1306 = "Travel to the Smuggler Fishing Isles for that.", must_be_at_chimera_island_1014 = "Travel to Chimera Nesting Island for that.", must_be_at_shelleater_clans_1609 = "Travel to the Shelleater Kobold Clans Coast for that.", must_be_at_weretiger_monolith_1709 = "Travel to the Tave Marshes monolith for that.", supply_not_in_stock = "The party does not have any of that supply in stock.", slice1_charter_requires_two_frontier_resolutions = "Resolve at least two Norbury frontier tasks before sealing the Deep-Marsh Survey Charter.", southern_frontier_debrief_requires_slice2_resolutions = "Resolve at least two deep-marsh sites before sealing the chronicle.", monolith_rites_require_full_moon = "The weretiger rites take place only under the full moon.", monolith_accord_requires_full_moon = "The weretiger rite-keepers gather for parley only under the full moon.", must_watch_full_moon_rites_first = "Watch the full-moon rites from cover before stepping out to parley.", weretiger_monolith_requires_full_moon = "The weretiger rite-keepers gather at the monolith only under the full moon.",
	greywoods_shire_slice2_locked = "Seal the Greywoods & Stardell Passage Warrant at Greenton before traveling there.", no_greywoods_shire_route = "There is no direct route from here to that destination.", must_be_at_greenton_sack_0610 = "Return to Greenton and Sack Market for that.", must_be_at_strangeholms_0409 = "Travel to Strangeholms for that.", must_be_at_ashdown_0608 = "Travel to Ashdown for that.", must_be_at_stardell_falls_0804 = "Travel to Stardell Falls for that.", must_be_at_planar_fire_breach_0605 = "Travel to the Greywoods Planar Fire Breach for that.", must_be_at_rednut_snake_dens_0302 = "Travel to the Rednut River Snake Dens for that.", slice1_warrant_requires_two_shire_resolutions = "Resolve at least two Shire and Ashdown tasks before sealing the passage warrant.", must_be_at_stardell_or_greenton_for_debrief = "Return to Stardell Falls or Greenton to seal the chronicle.", greywoods_debrief_requires_slice2_resolutions = "Resolve at least two Greywoods and Rednut sites before sealing the chronicle.", stardell_sketches_not_ready = "Sketch Stardell Falls at zenith light before delivering notes to Mayor Holbein.", stardell_court_audience_required = "Hold audience with King Nilal and Lady Aerindel before sealing the Viz pact.",
	northeast_wilds_slice2_locked = "Seal the Northeast March Warrant at Crimson Hills before traveling there.", no_northeast_wilds_route = "There is no direct route from here to that destination.", missing_supply_stock = "The party does not have any of that supply in stock.", must_be_at_crimson_hills_2306 = "Return to the Crimson Hills ravine camp for that.", must_be_at_pixie_village_2203 = "Travel to the Pixie Village canopy for that.", must_be_at_black_stone_castle_2201 = "Travel to the Cursed Black-Stone Castle for that.", must_be_at_ant_warrens_2401 = "Travel to the Giant Ant Warrens for that.", outfitter_requires_crimson_hills_2306 = "Field outfitter supplies are sold only at the Crimson Hills ridge camp.", long_rest_requires_crimson_hills_camp = "You can take a long rest only at Halvdan's Crimson Hills ridge camp.", scout_or_relieve_crimson_ridge_before_long_rest = "Scout or relieve the Crimson Hills ravine encirclement before taking a long rest.", resolve_crimson_hills_and_pixie_village_first = "Resolve both the Crimson Hills ravine and the Pixie Village before sealing the march warrant.", full_moon_required_at_black_stone_castle_2201 = "The Black-Stone Castle curse wakes only under the full moon.", survey_ant_warrens_before_entering_queens_chamber = "Survey the river-valley ant warrens before descending into the Queen's Chamber.", reach_queens_chamber_before_testing_buried_cube = "Clear or slip past the Queen's Chamber brood before testing the buried cube.", debrief_requires_crimson_hills_or_cleared_castle = "Return to the Crimson Hills ridge or the cleared Black-Stone Castle to seal the chronicle.", resolve_black_stone_castle_and_ant_warrens_first = "Resolve both the Black-Stone Castle and the Giant Ant Warrens before sealing the chronicle.",
	honorable_men_cellar_location_unknown = "Uncover the Company of Honorable Men cellar entrance first.", abrams_coaster_charter_required = "Charter John Abrams's Grey Sea coaster at Abrams Wharves first.", deep_vault_descent_locked = "Decipher the deep-vault tally at the Temple of Thoth and secure the wax vault key first.", construct_gallery_blocks_scriptorium = "Clear or bind the Construct Gallery before descending to the Sunken Blood-Scriptorium.", blood_scriptorium_blocks_crucible = "Purge or banish the Sunken Blood-Scriptorium before entering the Viz Crucible.", no_route = "There is no direct route from here to that destination.", short_rest_unsafe_before_gallery_cleared = "Clear or bind the Construct Gallery before taking a short rest below.", long_rest_requires_merry_legs_suite = "You can take a long rest only in a rented suite at Merry Legs Banquet Hall.", insufficient_gp_for_suite = "The party does not have 10 gp for a suite at Merry Legs Banquet Hall.", wrong_vendor_location = "Visit that establishment to buy its supplies.", rare_signet_already_owned = "The party already owns Thil's High-Value Ward Signet.", prep_already_armed = "That preparation is already armed for the next battle.", prep_out_of_stock = "The party does not have any of that supply left.", must_be_at_merry_legs = "Return to Merry Legs Banquet Hall for that.", speak_with_brenna_first = "Speak with Brenna at the Merry Legs hearth first.", must_be_at_temple_of_thoth = "Visit the Temple of Thoth for that.", insufficient_gp_for_thoth_library = "The party does not have enough gold for the Temple of Thoth reading fee.", driftwood_royal_seal_required = "Recover the Royal Seal Necklace on Driftwood Isle first.", must_be_at_emporium = "Visit the Emporium of the Strange & Arcane for that.", must_be_at_abrams_quarter = "Visit Abrams Wharves and the caravan yard for that.", abrams_recommendation_required = "Earn a recommendation from Matthew Thanes or Thil the Cowled first.", insufficient_gp_for_abrams_charter = "The party does not have enough gold for John Abrams's coaster charter.", must_be_at_honorable_men_cellar = "Travel to the Company of Honorable Men cellar for that.", must_be_at_driftwood_isle = "Sail to Driftwood Isle for that.", must_be_at_thornbrush_island = "Sail to Thornbrush Island for that.", must_be_at_sandstone_island = "Sail to Sandstone Island for that.", must_be_at_deep_vault_gallery = "Descend to the Construct Gallery for that.", unseal_deep_vault_stair_first = "Present Warden Ilvaren's seal and clear the rubble-blocked stair first.", must_be_at_blood_scriptorium = "Descend to the Sunken Blood-Scriptorium for that.", survey_scriptorium_first = "Survey the sealed retorts and courtyard mirror-shafts first.", must_be_at_viz_crucible = "Descend to Atacyl's Sealed Viz Crucible for that.", inspect_crucible_plinth_first = "Inspect the empty velvet plinth and trial notes first.", all_three_deep_vaults_must_be_cleared_first = "Clear all three Deeper Undercastle vaults before sealing the Civic Accord."}
static func _said(text: String) -> String:
	if not RegEx.create_from_string("^[a-z0-9]+(_[a-z0-9]+)+(:\\S*)?$").search(text): return text
	var code := text.get_slice(":", 0)
	return CODES.get(code, code.left(1).to_upper() + code.substr(1).replace("_", " ") + ".")

static func _why(data: Variant) -> String:
	var d: Variant = data.get("detail") if data is Dictionary else null
	if d is String: return _said(d)
	if d is Array: return "; ".join(d.map(func(x: Variant) -> String: return x.msg if x is Dictionary and x.get("msg") is String else "Invalid input"))
	if d is Dictionary and d.get("message") is String: return d.message
	return "Request failed"

## Takes a state if it is not older than the one we have.
func take(s: Dictionary) -> bool:
	if s.get("view") is Dictionary and s.has("maps"): return _take_campaign(s)
	var game: String = s.get("session_instance", "")
	if state:
		if game != "" and _old_games.has(game): return false
		var cur: String = state.get("session_instance", "")
		if cur == game and state.get("state_revision", -1) > s.get("state_revision", 0): return false
		if cur != "" and cur != game: _old_games[cur] = true
	campaign = {}
	room = {}
	_show(s)
	return true

func _show(s: Dictionary) -> void:
	state = s
	if _newly:
		_newly = false
		fresh.emit()
	changed.emit(s)

# ---------------------------------------------------------------- the campaign
func _take_campaign(v: Dictionary) -> bool:
	var game: String = v.get("session_instance", "")
	if _old_games.has(game): return false
	if campaign and campaign.session_instance == game:
		if campaign.state_revision > v.state_revision: return false
		if campaign.state_revision == v.state_revision and campaign.id == v.id and campaign.revision > v.revision: return false
	elif state and state.get("session_instance", "") != "" and state.get("session_instance", "") != game: _old_games[state.session_instance] = true
	if arena(v) or v.view.mode != "explore" or not campaign or campaign.id != v.id or campaign.view.location != v.view.location or not may_walk(v): room = {}
	campaign = v
	var s := shown(v, room)
	if room and s.mode == "explore" and not _newly: return true      # where the hero can walk now is asked next; until then the map stays as it is
	_show(s)
	return true

## The room map may be open: something is moving there, or the server says there is one.
static func may_walk(v: Dictionary) -> bool: return v.get("quiet_movement") is Dictionary or v.get("room_map_available", false)

## What is fought or cast on a map now: [which of the three, its state], or [].
static func arena(v: Dictionary) -> Array:
	for k: String in ["quiet_cast", "object_round"]: if v.get(k) is Dictionary and v[k].get("game") is Dictionary: return [k, v[k].game]
	return ["combat", v.combat] if v.get("combat") is Dictionary else []

## The campaign as the rest of the game knows a state.
static func shown(v: Dictionary, room_: Dictionary) -> Dictionary:
	var a := arena(v)
	if a:
		var s: Dictionary = a[1].duplicate()
		s.campaign = v
		s.arena = a[0]
		s.mode = "combat"
		var over: Variant = v.view.get("accept_defeat") if a[0] == "combat" else null
		s.accept_defeat = {label = over.label.text, confirmation = over.confirmation.text if over.get("confirmation") is Dictionary else ""} if over is Dictionary else null
		return s
	var walk: Variant = room_.get("view") if room_.get("view") is Dictionary else v.get("quiet_movement")
	if walk is Dictionary and (walk.get("pending") is Dictionary or room_):
		var s: Dictionary = walk.game.duplicate()
		s.merge({campaign = v, arena = "room", walk = walk, room = room_, mode = "combat"}, true)
		return s
	if room_.has("last"): return _still(v, room_)
	var heroes: Array = v.party.map(func(p: Dictionary) -> Dictionary: return {id = p.unit.id, name = p.record.name, kind = p.unit.kind, portrait = p.unit.get("portrait"), hp = p.unit.hp, hp_max = p.unit.hp_max, hp_max_reduction = p.unit.get("hp_max_reduction", 0), downed = p.unit.hp <= 0})
	return {mode = "explore", deployment_pending = false, campaign = v, arena = "", room = room_, party = heroes, units = v.party.map(func(p: Dictionary) -> Dictionary: return p.unit), advancement = v.advancement, spell_choices = v.spell_choices,
		session_instance = v.session_instance, state_revision = v.state_revision, scenario_id = v.scenario_id, saved_party_id = v.party_id}

## The room as it was seen last, with the hero where the way ended: until the server has said where one can walk from there.
static func _still(v: Dictionary, room_: Dictionary) -> Dictionary:
	var s: Dictionary = room_.last.duplicate()
	var pb := playback_of(s)
	if pb.get("path"): s.units = s.units.map(func(u: Dictionary) -> Dictionary: return u.merged({position = (u.position as Dictionary).merged(pb.path[-1], true)}, true) if u.id == pb.get("unit_id") else u)
	s.merge({campaign = v, room = room_, playback = null, move_playback = null, pending_decision = null, walk = {hero = room_.hero, heroes = v.party.map(func(p: Dictionary) -> String: return p.unit.id), destinations = [], object_attacks = [], pending = null, loads = true}}, true)
	return s

## The room map is open, and the server is still being asked where one can walk.
static func loads(s: Dictionary) -> bool: return s.get("room", {}) != {} and (s.arena == "" or s.arena == "room" and s.walk.get("loads", false))

## Opens the room map, or closes it with null.  hero: who walks first; action: only attacks for this choice are offered.
func open_room(hero: Variant, action: Variant = null) -> void:
	var now: Variant = campaign.get("quiet_movement")
	room = {hero = now.hero if now is Dictionary else hero, action = action} if hero else {}
	_show(shown(campaign, room))
	if hero: await walker(room.hero)

## Asks where another hero can walk.  The server is only asked, nothing changes.
func walker(hero: String) -> void:
	room.hero = hero
	var now: Variant = campaign.get("quiet_movement")
	if now is Dictionary and now.hero == hero:
		room.erase("view")
		_show(shown(campaign, room))
		return
	var about := [campaign.id, campaign.revision, hero]
	var a := await ask(HTTPClient.METHOD_GET, "/campaigns/%s/quiet-movement?hero=%s" % [campaign.id, hero.uri_encode()], null, LONG)
	if not campaign or not room or about != [campaign.id, campaign.revision, room.hero]: return      # something else is shown by now
	room.erase("last")
	if a.ok and a.data is Dictionary: room.view = a.data
	else: room = {}
	_show(shown(campaign, room))
	if not room: refused.emit("The room map is unavailable." if a.ok else a.error if a.error else "Could not open the room map.")

## A choice for the campaign that belongs to no fight.
func intend(intent: Dictionary) -> bool: return await _of_campaign("intent", {intent = intent})

func _of_campaign(path: String, body: Dictionary) -> bool:
	body.revision = campaign.revision
	var hero: Variant = room.get("hero")
	if room and state.get("arena") == "room" and not state.walk.get("loads", false): room.last = state
	room.erase("view")
	var a := await ask(HTTPClient.METHOD_POST, "/campaigns/%s/%s" % [campaign.id, path], body, LONG)
	if a.ok: take(a.data)
	else: await fetch()      # look again, do not guess
	if room and arena(campaign).is_empty() and not campaign.get("quiet_movement") is Dictionary: await walker(hero)      # the same hero goes on walking
	if not a.ok: refused.emit(a.error)
	return a.ok

## By which way a choice made on a map goes to the campaign (buildCampaignActionDispatch).
func _dispatch(action: Dictionary, now: Dictionary) -> Array:
	var with := {action = action}
	if now: with.merge({playback_id = now.id, playback_epoch = state.get("playback_epoch")})
	if action.type == "intent": return ["intent", {intent = action.intent}]
	match state.get("arena", ""):
		"quiet_cast", "object_round":
			var of: Dictionary = campaign[state.arena]
			return ["intent", {intent = {type = state.arena + "_continue", transaction_id = of.transaction_id, round_revision = of.round_revision}.merged(with)}]
		"room": return ["intent", {intent = {type = "quiet_move_continue", transaction_id = state.walk.pending.transaction_id, movement_revision = state.walk.pending.movement_revision}.merged(with)}]
		"": return ["intent", {intent = {type = action.type, action = action}}]      # a new level, spells that were chosen
	if action.type == "accept_defeat": return ["intent", {intent = action}]
	return ["combat", with]

func _game(method: int, path: String, body: Variant = null) -> bool:
	var a := await ask(method, path, body)
	if a.ok:
		take(a.data)
		return true
	if a.code == 409: await fetch()      # out of date: look again, do not guess
	refused.emit(a.error)
	return false

func fetch() -> bool:
	if campaign:
		var c := await ask(HTTPClient.METHOD_GET, "/campaigns/active", null, LONG)
		if c.ok and c.data is Dictionary: take(c.data)
		return c.ok
	var a := await ask(HTTPClient.METHOD_GET, "/game/state")
	if a.ok: take(a.data)
	return a.ok

## What this session is playing, whatever it is; for the menus.  Answers why the server does not say, or "".
func look() -> String:
	var a := await ask(HTTPClient.METHOD_GET, "/game/state")
	if not a.ok: return a.error
	room = {}
	var c := await ask(HTTPClient.METHOD_GET, "/campaigns/active", null, LONG)
	if not c.ok: return c.error
	take(c.data if c.data is Dictionary else a.data)
	return ""

## Starts a sandbox fight or a demonstration: "encounter=attacking&approach=S", "troll_demo=true".
var _newly := false
func begin(how := "encounter=attacking&approach=S") -> bool:
	_newly = true
	var good := await _game(HTTPClient.METHOD_POST, "/game/init?" + how)
	_newly = false
	return good

## Begins a scenario with the player's own heroes.  Answers why it does not work, or "".
func start(scenario: String, heroes: Array) -> String: return await enter("/game/start", {scenario_id = scenario, party_ids = heroes}, "Could not start")

## Asks for another game than the one that is played: a scenario, the next adventure of a party, a saved game.  Answers why it does not work, or "".
func enter(path: String, body: Variant, otherwise: String) -> String:
	var a := await ask(HTTPClient.METHOD_POST, path, body, LONG if path.begins_with("/campaign") else 15.0)
	if not a.ok: return a.error if a.error else otherwise
	_newly = true
	take(a.data)
	_newly = false
	return ""

static func playback_of(s: Dictionary) -> Dictionary:
	if s.get("playback") is Dictionary: return s.playback
	if s.get("move_playback") is Dictionary: return (s.move_playback as Dictionary).merged({kind = "move"})
	return {}

## A choice of the player.  playback: the one it belongs to, if any.
func act(action: Dictionary, playback := {}) -> bool:
	var now := playback if playback else playback_of(state)
	if campaign:
		var way := _dispatch(action, now)
		return await _of_campaign(way[0], way[1])
	var body := {action = action}
	if now:
		body.playback_id = now.id
		body.playback_epoch = state.get("playback_epoch")
	return await _game(HTTPClient.METHOD_POST, "/game/action", body)

## The game that was played is gone.
func forget() -> void:
	state = {}
	campaign = {}
	room = {}

## The server was started again at another address: everything known about the old one is over.
func move_to(url_: String) -> void:
	url = url_
	_known = false
