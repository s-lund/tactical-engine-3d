shader_type spatial;
// Invisible variant of figure_skin.gdshader: dithered alpha discard, back-face culled, no outline stencil.
render_mode cull_back;

#include "figure_skin.gdshaderinc"

void fragment() {
	if (scattered_away(FRAGCOORD.xy)) discard;
	figure_skin(UV, COLOR.rgb, VIEW, INV_VIEW_MATRIX, ALBEDO, ROUGHNESS, METALLIC, SPECULAR, NORMAL, TANGENT, BINORMAL, IRRADIANCE, EMISSION);
}
