shader_type sky;
// Not seen, only mirrored: a bright room with a few lamps, for iron and polished leather.
uniform float room = 0.62;

void sky() {
	float lamp = smoothstep(0.9, 0.97, dot(EYEDIR, normalize(vec3(0.0, 1.0, 0.0)))) + smoothstep(0.92, 0.98, dot(EYEDIR, normalize(vec3(-0.7, 0.5, 0.4)))) + smoothstep(0.88, 0.98, dot(EYEDIR, normalize(vec3(0.0, 0.3, 1.0)))) + 0.4 * smoothstep(0.88, 0.98, dot(EYEDIR, normalize(vec3(0.9, 0.5, -0.1))));
	COLOR = vec3(room * (0.55 + 0.35 * EYEDIR.y + lamp * 3.5));
}
