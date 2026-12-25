# Level 2 class kits (SRD 5.2)

Date: 2026-09-05. Canonical: Classes, Spell Descriptions, Fighting Style Feats, Opportunity Attacks, Rules Glossary → Disengage in `rules/SRD_CC_v5.2.pdf`.

**Later the same day:** Hide / Search shipped (`learnings/2026-09-05-skill-checks-hide.md`). Cunning Hide is a live Bonus button; do not restore `Hide is not in this fight.` Unwired skill *features* (Tactical Mind, Jack of All Trades, Bard Expertise, Scholar) stay disabled with `That skill feature is not wired.`

## What shipped

Nine combat kits at class level 2 (granted by `apply_class_level`, Hollowbeck / `?check=` — **not** dumped onto the L1 sandbox quartet). Full casters still have **no 2nd-level slots at class 2**; those start at class 3 (2 slots). Paladin/Ranger 2nd-level slots stay L5 (out of this pass).

- **Opportunity Attacks:** auto-resolve when a seen creature leaves Chebyshev 1, melee only, spends Reaction. Teleport / Disengage / forced move do not provoke. No mid-path confirm.
- **Disengage:** Action for all classes (`group: "disengage"`), same clock as Dodge. Cunning Action Disengage is a Bonus ability. Cunning Hide is a separate live Bonus button (see skill-checks learning).
- **Slots:** `spell_slots_2` / `_max`. L2 spells on the bar at class 2 with reason `Need a 2nd-level slot.`
- **Undead type** on skeleton / zombie / ghoul / specter for Turn Undead.
- **Light extra attack:** after Attack with a Light weapon, Bonus extra attack. Two-Weapon Fighting adds ability modifier to that extra hit.
- **Fighting styles live:** Archery (+2 ranged weapon), Defense (already), GWF (1s/2s → 3), TWF, Blessed Warrior / Druidic Warrior (grant recommended cantrips). Paladin sandbox default Defense; Ranger Archery. Protection is not in this PDF.
- **Class features:** Channel Divinity (Divine Spark heal/harm + Turn Undead), Font of Magic, Empowered/Quickened, Paladin’s Smite / Divine Smite, Wild Shape Wolf only, skill-check HUD buttons disabled (`No skill checks in this fight.`).
- **L2 spell catalog:** every unique class L2 name registered. Combat-ready subset resolves; area/ritual/exploration stay disabled with a specific English reason. Invisibility / Mirror Image / Blindness stay catalogued disabled.

## Engine adaptations (PDF-silent)

- Side-based turns: Turn Undead flee clock is 10 side-cycles (~1 minute).
- Divine Spark harm: Radiant unless the target is Undead, then Necrotic.
- Quickened Spell tracks one leveled spell per turn via `quickened_used`; Action then Bonus Shield of Faith (existing tests) is still legal.
- Wild Shape: `kind` swaps to `wild_shape_wolf` (unique sheets, not scavenger_dog). Keep INT/WIS/CHA/HP; temp HP = Druid level; no spellcasting while shifted.
- Misty Step paints backend `ability_tiles`; empty-tile click casts with `target: {x,y}` and must not disarm.
- Overlay for those tiles is violet on world XZ (not cyan reach).
- `settle_combat` / `settle_move` are no-ops when nothing is pending, so a demo that applies Wild Shape then clears playback does not paint **No combat to settle**.

## Not in this pass

Subclasses (L3), area playback, Paladin/Ranger 2nd-level slots, Weapon Mastery, unique Bard/Sorcerer/Paladin/Druid/Ranger bodies, character-store XP leveling. Hide / Search / Cunning Hide: `learnings/2026-09-05-skill-checks-hide.md`.
