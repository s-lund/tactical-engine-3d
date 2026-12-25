// Trees, stones and goods as models, lit like the drawings: the same light of their own, no reflections except on iron.  They sway with the wind.  Ported from workshop-3d/battle-map/scenery.js.
#include "surround.gdshaderinc"
global uniform vec3 own_light;
global uniform float wind_time;
uniform sampler2D albedo_map : source_color, filter_linear_mipmap_anisotropic, hint_default_white;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_map : filter_linear_mipmap_anisotropic, hint_default_white;
uniform vec4 colour : source_color = vec4(1.0);
uniform float roughness = 1.0;
uniform float metallic = 0.0;
uniform float glow = 0.0;
uniform float bump = 1.0;
uniform bool leaves = false;
instance uniform float tall = 1.0;
instance uniform float sway = 0.0;
instance uniform float phase = 0.0;
instance uniform float seen = 1.0;
varying flat float dim;      // what was seen once is remembered darker

void vertex() {
	dim = sight(NODE_POSITION_WORLD.xz);
	float k = clamp(VERTEX.y / tall, 0.0, 1.0), w = wind_time + phase;
	vec3 at = VERTEX;
	k *= k;
	VERTEX.x += sway * k * (sin(w * 1.3) + 0.4 * sin(w * 3.1));
	VERTEX.z += sway * k * 0.6 * sin(w * 0.9 + 1.7);
	if (leaves) VERTEX.y += sway * 0.22 * sin(w * 2.7 + at.x * 4.1 + at.z * 3.3);
}

vec4 stuff(vec2 uv, vec4 point) {
	vec4 a = texture(albedo_map, uv) * colour;
	return vec4(veil(a.rgb * point.rgb, dim), a.a);
}

void light() {
	// a lamp a hand's breadth away would burn its own lantern white
	float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	DIFFUSE_LIGHT += min(vec3(nl) * ATTENUATION * LIGHT_COLOR / PI, vec3(3.4));
	// the dull sheen of leaves and stone
	vec3 h = normalize(VIEW + LIGHT);
	float a = ROUGHNESS * ROUGHNESS, a2 = a * a, nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = clamp(dot(NORMAL, VIEW), 0.001, 1.0), d = nh * nh * (a2 - 1.0) + 1.0;
	float v = 0.5 / max(nl * sqrt(nv * nv * (1.0 - a2) + a2) + nv * sqrt(nl * nl * (1.0 - a2) + a2), 0.001), fr = 0.04 + 0.96 * pow(1.0 - clamp(dot(VIEW, h), 0.0, 1.0), 5.0);
	SPECULAR_LIGHT += min(fr * v * a2 / (PI * d * d) * nl * ATTENUATION * LIGHT_COLOR, vec3(0.10));
}
