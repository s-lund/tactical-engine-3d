# Atomic refusal replaces live Unit references

Root's complete Revivify/paid-turn verifier initially found five legacy tests
performing multiple paid spell casts within one actual turn. The rule correction
belongs in those test journeys: preserve the existing effect assertions, prove
same-turn refusal is atomic, then use genuine turn boundaries for later casts.
Spellcasting, `rules/SRD_CC_v5.2.pdf`; see [NOTICE](../NOTICE).

Two corrected tests still held Unit variables captured before an atomic refusal.
The canonical whole-game restore replaces its object graph, so those variables
were stale even though their IDs matched. Reacquiring each actual Unit from
`session.units` after refusal fixed the assertions without changing restoration,
casting budgets, effects or time. All existing assertions were retained.

The four-module successor focus passed101 with zero failures/errors/skips. The
following frozen normal-source full-v2 passed4001 backend tests (three existing
skips), all static/frontend checks and all eight browser regressions. All6899
input bytes stayed unchanged. Full-v1 and the two-failure focus remain retained.

Actual UI evidence also proved the intended boundary: a paid Revivify prevents
Mass Healing Word on that turn; a real End turn/AI/player boundary enables the
later paid Bonus Action heal. This was an isolated diagnostic and provides no
earned-player claim. Main's joined Aid/Rev tree still needs separate verification.
