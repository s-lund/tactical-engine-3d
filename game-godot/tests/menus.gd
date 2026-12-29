extends Node
## The menus and the creator when something goes wrong, with half finished things over a restart, by keyboard alone, and with very long lists and texts.
##   godot --headless --path game-godot res://tests/menus.tscn                                                    only the checks, about 20 s
##   godot --path game-godot res://tests/menus.tscn -- --out <folder> --size 1920x1080      also a picture of every screen; look at each one
##   ... --only look      only this part, or several with a comma: creator, look, chance, lists, saves.  Each can run at the same time as the others
##   ... --old <copy of a data folder>      instead of all this: tries every save in it.  It is changed by that, so never give it a folder that somebody plays with
## Starts a rules server of its own (folder for heroes: user://menus_test, emptied before).
var host := Host.new()
var link := Link.new()
var menus: Menus
var args := Cli.read()
var bad := 0
var good := 0
var shots := 0
var many := 0      ## heroes

func _ready() -> void:
	HeroShape.folder = "user://figures_of_tests"
	var s: String = args.get("size", "1920x1080")
	get_window().size = Vector2i(int(s.get_slice("x", 0)), int(s.get_slice("x", 1)))
	Ui.fit(get_window())
	var data := ProjectSettings.globalize_path("user://menus_test%d" % OS.get_process_id())
	var file := data + ".json"
	if args.has("old"): data = args.old
	add_child(host)
	add_child(link)
	menus = _fresh(file)
	if args.has("old"):
		await _old(data)
		return
	await _first_start(data)
	var saves_data := data + "_saves"
	var parts: PackedStringArray = (args.get("only", "creator,look,chance,lists,road,saves") as String).split(",")
	for part: String in parts: match part:
		"creator": await _creator()
		"look": await _look()
		"chance": await _chance()
		"road": await _road()
		"saves":
			if parts.size() > 1:
				host.set_process(false)
				OS.kill(host.pid)
				await get_tree().create_timer(.2).timeout
				link.state = {}
				menus.ready_ = false
				menus.screen = "menu"
				host.start({data = saves_data})
				while not menus.ready_: await get_tree().process_frame
				await quiet()
				await _saves(saves_data)
			else: await _saves(data)
		"lists":
			await _heroes()
			await _keyboard()
			await _broken()
			await _kept(file)
			await _server_dies()
			await _long()
	OS.kill(host.pid)
	host.set_process(false)
	await get_tree().create_timer(.5).timeout
	OS.move_to_trash(data)
	if DirAccess.dir_exists_absolute(saves_data): OS.move_to_trash(saves_data)
	if FileAccess.file_exists(file): DirAccess.remove_absolute(file)
	print("menus: %d checks good, %d faults, %d pictures" % [good, bad, shots])
	get_tree().quit(1 if bad else 0)

func _fresh(file: String) -> Menus:
	var m := Menus.new(link)
	m.file = file
	m.take_kept()
	add_child(m)
	return m

func check(right: bool, what: String) -> void:
	if right: good += 1
	else:
		bad += 1
		print("FAULT ", what, "   [%s, %s]" % [menus.screen, menus.error])

func quiet() -> void:
	var still := 0
	while still < 3:
		await get_tree().process_frame
		still = 0 if link.get_children().any(func(n: Node) -> bool: return n is HTTPRequest and not n.is_queued_for_deletion()) or menus.busy else still + 1

func shot(what: String) -> void:
	if not args.has("out"): return
	shots += 1
	for i in 3: await get_tree().process_frame
	await Cli.save(get_viewport(), (args.out as String).path_join("%02d_%s.jpg" % [shots, what]))

func find(name_: String) -> Control: return menus.root.find_child(name_.validate_node_name(), true, false)
func press(name_: String) -> void:
	var b := find(name_) as BaseButton
	check(b != null and not b.disabled, "button " + name_)
	if b and not b.disabled: b.pressed.emit()
	await quiet()
func key(code: Key, shift := false) -> void:
	for down: bool in [true, false]:
		var k := InputEventKey.new()
		k.keycode = code
		k.physical_keycode = code
		k.shift_pressed = shift
		k.pressed = down
		get_viewport().push_input(k, true)
	await quiet()
func to_step(id: String) -> void:
	for i in HeroDraft.STEPS.size(): if HeroDraft.STEPS[i][0] == id: menus.creator.d.step = i
func says(text: String) -> bool: return menus.root.find_children("*", "Label", true, false).any(func(l: Label) -> bool: return text in l.text)
func focus() -> String:
	var c := get_viewport().gui_get_focus_owner()
	return c.name if c else &""

# ---------------------------------------------------------------- checks
func _first_start(data: String) -> void:
	await shot("credits")
	check(says(Menus.NOTICE), "the text of the credits")
	check(says(Menus.BLACKMARSH), "the credit for Blackmarsh")
	await key(KEY_ESCAPE)
	check(menus.screen == "credits", "Esc does not skip the credits")
	await press("Dismiss")
	await shot("menu_server_starts")
	check(says("Starting the rules server"), "says that the server starts")
	check((find("NewGame") as Button).disabled and not (find("Quit") as Button).disabled, "only Quit before the server is there")
	host.ready_at.connect(func(url: String) -> void:
		link.move_to(url)
		menus.server_ready())
	host.died.connect(func() -> void: menus.server_gone("The rules server stopped. It is being started again."))
	host.start({data = data})
	while not menus.ready_: await get_tree().process_frame
	await quiet()
	check(not (find("NewGame") as Button).disabled and (find("Load") as Button).disabled and says("No saved games yet"), "the menu is usable")
	await shot("menu")
	await press("Parties")
	check(says("No saved parties yet."), "no parties")
	await shot("parties_none")
	await press("Back")
	await press("NewGame")
	check(menus.root.find_children("Scenario_*", "Button", true, false).filter(func(b: Button) -> bool: return not b.disabled).map(func(b: Button) -> String: return b.name) == ["Scenario_sandbox", "Scenario_drowned_mill", "Scenario_hollowbeck", "Scenario_blackmarsh_opening"], "what can be started")
	var later := menus.root.find_children("Scenario_*", "Button", true, false).filter(func(b: Button) -> bool: return b.disabled)
	check(later.all(func(b: Entry) -> bool: return b.says.has(Menus.LATER)), "says what cannot be started yet")
	await shot("adventures")
	await press("Scenario_sandbox")
	check((find("StartParty") as Button).disabled, "no start without heroes")
	await shot("party_none")

