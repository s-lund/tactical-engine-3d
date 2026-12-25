# Prompt log — Close C1 & C4 ten-class L1–L4 acceptance

Date: 2026-12-03

- User prompt: `Close C1 & C4 — Ten-Class L1–L4 Acceptance go!`
- Work performed:
  - Audited `srd/character.py`, `srd/c1_choices.py`, `srd/kits.py`, `srd/advancement_stats.py`, `adventure/advancement.py`, `adventure/resources.py`, `adventure/world.py`, `parties.py`, `scripts/capabilities.py`, and `map-visualizer/components/CharacterSummary.tsx`.
  - Fixed created-Bard `bardic` Inspiration capacity, Ranger Deft Explorer language sync, `parties.py` L4 `entry_earned_levels` and `capture()` field sync, L4 ASI `offhand_profile` updates, and stale readiness/limitation/preview disclosures; added all-10-class L1–L4 feature summaries and updated `CharacterSummary.tsx`.
  - Added `engine-backend/tests/test_c4_ten_class_acceptance.py` (14 tests covering all 10 classes end-to-end).
  - Ran isolated live Playwright playtest (`3075`/`8075`, disposable `ENGINE_DATA_DIR`) and inspected all 8 captured screenshots (`0` console/page/HTTP errors).
  - Regenerated `CAPABILITIES.md` and verified static/asset/schema/freeze checks, frontend TypeScript/ESLint/9 assertion suites, and 439 affected backend tests.
  - Recorded evidence in `docs/c4-ten-class-acceptance.md`, `docs/c1-class-features.md`, `learnings/2026-12-03-c4-ten-class-acceptance.md`, and `PLAN.md`.
