import assert from "node:assert/strict";

import {
  getAudioPrefsSnapshot,
  playCombatImpactSfx,
  playFootstepSfx,
  playProjectileLaunchSfx,
  playUiSfx,
  setAudioMuted,
  setAudioVolumes,
  syncAmbience,
} from "./audioEngine";
import {
  classifyCombatSound,
  inferDefenderArmor,
  inferDefenderShield,
  planCombatImpactAudio,
  planFootstepAudio,
  planMeleeWindupAudio,
  planProjectileLaunchAudio,
} from "./combatAudioProfile";
import {
  resolveCreatureTraceKind,
  resolveDamageTypeColor,
  sampleAttackerChoreography,
  sampleDefenderChoreography,
  sampleWalkStepBobTiles,
} from "./combatChoreography";
import {
  addCameraTrauma,
  clearAllCombatJuice,
  getLiveDecals,
  pruneAndGetFloatingNumbers,
  pushFloatingNumber,
  pushPersistentDecal,
  sampleCameraJuice,
  syncDecalArena,
  triggerCritZoomPunch,
} from "./combatJuice";
import { LOOK } from "./look.config";
import { buildSurfaceGrid, lookupTileSurface } from "./terrainSurface";
import { setReducedMotion, setVisualQAOverride } from "./visualClock";

// 1. Melee attacker choreography: pull back -> lunge -> return.
const pull = sampleAttackerChoreography({
  elapsedSec: 0.06,
  delivery: "melee",
  usePoseSheet: false,
  look: LOOK,
});
assert.ok(pull.alongTiles < 0, "expected anticipation pull-back < 0");

const peak = sampleAttackerChoreography({
  elapsedSec: 0.19,
  delivery: "melee",
  usePoseSheet: false,
  look: LOOK,
});
assert.ok(peak.alongTiles >= LOOK.juice.lungeTiles * 0.9, "expected forward lunge peak");

const settled = sampleAttackerChoreography({
  elapsedSec: 0.5,
  delivery: "melee",
  usePoseSheet: false,
  look: LOOK,
});
assert.equal(settled.alongTiles, 0);

// 2. Defender choreography: 1-frame pure white flash, knockback, miss sidestep, step bob.
const frame1 = sampleDefenderChoreography({
  impactElapsedSec: 0.01,
  outcome: "hit",
  critical: false,
  downed: false,
  sidestepSign: 1,
  usePoseSheet: true,
  look: LOOK,
});
assert.equal(frame1.hitFlash, 1.0);
assert.ok(frame1.alongTiles < 0, "expected knockback away from attacker");

const decayed = sampleDefenderChoreography({
  impactElapsedSec: 0.2,
  outcome: "hit",
  critical: false,
  downed: false,
  sidestepSign: 1,
  usePoseSheet: true,
  look: LOOK,
});
assert.equal(decayed.hitFlash, 0);

const miss = sampleDefenderChoreography({
  impactElapsedSec: 0.08,
  outcome: "miss",
  critical: false,
  downed: false,
  sidestepSign: -1,
  usePoseSheet: false,
  look: LOOK,
});
assert.equal(miss.hitFlash, 0);
assert.ok(miss.perpTiles < 0, "expected perpendicular sidestep on miss");

assert.ok(sampleWalkStepBobTiles(0.5) > 0.035);
assert.equal(sampleWalkStepBobTiles(0), 0);
assert.equal(sampleWalkStepBobTiles(1), 0);

// 3. Creature trace & damage-type color mapping.
assert.equal(resolveCreatureTraceKind("humanoid", "goblin_spear"), "blood");
assert.equal(resolveCreatureTraceKind("undead", "burial_skeleton"), "bone");
assert.equal(resolveCreatureTraceKind("beast", "giant_spider_natural"), "ichor");
assert.equal(resolveCreatureTraceKind("object", "authored_object"), "debris");
assert.equal(resolveCreatureTraceKind("undead", "specter"), "ash");

