# Sorcerer, Paladin and Ranger C1 contract

Scope: character levels 1–4, pinned Classes sections in
`rules/SRD_CC_v5.2.pdf`; read the extracts of that PDF on 16 September 2026.
Implemented 16 September 2026, with the explicit remaining boundaries below.

Accepted user decisions: Subtle Spell now has bounded V/S/M component
enforcement (28 November 2026): Verbal (`Silence` Action/Bonus + `Shield`
reaction + SRD p183 `Hide` Verbal-only break) and Somatic/Material free-hand
checks when both hands are occupied, exempting Two-Handed weapons between
attacks (SRD p214) and Cleric/Paladin shields until W7 free draw/stow ships;
costly/consumed Material components still require a free hand (SRD p67).
Divine Sense and Sacred Weapon have tactical consumers; authored detection
and lighting remain W4. Empowered and Seeking Spell pause on the actual roll,
with exact damage-die selection. Existing optional decisions,
resource-preserving legacy choices, individual Initiative and cancellation apply.

## Feature contracts

Names, class, levels, economy, eligibility, effects and recovery below are `pdf`.
Snake-case IDs, backend-owned menus, existing roll transactions, status text,
tile coordinates and REST playback are `common-sense` presentation. The scope
boundaries above are `user`. Features are class features, not spells; no spell
components or rituals apply to the features themselves.

| Feature | Economy, target, resolution and lifetime (pdf) |
| --- | --- |
| Metamagic | Choose two at Sorcerer 2; replace at most one on each later Sorcerer level. One casting modifier except Empowered/Seeking exceptions. Spend points only on use. |
| Careful Spell | 1 point; choose up to CHA modifier (minimum one) creatures forced to save; automatic success and no half-on-success damage. |
| Distant Spell | 1 point; double spell ranges of at least 5 feet, Touch becomes 30 feet. Does not enlarge Self areas. |
| Empowered Spell | 1 point at a spell damage roll; choose up to CHA modifier (minimum one) damage dice; retain all new rolls. Compatible with another option. |
| Extended Spell | 1 point; double duration of at least one minute, capped at 24 hours; Advantage on maintaining that spell's Concentration. |
| Heightened Spell | 2 points; choose one save target; Disadvantage on its saves against this spell. |
| Quickened Spell | 2 points; Action spell becomes Bonus Action; cannot follow or precede another level 1+ spell on that turn. |
| Seeking Spell | 1 point after a missed spell attack; reroll the d20 and retain it. Compatible with another option. |
| Subtle Spell | 1 point; cast without Verbal, Somatic, or non-costly/non-consumed Material components (bypasses Silence, occupied hands, Hide Verbal break for non-attack spells, and Shield reaction in Silence/hands-full). Costly/consumed Material components still require a free hand (SRD p67). |
| Transmuted Spell | 1 point; replace one of Acid/Cold/Fire/Lightning/Poison/Thunder with another listed type. |
| Twinned Spell | 1 point; effective spell level +1 only for spells whose upcasting adds a creature. The spent slot stays unchanged. |
| Innate Sorcery | Bonus Action, twice/Long Rest, one minute; +1 DC and attack Advantage for Sorcerer spells. |
| Font of Magic | No-action slot conversion gains slot-level points, capped at Sorcerer level. Bonus Action creates L1 for 2 points or L2 for 3 points at Sorcerer 3+. Created slots vanish at Long Rest. |
| Draconic Resilience | At L3, +3 HP maximum then +1 per Sorcerer level; unarmored AC 10 + DEX + CHA. Preserve damage. |
| Devotion Channel Divinity | Two uses at L3–4; Short Rest restores one, Long Rest all. |
| Divine Sense | Bonus Action; ten minutes, ends on Incapacitated; locations and types of Celestials, Fiends and Undead within 60 feet, without a sight requirement. Consecrated/desecrated authored places and objects remain W4. |
| Sacred Weapon | Optional on Attack action; one Channel use; one held Melee weapon; ten minutes or reactivation/not carrying it. CHA attack bonus (minimum one); choose normal or Radiant damage per hit. Bright 20 feet + Dim 20 feet; free early ending. |
| Hunter's Lore | While your Hunter's Mark affects a creature, disclose its Immunities, Resistances and Vulnerabilities. No resource/action. |
| Hunter's Prey | Choose Colossus Slayer or Horde Breaker at L3; replace on Short/Long Rest. |
| Colossus Slayer | Once per turn, weapon hit on a creature already missing HP adds 1d8 weapon damage; critical dice double. |
| Horde Breaker | Once on own turn after a weapon attack, another attack with the same weapon against a different creature within 5 feet of the first, within weapon range, not previously attacked this turn. |

