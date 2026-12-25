class_name Part extends MarginContainer
## A piece of the controls.  It is built anew only when what it shows has changed, so that the focus of the keyboard, open lists and scrolled places stay.
var hud: Hud
var battle: Battle
var _shows: Variant = null
var _waits: Array[Array] = []      ## [button, may be used when nobody acts]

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
	Ui.clear(self)
	if shows != null: how.call()
	return true

## A button that can only be pressed while nobody acts.  Cards stay readable and can be reached even if they cannot be used.
func waits(b: Button, usable := true) -> Button:
	_waits.append([b, usable])
	_let(b, usable and not battle.acting)
	return b

func busy(on: bool) -> void: for w in _waits: _let(w[0], w[1] and not on)

static func _let(b: Button, usable: bool) -> void:
	if b is Card: b.use(usable)
	else: b.disabled = not usable
