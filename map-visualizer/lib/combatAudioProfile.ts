/**
 * Pure, deterministic, material-aware & spell-aware combat audio router (Phase 7).
 *
 * Maps backend CombatPlayback + Unit gear/archetype metadata into layered real-Foley
 * sample cues so:
 * - Warhammer/Mace/Club hits sound like heavy blunt impacts on flesh/bone.
 * - Spear/Dagger/Arrow hits sound like crisp piercing strikes (flesh vs. chainmail).
 * - Sword/Axe hits sound like steel cutting flesh or chainmail.
 * - Misses distinguish Shield Blocks (oak + iron boss), Arcane Shield Spell blocks,
 *   Metal Armor deflects, Clean Dodge air-whooshes, and Spell fizzles.
 * - Fire Bolt, Fireball, Radiant, Cold, Lightning, Necrotic, Acid, Force, Heal, and Buff
 *   each use curated real-Foley fantasy magic recordings instead of raw oscillators.
 */

import { pickSeeded, seededFloat } from "./seededRandom";
import type { TerrainSurfaceId } from "./terrainSurface";
import type { CombatDelivery, CombatOutcome, ProjectileStyle } from "./types";

export const SFX_SAMPLE_URLS = {
  // Legacy / existing metallic clashes & armor deflects (kept + augmented)
  hit: "/sfx/hit.wav?v=3",
  hit_2: "/sfx/hit_2.wav?v=3",
  miss: "/sfx/miss.wav?v=3",
  miss_2: "/sfx/miss_2.wav?v=3",
  weapon_unsheathe: "/sfx/weapon_unsheathe.wav?v=3",
  blunt_shield_impact: "/sfx/blunt_shield_impact.wav?v=3",

  // Weapon swings & clean dodge whiffs
  miss_whoosh: "/sfx/miss_whoosh.wav?v=3",
  bow_release: "/sfx/bow_release.wav?v=3",

  // Physical impacts by weapon damage type & target material
  hit_blunt_1: "/sfx/hit_blunt_1.wav?v=3",
  hit_blunt_2: "/sfx/hit_blunt_2.wav?v=3",
  hit_blunt_heavy: "/sfx/hit_blunt_heavy.wav?v=3",
  hit_pierce_1: "/sfx/hit_pierce_1.wav?v=3",
  hit_pierce_armor: "/sfx/hit_pierce_armor.wav?v=3",
  hit_slash_1: "/sfx/hit_slash_1.wav?v=3",
  hit_slash_2: "/sfx/hit_slash_2.wav?v=3",
  hit_slash_armor: "/sfx/hit_slash_armor.wav?v=3",
  hit_bite: "/sfx/hit_bite.wav?v=3",
  hit_bone: "/sfx/hit_bone.wav?v=3",

  // Material-aware defense (wood shield, iron shield/plate, chainmail, arcane Shield spell)
  shield_block_1: "/sfx/shield_block_1.wav?v=3",
  shield_block_2: "/sfx/shield_block_2.wav?v=3",
  shield_metal: "/sfx/shield_metal.wav?v=3",
  armor_deflect: "/sfx/armor_deflect.wav?v=3",
  shield_arcane: "/sfx/shield_arcane.wav?v=3",

  // Elemental & fantasy magic Foley
  spell_fire_cast: "/sfx/spell_fire_cast.wav?v=3",
  spell_fire_hit: "/sfx/spell_fire_hit.wav?v=3",
  spell_fireball_boom: "/sfx/spell_fireball_boom.wav?v=3",
  spell_arcane_cast: "/sfx/spell_arcane_cast.wav?v=3",
  spell_radiant: "/sfx/spell_radiant.wav?v=3",
  spell_cold: "/sfx/spell_cold.wav?v=3",
  spell_cold_shard: "/sfx/spell_cold_shard.wav?v=3",
  spell_lightning: "/sfx/spell_lightning.wav?v=3",
  spell_heal: "/sfx/spell_heal.wav?v=3",
  spell_buff: "/sfx/spell_buff.wav?v=3",
  spell_necrotic: "/sfx/spell_necrotic.wav?v=3",
  spell_acid: "/sfx/spell_acid.wav?v=3",

  // Downed collapse & armor movement
  collapse_body: "/sfx/collapse_body.wav?v=3",
  chainmail_step: "/sfx/chainmail_step.wav?v=3",

  // Surface-aware real Foley footsteps
  step_mud_1: "/sfx/step_mud_1.wav?v=3",
  step_mud_2: "/sfx/step_mud_2.wav?v=3",
  step_earth_1: "/sfx/step_earth_1.wav?v=3",
  step_earth_2: "/sfx/step_earth_2.wav?v=3",
  step_stone_1: "/sfx/step_stone_1.wav?v=3",
  step_stone_2: "/sfx/step_stone_2.wav?v=3",
} as const;

