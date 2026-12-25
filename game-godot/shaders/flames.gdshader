shader_type spatial;
// Fire that burns on: a wall (UV.x along it in metres) or around a ball.
render_mode unshaded, blend_premul_alpha, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
#include "noise.gdshaderinc"
global uniform float wind_time;
uniform bool ball = false;
varying vec3 out_;
void vertex() { out_ = VERTEX; }
void fragment() {
	float t = wind_time, a, heat;
	if (ball) {
		float edge = dot(normalize(NORMAL), VIEW), n = fbm(vec2(atan(out_.x, out_.z) * 1.6 + t * 0.4, out_.y * 4.0 - t * 2.4));
		heat = clamp(n * 0.9 + edge * 0.45 - 0.25, 0.0, 1.0);
		a = smoothstep(0.05, 0.45, edge * 1.1 + n * 0.5 - 0.25);
	} else {
		float y = 1.0 - UV.y, n = fbm(vec2(UV.x * 1.9 + sin(t * 1.3 + UV.x) * 0.15, y * 2.1 - t * 1.9));
		float high = 0.62 + 0.38 * noise(vec2(UV.x * 1.4, t * 1.6));
		heat = clamp(n * 1.35 - y / high * 0.85 + 0.22, 0.0, 1.0);
		a = smoothstep(0.10, 0.42, n * 1.3 - y / high * 0.95 + 0.18) * smoothstep(0.0, 0.05, y);
	}
	vec3 c = mix(vec3(0.55, 0.05, 0.005), vec3(1.0, 0.26, 0.02), smoothstep(0.05, 0.45, heat));
	c = mix(c, vec3(1.0, 0.58, 0.12), smoothstep(0.5, 0.95, heat));
	ALBEDO = c * a * (ball ? 0.95 : 0.85);
	ALPHA = a * 0.6;
}
