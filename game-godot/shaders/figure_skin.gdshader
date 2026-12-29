shader_type spatial;
// Hero skin surface (Head and Body) with optional desaturation for non-human species hues and marking/scar masks.
render_mode cull_disabled;
stencil_mode write, compare_always, 1;

#include "figure_skin.gdshaderinc"

void fragment() {
	figure_skin(UV, COLOR.rgb, VIEW, INV_VIEW_MATRIX, ALBEDO, ROUGHNESS, METALLIC, SPECULAR, NORMAL, TANGENT, BINORMAL, IRRADIANCE, EMISSION);
}
