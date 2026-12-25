# Exploration heals: apply before the round passes; check freezes before editing

Date: 30 September 2026 (BM18).

## Symptoms

1. Design check: a heal that spent its round *before* healing would roll a death
   save for a dying target first, so a third failure could kill the hero the
   spell was cast to save, after the slot was already committed.
2. After BM18 was implemented, `check_freeze_release.py` reported
   "Frozen input changed: engine-backend/campaign_api_models.py". The player
   intent union lives in a v3-frozen file that BM17's release did not name.
3. In QA, a hero woken by Cure Wounds outside combat still showed Prone.

## Root causes

1. `district_services.elapse` ticks death saves, light fuel and timed effects for
   every round of exploration time.
2. The v3 contract freeze pins player-layer files. A release exempts only the
   paths it names, and the latest release naming a freeze is the one Verify applies.
3. `srd/dying.recover_consciousness` clears `downed`, not `prone`, and nothing in
   exploration stands a hero up. The existing Stable-recovery path behaves the same.

## Fixes

1. `district_healing.heal` spends, rolls and applies the healing (waking a downed
   target), then elapses its one round. The whole intent is one transaction.
2. A user-approved `candidate-contract-v3-bm18-release.json` supersedes BM17's and
   adds only `campaign_api_models.py`; the BM17 release test now checks the tree
   against the latest release.
3. Not fixed in BM18; recorded in `docs/adventures/blackmarsh/ENGINE_GAPS.md` as a follow-up.

## Rule

Before editing a campaign/player-layer file, grep the `*-freeze.json` manifests and
the latest `*-release.json` for it; ask for a recorded release before changing it.
When an action costs exploration time, apply its effect before `elapse` unless the
rules say the effect lands at the end.

Rules: SRD 5.2 Playing the Game → Dropping to 0 Hit Points; Spells → Cure Wounds,
`rules/SRD_CC_v5.2.pdf`. See NOTICE.
