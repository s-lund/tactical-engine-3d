# Blackmarsh BM19 — level-two contract, manuscript and catalog

## Request

"BM19 next. When you are done verify, commit, push and ci" (scope in
docs/adventures/blackmarsh/BM16_RECONCILIATION.md §4 and §6).

## Approach

1. Read the BM16 plan and §6 grill, the BM10 record (the standard), level one's
   manuscript, contracts v2, catalog, oracle and freeze, BM17/BM18 records,
   ENGINE_GAPS, the story-to-game (planning, settings, interaction review) and
   text-authoring skills, the writing guide and the asset-creation contract.
2. Grill in chat (`tactical_skills` failed to connect): the five §6 questions
   plus size. The user chose the recommended options except for creatures: "add
   what is mentioned", then clarified "by the source material", and asked for a
   plan step describing the sprites the user will create.
3. Read the source (RTF lines 139, 228–237, 274, 294) and SRD 5.2 in the PDF
   extraction: Wight, Specter, Wraith, the six level 1–4 traps, Combat Encounter
   Difficulty, XP by CR, Level Advancement, Hit Point Maximum of 0, Long Rest.
4. Wrote the manuscript and contracts, then the catalog as whole scenes (a build
   script in the session scratchpad, drafts only), then the oracle.
5. Separate same-agent review of design and prose; corrections recorded in
   BM19_VERIFICATION.md and docs/writing/blackmarsh-undercastle-l2.md. Approval
   fingerprints were applied only after that pass.
6. Checked engine claims against code (candidate_v2 traps/extensions/rest,
   composition `_check_extension`, resources and advancement `hp_max`), then wrote
   ENGINE_GAPS, the asset brief, the freeze and the plan updates.

Author and reviewer: Claude (Opus 5.5), same agent; no independent review
claimed. No images, no subagents, no code behaviour change (one line adds the
freeze to root Verify).

## Verification

`scripts/text_assets.py`; `adventure_candidates.py check-freeze` on the new
freeze; oracle/contract/catalog ID cross-check; root Verify
(`uv run --project engine-backend --locked --group qa python scripts/verify.py`).
Hosted Verify for the pushed commit is reported in the handoff.
