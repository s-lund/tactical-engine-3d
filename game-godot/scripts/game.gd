extends Node
## The game: starts the rules server, connects, shows the fight.
##   godot --path game-godot                                    play a sandbox fight
##   ... -- --start troll_demo=true                             one of the demonstrations of the server
##   ... -- --play [--fights 1] [--pace 3] [--shots folder]     a script plays with the mouse, to the end
##   ... -- --time rain                                         another light: morning, dusk, night, room, rain, sea
##   ... -- --mute                                              without sound (a script that plays is silent unless --sound)
##   ... -- --data folder                                       other folder for characters and saves
var host := Host.new()
var link := Link.new()
var battle: Battle
var args := {}
var wait_box := Label.new()
var _sent := 0
var _tries := 0
var _start := "encounter=attacking&approach=S"

func _ready() -> void:
	args = Cli.read()
	_start = args.get("start", _start)
	if args.has("size"): get_window().size = Vector2i(int(args.size.get_slice("x", 0)), int(args.size.get_slice("x", 1)))
	add_child(host)
	add_child(link)
	battle = Battle.new()
	add_child(battle)
	battle.pace = float(args.get("pace", "1"))
	battle.land.wish_time = args.get("time", "")
	battle.sounds.muted = args.has("mute") or (args.has("play") and not args.has("sound"))
	battle.visible = false
	battle.hud.visible = false
	battle.wish.connect(send)
	battle.hud.again.connect(begin)
	link.fresh.connect(battle.forget)
	link.changed.connect(func(s: Dictionary) -> void:
		battle.visible = true
		battle.hud.visible = true
		wait_box.visible = false
		battle.show_state(s))
	link.refused.connect(battle.hud.say)
	var over := CanvasLayer.new()
	wait_box.set_anchors_preset(Control.PRESET_FULL_RECT)
	wait_box.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	wait_box.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	wait_box.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	wait_box.add_theme_font_override("font", Ui.display())
	wait_box.add_theme_font_size_override("font_size", 30)
	wait_box.add_theme_color_override("font_color", Ui.ACCENT)
	over.add_child(wait_box)
	add_child(over)
	say("Starting the rules server…")
	get_window().size_changed.connect(_scale)
	_scale()
	host.ready_at.connect(func(url: String) -> void:
		link.move_to(url)
		begin())
	host.died.connect(func() -> void: say("The rules server stopped. It is being started again; this fight is lost."))
	host.failed.connect(func(why: String) -> void:
		say(why)
		push_error(why)
		if args.has("play"): get_tree().quit(1))
	host.start(args)
	if args.has("play"): add_child(Autoplay.new(self))

func say(text: String) -> void:
	wait_box.text = text
	wait_box.visible = true

## Letters and buttons keep their size relative to the window.
func _scale() -> void:
	get_window().content_scale_factor = clampf(get_window().size.y / 1080.0, .7, 4)
	if battle.state: battle.fit()

func begin() -> void:
	if not await link.begin(_start) and link.state.is_empty(): say("The game server does not answer.")

func send(action: Dictionary, playback: Dictionary) -> void:
	if action.is_empty(): return
	var confirm := playback.size() > 0
	if _sent > 0 and not confirm and not action.type in ["deselect"]: return      # one wish at a time
	_sent += 1
	battle.acting = true
	var good := await link.act(action, playback)
	_sent -= 1
	if good: _tries = 0
	if good or link.state.is_empty(): return
	var still := Link.playback_of(link.state)
	if confirm and still and still.id == playback.id and _tries < 5:      # the confirmation did not arrive, and the server is still waiting for it
		_tries += 1
		await get_tree().create_timer(.5).timeout
		send(action, playback)
		return
	_tries = 0
	if confirm and still and still.id == playback.id and action.type in ["cancel_move", "flight_cancel"]:      # it may not stop there: then the whole way counts
		send({type = "settle_move"}, playback)
		return
	battle.acting = still.size() > 0      # refused: go on with what is there
	battle.show_state(link.state)
