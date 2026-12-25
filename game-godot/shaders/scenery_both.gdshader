shader_type spatial;
// Leaves and thorns of spells: the same, seen from both sides.
render_mode cull_disabled;
#include "scenery.gdshaderinc"

void fragment() {
	ALBEDO = stuff(UV, COLOR).rgb;
	vec3 orm = texture(orm_map, UV).rgb;
	ROUGHNESS = clamp(orm.g * roughness, 0.05, 1.0);
	METALLIC = orm.b * metallic;
	SPECULAR = 0.2;
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.0);
	RADIANCE = vec4(vec3(0.0), 1.0 - step(0.1, metallic));
	EMISSION = ALBEDO * (own_light + glow);
}
