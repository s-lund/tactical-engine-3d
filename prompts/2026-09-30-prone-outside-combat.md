# Prone after regaining consciousness outside combat

## Request

QA report: a hero who regains consciousness outside combat keeps `prone`
indefinitely (stable recovery and BM18 exploration healing), then enters the
next encounter Prone. The request was to grill the exploration rule, implement
it in the backend with pytest coverage and record the decision.

## Approach

1. Traced `prone` from `srd/dying.py` (`mark_zero_hp`, `recover_consciousness`)
   through district `elapse`/rests, `collect_aftermath`, `durable_copy`/`arena_copy`,
   the legacy `WorldSession` elapse/aftermath/treatment and BM18's uncommitted
   `district_healing.py`, which calls `recover_consciousness` and then `elapse`.
2. Read Rules Glossary → Prone and Unconscious in `rules/SRD_CC_v5.2.pdf`.
3. Grilled in chat (`tactical_skills` failed to connect). Answers: stand at the
   exploration boundaries (non-combat elapse, combat end, arena entry); also stand
   toppled heroes; apply to the legacy Mill/Hollowbeck `WorldSession` too;
   normalize old saves lazily with no migration.
4. Implemented `stand_outside_combat` in `adventure/resources.py` and wired it in.
   The full suite showed that `district_services.py` is v3-frozen. A second grill
   answer moved the district hook to the released `district.py` `_transaction`
   commit point, so no new freeze release was needed. Checked that the new tests
   fail without the wiring.
5. Merged master after BM18 landed: the BM18 "Prone after waking" follow-up rows
   in `ENGINE_GAPS.md`, `BM18_EXPLORATION_HEALING.md` and the Blackmarsh
   `PLAN.md` now point to this resolution. An end-to-end test drives the real
   BM18 `heal` intent (Cure Wounds on a downed hero).

See [learnings/2026-09-30-prone-after-recovery.md](../learnings/2026-09-30-prone-after-recovery.md).
