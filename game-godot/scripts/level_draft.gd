class_name LevelDraft extends RefCounted
## What is chosen for a new level until it is confirmed, line by line as in LevelUpPanel.tsx; tests/same_levels.mjs compares both for all twelve classes.
## What there is to choose, how many, what is recommended and whether the hero may rise comes from the server (LevelUpView).
const ORIGIN := ["magic_initiate_origin_ability", "magic_initiate_origin_cantrips", "magic_initiate_origin_spell"]      ## belong together
var view: Dictionary
var choices := {}      ## id of a group -> what is chosen from it; a group that is left for later is not there
var spells := {}

func _init(view_: Dictionary) -> void:
	view = view_
	for g: Dictionary in HeroDraft.list(view, "choices"): if not (g.optional and g.recommended.is_empty()): choices[g.id] = g.recommended
	if view.get("spells") is Dictionary: spells = view.spells.recommended

func rises() -> bool: return view.target_level > view.current_level
func has_spells() -> bool: return view.get("spells") is Dictionary
func has_choices() -> bool: return has_spells() or HeroDraft.list(view, "choices").size() > 0

## The groups that count now: some belong to one answer of the feat.
func groups() -> Array: return HeroDraft.list(view, "choices").filter(func(g: Dictionary) -> bool: return not g.get("requires_option") or g.requires_option in choices.get("ability_score_improvement", []))

## Spells chosen above, which the lists of the class must not take a second time.
func elsewhere() -> Array:
	var r := []
	for g: Dictionary in groups(): if (g.id as String).ends_with("_cantrips") or (g.id as String).ends_with("_spell"): r.append_array(choices.get(g.id, []))
	return r

func complete() -> bool:
	return (not has_spells() or SpellPick.done(view.spells, spells)) and groups().all(func(g: Dictionary) -> bool: return g.optional and not choices.has(g.id) or choices.has(g.id) and choices[g.id].size() == int(g.count)) \
		and (rises() or groups().any(func(g: Dictionary) -> bool: return choices.has(g.id)))

func turn(g: Dictionary, option: String) -> void: choices[g.id] = [option] if int(g.count) == 1 else HeroDraft.turned(choices.get(g.id, []), option)

## Chooses now, or later.
func decide(g: Dictionary, on: bool) -> void:
	for t: Dictionary in groups().filter(func(x: Dictionary) -> bool: return x.id in ORIGIN) if g.id in ORIGIN else [g]:
		if on: choices[t.id] = t.recommended if t.recommended else t.options.slice(0, int(t.count))
		else: choices.erase(t.id)

func sends() -> Dictionary:
	var chosen := {}
	for g: Dictionary in groups(): if choices.has(g.id): chosen[g.id] = choices[g.id]
	return {type = "level_up", unit_id = view.unit_id, target_level = view.target_level, revision = view.revision, choices = chosen}.merged({selection = spells} if has_spells() else {})

static func words(option: String) -> String: return HeroDraft.words(option.replace(" -> ", " → "))
