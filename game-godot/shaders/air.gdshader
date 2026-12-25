shader_type spatial;
// Small things in the air that move by themselves: rain, hail, dust, embers, midges.  Each has its place (the transform) and a number of its own (custom x); custom y: how high above the ground it begins.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
#include "surround.gdshaderinc"
global uniform float wind_time;
uniform int kind = 0;	// 0 rain, 1 hail, 2 dust, 3 embers, 4 insects
uniform vec3 colour : source_color = vec3(0.7, 0.8, 0.85);
uniform float strength = 1.0;
uniform float high = 4.4;
uniform float size = 1.0;
varying float a;
void vertex() {
	float k = INSTANCE_CUSTOM.x, t = wind_time, q;
	vec3 at = MODEL_MATRIX[3].xyz, side = INV_VIEW_MATRIX[0].xyz, up = INV_VIEW_MATRIX[1].xyz;
	vec2 s = vec2(0.03) * size;
	a = strength;
	if (kind == 0) {
		q = fract(t * (1.55 + k * 0.5) + k * 17.0);
		at += vec3(0.18, 0.0, 0.10) * (q - 0.5) + vec3(0.0, high * (1.0 - q), 0.0);
		up = normalize(vec3(-0.18, high, -0.10));
		s = vec2(0.016, 0.52) * size;
		a *= smoothstep(0.0, 0.12, q) * smoothstep(1.0, 0.96, q);
	} else if (kind == 1) {
		q = fract(t * (0.9 + k * 0.5) + k * 17.0);
		at += vec3(1.1, 0.0, 0.6) * (q - 0.5) + vec3(0.0, high * (1.0 - q), 0.0);
		s = vec2(0.035 + 0.03 * fract(k * 7.0)) * size;
		a *= smoothstep(0.0, 0.2, q);
	} else if (kind == 2) {
		float w = t * (0.12 + 0.1 * k) + k * 40.0;
		at += vec3(sin(w * 1.3) * 0.9, INSTANCE_CUSTOM.y + 0.35 * sin(w), cos(w) * 0.9);
		s = vec2(0.012 + 0.016 * fract(k * 5.0)) * size;
		a *= 0.35 + 0.65 * pow(0.5 + 0.5 * sin(w * 5.0 + k * 9.0), 2.0);
	} else if (kind == 3) {
		q = fract(t * (0.28 + k * 0.22) + k * 17.0);
		at += vec3(sin(t * 1.7 + k * 30.0) * 0.18 * q + 0.25 * q, q * high, cos(t * 1.3 + k * 50.0) * 0.18 * q);
		s = vec2(0.022 + 0.02 * fract(k * 5.0)) * size * (1.0 - q * 0.6);
		a *= smoothstep(0.0, 0.1, q) * (1.0 - q);
	} else {
		float w = t * (2.2 + 2.4 * k) + k * 60.0;
		at += vec3(sin(w) * 0.5 + sin(w * 2.7) * 0.2, INSTANCE_CUSTOM.y + 0.3 * sin(w * 1.9), cos(w * 1.2) * 0.5 + cos(w * 3.1) * 0.18);
		s = vec2(0.03 + 0.02 * fract(k * 5.0)) * size;
	}
	a *= sight(at.xz) > 0.7 ? 1.0 : 0.0;
	MODELVIEW_MATRIX = VIEW_MATRIX;
	VERTEX = at + side * VERTEX.x * s.x * 2.0 + up * VERTEX.y * s.y * 2.0;
}
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	ALBEDO = colour;
	ALPHA = a * (kind == 0 ? (1.0 - abs(p.x)) * (1.0 - UV.y * 0.7) : smoothstep(1.0, 0.4, length(p)));
}