func _creator() -> void:
	await press("CreateHero")
	check(focus() == "HeroName", "the name has the keyboard")
	await shot("name")
	for c: String in "Mirabel":
		var k := InputEventKey.new()
		k.unicode = c.unicode_at(0)
		k.pressed = true
		get_viewport().push_input(k, true)
	await quiet()      # the field tells its text a little later
	check(menus.creator.d.draft.name == "Mirabel", "typing the name")
	await key(KEY_ENTER)
	check(menus.creator._step() == "species", "Enter goes on from the name")
	for s: String in ["tiefling", "dragonborn"]:
		await press("Pick_species_" + s)
		await shot("species_" + s)
	await press("Next")
	check(menus.creator._step() == "look" and says("this species keeps the figure of its portrait") and menus.creator.page.stand.actor != null and find("LookUndo") == null and menus.creator.d.draft.look == null, "a dragonborn has no look of its own")
	await shot("look_dragonborn")
	await press("Next")
	for c: String in ["fighter", "paladin", "druid", "wizard"]:
		if c != "fighter": await press("Pick_class_" + c)
		await shot("class_" + c)
	await press("Next")
	await press("Pick_background_sage")
	await shot("background")
	await press("Pick_increases_plus1_all")
	await shot("background_all_three")
	await press("Next")
	await press("Less_intelligence")
	check((find("Next") as Button).disabled and says("Spend all 27 points"), "why the scores are not complete")
	await shot("scores_left")
	await press("ResetScores")
	await press("Next")
	await press("Tick_skill_" + menus.creator.d.klass().skill_list.filter(func(x: String) -> bool: return not x in menus.creator.d.background().skills)[0])
	await shot("skills")
	menus.creator.d.patch({class_skills = []})
	menus.draw()
	await press("Next")
	await shot("equipment")
	await press("Next")
	await shot("spells_wizard_cantrips")
	await press("List_spellbook")
	await shot("spells_wizard_book")
	await press("List_prepared")
	await shot("spells_wizard_prepared")
	await press("List_gift")
	await shot("spells_background")
	await press("Next")
	check(menus.creator.preview.size() > 0, "the review")
	await shot("confirm")
	check(menus.creator.portraits.size() == 34, "all 34 portraits are offered")
	await press("Portrait_sorcerer")
	check(menus.creator.preview.record.kind == "sorcerer" and menus.creator.preview.record.get("portrait") == null, "the portrait is taken over")
	await shot("confirm_portrait")
	await press("Portrait_tiefling_female_warlock")
	check(menus.creator.preview.record.get("portrait") == "tiefling_female_warlock" and menus.creator.preview.record.kind == "mage", "a standalone portrait keeps the suggested figure")
	await shot("confirm_standalone_portrait")
	await press("CreateDone")
	check(menus.screen == "party" and menus.heroes.size() == 1 and menus.party_ids.size() == 1 and menus.heroes[0].get("portrait") == "tiefling_female_warlock", "the new hero is in the party")

## Until the figure is worked out.
func made() -> void:
	while menus.creator.page.stand.busy(): await get_tree().process_frame
	for i in 40: await get_tree().process_frame      # the camera is where it wants to be

func now() -> Dictionary: return menus.creator.d.draft.look

func _look() -> void:
	menus.create_return = "menu"
	menus.go("create")
	await quiet()
	menus.creator.d = menus.creator._anew()
	menus.creator.d.draft.name = "Mirabel"
	to_step("species")
	menus.draw()
	await press("Next")
	var stand := menus.creator.page.stand
	check(menus.creator._step() == "look" and stand != null and (find("LookUndo") as Button).disabled, "a human has a look, and nothing to undo yet")
	await made()
	await shot("look_body_male")
	check(stand.actor is HeroModel, "the figure is there")
	await press("Pick_look_body_female")
	check(now().face == "female" and now().body == "female", "an untouched hero gets the whole other start")
	await made()
	await shot("look_body_female")
	var s := find("Slide_height") as HSlider
	s.value = 1
	s.value = .5
	s = find("Slide_build") as HSlider
	s.value = -.8
	await made()
	check(now().height == .5 and now().build == -.8, "height and build")
	await shot("look_size")
	await press("LookUndo")
	check(now().build == 0 and now().height == .5, "one step back takes back the last slider only")
	await press("LookUndo")
	check(now().height == 0, "the whole way of a slider is one step")
	await press("Look_face")
	await made()
	await shot("look_face")
	for k: Array in [["nose_long", 1.0], ["jaw", .8], ["age", 1.0], ["eye_size", .02]]: (find("Slide_" + k[0]) as HSlider).value = k[1]
	check(now().sliders == {nose_long = 1.0, jaw = .8, age = 1.0}, "sliders of the face, near the middle is the middle: %s" % now().sliders)
	await made()
	await shot("look_face_moved")
	await press("Pick_look_face_dwarf")
	check(now().face == "dwarf" and now().body == "female" and now().sliders.size() == 3, "another face keeps the sliders")
	await press("Look_beard")
	await press("Pick_look_beard_full")
	await press("Look_hair")
	await press("Pick_look_hair_braids")
	await made()
	await shot("look_hair")
	await press("Pick_look_hair_half_tail")
	await press("Look_beard")
	await press("Pick_look_beard_three_braids")
	await made()
	check(now().hair == "half_tail" and now().beard == "three_braids", "hair and beard are chosen on two pages")
	await shot("look_beard")
	await press("Look_hair")
	await press("Pick_look_hair_temple_plaits")
	await press("Look_beard")
	await press("Pick_look_beard_single_plait")
	await made()
	check(now().hair == "temple_plaits" and now().beard == "single_plait", "braids can be combined on a dwarf face")
	await shot("look_plaits")
	await press("Look_face")
	await press("Pick_look_face_female")
	check(now().beard == null, "no beard for this face")
	await press("Look_beard")
	check(says("There is no beard for this face.") and find("Pick_look_beard_full") == null, "and the page says so")
	await press("Look_face")
	await press("LookReset")
	check(now().sliders == {}, "Reset face")
	await press("Look_hair")
	await press("Pick_look_hair_braided_crown")
	await made()
	check(now().hair == "braided_crown" and now().beard == null, "crown braid on a female face")
	await shot("look_hair_female")
	await press("Pick_look_hair_half_crown")
	await made()
	check(now().hair == "half_crown", "half-crown braids on a female face")
	await shot("look_hair_half_crown")
	await press("Look_colours")
	await press("Pick_look_skin_brown")
	await press("Pick_look_eyes_green")
	await press("Pick_look_hair_colour_auburn")
	var p := find("Own_skin") as ColorPickerButton
	await made()
	await shot("look_colours")
	p.color_changed.emit(Color("#8a7fae"))
	check(now().skin == "#8a7fae" and says("Own color"), "a color of one's own")
	await made()
	await shot("look_own_colour")
	p.get_popup().popup_centered()
	await shot("look_picker")
	p.get_popup().hide()
	await quiet()
	await _look_species()

