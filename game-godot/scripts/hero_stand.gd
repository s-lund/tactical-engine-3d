class_name HeroStand extends Control
## The hero in the making on a small stage: it breathes, can be turned (drag, Q and E) and looked at from close by (wheel).
## Its points are worked out in a thread of its own; while that runs, the figure before stays, and of several changes only the last one is made.
const LIGHT := "dusk"
const FROM := deg_to_rad(305)      ## the camera stands where the sun shines on the face from the side
signal undo
var actor: Actor
var yaw := .35
var near := 0.0      ## 0 = the whole figure, 1 = the head
var near_to := 0.0
var frame_hair := false      ## include the ends of braids when trying on hair
var _view := SubViewport.new()
var _stage := Stage.new()
var _cam := Camera3D.new()
var _turn := .35
var _shape := HeroShape.new()
var _thread: Thread
var _want := {}
var _want_dress: Variant = ""
var _want_species := "human"
var _want_size := "medium"
var _shown := ""      # what the figure body/head was made for
var _shown_dress_key := ""      # what dress/weapon rig is currently mounted
var _body: ArrayMesh
var _eyes := 1.6      # height of the middle of the head
var _extra := 0.0
var _above := 0.0      # height of crown/horns above _eyes so Head zoom frames tall horns cleanly
var _top := 0.0      # highest head/horn point in world meters so Whole figure frames tall horns cleanly
var _drag := false

func _init() -> void:
	name = "Stand"
	mouse_default_cursor_shape = Control.CURSOR_DRAG
	accessibility_name = "Your hero"
	_shape.threads = clampi(OS.get_processor_count() / 2, 1, 8)
	_view.own_world_3d = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_view.positional_shadow_atlas_size = 0
	add_child(_view)
	_view.add_child(_stage)
	var floor_ := MeshInstance3D.new()
	var disc := CylinderMesh.new()
	disc.top_radius = .62
	disc.bottom_radius = .66
	disc.height = .07
	disc.radial_segments = 96
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color("#4d4439")
	stone.roughness = .95
	disc.material = stone
	floor_.mesh = disc
	floor_.position.y = -.036
	_view.add_child(floor_)
	_view.add_child(Stage.contact(.42))
	_cam.fov = 20
	_cam.near = .05
	_view.add_child(_cam)
	resized.connect(_fit)

func _ready() -> void: _cam.make_current()      # after the camera of the stage

func _enter_tree() -> void:
	_stage.light(LIGHT)
	_stage.world.environment.background_color = Color("#3a3026")
	_stage.finish.corners = .22
	get_window().size_changed.connect(_fit)
	_fit()

## The light of figures is the same in all worlds: the map gets its own back.
func _exit_tree() -> void:
	get_window().size_changed.disconnect(_fit)
	if is_instance_valid(Stage.on_map): Stage.on_map.light(Stage.on_map.time)

func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _thread: HeroShape.wait_for(_thread)

func _fit() -> void: if is_inside_tree(): _view.size = Vector2i((size * get_window().content_scale_factor).round().max(Vector2(8, 8)))      # as sharp as the window, not as the menu

func busy() -> bool: return _thread != null

static func _dress_outfit(dress: Variant) -> String: return str(dress.get("outfit", "")) if dress is Dictionary else ""

static func _dress_slots(dress: Variant) -> Dictionary:
	if not dress is Dictionary: return {}
	var s: Variant = dress.get("slots")
	if s is Dictionary: return s
	var r := {}
	for k: String in ["head_piece", "hide_hair", "cloak_piece", "armor_fx", "head_fx", "cloak_fx"]:
		if dress.has(k): r[k] = dress[k]
	return r

static func _dress_key(dress: Variant) -> String:
	if not dress is Dictionary: return ""
	return JSON.stringify([
		str(dress.get("hold", "")),
		str(dress.get("right", "")),
		str(dress.get("left", "")),
		bool(dress.get("flip_l", false)),
		float(dress.get("roll_r", 0.0)),
		float(dress.get("roll_l", 0.0)),
		float(dress.get("shift_r", 0.0)),
		float(dress.get("shift_l", 0.0)),
		dress.get("right_fx", {}),
		dress.get("left_fx", {}),
		str(dress.get("light_bone", "")),
		bool(dress.get("hooded", false)),
	], "", true)

## Shows this look in plain shirt & hose, as soon as it is worked out; other colours at once.
func show_look(l: Dictionary, species := "human", size := "medium") -> void:
	_show_target(l, "", species, size)

## Live 3D try-on: shows this look dressed in a HeroGear.resolve() / HeroGear.preview() spec (armor, head, cloak, weapons, magic shader FX).
func show_dressed(l: Dictionary, dress_spec: Dictionary, species := "human", size := "medium") -> void:
	_show_target(l, dress_spec.duplicate(true), species, size)

func _show_target(l: Dictionary, dress: Variant, species: String, size: String) -> void:
	_want = l.duplicate(true)
	_want_dress = dress
	_want_species = species
	_want_size = size
	if _thread: return
	var outfit := _dress_outfit(dress)
	var slots := _dress_slots(dress)
	var want_form := HeroShape.form(l, outfit, species, size, slots)
	var want_dkey := _dress_key(dress)
	if actor is HeroModel and want_form == _shown and (actor as HeroModel).species == species and (actor as HeroModel).size == size:
		if want_dkey == _shown_dress_key:
			actor.colour(l)
			return
		# Same baked body/head/slots — only weapon hands or weapon FX changed: swap rig immediately without spawning a thread.
		_mount(l, dress, species, size, want_dkey)
		return
	_thread = Thread.new()
	_thread.start(_work.bind(_want, _want_dress, _want_species, _want_size))

