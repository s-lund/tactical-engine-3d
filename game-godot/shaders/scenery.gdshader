shader_type spatial;
render_mode cull_back;
#include "scenery.gdshaderinc"

void fragment() {
	ALBEDO = stuff(UV, COLOR).rgb;
	vec3 orm = texture(orm_map, UV).rgb;
	ROUGHNESS = clamp(orm.g * roughness, 0.05, 1.0);
	METALLIC = orm.b * metallic;
	SPECULAR = 0.2;
	if (bump > 0.0) NORMAL = bumped(normal_map, UV, bump, NORMAL, TANGENT, BINORMAL);
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.0);
	RADIANCE = vec4(vec3(0.0), 1.0 - step(0.1, metallic));
	EMISSION = ALBEDO * (own_light + glow);
}
