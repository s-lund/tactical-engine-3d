extends Node
## The game: starts the rules server, connects, shows the menus and the fight.
##   godot --path game-godot                                    credits, menu, heroes, party, fight
##   ... -- --start troll_demo=true                             straight into a demonstration of the server; --start alone: a sandbox fight with ready-made heroes
##   ... -- --play [--fights 1] [--pace 3] [--shots folder]     a script plays with the mouse, to the end; with --menus from the credits on
##   ... -- --time rain                                         another light: morning, dusk, night, room, rain, sea
##   ... -- --mute                                              without sound, whatever is set (a script that plays is silent unless --sound)
##   ... -- --data folder                                       other folder for characters and saves
##   ... -- --setup file                                        other file for a half finished hero and party; without it none is kept with --data or --play
var host := Host.new()
var link := Link.new()
var battle: Battle
var menus: Menus      ## null when a script or --start goes straight into a fight
var party := []      ## the heroes of the fight that is played, [] = ready-made ones
var args := {}
var wait_box := Label.new()
var _sent := 0
var _tries := 0
var _start := "encounter=attacking&approach=S"

func _ready() -> void:
	args = Cli.read()
	if not args.has("play"): Settings.read()
	if args.get("start"): _start = args.start
	if args.has("size"): get_window().size = Vector2i(int(args.size.get_slice("x", 0)), int(args.size.get_slice("x", 1)))
	add_child(host)
	add_child(link)
	if args.has("data"): HeroShape.folder = (args.data as String).trim_suffix("/") + "_figures"
	battle = Battle.new()
	add_child(battle)
	battle.pace = float(args.get("pace", "1"))
	battle.land.wish_time = args.get("time", "")
	battle.sounds.muted = args.has("mute") or (args.has("play") and not args.has("sound"))
	battle.visible = false
	battle.hud.visible = false
	battle.wish.connect(send)
	battle.hud.again.connect(begin)
	battle.hud.menu.connect(_to_menu)
	battle.hud.leave_road.connect(_to_road)
	battle.hud.save.connect(_save)
	battle.hud.room.connect(_room)
	battle.hud.waits = link.waits
	link.fresh.connect(battle.forget)
	link.changed.connect(func(s: Dictionary) -> void:
		if menus and menus.visible: return      # shown when the menus close
		_fight(true)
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
	var straight: bool = ["play", "start", "demos", "keys"].any(func(k: String) -> bool: return args.has(k)) and not args.has("menus")
	if straight: say("Starting the rules server…")
	else:
		menus = Menus.new(link)
		menus.file = args.get("setup", "" if args.has("data") or args.has("play") else "user://setup.json")
		menus.take_kept()
		_listen()
		add_child(menus)
		_fight(false)
	get_window().size_changed.connect(_scale)
	_scale()
	host.ready_at.connect(func(url: String) -> void:
		link.move_to(url)
		if menus: menus.server_ready()
		else:
			await Roster.ask(link)
			begin())
	host.died.connect(func() -> void: _lost("The rules server stopped. It is being started again" + (". Load the adventure to go on." if link.state.get("world") is Dictionary else ". Load the expedition to go on." if link.campaign else "; this fight is lost." if battle.visible or link.state.get("scenario_id") else ".")))
	host.failed.connect(func(why: String) -> void:
		if menus: _lost(why, true)
		else: say(why)
		push_error(why)
		if args.has("play"): get_tree().quit(1))
	host.start(args)
	if args.has("play"): add_child(Autoplay.new(self))

func _exit_tree() -> void: Roster.finish()

func say(text: String) -> void:
	wait_box.text = text
	wait_box.visible = true

## Letters and buttons keep their size relative to the window.
func _scale() -> void:
	Ui.fit(get_window())
	if battle.state: battle.fit()

## The fight is seen, heard and goes on, or none of it.
func _fight(on: bool) -> void:
	battle.visible = on
	battle.hud.visible = on
	battle.process_mode = PROCESS_MODE_INHERIT if on else PROCESS_MODE_DISABLED
	if on: wait_box.visible = false
	else: battle.sounds.step(0)      # now, because it does not hear of it any more

func _listen() -> void:
	menus.began.connect(func(heroes: Array) -> void: party = heroes)
	menus.entered.connect(_enter)
	menus.server_wanted.connect(host.again)

func _to_menu() -> void:
	if battle.acting and not battle.stuck or _sent > 0: return
	if menus == null:      # began without them
		menus = Menus.new(link)
		_listen()
		add_child(menus)
		menus.ready_ = true
	menus.left_fight = link.state.get("scenario_id") == null and not link.campaign
	if battle.stuck:
		battle.hud.say("")
		if link.campaign: link.forget()      # that fight is over; the list of the server says how the expedition can go on
	battle.stuck = false
	_fight(false)
	menus.open()

func _to_road() -> void:
	if battle.acting and not battle.stuck or _sent > 0: return
	var pid: Variant = link.state.get("saved_party_id")
	if not pid is String or pid == "": return
	if menus == null:
		menus = Menus.new(link)
		_listen()
		add_child(menus)
		menus.ready_ = true
	battle.stuck = false
	_fight(false)
	menus.visible = true
	menus.road.open_leave(pid)

func _enter() -> void:
	menus.close()
	_fight(true)
	battle.hud.story.saved = link.state.party_notice if link.state.get("party_notice") else ""
	battle.show_state(link.state)
	battle.hud.story.greet()
	(battle.hud.story.home() if battle.telling else battle.hud.map).grab_focus(not battle.hud.by_keyboard)

## Writes the adventure down by hand; after every step the server does so by itself.
func _save() -> void:
	var story := battle.hud.story
	if battle.acting or story.saving: return
	var tell := func(saves: bool, text: String) -> void:
		story.saving = saves
		story.saved = text
		if battle.state: battle.hud.show_state(battle.state)
	tell.call(true, story.saved)
	var a := await link.ask(HTTPClient.METHOD_POST, "/saves")
	tell.call(false, "Saved." if a.ok else "")
	if not a.ok: battle.hud.say(a.error if a.error else "Could not save")

var _rooms := 0
## The room map of the campaign: another hero is to walk, the map opens, or closes with null.
func _room(hero: Variant, action: Variant, again: bool) -> void:
	if _sent > 0: return
	_rooms += 1
	var mine := _rooms
	if hero == null:      # also while it still loads
		battle.acting = false
		await link.open_room(null)
		battle.show_state(link.state)
		return
	if battle.acting: return
	battle.acting = hero != null
	battle.hud.show_state(battle.state)
	if again: await link.walker(hero)
	else: await link.open_room(hero, action)
	if mine != _rooms: return
	battle.acting = false
	battle.show_state(link.state)

func _lost(why: String, final := false) -> void:
	if menus == null:
		say(why)
		return
	if not menus.visible:
		_fight(false)
		battle.forget()
		menus.visible = true
		menus.go("menu")
	link.forget()
	menus.server_gone(why, final)

func begin() -> void:
	if party:
		var why := await link.start("sandbox", party)
		if why: battle.hud.say(why)
		return
	if not await link.begin(_start) and link.state.is_empty(): say("The game server does not answer.")

func send(action: Dictionary, playback: Dictionary) -> void:
	if action.is_empty(): return
	var confirm := playback.size() > 0
	if _sent > 0 and not confirm and not action.type in ["deselect"]: return      # one wish at a time
	_sent += 1
	battle.acting = true
	var good := await link.act(action, playback)
	_sent -= 1
	if good:
		_tries = 0
		battle.stuck = false
	if good and link.campaign and _sent == 0: battle.hud.story.greet()
	if good and action.type == "level_up": battle.hud.levelled(action)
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
	battle.stuck = confirm and still.size() > 0 and still.id == playback.id
	if battle.stuck: battle.hud.say("The server cannot finish this action. Open Menu to restore or reload your game.")
	battle.show_state(link.state)
