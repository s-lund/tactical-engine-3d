import * as THREE from "three";
import CustomShaderMaterial from "three-custom-shader-material/vanilla";

import type { LookConfig } from "@/lib/look.config";

const SPRITE_LIT_VERTEX = /* glsl */ `
varying vec2 vRawUv;
varying vec2 vSpriteUv;
varying vec3 vBillboardRight;
varying vec3 vBillboardForward;

uniform float uFrameIndex;
uniform float uFrameCount;
uniform float uTime;
uniform float uWindSwayAmp;
uniform float uWindSwayHz;
uniform float uSeedPhase;

void main() {
  vRawUv = uv;
  float frameW = 1.0 / max(1.0, uFrameCount);
  vSpriteUv = vec2((uFrameIndex + uv.x) * frameW, uv.y);

  // Extract world-space billboard horizontal right & forward vectors for tilted normal & volume.
  vBillboardRight = normalize((modelMatrix * vec4(1.0, 0.0, 0.0, 0.0)).xyz);
  vBillboardForward = normalize((modelMatrix * vec4(0.0, 0.0, 1.0, 0.0)).xyz);

  // Subtle foliage wind sway strictly on upper vertices of swaying scenery (feet stay locked at uv.y = 0).
  if (uWindSwayAmp > 0.0001) {
    float swayMask = smoothstep(0.18, 0.95, uv.y);
    float wave = sin(uTime * uWindSwayHz * 6.283185 + uSeedPhase)
      + 0.45 * sin(uTime * uWindSwayHz * 11.7 + uSeedPhase * 1.9);
    csm_Position.x += wave * swayMask * uWindSwayAmp;
  }
}
`;

