shader_type spatial;
// Everything the server says about tiles, drawn on one flat sheet over the ground: where one can walk, whom one can strike, where heroes may be placed, what is out of sight.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
uniform sampler2D tiles : filter_nearest, repeat_disable;	// red: kind of mark, 0 = none
uniform sampler2D sight : filter_linear, repeat_disable;	// red: 1 = seen now, .5 = seen once, 0 = never
uniform vec2 count = vec2(15.0);
uniform vec3 colours[5] : source_color;
uniform float fills[5];
uniform vec2 pointer = vec2(-9.0);	// tile under the mouse
uniform vec2 pointer_size = vec2(1.0);
uniform vec3 pointer_colour : source_color = vec3(.9, .85, .7);
uniform float grid = .10;

int kind(vec2 t) {
	if (any(lessThan(t, vec2(0.0))) || any(greaterThanEqual(t, count))) return 0;
	return int(round(texelFetch(tiles, ivec2(t), 0).r * 255.0));
}
float line(float d, float w, float aa) { return 1.0 - smoothstep(w - aa, w + aa, d); }
void over(inout vec4 low, vec3 c, float a) { low.rgb = mix(low.rgb, c, a / max(1e-4, a + low.a * (1.0 - a))); low.a = a + low.a * (1.0 - a); }

void fragment() {
	vec2 p = UV * count, t = floor(p), f = fract(p);
	float aa = max(fwidth(p.x), fwidth(p.y));
	vec4 c = vec4(.012, .013, .016, 0.0);
	c.a = .62 * (1.0 - smoothstep(0.0, 1.0, texture(sight, UV).r));
	float edge = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y));
	over(c, vec3(.35, .31, .24), grid * line(edge, .012, aa));
	int k = kind(t);
	if (k > 0) {
		vec3 own = colours[k];
		over(c, own, fills[k] * (.75 + .5 * smoothstep(.5, 0.0, edge)));
		over(c, own, .22 * line(edge, .018, aa));
		float rim = 9.0;
		if (kind(t + vec2(-1, 0)) != k) rim = min(rim, f.x);
		if (kind(t + vec2(1, 0)) != k) rim = min(rim, 1.0 - f.x);
		if (kind(t + vec2(0, -1)) != k) rim = min(rim, f.y);
		if (kind(t + vec2(0, 1)) != k) rim = min(rim, 1.0 - f.y);
		if (kind(t + vec2(-1, -1)) != k) rim = min(rim, max(f.x, f.y));
		if (kind(t + vec2(1, -1)) != k) rim = min(rim, max(1.0 - f.x, f.y));
		if (kind(t + vec2(-1, 1)) != k) rim = min(rim, max(f.x, 1.0 - f.y));
		if (kind(t + vec2(1, 1)) != k) rim = min(rim, max(1.0 - f.x, 1.0 - f.y));
		over(c, own, .85 * line(rim, .035, aa));
	}
	vec2 q = p - pointer;
	if (all(greaterThanEqual(q, vec2(0.0))) && all(lessThan(q, pointer_size))) {
		vec2 e = min(q, pointer_size - q);
		over(c, pointer_colour, .10);
		over(c, pointer_colour, .95 * line(min(e.x, e.y), .05, aa) * step(max(e.x, e.y), .32));	// corners
	}
	ALBEDO = c.rgb;
	ALPHA = c.a;
}
