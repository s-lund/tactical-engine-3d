shader_type spatial;
// A small ball of light.
render_mode unshaded, blend_premul_alpha, depth_draw_never, shadows_disabled, cull_back, fog_disabled;
uniform vec3 colour : source_color = vec3(1.0, 0.9, 0.6);
void fragment() {
	float e = clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0), a = smoothstep(0.0, 0.7, e);
	ALBEDO = mix(colour, vec3(1.0), pow(e, 3.0) * 0.75) * a * 1.5;
	ALPHA = a * 0.8;
}
