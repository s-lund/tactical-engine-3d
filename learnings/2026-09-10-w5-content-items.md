# W5: item variants and narrative consumers

The wand's original one-charge ability was special-cased by ID in resolution,
resource destruction, Magic-action classification, disadvantage and target previews.
Charge variants must follow the shared resource identity through all those paths.
The first browser check caught a false d20/AC preview even though resolution hit
automatically; backend certainty now reaches the HUD without invented attack math.

Rules read: Magic Items → Wand of Magic Missiles, and Spell Descriptions → Magic
Missile, `rules/SRD_CC_v5.2.pdf`. Contract and verification: `docs/w5-content-items.md`.

Mill Part 5 gaps were partly covered by seeds and runtime fallback prose. The
remaining lore, spoken lines, document contents and conditional completion vignettes
are authored in IR. Completion uses the existing once-only quest reward guard, so
reloading does not replay either currency or ending text. The loft remains empty.

The Hollowbeck ledger's source-defined knowledge was missing from the fixture,
while its dialogue prerequisite was stored but ignored. Reading now grants that
knowledge, and both action availability and resolution enforce the prerequisite.

The carried lantern is not a general lighting implementation; the audit explicitly
retains that W3/W4 boundary rather than declaring every item effect complete.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
