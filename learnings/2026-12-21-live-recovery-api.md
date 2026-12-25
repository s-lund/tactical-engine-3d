# Live recovery over HTTP (TKT-128)

## Reading a regional view changed what replay had to match

`GameSession.to_state()` refreshes visible cells and adds them to
`discovered_cells`. District projections run on a copy. Regional projections ran on
the live arena, so each HTTP response changed state that no recorded event
described. The next checkpoint hashed that discovery, replay started without it,
and restore failed with `live_checkpoint_replay_digest_mismatch`.

The TKT-127 tests called the engine directly and drew no view before confirming
deployment, so they passed. Any fight driven through the API failed.

**Fix:** project the arena once inside the launch and inside each staged action.
Copying it in the view builder instead would have left `visible_cells` unset on the
live arena, and movement and targeting read that field.

**Rule:** test replay through the public route, restarting after every request.
State that a read refreshes must belong to a recorded event.

## A regional revision does not identify the latest arena

Regional actions keep the launch revision. A second tab could restore the fight and
advance it, leaving the first tab unable to act (its checkpoint was no longer the
parent) or resume (the revisions still matched). Rejoin now also compares the stored
checkpoint identity with the one this arena published.

Coverage: `engine-backend/tests/test_campaign_live_recovery_api.py`.
