import { BlendFunction, Effect } from "postprocessing";
import * as THREE from "three";

const GRIM_GRADE_FRAGMENT = /* glsl */ `
uniform float uSaturation;
uniform float uContrast;
uniform float uBlackLift;
uniform vec3 uShadowTint;
uniform float uShadowTintAmt;
uniform vec3 uHighlightTint;
uniform float uHighlightTintAmt;
uniform float uGrainOpacity;
uniform float uGrainSeed;

float hash12(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}

void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) {
  // Grade in perceptual gamma-2.2 display space so sRGB config tokens
  // (blackLift, shadowTint, highlightTint, contrast, grain) behave predictably,
  // then convert back to linear for EffectPass's final output encoding.
  vec3 lin = max(inputColor.rgb, vec3(0.0));
  vec3 c = pow(lin, vec3(1.0 / 2.2));

  // Preserve deepest pit abyss (#000000) while lifting normal shadow blacks.
  float rawLuma = dot(c, vec3(0.2126, 0.7152, 0.0722));
  float liftMask = smoothstep(0.002, 0.025, rawLuma);
  c = c * (1.0 - uBlackLift * liftMask) + vec3(uBlackLift * liftMask);

  // Subtle S-curve contrast around mid-gray.
  c = mix(c, smoothstep(0.0, 1.0, c), clamp(uContrast, -0.5, 0.5));

  // Saturation control (world muted, gameplay signals stand out).
  float luma = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = mix(vec3(luma), c, uSaturation);

  // Split-tone: cool slate shadows, weak autumn-gold highlights.
  float sh = smoothstep(0.5, 0.0, luma);
  float hi = smoothstep(0.5, 1.0, luma);
  c = mix(c, c * uShadowTint * 2.0, sh * uShadowTintAmt);
  c = mix(c, mix(c, uHighlightTint, 0.5), hi * uHighlightTintAmt);

  // Deterministic 24fps film grain (frozen when uGrainSeed is fixed in visualQA).
  if (uGrainOpacity > 0.0001) {
    vec2 pixel = floor(gl_FragCoord.xy);
    float n = hash12(pixel + vec2(uGrainSeed * 17.31, uGrainSeed * 43.17)) - 0.5;
    c += vec3(n * uGrainOpacity);
  }

  c = clamp(c, 0.0, 1.0);
  outputColor = vec4(pow(c, vec3(2.2)), inputColor.a);
}
`;

export interface GrimGradeParams {
  saturation: number;
  contrast: number;
  blackLift: number;
  shadowTint: string;
  shadowTintAmt: number;
  highlightTint: string;
  highlightTintAmt: number;
  grainOpacity: number;
  grainSeed: number;
}

/**
 * Custom postprocessing Effect implementing the Drowned Borderland filmic grade:
 * black lift, gentle S-curve contrast, desaturation, warm/cool split-tone, and
 * deterministic 24fps film grain.
 */
export class GrimGradeEffect extends Effect {
  private readonly shadowColor = new THREE.Color();
  private readonly highlightColor = new THREE.Color();

  constructor(initial: GrimGradeParams) {
    const shadow = new THREE.Color(initial.shadowTint);
    const highlight = new THREE.Color(initial.highlightTint);
    super("GrimGradeEffect", GRIM_GRADE_FRAGMENT, {
      blendFunction: BlendFunction.NORMAL,
      uniforms: new Map<string, THREE.Uniform<unknown>>([
        ["uSaturation", new THREE.Uniform(initial.saturation)],
        ["uContrast", new THREE.Uniform(initial.contrast)],
        ["uBlackLift", new THREE.Uniform(initial.blackLift)],
        ["uShadowTint", new THREE.Uniform(new THREE.Vector3(shadow.r, shadow.g, shadow.b))],
        ["uShadowTintAmt", new THREE.Uniform(initial.shadowTintAmt)],
        [
          "uHighlightTint",
          new THREE.Uniform(new THREE.Vector3(highlight.r, highlight.g, highlight.b)),
        ],
        ["uHighlightTintAmt", new THREE.Uniform(initial.highlightTintAmt)],
        ["uGrainOpacity", new THREE.Uniform(initial.grainOpacity)],
        ["uGrainSeed", new THREE.Uniform(initial.grainSeed)],
      ]),
    });
  }

  sync(params: GrimGradeParams): void {
    const u = this.uniforms;
    (u.get("uSaturation") as THREE.Uniform<number>).value = params.saturation;
    (u.get("uContrast") as THREE.Uniform<number>).value = params.contrast;
    (u.get("uBlackLift") as THREE.Uniform<number>).value = params.blackLift;
    // Keep tint colors in sRGB space since grading runs in gamma-2.2 space.
    this.shadowColor.setStyle(params.shadowTint);
    const shVec = (u.get("uShadowTint") as THREE.Uniform<THREE.Vector3>).value;
    // Convert linear Color back to sRGB components cleanly.
    shVec.set(
      Math.pow(Math.max(0, this.shadowColor.r), 1 / 2.2),
      Math.pow(Math.max(0, this.shadowColor.g), 1 / 2.2),
      Math.pow(Math.max(0, this.shadowColor.b), 1 / 2.2),
    );
    (u.get("uShadowTintAmt") as THREE.Uniform<number>).value = params.shadowTintAmt;

    this.highlightColor.setStyle(params.highlightTint);
    const hiVec = (u.get("uHighlightTint") as THREE.Uniform<THREE.Vector3>).value;
    hiVec.set(
      Math.pow(Math.max(0, this.highlightColor.r), 1 / 2.2),
      Math.pow(Math.max(0, this.highlightColor.g), 1 / 2.2),
      Math.pow(Math.max(0, this.highlightColor.b), 1 / 2.2),
    );
    (u.get("uHighlightTintAmt") as THREE.Uniform<number>).value = params.highlightTintAmt;
    (u.get("uGrainOpacity") as THREE.Uniform<number>).value = params.grainOpacity;
    (u.get("uGrainSeed") as THREE.Uniform<number>).value = params.grainSeed;
  }
}
