shader_type spatial;
// Moving caustics on the sand bank of the underwater review map.
global uniform float wind_time;
uniform sampler2DArray albedo_layers : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float grid = 0.22;
// Optional battle bank. The gallery keeps its original unbounded grid.
uniform bool bank = false;
uniform sampler2D mask : filter_linear, repeat_disable;
uniform sampler2D more : filter_linear, repeat_disable;
uniform vec2 size = vec2(75.0);
uniform vec2 half_map = vec2(10.5, 9.0);
uniform float depth_fade = 1.0;
varying vec2 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

vec2 seed(vec2 p) {
	return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.55);
}

float pools(vec2 uv, float t) {
	vec2 f = fract(uv);
	vec2 d = vec2(4.0);
	for (int x = -1; x <= 1; x++) {
		for (int y = -1; y <= 1; y++) {
			vec2 off = vec2(float(x), float(y));
			vec2 point = off + 0.5 + 0.38 * sin(t + 6.283 * seed(floor(uv) + off)) - f;
			float a = dot(point, point);
			d = vec2(min(d.x, a), min(d.y, max(d.x, a)));
		}
	}
	return 1.0 - smoothstep(0.0, 0.13, sqrt(d.y) - sqrt(d.x));
}

void fragment() {
	float t = wind_time * 0.34;
	vec2 p = at + 0.18 * cos(2.6 * at.yx + t) + 0.06 * sin(4.7 * at.xy - t);
	float ripples = pools(p * 0.68, t) * (0.25 + 0.75 * pools(p * 0.72, t + 0.8));
	vec3 grain = texture(albedo_layers, vec3(at / 2.3, 4.)).rgb;
	vec2 cell = at / 1.5;
	vec2 edge = smoothstep(vec2(0.5) - 1.3*fwidth(cell), vec2(0.5), abs(fract(cell)-0.5));
	vec3 sand = vec3(0.065, 0.23, 0.24) * (0.35 + grain.g * 1.15);
	float lines = max(edge.x, edge.y);
	if (bank) {
		vec2 uv = (at + (grain.rg - 0.4) * 0.75) / size + 0.5;
		vec4 bed = texture(mask, uv);
		vec3 silt = mix(vec3(0.078,0.135,0.155),vec3(0.47,0.46,0.32),texture(more,uv).r);
		silt = mix(silt,vec3(0.064,0.18,0.137),bed.b);
		sand = silt * (0.32 + grain.g * 1.3) * (1.0 - 0.65 * bed.a);
		vec2 outside = max(abs(at)-half_map, vec2(0.0));
		lines *= 1.0-smoothstep(0.0,0.025,length(outside));
		sand *= 1.0-smoothstep(1.0,11.0,length(outside));
		ripples *= depth_fade;
	}
	ALBEDO = sand * (1.0 + 1.3 * ripples + lines * grid);
	EMISSION = ALBEDO * vec3(0.04, 0.12, 0.14);
	ROUGHNESS = 0.94;
}
