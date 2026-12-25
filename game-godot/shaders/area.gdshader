shader_type spatial;
// The ground below a lasting spell: one sheet over exactly the tiles the server lists, with a thin border where they end.
render_mode blend_mix, depth_draw_never, shadows_disabled, cull_disabled;
#include "surround.gdshaderinc"
#include "noise.gdshaderinc"
global uniform float wind_time;
uniform sampler2D where : filter_linear, repeat_disable;	// one point for each tile and one more all around: red: belongs to it, green: burns
uniform vec2 first;	// tile of the first point
uniform vec2 half_map;	// in tiles
uniform vec3 colour : source_color = vec3(1.0);
uniform int kind = 0;	// 0 a glow, 1 rings, 2 webs, 3 grease, 4 frost, 5 a drawn circle, 6 dug earth, 7 wind, 8 green, 9 burnt
uniform vec2 middle;	// metres
uniform float radius = 1.0;
uniform vec2 way = vec2(1.0, 0.0);
uniform float border = 0.45;
varying vec2 at;

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz; }

bool has(vec2 tile) { return texelFetch(where, ivec2(tile - first), 0).r > 0.5; }
float web(vec2 f, float turn) {
	float r = length(f), a = atan(f.y, f.x) + turn, part = PI / 4.0, k = abs(mod(a, part) - part * 0.5) / (part * 0.5), aa = fwidth(r) + 0.002;
	float spokes = 1.0 - smoothstep(0.0, aa * 1.6 + 0.006, (1.0 - k) * part * 0.5 * r);
	float sag = r * (1.0 + 0.10 * (1.0 - k) * (1.0 - k)), rings = abs(fract(sag * 6.5 + 0.35) - 0.5) / 6.5;
	return max(spokes, (1.0 - smoothstep(0.0, aa + 0.005, rings)) * 0.8) * (1.0 - smoothstep(0.66, 0.80, r));
}

