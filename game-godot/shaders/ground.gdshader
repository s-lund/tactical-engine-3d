shader_type spatial;
// The ground: the six surfaces of the game (mud, wet mud, dead grass, flagstone, packed dirt, reeds and moss), blended by height.  Ported from workshop-3d/battle-map/ground.js.
render_mode cull_back;
#include "surround.gdshaderinc"
uniform sampler2DArray albedo_layers : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray normal_layers : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray rough_layers : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mask : filter_linear, repeat_disable;      // path, stone, moss, wet
uniform float size = 78.0;
uniform float tile = 1.5;
uniform float grid = 0.12;
uniform vec2 half_map = vec2(10.0);
uniform vec2 cursor = vec2(999.0);
uniform float lost = 0.93;      // how dark it gets away from the map
varying vec2 at;

// Whole numbers, because a sine of large numbers comes out a little different from one side of a cell to the other, and that shows as straight seams
float h1(vec2 p) { uvec2 q = uvec2(ivec2(p) + 32768) * uvec2(1597334673u, 3812015801u); uint n = (q.x ^ q.y) * 1597334673u; n ^= n >> 15u; return float(n * 2654435769u >> 8u) / 16777216.0; }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h1(i), h1(i + vec2(1.0, 0.0)), f.x), mix(h1(i + vec2(0.0, 1.0)), h1(i + vec2(1.0, 1.0)), f.x), f.y); }
float fbm(vec2 p) { return vn(p) * 0.55 + vn(p * 2.1 + 7.0) * 0.3 + vn(p * 4.3 + 3.0) * 0.15; }

void vertex() { at = VERTEX.xz; }

void fragment() {
	vec2 q = at / 3.0, q2 = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * at / 4.3 + 0.37;
	float n = fbm(at * 0.55), big = fbm(at * 0.16 + 9.0), pick = smoothstep(0.42, 0.58, fbm(at * 0.4 + 31.0));
	vec4 k = texture(mask, (at + (vec2(fbm(at * 0.9), fbm(at * 0.9 + 17.0)) - 0.5) * 1.3) / size + 0.5);
	float w[6];
	w[0] = k.r * (1.0 - k.a); w[1] = k.a; w[3] = k.g; w[5] = k.b;
	w[4] = max(0.0, smoothstep(0.55, 0.75, n) * 0.55 - k.g);
	w[2] = max(0.0, 1.0 - k.r - k.g - k.b * 0.8);
	vec3 col = vec3(0.0), nor = vec3(0.0);
	float sum = 0.0, rough = 0.0;
	for (int i = 0; i < 6; i++) {
		if (w[i] < 0.004) continue;
		vec3 a = vec3(q, float(i)), b = vec3(q2, float(i));
		float two = i == 3 ? 0.0 : pick;
		vec4 rh = mix(texture(rough_layers, a), texture(rough_layers, b), two);
		float g = w[i] * (0.25 + rh.g);
		g = g * g; g *= g;
		col += g * (i == 1 ? vec3(0.5, 0.52, 0.5) : vec3(1.0)) * mix(texture(albedo_layers, a).rgb, texture(albedo_layers, b).rgb, two);
		vec3 nn = mix(texture(normal_layers, a).xyz, texture(normal_layers, b).xyz, two) * 2.0 - 1.0;
		nn.xy *= i == 1 ? 0.22 : i == 3 ? 1.0 : 0.5;
		nor += g * nn;
		rough += g * (i == 1 ? 0.8 : max(rh.r, 0.8));
		sum += g;
	}
	col *= mix(0.72, 1.18, big) * mix(0.88, 1.1, n) / sum;
	nor = normalize(nor / sum);
	vec2 cell = (at + half_map) / tile, f = abs(fract(cell) - 0.5), aa = fwidth(cell);
	float line = max(smoothstep(0.5 - aa.x * 1.6, 0.5, f.x), smoothstep(0.5 - aa.y * 1.6, 0.5, f.y));
	float inside = step(abs(at.x), half_map.x + 0.02) * step(abs(at.y), half_map.y + 0.02);
	col = mix(col, col * 2.1 + 0.02, line * inside * (grid + 0.35 * (1.0 - smoothstep(1.0, 4.5, length(at - cursor)))));
	float away = length(max(abs(at) - half_map - 1.5, 0.0));
	ALBEDO = col * (1.0 - smoothstep(2.0, 15.0, away) * lost);
	ROUGHNESS = clamp(rough / sum, 0.12, 1.0);
	SPECULAR = 0.35;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(nor.x * 0.9, 1.0, -nor.y * 0.9)), 0.0)).xyz);
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.4);
	RADIANCE = vec4(vec3(room_light * 0.4), 1.0);
}
