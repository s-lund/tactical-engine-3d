// The light that comes from everywhere: the sky in one colour, the ground in another, as in the browser version, and for the figures and a little for the ground that of a bright room, measured in the demo.
global uniform vec3 sky_light;
global uniform vec3 ground_light;
global uniform float room_light;

vec4 surround(vec3 normal, mat4 inv_view, float part) {
	vec3 n = normalize((inv_view * vec4(normal, 0.0)).xyz), q = n * n;
	float room = q.x * (n.x > 0.0 ? 0.805 : 0.628) + q.y * (n.y > 0.0 ? 1.561 : 0.696) + q.z * (n.z > 0.0 ? 1.479 : 0.555);
	return vec4(mix(ground_light, sky_light, n.y * 0.5 + 0.5) + room * room_light * part, 1.0);
}

vec3 bumped(sampler2D map, vec2 uv, float strength, vec3 normal, vec3 tangent, vec3 binormal) {
	vec2 b = (texture(map, uv).xy * 2.0 - 1.0) * vec2(strength, -strength);
	return normalize(tangent * b.x + binormal * -b.y + normal * sqrt(max(0.0, 1.0 - dot(b, b))));
}
