shader_type spatial;
// Never seen.  Faces the sun, carries the view the sun has of the creature, and throws its shadow.
render_mode cull_disabled, unshaded;
uniform sampler2D sheet : source_color, filter_linear_mipmap, repeat_disable;
instance uniform float cell = 0.0;

void vertex() { UV.x = (UV.x + cell) / 8.0; }

void fragment() {
	ALPHA = texture(sheet, UV).a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
