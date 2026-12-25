# Blackmarsh BM17 — undercastle revision 3 and district upgrades

## Request

"Next is BM17" (docs/adventures/blackmarsh/PLAN.md; scope in BM16_RECONCILIATION.md §4).

## Approach

1. Read the BM16 record and campaign plan, then the code BM17 touches: campaign
   state/migrations (`campaign.py`, `campaign_state.py`, `campaign_store.py`),
   the package registry, manual-save replay, trap validation and runtime, and
   the freeze manifests. Two facts shaped the grill. The own-location trap rule
   is enforced by frozen v2 validation and v3-frozen runtime. The undercastle
   catalog is frozen and part of the @2 fingerprint.
2. Grill in chat (`tactical_skills` failed to connect): frozen files, upgrade
   timing, notice, study-side text. The user chose the recommended option for all four.
3. Before any code change, record genuine BM15-engine saves through the public
   API (`engine-backend/tests/fixtures/record_bm15_saves.py`), because the BM15
   QA data had been cleaned up.
4. Implement contract v4 (route-end access, exact mirrors, text supplements), the
   @3 candidate as run-01 plus a checked patch, runtime access, the upgrade
   migration, readable retired packages, the notice, freezes and the BM17 release.
5. Tests with the genuine saves, then normal-UI journeys through Playwright MCP on
   disposable `qa.py --serve --seed-data` services.

Author and reviewer: Claude (Opus 5.5), same agent; no independent review
claimed. No images and no subagents. Record: [BM17](../docs/adventures/blackmarsh/BM17_UPGRADE.md).

## Verification

`tests/test_bm17_upgrade.py` (34) and affected campaign/undercastle suites; root
Verify (`uv run --project engine-backend --locked --group qa python scripts/verify.py`,
log `tmp/bm17-verify.log`); Playwright MCP journeys with screenshots in
`tmp/visual-checks/bm17-*.png`; hosted Verify for the exact pushed commit.
