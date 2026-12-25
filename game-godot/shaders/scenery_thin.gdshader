shader_type spatial;
// The same while it turns thin in front of somebody: only a part of its pixels is drawn, evenly scattered.  Nothing has to be sorted or blended, so leaves do not add up and the outlines of figures stay whole.
render_mode cull_back;
#include "scenery.gdshaderinc"

void fragment() {
	vec4 a = stuff(UV, COLOR);
	if (leaves && a.a < 0.5) discard;
	if (fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715)))) > seen) discard;
	ALBEDO = a.rgb;
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.0);
	RADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
	EMISSION = ALBEDO * own_light;
}
