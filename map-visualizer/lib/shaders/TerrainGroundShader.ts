import * as THREE from "three";
import CustomShaderMaterial from "three-custom-shader-material/vanilla";

import { TILE_SIZE } from "@/lib/gridCoords";
import type { LookConfig } from "@/lib/look.config";

const TERRAIN_BAKE_VERTEX = /* glsl */ `
varying vec2 vBakeUv;
void main() {
  vBakeUv = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}
`;

/**
 * One-time offscreen bake shader that evaluates the full 6-surface PBR atlas
 * blend (domain-warped 4-neighbor height blend, macro variation, wet dusk-sky
 * puddles, painted adventure room ground wrapping, and border darkening) ONCE
 * per map into two 1024x1024 textures:
 *   uBakePass = 0: rgb = sRGB-encoded linear albedo, a = roughness
 *   uBakePass = 1: rgb = packed world normal (0..1), a = puddleMask
 */
const TERRAIN_BAKE_FRAGMENT = /* glsl */ `
varying vec2 vBakeUv;

uniform sampler2D uAlbedoAtlas;
uniform sampler2D uNormalAtlas;
uniform sampler2D uRoughHeightAtlas;
uniform sampler2D uSurfaceMap;
uniform sampler2D uPaintedTileMap;

uniform vec2 uMapSize;
uniform float uMarginTiles;
uniform float uTexRepeatTiles;
uniform float uBorderWarpTiles;
uniform float uBorderBlendTiles;
uniform vec2 uMacroVar;
uniform float uPuddleRoughness;
uniform float uHasPaintedTile;
uniform float uIsInterior;
uniform vec3 uEdgeVoidColor;
uniform float uBakePass;

float tHash(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}

float tNoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(tHash(i), tHash(i + vec2(1.0, 0.0)), f.x),
    mix(tHash(i + vec2(0.0, 1.0)), tHash(i + vec2(1.0, 1.0)), f.x),
    f.y
  );
}

float tFbm(vec2 p) {
  float a = tNoise(p);
  float b = tNoise(p * 2.03 + vec2(17.1, 31.7));
  return a * 0.67 + b * 0.33;
}

vec4 sampleAtlas(sampler2D atlas, float surfId, vec2 tileUv) {
  float idx = floor(clamp(surfId, 0.0, 5.0) + 0.5);
  float col = mod(idx, 3.0);
  float row = floor(idx / 3.0);
  vec2 cellScale = vec2(1.0 / 3.0, 1.0 / 2.0);
  vec2 local = fract(tileUv);
  vec2 uv = (vec2(col, row) + mix(vec2(0.002), vec2(0.998), local)) * cellScale;
  vec2 dx = dFdx(tileUv) * cellScale;
  vec2 dy = dFdy(tileUv) * cellScale;
  return textureGrad(atlas, uv, dx, dy);
}

vec2 surfaceAtCell(vec2 cellIdx) {
  if (cellIdx.x >= 0.0 && cellIdx.y >= 0.0 && cellIdx.x < uMapSize.x && cellIdx.y < uMapSize.y) {
    vec2 uv = (cellIdx + 0.5) / uMapSize;
    vec4 s = texture2D(uSurfaceMap, uv);
    return vec2(floor(s.r * 5.0 + 0.5), s.g);
  }
  if (uIsInterior > 0.5) {
    return vec2(3.0, 0.1);
  }
  float n = tFbm(cellIdx * 0.24 + vec2(5.3, 9.1));
  float surf = n < 0.36 ? 0.0 : (n < 0.62 ? 5.0 : 2.0);
  return vec2(surf, smoothstep(0.45, 0.2, n) * 0.45);
}

void sampleSurfacePBR(
  float surfId,
  float wetBoost,
  vec2 tileUv,
  out vec3 col,
  out vec3 tNorm,
  out float rough,
  out float heightVal,
  out float wetness
) {
  col = sampleAtlas(uAlbedoAtlas, surfId, tileUv).rgb;
  tNorm = sampleAtlas(uNormalAtlas, surfId, tileUv).rgb * 2.0 - 1.0;
  vec3 rhw = sampleAtlas(uRoughHeightAtlas, surfId, tileUv).rgb;
  rough = rhw.r;
  heightVal = rhw.g;
  wetness = clamp(rhw.b + wetBoost * 0.75, 0.0, 1.0);
}

void main() {
  vec2 tileCoord = vBakeUv * (uMapSize + vec2(uMarginTiles * 2.0)) - vec2(uMarginTiles);
  vec2 outsideDist = max(max(vec2(0.0) - tileCoord, tileCoord - uMapSize), vec2(0.0));
  float borderDist = max(outsideDist.x, outsideDist.y);

  if (borderDist >= uMarginTiles + 0.25) {
    if (uBakePass < 0.5) {
      gl_FragColor = vec4(pow(clamp(uEdgeVoidColor, 0.0, 1.0), vec3(1.0 / 2.2)), 1.0);
    } else {
      gl_FragColor = vec4(0.5, 1.0, 0.5, 0.0);
    }
    return;
  }

  // Painted adventure room interior: crisp architectural edge indoors, organic domain-warped
  // feather outdoors so exterior rooms (e.g. Hollowbeck Desecrated Row) blend seamlessly into marsh margins.
  float edgeFadeIn = 0.0;
  if (uHasPaintedTile > 0.5) {
    vec2 fadeWarp = uIsInterior > 0.5
      ? vec2(0.0)
      : vec2(
          tFbm(tileCoord * 0.48 + vec2(5.1, 13.7)) - 0.5,
          tFbm(tileCoord * 0.48 + vec2(21.3, 4.9)) - 0.5
        ) * 1.45;
    vec2 fc = tileCoord + fadeWarp;
    float fadeLo = uIsInterior > 0.5 ? -0.15 : -0.75;
    float fadeHi = uIsInterior > 0.5 ? 0.45 : 1.45;
    edgeFadeIn = smoothstep(fadeLo, fadeHi, fc.x)
      * smoothstep(fadeLo, fadeHi, fc.y)
      * smoothstep(fadeLo, fadeHi, uMapSize.x - fc.x)
      * smoothstep(fadeLo, fadeHi, uMapSize.y - fc.y);
  }

  vec3 albedo = vec3(0.0);
  vec3 tNorm = vec3(0.0, 0.0, 1.0);
  float rough = 0.78;
  float wetness = 0.1;

  if (edgeFadeIn > 0.995) {
    vec3 paintedC = texture2D(uPaintedTileMap, tileCoord).rgb;
    albedo = paintedC * 0.92;
    // Derive subtle tangent micro-relief from painted floor luminance so adventure rooms catch key/torch light.
    float eps = 0.014;
    float lC = dot(paintedC, vec3(0.299, 0.587, 0.114));
    float lX = dot(texture2D(uPaintedTileMap, tileCoord + vec2(eps, 0.0)).rgb, vec3(0.299, 0.587, 0.114));
    float lY = dot(texture2D(uPaintedTileMap, tileCoord + vec2(0.0, eps)).rgb, vec3(0.299, 0.587, 0.114));
    tNorm = normalize(vec3((lC - lX) * 2.2, (lC - lY) * 2.2, 1.0));
  } else {
    vec2 tileUv = tileCoord / max(0.5, uTexRepeatTiles);

    vec2 warpOffset = vec2(
      tFbm(tileCoord * 0.62 + vec2(3.7, 11.2)) - 0.5,
      tFbm(tileCoord * 0.62 + vec2(19.4, 2.8)) - 0.5
    ) * uBorderWarpTiles * 2.0;
    vec2 warpedCoord = tileCoord + warpOffset;

    vec2 centerSpace = warpedCoord - vec2(0.5);
    vec2 baseCell = floor(centerSpace);
    vec2 fracCell = fract(centerSpace);
    float blendHalf = clamp(uBorderBlendTiles, 0.05, 0.5);
    vec2 bw = smoothstep(vec2(0.5 - blendHalf), vec2(0.5 + blendHalf), fracCell);

    vec2 s00 = surfaceAtCell(baseCell + vec2(0.0, 0.0));
    vec2 s10 = surfaceAtCell(baseCell + vec2(1.0, 0.0));
    vec2 s01 = surfaceAtCell(baseCell + vec2(0.0, 1.0));
    vec2 s11 = surfaceAtCell(baseCell + vec2(1.0, 1.0));

    float w00 = (1.0 - bw.x) * (1.0 - bw.y);
    float w10 = bw.x * (1.0 - bw.y);
    float w01 = (1.0 - bw.x) * bw.y;
    float w11 = bw.x * bw.y;

    vec3 c00; vec3 n00; float r00; float h00; float wet00;
    sampleSurfacePBR(s00.x, s00.y, tileUv, c00, n00, r00, h00, wet00);

    albedo = c00;
    tNorm = n00;
    rough = r00;
    wetness = wet00;

    bool need10 = w10 > 0.01 && s10.x != s00.x;
    bool need01 = w01 > 0.01 && s01.x != s00.x;
    bool need11 = w11 > 0.01 && s11.x != s00.x;
    if (need10 || need01 || need11) {
      vec3 c10 = c00; vec3 n10 = n00; float r10 = r00; float h10 = h00; float wet10 = wet00;
      vec3 c01 = c00; vec3 n01 = n00; float r01 = r00; float h01 = h00; float wet01 = wet00;
      vec3 c11 = c00; vec3 n11 = n00; float r11 = r00; float h11 = h00; float wet11 = wet00;
      if (need10) sampleSurfacePBR(s10.x, s10.y, tileUv, c10, n10, r10, h10, wet10);
      if (need01) sampleSurfacePBR(s01.x, s01.y, tileUv, c01, n01, r01, h01, wet01);
      if (need11) sampleSurfacePBR(s11.x, s11.y, tileUv, c11, n11, r11, h11, wet11);

      float depth = 0.65;
      float hw00 = h00 * 0.24 + w00;
      float hw10 = h10 * 0.24 + w10;
      float hw01 = h01 * 0.24 + w01;
      float hw11 = h11 * 0.24 + w11;
      float ma = max(max(hw00, hw10), max(hw01, hw11)) - depth;
      float b00 = max(hw00 - ma, 0.0) * smoothstep(0.0, 0.08, w00);
      float b10 = max(hw10 - ma, 0.0) * smoothstep(0.0, 0.08, w10);
      float b01 = max(hw01 - ma, 0.0) * smoothstep(0.0, 0.08, w01);
      float b11 = max(hw11 - ma, 0.0) * smoothstep(0.0, 0.08, w11);
      float sumB = max(b00 + b10 + b01 + b11, 0.0001);
      b00 /= sumB; b10 /= sumB; b01 /= sumB; b11 /= sumB;

      albedo = c00 * b00 + c10 * b10 + c01 * b01 + c11 * b11;
      tNorm = normalize(n00 * b00 + n10 * b10 + n01 * b01 + n11 * b11);
      rough = r00 * b00 + r10 * b10 + r01 * b01 + r11 * b11;
      wetness = wet00 * b00 + wet10 * b10 + wet01 * b01 + wet11 * b11;
    }

    if (edgeFadeIn > 0.001) {
      vec3 painted = texture2D(uPaintedTileMap, tileCoord).rgb;
      albedo = mix(albedo, painted * 0.92, edgeFadeIn);
      tNorm = normalize(mix(tNorm, vec3(0.0, 0.0, 1.0), edgeFadeIn * 0.45));
      rough = mix(rough, 0.78, edgeFadeIn * 0.6);
    }
  }

  float macroNoise = tFbm(tileCoord * 0.17 + vec2(4.2, 7.9));
  albedo *= mix(uMacroVar.x, uMacroVar.y, macroNoise);

  // Subtle wet puddles reflecting cool overcast dusk sky.
  float puddleField = tFbm(tileCoord * 0.28 + vec2(13.1, 21.7));
  float puddleMask = smoothstep(0.68, 0.88, wetness * 0.65 + (1.0 - puddleField) * 0.42)
    * (1.0 - uIsInterior * 0.85);
  vec3 skyReflect = vec3(0.11, 0.135, 0.155);
  albedo = mix(albedo, mix(albedo * 0.78, skyReflect, 0.45), puddleMask * 0.72);
  rough = mix(rough, uPuddleRoughness, puddleMask);
  tNorm = normalize(mix(tNorm, vec3(0.0, 0.0, 1.0), puddleMask * 0.9));

  albedo *= mix(1.0, 0.80, smoothstep(0.0, 1.8, borderDist));

  if (uBakePass < 0.5) {
    vec3 encAlbedo = pow(clamp(albedo * 1.18, 0.0, 1.0), vec3(1.0 / 2.2));
    gl_FragColor = vec4(encAlbedo, clamp(rough, 0.08, 0.96));
  } else {
    vec3 worldN = normalize(vec3(tNorm.x * 0.85, max(0.25, tNorm.z), tNorm.y * 0.85));
    gl_FragColor = vec4(worldN * 0.5 + 0.5, clamp(puddleMask, 0.0, 1.0));
  }
}
`;

