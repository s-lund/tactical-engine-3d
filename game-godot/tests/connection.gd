extends SceneTree
## The connection to the rules server, without a window:
##   godot --headless --path game-godot --script res://tests/connection.gd
## outdated state, an answer that gets lost, a request sent twice, a server that dies, no server left behind.
var bad := 0
var said := ""

func check(what: String, good: bool, more := "") -> void:
	print(("ok    " if good else "FAULT ") + what + ("  (" + more + ")" if more else ""))
	if not good: bad += 1

func _initialize() -> void: go()

func go() -> void:
	var host := Host.new()
	var link := Link.new()
	root.add_child(host)
	root.add_child(link)
	link.refused.connect(func(t: String) -> void: said = t)
	host.failed.connect(func(t: String) -> void:
		print("FAULT " + t)
		quit(1))
	var t0 := Time.get_ticks_msec()
	host.start({data = OS.get_temp_dir().path_join("godot-connection-test")})
	link.move_to(await host.ready_at)
	check("server answers", true, "%.1f s" % ((Time.get_ticks_msec() - t0) / 1000.0))
	check("a sandbox fight begins with placing the heroes", await link.begin() and link.state.deployment_pending and link.state.width == 15)
	check("Link gives whole numbers back", JSON.stringify(Link.whole({a = 3.0, b = [1.5, Vector2i(2, 4)]})) == '{"a":3,"b":[1.5,{"x":2,"y":4}]}')

	# a wish that the rules do not allow
	said = ""
	check("a forbidden choice is refused with a reason", not await link.act({type = "end_turn"}) and said != "", said)

	# outdated state
	var hero: Dictionary = link.state.units.filter(func(u: Dictionary) -> bool: return u.controller == "player")[0]
	var was := link.revision
	check("select a hero", await link.act({type = "select", unit_id = hero.id}) and link.state.selected_unit_id == hero.id)
	link.revision = was
	said = ""
	var before: Dictionary = link.state
	check("outdated state: refused, and fetched again", not await link.act({type = "deselect"}) and link.revision > was and link.state.selected_unit_id == hero.id and link.state != null, said)
	check("then it goes on", await link.act({type = "deselect"}) and link.state.selected_unit_id == null)
	link.take(before)
	check("an older answer that arrives late is dropped", link.state.selected_unit_id == null)

	# the answer gets lost, the same request goes out again
	was = link.revision
	link.spoil = 1
	check("lost answer: the same request again, done once", await link.act({type = "confirm_deployment"}) and link.revision == was + 1 and not link.state.deployment_pending, "revision %d to %d" % [was, link.revision])

	# several wishes at once keep their order
	var n := [0]
	was = link.revision
	for i in 4: _count(link, n)
	while n[0] < 4: await process_frame
	check("four changing requests at once go out one after the other", link.revision == was + 4, "revision %d to %d" % [was, link.revision])
	await link.fetch()

	# the server dies
	var old := link.incarnation
	var died := [false]
	host.died.connect(func() -> void: died[0] = true)
	OS.kill(host.pid)
	link.move_to(await host.ready_at)
	check("a dead server is noticed and started again", died[0] and host.url != "")
	said = ""
	link._known = true      # as if nobody had noticed
	check("a wish from before is not carried over", not await link.act({type = "end_turn"}) and said != "", said)
	check("a new fight begins on the new server", await link.begin() and link.incarnation != old and link.state.deployment_pending)
	print("server %d" % host.pid)
	print("%d faults" % bad if bad else "all good")
	quit(1 if bad else 0)

func _count(link: Link, n: Array) -> void:
	await link.ask(HTTPClient.METHOD_POST, "/game/init?encounter=attacking&approach=S")
	n[0] += 1
