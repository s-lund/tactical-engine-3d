shader_type spatial;
// Where hair grows out of the skin: a thin film of its colour, a little in front of the skin it lies on.
render_mode cull_back, depth_draw_never, blend_mix, shadows_disabled;

#include "figure.gdshaderinc"

void vertex() {
	POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	POSITION.z += 0.00004 * POSITION.w;      // towards the camera: near is 1
}

void fragment() {
	if (seen < 0.995 && scattered_away(FRAGCOORD.xy)) discard;
	vec4 t = texture(albedo_map, UV);
	figure_of(t.rgb * colour.rgb * COLOR.rgb, UV, VIEW, INV_VIEW_MATRIX, ALBEDO, ROUGHNESS, METALLIC, SPECULAR, NORMAL, TANGENT, BINORMAL, IRRADIANCE, EMISSION);
	ALPHA = t.a * COLOR.a;
}
