class_name Host extends Node
## Starts the rules server that belongs to this window, waits until it answers, and starts it again if it dies.
## The server ends by itself as soon as this process is gone (server/serve.py), also after a crash of the game.
##
##   installed: <folder of the program>/server/ holds python/, serve.py and engine-backend/
##   project:   engine-backend/ next to game-godot/, with the Python that uv made there
##   --server http://127.0.0.1:8000 on the command line uses a server that is running already, and never ends it.

signal ready_at(url: String)      ## the server answers here; again with a new address after a new start
signal died      ## it stopped answering and is being started again
signal failed(why: String)

var pid := 0
var url := ""
var data := ""      ## folder for characters, parties and saves
var _tell := ""
var _tries := 0
var _since := 0.0
var _look := 0.0

static func installed() -> bool: return DirAccess.dir_exists_absolute(_beside("server/engine-backend"))
static func _beside(p: String) -> String: return OS.get_executable_path().get_base_dir().path_join(p)

func start(args: Dictionary) -> void:
	set_process(false)
	if args.get("server", "") != "":
		url = args.server
		ready_at.emit.call_deferred(url)
		return
	if args.has("data"): data = args.data
	elif args.has("play") or args.has("shot"): data = ProjectSettings.globalize_path("user://trial")      # scripts never touch the player's own saves
	elif installed(): data = ProjectSettings.globalize_path("user://data")
	else: data = ProjectSettings.globalize_path("res://").path_join("../engine-backend/data").simplify_path()
	_run()

## After it could not start: the player asks for another try.
func again() -> void:
	_tries = 0
	if data: _run()
	else: ready_at.emit(url)      # a server of somebody else, that may be there by now

func _run() -> void:
	var own := ProjectSettings.globalize_path("user://server")
	DirAccess.make_dir_recursive_absolute(own)
	_tell = own.path_join("%d_%d.json" % [OS.get_process_id(), _tries])
	if FileAccess.file_exists(_tell): DirAccess.remove_absolute(_tell)
	var project := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	var home := _beside("server") if installed() else project
	var python := home.path_join("python/python.exe" if installed() else "engine-backend/.venv/Scripts/python.exe")
	if OS.get_name() != "Windows": python = home.path_join("python/bin/python3" if installed() else "engine-backend/.venv/bin/python")
	var script := home.path_join("serve.py" if installed() else "game-godot/server/serve.py")
	if not FileAccess.file_exists(python):
		failed.emit("The rules server cannot start: " + python + " is missing." + ("" if installed() else " start.cmd makes it."))
		return
	var code := home.path_join("engine-backend")
	if not installed() and OS.has_environment("BACKEND"): code = OS.get_environment("BACKEND")      # tests: a clean copy, while others work on the server
	pid = OS.create_process(python, ["-I", script, "--backend", code, "--data", data, "--tell", _tell, "--parent", str(OS.get_process_id()), "--log", own.path_join("server.log")])
	if pid <= 0:
		failed.emit("The rules server cannot start.")
		return
	_since = 0.0
	url = ""
	set_process(true)

func _process(dt: float) -> void:
	_look += dt
	_since += dt
	if _look < (.05 if url == "" else 1.0): return
	_look = 0.0
	if url == "" and FileAccess.file_exists(_tell):
		var told: Variant = JSON.parse_string(FileAccess.get_file_as_string(_tell))
		if told is Dictionary:
			url = "http://127.0.0.1:%d" % told.port
			DirAccess.remove_absolute(_tell)
			ready_at.emit(url)
			return
	if not OS.is_process_running(pid):
		set_process(false)
		_tries += 1
		if url != "": _tries = 1      # it had been well
		if _tries > 3:
			failed.emit("The rules server does not start. What it said is in " + ProjectSettings.globalize_path("user://server/server.log"))
			return
		died.emit()
		_run()
	elif url == "" and _since > 60:
		set_process(false)
		OS.kill(pid)
		failed.emit("The rules server does not answer.")
