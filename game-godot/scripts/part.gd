class_name Part extends MarginContainer
## A piece of the controls.  It is built anew only when what it shows has changed, so that the focus of the keyboard, open lists and scrolled places stay.
var hud: Hud
var battle: Battle
var _shows: Variant = null
var _waits: Array[Array] = []      ## [button, may be used when nobody acts]
var holds := false      ## lists keep their place when it is built anew

## says: what a screen reader calls it, as in the browser version.
func _init(hud_: Hud, name_: String, says := "") -> void:
	hud = hud_
	accessibility_name = says
	battle = hud.battle
	name = name_
	mouse_filter = MOUSE_FILTER_IGNORE
	visible = false
	hud.parts.append(self)

## shows: everything the piece depends on, or null if there is nothing to show.  how: builds it.
func build(shows: Variant, how: Callable) -> bool:
	visible = shows != null
	if typeof(shows) == typeof(_shows) and shows == _shows: return false
	_shows = shows
	_waits.clear()
	var down := {}
	if holds: for l: ScrollContainer in find_children("*", "ScrollContainer", true, false): down[l.name] = l.scroll_vertical
	Ui.clear(self)
	if shows != null: how.call()
	for n: StringName in down: if down[n]: Ui.scroll_back.call_deferred(find_child(n, true, false), down[n])
	return true

func _blocked() -> bool: return battle.acting or (hud.questions != null and hud.questions.open() and not hud.questions.is_ancestor_of(self) and self != hud.questions)

## A button that can only be pressed while nobody acts.  Cards stay readable and can be reached even if they cannot be used.
func waits(b: Button, usable := true) -> Button:
	_waits.append([b, usable])
	_let(b, usable and not _blocked())
	return b

## Update a tracked button's non-busy enabled state so busy(false) never re-enables an invalid action.
func allow(b: Button, usable: bool) -> void:
	for w in _waits:
		if w[0] == b:
			w[1] = usable
			_let(b, usable and not _blocked())
			return
	waits(b, usable)

func busy(on: bool) -> void: for w in _waits: _let(w[0], w[1] and not on)

static func _let(b: Button, usable: bool) -> void:
	if b is Card: b.use(usable)
	elif b is SiteMap.Mark: b.of.wait(not usable)
	else: b.disabled = not usable
