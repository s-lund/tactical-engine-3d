shader_type spatial;
// A ring on the ground around whoever is chosen, on turn or aimed at, and thinner ones for spells that work on somebody (four or six corners, so that they differ without colour).
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
instance uniform vec3 colour : source_color = vec3(.79, .64, .29);
instance uniform float strength = 1.0;
instance uniform int sides = 0;
global uniform float wind_time;
void fragment() {
	vec2 p = (UV - .5) * 2.0;
	float r = length(p);
	if (sides > 0) {
		float part = PI / float(sides), a = mod(atan(p.y, p.x) + part, 2.0 * part) - part;
		r *= cos(a) / cos(part) * .93;
	}
	float aa = fwidth(r), thin = sides > 0 || strength < .99 ? .05 : 0.0;
	float a = smoothstep(.80 + thin - aa, .80 + thin + aa, r) * (1.0 - smoothstep(.90 - aa, .90 + aa, r));
	float inner = smoothstep(.45, .85, r) * (1.0 - smoothstep(.85, .87, r)) * .25;
	ALBEDO = colour;
	ALPHA = clamp(a + inner, 0.0, 1.0) * strength * (.82 + .18 * sin(wind_time * 3.14));
}
