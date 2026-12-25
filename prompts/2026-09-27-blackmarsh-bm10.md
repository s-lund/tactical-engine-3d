# Blackmarsh BM10 — undercastle contract

## Request

"verify your work (if you haven't already), commit, push, run the ci, then start
BM10". BM09 was verified, committed as `5ea4d3d` and pushed; hosted Verify
passed. The `tactical_skills` grill server was not connected, so the BM10 grill
was asked in chat (two rounds; answers in [BM10 evidence](../docs/adventures/blackmarsh/BM10_VERIFICATION.md)).
During the work the user asked whether image creation was needed. It is not
needed for BM10; the room, gate and shop images belong to BM14 once the
manifest is fixed.

## Approach

1. Mirror the BM03 artifact set: manuscript, contracts, reviewed catalog,
   withheld expectations and freeze. Follow the text-authoring skill, with a
   separate review pass.
2. Pull every mechanical number from `rules/SRD_CC_v5.2.pdf` (a text extract
   in the session scratchpad): the five stat blocks, XP by CR, encounter
   budgets, the Fire-Casting Statue and Poisoned Needle, prices, Lock, Selling
   Equipment and Breaking Objects.
3. Check existing engine support before writing requirements: creature sheets,
   curated `srd_ref` names, legacy W6 containers, price data, text-catalog speaker
   scope and the campaign package pin. Record the gaps in ENGINE_GAPS.md.
4. Generate the catalog and expectations with small scratch scripts (boilerplate
   source/review fields), inspect the digests, then approve only after the
   review record exists.

Writer and reviewer: Claude (Opus 5.5), same agent, in separate passes.

## Verification

`scripts/text_assets.py` PASS; undercastle, opening, contract and procedure
freezes PASS; expectation IDs unique and inventory IDs present in the contracts;
links and `git diff --check` clean; source coverage render PASS. Root
`scripts/verify.py` passed (1,482 backend tests, 3 skipped, 842/842 decodes, all
freezes including the new undercastle freeze); log `tmp/bm10-verify.log`.
