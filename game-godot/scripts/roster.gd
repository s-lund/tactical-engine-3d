class_name Roster extends RefCounted
## The player's heroes that have a body of their own, their finished figures, and pre-built weapon-set rigs.
## A unit on the map is one of them if it has the same id and still the same portrait: turned into a wolf it is a wolf.
## Clothes and hair take one to four seconds to fit the first time, so they are worked out in threads as soon as a hero is chosen for a party or changes armor; afterwards they lie ready in user://heroes.
## Both weapon sets and empty hands are pre-prepared sharing the same body/head meshes so switching sets in combat is instant (< 1 ms).
static var _known := {}      ## id -> the hero as the server keeps it
static var _equip := {}      ## id -> latest normalized equipment {armor, sets, active} from state or record
static var _made := {}      ## id -> [what it was made for (HeroShape.form), {body, head, joints}]
static var _threads := {}      ## id -> [form, Thread]
static var _rigs := {}      ## id -> {form_and_rig_key -> HeroModel}

static func learn(heroes: Array) -> void:
	_known = {}
	_equip = {}
	clear_rigs()
	for h: Dictionary in heroes: add(h)

static func add(h: Dictionary) -> void:
	if not (HeroLook.may(h.get("species_id")) and HeroLook.good(h.get("look"))): return
	_known[h.id] = h
	if not _equip.has(h.id): _equip[h.id] = HeroGear.normalize(h.get("equipped", {}) if h.get("equipped") is Dictionary else {})

static func ask(link: Link) -> void:
	if HeroLook.card().is_empty(): return
	var a := await link.ask(HTTPClient.METHOD_GET, "/characters")
	if a.ok and a.data is Array: learn(a.data)
	var p := await link.ask(HTTPClient.METHOD_GET, "/parties")
	if p.ok and p.data is Array:
		for party: Variant in p.data:
			if party is Dictionary and party.get("members") is Array:
				for h: Variant in party.members: if h is Dictionary: add(h)

static func has(u: Dictionary) -> bool: return _known.has(u.id) and _known[u.id].kind == u.kind

static func equipped_of(state: Dictionary, id: String) -> Dictionary:
	if not _known.has(id): return HeroGear.normalize({})
	if state.has("campaign") or state.get("world") is Dictionary:
		return HeroGear.equipped_of(state, _known[id])
	return _equip[id] if _equip.has(id) else HeroGear.normalize(_known[id].get("equipped", {}) if _known[id].get("equipped") is Dictionary else {})

static func _outfit(id: String) -> String:
	var h: Dictionary = _known[id]
	var eq: Dictionary = _equip.get(id, HeroGear.normalize(h.get("equipped", {}) if h.get("equipped") is Dictionary else {}))
	var body := str(h.look.get("body", "male"))
	return HeroGear.outfit(eq.armor, h.class_id, body)

static func _slots(id: String) -> Dictionary:
	var h: Dictionary = _known[id]
	var eq: Dictionary = _equip.get(id, HeroGear.normalize(h.get("equipped", {}) if h.get("equipped") is Dictionary else {}))
	return HeroGear.slots_of(eq)

## Syncs live equipment from campaign/story explore or combat state.
## Armor, head, or cloak changes in explore start rebuilding immediately in a background thread.
static func sync(state: Dictionary) -> void:
	if state.is_empty(): return
	if state.has("campaign") and state.campaign is Dictionary:
		for p: Variant in Clicks.list(state.campaign, "party"):
			if p is Dictionary and p.get("record") is Dictionary and not _known.has(p.record.get("id")): add(p.record)
	var rows: Array = []
	if state.has("campaign") and state.campaign is Dictionary and state.campaign.get("equipment") is Array:
		rows = state.campaign.equipment
	elif state.get("world") is Dictionary and state.world.get("equipment") is Array:
		rows = state.world.equipment
	for row: Variant in rows:
		if not (row is Dictionary and row.get("equipped") is Dictionary): continue
		var id := str(row.get("id", ""))
		if not _known.has(id): continue
		var eq := HeroGear.normalize(row.equipped)
		var prev: Dictionary = _equip.get(id, {})
		var body_changed := (
			str(eq.get("armor", "")) != str(prev.get("armor", ""))
			or str(eq.get("head", "")) != str(prev.get("head", ""))
			or str(eq.get("cloak", "")) != str(prev.get("cloak", ""))
		)
		_equip[id] = eq
		if body_changed:
			_drop_rigs(id)
			prepare(id)

## Begins to work out the body + armor/head/cloak clothes in a thread, if that is not done already.
static func prepare(id: String) -> void:
	if not _known.has(id): return
	var h: Dictionary = _known[id]
	var l := HeroLook.clean(h.look)
	var outfit := _outfit(id)
	var slots := _slots(id)
	var sp := str(h.get("species_id", "human"))
	var sz := str(h.get("size", "medium"))
	var want := HeroShape.form(l, outfit, sp, sz, slots)
	if _threads.has(id):
		if _threads[id][0] == want: return
		var stale: Array = HeroShape.wait_for(_threads[id][1])
		_threads.erase(id)
		if not _made.has(id): _made[id] = stale
	if _made.has(id) and _made[id][0] == want: return
	var t := Thread.new()
	_threads[id] = [want, t]
	t.start(_work.bind(l, outfit, sp, sz, slots), Thread.PRIORITY_LOW)