export interface TerrainBakeUniforms {
  uAlbedoAtlas: THREE.IUniform<THREE.Texture>;
  uNormalAtlas: THREE.IUniform<THREE.Texture>;
  uRoughHeightAtlas: THREE.IUniform<THREE.Texture>;
  uSurfaceMap: THREE.IUniform<THREE.DataTexture>;
  uPaintedTileMap: THREE.IUniform<THREE.Texture>;
  uMapSize: THREE.IUniform<THREE.Vector2>;
  uMarginTiles: THREE.IUniform<number>;
  uTexRepeatTiles: THREE.IUniform<number>;
  uBorderWarpTiles: THREE.IUniform<number>;
  uBorderBlendTiles: THREE.IUniform<number>;
  uMacroVar: THREE.IUniform<THREE.Vector2>;
  uPuddleRoughness: THREE.IUniform<number>;
  uHasPaintedTile: THREE.IUniform<number>;
  uIsInterior: THREE.IUniform<number>;
  uEdgeVoidColor: THREE.IUniform<THREE.Color>;
  uBakePass: THREE.IUniform<number>;
}

export function createTerrainBakeMaterial(params: {
  albedoAtlas: THREE.Texture;
  normalAtlas: THREE.Texture;
  roughHeightAtlas: THREE.Texture;
  surfaceMap: THREE.DataTexture;
  paintedTileMap: THREE.Texture;
  width: number;
  height: number;
  look: LookConfig;
}): {
  material: THREE.ShaderMaterial;
  uniforms: TerrainBakeUniforms;
} {
  const { look } = params;
  const uniforms: TerrainBakeUniforms = {
    uAlbedoAtlas: { value: params.albedoAtlas },
    uNormalAtlas: { value: params.normalAtlas },
    uRoughHeightAtlas: { value: params.roughHeightAtlas },
    uSurfaceMap: { value: params.surfaceMap },
    uPaintedTileMap: { value: params.paintedTileMap },
    uMapSize: { value: new THREE.Vector2(params.width, params.height) },
    uMarginTiles: { value: look.ground.marginTiles },
    uTexRepeatTiles: { value: look.ground.textureRepeatTiles },
    uBorderWarpTiles: { value: look.ground.borderWarpTiles },
    uBorderBlendTiles: { value: look.ground.borderBlendTiles },
    uMacroVar: {
      value: new THREE.Vector2(look.ground.macroVariation[0], look.ground.macroVariation[1]),
    },
    uPuddleRoughness: { value: look.ground.puddleRoughness },
    uHasPaintedTile: { value: 0 },
    uIsInterior: { value: 0 },
    uEdgeVoidColor: { value: new THREE.Color(look.palette.edgeVoid) },
    uBakePass: { value: 0 },
  };

  const material = new THREE.ShaderMaterial({
    vertexShader: TERRAIN_BAKE_VERTEX,
    fragmentShader: TERRAIN_BAKE_FRAGMENT,
    uniforms: uniforms as unknown as Record<string, THREE.IUniform<unknown>>,
    depthTest: false,
    depthWrite: false,
    toneMapped: false,
  });

  return { material, uniforms };
}

