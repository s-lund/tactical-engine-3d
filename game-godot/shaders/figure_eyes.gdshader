shader_type spatial;
// The eyes of a hero.  The iris of the painted eyes gets another colour; light, dark threads and the ring around it stay.  The numbers are those of iris() in workshop-3d/character-creator/figure.js.
render_mode cull_disabled;
stencil_mode write, compare_always, 1;

#include "figure.gdshaderinc"
uniform vec4 iris : source_color = vec4(0.42, 0.26, 0.14, 1.0);
uniform vec2 made = vec2(35.0);      // how light the two irises are painted, 0 to 255
uniform int eye_mode = 0;      // 0 = standard iris, 1 = solid glowless monochrome/metallic eyeball (Tiefling)
const float REACH = 0.1165;

vec3 to_picture(vec3 c) { return mix(12.92 * c, 1.055 * pow(max(c, vec3(1e-6)), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)) * 255.0; }
vec3 to_light(vec3 c) { c /= 255.0; return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }

vec3 painted_eye(vec2 uv) {
	vec3 tex_lin = texture(albedo_map, uv).rgb;
	float first = length(uv - vec2(0.7065, 0.2975)), second = length(uv - vec2(0.2915, 0.7085)), q = min(first, second) / REACH;
	if (eye_mode == 1) {
		float base_luma = dot(tex_lin, vec3(0.2126, 0.7152, 0.0722));
		float dome = 0.72 + 0.28 * (1.0 - smoothstep(0.0, 1.45, q));
		float lid = clamp(0.42 + 0.72 * smoothstep(0.02, 0.32, base_luma), 0.42, 1.05);
		float globe = 1.0 - smoothstep(2.15, 2.55, q);
		vec3 solid_col = iris.rgb * 0.44 * dome * lid * mix(vec3(0.88), colour.rgb, 0.30);
		return mix(tex_lin * colour.rgb, solid_col, globe);
	}
	vec3 a = to_picture(tex_lin);
	float light = min(1.7, max(a.r, max(a.g, a.b)) / (first < second ? made.x : made.y)), k = smoothstep(0.30, 0.42, q) * (1.0 - smoothstep(0.90, 1.02, q));
	vec3 to = min(vec3(255.0), 0.52 * to_picture(iris.rgb) * (0.3 + 0.7 * light) * (1.08 - 0.45 * smoothstep(0.72, 0.95, q)));
	return to_light(mix(a, to, k)) * colour.rgb;
}

void fragment() {
	if (seen < 0.995 && scattered_away(FRAGCOORD.xy)) discard;
	figure_of(painted_eye(UV), UV, VIEW, INV_VIEW_MATRIX, ALBEDO, ROUGHNESS, METALLIC, SPECULAR, NORMAL, TANGENT, BINORMAL, IRRADIANCE, EMISSION);
	if (eye_mode == 1) {
		METALLIC = max(METALLIC, 0.20);
		ROUGHNESS = min(ROUGHNESS, 0.16);
	}
}
