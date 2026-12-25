import assert from "node:assert/strict";
import {
  LOOK,
  LOOK_PRESETS,
  getLookOverrides,
  readPresetFromSearch,
  resetLookOverrides,
  resolveAmbientProfileId,
  resolveArenaAmbientProfile,
  resolveLookConfig,
  serializeLookOverrides,
  setLookOverrides,
  setLookValueByPath,
  setRuntimePreset,
  setRuntimeProfile,
} from "./look.config";

resetLookOverrides();

// Base LOOK matches Appendix A defaults.
assert.equal(LOOK.palette.selection, "#C9A24A");
assert.equal(LOOK.palette.movement, "#A9C2CC");
assert.equal(LOOK.palette.threat, "#B8492F");
assert.equal(LOOK.light.maxDynamicLights, 8);
assert.equal(LOOK.renderer.dprMax, 1.75);
assert.equal(LOOK.juice.decals.max, 64);

// Preset selection from query string.
assert.equal(readPresetFromSearch("?look=bold"), "bold");
assert.equal(readPresetFromSearch("?look=restrained"), "restrained");
assert.equal(readPresetFromSearch("?look=nonexistent"), null);

const bold = resolveLookConfig({ search: "?look=bold" });
assert.equal(bold.post.grade.saturation, LOOK_PRESETS.bold.post?.grade?.saturation);
assert.equal(bold.palette.selection, LOOK.palette.selection);

// Ambient profile resolution.
assert.equal(resolveAmbientProfileId({ locationArt: "grounds" }), "blackmarsh-dusk");
assert.equal(resolveAmbientProfileId({ locationArt: "crypt" }), "interior-dim");
assert.equal(resolveAmbientProfileId({ hasMeasuredRoom: true }), "interior-dim");
assert.equal(resolveAmbientProfileId({ search: "?profile=night" }), "night");

const interior = resolveLookConfig({ profileId: "interior-dim" });
assert.equal(interior.light.cloudShadowStrength, 0);
assert.equal(interior.ground.windAmplitudeTiles, 0);
assert.ok(interior.light.key.intensity < LOOK.light.key.intensity);

// Live overrides & serialization.
setLookValueByPath("post.vignette.darkness", 0.72);
setLookOverrides({ light: { spriteLightFloor: 0.62 } });
const overridden = resolveLookConfig();
assert.equal(overridden.post.vignette.darkness, 0.72);
assert.equal(overridden.light.spriteLightFloor, 0.62);
assert.equal(getLookOverrides().post?.vignette?.darkness, 0.72);

const serialized = serializeLookOverrides();
assert.ok(serialized.includes('"darkness": 0.72'));
assert.ok(serialized.includes('"spriteLightFloor": 0.62'));

setRuntimePreset("restrained");
setRuntimeProfile("night");
assert.equal(resolveLookConfig().light.key.color, "#7E94B2");

resetLookOverrides();
assert.deepEqual(getLookOverrides(), {});
assert.equal(resolveLookConfig().post.vignette.darkness, LOOK.post.vignette.darkness);

// Phase 6 UI panel themes: Smoked Vellum (outdoor) + Borderland Stone (indoor).
assert.equal(LOOK.ui.panelStyle, "smoked-vellum");
assert.equal(resolveLookConfig({ profileId: "blackmarsh-dusk" }).ui.panelStyle, "smoked-vellum");
assert.equal(resolveLookConfig({ profileId: "night" }).ui.panelStyle, "smoked-vellum");
assert.equal(resolveLookConfig({ profileId: "blackmarsh-rain" }).ui.panelStyle, "smoked-vellum");
assert.equal(resolveLookConfig({ profileId: "interior-dim" }).ui.panelStyle, "borderland-stone");
assert.equal(
  resolveArenaAmbientProfile({ arena_biome: "marsh", support_heights_feet: {} }),
  "blackmarsh-dusk",
);
assert.equal(
  resolveArenaAmbientProfile({ arena_biome: "interior" }),
  "interior-dim",
);
assert.equal(
  resolveArenaAmbientProfile({ support_heights_feet: { "2,2": 10 } }),
  "interior-dim",
);
assert.equal(
  resolveArenaAmbientProfile({ world: { location_art: "m3" } }),
  "interior-dim",
);
assert.equal(
  resolveArenaAmbientProfile({ scenario_id: "bm15_blackmarsh", world: { location_art: "cottage_court" } }),
  "blackmarsh-dusk",
);
assert.equal(readPresetFromSearch("?look=ui-iron"), null);

// Phase 8 defaults: sprite normal maps enabled, rain/night/water profiles calibrated.
assert.equal(LOOK.spriteNormals.enabled, true);
assert.ok(LOOK.spriteNormals.strength > 0);
const rainCfg = resolveLookConfig({ profileId: "blackmarsh-rain" });
assert.ok(rainCfg.weather.rainIntensity > 0.5);
assert.ok(rainCfg.weather.rippleStrength > 0.5);
assert.ok(rainCfg.weather.wetnessBoost > 0.25);
const nightCfg = resolveLookConfig({ profileId: "night" });
assert.ok(nightCfg.light.torch.intensity > LOOK.light.torch.intensity);
assert.ok(nightCfg.light.spriteLightFloor < LOOK.light.spriteLightFloor);

console.log("look.config tests passed");
