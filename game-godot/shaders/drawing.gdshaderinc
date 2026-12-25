// A drawing of the game that stands on the map as an upright plane.  Ported from workshop-3d/battle-map/drawing.js.
#include "surround.gdshaderinc"
global uniform vec3 own_light;
global uniform vec3 sun_dir;
global uniform float view_yaw;
global uniform float wind_time;
uniform sampler2D sheet : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float nearer = 0.8;      // looks for shadow this much nearer to the sun, or the plane that throws its shadow would darken half of it
uniform float wide = 0.6;
uniform float sway = 0.0;
uniform bool scenery = false;
instance uniform float cell = 0.0;
instance uniform float flash = 0.0;
instance uniform float seen = 1.0;
instance uniform float phase = 0.0;
instance uniform float shade = 1.0;
instance uniform vec3 rim = vec3(0.0);
varying float across;
varying flat float dim;

void vertex() {
	dim = scenery ? sight(NODE_POSITION_WORLD.xz) : 1.0;
	float k = (1.0 - UV.y) * (1.0 - UV.y);
	across = VERTEX.x * length(MODEL_MATRIX[0].xyz) / wide;
	VERTEX.x += sway / max(length(MODEL_MATRIX[0].xyz), 0.01) * k * (sin(wind_time * 1.3 + phase) + 0.4 * sin(wind_time * 3.1 + phase * 0.4));
	UV.x = (UV.x + cell) / 8.0;
}

float bright(vec2 at, float level) { return dot(textureLod(sheet, at, level).rgb, vec3(0.3, 0.6, 0.1)); }

float paint(inout vec3 albedo, inout vec3 emission, inout vec3 normal, inout vec3 light_at, vec2 uv, mat4 view) {
	vec4 c = texture(sheet, uv);
	vec2 px = 1.0 / vec2(textureSize(sheet, 0));
	albedo = pow(max(c.rgb, vec3(1e-4)), vec3(0.9)) * 1.12;
	albedo *= shade;
	if (dim < 0.99) albedo = veil(albedo, dim);
	// Light: a drawing has no shape, so it gets one that is roughly right: leaning back a little, rounded from side to side, with relief from its own light and dark
	vec2 fine = vec2(bright(uv + vec2(3.0, 0.0) * px, 1.0) - bright(uv - vec2(3.0, 0.0) * px, 1.0), bright(uv - vec2(0.0, 3.0) * px, 1.0) - bright(uv + vec2(0.0, 3.0) * px, 1.0));
	vec2 body = vec2(textureLod(sheet, uv + vec2(16.0, 0.0) * px, 4.0).a - textureLod(sheet, uv - vec2(16.0, 0.0) * px, 4.0).a, textureLod(sheet, uv - vec2(0.0, 16.0) * px, 4.0).a - textureLod(sheet, uv + vec2(0.0, 16.0) * px, 4.0).a);
	vec2 tilt = -(clamp(fine, -0.4, 0.4) * 1.5 + body * 0.9);
	vec3 f = vec3(sin(view_yaw), 0.0, cos(view_yaw)), s = vec3(cos(view_yaw), 0.0, -sin(view_yaw));
	vec3 n = normalize(vec3(0.0, 0.62 + tilt.y, 0.0) + f * 0.72 + s * (tilt.x + clamp(across, -1.0, 1.0) * 0.45));
	normal = normalize((view * vec4(n, 0.0)).xyz);
	light_at += (view * vec4(sun_dir * nearer, 0.0)).xyz;
	emission = albedo * own_light * (1.0 - flash) + (albedo * 4.0 + 0.10) * flash + rim * (1.0 - smoothstep(0.35, 0.95, textureLod(sheet, uv, 3.0).a));
	albedo *= 1.0 - flash;
	return c.a;
}
