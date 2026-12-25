class_name Settings
## What the player has set: how loud, and less movement.  Kept in user://settings.cfg (AudioControls.tsx, HelpOverlay.tsx; the browser version keeps it in the browser).
const FILE := "user://settings.cfg"
static var all := 1.0      ## overwritten below; see START
static var effects := 1.0
static var around := 1.0
static var muted := false
static var calm := false      ## less movement: the picture does not shake, nothing stands still at a blow, the view does not glide
static var keep := false      ## only the game itself reads and writes the file; tests and pictures leave the player's settings alone
const START := {all = .7, effects = .8, around = .35, muted = false}

static func _static_init() -> void: back()

static func back() -> void:
	all = START.all
	effects = START.effects
	around = START.around
	muted = START.muted
	calm = false

static func read() -> void:
	keep = true
	calm = DisplayServer.accessibility_should_reduce_animation() == 1      # what the player has asked of the whole computer
	var f := ConfigFile.new()
	if f.load(FILE) != OK: return
	all = clampf(float(f.get_value("sound", "all", all)), 0, 1)
	effects = clampf(float(f.get_value("sound", "effects", effects)), 0, 1)
	around = clampf(float(f.get_value("sound", "around", around)), 0, 1)
	muted = f.get_value("sound", "muted", false) == true
	calm = f.get_value("picture", "calm", calm) == true

static func write() -> void:
	if not keep: return
	var f := ConfigFile.new()
	for k: String in ["all", "effects", "around", "muted"]: f.set_value("sound", k, {all = all, effects = effects, around = around, muted = muted}[k])
	f.set_value("picture", "calm", calm)
	f.save(FILE)
