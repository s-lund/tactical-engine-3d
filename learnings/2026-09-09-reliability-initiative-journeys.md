# Reliability journeys after Initiative

Two saved heroes completed the Mill using ordinary UI combat, bandit surrender
and the ledger resolution. Three newly selected saved heroes fought Hollowbeck's
cemetery encounter and were defeated. Both runs retained real damage and spent
resources. Checkpoint comparisons and a real backend restart preserved complete
resource records. See `docs/reliability-work.md` for the exact acceptance limits.

## Reproduced defects

- **Spent restoration action:** the drive shaft action builder checked its key
  and Kessel prerequisites but not the permanent `flag.wheel_running` result.
  The action now disappears after use. The existing world action allow-list also
  rejects repeats; a checkpoint regression proves rejection changes no state.
- **Wrong healing dice:** the shared healing formatter hardcoded d8 even when
  `_resolve_heal` rolled d4 or d10. The resolver now supplies its die. Capped
  healing displays both the rolled amount and actual HP restored instead of a
  false arithmetic equality. Tests exercise Second Wind, Healing Word, Cure
  Wounds, potion healing and a capped result. No healing mechanics changed.
- **Wrong failure cause:** every `failure.any_of` match used the clock-expiry
  message, including `flag.party_wiped`. Report the actual matching failure
  flag, with a generic fallback. Preserve the existing failed-quest lifecycle.

## Acceptance tooling

The old reliability helper selected every hero in a side turn. It now operates
on the active Initiative actor, uses the current expandable panels, waits for
settlement, and rechecks the world after combat handoff. Panel layout changes
require a fresh canvas rectangle and zoom before ground targeting. Refresh needs
Credits Continue followed by Continue current adventure when started from Menu.

The named `initiative-ties` browser case previously fell through to Action Surge.
It now verifies formation, tie reordering and refresh/resume explicitly; root
`--browser` includes it. Unsupported presentation cases fail explicitly instead
of pretending to run the Action Surge journey.

Rule baseline for existing healing: Classes → Fighter → Second Wind and Spell
Descriptions in `rules/SRD_CC_v5.2.pdf`; the formatter reports existing resolver
inputs, not a new interpretation. SRD attribution is in [NOTICE](../NOTICE).
