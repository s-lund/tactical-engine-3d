// Would the same blow sound the same as in the browser version?
//   node game-godot/tests/same_sounds.mjs <Godot program>
// Asks the browser's own code (map-visualizer/lib/combatAudioProfile.ts) about 2400 mixed blows, shots, swings and steps, each with many seeds, and lets tests/same_sounds.gd ask Sounds the same.
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const game = resolve(dirname(fileURLToPath(import.meta.url)), ".."), project = resolve(game, "..");
registerHooks({ resolve: (name, context, next) => name.startsWith(".") && !/\.\w+$/.test(name) ? next(name + ".ts", context) : next(name, context) });
const lib = await import(pathToFileURL(join(project, "map-visualizer/lib/combatAudioProfile.ts")).href);
let seed = 5;
const rnd = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 2 ** 32), pick = (a) => a[Math.floor(rnd() * a.length)];
const abilities = ["", "", "", ...new Set([...readFileSync(join(project, "map-visualizer/components/ImpactVfx.tsx"), "utf8").matchAll(/\b([a-z]+(?:_[a-z]+)+)\b/g)].map((m) => m[1])), "bless", "aid", "fireball", "geas", "harm", "hex"];
const damages = [undefined, "slashing", "piercing", "bludgeoning", "fire", "cold", "radiant", "necrotic", "lightning", "thunder", "acid", "poison", "force", "psychic"];
const attacks = ["Longsword", "Greatsword", "Mace", "Warhammer", "Shortbow", "Light Crossbow", "Bite", "Claw", "Slam", "Unarmed Strike", "Quarterstaff", "Dagger", "Torch", "Starry Wisp", "Ray of Frost", "Handaxe", "Sting", "Tail", "Maul"];
const kinds = ["fighter", "paladin", "cleric", "ranger", "druid", "bard", "elf_rogue", "goblin_club_shield", "goblin_boss", "goblin_spear", "skeleton", "skeleton_archer", "zombie", "wolf", "troll", "ogre", "mage"];
const all = (plan) => { const r = new Set(); for (let i = 0; i < 50; i++) r.add(plan(`s${i}`).map((l) => `${l.sampleId} ${l.gain.toFixed(3)} ${(l.delaySec ?? 0).toFixed(3)}`).join(" + ")); return [...r].sort(); };
const cases = [];
for (let i = 0; i < 2400; i++) {
  const kind = pick(kinds), c = { what: pick(["blow", "blow", "blow", "swing", "shot", "step"]), delivery: pick(["melee", "melee", "projectile", "column", "area", "buff", "heal"]), damage: pick(damages), ability: pick(abilities), attack: pick(attacks), hit: rnd() < 0.55, big: rnd() < 0.2, crit: rnd() < 0.2, downed: rnd() < 0.25, heal: rnd() < 0.05 ? 7 : 0,
    d20: rnd() < 0.2 ? null : 2 + Math.floor(rnd() * 22), ac: 10 + Math.floor(rnd() * 10), style: pick(["missile", "orb", "bolt"]), surface: pick(["wet_mud", "flagstone", "dry_grass"]),
    unit: { kind, creature_type: /skeleton|zombie/.test(kind) ? "undead" : pick(["humanoid", "beast"]), armor_category: pick(["heavy", "medium", "light", "none", "unknown", undefined]), conditions: rnd() < 0.1 ? ["shield"] : rnd() < 0.1 ? ["shield_of_faith"] : [], class_kit: pick([undefined, undefined, "fighter", "cleric", "druid", "bard"]) } };
  const p = { delivery: c.delivery, damageType: c.damage, abilityId: c.ability, attackName: c.attack }, u = c.unit;
  c.want = c.what === "swing" ? all((seedKey) => lib.planMeleeWindupAudio({ ...p, seedKey })) : c.what === "shot" ? all((seedKey) => lib.planProjectileLaunchAudio({ ...p, style: c.style, seedKey })) : c.what === "step" ? all((seedKey) => lib.planFootstepAudio({ surface: c.surface, armorCategory: u.armor_category, unitKind: u.kind, seedKey }))
    : all((seedKey) => lib.planCombatImpactAudio({ ...p, outcome: c.hit ? "hit" : "miss", isBigSpell: c.big, critical: c.crit && c.hit, heal: c.heal, downed: c.downed && c.hit, d20Total: c.d20, targetAc: c.ac, creatureType: u.creature_type, unitKind: u.kind, defenderArmorCategory: u.armor_category, defenderConditions: u.conditions, defenderClassKit: u.class_kit, seedKey }));
  cases.push(c);
}
const temp = mkdtempSync(join(tmpdir(), "godot-sounds-")), file = join(temp, "cases.json");
writeFileSync(file, JSON.stringify(cases));
const r = spawnSync(process.argv[2], ["--headless", "--path", game, "--script", "res://tests/same_sounds.gd", "--", "--cases", file], { encoding: "utf8", maxBuffer: 1 << 28 });
if (r.error) throw r.error;
console.log(r.stdout.split("\n").filter((l) => /ok|FAULT|ERROR|browser|godot  |sounds:|at:/.test(l)).join("\n"), r.stderr);
rmSync(temp, { recursive: true, force: true, maxRetries: 5 });
process.exit(r.status);
