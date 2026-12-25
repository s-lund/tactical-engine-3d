shader_type spatial;
// Every surface of a 3D figure.  It marks its place (stencil), so that outline.gdshader can draw one dark line around the whole figure, as the drawings have it; it can flash when struck,
// and it has a quarter of the light of its own that the drawings have.
render_mode cull_disabled;
stencil_mode write, compare_always, 1;

#include "surround.gdshaderinc"
global uniform vec3 own_light;
uniform sampler2D albedo_map : source_color, filter_linear_mipmap_anisotropic, hint_default_white;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_map : filter_linear_mipmap_anisotropic, hint_default_white;
uniform vec4 colour : source_color = vec4(1.0);
uniform float roughness = 1.0;
uniform float metallic = 0.0;
uniform float bump = 1.0;
instance uniform float flash = 0.0;
instance uniform vec3 rim = vec3(0.0);

void fragment() {
	vec3 a = texture(albedo_map, UV).rgb * colour.rgb * COLOR.rgb;      // the shade in folds is stored in the colours of the points
	vec3 orm = texture(orm_map, UV).rgb;
	ALBEDO = a;
	ROUGHNESS = clamp(orm.g * roughness, 0.05, 1.0);
	METALLIC = orm.b * metallic;
	SPECULAR = 0.35 * mix(1.0, 0.45, smoothstep(0.45, 0.8, orm.g * roughness) * (1.0 - METALLIC));      // hair and cloth would turn grey
	if (bump > 0.0) NORMAL = bumped(normal_map, UV, bump, NORMAL, TANGENT, BINORMAL);
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 1.0);
	float edge = pow(1.0 - abs(dot(normalize(NORMAL), VIEW)), 2.0);
	EMISSION = a * own_light * 0.28 + vec3(1.6) * flash + rim * (0.16 + edge);
	ALBEDO *= 1.0 - flash;
}
