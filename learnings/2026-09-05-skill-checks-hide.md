# Skill checks, Hide / Search, Guidance, Savage Attacker

Date: 2026-09-05. Canonical PDF: `rules/SRD_CC_v5.2.pdf`.

## What shipped

Skill math (`srd/checks.py`): proficiency once; Expertise doubles PB; Guidance +1d4 on matching checks. Hide is DC **15** Dexterity (Stealth), not opposed Stealth vs Perception. Success grants Invisible; the check total is the find DC. Search is Wisdom (Perception) vs that DC. Passive Perception (`10 + bonus`) notices when an observer would have LOS. Cover AC math is not live — Hide eligibility uses existing `los.py` occluders (trees, stones, units; bushes transparent). Fog of war, Alert, Magic Initiate, and character-store leveling stay deferred.

## Hide / Invisible (Rules Glossary)

- Eligibility: no living enemy has attack LOS. English reason when they can see you.
- Break Hide on an **attack roll** (after that roll, so Advantage still applies) or a **Magic** action (`spell` / `cantrip` / wand). Walking into the open does not end Invisible; Passive Perception can still notice.
- Player side shares a find; each AI tracks its own. `Unit.concealed` is backend-owned: the visualizer skips the billboard; occupancy stays.
- Sacred Flame (`requires_seen`) drops unseen targets. Sneak Attack keeps the flank/behind sandbox trigger **and** applies if Hide granted Advantage.
- L2 Cunning Action stays Bonus Dash. **Cunning Hide** is a separate Bonus button. The old L2 catalog stub `cunning_action_hide` is not granted and is skipped on the bar. Cunning Action Disengage is live (Opportunity Attacks). AI does not Hide.

## Guidance (Spell Descriptions)

Touch, Concentration, choose a skill, +1d4 on ability checks using that skill. `CastAction.skill` after the target. HUD lists backend `skill_choices`. Contract: `learnings/2026-09-05-guidance-skill-checks.md`.

## Savage Attacker (Feats → Origin Feats)

Sandbox Fighter is Soldier. Once per turn on a weapon hit, reroll the weapon damage dice and keep either set. Logged only when the second set is kept.

## Mill mapping

Force sluice → Athletics. Examine mechanism → Investigation. Pick lock → Thieves’ Tools if anyone is proficient, else Sleight of Hand.

## Demos

`?check=hide` / `?check=search` — goblin north of the pine is concealed until Search. `?check=guidance` — same layout, Cleric selected, then Guidance → Hide shows `· Guidance +Nd` in the log.