const TERRAIN_VERTEX = /* glsl */ `
varying vec3 vTerrainWorldPos;

void main() {
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vTerrainWorldPos = wp.xyz;
}
`;

/**
 * Runtime PBR terrain shader: reads the one-time baked 1024x1024 PBR maps
 * (2 texture fetches instead of 12+ textureGrad & 15 procedural noise octaves
 * per pixel) and applies live directional/dynamic lighting, seamless LUT cloud
 * drift, post-lighting Fog of War, Phase 3 world-XZ isolines, and edge dissolve.
 */
const TERRAIN_FRAGMENT = /* glsl */ `
varying vec3 vTerrainWorldPos;

uniform sampler2D uBakedAlbedoRough;
uniform sampler2D uBakedNormalPuddle;
uniform sampler2D uNoiseTex;
uniform sampler2D uSurfaceMap;
uniform sampler2D uRangeTex;
uniform sampler2D uVisTex;
uniform sampler2D uWaterTex;

uniform vec2 uMapSize;
uniform float uTileSize;
uniform float uMarginTiles;
uniform float uTime;
uniform float uCloudStrength;
uniform float uCloudSpeed;
uniform float uFogEnabled;
uniform float uHasWater;
uniform float uIsInterior;
uniform float uPuddleRoughness;
uniform float uWaterRippleSpeed;
uniform float uWaterReflectivity;
uniform float uWeatherRipple;
uniform float uWeatherWetness;

uniform vec3 uEdgeVoidColor;
uniform vec3 uWaterColor;
uniform vec3 uSkyReflectColor;
uniform vec3 uMoveColor;
uniform vec3 uSelectionColor;
uniform vec3 uAbilityColor;
uniform vec3 uCoverColor;
uniform vec3 uFogTint;

uniform float uMoveOutlineW;
uniform float uMoveFillAlpha;
uniform float uMoveEdgeBand;
uniform float uGridWidth;
uniform float uGridOpacitySelecting;
uniform float uGridOpacityCursor;
uniform float uGridCursorRadius;
uniform float uHasSelection;
uniform vec2 uHoverTile;
uniform float uHoverInteractive;

uniform float uFogHiddenVal;
uniform float uFogHiddenDesat;
uniform float uFogHiddenMax;
uniform float uFogEdgeSoft;

vec2 worldToTileCoord(vec2 worldXZ) {
  return worldXZ / uTileSize + 0.5 * uMapSize;
}

vec2 paddedTileUV(vec2 tileCoord) {
  return (tileCoord + vec2(1.0)) / (uMapSize + vec2(2.0));
}

vec2 mapTileUV(vec2 tileCoord) {
  return tileCoord / uMapSize;
}

vec2 rHash2(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.xx + p3.yz) * p3.zy);
}

// Pure deterministic concentric raindrop ring normal perturbation on wet puddles & outdoor water.
vec2 rainRippleLayer(vec2 coord, float time, float scale, float speed) {
  vec2 p = coord * scale;
  vec2 id = floor(p);
  vec2 f = fract(p) - 0.5;
  vec2 rnd = rHash2(id);
  vec2 center = (rnd - 0.5) * 0.42;
  float phase = fract(time * speed + rnd.x * 3.7 + rnd.y * 5.3);
  vec2 diff = f - center;
  float dist = length(diff);
  float ringRadius = phase * 0.46;
  float band = exp(-pow((dist - ringRadius) * 14.0, 2.0));
  float wave = sin((dist - ringRadius) * 34.0) * band * (1.0 - phase) * smoothstep(0.0, 0.08, phase);
  vec2 dir = dist > 0.001 ? diff / dist : vec2(0.0);
  return dir * wave;
}

void main() {
  vec2 tileCoord = worldToTileCoord(vTerrainWorldPos.xz);
  vec2 mapUv = mapTileUV(tileCoord);
  vec2 paddedUv = paddedTileUV(tileCoord);

  // Exact square pit/shaft cutout strictly inside void_tiles.
  bool inBoard = tileCoord.x >= 0.0 && tileCoord.y >= 0.0
    && tileCoord.x < uMapSize.x && tileCoord.y < uMapSize.y;
  if (inBoard) {
    vec4 exactMeta = texture2D(uSurfaceMap, mapUv);
    if (exactMeta.b > 0.5) {
      discard;
    }
  }

  vec2 bakeUv = clamp(
    (tileCoord + vec2(uMarginTiles)) / (uMapSize + vec2(uMarginTiles * 2.0)),
    vec2(0.0),
    vec2(1.0)
  );
  vec4 bakedA = texture2D(uBakedAlbedoRough, bakeUv);
  vec4 bakedN = texture2D(uBakedNormalPuddle, bakeUv);

  vec3 albedo = pow(bakedA.rgb, vec3(2.2));
  float rough = bakedA.a;
  float puddleMask = bakedN.a;
  vec3 worldN = normalize(bakedN.rgb * 2.0 - 1.0);
  float metal = mix(0.02, 0.12, puddleMask);
  vec3 emissiveBounce = vec3(0.0);

  // Slow overcast cloud-shadow drift from seamless LUT (frozen in visualQA).
  if (uCloudStrength > 0.001) {
    vec2 cloudUv = tileCoord * 0.032 + vec2(uTime * uCloudSpeed * 0.34, uTime * uCloudSpeed * 0.19);
    float cloud = texture2D(uNoiseTex, cloudUv).r;
    float shadowDip = 1.0 - smoothstep(0.38, 0.78, cloud) * uCloudStrength;
    albedo *= shadowDip;
  }

  // Phase 8 weather drenched wetness & raindrop puddle ripples (outdoor rain profile).
  float outdoorFactor = 1.0 - uIsInterior;
  float wetPuddle = puddleMask;
  if (uWeatherWetness > 0.001 && outdoorFactor > 0.1) {
    float rainNoise = texture2D(uNoiseTex, tileCoord * 0.14 + vec2(0.23, 0.61)).g;
    float extraWet = uWeatherWetness * outdoorFactor;
    albedo *= mix(1.0, 0.76, extraWet * 0.85);
    wetPuddle = clamp(puddleMask + extraWet * (0.32 + 0.50 * smoothstep(0.35, 0.78, rainNoise)), 0.0, 1.0);
    rough = mix(rough, max(0.05, uPuddleRoughness), wetPuddle * 0.82);
    worldN = normalize(mix(worldN, vec3(0.0, 1.0, 0.0), wetPuddle * 0.65));
    metal = max(metal, mix(0.04, 0.18, wetPuddle));
    // Subtle wet sky sheen on drenched outdoor puddles.
    emissiveBounce += uSkyReflectColor * wetPuddle * extraWet * 0.08;
  }

  // Phase 8 reflective animated water shader for backend water_tiles.
  float waterMask = 0.0;
  if (uHasWater > 0.5) {
    vec2 shoreWarp = (texture2D(uNoiseTex, tileCoord * 0.18 + vec2(0.31, 0.17)).rg - 0.5) * 0.16;
    float rawWater = texture2D(uWaterTex, paddedTileUV(tileCoord + shoreWarp)).r;
    waterMask = smoothstep(0.36, 0.58, rawWater);
    float shoreWet = smoothstep(0.08, 0.44, rawWater) * (1.0 - waterMask);
    float depthFactor = smoothstep(0.46, 0.90, rawWater);

    // Darkened wet shoreline around water banks / flooded ledges.
    albedo *= mix(1.0, 0.68, shoreWet);
    rough = mix(rough, 0.22, shoreWet);

    if (waterMask > 0.002) {
      float wt = uTime * max(0.05, uWaterRippleSpeed);
      vec2 flowA = tileCoord * 0.22 + vec2(wt * 0.11, wt * 0.065);
      vec2 flowB = tileCoord * 0.37 + vec2(-wt * 0.075, wt * 0.12);
      vec4 nA = texture2D(uNoiseTex, flowA);
      vec4 nB = texture2D(uNoiseTex, flowB);
      vec2 rippleSlope = ((nA.rg - 0.5) * 0.62 + (nB.ba - 0.5) * 0.48) * 0.34;
      vec3 waterN = normalize(vec3(rippleSlope.x, 1.0, rippleSlope.y));

      // Murky borderland depth tint revealing darkened riverbed at shallow edges.
      vec3 shallowBed = albedo * vec3(0.40, 0.50, 0.48);
      vec3 deepWater = uWaterColor * (0.85 + 0.25 * nA.b);
      vec3 waterCol = mix(shallowBed, deepWater, 0.42 + 0.52 * depthFactor);

      // Subtle animated waterline edge foam/scum for crisp ledge/shore readability.
      float edgeBand = smoothstep(0.35, 0.47, rawWater) * (1.0 - smoothstep(0.49, 0.66, rawWater));
      float foamNoise = smoothstep(0.42, 0.78, nA.r * 0.55 + nB.g * 0.45);
      waterCol = mix(waterCol, mix(uSkyReflectColor, vec3(0.42, 0.45, 0.42), 0.55), edgeBand * foamNoise * 0.36);

      // View-dependent Fresnel sky reflection (works cleanly under orthographic isometric camera).
      vec3 viewDir = normalize(cameraPosition - vTerrainWorldPos);
      float ndv = clamp(dot(waterN, viewDir), 0.0, 1.0);
      float fresnel = mix(0.22, 0.88, pow(1.0 - ndv, 2.6)) * clamp(uWaterReflectivity, 0.0, 1.0);
      float glint = smoothstep(0.62, 0.90, nA.r * 0.5 + nB.r * 0.5) * fresnel;
      vec3 reflCol = uSkyReflectColor * mix(0.85, 0.64, uIsInterior);
      waterCol = mix(waterCol, reflCol, fresnel * 0.46);

      albedo = mix(albedo, waterCol, waterMask);
      worldN = normalize(mix(worldN, waterN, waterMask));
      rough = mix(rough, mix(0.18, 0.06, clamp(uWaterReflectivity, 0.0, 1.0)), waterMask);
      metal = mix(metal, 0.24 * clamp(uWaterReflectivity, 0.0, 1.0), waterMask);
      emissiveBounce = mix(
        emissiveBounce,
        reflCol * (fresnel * 0.24 + glint * 0.25) * mix(1.0, 0.72, uIsInterior),
        waterMask
      );
    }
  }

  // Concentric raindrop ripple rings on wet puddles & outdoor water.
  if (uWeatherRipple > 0.001 && outdoorFactor > 0.1) {
    float rippleMask = max(wetPuddle, waterMask);
    if (rippleMask > 0.12) {
      vec2 r1 = rainRippleLayer(tileCoord, uTime, 1.45, 0.92);
      vec2 r2 = rainRippleLayer(tileCoord + vec2(3.17, 1.93), uTime, 2.15, 1.24);
      vec2 rSlope = (r1 + r2 * 0.72) * uWeatherRipple * rippleMask * 0.38;
      worldN = normalize(vec3(worldN.x + rSlope.x, worldN.y, worldN.z + rSlope.y));
      float ringGlint = clamp(length(rSlope) * 2.2, 0.0, 0.45);
      emissiveBounce += uSkyReflectColor * ringGlint * 0.22 * outdoorFactor;
    }
  }

  csm_FragNormal = normalize((viewMatrix * vec4(worldN, 0.0)).xyz);
  csm_DiffuseColor = vec4(albedo, 1.0);
  csm_Emissive = emissiveBounce;
  csm_Roughness = clamp(rough, 0.05, 0.96);
  csm_Metalness = clamp(metal, 0.0, 0.35);
}
`;

