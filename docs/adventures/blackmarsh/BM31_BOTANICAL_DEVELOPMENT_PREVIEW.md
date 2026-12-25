# Botanical Dwellings development presentation

The companion applies to the exact composed opening, undercastle, lower works
and [reviewed authored Botanical Dwellings](imports/botanical-authored-v1/REVIEW.md)
package pins. The development server explicitly joins the fourth package to a
disposable copy of the earned expedition. Default registration remains gated
on BM30b, BM31b and C5 acceptance.

The [presentation companion](../../../engine-backend/adventure/fixtures/blackmarsh_botanical.presentation.json)
uses the existing map and scene filters for known locations, visit state,
route state and indoor light. It binds the original and repaired illustrations
to the raised apron. The fork continues to use the ordinary scene view.
Unvisited scenes and the unknown annex are gated by the retained campaign state.

## Verified development evidence

- All eight source and public scene PNG pairs matched byte for byte. Sharp
  decoded each full image as 1536 × 1024 RGB. Both rich indexes matched and
  `scripts/validate_assets.py` passed.
- The composed presentation validator checked the full four-package program
  against its approved text catalog and actual public asset paths.
- The earned BM23 named save loaded through the player menu with all four heroes
  at level four and 2,775 XP each. The expedition accepted the survey, reached
  the raised apron and fork, and entered the Herbarium. The inspected raised
  apron viewport was 1366 × 768 with only known site markers visible.
- After a backend restart, the saved Herbarium resumed in darkness at
  1366 × 768. Lighting Ember's carried torch revealed the room illustration and
  authored text at 1920 × 1080. Both screenshots were inspected.
- The original 12 campaign rows, four named save rows and all 16 provenance
  files matched the preserved copy. The test branch is disposable.

- The same earned expedition loaded the Room Map with one request in 7.508
  seconds. All four 1366 × 768 camera views and the 1920 × 1080 formation
  screen were inspected. The party, the cabinet and both Giant Spiders kept
  their backend footprints through rotation. Other rooms still need their
  visual acceptance passes.
- In the ordinary player UI, Ada read the method, took the ledger and key,
  and made a named save. The key opened the cabinet after ten rounds. Its
  first inspection was recorded and Ada collected its two potions. A Room
  Map move from (6, 12) to (6, 11) retained the new position and charged one
  round. The movement settlement outlasted the old request deadline and the
  browser recovered from the durable revision.

The subsequent battle, the alternate cabinet strike journey, confirmed level
five and ordinary use of the new abilities still require earned acceptance.
See the [parallel plan](PARALLEL_PLAN.md).

The earned Reserve combat view exposed an overlap between **Menu** and
**Light & supplies**. The revised disclosure and Menu were checked at
1366 × 768, 1920 × 1080 and 3440 × 1440.
[Layout reproduction and screenshots check](../../../learnings/2026-11-29-blackmarsh-combat-supplies-layout.md)