func _work(l: Dictionary, dress: Variant, species: String, size: String) -> void:
	_shape.work(l, _dress_outfit(dress), species, size, _dress_slots(dress))
	_done.call_deferred(l, dress, species, size)

func _mount(l: Dictionary, dress: Variant, species: String, size: String, dkey: String) -> void:
	var at: float = actor.player.current_animation_position if actor is HeroModel and _shown_dress_key == dkey else 0.0
	_put(HeroModel.new(l, dress, {body = _shape.body, head = _shape.head, joints = _shape.joints}, "", species, size))
	if at > 0.0: (actor as HeroModel).player.seek(at, true)
	_body = _shape.body
	_shown_dress_key = dkey

func _done(l: Dictionary, dress: Variant, species: String, size: String) -> void:
	_thread.wait_to_finish()
	_thread = null
	var outfit := _dress_outfit(dress)
	var slots := _dress_slots(dress)
	var dkey := _dress_key(dress)
	_shown = HeroShape.form(l, outfit, species, size, slots)
	if actor is HeroModel and _shape.body == _body and (actor as HeroModel).species == species and (actor as HeroModel).size == size and dkey == _shown_dress_key:
		actor.new_head(_shape.head, l)
	else:
		_mount(l, dress, species, size, dkey)
	var s := HeroLook.scale_of(species, size)
	var head_y := _shape.joints[HeroLook.card().bones.find("head")].y
	_eyes = head_y * s
	# Measure the dressed hair below and horns/helm/crown above, scaled by species_scale.
	_extra = 0.0
	_above = 0.0
	_top = 0.0
	for part: Dictionary in _shape.head_parts:
		var points: PackedVector3Array = part.arrays[Mesh.ARRAY_VERTEX]
		if part.paint.kind == "hair":
			for p in points: _extra = maxf(_extra, (head_y - p.y - .18) * s)
		if part.paint.kind in ["horns", "hair"]:
			for p in points:
				_above = maxf(_above, (p.y - head_y - .16) * s)
				_top = maxf(_top, p.y * s)
	for part: Dictionary in _shape.parts:
		if part.get("slot") == "head":
			var points: PackedVector3Array = part.arrays[Mesh.ARRAY_VERTEX]
			for p in points:
				_above = maxf(_above, (p.y - head_y - .16) * s)
				_top = maxf(_top, p.y * s)
	_show_target(_want, _want_dress, _want_species, _want_size)

## The figure of a portrait instead.
func show_kind(kind: String) -> void:
	if actor and actor.kind == kind: return
	_shown = ""
	_shown_dress_key = ""
	_extra = 0.0
	_above = 0.0
	_top = 0.0
	_put(Kinds.make(kind, "3d"))
	_eyes = actor.tall * .9

func _put(a: Actor) -> void:
	if actor: actor.queue_free()
	actor = a
	_view.add_child(a)

func _process(dt: float) -> void:
	_stage.clock += dt
	RenderingServer.global_shader_parameter_set("wind_time", _stage.clock)
	near = lerpf(near, near_to, 1 - exp(-dt * 9))
	_turn = lerpf(_turn, yaw, 1 - exp(-dt * 12))
	var whole := maxf(actor.tall if actor else 1.8, _top)
	var room := _extra if frame_hair else 0.0
	var lift := maxf(0.0, _above)
	var at := Vector3(0, lerpf(whole * .5, _eyes - room * .45 + lift * .48, smoothstep(0, 1, near)), 0)
	var far := lerpf(whole * .56, .24 + room * .6 + lift * .9, near) / tan(deg_to_rad(_cam.fov / 2))
	_cam.position = at + Vector3(sin(FROM), .06, cos(FROM)) * far
	_cam.look_at(at)
	if actor:
		actor.heading = FROM + _turn
		actor.update(dt)
	queue_redraw()

func _draw() -> void:
	draw_texture_rect(_view.get_texture(), Rect2(Vector2.ZERO, size), false)
	draw_rect(Rect2(Vector2.ZERO, size), Ui.BORDER, false, 1)

func turn(by: float) -> void: yaw += by

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]: _drag = e.pressed
		elif e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]: near_to = clampf(near_to + (.2 if e.button_index == MOUSE_BUTTON_WHEEL_UP else -.2), 0, 1)
		else: return
		accept_event()
	elif e is InputEventMouseMotion and _drag:
		yaw += e.relative.x * .012
		_turn = yaw
		accept_event()

func _shortcut_input(e: InputEvent) -> void:
	if not e is InputEventKey or not e.pressed or not is_visible_in_tree() or get_viewport().gui_get_focus_owner() is LineEdit: return
	if e.keycode == KEY_Z and e.is_command_or_control_pressed():
		undo.emit()
		get_viewport().set_input_as_handled()
	elif e.keycode in [KEY_Q, KEY_E] and not e.ctrl_pressed and not e.alt_pressed:
		turn(-.4 if e.keycode == KEY_Q else .4)
		get_viewport().set_input_as_handled()