export type SfxSampleId = keyof typeof SFX_SAMPLE_URLS;

export interface SamplePlayLayer {
  sampleId: SfxSampleId;
  gain: number;
  rate: number;
  delaySec?: number;
}

export type ArmorSoundTier = "none" | "light" | "medium" | "heavy";
export type ShieldMaterial = "none" | "wood" | "metal" | "arcane";

export type CombatSoundCategory =
  | "fire"
  | "fireball"
  | "radiant"
  | "cold"
  | "lightning"
  | "necrotic"
  | "acid"
  | "force"
  | "heal"
  | "buff"
  | "blunt"
  | "pierce"
  | "slash"
  | "bite";

export interface DefenderAudioMeta {
  unitKind?: string;
  creatureType?: string;
  armorCategory?: string;
  conditions?: readonly string[];
  classKit?: string;
}

export interface CombatImpactAudioParams {
  outcome: CombatOutcome;
  delivery?: CombatDelivery;
  damageType?: string;
  abilityId?: string;
  attackName?: string;
  isBigSpell?: boolean;
  critical?: boolean;
  heal?: number;
  downed?: boolean;
  d20Total?: number | null;
  targetAc?: number | null;
  creatureType?: string;
  unitKind?: string;
  defenderArmorCategory?: string;
  defenderConditions?: readonly string[];
  defenderClassKit?: string;
  panX?: number;
  seedKey: string;
}

export interface ProjectileLaunchAudioParams {
  style: ProjectileStyle;
  damageType?: string;
  abilityId?: string;
  attackName?: string;
  panX?: number;
  seedKey: string;
}

export interface MeleeWindupAudioParams {
  damageType?: string;
  attackName?: string;
  abilityId?: string;
  panX?: number;
  seedKey: string;
}

export interface FootstepAudioParams {
  surface: TerrainSurfaceId;
  armorCategory?: string;
  unitKind?: string;
  panX?: number;
  seedKey: string;
}

const HEAVY_ARMOR_KINDS = new Set(["fighter", "paladin"]);
const MEDIUM_METAL_KINDS = new Set(["cleric", "ranger", "bandit_captain"]);
const LIGHT_ARMOR_KINDS = new Set([
  "elf_rogue",
  "rogue",
  "bard",
  "goblin_spear",
  "goblin_club_shield",
  "goblin_shaman",
  "goblin_archer",
  "goblin_boss",
  "bandit",
  "bandit_short_sword",
  "bandit_crossbow",
  "river_bandit",
  "kessel",
]);

const IRON_SHIELD_KINDS = new Set(["cleric", "paladin"]);
const WOOD_SHIELD_KINDS = new Set(["druid", "goblin_club_shield", "goblin_boss"]);

export function inferDefenderArmor(meta: DefenderAudioMeta): ArmorSoundTier {
  const cat = (meta.armorCategory ?? "").trim().toLowerCase();
  if (cat === "heavy" || cat === "medium" || cat === "light" || cat === "none") {
    return cat;
  }
  const kind = (meta.unitKind ?? "").trim().toLowerCase();
  const kit = (meta.classKit ?? "").trim().toLowerCase();
  if (HEAVY_ARMOR_KINDS.has(kind) || kit === "fighter" || kit === "paladin") return "heavy";
  if (MEDIUM_METAL_KINDS.has(kind) || kit === "cleric") return "medium";
  if (LIGHT_ARMOR_KINDS.has(kind) || kit === "rogue" || kit === "bard" || kit === "druid") return "light";
  return "none";
}

