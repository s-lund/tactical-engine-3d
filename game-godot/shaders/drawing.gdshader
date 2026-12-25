shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;
#include "drawing.gdshaderinc"

void fragment() {
	ALPHA = paint(ALBEDO, EMISSION, NORMAL, LIGHT_VERTEX, UV, VIEW_MATRIX);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.3;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(sheet, 0));
	ROUGHNESS = 0.92;
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.0);
	RADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
}
