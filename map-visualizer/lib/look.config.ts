/**
 * Single source of truth for all visual presentation parameters ("Drowned Borderland").
 *
 * Components read from this config (via getLookConfig / useLookConfig); the ?tune=1
 * live panel writes runtime overrides here. No hardcoded look numbers elsewhere.
 */

export type DeepPartial<T> = {
  [K in keyof T]?: T[K] extends readonly unknown[]
    ? T[K]
    : T[K] extends object
      ? DeepPartial<T[K]>
      : T[K];
};

export type ToneMappingChoice = "AGX" | "ACES_FILMIC";
export type AmbientProfileId =
  | "blackmarsh-dusk"
  | "interior-dim"
  | "night"
  | "blackmarsh-rain";

export type UiPanelThemeId = "smoked-vellum" | "borderland-stone";

export interface LookConfig {
  palette: {
    peat: string;
    wetEarth: string;
    mud: string;
    dryMud: string;
    stoneDark: string;
    stone: string;
    moss: string;
    deadGrass: string;
    reed: string;
    water: string;
    edgeVoid: string;
    selection: string;
    movement: string;
    threat: string;
    bloodFresh: string;
    bloodDried: string;
    ichor: string;
    heal: string;
    torch: string;
    ember: string;
    partyHurt: string;
    panel: string;
    panelBorder: string;
    panelHighlight: string;
    textPrimary: string;
    textSecondary: string;
    textDisabled: string;
    outline: string;
  };
  damageType: {
    radiant: string;
    fire: string;
    cold: string;
    necrotic: string;
    psychic: string;
    lightning: string;
    acid: string;
    force: string;
    poison: string;
    thunder: string;
    neutral: string;
  };
  renderer: {
    toneMapping: ToneMappingChoice;
    exposure: number;
    dprMax: number;
  };
  light: {
    key: {
      color: string;
      intensity: number;
      azimuthDeg: number;
      elevationDeg: number;
      shadowMapSize: number;
      shadowBias: number;
      shadowNormalBias: number;
    };
    hemi: {
      sky: string;
      ground: string;
      intensity: number;
    };
    torch: {
      color: string;
      intensity: number;
      distanceTiles: number;
      decay: number;
      flickerAmount: number;
      flickerSpeed: number;
      jitterTiles: number;
    };
    maxDynamicLights: number;
    spriteLightFloor: number;
    cloudShadowStrength: number;
    cloudShadowSpeed: number;
  };
  post: {
    ao: {
      enabled: boolean;
      radiusTiles: number;
      intensity: number;
      distanceFalloff: number;
      halfRes: boolean;
    };
    bloom: {
      threshold: number;
      smoothing: number;
      intensity: number;
    };
    grade: {
      saturation: number;
      contrast: number;
      blackLift: number;
      shadowTint: string;
      shadowTintAmt: number;
      highlightTint: string;
      highlightTintAmt: number;
    };
    vignette: {
      offset: number;
      darkness: number;
    };
    grain: {
      opacity: number;
      fps: number;
    };
  };
  ground: {
    marginTiles: number;
    textureRepeatTiles: number;
    borderWarpTiles: number;
    borderBlendTiles: number;
    macroVariation: [number, number];
    propAoOpacity: number;
    puddleRoughness: number;
    scatter: {
      maxHeightTiles: number;
      clearRadiusTiles: number;
      density: number;
    };
    mist: {
      opacity: number;
      heightTiles: number;
    };
    windAmplitudeTiles: number;
    windHz: number;
  };
  overlays: {
    moveOutlineWidthTiles: number;
    moveFillAlpha: number;
    moveEdgeBandTiles: number;
    gridWidthTiles: number;
    gridOpacitySelecting: number;
    gridOpacityCursor: number;
    gridCursorRadiusTiles: number;
    pathWidthTiles: number;
    pathDotSpacingTiles: number;
    selectionRingRadius: {
      small: number;
      large: number;
    };
    selectionPulseSec: number;
    fog: {
      hiddenValue: number;
      hiddenDesat: number;
      hiddenTint: string;
      hiddenMaxBrightness: number;
      edgeSoftnessTiles: number;
      mistOpacity: number;
    };
  };
  units: {
    defaultOrthoZoom: number;
    mediumHeightTiles: number;
    largeHeightFactor: number;
    outlinePx: number;
    outlineAlpha: number;
    teamRimAmount: number;
    blobShadow: {
      small: number;
      large: number;
      opacity: number;
    };
    breatheAmp: number;
    breathePeriodSec: number;
    downed: {
      desat: number;
      darken: number;
      sinkTiles: number;
    };
  };
  juice: {
    lungeTiles: number;
    anticipationTiles: number;
    knockbackTiles: number;
    hitFlashMs: number;
    hitStopMs: number;
    critHitStopMs: number;
    shake: {
      hit: number;
      crit: number;
      bigSpell: number;
      maxOffsetPx: number;
      decayPerSec: number;
    };
    numbers: {
      sizePx: number;
      critSizePx: number;
      risePx: number;
      durationMs: number;
      fadeMs: number;
      jitterPx: number;
    };
    decals: {
      max: number;
      bloodDryingSec: number;
      frostFadeSec: number;
    };
    camera: {
      panMs: number;
      safeAreaFraction: number;
      critZoom: number;
      rotateMs: number;
    };
    particles: {
      ambientCount: number;
      emberRate: number;
    };
  };
  // Phase 6 Painted-CRPG UI chrome & surface pattern tokens
  ui: {
    panelStyle: UiPanelThemeId;
    panelOpacity: number;
    grainOpacity: number;
    scrimOpacity: number;
  };
  // Reserved Phase 7 & 8 configuration blocks
  audio: {
    masterVolume: number;
    sfxVolume: number;
    ambienceVolume: number;
    muted: boolean;
  };
  weather: {
    rainIntensity: number;
    rippleStrength: number;
    wetnessBoost: number;
  };
  water: {
    rippleSpeed: number;
    reflectivity: number;
  };
  spriteNormals: {
    enabled: boolean;
    strength: number;
  };
}

