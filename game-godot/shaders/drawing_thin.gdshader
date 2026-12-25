shader_type spatial;
// The same drawing while it turns thin in front of somebody.
render_mode cull_disabled, depth_draw_never;
#include "drawing.gdshaderinc"

void fragment() {
	ALPHA = paint(ALBEDO, EMISSION, NORMAL, LIGHT_VERTEX, UV, VIEW_MATRIX) * seen;
	ROUGHNESS = 0.92;
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.0);
	RADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
}
