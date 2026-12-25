shader_type spatial;
// Rings that run outwards on the ground: spells that strike, steps in water.  Alpha of the colour: how bright; custom x: inner border, y: how much the middle glows, z: 1 = square with the tile.
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
varying vec3 how;
void vertex() {
	how = INSTANCE_CUSTOM.xyz;
	COLOR.rgb = pow(max(COLOR.rgb, vec3(0.0)), vec3(2.2));
}
void fragment() {
	vec2 p = abs(UV - 0.5) * 2.0;
	float r = mix(length(p), max(p.x, p.y), how.z), aa = fwidth(r) + 0.02;
	float a = smoothstep(how.x - aa, how.x + aa, r) * (1.0 - smoothstep(0.96 - aa, 0.96 + aa * 0.5, r)) * step(how.x, 0.99) + how.y * (1.0 - smoothstep(mix(0.0, 0.25, how.z), 1.0, r));
	ALBEDO = COLOR.rgb * a * COLOR.a;
}
