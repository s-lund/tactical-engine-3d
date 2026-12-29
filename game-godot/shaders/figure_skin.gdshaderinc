// Skin surface of a 3D hero: optional desaturation for non-human skin hues and an optional marking/scar overlay.
// When skin_desat == 0.0 and marking_strength == 0.0, output is identical to figure.gdshaderinc.
#include "figure.gdshaderinc"

uniform float skin_desat = 0.0;
uniform float base_luma = 1.0;
uniform sampler2D marking_map : filter_linear_mipmap_anisotropic, hint_default_black;
uniform vec4 marking_colour : source_color = vec4(1.0);
uniform float marking_strength = 0.0;
uniform float marking_rough = 0.0;

void figure_skin(vec2 uv, vec3 point, vec3 view, mat4 inv_view, inout vec3 albedo, inout float rough, inout float metal, inout float spec, inout vec3 normal, vec3 tangent, vec3 binormal, inout vec4 irradiance, inout vec3 emission) {
	vec3 tex = texture(albedo_map, uv).rgb;
	float tl = dot(tex, vec3(0.2126, 0.7152, 0.0722));
	vec3 base = mix(tex, vec3(tl), skin_desat);
	float pl = dot(point, vec3(0.2126, 0.7152, 0.0722));
	vec3 pt = mix(point, vec3(pl), skin_desat);
	vec3 painted = base * colour.rgb * pt;
	float m = texture(marking_map, uv).r * marking_strength;
	if (m > 0.001) {
		float detail = clamp(tl / max(base_luma, 0.01), 0.45, 1.35);
		painted = mix(painted, marking_colour.rgb * detail * pt, m);
	}
	figure_of(painted, uv, view, inv_view, albedo, rough, metal, spec, normal, tangent, binormal, irradiance, emission);
	if (m > 0.001) {
		rough = clamp(rough + marking_rough * m, 0.05, 1.0);
	}
}
