shader_type spatial;
// The same for somebody who is invisible: only a part of the pixels, evenly scattered, and no dark line around.
render_mode cull_back;
#include "figure.gdshaderinc"

void fragment() {
	if (fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715)))) > seen) discard;
	figure(UV, COLOR.rgb, VIEW, INV_VIEW_MATRIX, ALBEDO, ROUGHNESS, METALLIC, SPECULAR, NORMAL, TANGENT, BINORMAL, IRRADIANCE, EMISSION);
}
