class_name Bolt extends Node3D
## An arrow or a spell on its way.  Orbs are the drawn ones of the engine with a real light in them; arrows are drawn along their way.
const COLOURS := {fire_bolt = "#ff9450", fireball = "#ff8040", guiding_bolt = "#ffe9a8", starry_wisp = "#b8c8ff", mage_bolt = "#a890ff", lightning_bolt = "#a8d8ff"}
var plane := MeshInstance3D.new()
var light := OmniLight3D.new()
var look := StandardMaterial3D.new()
var from: Vector3
var to: Vector3
var lasts := .3
var age := 0.0
var orb := true
var beyond := Vector3.INF      ## where it ends if it misses
var done := false
var owed := 0.0      ## parts of the trail, see Effects
signal landed

func _init(spec: Dictionary, a: Vector3, b: Vector3) -> void:
	from = a
	to = b
	orb = spec.get("style", "orb") != "missile"
	var what: String = spec.get("asset", "mage_bolt")
	if not ResourceLoader.exists("res://art/projectiles/%s.png" % what): what = "mage_bolt" if orb else "arrow"
	var q := QuadMesh.new()
	q.size = Vector2(.95, .95) if orb else Vector2(1.0, 1.0)
	plane.mesh = q
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	look.albedo_texture = load("res://art/projectiles/%s.png" % what)
	look.uv1_scale = Vector3(.25 if orb else .125, 1, 1)
	if orb:
		look.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		look.albedo_color = Color(1.6, 1.6, 1.6)
	plane.material_override = look
	plane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(plane)
	light.light_color = Color(COLOURS.get(what, "#ffd0a0"))
	light.omni_range = 6
	light.omni_attenuation = 1.6
	light.light_energy = 7.5 if orb else 0.0
	add_child(light)
	lasts = maxf(.12, a.distance_to(b) / (11.0 if orb else 21.0))
	position = a

func step(dt: float, stage: Stage) -> void:
	age += dt
	var k := minf(1, age / lasts)
	position = from.lerp(to, k)
	if not orb: position.y += sin(k * PI) * from.distance_to(to) * .035
	plane.global_basis = stage.camera.global_basis
	if orb: look.uv1_offset.x = int(age * 12) % 4 / 4.0
	else:      # turned on the screen so that it points along its way
		var d := stage.camera.unproject_position(to) - stage.camera.unproject_position(from)
		look.uv1_offset.x = .75      # the view that points to the right
		plane.rotate_object_local(Vector3.BACK, -d.angle())
	if k < 1: return
	if not done:
		done = true
		landed.emit()
		if beyond == Vector3.INF: queue_free()
	if beyond == Vector3.INF: return
	var past := age - lasts      # it missed: on to the ground behind, where an arrow stays for a moment
	var on := minf(1, past / maxf(.05, to.distance_to(beyond) / (11.0 if orb else 21.0)))
	position = to.lerp(beyond, on)
	light.light_energy *= .9
	if on >= 1: look.albedo_color.a = 0.0 if orb else clampf((1.6 - past) * 2, 0, 1)
	if past > (.5 if orb else 1.6): queue_free()
