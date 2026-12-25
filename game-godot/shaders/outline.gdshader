shader_type spatial;
// The dark line around a 3D figure: the figure once more, a little larger, only where no figure is.
render_mode unshaded, shadows_disabled, cull_disabled, depth_draw_never, ambient_light_disabled, fog_disabled;
stencil_mode read, compare_not_equal, 1;

uniform float width = 1.5;      // in pixels of a picture 1080 high

void vertex() {
	vec4 clip = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	vec2 n = normalize((MODELVIEW_NORMAL_MATRIX * NORMAL).xy + vec2(1e-5));
	clip.xy += n / VIEWPORT_SIZE * 2.0 * width * max(1.0, VIEWPORT_SIZE.y / 1080.0) * clip.w;
	POSITION = clip;
}

void fragment() {
	ALBEDO = vec3(0.012, 0.010, 0.008);
	ALPHA = 0.9;
}