export const LOOK: LookConfig = {
  palette: {
    peat: "#16130F",
    wetEarth: "#2A231C",
    mud: "#3E3328",
    dryMud: "#5A4A39",
    stoneDark: "#3F3D39",
    stone: "#66625A",
    moss: "#39402E",
    deadGrass: "#5D6043",
    reed: "#8A7F57",
    water: "#1E2A2C",
    edgeVoid: "#0E0D0C",
    selection: "#C9A24A",
    movement: "#A9C2CC",
    threat: "#B8492F",
    bloodFresh: "#7E1A12",
    bloodDried: "#4A120D",
    ichor: "#4F5A2A",
    heal: "#8DB07A",
    torch: "#E08A3C",
    ember: "#FF6A1A",
    partyHurt: "#D0503A",
    panel: "#15120F",
    panelBorder: "#3A3128",
    panelHighlight: "#5A4A38",
    textPrimary: "#D9CDB1",
    textSecondary: "#9C8F76",
    textDisabled: "#5F5647",
    outline: "#0D0B0A",
  },
  damageType: {
    radiant: "#F0D27A",
    fire: "#E07A34",
    cold: "#A3C6D3",
    necrotic: "#7FA06A",
    psychic: "#A58BC9",
    lightning: "#C9D8F0",
    acid: "#9BB04A",
    force: "#B9A8E0",
    poison: "#6F8F3A",
    thunder: "#8FA3B8",
    neutral: "#8A8F8C",
  },
  renderer: {
    toneMapping: "AGX",
    exposure: 1.24,
    dprMax: 1.75,
  },
  light: {
    // azimuthDeg calibrated so key light falls from upper-left in default yaw 0
    key: {
      color: "#F5CA94",
      intensity: 4.1,
      azimuthDeg: 255,
      elevationDeg: 38,
      shadowMapSize: 1024,
      shadowBias: -0.0005,
      shadowNormalBias: 0.03,
    },
    hemi: {
      sky: "#7C909E",
      ground: "#3D3831",
      intensity: 1.68,
    },
    torch: {
      color: "#FF9244",
      intensity: 12,
      distanceTiles: 6.5,
      decay: 2,
      flickerAmount: 0.14,
      flickerSpeed: 6,
      jitterTiles: 0.02,
    },
    maxDynamicLights: 8,
    spriteLightFloor: 0.80,
    cloudShadowStrength: 0.12,
    cloudShadowSpeed: 0.035,
  },
  post: {
    ao: {
      enabled: true,
      radiusTiles: 0.55,
      intensity: 1.8,
      distanceFalloff: 0.35,
      halfRes: true,
    },
    bloom: {
      threshold: 0.96,
      smoothing: 0.12,
      intensity: 0.24,
    },
    grade: {
      saturation: 1.04,
      contrast: 0.0,
      blackLift: 0.030,
      shadowTint: "#2D3E46",
      shadowTintAmt: 0.02,
      highlightTint: "#EBC084",
      highlightTintAmt: 0.02,
    },
    vignette: {
      offset: 0.56,
      darkness: 0.16,
    },
    grain: {
      opacity: 0.012,
      fps: 24,
    },
  },
  ground: {
    marginTiles: 6,
    textureRepeatTiles: 2,
    borderWarpTiles: 0.42,
    borderBlendTiles: 0.36,
    macroVariation: [0.85, 1.1],
    propAoOpacity: 0.5,
    puddleRoughness: 0.12,
    scatter: {
      maxHeightTiles: 0.15,
      clearRadiusTiles: 0.35,
      density: 1.0,
    },
    mist: {
      opacity: 0.09,
      heightTiles: 0.14,
    },
    windAmplitudeTiles: 0.02,
    windHz: 0.3,
  },
  overlays: {
    moveOutlineWidthTiles: 0.05,
    moveFillAlpha: 0.06,
    moveEdgeBandTiles: 0.4,
    gridWidthTiles: 0.02,
    gridOpacitySelecting: 0.1,
    gridOpacityCursor: 0.25,
    gridCursorRadiusTiles: 3,
    pathWidthTiles: 0.06,
    pathDotSpacingTiles: 0.5,
    selectionRingRadius: {
      small: 0.45,
      large: 0.95,
    },
    selectionPulseSec: 2,
    fog: {
      hiddenValue: 0.54,
      hiddenDesat: 0.58,
      hiddenTint: "#14181C",
      hiddenMaxBrightness: 0.4,
      edgeSoftnessTiles: 0.35,
      mistOpacity: 0.08,
    },
  },
  units: {
    defaultOrthoZoom: 29,
    mediumHeightTiles: 1.82,
    largeHeightFactor: 1.65,
    outlinePx: 1.0,
    outlineAlpha: 0.9,
    teamRimAmount: 0.15,
    blobShadow: {
      small: 0.4,
      large: 0.9,
      opacity: 0.55,
    },
    breatheAmp: 0.012,
    breathePeriodSec: 3.2,
    downed: {
      desat: 0.6,
      darken: 0.3,
      sinkTiles: 0.03,
    },
  },
  juice: {
    lungeTiles: 0.25,
    anticipationTiles: 0.08,
    knockbackTiles: 0.12,
    hitFlashMs: 120,
    hitStopMs: 70,
    critHitStopMs: 120,
    shake: {
      hit: 0.25,
      crit: 0.5,
      bigSpell: 0.6,
      maxOffsetPx: 6,
      decayPerSec: 1.5,
    },
    numbers: {
      sizePx: 22,
      critSizePx: 32,
      risePx: 30,
      durationMs: 1150,
      fadeMs: 350,
      jitterPx: 8,
    },
    decals: {
      max: 64,
      bloodDryingSec: 10,
      frostFadeSec: 20,
    },
    camera: {
      panMs: 500,
      safeAreaFraction: 0.6,
      critZoom: 0.06,
      rotateMs: 300,
    },
    particles: {
      ambientCount: 80,
      emberRate: 12,
    },
  },
  ui: {
    // Variant C (Smoked Vellum & Leather) for outdoor environments per Sven's Phase 6 review.
    panelStyle: "smoked-vellum",
    panelOpacity: 0.93,
    grainOpacity: 0.19,
    scrimOpacity: 0.68,
  },
  audio: {
    masterVolume: 0.7,
    sfxVolume: 0.8,
    ambienceVolume: 0.35,
    muted: false,
  },
  weather: {
    rainIntensity: 0,
    rippleStrength: 0,
    wetnessBoost: 0,
  },
  water: {
    rippleSpeed: 0.4,
    reflectivity: 0.45,
  },
  spriteNormals: {
    enabled: true,
    strength: 0.65,
  },
};

