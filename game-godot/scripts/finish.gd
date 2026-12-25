class_name Finish extends CompositorEffect
## The last step of the picture, the same sums as in the browser version (three.js: AgX, exposure 1.24) and the demo (look.js: warmer colours, darker corners).
## Godot has an AgX of its own, but with another curve: figures came out much darker with it.

const CODE := """#version 450
layout(local_size_x = 8, local_size_y = 8) in;
layout(rgba16f, set = 0, binding = 0) uniform restrict image2D picture;
layout(push_constant, std430) uniform Set { vec2 size; float exposure; float saturation; float corners; float grey; vec2 none; } how;
const mat3 IN = mat3(0.856627153315983, 0.137318972929847, 0.11189821299995, 0.0951212405381588, 0.761241990602591, 0.0767994186031903, 0.0482516061458583, 0.101439036467562, 0.811302368396859);
const mat3 OUT = mat3(1.1271005818144368, -0.1413297634984383, -0.14132976349843826, -0.11060664309660323, 1.157823702216272, -0.11060664309660294, -0.016493938717834573, -0.016493938717834257, 1.2519364065950405);
const mat3 TO2020 = mat3(0.6274, 0.0691, 0.0164, 0.3293, 0.9195, 0.0880, 0.0433, 0.0113, 0.8956);
const mat3 FROM2020 = mat3(1.6605, -0.1246, -0.0182, -0.5876, 1.1329, -0.1006, -0.0728, -0.0083, 1.1187);
vec3 curve(vec3 x) { vec3 x2 = x * x, x4 = x2 * x2; return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232; }
void main() {
	ivec2 at = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(at, ivec2(how.size)))) return;
	vec3 c = max(imageLoad(picture, at).rgb, 0.0);
	c = mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, how.saturation * (1.0 - how.grey));
	vec2 d = ((vec2(at) + 0.5) / how.size - 0.5) * vec2(1.05, 1.15);
	c *= 1.0 - how.corners * smoothstep(0.22, 0.85, length(d) * 1.25);
	c = IN * (TO2020 * (max(c, 0.0) * how.exposure));
	c = curve(clamp((log2(max(c, 1e-10)) + 12.47393) / 16.499999, 0.0, 1.0));
	c = clamp(FROM2020 * pow(max(OUT * c, 0.0), vec3(2.2)), 0.0, 1.0);
	imageStore(picture, at, vec4(c, 1.0));
}
"""
var exposure := 1.24
var saturation := 1.12
var corners := .3
var grey := 0.0      ## 1: everything without colour, for the end of a lost fight
var _device: RenderingDevice
var _shader: RID
var _pipeline: RID

func _init() -> void:
	effect_callback_type = EFFECT_CALLBACK_TYPE_POST_TRANSPARENT
	_device = RenderingServer.get_rendering_device()
	RenderingServer.call_on_render_thread(_prepare)

func _prepare() -> void:
	if _device == null: return
	var s := RDShaderSource.new()
	s.language = RenderingDevice.SHADER_LANGUAGE_GLSL
	s.source_compute = CODE
	var p := _device.shader_compile_spirv_from_source(s)
	if p.compile_error_compute: push_error(p.compile_error_compute)
	_shader = _device.shader_create_from_spirv(p)
	if _shader.is_valid(): _pipeline = _device.compute_pipeline_create(_shader)

func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _shader.is_valid(): _device.free_rid(_shader)

func _render_callback(_type: int, data: RenderData) -> void:
	if not _pipeline.is_valid(): return
	var b := data.get_render_scene_buffers() as RenderSceneBuffersRD
	var size := b.get_internal_size()
	if size.x == 0 or size.y == 0: return
	var u := RDUniform.new()
	u.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE
	u.binding = 0
	u.add_id(b.get_color_layer(0))
	var known := PackedFloat32Array([size.x, size.y, exposure, saturation, corners, grey, 0, 0]).to_byte_array()
	var list := _device.compute_list_begin()
	_device.compute_list_bind_compute_pipeline(list, _pipeline)
	_device.compute_list_bind_uniform_set(list, UniformSetCacheRD.get_cache(_shader, 0, [u]), 0)
	_device.compute_list_set_push_constant(list, known, known.size())
	_device.compute_list_dispatch(list, ceili(size.x / 8.0), ceili(size.y / 8.0), 1)
	_device.compute_list_end()
