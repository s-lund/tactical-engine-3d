shader_type spatial;
// Sparks, drops, dust, flames and mist: small patches that always face the eye.  Alpha of the colour: how bright.
// Custom x: 0 adds light, 1 covers what is behind.  y: age from 0 to 1.  z: a number of its own.  w: 0 a round dot, 1 a ragged puff that dissolves.
render_mode unshaded, blend_premul_alpha, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
varying vec4 how;
#include "noise.gdshaderinc"
void vertex() {
	how = INSTANCE_CUSTOM;
	COLOR.rgb = pow(max(COLOR.rgb, vec3(0.0)), vec3(2.2));
	float size = length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX;
	VERTEX = MODEL_MATRIX[3].xyz + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y + INV_VIEW_MATRIX[2].xyz * 0.55 * how.w) * size;	// puffs a little nearer to the eye, so that the ground does not cut them
}
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p), a = smoothstep(1.0, 0.25, r) * COLOR.a;
	vec3 c = COLOR.rgb;
	if (how.w > 0.5) {
		vec2 q = p * 1.7 + vec2(how.z * 37.0, how.z * 11.0 + how.y * 1.6);
		float n = noise(q) * 0.5 + noise(q * 2.3 + 5.0) * 0.3 + noise(q * 5.1 + 9.0) * 0.2;
		a = smoothstep(0.0, 0.32, n * (1.15 - r * r) * 1.15 - how.y * 0.62 - 0.05) * COLOR.a;
		float heat = clamp(n * 1.25 - r * 0.55 - how.y * 0.75 + 0.25, 0.0, 1.0);
		c *= how.x < 0.4 ? mix(vec3(0.42, 0.10, 0.04), vec3(1.0, 0.95, 0.85), heat) : vec3(mix(1.0, 0.55, r));
	}
	ALBEDO = c * a;
	ALPHA = a * how.x;
}
