// What a surface of a 3D figure looks like.
#include "surround.gdshaderinc"
global uniform vec3 own_light;
global uniform float wind_time;
uniform sampler2D albedo_map : source_color, filter_linear_mipmap_anisotropic, hint_default_white;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_map : filter_linear_mipmap_anisotropic, hint_default_white;
uniform vec4 colour : source_color = vec4(1.0);
uniform float roughness = 1.0;
uniform float metallic = 0.0;
uniform float bump = 1.0;
uniform vec3 glow_emissive = vec3(0.0);
uniform vec3 magic_tint = vec3(1.0);
uniform vec3 magic_emissive = vec3(0.0);
uniform float magic_strength = 0.0;
uniform float magic_pulse = 0.0;
uniform float magic_metal_only = 1.0;
instance uniform float flash = 0.0;
instance uniform vec3 rim = vec3(0.0);
instance uniform float shade = 1.0;      // less: somebody else matters now, or it is dead
instance uniform float seen = 1.0;

void figure_of(vec3 painted, vec2 uv, vec3 view, mat4 inv_view, inout vec3 albedo, inout float rough, inout float metal, inout float spec, inout vec3 normal, vec3 tangent, vec3 binormal, inout vec4 irradiance, inout vec3 emission) {
	vec3 a = painted * shade;
	vec3 orm = texture(orm_map, uv).rgb;
	albedo = a;
	rough = clamp(orm.g * roughness, 0.05, 1.0);
	metal = orm.b * metallic;
	spec = 0.35 * mix(1.0, 0.45, smoothstep(0.45, 0.8, orm.g * roughness) * (1.0 - metal));      // hair and cloth would turn grey
	if (bump > 0.0) normal = bumped(normal_map, uv, bump, normal, tangent, binormal);
	irradiance = surround(normal, inv_view, 1.0);
	float edge = pow(1.0 - abs(dot(normalize(normal), view)), 2.0);
	float magic_mask = smoothstep(0.18, 0.48, metal);
	float m = mix(max(magic_mask, 0.15 + edge * 0.55), magic_mask, magic_metal_only);
	float pulse_factor = magic_pulse > 0.0 ? (0.82 + 0.18 * sin(wind_time * magic_pulse)) : 1.0;
	albedo *= mix(vec3(1.0), magic_tint, m);
	emission = a * own_light * 0.28 + glow_emissive * 1.4 * shade + magic_emissive * magic_strength * pulse_factor * m * (0.22 + 0.90 * edge) * shade + (a * 6.0 + 0.10) * flash + rim * (0.16 + edge);
	albedo *= 1.0 - flash;
}

// point: the shade in folds is stored in the colours of the points
void figure(vec2 uv, vec3 point, vec3 view, mat4 inv_view, inout vec3 albedo, inout float rough, inout float metal, inout float spec, inout vec3 normal, vec3 tangent, vec3 binormal, inout vec4 irradiance, inout vec3 emission) {
	figure_of(texture(albedo_map, uv).rgb * colour.rgb * point, uv, view, inv_view, albedo, rough, metal, spec, normal, tangent, binormal, irradiance, emission);
}

// Only a part of the pixels, evenly scattered: for somebody who is invisible.
bool scattered_away(vec2 pixel) { return fract(52.9829189 * fract(dot(floor(pixel), vec2(0.06711056, 0.00583715)))) > seen; }
