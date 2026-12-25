class_name Roster extends RefCounted
## The player's heroes that have a body of their own, and their finished figures.  A unit on the map is one of them if it has the same id and still the same portrait: turned into a wolf it is a wolf.
## Clothes and hair take one to four seconds to fit the first time, so they are worked out in threads as soon as a hero is chosen for a party; afterwards they lie ready in user://heroes.
static var _known := {}      ## id -> the hero as the server keeps it
static var _made := {}      ## id -> [what it was made for, {body, head, joints}]
static var _threads := {}

static func learn(heroes: Array) -> void:
	_known = {}
	for h: Dictionary in heroes: add(h)

static func add(h: Dictionary) -> void: if HeroLook.may(h.get("species_id")) and HeroLook.good(h.get("look")): _known[h.id] = h

static func ask(link: Link) -> void:
	if HeroLook.card().is_empty(): return
	var a := await link.ask(HTTPClient.METHOD_GET, "/characters")
	if a.ok and a.data is Array: learn(a.data)

static func has(u: Dictionary) -> bool: return _known.has(u.id) and _known[u.id].kind == u.kind

static func _outfit(id: String) -> String: return HeroModel.outfit_of(_known[id].class_id)

## Begins to work it out, if that is not done already.
static func prepare(id: String) -> void:
	if not _known.has(id) or _threads.has(id): return
	var l := HeroLook.clean(_known[id].look)
	if _made.has(id) and _made[id][0] == HeroShape.form(l, _outfit(id)): return
	_threads[id] = Thread.new()
	(_threads[id] as Thread).start(_work.bind(l, _outfit(id)), Thread.PRIORITY_LOW)

static func _work(l: Dictionary, outfit: String) -> Array: return [HeroShape.form(l, outfit), HeroShape.finished(l, outfit, clampi(OS.get_processor_count() / 4, 1, 4))]

static func busy() -> bool: return _threads.values().any(func(t: Thread) -> bool: return t.is_alive())

static func _take(id: String) -> void:
	if not _threads.has(id): return
	_made[id] = HeroShape.wait_for(_threads[id])
	_threads.erase(id)

## The figure for this unit, or null if it is none of the heroes.  Waits if it is not ready yet.
static func actor(u: Dictionary) -> Actor:
	if Kinds.figures_drawn or not has(u): return null
	prepare(u.id)
	_take(u.id)
	return HeroModel.new(HeroLook.clean(_known[u.id].look), _known[u.id].class_id, _made[u.id][1], u.kind)

## Only those of the fight stay in memory.
static func keep_only(ids: Array) -> void: for id: String in _made.keys(): if not id in ids: _made.erase(id)

## The game ends.
static func finish() -> void:
	for id: String in _threads.keys(): _take(id)
	_made = {}
	Shelf.forget()
