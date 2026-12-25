shader_type spatial;
// Every surface of a 3D figure.  It marks its place (stencil), so that outline.gdshader can draw one dark line around the whole figure, as the drawings have it; it can flash when struck,
// and it has a quarter of the light of its own that the drawings have.
render_mode cull_disabled;
stencil_mode write, compare_always, 1;

#include "figure.gdshaderinc"

void fragment() {
	figure(UV, COLOR.rgb, VIEW, INV_VIEW_MATRIX, ALBEDO, ROUGHNESS, METALLIC, SPECULAR, NORMAL, TANGENT, BINORMAL, IRRADIANCE, EMISSION);
}