/** Presentation-only ambient profiles keyed by biome/interior context. */
export const AMBIENT_PROFILES: Record<AmbientProfileId, DeepPartial<LookConfig>> = {
  "blackmarsh-dusk": {},
  "interior-dim": {
    light: {
      key: {
        color: "#E8B980",
        intensity: 1.65,
        elevationDeg: 55,
      },
      hemi: {
        sky: "#52555E",
        ground: "#241D16",
        intensity: 0.72,
      },
      torch: {
        intensity: 16,
      },
      cloudShadowStrength: 0,
    },
    ground: {
      mist: {
        opacity: 0.025,
      },
      windAmplitudeTiles: 0,
    },
    post: {
      vignette: {
        offset: 0.38,
        darkness: 0.5,
      },
    },
    ui: {
      // Variant B (Borderland Stone) for indoor environments per Sven's Phase 6 review.
      panelStyle: "borderland-stone",
      panelOpacity: 0.91,
      grainOpacity: 0.17,
      scrimOpacity: 0.64,
    },
  },
  night: {
    light: {
      key: {
        color: "#7E94B2",
        intensity: 1.45,
        elevationDeg: 44,
      },
      hemi: {
        sky: "#26364D",
        ground: "#11100E",
        intensity: 0.48,
      },
      torch: {
        intensity: 18,
        distanceTiles: 7.5,
      },
      spriteLightFloor: 0.48,
      cloudShadowStrength: 0.08,
    },
    post: {
      grade: {
        blackLift: 0.018,
        shadowTint: "#1C2A3B",
        shadowTintAmt: 0.20,
        highlightTint: "#9CB4D4",
        highlightTintAmt: 0.06,
      },
      vignette: {
        offset: 0.36,
        darkness: 0.48,
      },
    },
  },
  "blackmarsh-rain": {
    light: {
      key: {
        color: "#B9C0C4",
        intensity: 2.05,
        elevationDeg: 45,
      },
      hemi: {
        sky: "#4C5A66",
        ground: "#1C1A17",
        intensity: 0.86,
      },
      spriteLightFloor: 0.62,
      cloudShadowStrength: 0.24,
    },
    ground: {
      puddleRoughness: 0.05,
      mist: {
        opacity: 0.15,
      },
      windAmplitudeTiles: 0.035,
      windHz: 0.55,
    },
    post: {
      grade: {
        saturation: 0.90,
        shadowTint: "#25343E",
        shadowTintAmt: 0.12,
      },
    },
    weather: {
      rainIntensity: 0.78,
      rippleStrength: 0.72,
      wetnessBoost: 0.42,
    },
  },
};

