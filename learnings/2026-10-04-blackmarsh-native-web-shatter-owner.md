# Shatter must update the native object owner

Review found that the generic Shatter scenery branch deducted only a scenery
Unit's HP. A native Web's HP and destruction record belong to the actual Work's
district State, so the old branch could display a broken Web while preserving
its authoritative HP and restraint.

Route native Shatter damage through the composed GameSession `_hurt` consumer,
passing raw spell damage once. That consumer owns traits, HP, tombstone and
release of the exact source. Preserve the existing ordinary scenery path.
Shatter p161 and Giant Spider p351, `rules/SRD_CC_v5.2.pdf`; see `NOTICE`.

The real API regression pays an actual level2 slot and confirms both HP views,
the tombstone, exact-source removal and Shatter playback. Placement and spell
selection are declared diagnostic setup; no earned progression is claimed.

Visual review found a second stale projection effect: the retained HP0 native
Unit still painted its white strands. The renderer now derives visibility from
that backend HP value. Actual object destruction through the next weapon-control
integration still needs a corresponding player-view image.
