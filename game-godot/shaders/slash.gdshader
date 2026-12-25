shader_type spatial;
// The crescent a blow leaves in the air: UV.x along the way of the blade, UV.y from the inner to the outer border.
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
uniform vec3 colour : source_color = vec3(1.0);
uniform float t = 0.0;
void fragment() {
	float v = clamp(UV.y, 0.0, 1.0);
	float head = mix(-0.1, 1.5, t), behind = head - UV.x;
	float a = smoothstep(0.0, 0.05, behind) * smoothstep(0.75, 0.0, behind);
	a *= pow(v, 1.6) * smoothstep(1.0, 0.94, v) * smoothstep(0.0, 0.12, UV.x) * smoothstep(1.0, 0.85, UV.x);
	ALBEDO = mix(colour, vec3(1.0), 0.35 * pow(v, 4.0)) * a * 2.2;
}
