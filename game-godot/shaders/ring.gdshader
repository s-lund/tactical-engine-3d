shader_type spatial;
// A ring on the ground around whoever is chosen, on turn, or aimed at.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
instance uniform vec3 colour : source_color = vec3(.79, .64, .29);
instance uniform float strength = 1.0;
global uniform float wind_time;
void fragment() {
	float r = length(UV - .5) * 2.0, aa = fwidth(r);
	float a = smoothstep(.80 - aa, .80 + aa, r) * (1.0 - smoothstep(.90 - aa, .90 + aa, r));
	float inner = smoothstep(.45, .85, r) * (1.0 - smoothstep(.85, .87, r)) * .25;
	ALBEDO = colour;
	ALPHA = clamp(a + inner, 0.0, 1.0) * strength * (.82 + .18 * sin(wind_time * 3.14));
}
