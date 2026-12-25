shader_type spatial;
// Fog, darkness and poison: many soft puffs that always face the eye, drift slowly and catch the light of the torches.  Custom x: number of its own, y: how dense.
render_mode blend_mix, depth_draw_never, shadows_disabled, cull_disabled, specular_disabled;
#include "surround.gdshaderinc"
#include "noise.gdshaderinc"
global uniform float wind_time;
uniform vec3 colour : source_color = vec3(0.7);
uniform vec3 deep : source_color = vec3(0.4);
uniform float dense = 0.6;
uniform float drift = 0.25;
varying vec4 how;
varying float high;
void vertex() {
	how = INSTANCE_CUSTOM;
	float size = length(MODEL_MATRIX[0].xyz), w = wind_time * 0.35 + how.x * 6.28;
	vec3 at = MODEL_MATRIX[3].xyz + vec3(sin(w), 0.35 * sin(w * 1.7), cos(w * 0.8)) * drift;
	MODELVIEW_MATRIX = VIEW_MATRIX;
	VERTEX = at + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y * 0.8 + INV_VIEW_MATRIX[2].xyz * 0.35) * size;
	high = VERTEX.y;
}
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p), n = fbm(p * 1.3 + vec2(how.x * 53.0, how.x * 17.0) + vec2(wind_time * 0.05, 0.0));
	float a = smoothstep(0.05, 0.85, (1.0 - r * r) * (0.35 + n * 1.2) - 0.08);
	ALBEDO = mix(deep, colour, clamp(0.5 - p.y * 0.22 + (n - 0.5) * 1.3, 0.0, 1.0));
	vec3 round_ = normalize(vec3(p.x * 0.7, -p.y * 0.7, 0.6));
	NORMAL = normalize(mix(normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz), round_, 0.25));
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.6);
	RADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
	ALPHA = a * dense * how.y * smoothstep(-0.05, 0.35, high);
}