## Species-specific appearance flows: Goliath (ancestries + markings), Orc (underbite/nose_flat + tusks + beards + scars), Tiefling (legacies + horns + solid eyes + Small size).
func _look_species() -> void:
	# ---- Goliath: Giant Ancestry switches update untouched look; editing markings locks untouched state; switching back to human clears markings
	menus.creator.d = menus.creator._anew()
	menus.creator.d.draft.name = "Kaelen"
	to_step("species")
	menus.draw()
	await press("Pick_species_goliath")
	check(HeroLook.good(now()) and now().get("markings") == "cloud_swirls", "goliath starts with first ancestry (cloud) defaults: %s" % now())
	await press("Pick_lineage_frost")
	check(now().get("markings") == "frost_shards" and now().skin == "#8fa4b2", "untouched goliath updates on frost ancestry switch")
	await press("Pick_lineage_stone")
	check(now().get("markings") == "lithic_bands" and now().skin == "#7d8388", "untouched goliath updates on stone ancestry switch")
	await press("Next")
	await made()
	await shot("look_goliath_body")
	await press("Look_face")
	await press("Pick_look_markings_ember_veins")
	check(now().get("markings") == "ember_veins", "goliath markings picker")
	await made()
	await shot("look_goliath_face")
	await press("Look_colours")
	await press("Pick_look_marking_colour_ember")
	check(now().get("marking_colour") == "#9e4a32", "goliath marking color picker")
	await made()
	await shot("look_goliath_colours")
	await press("Previous")
	await press("Pick_lineage_storm")
	check(now().get("markings") == "ember_veins", "edited goliath keeps custom markings on ancestry change")
	await press("Pick_species_human")
	check(not now().has("markings") and not now().has("marking_colour"), "switching goliath back to human clears markings")

	# ---- Orc: underbite + nose_flat sliders, tusk switching, beard compatibility, scars, Reset face
	menus.creator.d = menus.creator._anew()
	menus.creator.d.draft.name = "Morg"
	to_step("species")
	menus.draw()
	await press("Pick_species_orc")
	check(HeroLook.good(now()) and now().get("tusks") == "prominent", "orc starts with prominent tusks")
	await press("Next")
	await press("Look_face")
	(find("Slide_underbite") as HSlider).value = 1.0
	(find("Slide_nose_flat") as HSlider).value = 0.8
	check(is_equal_approx(now().sliders.get("underbite", 0.0), 1.0) and is_equal_approx(now().sliders.get("nose_flat", 0.0), 0.8), "orc underbite and nose_flat sliders work")
	await press("Pick_look_tusks_curved")
	check(now().get("tusks") == "curved", "orc tusk switching")
	await press("Pick_look_markings_scar_brow")
	check(now().get("markings") == "scar_brow", "orc scar picker")
	await made()
	await shot("look_orc_face_tab")
	await press("Look_beard")
	await press("Pick_look_beard_forked")
	check(now().beard == "forked" and now().get("tusks") == "curved", "orc beard keeps tusks")
	await made()
	await shot("look_orc_face")
	await press("Look_face")
	await press("LookReset")
	check(now().sliders == HeroLook.ORC_SLIDERS, "Reset face restores orc baseline sliders")
	await press("LookChanceAll")
	check(HeroLook.good(now()), "orc Random everything stays valid")

	# ---- Tiefling: Fiendish Legacies, horns + horn color, solid/standard eye toggle, gazelle Head framing, Small size
	menus.creator.d = menus.creator._anew()
	menus.creator.d.draft.name = "Vex"
	to_step("species")
	menus.draw()
	await press("Pick_species_tiefling")
	check(HeroLook.good(now()) and now().get("horns") == "wide_bull" and now().get("eye_style") == "solid", "tiefling starts with first legacy (abyssal) defaults")
	await press("Pick_lineage_chthonic")
	check(now().get("horns") == "ram_curled" and now().skin == "#6a3e63", "untouched tiefling updates on chthonic legacy")
	await press("Pick_lineage_infernal")
	check(now().get("horns") == "swept_back" and now().skin == "#9e2b2b", "untouched tiefling updates on infernal legacy")
	await press("Next")
	await press("Look_face")
	await press("Pick_look_horns_gazelle_ridged")
	check(now().get("horns") == "gazelle_ridged", "tiefling horn picker")
	await press("LookHead")
	await made()
	await shot("look_tiefling_gazelle")
	await press("Look_colours")
	await press("Pick_look_eye_style_standard")
	check(not now().has("eye_style"), "tiefling eye style toggles to standard")
	await press("Pick_look_eye_style_solid")
	check(now().get("eye_style") == "solid", "tiefling eye style toggles back to solid")
	await press("Pick_look_horn_colour_bone")
	check(now().get("horn_colour") == "#b8aa94", "tiefling horn color picker")
	await made()
	await shot("look_tiefling_colours")
	await press("Previous")
	await press("Pick_size_small")
	await press("Next")
	await press("Look_body")
	await press("LookWhole")
	var cm := HeroLook.centimetres(now(), "tiefling", "small")
	check(cm >= 105 and cm <= 145, "small tiefling centimetres in SRD 3-4 ft range: %d" % cm)
	await made()
	await shot("look_tiefling_small")
	await press("LookChanceAll")
	check(HeroLook.good(now()), "tiefling Random everything stays valid")
	menus.creator.page.leave()