export function inferDefenderShield(meta: DefenderAudioMeta): ShieldMaterial {
  const conds = meta.conditions ?? [];
  if (conds.includes("shield")) return "arcane";
  const kind = (meta.unitKind ?? "").trim().toLowerCase();
  const kit = (meta.classKit ?? "").trim().toLowerCase();
  if (IRON_SHIELD_KINDS.has(kind) || kit === "cleric" || kit === "paladin") return "metal";
  if (WOOD_SHIELD_KINDS.has(kind) || kind.includes("shield") || kit === "druid") return "wood";
  if (conds.includes("shield_of_faith")) return "arcane";
  return "none";
}

export function isUndeadSkeleton(creatureType?: string, unitKind?: string): boolean {
  const ct = (creatureType ?? "").trim().toLowerCase();
  const uk = (unitKind ?? "").trim().toLowerCase();
  return ct === "undead" && (uk.includes("skeleton") || uk === "");
}

export function classifyCombatSound(params: {
  delivery?: CombatDelivery;
  damageType?: string;
  abilityId?: string;
  attackName?: string;
  heal?: number;
  isBigSpell?: boolean;
}): CombatSoundCategory {
  if ((params.heal ?? 0) > 0 || params.delivery === "heal") return "heal";

  const dt = (params.damageType ?? "").trim().toLowerCase();
  const id = (params.abilityId ?? "").trim().toLowerCase();
  const atk = (params.attackName ?? "").trim().toLowerCase();
  const magicHint = `${dt} ${id} ${atk}`;

  // Check explicit elemental / magical damage types first (radiant before fire so Sacred Flame shines).
  if (
    dt.includes("radiant") ||
    id.includes("sacred") ||
    id.includes("guiding") ||
    id.includes("spirit_guardians") ||
    id.includes("sunbeam") ||
    id.includes("sunburst") ||
    id.includes("holy_nimbus") ||
    id.includes("guardian_of_faith") ||
    id.includes("abjure_foes") ||
    atk.includes("starry wisp")
  ) {
    return "radiant";
  }
  if (
    id === "fireball" ||
    id === "flame_strike" ||
    id === "wall_of_fire" ||
    id === "fire_storm" ||
    id === "meteor_swarm" ||
    (params.isBigSpell && (dt.includes("fire") || magicHint.includes("fire")))
  ) {
    return "fireball";
  }
  if (
    dt.includes("fire") ||
    id.includes("fire") ||
    id.includes("flame") ||
    id.includes("burning") ||
    id.includes("hellish_rebuke") ||
    atk.includes("fire") ||
    atk.includes("torch")
  ) {
    return "fire";
  }
  if (
    dt.includes("cold") ||
    id.includes("frost") ||
    id.includes("sleet") ||
    id.includes("ice") ||
    id.includes("cone_of_cold") ||
    id.includes("freezing_sphere") ||
    atk.includes("frost")
  ) {
    return "cold";
  }
  if (
    dt.includes("lightning") ||
    dt.includes("thunder") ||
    id.includes("shock") ||
    id.includes("thunder") ||
    id.includes("shatter") ||
    id.includes("lightning") ||
    id.includes("storms_thunder")
  ) {
    return "lightning";
  }
  if (
    dt.includes("necrotic") ||
    id.includes("chill_touch") ||
    id.includes("toll") ||
    id.includes("vampiric") ||
    id.includes("blight") ||
    id.includes("circle_of_death") ||
    id.includes("finger_of_death") ||
    id.includes("power_word_kill") ||
    id.includes("harm") ||
    id.includes("hex")
  ) {
    return "necrotic";
  }
  if (
    dt.includes("acid") ||
    dt.includes("poison") ||
    id.includes("acid") ||
    id.includes("poison") ||
    id.includes("vitriolic") ||
    id.includes("cloudkill")
  ) {
    return "acid";
  }
  if (
    dt.includes("force") ||
    dt.includes("psychic") ||
    id.includes("magic_missile") ||
    id.includes("eldritch") ||
    id.includes("disintegrate") ||
    id.includes("blade_barrier") ||
    id.includes("phantasmal") ||
    id.includes("geas") ||
    id.includes("eyebite") ||
    id.includes("forcecage") ||
    id.includes("befuddlement") ||
    id.includes("weird") ||
    id.includes("power_word_stun") ||
    id.includes("dominate_monster") ||
    id.includes("hurl_through_hell") ||
    id.includes("quivering_palm") ||
    id.includes("overchannel") ||
    id.includes("wish")
  ) {
    return "force";
  }
  if (
    params.delivery === "buff" ||
    id === "bless" ||
    id === "shield_of_faith" ||
    id === "mage_armor" ||
    id === "heroism" ||
    id === "aid" ||
    id === "large_form" ||
    id === "draconic_flight" ||
    id === "dragon_wings" ||
    id === "stonecunning" ||
    id === "adrenaline_rush" ||
    id === "patient_defense" ||
    id === "step_of_the_wind" ||
    id === "magical_cunning" ||
    id === "pact_of_the_blade" ||
    id === "fiendish_resilience" ||
    id === "foresight" ||
    id === "etherealness" ||
    id === "superior_defense" ||
    id === "natures_veil" ||
    id === "natures_sanctuary" ||
    id === "nature_magician" ||
    id === "merge_with_shadows" ||
    id === "stroke_of_luck" ||
    id === "blink_steps"
  ) {
    return "buff";
  }

  // Physical weapons & creature attacks
  if (atk.includes("bite") || atk.includes("fang") || atk.includes("jaws")) {
    return "bite";
  }
  if (
    dt.includes("bludgeon") ||
    id.includes("flurry_of_blows") ||
    id.includes("martial_arts") ||
    atk.includes("mace") ||
    atk.includes("hammer") ||
    atk.includes("maul") ||
    atk.includes("club") ||
    atk.includes("flail") ||
    atk.includes("staff") ||
    atk.includes("slam") ||
    atk.includes("unarmed") ||
    atk.includes("flurry") ||
    atk.includes("martial arts")
  ) {
    return "blunt";
  }
  if (
    dt.includes("pierc") ||
    atk.includes("spear") ||
    atk.includes("dagger") ||
    atk.includes("rapier") ||
    atk.includes("arrow") ||
    atk.includes("bow") ||
    atk.includes("crossbow") ||
    atk.includes("javelin") ||
    atk.includes("pike") ||
    atk.includes("sting")
  ) {
    return "pierce";
  }
  if (
    dt.includes("slash") ||
    atk.includes("sword") ||
    atk.includes("axe") ||
    atk.includes("scimitar") ||
    atk.includes("glaive") ||
    atk.includes("halberd") ||
    atk.includes("sickle") ||
    atk.includes("claw") ||
    atk.includes("hatchet")
  ) {
    return "slash";
  }

  if (params.delivery === "projectile" || params.delivery === "column") {
    return "force";
  }
  return "slash";
}