const TERRAIN_POST_LIGHT_PATCH = /* glsl */ `
#include <dithering_fragment>
{
  vec2 ptTile = worldToTileCoord(vTerrainWorldPos.xz);
  vec2 ptPaddedUv = paddedTileUV(ptTile);
  vec2 ptMapUv = mapTileUV(ptTile);
  vec2 ptOutside = max(max(vec2(0.0) - ptTile, ptTile - uMapSize), vec2(0.0));
  float ptBorderDist = max(ptOutside.x, ptOutside.y);
  bool ptInside = ptBorderDist <= 0.001;

  vec3 litCol = gl_FragColor.rgb;

  // 1. Atmospheric Fog of War in perceptual space (post-lighting so cosmetic lights NEVER brighten unseen tiles).
  float visFactor = 1.0;
  if (uFogEnabled > 0.5) {
    vec2 visSample = texture2D(uVisTex, ptPaddedUv).rg;
    float edgeHalf = clamp(uFogEdgeSoft, 0.08, 0.45);
    visFactor = smoothstep(0.5 - edgeHalf, 0.5 + edgeHalf, visSample.r);
    float discFactor = smoothstep(0.5 - edgeHalf, 0.5 + edgeHalf, visSample.g);

    vec3 clamped = min(max(litCol, vec3(0.0)), vec3(uFogHiddenMax));
    vec3 perc = pow(clamped, vec3(1.0 / 2.2));
    float luma = dot(perc, vec3(0.2126, 0.7152, 0.0722));
    vec3 desat = mix(perc, vec3(luma), uFogHiddenDesat);
    vec3 fogTintSrgb = pow(max(uFogTint, vec3(0.001)), vec3(1.0 / 2.2));
    float darkScale = mix(uFogHiddenVal * 0.42, uFogHiddenVal, discFactor);
    vec3 hiddenPerc = mix(desat * darkScale, fogTintSrgb, mix(0.52, 0.22, discFactor));
    vec3 hiddenCol = pow(clamp(hiddenPerc, 0.0, 1.0), vec3(2.2));
    litCol = mix(hiddenCol, litCol, visFactor);
  }

  // 2. Phase 3 world-XZ overlays & cursor-local grid (strictly inside playable bounds).
  if (ptInside) {
    vec4 rangeVal = texture2D(uRangeTex, ptPaddedUv);
    vec4 exactSlot = texture2D(uSurfaceMap, ptMapUv);
    vec2 cellFrac = fract(ptTile);
    vec2 edgeDist = min(cellFrac, 1.0 - cellFrac);
    float cellEdge = min(edgeDist.x, edgeDist.y);

    // 2a. Movement range isoline: crisp delicate ~2.5px pale-steel hairline + subtle inner edge band.
    float reach = rangeVal.r;
    float fwReach = max(fwidth(reach), 0.012);
    float reachMask = smoothstep(0.5 - fwReach, 0.5 + fwReach, reach);
    float lineHalf = clamp(uMoveOutlineW * 0.82, 0.022, 0.085);
    float reachEdge = smoothstep(0.5 - lineHalf - fwReach, 0.5 - lineHalf * 0.25, reach)
      * (1.0 - smoothstep(0.5 + lineHalf * 0.25, 0.5 + lineHalf + fwReach, reach));
    float innerBand = smoothstep(0.5, 0.5 + clamp(uMoveEdgeBand, 0.15, 0.45), reach);
    float reachFill = reachMask * (1.0 - innerBand * 0.72) * uMoveFillAlpha;
    litCol = mix(litCol, uMoveColor * 0.75, reachFill * visFactor);
    litCol = mix(litCol, uMoveColor * 0.82, reachEdge * 0.62 * visFactor);

    // 2b. Deployment zone: refined tarnished-gold dashed perimeter + subtle slot corner ticks.
    float dep = rangeVal.g;
    float fwDep = max(fwidth(dep), 0.012);
    float depMask = smoothstep(0.5 - fwDep, 0.5 + fwDep, dep);
    float depEdge = smoothstep(0.5 - 0.055 - fwDep, 0.5 - 0.012, dep)
      * (1.0 - smoothstep(0.5 + 0.012, 0.5 + 0.055 + fwDep, dep));
    float dashPhase = fract((ptTile.x + ptTile.y) * 2.0);
    float dashMask = smoothstep(0.14, 0.22, dashPhase) * (1.0 - smoothstep(0.72, 0.80, dashPhase));
    litCol = mix(litCol, uSelectionColor * 0.55, depMask * 0.07 * visFactor);
    litCol = mix(litCol, uSelectionColor * 0.85, depEdge * (0.35 + 0.55 * dashMask) * visFactor);
    if (exactSlot.a > 0.5) {
      float inCorner = step(edgeDist.x, 0.15) * step(edgeDist.y, 0.15);
      float tick = (1.0 - smoothstep(0.022, 0.036, cellEdge)) * inCorner;
      litCol = mix(litCol, uSelectionColor * 0.75, tick * 0.48 * visFactor);
    }

    // 2c. Ability / AoE preview isoline.
    float abil = rangeVal.b;
    float fwAbil = max(fwidth(abil), 0.012);
    float abilMask = smoothstep(0.5 - fwAbil, 0.5 + fwAbil, abil);
    float abilEdge = smoothstep(0.5 - 0.055 - fwAbil, 0.5 - 0.012, abil)
      * (1.0 - smoothstep(0.5 + 0.012, 0.5 + 0.055 + fwAbil, abil));
    litCol = mix(litCol, uAbilityColor * 0.65, abilMask * 0.10 * visFactor);
    litCol = mix(litCol, uAbilityColor * 0.90, abilEdge * 0.72 * visFactor);

    // 2d. Subtle stone cover rim when not overridden by movement/deploy.
    float cov = rangeVal.a;
    if (cov > 0.35 && reachMask < 0.2 && depMask < 0.2) {
      float covEdge = smoothstep(0.35, 0.52, cov) * (1.0 - smoothstep(0.55, 0.75, cov));
      litCol = mix(litCol, uCoverColor * 0.7, covEdge * 0.30 * visFactor);
    }

    // 2e. Cursor-local hairline tactical grid (0 idle, 0.10 selecting, 0.25 within 3 tiles of cursor).
    float lineAA = max(fwidth(cellEdge), 0.008);
    float gridLine = 1.0 - smoothstep(uGridWidth - lineAA, uGridWidth + lineAA, cellEdge);
    float gridAlpha = 0.0;
    if (uHasSelection > 0.5) {
      gridAlpha = max(gridAlpha, uGridOpacitySelecting * max(reachMask, max(depMask, abilMask)));
    }
    if (uHoverTile.x >= -0.5) {
      float distCursor = length(ptTile - (uHoverTile + vec2(0.5)));
      float radial = 1.0 - smoothstep(0.4, max(0.5, uGridCursorRadius), distCursor);
      gridAlpha = max(gridAlpha, uGridOpacityCursor * radial);
    }
    vec3 gridCol = mix(vec3(0.05, 0.045, 0.04), uMoveColor * 0.45, 0.35);
    litCol = mix(litCol, gridCol, gridLine * gridAlpha * visFactor);

    // 2f. Hovered tile: subtle value lift + clean corner brackets.
    if (uHoverTile.x >= -0.5) {
      vec2 curCell = floor(ptTile);
      if (abs(curCell.x - uHoverTile.x) < 0.1 && abs(curCell.y - uHoverTile.y) < 0.1) {
        float lift = uHoverInteractive > 0.5 ? 0.15 : 0.06;
        litCol = mix(litCol, litCol * (1.0 + lift * 1.9) + uMoveColor * (lift * 0.24), visFactor);
        float inCorner = step(edgeDist.x, 0.22) * step(edgeDist.y, 0.22);
        float hoverTick = (1.0 - smoothstep(0.028, 0.044, cellEdge)) * inCorner;
        vec3 tickCol = uHoverInteractive > 0.5 ? uMoveColor * 0.85 : uSelectionColor * 0.65;
        litCol = mix(litCol, tickCol, hoverTick * (uHoverInteractive > 0.5 ? 0.82 : 0.38) * visFactor);
      }
    }
  }

  // 3. Smooth world-edge dissolve beyond playable area into edgeVoid (#0E0D0C).
  float edgeFade = smoothstep(0.75, max(1.5, uMarginTiles - 0.25), ptBorderDist);
  litCol = mix(litCol, uEdgeVoidColor, edgeFade);

  gl_FragColor = vec4(litCol, gl_FragColor.a);
}
`;

