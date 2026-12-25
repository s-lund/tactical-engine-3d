shader_type spatial;
// Tufts of dead grass that stand up between the feet.
render_mode cull_disabled, specular_disabled, alpha_to_coverage;
#include "surround.gdshaderinc"
uniform sampler2D blades : source_color, filter_linear_mipmap;

void fragment() {
	vec4 c = texture(blades, UV);
	ALBEDO = c.rgb * COLOR.rgb * sight((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xz);
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.3;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(blades, 0));
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.0);
	RADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
}