/** Named presets selectable via `?look=<name>` (variants for visual review live here). */
export const LOOK_PRESETS: Record<string, DeepPartial<LookConfig>> = {
  // Preset A (Clear Overcast) promoted to default LOOK per Sven's Milestone 2 review.
  // Phase 6 UI theme locked: Smoked Vellum (outdoor) + Borderland Stone (indoor).
  default: {},
  restrained: {},
  dusk: {
    renderer: { exposure: 1.08 },
    light: {
      key: { intensity: 3.1 },
      hemi: { sky: "#6C7D8C", ground: "#30271E", intensity: 1.15 },
      spriteLightFloor: 0.65,
    },
    post: {
      bloom: { intensity: 0.55, threshold: 0.92 },
      grade: {
        saturation: 0.88,
        contrast: 0.06,
        blackLift: 0.015,
        shadowTintAmt: 0.10,
        highlightTintAmt: 0.09,
      },
      vignette: { offset: 0.42, darkness: 0.42 },
      grain: { opacity: 0.045 },
    },
    overlays: {
      fog: {
        hiddenValue: 0.36,
        hiddenDesat: 0.82,
        mistOpacity: 0.20,
      },
    },
    units: {
      mediumHeightTiles: 1.95,
      outlinePx: 1.5,
    },
  },
  bold: {
    renderer: { exposure: 0.90 },
    light: {
      key: { color: "#E8A660", intensity: 2.35 },
      hemi: { sky: "#2F4052", ground: "#14110E", intensity: 0.65 },
      spriteLightFloor: 0.50,
    },
    post: {
      bloom: { intensity: 0.68, threshold: 0.80 },
      grade: {
        saturation: 0.72,
        contrast: 0.22,
        blackLift: 0.008,
        shadowTint: "#101B29",
        shadowTintAmt: 0.30,
        highlightTint: "#E8AC60",
        highlightTintAmt: 0.26,
      },
      vignette: { offset: 0.28, darkness: 0.66 },
      grain: { opacity: 0.075 },
    },
    overlays: {
      fog: {
        hiddenValue: 0.20,
        hiddenDesat: 0.94,
        mistOpacity: 0.34,
      },
    },
    units: {
      mediumHeightTiles: 2.12,
      outlinePx: 2.2,
    },
  },
};

