# Blackmarsh — Dragon Alliances and the Mountain (L10–12) — X2 Quantitative Balance Review

Date: 2026-12-25  
Harness: `engine-backend/adventure/dragon_mountain_balance.py` (`seed = 2105`, `100` trials × `32` cells = **`3,200` deterministic trials**)  
Verification suite: `engine-backend/tests/test_dragon_mountain_x2_balance.py`  
Rules authority: **Only** `rules/SRD_CC_v5.2.pdf` (verbatim attribution in `NOTICE`). **Zero downscaling** of unmodified SRD 5.2 monsters.

---

## 1. Party Compositions Evaluated (L10–L12)

1. **`canonical_quartet`** — Champion Fighter, Draconic Sorcerer (native Fire Resistance), Life Cleric, Thief Rogue.
2. **`no_cleric_rangers`** — Berserker Barbarian, Hunter Ranger, Evoker Wizard, Open Hand Monk (limited in-combat healing).
3. **`paladin_aura`** — Devotion Paladin, Fiend Warlock (Fire Resistance), Lore Bard, Land Druid (high saves).
4. **`dragonbane_ranged`** — Heavy-ranged Dragonbane specialists (Fighter, Ranger, Cleric, Rogue with elevated ranged accuracy).

---

## 2. Simulated Outcomes (3,200 Trials, Seed 2105)

| Scenario (Unmodified SRD 5.2 / X1 Stats) | Level | Prep | Win Rate (4-Comp Range) | TPK Rate (Range) | Mean Rounds | Mean Hero Downs | Design Assessment |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `1902` Abandoned Silver Mines (`Wyvern` CR 6 + `Manticore` CR 3) | L10 | None | `1.00–1.00` | `0.00` | `2.25–2.60` | `0.13–0.32` | Fair Slice 1 opener; Sting venom & Tail Spikes pressure backliners without TPK spikes. |
| `2105` Outer Gallery (`Young Red Dragon` CR 10, `178 HP`, DC 17 `16d6` Fire Breath) | L10 | Unprepared | `0.99–1.00` | `0.00–0.01` | `2.63–2.94` | `0.26–0.62` | Real breath-weapon pressure; canonical quartet averages `0.62` downs without fire resistance. |
| `2105` Outer Gallery (`Young Red Dragon` CR 10) | L10 | Fire-Res Draught + Anchor-Bolts | `1.00–1.00` | `0.00` | `2.20–2.55` | `0.00–0.18` | Ethanfeld Dragonbane preparation cuts hero downs by `70%–100%` without nerfing the dragon. |
| `1307` Naomi's Island Glade (`Naomi` X1 CR 8 + `3 Dryads` CR 1) | L11 | None | `1.00–1.00` | `0.00` | `2.75–3.17` | `0.36–0.84` | Brisk arcane + fey burst (`0.84` downs on quartet); parley/diplomacy route keeps XP parity. |
| `1309` Mountain Slopes Viz Ledge (`Chimera` CR 6 + `2 Gargoyles` CR 2) | L11 | None | `1.00–1.00` | `0.00` | `2.65–2.95` | `0.03–0.21` | Solid aerial flyer skirmish honoring Gargoyle Flyby & Chimera Ram/Fire Breath. |
| `1309` Wizard's Isle (`Wizard of the Isle` CR 12 + `Cee-Three` CR 7, **Warned Lethal**) | L12 | Prepared | `0.87–1.00` | `0.00–0.13` | `3.67–4.84` | `2.57–4.21` | Brutal attrition via Bound damage-split, +10 HP Regeneration, and Protective Magic (`4.21` downs, `13%` TPK on quartet). Optional defiance only. |
| `2105` Inner Lair (`Dakack` Adult Red Dragon CR 17 in Lair, **Warned Lethal**) | L12 | Fire-Res + Prep | `0.81–0.99` | `0.01–0.19` | `2.75–3.27` | `1.42–2.82` | High-risk Tier-3/4 clash with 4 Legendary Actions & DC 21 Fire Breath (`19%` TPK on quartet even with Fire Resistance). Strictly optional & explicitly warned. |
| `2105` Inner Lair (`Scytheback` Ancient Red Dragon CR 24 in Lair, **Warned Lethal**) | L12 | Fire-Res + Prep | **`0.00–0.00`** | **`1.00–1.00`** | `2.93–3.18` | `5.00–6.50` | **100% lethal to L12 parties** (507 HP, AC 22, DC 24 `26d6` Fire Breath, 4 Legendary Actions). Quantitatively validates `BM24_RECONCILIATION.md` L166: diplomacy, Raven-pact disruption, and withdrawal are first-class resolutions, never a forced dragon-slaying finale. |

---

## 3. Balance Verdict

- All core L10–L12 combat routes (`1902`, `2105` Young Red Dragon, `1307`, `1309` Slopes) are reliably playable across all four party archetypes (`no_cleric_rangers` included) without downscaling any SRD 5.2 stat block.
- Regional consumable preparation at `1506` Ethanfeld (`Fire-Resistance Draught`, `Silvered Anchor-Bolts`, `Cliff Piton Kit`) produces measurable survivability gains.
- Unmodified CR 17 (`Dakack`), CR 24 (`Scytheback`), and CR 12+CR 7 (`Wizard of the Isle` + `Cee-Three`) preserve true SRD 5.2 lethality, require explicit player warning before launch, and never gate arc completion or XP progression.