export interface TerrainGroundUniforms {
  uBakedAlbedoRough: THREE.IUniform<THREE.Texture>;
  uBakedNormalPuddle: THREE.IUniform<THREE.Texture>;
  uNoiseTex: THREE.IUniform<THREE.Texture>;
  uSurfaceMap: THREE.IUniform<THREE.DataTexture>;
  uRangeTex: THREE.IUniform<THREE.DataTexture>;
  uVisTex: THREE.IUniform<THREE.DataTexture>;
  uWaterTex: THREE.IUniform<THREE.DataTexture>;
  uMapSize: THREE.IUniform<THREE.Vector2>;
  uTileSize: THREE.IUniform<number>;
  uMarginTiles: THREE.IUniform<number>;
  uTime: THREE.IUniform<number>;
  uCloudStrength: THREE.IUniform<number>;
  uCloudSpeed: THREE.IUniform<number>;
  uFogEnabled: THREE.IUniform<number>;
  uHasWater: THREE.IUniform<number>;
  uIsInterior: THREE.IUniform<number>;
  uPuddleRoughness: THREE.IUniform<number>;
  uWaterRippleSpeed: THREE.IUniform<number>;
  uWaterReflectivity: THREE.IUniform<number>;
  uWeatherRipple: THREE.IUniform<number>;
  uWeatherWetness: THREE.IUniform<number>;
  uEdgeVoidColor: THREE.IUniform<THREE.Color>;
  uWaterColor: THREE.IUniform<THREE.Color>;
  uSkyReflectColor: THREE.IUniform<THREE.Color>;
  uMoveColor: THREE.IUniform<THREE.Color>;
  uSelectionColor: THREE.IUniform<THREE.Color>;
  uAbilityColor: THREE.IUniform<THREE.Color>;
  uCoverColor: THREE.IUniform<THREE.Color>;
  uFogTint: THREE.IUniform<THREE.Color>;
  uMoveOutlineW: THREE.IUniform<number>;
  uMoveFillAlpha: THREE.IUniform<number>;
  uMoveEdgeBand: THREE.IUniform<number>;
  uGridWidth: THREE.IUniform<number>;
  uGridOpacitySelecting: THREE.IUniform<number>;
  uGridOpacityCursor: THREE.IUniform<number>;
  uGridCursorRadius: THREE.IUniform<number>;
  uHasSelection: THREE.IUniform<number>;
  uHoverTile: THREE.IUniform<THREE.Vector2>;
  uHoverInteractive: THREE.IUniform<number>;
  uFogHiddenVal: THREE.IUniform<number>;
  uFogHiddenDesat: THREE.IUniform<number>;
  uFogHiddenMax: THREE.IUniform<number>;
  uFogEdgeSoft: THREE.IUniform<number>;
}

