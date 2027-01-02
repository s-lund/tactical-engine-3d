import assert from "node:assert/strict";
import {
  documentPageUrl,
  itemIconUrl,
  knownAbilityIcon,
  npcPortraitUrl,
  portraitForKind,
  sheetForKind,
  sheetForProjectile,
} from "./assets";

for (const id of [
  "transport_via_plants",
  "wall_of_ice",
  "word_of_recall",
  "magic_weapon",
  "ray_of_enfeeblement",
  "mind_spike",
  "starry_wisp",
  "blur",
  "barkskin",
  "hold_person",
  "turn_undead",
  "wild_shape",
  "scorching_ray",
  "spiritual_weapon",
  "lesser_restoration",
  "spider_climb",
  "metamagic_empowered",
  "metamagic_seeking",
  "metamagic_subtle",
  "shield",
  "alchemists_fire",
  "oil_flask",
  "grapple",
  "stabilize",
  "lands_aid",
  "wild_companion",
  "find_familiar",
  "goodberry",
  "feather_fall",
  "unseen_servant",
  "help",
  "arcane_sword",
  "conjure_celestial",
  "delayed_blast_fireball",
  "divine_word",
  "etherealness",
  "finger_of_death",
  "fire_storm",
  "forcecage",
  "prismatic_spray",
  "regenerate",
  "resurrection",
  "reverse_gravity",
  "antimagic_field",
  "antipathy_sympathy",
  "befuddlement",
  "dominate_monster",
  "earthquake",
  "glibness",
  "holy_aura",
  "incendiary_cloud",
  "maze",
  "mind_blank",
  "power_word_stun",
  "sunburst",
  "tsunami",
  "foresight",
  "mass_heal",
  "meteor_swarm",
  "power_word_heal",
  "power_word_kill",
  "prismatic_wall",
  "storm_of_vengeance",
  "time_stop",
  "true_resurrection",
  "weird",
  "wish",
  "blink_steps",
  "boon_of_combat_prowess",
  "boon_of_fate",
  "dragon_wings",
  "holy_nimbus",
  "hurl_through_hell",
  "intimidating_presence",
  "merge_with_shadows",
  "nature_magician",
  "natures_sanctuary",
  "natures_veil",
  "overchannel",
  "quivering_palm",
  "stroke_of_luck",
  "superior_defense",
]) {
  const url = knownAbilityIcon(id);
  assert.ok(url && url.includes(`${id}.png`), `expected bound ability icon for ${id}, got ${url}`);
}

for (const [asset, needle] of [
  ["fireball", "fireball_spritesheet_1024x256.png"],
  ["lightning_bolt", "lightning_bolt_spritesheet_1024x256.png"],
  ["arrow", "arrow_spritesheet_2048x256.png"],
  ["crossbow_bolt", "crossbow_bolt_spritesheet_2048x256.png"],
]) {
  assert.ok(
    sheetForProjectile(asset).includes(needle),
    `expected projectile ${asset} to resolve to ${needle}`,
  );
}

for (const kind of [
  "giant_sea_serpent",
  "crystalline_skeleton",
  "azure_king",
  "sapphire_enchantress",
  "otherworldly_steed",
  "draconic_spirit",
  "dwarf_paladin",
  "monk",
  "bard",
  "sorcerer",
  "woodland_druid",
  "centaur_trooper",
  "hippogriff",
  "griffon",
  "roc",
  "red_dragon",
  "gargoyle",
  "wizard_of_the_isle",
  "cee_three",
  "wyvern",
  "chimera",
  "manticore",
  "naomi",
  "dryad",
] as const) {
  assert.ok(sheetForKind(kind, "idle").includes(`${kind}_spritesheet_2048x256.png`));
  assert.ok(sheetForKind(kind, "attack").includes(`${kind}_attack_spritesheet_2048x256.png`));
  assert.ok(sheetForKind(kind, "defend").includes(`${kind}_defend_spritesheet_2048x256.png`));
  assert.ok(sheetForKind(kind, "hit").includes(`${kind}_hit_spritesheet_2048x256.png`));
  assert.ok(portraitForKind(kind)?.includes(`${kind}_portrait.png`));
}
assert.ok(portraitForKind("river_bandit")?.includes("river_bandit_portrait.png"));
assert.ok(npcPortraitUrl("Archon Devers")?.includes("archon_devers_portrait.png"));
for (const [npc, slug] of [
  ["Duke Caedwine", "duke_caedwine_portrait.png"],
  ["Lord Octa", "lord_octa_portrait.png"],
  ["Farmer Egbert", "farmer_egbert_portrait.png"],
  ["Lord Varxis", "lord_varxis_portrait.png"],
  ["Lord Ingwold", "lord_ingwold_portrait.png"],
] as const) {
  assert.ok(npcPortraitUrl(npc)?.includes(slug), `expected Ostrobard NPC portrait for ${npc}`);
}
assert.ok(itemIconUrl("item.silver_sixty")?.includes("silver_sixty.png"));
assert.ok(documentPageUrl("burial_ledger")?.includes("burial_ledger_page.png"));

assert.equal(knownAbilityIcon(""), null);
assert.equal(knownAbilityIcon("nonexistent_status_tag"), null);
