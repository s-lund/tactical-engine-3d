class_name Lamp extends OmniLight3D
## The light of a lantern: warm, a little unsteady, with a soft glow around the flame.
static var _warm: GradientTexture2D
var stage: Stage
var _seed := randf() * 20
var _halo := MeshInstance3D.new()

func _init(stage_: Stage, glow_through_walls := true) -> void:
	stage = stage_
	light_color = Color("#ff9a4c")
	omni_range = 11
	omni_attenuation = 1.7
	shadow_enabled = false
	if _warm == null:
		var g := Gradient.new()
		g.offsets = [0.0, .14, .3, .5, .72, 1.0]
		g.colors = [Color8(255, 196, 120, 255), Color8(255, 150, 70, 128), Color8(255, 130, 56, 56), Color8(255, 120, 48, 20), Color8(255, 112, 42, 5), Color8(255, 110, 40, 0)]
		_warm = GradientTexture2D.new()
		_warm.gradient = g
		_warm.fill = GradientTexture2D.FILL_RADIAL
		_warm.fill_from = Vector2(.5, .5)
		_warm.fill_to = Vector2(1, .5)
		_warm.width = 128
		_warm.height = 128
	var q := QuadMesh.new()
	q.size = Vector2(1.5, 1.5)
	_halo.mesh = q
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.no_depth_test = glow_through_walls
	m.albedo_texture = _warm
	m.albedo_color = Color(1, 1, 1, .5)
	_halo.material_override = m
	_halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_halo)
	_process(0)

func _process(_dt: float) -> void:
	var t := stage.clock
	light_energy = 15 * stage.lamp_strength / PI * (1 + .07 * sin(t * 9 + _seed) + .05 * sin(t * 23 + _seed))