assert.equal(resolveDamageTypeColor("fire", "fire_bolt", LOOK), LOOK.damageType.fire);
assert.equal(resolveDamageTypeColor("cold", "ray_of_frost", LOOK), LOOK.damageType.cold);
assert.equal(resolveDamageTypeColor("radiant", "sacred_flame", LOOK), LOOK.damageType.radiant);
assert.equal(resolveDamageTypeColor("", "cure_wounds", LOOK), LOOK.palette.heal);

// 4. Camera trauma shake + crit punch obey visualQA & Reduce Motion and decay cleanly.
clearAllCombatJuice();
setVisualQAOverride(false);
setReducedMotion(false);

addCameraTrauma(0.6);
triggerCritZoomPunch(LOOK);
const active = sampleCameraJuice(0.05, LOOK);
assert.ok(active.zoomMultiplier > 1.0, "expected crit zoom punch-in");
assert.ok(
  Math.abs(active.offsetPxX) <= LOOK.juice.shake.maxOffsetPx &&
    Math.abs(active.offsetPxY) <= LOOK.juice.shake.maxOffsetPx,
);

let end = active;
for (let i = 0; i < 40; i += 1) {
  end = sampleCameraJuice(0.05, LOOK);
}
assert.equal(end.offsetPxX, 0);
assert.equal(end.offsetPxY, 0);
assert.equal(end.zoomMultiplier, 1);

setVisualQAOverride(true);
addCameraTrauma(1.0);
triggerCritZoomPunch(LOOK);
const qaSample = sampleCameraJuice(0.016, LOOK);
assert.deepEqual(qaSample, { offsetPxX: 0, offsetPxY: 0, zoomMultiplier: 1 });
setVisualQAOverride(null);

// 5. Persistent decals enforce FIFO cap and reset cleanly on arena switch.
clearAllCombatJuice();
syncDecalArena("arena-a");
for (let i = 0; i < 70; i += 1) {
  pushPersistentDecal(
    {
      id: `d-${i}`,
      x: i,
      z: 0,
      tileX: i % 10,
      tileY: 0,
      kind: "blood",
      radiusTiles: 0.6,
      rotationRad: 0,
      variant: 0,
      settled: false,
      growMs: 0,
    },
    64,
  );
}
assert.equal(getLiveDecals().length, 64);
assert.equal(getLiveDecals()[0].id, "d-6");

syncDecalArena("arena-b");
assert.equal(getLiveDecals().length, 0);

// 6. Deterministic terrain surface classification.
const grid = buildSurfaceGrid({
  width: 6,
  height: 6,
  isInterior: false,
  water: [{ x: 2, y: 2 }],
  elevation: [{ x: 4, y: 4 }],
  difficult: [],
  voidTiles: [],
  units: [],
});
assert.equal(lookupTileSurface(grid.surfaceIds, 6, 6, 2, 2), "wet_mud");
assert.equal(lookupTileSurface(grid.surfaceIds, 6, 6, 4, 4), "flagstone");

const interior = buildSurfaceGrid({
  width: 6,
  height: 6,
  isInterior: true,
  water: [],
  elevation: [],
  difficult: [],
  voidTiles: [],
  units: [],
});
assert.equal(lookupTileSurface(interior.surfaceIds, 6, 6, 1, 1), "flagstone");

// 7. Audio engine degrades gracefully without browser AudioContext & honors mute/volumes.
setVisualQAOverride(true);
playCombatImpactSfx({ outcome: "hit", damageType: "fire", critical: true, seedKey: "t1" });
playProjectileLaunchSfx({ style: "orb", damageType: "fire", seedKey: "t2" });
playFootstepSfx({ surface: "wet_mud", seedKey: "t3" });
playUiSfx("reaction");
syncAmbience("blackmarsh-dusk", true, true);

setAudioMuted(true);
assert.equal(getAudioPrefsSnapshot().muted, true);
setAudioVolumes({ masterVolume: 0.5, sfxVolume: 0.6, ambienceVolume: 0.25 });
assert.equal(getAudioPrefsSnapshot().masterVolume, 0.5);
assert.equal(getAudioPrefsSnapshot().sfxVolume, 0.6);
assert.equal(getAudioPrefsSnapshot().ambienceVolume, 0.25);
setAudioMuted(false);
setVisualQAOverride(null);