## Shared targeting and interaction contract

Spell modifiers retain their spell's range, shape, origin, target type, LOS,
friendly-fire, attack/save/DC, damage/healing, Concentration and upcast rules
except for the explicitly listed modifications (`pdf`). No healing, temp HP,
terrain change, forced movement or new conditions are invented by these
features (`n/a`). Saves and attacks use existing typed defenses, cover and
multi-cell footprint rules. Invalid, stale or canceled choices spend nothing;
roll choices preserve their initial roll (`user`). Optional costs are never
silently spent. Enemy AI does not choose these new features.

Passives and roll choices use readable sheet/inspection/log/decision evidence;
travel/impact/persistent art is n/a unless the feature visibly requires it.
Active controls require HUD icons; existing spell playback and attack poses
serve modified spells. Sacred Weapon lighting stays on world XZ at every yaw.
No front-end reachability, duration, targeting or resource authority.

## Shared checklist audit

The shared C1 entry is not complete. `adventure/level_choices.py` omits Magic
Initiate from L4 choices, and no runtime Magic Initiate access/free-cast/recovery
implementation exists. This batch adds legal style gain/replacement and
preserves existing characters without refunding resources. Existing mastery replacement,
Alert, Skilled, Grappler and weapon style consumers are separate shipped slices.
Do not check the entire shared entry based on those slices.

## Verification and remaining boundaries

`tests/test_c1_sorcerer_paladin_ranger.py` checks legal choices, resource rejection,
exact optional rolls, nine Metamagic consumers, C2 subclass grants, Innate spell
scope, Font capacity/recovery, Sacred Weapon identity/light/damage, Divine Sense,
Hunter's Lore, rest replacement, Colossus critical dice and Horde's full modifier.
Existing `test_spell_access.py`, `test_c1_subclass_passives.py`, `test_l2_features.py`,
advancement, equipment, rest and named-party suites cover the surrounding paths.
The root verification command is `python scripts/verify.py`.

The isolated HUD cases `c1-sorcerer`, `c1-paladin`, `c1-ranger` have reproducible
drivers in `scripts/qa_c1_spr_cases.py`: exact die selection, Sacred Weapon/Radiant
choice and Divine Sense, Horde Breaker follow-up, backend resource readback and
four camera yaws. Run `python scripts/qa.py --case <name>` on disposable ports.
Screenshots require separate human/model inspection; test success alone does
not certify appearance or broader R3 player journeys.

Local result: root verification passed (1,035 backend tests, three skips;
TypeScript, lint, frontend assertions, generated inventories and 816 decoded
assets). All three isolated class HUD regressions passed. Empowered's die dialog,
Devotion effects/light at rotated yaws, and Hunter's follow-up presentation were
visually inspected. Hosted Verify is required for the exact pushed commit; its
run URL is reported separately so this document does not certify an earlier SHA.

Subtle Spell is wired across all ten Metamagic consumers (`srd/components.py`,
`game_reactions.py`, `tests/test_c1_subtle_and_spider_climb.py`); Two-Handed
weapons between attacks (SRD p214) and Cleric/Paladin shields remain exempted
until W7 draw/stow lands, and broader Material pouch/gold economy remains W4/W7.
Draconic Sorcery's four L3 grants (`alter_self`, `chromatic_orb`, `command`,
`dragons_breath`) are all live. Legacy characters can fill missing choices
without resource refunds. The legacy two-option demo controls retain their
existing behavior until a legal selection is made.

Sacred Weapon projects Bright/Dim tiles with occlusion and removes the existing
tactical darkness attack penalty for illuminated targets. It does not introduce
a general story lighting or discovery simulation. Divine Sense reports creature
locations/types without granting sight or making a hidden creature targetable.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