static func _work(l: Dictionary, outfit: String, sp: String, sz: String, slots: Dictionary = {}) -> Array: return [HeroShape.form(l, outfit, sp, sz, slots), HeroShape.finished(l, outfit, clampi(OS.get_processor_count() / 4, 1, 4), sp, sz, slots)]

static func busy() -> bool: return _threads.values().any(func(e: Array) -> bool: return (e[1] as Thread).is_alive())

static func _take(id: String) -> void:
	if not _threads.has(id): return
	_made[id] = HeroShape.wait_for(_threads[id][1])
	_threads.erase(id)

static func _ensure_body(id: String) -> Array:
	prepare(id)
	_take(id)
	return _made[id]

static func _rig(id: String, form: String, made: Dictionary, l: Dictionary, spec: Dictionary, kind_: String) -> HeroModel:
	var cache: Dictionary = _rigs.get(id, {})
	var full_key := "%s|%s" % [form, spec.key]
	if cache.has(full_key):
		var old: Variant = cache[full_key]
		if is_instance_valid(old): return old
		cache.erase(full_key)
	var h: Dictionary = _known[id]
	var m := HeroModel.new(l, spec, made, kind_, str(h.get("species_id", "human")), str(h.get("size", "medium")))
	cache[full_key] = m
	_rigs[id] = cache
	return m

## Pre-builds Set 1, Set 2, and empty-hand rigs sharing the same {body, head} meshes so combat switching is < 1 ms.
static func _warm_sets(id: String, state: Dictionary, kind_: String, form: String, made: Dictionary, l: Dictionary) -> void:
	var h: Dictionary = _known[id]
	var eq := equipped_of(state, id)
	var outfit := HeroGear.outfit(eq.armor, h.class_id, l.body)
	var specs: Array[Dictionary] = []
	for s: Dictionary in eq.sets:
		var sp := HeroGear.resolve_hands(s.main_hand, s.off_hand, h.class_id, false)
		sp.outfit = outfit
		specs.append(sp)
	var bare := HeroGear.resolve_hands("", "", h.class_id, false)
	bare.outfit = outfit
	specs.append(bare)
	for sp: Dictionary in specs:
		_rig(id, form, made, l, sp, kind_)

## The figure for this unit, or null if it is none of the heroes.  Pre-warms both weapon sets and empty hands.
static func actor(u: Dictionary, state: Dictionary = {}) -> Actor:
	if Kinds.figures_drawn or not has(u): return null
	var id: String = u.id
	var h: Dictionary = _known[id]
	var eq := equipped_of(state, id)
	_equip[id] = eq
	var body_pair := _ensure_body(id)
	var form: String = body_pair[0]
	var made: Dictionary = body_pair[1]
	var l := HeroLook.clean(h.look)
	_warm_sets(id, state, u.kind, form, made, l)
	var spec := HeroGear.resolve(h, state, u)
	var m := _rig(id, form, made, l, spec, u.kind)
	if m.is_inside_tree():      # tests or duplicate spawns need a fresh instance if the cached rig is already mounted
		m = HeroModel.new(l, spec, made, u.kind, str(h.get("species_id", "human")), str(h.get("size", "medium")))
	m.set_hand_light(spec.light_bone, spec.hooded)
	return m

## Returns a ready HeroModel if the hero's armor or weapon rig changed; null if the current HeroModel still matches.
static func actor_if_changed(u: Dictionary, state: Dictionary, current: Actor) -> Actor:
	if Kinds.figures_drawn or not has(u): return null
	var id: String = u.id
	var h: Dictionary = _known[id]
	var eq := equipped_of(state, id)
	_equip[id] = eq
	var spec := HeroGear.resolve(h, state, u)
	if current is HeroModel and current.gear_key == spec.key and current.outfit_name == spec.outfit:
		(current as HeroModel).set_hand_light(spec.light_bone, spec.hooded)
		return null
	var body_pair := _ensure_body(id)
	var form: String = body_pair[0]
	var made: Dictionary = body_pair[1]
	var l := HeroLook.clean(h.look)
	_warm_sets(id, state, u.kind, form, made, l)
	var m := _rig(id, form, made, l, spec, u.kind)
	if m == current:
		m.set_hand_light(spec.light_bone, spec.hooded)
		return null
	if m.is_inside_tree():
		m = HeroModel.new(l, spec, made, u.kind, str(h.get("species_id", "human")), str(h.get("size", "medium")))
	m.set_hand_light(spec.light_bone, spec.hooded)
	return m

## Whether this Actor is parked in Roster's rig cache for fast swap-back.
static func keeps(id: String, m: Actor) -> bool:
	return _rigs.has(id) and (_rigs[id] as Dictionary).values().has(m)

## Frees parked (unmounted) weapon rigs for one hero.
static func _drop_rigs(id: String) -> void:
	if not _rigs.has(id): return
	for m: Variant in (_rigs[id] as Dictionary).values():
		if is_instance_valid(m) and not (m as Node).is_inside_tree(): (m as Node).free()
	_rigs.erase(id)

## Frees all parked rigs (e.g. when a fight map is swept away).
static func clear_rigs() -> void:
	for id: String in _rigs.keys(): _drop_rigs(id)
	_rigs.clear()

## Only those of the fight stay in memory.
static func keep_only(ids: Array) -> void:
	for id: String in _made.keys(): if not id in ids: _made.erase(id)
	for id: String in _rigs.keys(): if not id in ids: _drop_rigs(id)

## The game ends.
static func finish() -> void:
	for id: String in _threads.keys(): _take(id)
	clear_rigs()
	_made = {}
	Shelf.forget()