// 8. Floating numbers preserve full screen duration until stamped on first rendered frame.
clearAllCombatJuice();
setVisualQAOverride(false);
pushFloatingNumber({
  id: "num:regression:1",
  text: "13!",
  worldX: 0,
  worldY: 1.8,
  worldZ: 0,
  color: LOOK.palette.selection,
  critical: true,
  kind: "damage",
  durationMs: 900,
  fadeMs: 300,
  risePx: 30,
  jitterPx: 8,
  seedKey: "reg1",
});
const unstamped = pruneAndGetFloatingNumbers(false);
assert.equal(unstamped.length, 1);
assert.equal(unstamped[0].firstRenderedAtMs, null);
const stamped = pruneAndGetFloatingNumbers(true);
assert.equal(stamped.length, 1);
assert.ok(stamped[0].firstRenderedAtMs != null, "expected firstRenderedAtMs stamped on first paint");
setVisualQAOverride(null);

// 9. Material-aware & spell-aware Foley routing (Dwarf vs. Goblin, Fire Bolt, Shield blocks, Steps).
assert.equal(inferDefenderShield({ unitKind: "cleric" }), "metal");
assert.equal(inferDefenderShield({ unitKind: "goblin_club_shield" }), "wood");
assert.equal(inferDefenderShield({ unitKind: "mage", conditions: ["shield"] }), "arcane");
assert.equal(inferDefenderArmor({ unitKind: "cleric" }), "medium");
assert.equal(inferDefenderArmor({ unitKind: "goblin_spear" }), "light");

// Dwarf Cleric Mace hitting Goblin body -> heavy blunt body impact (never dagger whoosh / metal clash).
const dwarfMaceHit = planCombatImpactAudio({
  outcome: "hit",
  delivery: "melee",
  attackName: "Mace",
  damageType: "bludgeoning",
  unitKind: "goblin_spear",
  seedKey: "dwarf-mace",
});
assert.ok(
  dwarfMaceHit.some((l) => l.sampleId === "hit_blunt_1" || l.sampleId === "hit_blunt_2"),
  `expected blunt body sample, got ${dwarfMaceHit.map((l) => l.sampleId).join(",")}`,
);

// Goblin Spear missing Dwarf Cleric -> solid oak + iron-boss shield block!
const spearShieldBlock = planCombatImpactAudio({
  outcome: "miss",
  delivery: "melee",
  attackName: "Spear",
  damageType: "piercing",
  d20Total: 13,
  targetAc: 14,
  unitKind: "cleric",
  seedKey: "spear-shield",
});
assert.ok(
  spearShieldBlock.some((l) => l.sampleId === "shield_block_1" || l.sampleId === "shield_block_2"),
  "expected oak shield block layer",
);
assert.ok(
  spearShieldBlock.some((l) => l.sampleId === "shield_metal"),
  "expected iron shield rim layer on Dwarf Cleric",
);

// Goblin Spear hitting Dwarf Cleric -> piercing armor puncture + flesh layer.
const spearPiercesDwarf = planCombatImpactAudio({
  outcome: "hit",
  delivery: "melee",
  attackName: "Spear",
  damageType: "piercing",
  unitKind: "cleric",
  seedKey: "spear-hit-dwarf",
});
assert.equal(spearPiercesDwarf[0].sampleId, "hit_pierce_armor");

// Fire Bolt launch, hit, miss (NEVER sword-on-armor miss!), and Fireball AoE.
const fbLaunch = planProjectileLaunchAudio({
  style: "orb",
  attackName: "Fire Bolt",
  damageType: "fire",
  seedKey: "fb-launch",
});
assert.equal(fbLaunch[0].sampleId, "spell_fire_cast");

const fbHit = planCombatImpactAudio({
  outcome: "hit",
  delivery: "projectile",
  attackName: "Fire Bolt",
  damageType: "fire",
  unitKind: "goblin_spear",
  seedKey: "fb-hit",
});
assert.equal(fbHit[0].sampleId, "spell_fire_hit");

