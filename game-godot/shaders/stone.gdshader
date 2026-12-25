shader_type spatial;
// Masonry of measured rooms, kerbs and shafts, worked out from the place in the world so that neighbouring blocks fit together (MeasuredStructures.tsx, PitShaft.tsx).
#include "surround.gdshaderinc"
uniform float deep = 0.0;      // a shaft: black at this depth
uniform float moss = 1.0;
uniform bool plain = false;      // a pebble: no joints
instance uniform float cut = 0.0;      // the dark top of a wall that was opened
varying vec3 at;
varying vec3 side;

float h1(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h1(i), h1(i + vec2(1.0, 0.0)), f.x), mix(h1(i + vec2(0.0, 1.0)), h1(i + vec2(1.0, 1.0)), f.x), f.y); }

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	side = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

float height_of(vec2 p, out float mortar, out float block) {
	float row = floor(p.y * 2.2);
	vec2 cell = vec2(p.x * 0.95 + mod(row, 2.0) * 0.5, p.y * 2.2), f = fract(cell), e = min(f, 1.0 - f) * vec2(1.05, 0.45);
	block = h1(floor(cell));
	mortar = plain ? 0.0 : 1.0 - smoothstep(0.012, 0.045, min(e.x, e.y) + (vn(p * 9.0) - 0.5) * 0.02);
	return (1.0 - mortar) * (0.6 + 0.4 * vn(p * 7.0) + 0.25 * vn(p * 21.0));
}

void fragment() {
	vec3 n = abs(side);
	bool top = n.y > 0.65;
	vec2 p = top ? at.xz * 0.8 : n.x > n.z ? vec2(at.z, at.y + 40.0) : vec2(at.x, at.y + 40.0);
	float mortar, block, m2, b2;
	float here = height_of(p, mortar, block);
	vec2 slope = vec2(height_of(p + vec2(0.02, 0.0), m2, b2) - here, height_of(p + vec2(0.0, 0.02), m2, b2) - here);
	float grain = vn(p * 5.5) * 0.6 + vn(p * 17.0) * 0.4;
	vec3 c = mix(vec3(0.150, 0.142, 0.125), vec3(0.330, 0.310, 0.270), block * 0.55 + grain * 0.45);
	if (top) c *= vec3(1.10, 1.06, 0.98);
	float low = (1.0 - smoothstep(0.0, 0.95, abs(at.y))) * moss;
	c = mix(c, vec3(0.085, 0.098, 0.058), low * (0.3 + 0.5 * smoothstep(0.45, 0.8, vn(at.xz * 0.9 + 3.1))) * (top ? 0.45 : 1.0));
	c = mix(c, vec3(0.035, 0.032, 0.028), mortar * 0.85);
	if (top) c *= mix(1.0, 0.16, cut);
	if (deep > 0.0) c *= pow(clamp(1.0 + at.y / (deep * 0.85), 0.0, 1.0), 2.2);
	float dim = sight(at.xz);
	ALBEDO = veil(c, dim);
	ROUGHNESS = 0.88;
	SPECULAR = 0.25 * dim;
	vec3 along = top ? vec3(1.0, 0.0, 0.0) : n.x > n.z ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0), over = top ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0);
	vec3 bent = normalize(side - (along * slope.x + over * slope.y) * 0.55);
	NORMAL = normalize((VIEW_MATRIX * vec4(bent, 0.0)).xyz);
	IRRADIANCE = surround(NORMAL, INV_VIEW_MATRIX, 0.4);
	RADIANCE = vec4(vec3(room_light * 0.2 * dim), 1.0);
}