## Chance, the keyboard and other species in the step for body and face.
func _chance() -> void:
	menus.create_return = "menu"
	menus.go("create")
	await quiet()
	menus.creator.d = menus.creator._anew()
	menus.creator.d.draft.name = "Mirabel"
	to_step("look")
	menus.draw()
	var stand := menus.creator.page.stand
	for t: String in ["body", "face", "hair", "beard", "colours"]:
		await press("Look_" + t)
		for i in 5:
			await press("LookChance")
			check(HeroLook.good(now()), "chance gives a look that can be built: %s" % now())
	await press("LookHead")
	for i in 4:
		await press("LookChanceAll")
		await made()
		await shot("look_chance_%d" % i)
	var was := now().duplicate(true)
	menus.by_keyboard = true
	var yaw := stand.yaw
	await key(KEY_E)
	check(stand.yaw > yaw, "E turns the figure")
	await press("Look_face")
	for i in 40: if not focus().begins_with("Slide_"): await key(KEY_TAB)
	var before: float = now().sliders.get("head_wide", 0.0)
	await key(KEY_RIGHT if before < .8 else KEY_LEFT)
	check(focus() == "Slide_head_wide" and not is_equal_approx(now().sliders.get("head_wide", 0.0), before), "arrows move a slider: " + focus())
	await key(KEY_DOWN)
	check(focus() == "Slide_face_long", "down goes to the next slider: " + focus())
	await shot("look_keyboard")
	await press("LookUndo")
	check(now() == was, "undo after the keyboard")
	await press("Previous")
	check(menus.creator.page.stand == null, "the figure is put away")
	await press("Pick_species_elf")
	check(now().sliders.get("ear_point") == HeroLook.ELF.ear_point, "an elf gets pointed ears")
	await press("Next")
	await press("LookHead")
	await made()
	await shot("look_elf")
	await press("Previous")
	await press("Pick_species_human")
	check(not now().sliders.has("ear_point"), "and a human does not keep them")
	menus.creator.d = menus.creator._anew()
	menus.creator.d.choose_species("dwarf")
	to_step("look")
	menus.draw()
	await made()
	check(find("Pick_look_body_dwarf") == null, "one body needs no choice")
	await shot("look_dwarf")
	await press("Look_face")
	await made()
	await shot("look_dwarf_face")
	menus.creator.d = menus.creator._anew()
	menus.go("menu")
	check(menus.creator.page.stand == null, "leaving puts the figure away")

func _heroes() -> void:      # one of each class, through the calls of the creator
	if menus.creator.d.options.is_empty():      # this part alone
		menus.go("create")
		await quiet()
	menus.go("party")
	await quiet()
	var i := 0
	var before := menus.heroes.size()
	for k: Dictionary in menus.creator.d.options.classes:
		if not k.selectable: continue
		var d := HeroDraft.new()
		d.take_options(menus.creator.d.options)
		d.choose_species(d.options.species[i % d.options.species.size()].id)
		d.choose_class(k.id)
		d.draft.name = ["Aldric of the Three Rivers and the Broken Bridge", "Bryn", "Cael", "Dunja Eisenherz-Wolkenstein"][i % 4]
		var a := await link.ask(HTTPClient.METHOD_GET, "/meta/spell-options?class_id=%s&divine_order=%s&primal_order=%s" % [k.id, d.draft.divine_order, d.draft.primal_order])
		d.take_spells(d.key(), a.data)
		a = await link.ask(HTTPClient.METHOD_POST, "/characters", d.hero())
		check(a.ok, "%s: %s" % [k.id, a.error])
		i += 1
	menus.refresh()
	await quiet()
	check(menus.heroes.size() == before + 12, "all heroes are listed")
	many = menus.heroes.size()
	if menus.party_ids.is_empty(): await press("Hero_" + menus.heroes[0].id)
	for n: int in [3, 5, 7]: await press("Hero_" + menus.heroes[n].id)
	check(menus.party_ids.size() == 4 and (find("Hero_" + menus.heroes[1].id) as Button).disabled, "not more than four")
	await shot("party_full")
	await press("Fold_" + menus.heroes[0].id)
	await shot("party_review")
	await press("Back")
	await press("Back")
	await press("Parties")
	await press("CreateParty")
	check(menus.party_ids.is_empty() and (find("StartParty") as Button).disabled, "a new party is empty")
	for n: int in 4: await press("Hero_" + menus.heroes[n].id)
	check((find("StartParty") as Button).disabled, "a party needs a name")
	var f := find("PartyName") as LineEdit
	f.text = "The Wayfarers"
	f.text_changed.emit(f.text)
	check(not (find("StartParty") as Button).disabled, "with a name it can be kept")
	await shot("party_to_keep")
	await press("StartParty")
	check(menus.screen == "parties" and menus.parties.size() == 1, "the party is kept")
	await press("Fold_name " + menus.parties[0].id)
	f = find("NewName_" + menus.parties[0].id) as LineEdit
	check((find("SaveName_" + menus.parties[0].id) as Button).disabled, "the same name need not be stored")
	f.text = "The Lantern Company"
	f.text_changed.emit(f.text)
	await shot("parties_rename")
	await press("SaveName_" + menus.parties[0].id)
	check(menus.parties[0].name == "The Lantern Company", "the party has its new name")
	await shot("parties")