export function createTerrainGroundMaterial(params: {
  bakedAlbedoRough: THREE.Texture;
  bakedNormalPuddle: THREE.Texture;
  noiseTex: THREE.Texture;
  surfaceMap: THREE.DataTexture;
  rangeTex: THREE.DataTexture;
  visTex: THREE.DataTexture;
  waterTex: THREE.DataTexture;
  width: number;
  height: number;
  look: LookConfig;
}): {
  material: CustomShaderMaterial<typeof THREE.MeshStandardMaterial>;
  uniforms: TerrainGroundUniforms;
} {
  const { look } = params;
  const uniforms: TerrainGroundUniforms = {
    uBakedAlbedoRough: { value: params.bakedAlbedoRough },
    uBakedNormalPuddle: { value: params.bakedNormalPuddle },
    uNoiseTex: { value: params.noiseTex },
    uSurfaceMap: { value: params.surfaceMap },
    uRangeTex: { value: params.rangeTex },
    uVisTex: { value: params.visTex },
    uWaterTex: { value: params.waterTex },
    uMapSize: { value: new THREE.Vector2(params.width, params.height) },
    uTileSize: { value: TILE_SIZE },
    uMarginTiles: { value: look.ground.marginTiles },
    uTime: { value: 1.0 },
    uCloudStrength: { value: look.light.cloudShadowStrength },
    uCloudSpeed: { value: look.light.cloudShadowSpeed },
    uFogEnabled: { value: 0 },
    uHasWater: { value: 0 },
    uIsInterior: { value: 0 },
    uPuddleRoughness: { value: look.ground.puddleRoughness },
    uWaterRippleSpeed: { value: look.water.rippleSpeed },
    uWaterReflectivity: { value: look.water.reflectivity },
    uWeatherRipple: { value: look.weather.rippleStrength },
    uWeatherWetness: { value: look.weather.wetnessBoost },
    uEdgeVoidColor: { value: new THREE.Color(look.palette.edgeVoid) },
    uWaterColor: { value: new THREE.Color(look.palette.water) },
    uSkyReflectColor: { value: new THREE.Color(look.light.hemi.sky) },
    uMoveColor: { value: new THREE.Color(look.palette.movement) },
    uSelectionColor: { value: new THREE.Color(look.palette.selection) },
    uAbilityColor: { value: new THREE.Color(look.damageType.force) },
    uCoverColor: { value: new THREE.Color(look.palette.stone) },
    uFogTint: { value: new THREE.Color(look.overlays.fog.hiddenTint) },
    uMoveOutlineW: { value: look.overlays.moveOutlineWidthTiles },
    uMoveFillAlpha: { value: look.overlays.moveFillAlpha },
    uMoveEdgeBand: { value: look.overlays.moveEdgeBandTiles },
    uGridWidth: { value: look.overlays.gridWidthTiles },
    uGridOpacitySelecting: { value: look.overlays.gridOpacitySelecting },
    uGridOpacityCursor: { value: look.overlays.gridOpacityCursor },
    uGridCursorRadius: { value: look.overlays.gridCursorRadiusTiles },
    uHasSelection: { value: 0 },
    uHoverTile: { value: new THREE.Vector2(-10, -10) },
    uHoverInteractive: { value: 0 },
    uFogHiddenVal: { value: look.overlays.fog.hiddenValue },
    uFogHiddenDesat: { value: look.overlays.fog.hiddenDesat },
    uFogHiddenMax: { value: look.overlays.fog.hiddenMaxBrightness },
    uFogEdgeSoft: { value: look.overlays.fog.edgeSoftnessTiles },
  };

  const material = new CustomShaderMaterial({
    baseMaterial: THREE.MeshStandardMaterial,
    vertexShader: TERRAIN_VERTEX,
    fragmentShader: TERRAIN_FRAGMENT,
    uniforms: uniforms as unknown as Record<string, THREE.IUniform<unknown>>,
    cacheKey: () => "terrain-ground-csm-v3",
    patchMap: {
      "*": {
        "#include <dithering_fragment>": {
          type: "fs",
          value: TERRAIN_POST_LIGHT_PATCH,
        },
      },
    },
    roughness: 0.85,
    metalness: 0.04,
  });

  return { material, uniforms };
}
