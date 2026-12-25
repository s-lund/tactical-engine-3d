shader_type spatial;
// Murky water with a real surface: what stands in it shows through less the deeper it is, and has a pale line where it comes out (TerrainGroundShader.ts, water).
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
#include "surround.gdshaderinc"
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D where : filter_linear, repeat_disable;      // red: water, one point for a tile and one more around the map
uniform vec2 half_map = vec2(10.0);
uniform bool indoors = false;
global uniform float wind_time;
global uniform float rain;
varying vec3 at;

float h1(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h1(i), h1(i + vec2(1.0, 0.0)), f.x), mix(h1(i + vec2(0.0, 1.0)), h1(i + vec2(1.0, 1.0)), f.x), f.y); }
float waves(vec2 p) {
	float t = wind_time * 0.35;
	return vn(p * 1.1 + vec2(t, t * 0.6)) * 0.5 + vn(p * 2.3 - vec2(t * 0.8, -t)) * 0.3 + vn(p * 5.1 + vec2(-t, t * 1.3)) * 0.2;
}

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec2 shore = (vec2(vn(at.xz * 0.9), vn(at.xz * 0.9 + 11.0)) - 0.5) * 0.35;
	vec2 cell = (at.xz + shore + half_map) / 1.5;
	float wet = smoothstep(0.38, 0.56, texture(where, (cell + 1.0) / (half_map / 0.75 + 2.0)).r);
	float away = length(max(abs(at.xz) - half_map, 0.0));
	if (!indoors) wet *= 1.0 - smoothstep(3.0, 11.0, away);
	if (wet < 0.01) discard;
	float d = texture(depth_map, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
	float below = max(0.0, (at - (INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).xyz).y);      // how deep what lies there is under the surface
	vec2 q = at.xz;
	float w0 = waves(q);
	vec2 slope = vec2(waves(q + vec2(0.12, 0.0)) - w0, waves(q + vec2(0.0, 0.12)) - w0) * 1.5 + ripples(q, wind_time) * rain * 0.5;
	vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y));
	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	float fresnel = mix(0.10, 0.75, pow(1.0 - clamp(dot(n, eye), 0.0, 1.0), 2.6));
	vec3 col = mix(vec3(0.030, 0.045, 0.040), vec3(0.013, 0.024, 0.026), smoothstep(0.1, 0.7, below));
	float foam = (1.0 - smoothstep(0.015, 0.075, below)) * smoothstep(0.35, 0.65, vn(q * 6.0 + wind_time * 0.25) * 0.6 + w0 * 0.5);
	float dim = sight(at.xz);
	ALBEDO = mix(col, vec3(0.32, 0.35, 0.32), foam * 0.45) * dim;
	EMISSION = sky_light * (fresnel * (0.55 + 0.9 * smoothstep(0.5, 0.75, w0))) * dim * (1.0 - foam);
	ROUGHNESS = indoors ? 0.34 : 0.2;
	SPECULAR = (indoors ? 0.16 : 0.4) * dim;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.4);
	RADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
	ALPHA = wet * clamp(0.50 + 0.42 * (1.0 - exp(-below * 4.5)) + fresnel * 0.15, 0.0, 0.93);
}