## A hero through the calls of the creator, without its pages.
func hero(name_: String, species: String, klass: String) -> Dictionary:
	if menus.creator.d.options.is_empty():
		menus.go("create")
		await quiet()
		menus.go("menu")
	var d := HeroDraft.new()
	d.take_options(menus.creator.d.options)
	d.choose_species(species)
	d.choose_class(klass)
	d.draft.name = name_
	var a := await link.ask(HTTPClient.METHOD_GET, "/meta/spell-options?class_id=%s&divine_order=%s&primal_order=%s" % [klass, d.draft.divine_order, d.draft.primal_order])
	d.take_spells(d.key(), a.data)
	a = await link.ask(HTTPClient.METHOD_POST, "/characters", d.hero())
	check(a.ok, "%s: %s" % [name_, a.error])
	return a.data if a.ok else {}

func story(id: String) -> void: check(await link.act({type = "world", action_id = id}), "in the story: " + id)
func stored(dir: String) -> Array: return Array(DirAccess.get_files_at(dir)).filter(func(f: String) -> bool: return f.ends_with(".json"))
func read(path: String) -> Dictionary: return JSON.parse_string(FileAccess.get_file_as_string(path))
## What the player would find again: everything of the state but the numbers of the session.
func scene(s: Dictionary) -> String:
	var r := s.duplicate(true)
	for k: String in ["session_instance", "state_revision", "party_notice", "save_id", "saved_party_id", "saved_party_name", "combat_log", "playback_epoch"]: r.erase(k)
	if r.get("advancement"): r.advancement.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return x.unit_id < y.unit_id)      # one list for each hero, in no fixed order
	return JSON.stringify(Link.whole(r), "", true)

func _old(data: String) -> void:
	host.ready_at.connect(func(url: String) -> void:
		link.move_to(url)
		menus.server_ready())
	host.start({data = data})
	while not menus.ready_: await get_tree().process_frame
	menus.go("load")
	menus.refresh()
	await quiet()
	await shot("old_saves")
	var entered := [0]
	menus.entered.connect(func() -> void: entered[0] += 1)
	for s: Dictionary in menus.saves.duplicate():
		var b := find("Save_" + s.id) as Entry
		var was: int = entered[0]
		b.pressed.emit()
		await quiet()
		print("%s, %s, %s: %s" % [s.title, ", ".join(s.party_names), s.updated_at, s.unavailable_reason if s.get("unavailable_reason") else "%s, %s, \"%s\"" % [link.state.world.location_name if link.state.world.get("location_name") else link.state.world.location_id, ", ".join(link.state.party.map(func(h: Dictionary) -> String: return "%s %d/%d" % [h.name, h.hp, h.hp_max])), link.state.get("party_notice")] if entered[0] > was else menus.error if menus.error else ", ".join(b.says.slice(-1))])
	for s: Dictionary in menus.manual.duplicate():
		var pre: bool = (true if s.get("unavailable_reason") else false) and (true if s.get("can_load_precombat") else false)
		var b := find(("ManualBefore_" if pre else "Manual_") + s.id) as BaseButton
		if b == null or b.disabled:
			print("manual %s: %s" % [s.name, s.get("unavailable_reason", "disabled")])
			continue
		var was: int = entered[0]
		b.pressed.emit()
		await quiet()
		print("manual %s (%s): %s" % [s.name, "precombat" if pre else "load", "%s, %s, \"%s\"" % [link.campaign.view.location, link.campaign.view.mode, link.campaign.get("notice")] if entered[0] > was and link.campaign else menus.error])
		menus.go("load")
		menus.refresh()
		await quiet()
	OS.kill(host.pid)
	host.set_process(false)
	get_tree().quit()

