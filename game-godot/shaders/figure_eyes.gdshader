shader_type spatial;
// The eyes of a hero.  The iris of the painted eyes gets another colour; light, dark threads and the ring around it stay.  The numbers are those of iris() in workshop-3d/character-creator/figure.js.
render_mode cull_disabled;
stencil_mode write, compare_always, 1;

#include "figure.gdshaderinc"
uniform vec4 iris : source_color = vec4(0.42, 0.26, 0.14, 1.0);
uniform vec2 made = vec2(35.0);      // how light the two irises are painted, 0 to 255
const float REACH = 0.1165;

vec3 to_picture(vec3 c) { return mix(12.92 * c, 1.055 * pow(max(c, vec3(1e-6)), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)) * 255.0; }
vec3 to_light(vec3 c) { c /= 255.0; return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }

vec3 painted_eye(vec2 uv) {
	vec3 a = to_picture(texture(albedo_map, uv).rgb);
	float first = length(uv - vec2(0.7065, 0.2975)), second = length(uv - vec2(0.2915, 0.7085)), q = min(first, second) / REACH;
	float light = min(1.7, max(a.r, max(a.g, a.b)) / (first < second ? made.x : made.y)), k = smoothstep(0.30, 0.42, q) * (1.0 - smoothstep(0.90, 1.02, q));
	vec3 to = min(vec3(255.0), 0.52 * to_picture(iris.rgb) * (0.3 + 0.7 * light) * (1.08 - 0.45 * smoothstep(0.72, 0.95, q)));
	return to_light(mix(a, to, k)) * colour.rgb;
}

void fragment() {
	if (seen < 0.995 && scattered_away(FRAGCOORD.xy)) discard;
	figure_of(painted_eye(UV), UV, VIEW, INV_VIEW_MATRIX, ALBEDO, ROUGHNESS, METALLIC, SPECULAR, NORMAL, TANGENT, BINORMAL, IRRADIANCE, EMISSION);
}