const SPRITE_LIT_FRAGMENT = /* glsl */ `
varying vec2 vRawUv;
varying vec2 vSpriteUv;
varying vec3 vBillboardRight;
varying vec3 vBillboardForward;

uniform sampler2D uSpriteMap;
uniform sampler2D uNormalMap;
uniform float uSpriteNormalStrength;
uniform float uFrameIndex;
uniform float uFrameCount;
uniform vec3 uTint;
uniform float uOpacity;
uniform float uOutlinePx;
uniform float uOutlineAlpha;
uniform vec3 uOutlineColor;
uniform vec3 uTeamRimColor;
uniform float uTeamRimAmount;
uniform float uLightFloor;
uniform vec3 uFloorTint;
uniform float uDowned;
uniform float uDownedDesat;
uniform float uDownedDarken;
uniform float uSubmerged;
uniform float uHeldUnder;
uniform float uFaerieActive;
uniform vec3 uFaerieColor;
uniform float uDimMemory;
uniform vec3 uFogTint;
uniform float uHueJitter;
uniform float uIsScenery;
uniform float uHitFlash;
uniform float uSpotlightDim;

vec4 sampleFrameClamped(vec2 uv) {
  float frameW = 1.0 / max(1.0, uFrameCount);
  float uMin = uFrameIndex * frameW + 0.0008;
  float uMax = (uFrameIndex + 1.0) * frameW - 0.0008;
  if (uv.x < uMin || uv.x > uMax || uv.y < 0.002 || uv.y > 0.998) {
    return vec4(0.0);
  }
  return texture2D(uSpriteMap, uv);
}

vec3 sampleNormalClamped(vec2 uv) {
  float frameW = 1.0 / max(1.0, uFrameCount);
  float uMin = uFrameIndex * frameW + 0.0008;
  float uMax = (uFrameIndex + 1.0) * frameW - 0.0008;
  vec2 cUv = vec2(clamp(uv.x, uMin, uMax), clamp(uv.y, 0.002, 0.998));
  return texture2D(uNormalMap, cUv).rgb;
}

void main() {
  vec4 center = sampleFrameClamped(vSpriteUv);
  float baseAlpha = center.a;

  // Screen-space constant outline radius via texture derivatives.
  vec2 uvPerPx = vec2(
    max(length(vec2(dFdx(vSpriteUv.x), dFdy(vSpriteUv.x))), 0.00025),
    max(length(vec2(dFdx(vSpriteUv.y), dFdy(vSpriteUv.y))), 0.0012)
  );
  vec2 stepUv = uvPerPx * max(0.0, uOutlinePx);

  float maxNeighbor = baseAlpha;
  float minNeighbor = baseAlpha;
  bool needInnerRim = (uTeamRimAmount > 0.001 && uDowned < 0.5) || uFaerieActive > 0.5;
  bool needNeighborTap = uOutlinePx > 0.05 && (baseAlpha < 0.92 || needInnerRim);
  if (needNeighborTap) {
    float a0 = sampleFrameClamped(vSpriteUv + vec2( stepUv.x,  0.0)).a;
    float a1 = sampleFrameClamped(vSpriteUv + vec2(-stepUv.x,  0.0)).a;
    float a2 = sampleFrameClamped(vSpriteUv + vec2( 0.0,  stepUv.y)).a;
    float a3 = sampleFrameClamped(vSpriteUv + vec2( 0.0, -stepUv.y)).a;
    maxNeighbor = max(max(a0, a1), max(a2, a3));
    minNeighbor = min(min(a0, a1), min(a2, a3));

    // Fast-discard transparent background pixels with no cardinal neighbor near the silhouette.
    if (baseAlpha < 0.05 && maxNeighbor < 0.14) {
      discard;
    }

    // Combatants sample diagonal taps for crisp rounded ink outlines; large foliage uses 4 cardinal taps.
    if (uIsScenery < 0.5 || uFaerieActive > 0.5) {
      float a4 = sampleFrameClamped(vSpriteUv + vec2( stepUv.x,  stepUv.y) * 0.7071).a;
      float a5 = sampleFrameClamped(vSpriteUv + vec2(-stepUv.x,  stepUv.y) * 0.7071).a;
      float a6 = sampleFrameClamped(vSpriteUv + vec2( stepUv.x, -stepUv.y) * 0.7071).a;
      float a7 = sampleFrameClamped(vSpriteUv + vec2(-stepUv.x, -stepUv.y) * 0.7071).a;
      maxNeighbor = max(maxNeighbor, max(max(a4, a5), max(a6, a7)));
      minNeighbor = min(minNeighbor, min(min(a4, a5), min(a6, a7)));
    }
  }

  float isBody = smoothstep(0.14, 0.35, baseAlpha);
  float outerEdge = (1.0 - isBody) * smoothstep(0.22, 0.60, maxNeighbor);
  float outlineOpacity = uOutlineAlpha * mix(1.0, 0.55, uIsScenery) * (1.0 - uDowned * 0.45);
  float finalAlpha = max(baseAlpha, outerEdge * outlineOpacity);

  if (finalAlpha < 0.14) {
    discard;
  }

  // Painted base color (already sRGB->linear via texture colorSpace).
  // Gentle midtone shadow lift on combatants keeps dark steel armor & black robes
  // as readable as their painted 3:4 portraits without washing out bright highlights.
  vec3 albedo = center.rgb * uTint;
  if (uIsScenery < 0.5 && uDowned < 0.5) {
    albedo = pow(max(albedo, vec3(0.0001)), vec3(0.84)) * 1.12;
  }

  // Subtle seeded brightness/warmth variation on scenery props so duplicate trees don't look cloned.
  if (uIsScenery > 0.5 && abs(uHueJitter) > 0.001) {
    albedo *= vec3(1.0 + uHueJitter, 1.0 + uHueJitter * 0.4, 1.0 - uHueJitter * 0.7);
  }

  // Submerged underwater tint + crest line (preserves locked water presentation).
  if (uSubmerged > 0.5) {
    float waterLine = uHeldUnder > 0.5 ? 0.82 : 0.48;
    float underWater = 1.0 - smoothstep(waterLine - 0.025, waterLine, vRawUv.y);
    albedo = mix(albedo, albedo * vec3(0.24, 0.52, 0.62), underWater * 0.85);
    float crest = 1.0 - smoothstep(0.0, 0.011, abs(vRawUv.y - waterLine));
    albedo = mix(albedo, vec3(0.38, 0.60, 0.66), crest * 0.75);
  }

  // Subtle dark grounding shadow gradient near feet so units feel planted in the mud.
  float footShade = mix(0.84, 1.0, smoothstep(0.04, 0.24, vRawUv.y));
  albedo *= footShade;

  // Grim downed/corpse treatment: desaturate 60% and darken 30%.
  if (uDowned > 0.5) {
    float lumaD = dot(albedo, vec3(0.2126, 0.7152, 0.0722));
    albedo = mix(albedo, vec3(lumaD), uDownedDesat);
    albedo *= (1.0 - uDownedDarken);
  }

  // Subtle silhouette rim tint on inner edge for hostile units (readability at default zoom).
  float innerRim = isBody * (1.0 - smoothstep(0.15, 0.65, minNeighbor));
  if (uTeamRimAmount > 0.001 && uDowned < 0.5) {
    albedo = mix(albedo, uTeamRimColor, innerRim * uTeamRimAmount * 0.7);
  }

  // Outer crisp dark ink outline (#0D0B0A, lightly kissed with team rust on hostiles).
  vec3 inkCol = mix(uOutlineColor, uTeamRimColor, uTeamRimAmount * (1.0 - uDowned));

  // Compose body vs outline albedo & emissive floor (portrait-matched vibrancy + Q/E rotation parity).
  // MeshStandardMaterial divides diffuse by PI, so bodyDiffuse=albedo*1.25 responds cleanly to key/torches
  // while bodyEmissive maintains legible painted midtones across all 4 camera yaws without ever blooming.
  float floorScale = uLightFloor * mix(0.82, 0.42, uDowned) * mix(1.0, 0.72, uIsScenery);
  vec3 bodyDiffuse = albedo * mix(1.38, 0.98, uIsScenery);
  vec3 bodyEmissive = albedo * floorScale * uFloorTint;

  // Faerie Fire magical outline (HDR glow that blooms softly).
  if (uFaerieActive > 0.5) {
    float ffEdge = max(outerEdge, innerRim);
    bodyEmissive += uFaerieColor * ffEdge * 1.6;
  }

  // Terrain-memory scenery (discovered but outside current party LOS): dim into Fog of War.
  if (uDimMemory > 0.5) {
    float ml = dot(albedo, vec3(0.2126, 0.7152, 0.0722));
    vec3 memCol = mix(vec3(ml), uFogTint, 0.35) * 0.28;
    bodyDiffuse = memCol * 0.25;
    bodyEmissive = memCol * 0.75;
    inkCol = uFogTint * 0.35;
  }

  // Tilted 52-degree upward world normal + subtle horizontal cylinder curve for 3D painted volume
  // AND consistent brightness across all four 90-degree Q/E camera rotations.
  float horizCurve = clamp((vRawUv.x - 0.5) * 1.15, -0.5, 0.5);
  vec3 baseWorldN = normalize(
    vec3(0.0, 0.79, 0.0) +
    vBillboardForward * 0.55 +
    vBillboardRight * horizCurve * 0.38
  );
  vec3 worldN = baseWorldN;
  // Phase 8 generated tangent-space sprite normal map blended into billboard lighting.
  if (uSpriteNormalStrength > 0.001 && isBody > 0.1 && uDimMemory < 0.5) {
    vec3 tn = sampleNormalClamped(vSpriteUv) * 2.0 - 1.0;
    float nStr = uSpriteNormalStrength * mix(1.0, 0.55, uIsScenery);
    worldN = normalize(
      baseWorldN +
      vBillboardRight * (tn.x * nStr * 0.92) +
      vec3(0.0, 1.0, 0.0) * (tn.y * nStr * 0.78)
    );
  }
  csm_FragNormal = normalize((viewMatrix * vec4(worldN, 0.0)).xyz);

  vec3 outDiffuse = mix(inkCol * 0.2, bodyDiffuse, isBody);
  vec3 outEmissive = mix(inkCol * 0.45, bodyEmissive, isBody);

  // Phase 5 reaction interrupt spotlight dimming for uninvolved actors/scenery.
  if (uSpotlightDim > 0.001) {
    float keep = 1.0 - clamp(uSpotlightDim, 0.0, 0.75);
    outDiffuse *= keep;
    outEmissive *= keep;
  }

  // Phase 5 1-frame pure white impact flash decaying over hitFlashMs (spec §2.6).
  if (uHitFlash > 0.001 && isBody > 0.1) {
    float f = clamp(uHitFlash, 0.0, 1.0) * isBody;
    outDiffuse = mix(outDiffuse, vec3(1.0), f);
    outEmissive = mix(outEmissive, vec3(1.0), f * 0.85);
  }

  csm_DiffuseColor = vec4(outDiffuse, finalAlpha * uOpacity);
  csm_Emissive = outEmissive;
  // Subtle matte-painted specular sheen on relief-lit combatants so armor/shields catch key & torch light.
  csm_Roughness = mix(
    0.94,
    0.80,
    clamp(uSpriteNormalStrength, 0.0, 1.0) * (1.0 - uIsScenery) * (1.0 - uDowned) * isBody
  );
  csm_Metalness = 0.0;
}
`;