function isSpellCategory(cat: CombatSoundCategory): boolean {
  return (
    cat === "fire" ||
    cat === "fireball" ||
    cat === "radiant" ||
    cat === "cold" ||
    cat === "lightning" ||
    cat === "necrotic" ||
    cat === "acid" ||
    cat === "force" ||
    cat === "heal" ||
    cat === "buff"
  );
}

/** Plan launch audio for projectiles (Fire Bolt roar, bowstring twang, arcane cast, frost shard). */
export function planProjectileLaunchAudio(params: ProjectileLaunchAudioParams): SamplePlayLayer[] {
  const jitter = 0.94 + seededFloat(`launch:${params.seedKey}`) * 0.12;
  if (params.style === "missile") {
    return [{ sampleId: "bow_release", gain: 0.62, rate: jitter }];
  }

  const cat = classifyCombatSound({
    delivery: "projectile",
    damageType: params.damageType,
    abilityId: params.abilityId,
    attackName: params.attackName,
  });

  if (cat === "fire" || cat === "fireball") {
    return [{ sampleId: "spell_fire_cast", gain: 0.72, rate: jitter }];
  }
  if (cat === "cold") {
    return [{ sampleId: "spell_cold_shard", gain: 0.6, rate: jitter * 1.06 }];
  }
  if (cat === "radiant") {
    return [{ sampleId: "spell_arcane_cast", gain: 0.56, rate: jitter * 1.14 }];
  }
  if (cat === "necrotic") {
    return [{ sampleId: "spell_necrotic", gain: 0.42, rate: jitter * 1.16 }];
  }
  return [{ sampleId: "spell_arcane_cast", gain: 0.6, rate: jitter }];
}