## Leaving with a new party and with a saved one, going on, loading, a branch from an older save, saves from before there were parties, and what the server refuses.
func _saves(data: String) -> void:
	var entered := [0]
	menus.entered.connect(func() -> void: entered[0] += 1)
	menus.party_ids = []
	for h: Array in [["Mirabel", "human", "fighter"], ["Aldric of the Three Rivers and the Broken Bridge", "elf", "cleric"]]: await hero(h[0], h[1], h[2])
	menus.go("menu")
	menus.refresh()
	await quiet()
	await press("NewGame")
	await press("Scenario_drowned_mill")
	for h: Dictionary in menus.heroes: await press("Hero_" + h.id)
	check((find("StartParty") as Button).disabled and (find("StartParty") as Button).text == "Save party and start", "an adventure needs a party with a name")
	var f := find("PartyName") as LineEdit
	f.text = "The Wayfarers"
	f.text_changed.emit(f.text)
	await shot("adventure_party")
	menus.scenario = "nowhere"      # the party is made, the adventure cannot begin
	await press("StartParty")
	check(menus.error != "" and entered[0] == 0 and menus.screen == "party", "says why the adventure does not begin")
	await shot("adventure_refused")
	menus.scenario = "drowned_mill"
	await press("Retry")
	check(entered[0] == 1 and link.state.mode == "explore" and link.state.world.location_id == "loc.mill_floor", "the adventure begins")
	check(stored(data + "/parties").size() == 1, "trying again does not make the party twice")
	check(link.state.party_notice == "Party progress and supplies carried into this adventure.", "the note of the server")
	var ids: Array = menus.heroes.map(func(h: Dictionary) -> String: return h.id)
	check(link.state.party.map(func(h: Dictionary) -> String: return h.id) == ids, "the heroes keep their numbers")

	await story("talk:actor.wren")
	await story("dialogue:opt.promise_escort")
	var saved := await link.ask(HTTPClient.METHOD_POST, "/saves")
	check(saved.ok, "saving by hand: " + saved.error)
	var there := scene(link.state)
	var old := read(data + "/saves/" + stored(data + "/saves")[0])
	menus.open()
	await quiet()
	check(says("Continue current adventure") or find("Continue") != null, "the menu goes on with it")
	check(not says("The current fight will not be kept."), "an adventure is not lost by leaving")
	await shot("menu_with_adventure")
	await press("Continue")
	check(entered[0] == 2 and scene(link.state) == there, "going on from the menu")

	# the program is closed and opened again: only what is on the disk is left
	OS.kill(host.pid)
	link.state = {}
	menus.open()
	while menus.ready_: await get_tree().process_frame
	while not menus.ready_: await get_tree().process_frame
	await quiet()
	check(find("Continue") == null and not (find("Load") as Button).disabled, "after a new start it is loaded")
	for id: String in ids: check((await link.ask(HTTPClient.METHOD_DELETE, "/characters/" + id)).ok, "a hero is deleted from the list")
	menus.refresh()
	await quiet()
	check(menus.heroes.is_empty() and Roster.has({id = ids[0], kind = menus.parties[0].members[0].kind}), "a hero who is only in the party any more keeps their body")
	await press("Parties")
	await shot("parties_resume")
	await press("Resume_" + menus.parties[0].id)
	check(entered[0] == 3 and scene(link.state) == there, "a saved party goes on exactly there")
	check(link.state.get("party_notice") == null, "without a note, because nothing was branched")
	check(Roster.has(link.state.party[0]), "and the hero has their body in the adventure")

	# further on, then the older save: a branch of its own
	await story("travel:loc.loft")
	var text := Link.new_id()
	var older := FileAccess.open("%s/saves/%s.json" % [data, text], FileAccess.WRITE)
	older.store_string(JSON.stringify(Link.whole(old.merged({id = text}, true))))
	older.close()
	check(menus.parties.size() == 1, "a party is listed")
	menus.open()
	menus.go("parties")
	check(says("Loading…") and menus.parties.is_empty(), "coming back from a game, no party is shown as it was before")
	menus.go("menu")
	await quiet()
	await press("Load")
	await shot("load_adventures")
	await press("Save_" + text)
	check(entered[0] == 4 and "separate party branch" in str(link.state.get("party_notice")) and stored(data + "/parties").size() == 2, "an older save goes on as a party of its own: %s" % link.state.get("party_notice"))
	check(scene(link.state) == there, "where it was saved")

	# a save from before there were saved parties
	var was := await hero("Old Tom", "dwarf", "ranger")
	var a := await link.ask(HTTPClient.METHOD_POST, "/parties", {name = "For the save", character_ids = [was.id]})
	a = await link.ask(HTTPClient.METHOD_POST, "/parties/%s/adventures" % a.data.id, {scenario_id = "drowned_mill", revision = a.data.revision})
	link.take(a.data)
	for n: String in stored(data + "/saves"):
		var s := read(data + "/saves/" + n)
		if s.party_ids != [was.id]: continue
		for k: String in ["party_id", "party_snapshot"]: s.erase(k)
		s.id = Link.new_id()
		s.title = "The Drowned Mill of Ashgate"
		var o := FileAccess.open("%s/saves/%s.json" % [data, s.id], FileAccess.WRITE)
		o.store_string(JSON.stringify(Link.whole(s)))
		o.close()
		text = s.id
	menus.open()
	await quiet()
	var parties_ := stored(data + "/parties").size()
	var kept := FileAccess.get_file_as_string("%s/saves/%s.json" % [data, text])
	await press("Load")
	await shot("load_old")
	await press("Save_" + text)
	check(entered[0] == 5 and "Imported as an independent party" in str(link.state.get("party_notice")), "an old save is imported: %s" % link.state.get("party_notice"))
	check(stored(data + "/parties").size() == parties_ + 1 and FileAccess.get_file_as_string("%s/saves/%s.json" % [data, text]) == kept, "and stays as it was")

	# the next adventure of a saved party
	menus.open()
	await quiet()
	await press("Parties")
	var p: Dictionary = menus.parties[0]
	check((find("Depart_" + p.id) as Button).disabled, "an adventure has to be chosen first")
	for n: Button in menus.root.find_children("Next_%s_*" % p.id, "Button", true, false): check(n.disabled != (n.name in [StringName("Next_%s_drowned_mill" % p.id), StringName("Next_%s_hollowbeck" % p.id), StringName("Next_%s_blackmarsh_opening" % p.id)]), "both adventures and the campaign can be chosen, nothing else: " + n.name)
	await press("Next_%s_drowned_mill" % p.id)
	await shot("parties_next")
	await press("Depart_" + p.id)
	check(entered[0] == 6 and link.state.saved_party_id == p.id and link.state.world.location_id == "loc.mill_floor", "a saved party leaves for an adventure")

	# in a fight nothing is loaded
	await story("travel:loc.grain_store")
	check(link.state.mode == "combat", "a fight")
	menus.open()
	await quiet()
	await press("Load")
	await press("Save_" + text)
	check(entered[0] == 6 and "Finish combat" in menus.error, "in a fight nothing is loaded: " + menus.error)
	await shot("load_refused")
	await press("Back")
	check(says("The current fight will not be kept."), "says that a fight is not kept")
	await press("Continue")
	check(entered[0] == 7 and link.state.mode == "combat", "back in the fight")