const fbMiss = planCombatImpactAudio({
  outcome: "miss",
  delivery: "projectile",
  attackName: "Fire Bolt",
  damageType: "fire",
  unitKind: "goblin_spear",
  seedKey: "fb-miss",
});
assert.equal(fbMiss[0].sampleId, "spell_fire_cast");

const fireballBoom = planCombatImpactAudio({
  outcome: "hit",
  delivery: "column",
  abilityId: "fireball",
  damageType: "fire",
  isBigSpell: true,
  seedKey: "fireball-aoe",
});
assert.equal(fireballBoom[0].sampleId, "spell_fireball_boom");

// Sacred Flame routes to radiant (not fire) even though its name contains "flame".
assert.equal(classifyCombatSound({ abilityId: "sacred_flame", damageType: "radiant" }), "radiant");

// Melee windup pitches heavy weapons lower than spears.
const maceWindup = planMeleeWindupAudio({ attackName: "Mace", damageType: "bludgeoning", seedKey: "w1" });
const spearWindup = planMeleeWindupAudio({ attackName: "Spear", damageType: "piercing", seedKey: "w1" });
assert.ok(maceWindup[0].rate < spearWindup[0].rate);

// Real Foley footsteps by terrain surface.
assert.ok(planFootstepAudio({ surface: "wet_mud", seedKey: "s1" })[0].sampleId.startsWith("step_mud_"));
assert.ok(planFootstepAudio({ surface: "flagstone", seedKey: "s1" })[0].sampleId.startsWith("step_stone_"));
assert.ok(planFootstepAudio({ surface: "dead_grass", seedKey: "s1" })[0].sampleId.startsWith("step_earth_"));

// 10. C5 expanded audio routing: L4-L6 spells, Warlock, Monk, and Species abilities.
assert.equal(classifyCombatSound({ abilityId: "eldritch_blast", damageType: "force" }), "force");
assert.equal(classifyCombatSound({ abilityId: "hellish_rebuke", damageType: "fire" }), "fire");
assert.equal(classifyCombatSound({ abilityId: "hex", damageType: "necrotic" }), "necrotic");
assert.equal(classifyCombatSound({ abilityId: "phantasmal_force", damageType: "psychic" }), "force");
assert.equal(classifyCombatSound({ abilityId: "cone_of_cold", damageType: "cold" }), "cold");
assert.equal(classifyCombatSound({ abilityId: "chain_lightning", damageType: "lightning" }), "lightning");
assert.equal(classifyCombatSound({ abilityId: "flame_strike", damageType: "fire", isBigSpell: true }), "fireball");
assert.equal(classifyCombatSound({ abilityId: "sunbeam", damageType: "radiant" }), "radiant");
assert.equal(classifyCombatSound({ abilityId: "flurry_of_blows", damageType: "bludgeoning" }), "blunt");
assert.equal(classifyCombatSound({ abilityId: "large_form", delivery: "buff" }), "buff");
assert.equal(classifyCombatSound({ abilityId: "storms_thunder", damageType: "thunder" }), "lightning");

// 11. Multi-hit playback on a single target (Flurry of Blows / Eldritch Blast) keeps unique IDs and stacks vertically.
clearAllCombatJuice();
setVisualQAOverride(false);
for (let i = 0; i < 3; i += 1) {
  pushFloatingNumber({
    id: `num:99:${i}:spear-1:dmg`,
    text: `${6 + i * 3}`,
    worldX: 2.0,
    worldY: 1.78,
    worldZ: 3.0,
    color: LOOK.palette.textPrimary,
    critical: false,
    kind: "damage",
    durationMs: 1200,
    fadeMs: 280,
    risePx: 42,
    jitterPx: 14,
    seedKey: `99:${i}:spear-1:dmg`,
  });
}
const multiHitNums = pruneAndGetFloatingNumbers();
assert.equal(multiHitNums.length, 3);
assert.equal(new Set(multiHitNums.map((n) => n.id)).size, 3);
assert.deepEqual(
  multiHitNums.map((n) => n.stackIndex),
  [0, 1, 2],
);
clearAllCombatJuice();
