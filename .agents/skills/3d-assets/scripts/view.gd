extends Node
## Pictures of models in the light of the game, for a3d.py.  Runs in a copy of the game, never in game-godot/ itself.
##   godot --path <copy> res://scenes/a3d_view.tscn -- --jobs <jobs.json>
## jobs.json: [{file, kind, form: "3d"|"sprite", clip, time, turn, zoom, w, h, high, shadow_only}]   time < 0: the first blow.  high: part of the height in the middle of the picture.
## lean: degrees by which the figure is laid back, so that the camera, which looks down on the ground, sees it straight from the front as the drawing does.
## A job with "times": [..] and "%d" in file saves one picture for each of these moments.
var light_name := "dusk"

func _ready() -> void:
	var a := Cli.read()
	light_name = a.get("light", "dusk")
	var jobs: Variant = JSON.parse_string(FileAccess.get_file_as_string(a.get("jobs", "")))
	if not jobs is Array:
		push_error("no jobs")
		get_tree().quit(1)
		return
	for j: Dictionary in jobs: await _one(j)
	get_tree().quit()

func _ghost(n: Node) -> void:
	if n is GeometryInstance3D:
		if n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF: n.visible = false
		else: n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	for c in n.get_children(): _ghost(c)

func _one(j: Dictionary) -> void:
	var v := SubViewport.new()
	v.size = Vector2i(int(j.w), int(j.h))
	v.own_world_3d = true
	v.msaa_3d = Viewport.MSAA_4X
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(v)
	var s := Stage.new()
	v.add_child(s)
	s.light(light_name)
	s.finish.corners = 0
	s.lay_ground(40, 40, func(x: float, z: float) -> Array: return [.45 * Stage.patchy(x * .3, z * .3), 0, 0, 0], 0)
	s.ground_look.set_shader_parameter("grid", .12)
	var m: Actor = Kinds.make(j.kind, j.get("form", "3d"))
	m.heading = float(j.get("turn", PI / 4))
	var bed := Node3D.new()
	s.add_child(bed)
	bed.add_child(m)
	m.update(0)
	var clip: String = j.get("clip", "idle")
	var moves: bool = m is Model and m.player != null and m.player.has_animation(clip)
	if m is Drawing and not Kinds.is_scenery(j.kind): m.hold_pose(clip)
	s.zoom_to = float(j.zoom)
	s.target_to = Vector3(0, float(j.get("tall", m.tall)) * float(j.get("high", .5)), 0)
	s.look(0)
	var lean := deg_to_rad(float(j.get("lean", 0)))
	if lean != 0:
		var cam := v.get_camera_3d()
		var mid := s.target_to
		var turn := Basis(cam.global_basis.x.normalized(), -lean)
		bed.global_transform = Transform3D(turn, mid - turn * mid)
	var times: Array = j.get("times", [j.get("time", 0.0)])
	for i in times.size():
		if moves:
			var t := float(times[i])
			if t < 0:
				var about: Variant = m.card.animations.get(clip, {}).get("hit", .8)
				t = about[0] if about is Array else about
			m.player.play(clip)
			m.player.seek(clampf(t, 0, m.player.get_animation(clip).length - .001), true)
		if j.get("shadow_only", false): _ghost(m)
		for n in 3: await get_tree().process_frame
		await Cli.save(v, String(j.file) % i if j.has("times") else String(j.file))
	v.queue_free()
	await get_tree().process_frame