const OUTDOOR_LOCATION_HINTS = [
  "approach",
  "grounds",
  "yard",
  "village",
  "cemetery",
  "graveyard",
  "exterior",
  "gate",
  "apron_fork",
  "cottage_court",
];

const INTERIOR_LOCATION_HINTS = [
  "crypt",
  "chapel",
  "mill_floor",
  "millers_room",
  "grain_store",
  "loft",
  "undercroft",
  "wheel_",
  "tavern",
  "smithy",
  "shed",
  "herbarium",
  "glasshouse",
  "annex",
  "undercastle",
  "ossuary",
  "gallery",
  "stair",
  "cellar",
  "dungeon",
  "chamber",
];

const INTERIOR_MINE_ROOM_RE = /(?:^|[^a-z0-9])m[1-7](?:$|[^a-z0-9])/;

function matchesInteriorHint(tokens: string): boolean {
  return (
    INTERIOR_LOCATION_HINTS.some((hint) => tokens.includes(hint)) ||
    INTERIOR_MINE_ROOM_RE.test(tokens)
  );
}

/** Presentation-only heuristic mapping arena context to an ambient profile ID. */
export function resolveAmbientProfileId(context?: {
  locationArt?: string | null;
  encounterId?: string | null;
  scenarioId?: string | null;
  hasMeasuredRoom?: boolean;
  search?: string;
}): AmbientProfileId {
  const search =
    context?.search !== undefined
      ? context.search
      : typeof window !== "undefined"
        ? window.location.search
        : "";
  if (search) {
    const param = new URLSearchParams(search).get("profile");
    if (
      param === "blackmarsh-dusk" ||
      param === "interior-dim" ||
      param === "night" ||
      param === "blackmarsh-rain"
    ) {
      return param;
    }
  }
  if (context?.hasMeasuredRoom) return "interior-dim";
  const locationTokens = [context?.locationArt, context?.encounterId]
    .filter((v): v is string => Boolean(v))
    .join(" ")
    .toLowerCase();
  if (locationTokens) {
    if (matchesInteriorHint(locationTokens)) return "interior-dim";
    if (OUTDOOR_LOCATION_HINTS.some((hint) => locationTokens.includes(hint))) {
      return "blackmarsh-dusk";
    }
  }
  const scenarioToken = (context?.scenarioId ?? "").toLowerCase();
  if (scenarioToken && matchesInteriorHint(scenarioToken)) {
    return "interior-dim";
  }
  return "blackmarsh-dusk";
}

export interface ArenaAmbientSource {
  arena_biome?: string | null;
  scenario_id?: string | null;
  support_heights_feet?: Record<string, number> | null;
  world?: {
    location_art?: string | null;
    location_id?: string | null;
    encounter_id?: string | null;
  } | null;
}