void fragment() {
	vec2 p = at / 1.5 + half_map, t = floor(p), f = fract(p);
	vec4 here = texture(where, (p - first) / vec2(textureSize(where, 0)));
	float inside = smoothstep(0.30, 0.78, here.r), time = wind_time;
	vec3 c = colour, light = vec3(0.0);
	float a = 0.0, rough = 0.9, spec = 0.1;
	vec2 d = at - middle;
	float r = length(d), turn = atan(d.y, d.x), aa = fwidth(r) + 0.004;
	if (kind == 0) { a = inside * (0.06 + 0.10 * fbm(at * 0.9 + time * 0.12)); light = c * 0.30; c *= 0.5; }
	else if (kind == 1) {
		float w = fract(r * 0.62 - time * 0.16);
		a = inside * (0.03 + 0.30 * exp(-pow((w - 0.5) * 9.0, 2.0)) * (0.6 + 0.4 * sin(turn * 9.0 + time * 0.7)) + 0.14 * fbm(at * 1.1 + vec2(sin(time * 0.2), cos(time * 0.2))));
		light = c * 0.42;
		c *= 0.5;
	}
	else if (kind == 2) {
		float n = web(f - 0.5 + (hash(t) - 0.5) * 0.16, hash(t + 3.0) * 2.0), m = web((fract(p + 0.5) - 0.5) * 0.92, hash(floor(p + 0.5) + 9.0) * 3.0) * 0.7 * smoothstep(0.75, 0.95, here.r);
		a = max(n, m) * 0.75 * inside + inside * 0.05;
		c = mix(c, vec3(1.0, 0.32, 0.06), here.g);
		light = c * here.g * (2.2 + sin(time * 9.0 + hash(t) * 6.0));
		a = mix(a, max(a, fbm(at * 3.0 - vec2(0.0, time)) * 0.5), here.g);
	}
	else if (kind == 3) {
		float n = fbm(at * 1.6), e = smoothstep(0.42, 0.52, here.r * 0.75 + n * 0.45 - 0.12);
		a = e * 0.86;
		c = mix(vec3(0.012, 0.009, 0.006), vec3(0.045, 0.027, 0.013), smoothstep(0.35, 0.7, n));
		float s = smoothstep(0.60, 0.66, fbm(at * vec2(2.6, 3.4) + 4.0)) * smoothstep(0.80, 0.66, fbm(at * vec2(2.6, 3.4) + 4.0));
		light = vec3(0.20, 0.15, 0.09) * s * 0.7;
		rough = 0.12;
		spec = 0.6;
	}
	else if (kind == 4) {
		float n = fbm(at * 1.9), e = smoothstep(0.40, 0.62, here.r * 0.72 + n * 0.5 - 0.12);
		a = e * (0.34 + 0.34 * smoothstep(0.45, 0.7, fbm(at * 5.0)));
		float s = smoothstep(0.62, 0.80, noise(vec2(dot(at, vec2(0.8, 0.6)) * 0.9 - time * 2.6, dot(at, vec2(-0.6, 0.8)) * 5.0)));
		a = max(a, s * 0.4 * inside);
		light = c * 0.05;
	}
	else if (kind == 5) {
		float s = 0.0, g = turn + time * 0.12, h = turn - time * 0.2;
		s = max(s, 1.0 - smoothstep(0.02, 0.02 + aa, abs(r - radius * 0.93)));
		s = max(s, 1.0 - smoothstep(0.014, 0.014 + aa, abs(r - radius * 0.80)));
		s = max(s, (1.0 - smoothstep(0.011, 0.011 + aa, abs(r - radius * 0.44))) * 0.8);
		float step_ = TAU / 24.0, k = mod(g, step_) - step_ * 0.5, sign_ = hash(vec2(floor(g / step_), 3.0));
		s = max(s, step(abs(r - radius * 0.865), radius * (0.022 + 0.022 * sign_)) * step(abs(k) * r, 0.02 + 0.03 * sign_));
		for (int i = 0; i < 2; i++) {	// two triangles inside the ring
			float b = h + float(i) * PI, q = mod(b, TAU / 3.0) - PI / 3.0;
			s = max(s, (1.0 - smoothstep(0.012, 0.012 + aa, abs(r * cos(q) - radius * 0.40))) * step(r, radius * 0.80));
		}
		a = s * 0.85 + inside * 0.07;
		light = c * (0.25 + 0.75 * s);
	}
	else if (kind == 6) { float n = fbm(at * 2.4); a = inside * smoothstep(0.30, 0.55, n) * 0.62; }
	else if (kind == 7) {
		vec2 q = vec2(dot(at, way), dot(at, vec2(-way.y, way.x)));
		float s = smoothstep(0.60, 0.82, noise(vec2(q.x * 0.55 - time * 4.2, q.y * 6.0))) + 0.6 * smoothstep(0.66, 0.85, noise(vec2(q.x * 0.9 - time * 6.0 + 9.0, q.y * 11.0)));
		a = inside * (0.05 + 0.34 * s);
		light = c * 0.6;
	}
	else if (kind == 8) { float n = fbm(at * 2.0); a = inside * (0.30 + 0.35 * smoothstep(0.35, 0.6, n)); c = mix(c * 0.45, c, fbm(at * 6.0)); }
	else { float n = fbm(at * 2.2); a = smoothstep(0.38, 0.60, here.r * 0.75 + n * 0.45 - 0.14) * 0.72; c = vec3(0.012); light = vec3(1.0, 0.22, 0.03) * smoothstep(0.62, 0.78, fbm(at * 4.0 + time * 0.15)) * 1.6; }
	if (border > 0.0) {	// where it ends
		float e = 9.0;
		if (!has(t + vec2(-1.0, 0.0))) e = min(e, f.x);
		if (!has(t + vec2(1.0, 0.0))) e = min(e, 1.0 - f.x);
		if (!has(t + vec2(0.0, -1.0))) e = min(e, f.y);
		if (!has(t + vec2(0.0, 1.0))) e = min(e, 1.0 - f.y);
		float l = (1.0 - smoothstep(0.015, 0.015 + fwidth(p.x) + fwidth(p.y), e)) * border;
		c = mix(c, colour, l / max(l + a, 0.001));
		light = mix(light, colour * 0.35, l / max(l + a, 0.001));
		a = max(a, l);
	}
	float dim = sight(at);
	ALBEDO = c;
	ROUGHNESS = rough;
	SPECULAR = spec;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.5);
	RADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
	EMISSION = light;
	ALPHA = clamp(a, 0.0, 1.0) * mix(0.35, 1.0, dim);
}