export interface SpriteLitUniforms {
  uSpriteMap: THREE.IUniform<THREE.Texture>;
  uNormalMap: THREE.IUniform<THREE.Texture>;
  uSpriteNormalStrength: THREE.IUniform<number>;
  uFrameIndex: THREE.IUniform<number>;
  uFrameCount: THREE.IUniform<number>;
  uTime: THREE.IUniform<number>;
  uWindSwayAmp: THREE.IUniform<number>;
  uWindSwayHz: THREE.IUniform<number>;
  uSeedPhase: THREE.IUniform<number>;
  uTint: THREE.IUniform<THREE.Color>;
  uOpacity: THREE.IUniform<number>;
  uOutlinePx: THREE.IUniform<number>;
  uOutlineAlpha: THREE.IUniform<number>;
  uOutlineColor: THREE.IUniform<THREE.Color>;
  uTeamRimColor: THREE.IUniform<THREE.Color>;
  uTeamRimAmount: THREE.IUniform<number>;
  uLightFloor: THREE.IUniform<number>;
  uFloorTint: THREE.IUniform<THREE.Color>;
  uDowned: THREE.IUniform<number>;
  uDownedDesat: THREE.IUniform<number>;
  uDownedDarken: THREE.IUniform<number>;
  uSubmerged: THREE.IUniform<number>;
  uHeldUnder: THREE.IUniform<number>;
  uFaerieActive: THREE.IUniform<number>;
  uFaerieColor: THREE.IUniform<THREE.Color>;
  uDimMemory: THREE.IUniform<number>;
  uFogTint: THREE.IUniform<THREE.Color>;
  uHueJitter: THREE.IUniform<number>;
  uIsScenery: THREE.IUniform<number>;
  uHitFlash: THREE.IUniform<number>;
  uSpotlightDim: THREE.IUniform<number>;
}

