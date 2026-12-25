"use client";

import { useRef, useState } from "react";

import {
  playCombatImpactSfx,
  playFootstepSfx,
  playMeleeWindupSfx,
  playProjectileLaunchSfx,
  playUiSfx,
  unlockAudioNow,
} from "@/lib/audioEngine";

interface SoundPreset {
  id: string;
  group: "Dwarf vs Goblin" | "Weapons & Defense" | "Spells & Magic" | "Footsteps & Collapses";
  label: string;
  play: (seq: number) => void;
}

const PRESETS: readonly SoundPreset[] = [
  {
    id: "dwarf-hammer-body",
    group: "Dwarf vs Goblin",
    label: "Dwarf Mace → Goblin Body",
    play: (seq) => {
      playMeleeWindupSfx({ attackName: "Mace", damageType: "bludgeoning", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "hit",
          delivery: "melee",
          attackName: "Mace",
          damageType: "bludgeoning",
          unitKind: "goblin_spear",
          defenderArmorCategory: "light",
          seedKey: `st:${seq}`,
        });
      }, 160);
    },
  },
  {
    id: "dwarf-hammer-crit-kill",
    group: "Dwarf vs Goblin",
    label: "Dwarf Mace CRIT + Goblin Fall",
    play: (seq) => {
      playMeleeWindupSfx({ attackName: "Warhammer", damageType: "bludgeoning", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "hit",
          delivery: "melee",
          attackName: "Warhammer",
          damageType: "bludgeoning",
          critical: true,
          downed: true,
          unitKind: "goblin_spear",
          defenderArmorCategory: "light",
          seedKey: `st:${seq}`,
        });
      }, 160);
    },
  },
  {
    id: "spear-hits-dwarf-shield",
    group: "Dwarf vs Goblin",
    label: "Goblin Spear → Dwarf Shield Block",
    play: (seq) => {
      playMeleeWindupSfx({ attackName: "Spear", damageType: "piercing", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "miss",
          delivery: "melee",
          attackName: "Spear",
          damageType: "piercing",
          d20Total: 13,
          targetAc: 14,
          unitKind: "cleric",
          defenderArmorCategory: "medium",
          seedKey: `st:${seq}`,
        });
      }, 140);
    },
  },
  {
    id: "spear-pierces-dwarf",
    group: "Dwarf vs Goblin",
    label: "Goblin Spear → Dwarf Chainmail Hit",
    play: (seq) => {
      playMeleeWindupSfx({ attackName: "Spear", damageType: "piercing", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "hit",
          delivery: "melee",
          attackName: "Spear",
          damageType: "piercing",
          unitKind: "cleric",
          defenderArmorCategory: "medium",
          seedKey: `st:${seq}`,
        });
      }, 140);
    },
  },
  {
    id: "sword-slash-goblin",
    group: "Weapons & Defense",
    label: "Fighter Greatsword → Flesh Slash",
    play: (seq) => {
      playMeleeWindupSfx({ attackName: "Greatsword", damageType: "slashing", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "hit",
          delivery: "melee",
          attackName: "Greatsword",
          damageType: "slashing",
          unitKind: "goblin_spear",
          defenderArmorCategory: "light",
          seedKey: `st:${seq}`,
        });
      }, 160);
    },
  },
  {
    id: "armor-deflect",
    group: "Weapons & Defense",
    label: "Sword → Heavy Armor Deflect",
    play: (seq) => {
      playCombatImpactSfx({
        outcome: "miss",
        delivery: "melee",
        attackName: "Shortsword",
        damageType: "slashing",
        d20Total: 14,
        targetAc: 16,
        unitKind: "fighter",
        defenderArmorCategory: "heavy",
        seedKey: `st:${seq}`,
      });
    },
  },
  {
    id: "arcane-shield-block",
    group: "Weapons & Defense",
    label: "Reaction Shield Spell Deflect",
    play: (seq) => {
      playUiSfx("reaction");
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "miss",
          delivery: "melee",
          attackName: "Spear",
          damageType: "piercing",
          unitKind: "mage",
          defenderConditions: ["shield"],
          seedKey: `st:${seq}`,
        });
      }, 360);
    },
  },
  {
    id: "bow-arrow-hit",
    group: "Weapons & Defense",
    label: "Shortbow Launch → Arrow Pierce",
    play: (seq) => {
      playProjectileLaunchSfx({ style: "missile", attackName: "Shortbow", damageType: "piercing", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "hit",
          delivery: "projectile",
          attackName: "Shortbow",
          damageType: "piercing",
          unitKind: "goblin_spear",
          seedKey: `st:${seq}`,
        });
      }, 280);
    },
  },
  {
    id: "dodge-whiff",
    group: "Weapons & Defense",
    label: "Clean Dodge / Air Whiff",
    play: (seq) => {
      playCombatImpactSfx({
        outcome: "miss",
        delivery: "melee",
        attackName: "Mace",
        damageType: "bludgeoning",
        d20Total: 5,
        targetAc: 14,
        unitKind: "goblin_spear",
        seedKey: `st:${seq}`,
      });
    },
  },
  {
    id: "fire-bolt-hit",
    group: "Spells & Magic",
    label: "Fire Bolt (Launch → Fire Hit)",
    play: (seq) => {
      playProjectileLaunchSfx({ style: "orb", attackName: "Fire Bolt", damageType: "fire", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "hit",
          delivery: "projectile",
          attackName: "Fire Bolt",
          damageType: "fire",
          unitKind: "goblin_spear",
          seedKey: `st:${seq}`,
        });
      }, 340);
    },
  },
  {
    id: "fire-bolt-miss",
    group: "Spells & Magic",
    label: "Fire Bolt (Miss Fizzle)",
    play: (seq) => {
      playProjectileLaunchSfx({ style: "orb", attackName: "Fire Bolt", damageType: "fire", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "miss",
          delivery: "projectile",
          attackName: "Fire Bolt",
          damageType: "fire",
          unitKind: "goblin_spear",
          seedKey: `st:${seq}`,
        });
      }, 340);
    },
  },
  {
    id: "fireball-aoe",
    group: "Spells & Magic",
    label: "Fireball (AoE Detonation)",
    play: (seq) => {
      playProjectileLaunchSfx({ style: "orb", abilityId: "fireball", damageType: "fire", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "hit",
          delivery: "column",
          abilityId: "fireball",
          damageType: "fire",
          isBigSpell: true,
          seedKey: `st:${seq}`,
        });
      }, 320);
    },
  },
  {
    id: "sacred-flame",
    group: "Spells & Magic",
    label: "Sacred Flame / Guiding Bolt (Radiant)",
    play: (seq) => {
      playCombatImpactSfx({
        outcome: "hit",
        delivery: "column",
        abilityId: "sacred_flame",
        damageType: "radiant",
        seedKey: `st:${seq}`,
      });
    },
  },
  {
    id: "ray-of-frost",
    group: "Spells & Magic",
    label: "Ray of Frost (Cold)",
    play: (seq) => {
      playProjectileLaunchSfx({ style: "orb", abilityId: "ray_of_frost", damageType: "cold", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "hit",
          delivery: "projectile",
          abilityId: "ray_of_frost",
          damageType: "cold",
          seedKey: `st:${seq}`,
        });
      }, 320);
    },
  },
  {
    id: "lightning-thunder",
    group: "Spells & Magic",
    label: "Lightning / Thunderwave",
    play: (seq) => {
      playCombatImpactSfx({
        outcome: "hit",
        delivery: "column",
        abilityId: "thunderwave",
        damageType: "thunder",
        seedKey: `st:${seq}`,
      });
    },
  },
  {
    id: "magic-missile",
    group: "Spells & Magic",
    label: "Magic Missile (Force)",
    play: (seq) => {
      playProjectileLaunchSfx({ style: "orb", abilityId: "magic_missile", damageType: "force", seedKey: `st:${seq}` });
      window.setTimeout(() => {
        playCombatImpactSfx({
          outcome: "hit",
          delivery: "projectile",
          abilityId: "magic_missile",
          damageType: "force",
          seedKey: `st:${seq}`,
        });
      }, 240);
    },
  },
  {
    id: "cure-wounds",
    group: "Spells & Magic",
    label: "Cure Wounds (Heal)",
    play: (seq) => {
      playCombatImpactSfx({
        outcome: "hit",
        delivery: "heal",
        abilityId: "cure_wounds",
        heal: 7,
        seedKey: `st:${seq}`,
      });
    },
  },
  {
    id: "bless-buff",
    group: "Spells & Magic",
    label: "Bless / Shield of Faith (Buff)",
    play: (seq) => {
      playCombatImpactSfx({
        outcome: "hit",
        delivery: "buff",
        abilityId: "bless",
        seedKey: `st:${seq}`,
      });
    },
  },
  {
    id: "skeleton-shatter",
    group: "Footsteps & Collapses",
    label: "Mace → Skeleton Bone Shatter",
    play: (seq) => {
      playCombatImpactSfx({
        outcome: "hit",
        delivery: "melee",
        attackName: "Mace",
        damageType: "bludgeoning",
        creatureType: "undead",
        unitKind: "burial_skeleton",
        downed: true,
        seedKey: `st:${seq}`,
      });
    },
  },
  {
    id: "spider-bite",
    group: "Footsteps & Collapses",
    label: "Giant Spider Bite",
    play: (seq) => {
      playCombatImpactSfx({
        outcome: "hit",
        delivery: "melee",
        attackName: "Bite",
        damageType: "piercing",
        unitKind: "elf_rogue",
        seedKey: `st:${seq}`,
      });
    },
  },
  {
    id: "steps-mud",
    group: "Footsteps & Collapses",
    label: "Footsteps: Wet Mud Puddle (×3)",
    play: (seq) => {
      [0, 260, 520].forEach((ms, i) =>
        window.setTimeout(
          () => playFootstepSfx({ surface: "wet_mud", unitKind: "cleric", seedKey: `st:${seq}:${i}` }),
          ms,
        ),
      );
    },
  },
  {
    id: "steps-earth",
    group: "Footsteps & Collapses",
    label: "Footsteps: Earth / Grass (×3)",
    play: (seq) => {
      [0, 260, 520].forEach((ms, i) =>
        window.setTimeout(
          () => playFootstepSfx({ surface: "dead_grass", unitKind: "elf_rogue", seedKey: `st:${seq}:${i}` }),
          ms,
        ),
      );
    },
  },
  {
    id: "steps-stone",
    group: "Footsteps & Collapses",
    label: "Footsteps: Stone + Chainmail (×3)",
    play: (seq) => {
      [0, 260, 520].forEach((ms, i) =>
        window.setTimeout(
          () => playFootstepSfx({ surface: "flagstone", unitKind: "fighter", armorCategory: "heavy", seedKey: `st:${seq}:${i}` }),
          ms,
        ),
      );
    },
  },
];

