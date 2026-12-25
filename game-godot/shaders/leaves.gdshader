shader_type spatial;
render_mode cull_back;
#include "scenery.gdshaderinc"

void fragment() {
	vec4 a = stuff(UV, COLOR);
	ALBEDO = a.rgb;
	ALPHA = clamp((a.a - 0.5) / max(fwidth(a.a), 0.001) + 0.5, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.0);
	RADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
	EMISSION = ALBEDO * own_light;
}
