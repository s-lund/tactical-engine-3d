# BM27-F isolated Fighter module preparation

Coordinator assigned this follow-on draft while BM25q exact-commit CI awaited
completion. Preparation occurred 3 October 2026; the scheduling prompt retains
the requested 2 October filename. Author: BM25q/BM27-F sub-agent. Coordinator
`/root` separately accepted draft helper/tests/checklist/patch requests on
3 October 2026; final integration and runtime/player acceptance remain pending.

Task: prepare Extra Attack/Tactical Shift against reviewed corrected
`bm25a-g0-v1` G0-F, preserving BM24's quartet/botanical/full-route/optional-arc
choices and BM25q immutable data. Read the named pinned Fighter p48 and Attack
[Action] p177 entries, root PLAN, ownership plan, ability-creation skill and its
complete property checklist/batch rules. Do not substitute remembered rules.

Exclusive writes: `engine-backend/srd/c5_fighter.py`,
`engine-backend/tests/test_bm27_fighter.py`,
`docs/adventures/blackmarsh/BM27_F_VERIFICATION.md`, this prompt and optional
uniquely named learning/scratch files. No shared backend/frontend edits, service
starts, map screenshots or mutable source-save access. Keep the BM25q commit
unchanged; publish this implementation only after a new accepted branch/base is
assigned, reviewed and locally verified.

Implement the exact pure signatures `attack_limit(Unit)->int` and
`tactical_shift_distance(Unit,speed_squares:float)->float`. Use the canonical kit
classifier/subclass predicate, Champion and minimum level five. Explicit class
kit overrides fighter sprite kind; legacy empty kit follows the existing
classifier. Shift needs living/non-Incapacitated actor and finite nonnegative
current Speed. Remaining ordinary movement is irrelevant. Do not recheck already
spent Second Wind/Bonus at its post-activation movement trigger. Zero Speed gives
no route; full HP/blocked healing may still have a genuine Shift benefit.

Test real Unit models and actual eligibility/effective-Speed helpers, meaningful
negative cases and complete resource/state immutability. Do not pretend pure
tests certify a real action consumer. Hand the coordinator precise shared patch
requests for own-turn attack budgets, independent action/Surge/Light/Nick/OA/
mastery/torch profiles, once-only activation, optional award queue and current
actor/Speed/full-footprint/path/occupancy revalidation at Use/every playback beat.
Existing `free=True` playback skips validation and cannot be treated as safe.

After review on the assigned implementation branch, run focused tests and root
Verify with isolated data. Sole visual owner handles affected UI/pixels later;
record missing actual consumer and ordinary player evidence honestly. Commit only
the allowlist, push and wait for GitHub Actions Verify on that exact SHA, fixing
failures/repeating as required. Report branch/SHA/run/checks/remaining integration.

Source: [rules/SRD_CC_v5.2.pdf](../rules/SRD_CC_v5.2.pdf), Fighter/Attack entries;
[contract and evidence](../docs/adventures/blackmarsh/BM27_F_VERIFICATION.md).

Publication assignment, 3 October 2026: accepted base
`eb41608b400b0425721d98942a060ccad8a86afc` passed Verify37099671321 attempt2.
Create `codex/blackmarsh-bm27-f` from that exact base, publish only the four
Fighter-owned files and keep the original BM25q docs and later Rogue draft out
of its change. Coordinator accepted stable helper/test hashes independently.
Rogue files are retained in ignored scratch during branch verification.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
