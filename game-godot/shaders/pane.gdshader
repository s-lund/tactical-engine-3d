shader_type spatial;
// Things made of nothing but light: walls of force and wind, domes, images that are not there.
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
#include "noise.gdshaderinc"
global uniform float wind_time;
uniform vec3 colour : source_color = vec3(0.6, 0.9, 1.0);
uniform float strength = 1.0;
uniform int kind = 0;	// 0 force, 1 an image, 2 a curtain that fades upwards, 3 wind, 4 a dome
void fragment() {
	float t = wind_time, y = clamp(1.0 - UV.y, 0.0, 1.0), a, edge = 1.0 - min(1.0, abs(dot(normalize(NORMAL), VIEW)));
	if (kind == 0) {
		vec2 p = vec2(UV.x * 2.6, y * 4.6), q = vec2(p.x + 0.5 * mod(floor(p.y), 2.0), p.y), f = abs(fract(q) - 0.5);
		float net = smoothstep(0.42, 0.5, max(f.x, f.y));
		a = 0.13 + 0.20 * net + 0.30 * smoothstep(0.55, 0.8, fbm(vec2(UV.x * 0.9 + t * 0.25, y * 1.6 - t * 0.2))) + 0.55 * smoothstep(0.965, 0.995, y) + 0.3 * smoothstep(0.03, 0.0, y);
	} else if (kind == 1) {
		float line = 0.5 + 0.5 * sin(y * 70.0 - t * 5.0);
		vec2 e = min(UV, 1.0 - UV);
		a = 0.05 + 0.07 * line * fbm(vec2(UV.x * 3.0, y * 4.0 - t)) + 0.40 * (1.0 - smoothstep(0.0, 0.03, min(e.x, e.y))) * (0.7 + 0.3 * sin(t * 2.0 + y * 6.0));
	} else if (kind == 2) a = pow(1.0 - y, 1.6) * (0.20 + 0.16 * noise(vec2(UV.x * 9.0, t * 0.7)) + 0.12 * noise(vec2(UV.x * 24.0, y * 2.0 - t))) * smoothstep(0.0, 0.55, 1.0 - edge);
	else if (kind == 3) a = (0.05 + 0.42 * smoothstep(0.58, 0.85, noise(vec2(UV.x * 0.7 - t * 3.4, y * 9.0 + UV.x * 0.6))) + 0.25 * smoothstep(0.62, 0.85, noise(vec2(UV.x * 1.4 - t * 5.0, y * 16.0)))) * smoothstep(1.0, 0.75, y) * smoothstep(0.0, 0.1, y);
	else a = 0.03 + 0.42 * pow(edge, 3.0) + 0.10 * smoothstep(0.6, 0.85, fbm(vec2(UV.x * 14.0 + t * 0.2, y * 5.0)));
	ALBEDO = colour * a * strength;
}
