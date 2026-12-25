# Optional class rolls and authored interactions

Source: Classes → Bard / College of Lore, Rogue / Thief, Cleric / Life Domain;
Equipment → Tool Proficiency; `rules/SRD_CC_v5.2.pdf`. Attribution: [NOTICE](../NOTICE).

Cutting Words must reduce the damage roll before save halving and typed defenses.
Applying it in the general damage sink would offer repeated reactions for a
shared area roll and reduce the wrong amount. Hook each roll producer instead;
one area total feeds all recipients after the optional reduction.

Optional rolls can interrupt an already-open decision, such as Fast Hands.
Restoring the original action and then queuing Inspiration behind its old dialog
leaves the wrong choice visible. Retain the original dialog in the replay baseline,
replace the visible dialog with the roll decision, and resume the same action/RNG
once answered. Regression tests verify resources and loot commit exactly once.

Turn Undead previously skipped fleeing because the AI rejected Incapacitated
actors first, and its source marker could outlive the condition timers. Permit
the required flee movement, use an explicit effect timer, and centralize cleanup.
Condition immunity does not cancel the other condition. Restore independently
source-owned conditions after cleanup.

Authored same-tile objects need the normal same-origin visibility exception.
Tool proficiency applies once and combines with skill proficiency for Advantage.
Interaction loot uses its own persistent source key; it never consumes the
creature's recoverable armor or weapon list.

The creator review exposed a separate class-access omission: Rogues carried
Thieves' Tools but inherited only background tool proficiency. Add the class
proficiency to finalized records and restore it when loading legacy Rogues.