func _keyboard() -> void:
	menus.go("menu")
	await key(KEY_TAB)
	var seen := {}
	for i in 12:
		seen[focus()] = true
		await key(KEY_TAB)
	check(seen.size() == 4 and seen.has("Quit"), "Tab reaches all of the menu: %s" % [seen.keys()])
	menus.go("scenario")
	await key(KEY_ENTER)
	check(menus.screen == "party", "Enter chooses the sandbox")
	await key(KEY_ESCAPE)
	await key(KEY_ESCAPE)
	check(menus.screen == "menu", "Esc goes back")
	menus.create_return = "menu"
	menus.go("create")
	await quiet()
	menus.creator.d.draft.name = "Key"
	to_step("species")
	menus.draw()
	await quiet()
	check(focus() == "Pick_species_human", "begins at what is chosen: " + focus())
	await key(KEY_RIGHT)
	await key(KEY_ENTER)
	check(menus.creator.d.draft.species_id == "orc" and focus() == "Pick_species_orc", "arrows and Enter: " + focus())
	await key(KEY_TAB)
	check(focus() == "Pick_language_1_elvish", "Tab goes to the next group: " + focus())
	await key(KEY_TAB, true)
	check(focus() == "Pick_species_orc", "and back: " + focus())
	await shot("keyboard")
	to_step("confirm")
	menus.creator._ask_preview()
	menus.draw()
	await quiet()
	for i in 30: if not focus().begins_with("Portrait_"): await key(KEY_TAB)
	for i in 3: await key(KEY_DOWN)
	check(focus().begins_with("Portrait_"), "arrows inside the portraits: " + focus())
	var c := get_viewport().gui_get_focus_owner()
	check((find("PortraitPart") as Control).get_global_rect().grow(4).encloses(c.get_global_rect()), "the list follows the keyboard: " + focus())
	await shot("keyboard_portraits")

func _broken() -> void:
	for t: Array in [["menu", func() -> void: menus.refresh(), "The game server does not answer."], ["create", func() -> void: menus.creator.open(), "The game server does not answer."]]:
		menus.go(t[0])
		await quiet()
		menus.creator.d.options = {}
		link.spoil = 20
		t[1].call()
		await quiet()
		check(says(t[2]), "%s says what is wrong" % t[0])
		if t[0] == "create": check(focus() == "Retry", "with nothing else there the keyboard is on Try again, not on Back: " + focus())
		await shot("broken_" + t[0])
		link.spoil = 0
		await press("Retry")
		check(menus.error == "" and (t[0] == "menu" or not menus.creator.d.options.is_empty()), "%s: trying again helps" % t[0])
	to_step("spells")
	link.spoil = 20
	menus.creator._ask_spells()
	await quiet()
	check(says("Could not load spell choices"), "spells say what is wrong")
	await shot("broken_spells")
	link.spoil = 0
	await press("RetrySpells")
	check(not says("Could not load spell choices"), "spells: trying again helps")
	to_step("confirm")
	link.spoil = 20
	menus.creator._ask_preview()
	menus.creator._ask_portraits()
	await quiet()
	check(says("Could not load the portraits") and find("RetryReview") != null, "review and portraits say what is wrong")
	await shot("broken_review")
	link.spoil = 0
	await press("RetryPortraits")
	await press("RetryReview")
	check(menus.creator.preview.size() > 0 and menus.creator.portraits.size() > 0, "review: trying again helps")
	menus.creator.d.choose_class("fighter")
	menus.creator.d.patch({mastery_weapons = ["club"]})
	await quiet()
	menus.creator._ask_spells()
	await quiet()
	menus.creator._ask_preview()
	await quiet()
	check(says("Weapon Mastery"), "the server says what is not right with the hero")
	await shot("refused_hero")
	menus.party_ids = ["nobody"]
	menus.scenario = "sandbox"
	menus.go("party")
	menus.start_party()
	await quiet()
	check(menus.error != "" and menus.visible and not menus.busy, "a fight that cannot begin")
	await shot("broken_start")

func _kept(file: String) -> void:
	menus.create_return = "party"
	menus.party_ids = [menus.heroes[2].id, menus.heroes[4].id]
	menus.go("create")
	await quiet()
	menus.creator.d.patch({name = "Half", fighting_style = "defense"})
	to_step("skills")
	menus.keep()
	var draft := JSON.stringify(Link.whole(menus.creator.d.draft), "", true)
	menus.queue_free()
	await get_tree().process_frame
	menus = _fresh(file)
	menus.server_ready()
	check(menus.screen == "credits", "the credits come first")
	await press("Dismiss")
	check(menus.screen == "create" and menus.creator._step() == "skills", "back at the half finished hero")
	check(JSON.stringify(Link.whole(menus.creator.d.draft), "", true) == draft, "the hero is as it was")
	await shot("half_finished")
	await press("Back")
	check(menus.screen == "party" and menus.party_ids.size() == 2 and menus.scenario == "sandbox", "back in the half finished party")

func _server_dies() -> void:
	menus.go("scenario")
	OS.kill(host.pid)
	while menus.ready_: await get_tree().process_frame
	check(says("It is being started again"), "says that the server is gone")
	await shot("server_gone")
	while not menus.ready_: await get_tree().process_frame
	await quiet()
	check(menus.heroes.size() == many, "after a new start of the server all heroes are there")
	menus.server_gone("The rules server does not start. What it said is in C:/Users/somebody/AppData/Roaming/Godot/app_userdata/tactical-engine/server/server.log", true)
	check(find("Retry") != null, "one can try again")
	await shot("server_does_not_start")
	menus.ready_ = true
	menus.fail("")

