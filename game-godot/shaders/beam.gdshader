shader_type spatial;
// A column of light on a tile.  It stands upright and turns only around its own axis.
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
instance uniform vec3 colour : source_color = vec3(1.0);
instance uniform float strength = 1.0;
global uniform float view_yaw;
global uniform float wind_time;
void vertex() {
	vec3 side = vec3(cos(view_yaw), 0.0, -sin(view_yaw));
	MODELVIEW_MATRIX = VIEW_MATRIX;
	VERTEX = MODEL_MATRIX[3].xyz + side * VERTEX.x * length(MODEL_MATRIX[0].xyz) + vec3(0.0, VERTEX.y * length(MODEL_MATRIX[1].xyz), 0.0);
}
void fragment() {
	float x = (UV.x - 0.5) * 2.0 / mix(0.45, 1.0, UV.y), a = exp(-x * x * 5.0) * (1.0 - smoothstep(0.8, 1.0, abs(x)));
	a *= smoothstep(0.0, 0.35, UV.y) * (0.75 + 0.25 * sin(UV.y * 16.0 + wind_time * 14.0 + x * 3.0));
	ALBEDO = mix(colour, vec3(1.0), exp(-x * x * 22.0) * 0.5) * a * strength * 1.6;
}
