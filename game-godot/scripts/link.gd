class_name Link extends Node
## Talks to the rules server as map-visualizer/lib/sessionTransport.ts and lib/api.ts do:
##   every request names the session; changing ones also the state they are about, and go out one at a time;
##   after a broken connection the same request is sent once more under the same number, so nothing happens twice;
##   an answer older than what is known already is dropped.
## Nothing about the rules is decided here.

signal changed(state: Dictionary)      ## a newer state of the game
signal fresh      ## the next state belongs to a new fight: nothing of the old one stays (the server gives both the same session name)
signal refused(text: String)      ## the server says why something cannot be done

var url := ""
var session := new_id()
var state := {}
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
	var a := await _once(method, path, lines, text, limit)
	if a.code == 0 and changing: a = await _once(method, path, lines, text, limit)
	latest = (Time.get_ticks_usec() - began) / 1e6
	_observe(a)
	if a.code == 200: _known = true
	if changing:
		_now += 1
		_free.emit()
	if a.code == 0: return {ok = false, code = 0, data = null, error = "The game server does not answer."}
	if a.code >= 400: return {ok = false, code = a.code, data = a.data, error = _why(a.data)}
	return {ok = true, code = a.code, data = a.data, error = ""}

static func _why(data: Variant) -> String:
	var d: Variant = data.get("detail") if data is Dictionary else null
	if d is String: return d
	if d is Array: return "; ".join(d.map(func(x: Variant) -> String: return x.msg if x is Dictionary and x.get("msg") is String else "Invalid input"))
	if d is Dictionary and d.get("message") is String: return d.message
	return "Request failed"

## Takes a state if it is not older than the one we have.
func take(s: Dictionary) -> bool:
	var game: String = s.get("session_instance", "")
	if state:
		if game != "" and _old_games.has(game): return false
		if state.session_instance == game and state.get("state_revision", -1) > s.get("state_revision", 0): return false
		if state.session_instance != game: _old_games[state.session_instance] = true
	state = s
	if _newly:
		_newly = false
		fresh.emit()
	changed.emit(s)
	return true

func _game(method: int, path: String, body: Variant = null) -> bool:
	var a := await ask(method, path, body)
	if a.ok:
		take(a.data)
		return true
	if a.code == 409: await fetch()      # out of date: look again, do not guess
	refused.emit(a.error)
	return false

func fetch() -> bool:
	var a := await ask(HTTPClient.METHOD_GET, "/game/state")
	if a.ok: take(a.data)
	return a.ok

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
	var a := await ask(HTTPClient.METHOD_POST, path, body)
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
	var body := {action = action}
	if now:
		body.playback_id = now.id
		body.playback_epoch = state.get("playback_epoch")
	return await _game(HTTPClient.METHOD_POST, "/game/action", body)

## The server was started again at another address: everything known about the old one is over.
func move_to(url_: String) -> void:
	url = url_
	_known = false