## Many of everything, and long.
func _long() -> void:
	link.state = {scenario_id = "sandbox"}
	menus.go("menu")
	await shot("menu_with_fight")
	var long := "The Honourable Company of the Lantern, the Broken Bridge and the Seven Crooked Bells of Lower Ashgate"
	var p: Dictionary = menus.parties[0].duplicate(true)
	p.name = long
	p.money_cp = 1234567
	p.adventure_history = ["drowned_mill", "hollowbeck", "blackmarsh_opening", "drowned_mill"]
	for i in 30: p.inventory["thing_%d" % i] = i + 1
	menus.parties = [p] + menus.parties
	menus.parties.append_array(range(6).map(func(i: int) -> Dictionary: return menus.parties[1].duplicate().merged({id = "p%d" % i, active_save_id = "x" if i == 0 else null}, true)))
	menus.go("parties")
	await shot("long_parties")
	menus.saves = range(30).map(func(i: int) -> Dictionary: return {id = "s%d" % i, title = "The Drowned Mill of Ashgate, " + ("before the wheel pit" if i % 2 else long), scenario_id = "drowned_mill", scenario_title = "The Drowned Mill of Ashgate", party_names = ["Aldric of the Three Rivers and the Broken Bridge", "Bryn", "Cael", "Dunja Eisenherz-Wolkenstein"], updated_at = "2026-12-%02dT18:04:11.52+00:00" % (i % 28 + 1), party_name = "The Wayfarers", unavailable_reason = "This save was made with another version of the rules and cannot be read any more: field combatants.0.reaction_available is missing." if i % 5 == 2 else null})
	menus.manual = [{id = "m", name = "Before the lighthouse", party_name = "The Wayfarers", location = "Blackmarsh, market square", mode = "exploration", created_at = "2026-12-24T09:00:00+00:00"}]
	menus.expeditions = [{id = "e", party_name = "The Wayfarers", hero_names = ["Bryn", "Cael"], interrupted_combat = true}]
	menus.go("load")
	await shot("long_saves")
	(find("Body") as ScrollContainer).scroll_vertical = 99999
	await shot("long_saves_end")
	menus.scenarios.append_array(range(9).map(func(i: int) -> Dictionary: return {id = "x%d" % i, title = long, kind = "adventure", summary = "A flooded mill, a trapped scavenger, and something in the wheel pit. " .repeat(4), playable = true}))
	menus.go("scenario")
	await shot("long_adventures")
	menus.go("create")
	await quiet()
	menus.creator.portraits.append_array(range(60).map(func(i: int) -> Dictionary: return {kind = menus.creator.portraits[i % 14].kind, label = "Woman With A Very Long Name %d" % i}))
	menus.creator.d.draft.name = long
	to_step("confirm")
	menus.creator.d.choose_class("wizard")
	menus.creator._ask_spells()
	await quiet()
	menus.creator._ask_preview()
	await quiet()
	await shot("long_portraits")

func _road() -> void:
	menus.go("scenario")
	await quiet()
	check(find("StartRoad") != null and not (find("StartRoad") as Button).disabled, "road to the castle entry on scenario select")
	await press("StartRoad")
	check(menus.screen == "party" and menus.scenario == "road_to_the_castle", "road entry opens party selection")
	while menus.heroes.size() < 2:
		var specs := [["Rowan", "fighter", "human", "soldier"], ["Bram", "cleric", "dwarf", "acolyte"]]
		var sp: Array = specs[menus.heroes.size() % specs.size()]
		var made_hero := await link.ask(HTTPClient.METHOD_POST, "/characters", {name = sp[0], class_id = sp[1], species_id = sp[2], background_id = sp[3]})
		check(made_hero.ok, "create road hero " + sp[0])
		await menus.refresh()
		await quiet()
	menus.party_ids = [menus.heroes[0].id, menus.heroes[1].id]
	menus.party_name = "Ash Valley Company"
	menus.draw()
	await quiet()
	await press("StartParty")
	check(menus.screen == "road" and find("RoadContinue") != null and says("Temple of Thor"), "track north intro screen opens with notice")
	await shot("road_intro")
	await press("RoadContinue")
	check(menus.screen == "road" and find("AshValleyMap") != null and find("RoadStop_drowned_mill") != null and find("RoadStop_hollowbeck") != null and find("RoadStop_blackmarsh_opening") != null, "ash valley map shows all three stops")
	await shot("road_map")
	await press("RoadStop_hollowbeck")
	check(find("RoadEnter_hollowbeck") != null and not (find("RoadEnter_hollowbeck") as Button).disabled, "hollowbeck can be chosen first")
	var pid: String = menus.road.party.id
	var rev: int = int(menus.road.state.party_revision)
	var started := await link.ask(HTTPClient.METHOD_POST, "/parties/%s/road/start" % pid, {scenario_id = "drowned_mill", revision = rev})
	check(started.ok, "start drowned mill from road")
	menus.road.open_leave(pid)
	await quiet()
	check(menus.screen == "road_leave" and find("LeaveConfirm") != null and find("LeaveCancel") != null, "leave midway warning screen opens")
	await shot("road_leave")
	await press("LeaveConfirm")
	check(menus.screen == "road" and find("AshValleyMap") != null, "confirming leave returns to ash valley map")
	await press("RoadStop_drowned_mill")
	check((find("RoadEnter_drowned_mill") as Button).disabled, "abandoned road stop cannot be entered a second time")
	await shot("road_map_abandoned")
	await press("RoadStop_blackmarsh_opening")
	await press("RoadEnter_blackmarsh_opening")
	check(menus.screen == "handover" and find("HandoverConfirm") != null and find("HandoverCancel") != null and not (find("HandoverConfirm") as Button).disabled, "handover screen opens for road party")
	await shot("road_handover")
	await press("HandoverCancel")
	check(menus.screen == "road", "cancelling handover returns to ash valley map")