/** Plan subtle anticipation whoosh on melee windup (heavy low swing for hammers/greatswords, crisp for spears/daggers). */
export function planMeleeWindupAudio(params: MeleeWindupAudioParams): SamplePlayLayer[] {
  const cat = classifyCombatSound({
    delivery: "melee",
    damageType: params.damageType,
    abilityId: params.abilityId,
    attackName: params.attackName,
  });
  if (isSpellCategory(cat) || cat === "bite") return [];
  const jitter = 0.94 + seededFloat(`windup:${params.seedKey}`) * 0.12;
  const atk = (params.attackName ?? "").toLowerCase();
  const isHeavy =
    cat === "blunt" ||
    atk.includes("great") ||
    atk.includes("maul") ||
    atk.includes("halberd") ||
    atk.includes("hammer") ||
    atk.includes("mace");
  return [
    {
      sampleId: "miss_whoosh",
      gain: isHeavy ? 0.25 : 0.19,
      rate: (isHeavy ? 0.78 : 1.18) * jitter,
    },
  ];
}

/** Plan multi-layered Foley audio for combat impact (hit, miss, block, spell, crit, downed). */
export function planCombatImpactAudio(params: CombatImpactAudioParams): SamplePlayLayer[] {
  const jitter = 0.93 + seededFloat(`imp:${params.seedKey}`) * 0.14;
  const cat = classifyCombatSound({
    delivery: params.delivery,
    damageType: params.damageType,
    abilityId: params.abilityId,
    attackName: params.attackName,
    heal: params.heal,
    isBigSpell: params.isBigSpell,
  });

  const defenderMeta: DefenderAudioMeta = {
    unitKind: params.unitKind,
    creatureType: params.creatureType,
    armorCategory: params.defenderArmorCategory,
    conditions: params.defenderConditions,
    classKit: params.defenderClassKit,
  };
  const shield = inferDefenderShield(defenderMeta);
  const armor = inferDefenderArmor(defenderMeta);
  const layers: SamplePlayLayer[] = [];

  // 1. Heal / Buff
  if (cat === "heal") {
    return [{ sampleId: "spell_heal", gain: 0.68, rate: 0.97 + seededFloat(`h:${params.seedKey}`) * 0.06 }];
  }
  if (cat === "buff") {
    return [{ sampleId: "spell_buff", gain: 0.62, rate: 0.97 + seededFloat(`b:${params.seedKey}`) * 0.06 }];
  }

  // 2. Misses (Shield Block vs. Arcane Shield vs. Metal Armor Deflect vs. Dodge Whiff vs. Spell Fizzle)
  if (params.outcome === "miss") {
    if (shield === "arcane") {
      layers.push({ sampleId: "shield_arcane", gain: 0.68, rate: jitter });
      layers.push({ sampleId: "spell_arcane_cast", gain: 0.28, rate: jitter * 1.18, delaySec: 0.015 });
      return layers;
    }

    if (isSpellCategory(cat)) {
      // Missed spell fizzles with its own element — NEVER a metallic sword-on-armor clang!
      if (cat === "fire" || cat === "fireball") {
        return [{ sampleId: "spell_fire_cast", gain: 0.44, rate: 0.82 * jitter }];
      }
      if (cat === "cold") {
        return [{ sampleId: "spell_cold_shard", gain: 0.42, rate: 0.86 * jitter }];
      }
      if (cat === "radiant") {
        return [{ sampleId: "spell_radiant", gain: 0.34, rate: 0.88 * jitter }];
      }
      if (cat === "necrotic") {
        return [{ sampleId: "spell_necrotic", gain: 0.38, rate: 0.86 * jitter }];
      }
      return [{ sampleId: "spell_arcane_cast", gain: 0.38, rate: 0.82 * jitter }];
    }

    // Physical weapon miss: distinguish shield block vs. armor deflect vs. clean dodge/whiff.
    const wildWhiff =
      params.d20Total != null &&
      params.targetAc != null &&
      params.d20Total <= Math.min(9, params.targetAc - 5);

    if (!wildWhiff && (shield === "metal" || shield === "wood")) {
      // Solid oak/iron shield block ("spear hits shield" / "weapon hits shield")!
      const woodSample = pickSeeded(["shield_block_1", "shield_block_2"] as const, params.seedKey);
      layers.push({
        sampleId: woodSample,
        gain: 0.8,
        rate: (cat === "blunt" ? 0.88 : 1.0) * jitter,
      });
      if (shield === "metal") {
        // Iron-rimmed / metal-bossed shield ring layered tightly over oak impact.
        layers.push({
          sampleId: "shield_metal",
          gain: 0.4,
          rate: (cat === "pierce" ? 1.08 : 0.96) * jitter,
          delaySec: 0.012,
        });
      }
      return layers;
    }

    if (!wildWhiff && (armor === "heavy" || armor === "medium")) {
      const armorSample = pickSeeded(["armor_deflect", "miss", "miss_2"] as const, params.seedKey);
      layers.push({ sampleId: armorSample, gain: 0.62, rate: jitter });
      return layers;
    }

    // Clean dodge / air whiff
    const isHeavy = cat === "blunt" || (params.attackName ?? "").toLowerCase().includes("great");
    layers.push({
      sampleId: "miss_whoosh",
      gain: 0.52,
      rate: (isHeavy ? 0.82 : 1.08) * jitter,
    });
    return layers;
  }

  // 3. Spell Hits
  if (cat === "fireball") {
    layers.push({ sampleId: "spell_fireball_boom", gain: 0.88, rate: 0.96 + seededFloat(`fb:${params.seedKey}`) * 0.08 });
  } else if (cat === "fire") {
    layers.push({ sampleId: "spell_fire_hit", gain: 0.82, rate: jitter });
  } else if (cat === "radiant") {
    layers.push({ sampleId: "spell_radiant", gain: 0.72, rate: jitter });
  } else if (cat === "cold") {
    layers.push({ sampleId: "spell_cold", gain: 0.76, rate: jitter });
  } else if (cat === "lightning") {
    layers.push({ sampleId: "spell_lightning", gain: 0.82, rate: 0.96 + seededFloat(`lt:${params.seedKey}`) * 0.08 });
  } else if (cat === "necrotic") {
    layers.push({ sampleId: "spell_necrotic", gain: 0.72, rate: jitter });
  } else if (cat === "acid") {
    layers.push({ sampleId: "spell_acid", gain: 0.72, rate: jitter });
  } else if (cat === "force") {
    layers.push({ sampleId: "spell_arcane_cast", gain: 0.66, rate: 0.92 * jitter });
    layers.push({ sampleId: "hit_blunt_2", gain: 0.34, rate: 0.88 * jitter, delaySec: 0.015 });
  } else if (cat === "bite") {
    layers.push({ sampleId: "hit_bite", gain: 0.78, rate: jitter });
  } else if (cat === "blunt") {
    // Warhammer / Mace / Club -> heavy meaty crunch on body!
    const atk = (params.attackName ?? "").toLowerCase();
    const isVeryHeavy = Boolean(params.critical) || atk.includes("maul") || atk.includes("warhammer") || atk.includes("slam");
    if (isVeryHeavy) {
      layers.push({ sampleId: "hit_blunt_heavy", gain: 0.84, rate: 0.96 * jitter });
    } else {
      const bluntSample = pickSeeded(["hit_blunt_1", "hit_blunt_2"] as const, params.seedKey);
      layers.push({ sampleId: bluntSample, gain: 0.82, rate: jitter });
    }
    if (armor === "heavy" || armor === "medium") {
      // Heavy blunt denting metal armor
      layers.push({ sampleId: "shield_metal", gain: 0.3, rate: 0.86 * jitter, delaySec: 0.01 });
    }
  } else if (cat === "pierce") {
    // Spear / Dagger / Arrow -> sharp piercing impact (chainmail puncture vs. flesh stab)
    if (armor === "heavy" || armor === "medium") {
      layers.push({ sampleId: "hit_pierce_armor", gain: 0.74, rate: jitter });
      layers.push({ sampleId: "hit_pierce_1", gain: 0.44, rate: 0.95 * jitter, delaySec: 0.015 });
    } else {
      layers.push({ sampleId: "hit_pierce_1", gain: 0.8, rate: jitter });
    }
  } else {
    // Slashing (Greatsword / Longsword / Axe) -> steel cutting flesh or chainmail
    if (armor === "heavy" || armor === "medium") {
      layers.push({ sampleId: "hit_slash_armor", gain: 0.74, rate: jitter });
      layers.push({ sampleId: "hit_slash_1", gain: 0.4, rate: 0.96 * jitter, delaySec: 0.018 });
    } else {
      const slashSample = pickSeeded(["hit_slash_1", "hit_slash_2"] as const, params.seedKey);
      layers.push({ sampleId: slashSample, gain: 0.8, rate: jitter });
    }
  }

  // 4. Target Material / Critical Accents
  const undeadBone = isUndeadSkeleton(params.creatureType, params.unitKind);
  if (undeadBone && !isSpellCategory(cat)) {
    layers.push({ sampleId: "hit_bone", gain: 0.56, rate: jitter, delaySec: 0.02 });
  }
  if (params.critical) {
    if (!isSpellCategory(cat)) {
      layers.push({ sampleId: "hit_blunt_heavy", gain: 0.48, rate: 0.84, delaySec: 0.01 });
      if (!undeadBone) {
        layers.push({ sampleId: "hit_bone", gain: 0.32, rate: 0.94, delaySec: 0.025 });
      }
    } else {
      layers.push({ sampleId: "hit_blunt_heavy", gain: 0.34, rate: 0.78, delaySec: 0.01 });
    }
  }

  // 5. Creature-Aware Downed Collapse
  if (params.downed) {
    if (undeadBone) {
      layers.push({ sampleId: "hit_bone", gain: 0.66, rate: 1.05, delaySec: 0.13 });
      layers.push({ sampleId: "hit_bone", gain: 0.5, rate: 0.82, delaySec: 0.24 });
    } else {
      layers.push({ sampleId: "collapse_body", gain: 0.62, rate: 0.94 + seededFloat(`col:${params.seedKey}`) * 0.12, delaySec: 0.14 });
    }
  }

  return layers;
}

