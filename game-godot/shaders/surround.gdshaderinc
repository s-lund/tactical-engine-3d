// The light that comes from everywhere: the sky in one colour, the ground in another, as in the browser version, and for the figures and a little for the ground that of a bright room, measured in the demo.
global uniform vec3 sky_light;
global uniform vec3 ground_light;
global uniform float room_light;
global uniform sampler2D sight_map : filter_linear, repeat_disable;      // one point for each tile: red: 1 = seen now, .5 = seen once, 0 = never; green: water
global uniform vec4 sight_box;      // half of the map in metres; third: 1 = there is something out of sight; fourth: height of the water

global uniform float hush;      // ground and scenery step back by this part while somebody has to decide

vec4 surround(vec3 normal, mat4 inv_view, float part) {
	vec3 n = normalize((inv_view * vec4(normal, 0.0)).xyz), q = n * n;
	float room = q.x * (n.x > 0.0 ? 0.805 : 0.628) + q.y * (n.y > 0.0 ? 1.561 : 0.696) + q.z * (n.z > 0.0 ? 1.479 : 0.555);
	return vec4(mix(ground_light, sky_light, n.y * 0.5 + 0.5) + room * room_light * part, 1.0);
}

vec3 bumped(sampler2D map, vec2 uv, float strength, vec3 normal, vec3 tangent, vec3 binormal) {
	vec2 b = (texture(map, uv).xy * 2.0 - 1.0) * vec2(strength, -strength);
	return normalize(tangent * b.x + binormal * -b.y + normal * sqrt(max(0.0, 1.0 - dot(b, b))));
}

// How bright something at this place may be.  It multiplies what the light falls on, so that no lamp ever shows a place the party cannot see.
// Beyond the border of the map it is as if seen once.
float sight(vec2 at) {
	float calm = 1.0 - 0.8 * hush;
	if (sight_box.z < 0.5) return calm;
	float s = texture(sight_map, clamp(at / (2.0 * sight_box.xy) + 0.5, 0.0, 1.0)).r;
	s = mix(s, 0.62, smoothstep(0.0, 4.5, length(max(abs(at) - sight_box.xy, 0.0))));
	return calm * (s < 0.5 ? mix(0.20, 0.44, smoothstep(0.1, 0.45, s)) : mix(0.44, 1.0, smoothstep(0.55, 0.95, s)));
}
// What is not in sight has less colour.
vec3 veil(vec3 c, float dim) { return mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))) * vec3(0.88, 0.98, 1.10), c, 0.35 + 0.65 * smoothstep(0.4, 1.0, dim)) * dim; }

// Rings of rain drops, as a slope.
vec2 drop_ring(vec2 p, float time, float speed) {
	vec2 id = floor(p), f = fract(p) - 0.5;
	vec3 q = fract(vec3(id.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	vec2 rnd = fract((q.xx + q.yz) * q.zy), d = f - (rnd - 0.5) * 0.42;
	float phase = fract(time * speed + rnd.x * 3.7 + rnd.y * 5.3), r = length(d), x = r - phase * 0.46;
	return (r > 0.001 ? d / r : vec2(0.0)) * sin(x * 34.0) * exp(-x * x * 196.0) * (1.0 - phase) * smoothstep(0.0, 0.08, phase);
}
vec2 ripples(vec2 at, float time) { return drop_ring(at * 0.97, time, 0.92) + drop_ring(at * 1.43 + vec2(3.17, 1.93), time, 1.24) * 0.72; }