/** Single source of truth for indoor vs. outdoor ambient profile (shared by 3D scene & combat UI). */
export function resolveArenaAmbientProfile(
  state?: ArenaAmbientSource | null,
  options?: { campaignLocation?: string | null; search?: string },
): AmbientProfileId {
  if (!state) {
    return resolveAmbientProfileId({
      locationArt: options?.campaignLocation,
      search: options?.search,
    });
  }
  const hasMeasuredRoom =
    state.arena_biome === "interior" ||
    Object.values(state.support_heights_feet ?? {}).some((h) => h > 0);
  return resolveAmbientProfileId({
    locationArt: state.world?.location_art ?? state.world?.location_id ?? options?.campaignLocation,
    encounterId: state.world?.encounter_id,
    scenarioId: state.scenario_id,
    hasMeasuredRoom,
    search: options?.search,
  });
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function deepMergeLook<T>(base: T, ...patches: (DeepPartial<T> | undefined)[]): T {
  let result: unknown = structuredClone(base);
  for (const patch of patches) {
    if (!patch) continue;
    result = mergePair(result, patch);
  }
  return result as T;
}

function mergePair(target: unknown, patch: unknown): unknown {
  if (!isPlainObject(target) || !isPlainObject(patch)) {
    return patch === undefined ? target : structuredClone(patch);
  }
  const next: Record<string, unknown> = { ...target };
  for (const key of Object.keys(patch)) {
    const val = patch[key];
    if (val === undefined) continue;
    next[key] = mergePair(next[key], val);
  }
  return next;
}

/** Read `?look=<name>` from URL query string (returns null if absent/unknown). */
export function readPresetFromSearch(search?: string): string | null {
  const raw =
    search !== undefined
      ? search
      : typeof window !== "undefined"
        ? window.location.search
        : "";
  if (!raw) return null;
  const name = new URLSearchParams(raw).get("look")?.trim();
  return name && name in LOOK_PRESETS ? name : null;
}

// --- Runtime override store (used by ?tune=1 panel & live preview) ---

let runtimeOverrides: DeepPartial<LookConfig> = {};
let runtimePreset: string | null = null;
let runtimeProfileOverride: AmbientProfileId | null = null;
let storeVersion = 0;

const lookListeners = new Set<() => void>();

function notifyLook(): void {
  storeVersion += 1;
  for (const fn of lookListeners) fn();
}

export function subscribeLookConfig(listener: () => void): () => void {
  lookListeners.add(listener);
  return () => {
    lookListeners.delete(listener);
  };
}

export function getLookStoreVersion(): number {
  return storeVersion;
}

export function setLookOverrides(patch: DeepPartial<LookConfig>): void {
  runtimeOverrides = deepMergeLook(runtimeOverrides, patch);
  notifyLook();
}

export function setLookValueByPath(path: string, value: unknown): void {
  const keys = path.split(".");
  const patch: Record<string, unknown> = {};
  let cursor = patch;
  for (let i = 0; i < keys.length - 1; i += 1) {
    const child: Record<string, unknown> = {};
    cursor[keys[i]] = child;
    cursor = child;
  }
  cursor[keys[keys.length - 1]] = value;
  setLookOverrides(patch as DeepPartial<LookConfig>);
}

export function setRuntimePreset(presetName: string | null): void {
  runtimePreset = presetName && presetName in LOOK_PRESETS ? presetName : null;
  notifyLook();
}

export function setRuntimeProfile(profileId: AmbientProfileId | null): void {
  runtimeProfileOverride = profileId;
  notifyLook();
}

export function resetLookOverrides(): void {
  runtimeOverrides = {};
  runtimePreset = null;
  runtimeProfileOverride = null;
  notifyLook();
}

export function getLookOverrides(): DeepPartial<LookConfig> {
  return structuredClone(runtimeOverrides);
}

/** Resolve active LookConfig = LOOK <- ambientProfile <- ?look= preset <- live overrides. */
export function resolveLookConfig(options?: {
  profileId?: AmbientProfileId;
  presetName?: string | null;
  search?: string;
}): LookConfig {
  const activeProfile = runtimeProfileOverride ?? options?.profileId ?? "blackmarsh-dusk";
  const activePreset =
    runtimePreset ?? options?.presetName ?? readPresetFromSearch(options?.search);
  return deepMergeLook(
    LOOK,
    AMBIENT_PROFILES[activeProfile],
    activePreset ? LOOK_PRESETS[activePreset] : undefined,
    runtimeOverrides,
  );
}

/** Serialize current live overrides as a clean TypeScript object for copy-pasting into look.config.ts. */
export function serializeLookOverrides(): string {
  const active = runtimeOverrides;
  if (Object.keys(active).length === 0) {
    return "// No active overrides — using base LOOK defaults.\nexport const LOOK_OVERRIDES = {};";
  }
  return `export const LOOK_OVERRIDES = ${JSON.stringify(active, null, 2)} as const;`;
}
