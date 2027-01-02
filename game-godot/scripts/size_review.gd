extends "res://scripts/placements.gd"
## Separate viewer for the sizing pass. Every battlefield, route and distance
## comes from the disposable backend projection, including the live comparison.
const STUDY := "res://build/sizes.json"
const NOTES := {
	bandits = ["Drowned Mill  ·  Flooded cellar", "Two bandits shoot from dry ledges above the flooded floor.", "Keep the crossfire close. A larger cellar would turn a short wade under fire into a long crossing."],
	row_skeletons = ["Hollowbeck  ·  Cemetery", "Nine opened graves lie along one wall. Three skeletons guard the row.", "The party can pass either end of the stones. Extra ground would put the fight in the rest of the cemetery."],
	adit = ["Hollowbeck  ·  Mine entrance", "Two zombies stand inside a narrow tunnel mouth. The guard sits on a crate.", "Keep the guard and crates within a few steps of each other. The fight takes place at the threshold."],
	dig_floor = ["Hollowbeck  ·  Excavation", "A plank ramp leads up through spoil. Lanterns hang over the work.", "Keep the ramp, captives and workbench within reach of the dig face. The cavern already has two ways around the heaps."],
	pen_guard = ["Hollowbeck  ·  Powder store", "An iron door bars a dry store where four villagers are chained.", "The guard can intercept a rescue here. A longer approach would leave the captives in the middle of an empty hall."],
	ghoul = ["Hollowbeck  ·  Old crypt", "A single ghoul feeds among eleven stone shelves in a small vault.", "Keep the shelves and the ghoul within the same pool of torchlight. The review party carries a lit torch."],
	scriptorium = ["Castle Intrigue  ·  Deep vault", "Retorts line a dry stone room beneath shuttered mirror shafts.", "Keep the inferred writing table within reach of both aisles. The shutters stay closed."],
	farm = ["Ostrobard  ·  1503", "Hippogriffs have broken into Egbert’s muddy yard.", "Keep both runs around the sty. The flock can cross the yard without blocking either pen."],
	silver = ["Dragon Mountain  ·  1902", "A wyvern and manticore patrol a burned mining settlement.", "Keep the long haul road between the foundations. The carts break up the approach to the closed mine."],
	forge = ["Western Wilds  ·  0105", "An earth elemental rises from the cold forge floor beside a fractured pit wall.", "The encounter fields two guardians. Keep the wide aisles so both can pass on either side of the anvil."],
}

func _ready() -> void:
	_setup_viewer()
	var args := Cli.read()
	if not FileAccess.file_exists(STUDY):
		push_error("Prepare the size review with size-review.cmd.")
		get_tree().quit(1)
		return
	openings = JSON.parse_string(FileAccess.get_file_as_string(STUDY))
	if openings.size() != TITLES.size() or not openings[6].has("resized"):
		push_error("Rebuild the size review data.")
		get_tree().quit(1)
		return
	for info: Dictionary in openings:
		if not info.has("campaign"): continue
		info.live = Link.shown(info.campaign,{})
		var site := REGIONS.site_for(info.live)
		if site != info.key:
			push_error("Unexpected campaign opening for " + info.key)
			get_tree().quit(1)
			return
		if info.has("resized"):
			info.previous_floor = Link.shown(info.campaign.merged({combat = info.open_floor},true),{})
	_show(int(args.get("map", 1 if args.has("shots") else 7))-1)
	_apply_options(args)

func _before() -> void:
	if _resized(): super()

func _layout_options() -> void:
	if _resized():
		super()
	else:
		_label("KEEP    " + _size(_opening()),15,GOLD)

func _messages() -> Array:
	if _resized(): return super()
	var info: Dictionary = openings[page]
	var note: Array = NOTES[info.key]
	var state: Dictionary = info.live
	var title := "Keep "+_size(state)+"    ·    %.0f × %.0f m" % [state.width*Kinds.TILE,state.height*Kinds.TILE]
	var trip := "Shortest hero approach in squares\nLive %.2f" % info.costs[0]
	return [note[0], note[1], title, note[2], "Movement", trip, "F   Trace a hero’s approach"]

func _check() -> void:
	var ok := true
	for i in openings.size():
		_show(i)
		if _resized():
			ok = _check_placement() and ok
		else:
			var initial := battle.state
			_press(KEY_TAB)
			ok = ok and battle.state == initial and not entries.is_empty()
			for row in entries: ok = ok and not row.reason
		await get_tree().process_frame
	print("Size review ", "passed" if ok else "FAILED")
	get_tree().quit(0 if ok else 1)