const GROUPS = [
  "Dwarf vs Goblin",
  "Weapons & Defense",
  "Spells & Magic",
  "Footsteps & Collapses",
] as const;

export function SoundTestDrawer() {
  const seqRef = useRef(0);
  const [lastPlayed, setLastPlayed] = useState<string | null>(null);
  const [collapsed, setCollapsed] = useState(false);

  const trigger = (preset: SoundPreset) => {
    unlockAudioNow();
    seqRef.current += 1;
    setLastPlayed(preset.label);
    preset.play(seqRef.current);
  };

  return (
    <aside
      aria-label="Soundscape audition panel"
      className="fixed right-3 top-14 z-50 w-72 rounded-[2px] border border-[#3A3128] bg-[#15120F]/[0.94] text-xs text-[#D9CDB1] shadow-2xl"
    >
      <div className="flex items-center justify-between border-b border-[#3A3128] px-3 py-2">
        <span className="font-semibold tracking-[0.06em] uppercase text-[#C9A24A]">
          Soundscape Audition
        </span>
        <button
          type="button"
          onClick={() => setCollapsed((v) => !v)}
          className="text-[#9C8F76] hover:text-[#D9CDB1]"
        >
          {collapsed ? "Expand" : "Hide"}
        </button>
      </div>
      {!collapsed ? (
        <div className="max-h-[75vh] space-y-3 overflow-y-auto p-3">
          {lastPlayed ? (
            <div className="rounded-[2px] border border-[#3A3128] bg-[#1E1915] px-2 py-1 text-[11px] text-[#C9A24A]">
              Last: {lastPlayed}
            </div>
          ) : null}
          {GROUPS.map((group) => (
            <div key={group} className="space-y-1">
              <div className="text-[10px] font-semibold tracking-[0.08em] uppercase text-[#9C8F76]">
                {group}
              </div>
              <div className="grid grid-cols-1 gap-1">
                {PRESETS.filter((p) => p.group === group).map((preset) => (
                  <button
                    key={preset.id}
                    type="button"
                    onClick={() => trigger(preset)}
                    className="rounded-[2px] border border-[#3A3128] bg-[#1B1713] px-2 py-1.5 text-left text-[11px] text-[#D9CDB1] transition-colors hover:border-[#C9A24A] hover:bg-[#241E18] active:bg-[#2E261E]"
                  >
                    {preset.label}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      ) : null}
    </aside>
  );
}
