# Test source behavior without choosing an internal representation

Revision2 exposed two driver assumptions: a device primitive's error wording was
treated as the light rule, and absence of a reward ledger event was treated as
zero payout. An authored prerequisite may reject earlier with a different error;
a terminal zero-valued claim can pay nothing. Tests should check unchanged party,
state/RNG on rejection, correct settlement and no repeat reward instead.

Revision3 makes those corrections before freezing. It separately tests dark
deface, wedge and needle disarming and checks all party resources on abandonment.
It also adds six negative probes: missing, null and empty adaptation declarations
for both registered traps. Generic JSON-schema optionality does not replace the
existing semantic validator's registry-specific obligation; guide5 states this
explicitly without modifying the frozen schema or runtime.

The first two failed trials remain evidence, not discarded drafts. New acceptance
must come from five fresh unmodified imports under the new frozen procedure.

Outcome: all five revision3 imports validate and pass all 360 frozen behavior
checks plus 75 isolated negative probes. Primary and fresh independent source
reviews agree within the bounded gate. The independent reviewer also spotted
the frozen guide's statue-name typo; it is retained as an erratum, with every
raw using the correct source identity. Freeze discipline applies to our own
mistakes as well as generator outputs. BM14/BM15 remain separate acceptance.