export function createSpriteLitMaterial(params: {
  map: THREE.Texture;
  normalMap: THREE.Texture;
  frameCount: number;
  look: LookConfig;
}): {
  material: CustomShaderMaterial<typeof THREE.MeshStandardMaterial>;
  uniforms: SpriteLitUniforms;
} {
  const { look } = params;
  const uniforms: SpriteLitUniforms = {
    uSpriteMap: { value: params.map },
    uNormalMap: { value: params.normalMap },
    uSpriteNormalStrength: {
      value: look.spriteNormals.enabled ? look.spriteNormals.strength : 0,
    },
    uFrameIndex: { value: 0 },
    uFrameCount: { value: params.frameCount },
    uTime: { value: 1.0 },
    uWindSwayAmp: { value: 0 },
    uWindSwayHz: { value: look.ground.windHz },
    uSeedPhase: { value: 0 },
    uTint: { value: new THREE.Color("#ffffff") },
    uOpacity: { value: 1.0 },
    uOutlinePx: { value: look.units.outlinePx },
    uOutlineAlpha: { value: look.units.outlineAlpha },
    uOutlineColor: { value: new THREE.Color(look.palette.outline) },
    uTeamRimColor: { value: new THREE.Color(look.palette.threat) },
    uTeamRimAmount: { value: 0 },
    uLightFloor: { value: look.light.spriteLightFloor },
    uFloorTint: { value: new THREE.Color("#c8c2b8") },
    uDowned: { value: 0 },
    uDownedDesat: { value: look.units.downed.desat },
    uDownedDarken: { value: look.units.downed.darken },
    uSubmerged: { value: 0 },
    uHeldUnder: { value: 0 },
    uFaerieActive: { value: 0 },
    uFaerieColor: { value: new THREE.Color(look.damageType.psychic) },
    uDimMemory: { value: 0 },
    uFogTint: { value: new THREE.Color(look.overlays.fog.hiddenTint) },
    uHueJitter: { value: 0 },
    uIsScenery: { value: 0 },
    uHitFlash: { value: 0 },
    uSpotlightDim: { value: 0 },
  };

  const material = new CustomShaderMaterial({
    baseMaterial: THREE.MeshStandardMaterial,
    vertexShader: SPRITE_LIT_VERTEX,
    fragmentShader: SPRITE_LIT_FRAGMENT,
    uniforms: uniforms as unknown as Record<string, THREE.IUniform<unknown>>,
    cacheKey: () => "sprite-lit-csm-v3",
    transparent: true,
    depthTest: false,
    depthWrite: false,
    roughness: 0.94,
    metalness: 0.0,
    side: THREE.FrontSide,
  });

  return { material, uniforms };
}
