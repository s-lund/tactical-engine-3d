# Retained Rogue decisions need every actual finisher and clock

Source: Uncanny Dodge, Cunning Strike, Acid Arrow, Spiritual Weapon, Frightened
and Opportunity Attacks, `rules/SRD_CC_v5.2.pdf`; see `NOTICE`.

The generic spell finisher did not consume Acid Arrow or Spiritual Weapon.
Wiring Uncanny Dodge there alone omitted two real attack consumers. Their
finishers now retain completed optional damage faces/types/source modifiers
before the decision, halve once before defenses, and resume without rerolling
or paying again. Acid Arrow's later timed damage remains full and separate.

Poison normally advances on its source's end turn. A dead/departed source has
no such turn and previously left non-concentration Poison indefinitely. The
actual global-round boundary now advances only skipped-source Poison clocks;
the existing live-source and quiet-world clocks keep their normal ownership.

Fear source loss during a playback queue released the compulsion but the
coordinator could immediately complete the AI turn. The queue now calls normal
AI planning with remaining resources. A queued Opportunity Attack also needs
fresh sight before Reaction/RNG; ordinary attack blindness still has its normal
Disadvantage behavior.

Actual modal inspection found the missing Trip icon. Four dedicated icons and
both asset indexes/generated bindings fix it. Actual Fear menu inspection found
missing spell metadata; the printed entry now classifies it as a third-level
spell while ordinary-selection scope remains explicitly restricted.

Full verification correctly rejected a changed historically frozen common
skill-check file. The fix is a reviewed single-path cumulative release, retaining
every original hash/file and prior release. The historical release regression
now preserves the original Rope record and checks the latest exact-target
cumulative release, instead of assuming releases can never accumulate.

The stable rerun reached the final backend tests without assertion failures but
hit the historical 1,200-second subprocess limit under parallel local load. All
other gates and 936 image decodes passed; the run remains unsuccessful. The
grown 3,300-plus suite now has a bounded 1,800-second backend budget and the
hosted job has 45 minutes for all unchanged verification/browser steps. Static
step limits, every test/assertion and failure reporting remain intact.
