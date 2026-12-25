shader_type spatial;
// Thin mist that drifts a little above the ground outside, darker where nobody of ours sees (AmbientMist.tsx).
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
#include "surround.gdshaderinc"
#include "noise.gdshaderinc"
global uniform float wind_time;
uniform vec3 colour : source_color = vec3(0.42, 0.45, 0.47);
uniform vec3 unseen : source_color = vec3(0.086, 0.106, 0.125);
uniform float strength = 0.09;
uniform float hidden_strength = 0.30;
uniform vec2 half_map;	// metres
varying vec2 at;
void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz; }
void fragment() {
	vec2 t = at / 1.5;
	float n = fbm(t * 0.42 + vec2(wind_time * 0.055, wind_time * 0.024)) * 0.62 + fbm(t * 0.36 - vec2(wind_time * 0.031, -wind_time * 0.034)) * 0.38;
	vec2 out_ = max(abs(at) - half_map, vec2(0.0)) / 1.5;
	float edge = 1.0 - smoothstep(0.6, 9.0, max(out_.x, out_.y)), hidden = 1.0 - smoothstep(0.35, 0.9, sight(at));
	ALBEDO = mix(colour, unseen, hidden);
	ALPHA = edge * mix(smoothstep(0.34, 0.74, n) * strength, smoothstep(0.26, 0.72, n) * hidden_strength, hidden);
}
