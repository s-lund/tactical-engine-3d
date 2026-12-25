shader_type spatial;
// Everything the server says about tiles, drawn on one sheet over the ground: where one can walk, whom one can strike, where heroes may be placed, what a spell reaches, what gives cover.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
uniform sampler2D tiles : filter_nearest, repeat_disable;	// red: 1 walk, 2 place; green: 1 spell; blue: 1 corners, 2 somebody to strike, 3 somebody to help; alpha: 1 cover
uniform vec2 count = vec2(15.0);
uniform vec3 walk_colour : source_color;
uniform vec3 place_colour : source_color;
uniform vec3 foe_colour : source_color;
uniform vec3 friend_colour : source_color;
uniform vec3 cover_colour : source_color;
uniform vec3 spell_colour : source_color = vec3(.6, .53, .78);
uniform vec2 pointer = vec2(-9.0);	// tile under the mouse
uniform vec2 pointer_size = vec2(1.0);
uniform vec3 pointer_colour : source_color = vec3(.9, .85, .7);
uniform vec2 focus = vec2(-9.0);	// tile the keyboard is on
uniform vec2 focus_size = vec2(1.0);
uniform bool focus_unit = false;
uniform float grid = .10;
global uniform float wind_time;

ivec4 at(vec2 t) {
	if (any(lessThan(t, vec2(0.0))) || any(greaterThanEqual(t, count))) return ivec4(0);
	return ivec4(round(texelFetch(tiles, ivec2(t), 0) * 255.0));
}
int layer(vec2 t, int k) { ivec4 v = at(t); return k == 0 ? v.r : k == 1 ? v.g : v.b == 1 ? 0 : v.b; }
float line(float d, float w, float aa) { return 1.0 - smoothstep(w - aa, w + aa, d); }
void over(inout vec4 low, vec3 c, float a) { low.rgb = mix(low.rgb, c, a / max(1e-4, a + low.a * (1.0 - a))); low.a = a + low.a * (1.0 - a); }
// distance to the border of the group of tiles with the same mark
float rim(vec2 t, vec2 f, int k, int v) {
	float r = 9.0;
	if (layer(t + vec2(-1, 0), k) != v) r = min(r, f.x);
	if (layer(t + vec2(1, 0), k) != v) r = min(r, 1.0 - f.x);
	if (layer(t + vec2(0, -1), k) != v) r = min(r, f.y);
	if (layer(t + vec2(0, 1), k) != v) r = min(r, 1.0 - f.y);
	if (layer(t + vec2(-1, -1), k) != v) r = min(r, max(f.x, f.y));
	if (layer(t + vec2(1, -1), k) != v) r = min(r, max(1.0 - f.x, f.y));
	if (layer(t + vec2(-1, 1), k) != v) r = min(r, max(f.x, 1.0 - f.y));
	if (layer(t + vec2(1, 1), k) != v) r = min(r, max(1.0 - f.x, 1.0 - f.y));
	return r;
}

void fragment() {
	vec2 p = UV * count, t = floor(p), f = fract(p);
	float aa = max(fwidth(p.x), fwidth(p.y));
	vec4 c = vec4(.012, .013, .016, 0.0);
	float edge = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y));
	over(c, vec3(.35, .31, .24), grid * line(edge, .012, aa));
	ivec4 k = at(t);
	float soft = .75 + .5 * smoothstep(.5, 0.0, edge);
	if (k.a > 0 && k.r == 0 && k.g == 0) {	// cover: a border of stone just inside the tile
		over(c, cover_colour, .06);
		over(c, cover_colour, .55 * line(abs(edge - .07), .022, aa));
	}
	if (k.r > 0) {
		vec3 own = k.r == 1 ? walk_colour : place_colour;
		float r = rim(t, f, 0, k.r);
		over(c, own, (k.r == 1 ? .085 : .10) * soft);
		over(c, own, .22 * line(edge, .018, aa));
		float dash = k.r == 1 ? 1.0 : smoothstep(.12, .2, abs(fract((p.x + p.y) * 2.0 + wind_time * .25) - .5) * 2.0 - .1);	// where heroes are placed: dashes
		over(c, own, .85 * line(r, .035, aa) * dash);
	}
	if (k.g > 0) {
		over(c, spell_colour, .16 * soft);
		over(c, spell_colour, .16 * line(edge, .018, aa));
		over(c, spell_colour, .90 * line(rim(t, f, 1, k.g), .035, aa));
	}
	if (k.b > 1) {
		vec3 own = k.b == 2 ? foe_colour : friend_colour;
		over(c, own, .26 * soft);
		over(c, own, .85 * line(rim(t, f, 2, k.b), .035, aa));
	}
	if (k.b == 1) {
		vec2 e = min(f, 1.0 - f);
		over(c, foe_colour, .80 * line(abs(min(e.x, e.y) - .10), .020, aa) * step(max(e.x, e.y), .29) * step(.08, min(e.x, e.y)));	// corners
	}
	vec2 q = p - pointer;
	if (all(greaterThanEqual(q, vec2(0.0))) && all(lessThan(q, pointer_size))) {
		vec2 e = min(q, pointer_size - q);
		over(c, pointer_colour, .10);
		over(c, pointer_colour, .95 * line(min(e.x, e.y), .05, aa) * step(max(e.x, e.y), .32));	// corners
	}
	q = p - focus;
	if (all(greaterThanEqual(q, vec2(0.0))) && all(lessThan(q, focus_size))) {
		vec2 e = min(q, focus_size - q);
		float d = min(e.x, e.y), corner = step(max(e.x, e.y), .38);
		over(c, vec3(.94, .89, .79), .16);
		over(c, vec3(.02, .017, .014), .80 * line(d - .07, .085, aa) * step(max(e.x, e.y), .42));
		over(c, vec3(.96, .92, .81), .98 * line(abs(d - .07), .05, aa) * corner);
		if (focus_unit) {	// a square on its corner below somebody
			vec2 m = abs(q - focus_size * .5) / focus_size;
			over(c, vec3(.96, .92, .81), .85 * line(abs(m.x + m.y - .44) * min(focus_size.x, focus_size.y), .022, aa));
		}
	}
	ALBEDO = c.rgb;
	ALPHA = c.a;
}
