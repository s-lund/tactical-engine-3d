# Level-four progression and Barbarian integration

Rules read: Character Creation → Level Advancement; Classes → Barbarian / Path
of the Berserker and the ten classes' feature/core-trait tables; Feats → Ability
Score Improvement; Equipment → Weapons, `rules/SRD_CC_v5.2.pdf`. SRD attribution:
repo-root NOTICE.

The progression cap existed in multiple layers. Changing only the review model
left WorldSession's earned-level cap at three; both were updated and a large-XP
test now confirms three separate upgrades to level four. ASI applies Constitution
retroactively before the new class HP gain. Leveling preserves spent resources.

Savage Attacker reconstructed damage from weapon dice and the base modifier,
discarding riders such as Rage. Replacing only the original dice sum preserves
all previously resolved bonuses. A separate player-action test verifies Rage,
Reckless Attack and Frenzy together. Exploration's effect loop also needs to tick
Rage/Reckless bookkeeping even when no spell effect exists.

Image generation sometimes ignored rear-facing references when also given a
front-facing attack reference. Using only the matching idle direction repaired
the northwest attack. The southwest idle weapon disappeared at reduced scale;
regenerating with a visible broad axe head repaired it. Source renders remain
available for reproduction. Four camera yaws and all three poses were inspected
in the isolated Playwright QA fixture, as was the Rage action HUD.

This is a partial feature ledger, not certification of all level-four content.
Outstanding work is recorded in `docs/level-four-work.md`.

Short Rest is now a backend-owned one-hour world action followed by a bounded
choice window. Each Hit Point Die is rolled individually; the player sees healing
before spending another. The snapshot persists both spent dice and eligibility,
and successful other world actions close the window. Arcane Recovery offers only
expended slot combinations within half Wizard level (rounded up), once per Long
Rest. The old disabled combat-bar entry is replaced by actual rest choices.
Class-save proficiency was also missing from save resolution; Core Traits now
supply the correct two saving throw proficiencies for each of the ten classes.
# Zero-dice attacks

The attack eligibility gates treated zero damage dice as no attack, which made
the Barbarian gold-only equipment package unable to attack. Unarmed Strike uses
flat damage (Rules Glossary → Unarmed Strike, `rules/SRD_CC_v5.2.pdf`). Recognize
that attack in targeting, action eligibility and Opportunity Attacks while
continuing to reject scenery with no attack. Keep the raw Strength modifier so
damage floors at zero after applicable bonuses. An actual player attack test
confirms a natural 20 does not double flat damage or roll nonexistent dice.
