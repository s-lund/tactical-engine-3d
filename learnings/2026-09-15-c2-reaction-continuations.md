# C2: copyable reaction continuations

Rules: Shield, Spell Descriptions, `rules/SRD_CC_v5.2.pdf`. Attribution: root NOTICE.

A reaction must pause after the attack roll and before damage, then finish the
same attack. Weapon attacks, individual Initiative, Scorching Ray and split
Magic Missile all need to retain their remaining work while the choice is open.

An initial generator implementation passed rule tests but was unsuitable for
named parties: `main._game_action` deep-copies the world for transactional
rollback, and Python generators cannot be copied. The implementation now stores
the resolver name, completed roll, units, dice source and remaining parameters
in the existing private decision payload. This data deep-copies with the world;
the original and restored sessions can independently resume opposite choices.
Temporary offhand/unarmed profiles are captured and restored around resumption.

Queue activation and enemy Initiative must both stop when a decision is pending,
even if no playback is active. Otherwise the next attack or turn could run before
the player decides. Regression tests cover that pause, no rerolls, no double
spending, critical hits, Magic Missile recipients and source-turn expiry.

The isolated browser check also restores the normal URL before refreshing;
`?check=fixture` intentionally reinitializes a diagnostic fixture. Credits are
dismissed again before checking the recovered decision ID.

## Animal Friendship lifetime

Nonparty effects need an encounter/creature key in the world snapshot. Refreshing
the active encounter's entries prevents a removed creature from regaining an old
charm. Exploration and rounds in other encounters advance stored effects. If the
caster is dead or absent in combat, the target's turn advances its duration.
Tests cover serialization, elapsed time, source removal and stale-record cleanup.

## Granted actions and preparation

Diagnostic fixtures grant broad catalog lists. Dragon's Breath's exhale action
must still be stripped unless its source-owned status is active, otherwise the
action survives Concentration cleanup in those fixtures. The same grant function
now enforces the lifetime for both normal characters and diagnostic rosters.

Always-prepared subclass/land spells initially overlapped ordinary preparation,
silently wasting choices. Recommendations, validation and the picker now exclude
those extra grants; changing land removes newly duplicated choices for replacement.
Legacy duplicate replacements spend no spell slots and do not refund resources.

## Web crossing

Checking only a forced move's final tile missed a one-cell Web crossed along the
way. Thunderwave now visits each collision-validated push step, and dragged
creatures visit each traversed cell for entry saves. Restraint still ends on exit.
The regression records an entry even when the creature ends outside the field.

## Skill workflow feedback

The batch/access instruction to audit actual resolver branches exposed missing
unregistered class-list spells and the always-prepared count issue. Dedicated
isolated browser cases caught test-driver targeting/refresh assumptions. The
ability skill's old statements that cover and death saves are unimplemented are
stale; live source/tests take precedence. No skill files were changed here.