/** Plan real Foley surface-aware footsteps (+ subtle chainmail rustle for medium/heavy armor). */
export function planFootstepAudio(params: FootstepAudioParams): SamplePlayLayer[] {
  const jitter = 0.9 + seededFloat(`step:${params.seedKey}`) * 0.2;
  const layers: SamplePlayLayer[] = [];

  if (params.surface === "wet_mud") {
    const sample = pickSeeded(["step_mud_1", "step_mud_2"] as const, params.seedKey);
    layers.push({ sampleId: sample, gain: 0.34, rate: jitter });
  } else if (params.surface === "flagstone") {
    const sample = pickSeeded(["step_stone_1", "step_stone_2"] as const, params.seedKey);
    layers.push({ sampleId: sample, gain: 0.3, rate: jitter });
  } else {
    const sample = pickSeeded(["step_earth_1", "step_earth_2"] as const, params.seedKey);
    layers.push({ sampleId: sample, gain: 0.26, rate: jitter });
  }

  const armor = inferDefenderArmor({
    armorCategory: params.armorCategory,
    unitKind: params.unitKind,
  });
  if ((armor === "heavy" || armor === "medium") && seededFloat(`mail:${params.seedKey}`) > 0.45) {
    layers.push({ sampleId: "chainmail_step", gain: 0.075, rate: 0.94 + seededFloat(`mr:${params.seedKey}`) * 0.12, delaySec: 0.03 });
  }

  return layers;
}
