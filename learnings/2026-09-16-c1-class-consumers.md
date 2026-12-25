# C1 class consumers and preserved rolls

Source: Classes → Sorcerer, Paladin, Ranger; `rules/SRD_CC_v5.2.pdf`; see `NOTICE`.

Metamagic cannot be represented only by a resource toggle. Preview and resolution
need the same effective spell definition, while Twinned retains the original
paid slot. The generic multi-target UI previously only offered Confirm for a
hardcoded spell list; backend target capacity now drives that control.

Empowered and Seeking use the existing deterministic roll transaction. Decisions
include exact dice and eligible allocations; invalid/stale replies cannot spend
resources. Modifiers persist with the spell effect, not merely the caster's next
action. Acid Arrow's delayed damage needs its own per-target cast metadata so a
later cast cannot change an earlier arrow's element.

Sacred Weapon must follow weapon identity through offhand and Shield continuations.
Its light persists while carried, but its attack bonus only applies to that
weapon. Combat logs must show the actual modified bonus and selected damage type.
Colossus uses the per-turn ledger; Horde retains the original weapon profile and
does not consume another Action or remove the damage modifier as Light attacks do.

The shared checklist was still open for a reason: Magic Initiate lacks runtime
access/free-cast/recovery/replacement. Existing style/mastery consumers do not
close that gap. Subtle and authored detection/light remain explicit user-approved
boundaries, not silent approximations.
