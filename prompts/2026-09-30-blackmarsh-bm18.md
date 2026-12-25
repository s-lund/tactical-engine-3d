# Blackmarsh BM18 — exploration healing

## Request

"is BM18 next?" then "yes, start BM18" (scope in
docs/adventures/blackmarsh/BM16_RECONCILIATION.md §4).

## Approach

1. Read the ability-creation skill and contract checklist, the SRD 5.2 entries
   (Healing Word, Cure Wounds, Potion of Healing, Disciple of Life, Casting Time,
   Healing), and the code BM18 touches: the combat heal resolver (`game.py`
   `_resolve_heal`), district transactions (`adventure/district.py`), exploration
   time (`district_services.elapse`), stashes and the player projection.
2. Grill in chat (`tactical_skills` failed to connect): time cost, upcasting,
   potion access, Healing Word sight. The user chose the recommended option each time.
3. Implement `adventure/district_healing.py`, `DistrictRuntime.heal`, the `heal`
   intent, projection rows and the HUD Healing section; tests first against the
   service, then the campaign transaction, restart and API.
4. A second grill question when the frozen `campaign_api_models.py` blocked
   Verify: the user chose a recorded BM18 release.
5. Normal-UI check through Playwright MCP on disposable `qa.py --serve
   --seed-data tmp/bm17-seed-data` services (3048/8048).

Author and reviewer: Claude (Opus 5.5), same agent; no independent review
claimed. No images, no new art (existing ability icons) and no subagents.
Record: [BM18](../docs/adventures/blackmarsh/BM18_EXPLORATION_HEALING.md).

## Verification

`tests/test_bm18_exploration_healing.py` (16) and the BM17 release test; root
Verify (`uv run --project engine-backend --locked --group qa python scripts/verify.py`,
log `tmp/bm18-verify.log`); Playwright MCP screenshots `tmp/visual-checks/bm18-*.png`.
