"""Revision-aware regional and district campaign combat session operations (R6 P4).

Routes regional tactical combat through ONE revision- and owner-validated staged
operation (`PlayerCampaignSession.arc_combat_action` /
`campaign_arcs.stage_and_commit_arc_combat_action`), ensuring that stale campaign
revisions, stale durable owners, stale playback acknowledgments, rejected arena
actions, failed outgoing projections, or failed settlement commits cannot leak
mutations into the live arena, active unit, deployment state, pending playback,
RNG, resources, or revisions.

Preserves district campaign combat, manual save event recording, concession /
retreat flows, and existing tab/checkpoint recovery semantics unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from adventure.district import IntentError
import campaign_api_models as m
from campaign_arcs import ArcPlaybackConflict, stage_and_commit_arc_combat_action
import campaign_manual_saves as manual
import campaign_player

PLAYBACK_ACK_ACTION_TYPES: frozenset[str] = frozenset({
    "settle_move",
    "settle_combat",
    "cancel_move",
})

PLAYBACK_ENDED_DETAIL = "That animation has already ended. Refresh the expedition."


@dataclass(frozen=True)
class RegionalCombatOutcome:
    """Result of one revision-validated regional combat session operation."""

    view: m.CampaignView
    settled: bool


def has_active_regional_combat(session) -> bool:
    """Return True when the campaign session currently owns a live regional arena."""
    return getattr(session, "_arc_combat", None) is not None


def validate_playback_acknowledgment(
    game,
    action_type: str | None,
    *,
    playback_id: int | None,
    playback_epoch: str | None,
) -> None:
    """Verify playback identity and epoch for animation settlement/cancellation actions.

    Raises `ArcPlaybackConflict` (HTTP 409) before any arena mutation when the
    acknowledgment does not match the live pending animation or supplies a bool
    in place of an integer `playback_id`.
    """
    if action_type not in PLAYBACK_ACK_ACTION_TYPES:
        return
    pending = None if game is None else getattr(game, "_pending", None)
    epoch = None if game is None else getattr(game, "_playback_epoch", None)
    if (
        game is None
        or pending is None
        or isinstance(playback_id, bool)
        or playback_id != pending.id
        or playback_epoch != epoch
    ):
        raise ArcPlaybackConflict(PLAYBACK_ENDED_DETAIL)


def execute_regional_combat_action(
    session,
    request: m.CombatRequest,
    *,
    validate_playback: bool = True,
) -> RegionalCombatOutcome:
    """Execute one revision-aware staged regional combat action and atomic settlement.

    Ordering under `session._lock`:
    1. Reject non-integer `request.revision` (`stale_revision` -> HTTP 409).
    2. Normalize boolean `playback_id` so Python's `True == 1` can never match a
       pending animation ID, while still preserving revision-check precedence.
    3. Delegate to `session.arc_combat_action(...)` (or
       `stage_and_commit_arc_combat_action(...)`), which:
       - validates in-memory `session.state.revision`, durable `CampaignStore`
         owner revision, and package definition via `validate_revision_and_owner`;
       - validates `playback_id` and `playback_epoch` before touching the arena;
       - applies `request.action` on a deep-copied staged arena so rejected
         actions, invalid commands, failed outgoing projections, or failed
         settlement commits cannot leak any mutation into live state;
       - commits settlement atomically once (`put_with_region`) and clears
         `session._arc_combat` only after durable commit succeeds.
    """
    with session._lock:
        if type(request.revision) is not int:
            raise IntentError("stale_revision")
        safe_playback_id = None if isinstance(request.playback_id, bool) else request.playback_id
        arc_combat_action = getattr(session, "arc_combat_action", None)
        if callable(arc_combat_action):
            view, settled = arc_combat_action(
                request.action,
                expected_revision=request.revision,
                playback_id=safe_playback_id,
                playback_epoch=request.playback_epoch,
                validate_playback=validate_playback,
            )
        else:
            view, settled = stage_and_commit_arc_combat_action(
                session,
                request.action,
                expected_revision=request.revision,
                playback_id=safe_playback_id,
                playback_epoch=request.playback_epoch,
                validate_playback=validate_playback,
            )
        return RegionalCombatOutcome(view=view, settled=bool(settled))


def execute_campaign_combat(
    session,
    request: m.CombatRequest,
    *,
    dispatch: Callable,
    project_view: Callable | None = None,
) -> m.CampaignView:
    """Unified revision-aware entry point for `POST /campaigns/{instance_id}/combat`.

    - Active regional combat (`session._arc_combat is not None`): routes through
      `execute_regional_combat_action(...)` and returns its already-validated
      `CampaignView` without recording synthetic district manual-save events.
    - District combat (`session._arc_combat is None`): preserves district
      playback acknowledgment validation, manual-save event recording, and
      `session.combat(..., expected_revision=request.revision)` behavior.
    """
    with session._lock:
        if has_active_regional_combat(session):
            return execute_regional_combat_action(session, request).view
        validate_playback_acknowledgment(
            session._work.game,
            getattr(request.action, "type", None),
            playback_id=request.playback_id,
            playback_epoch=request.playback_epoch,
        )
        projector = campaign_player.project if project_view is None else project_view
        # While the fight goes on, the view validated before the commit is the answer:
        # the same Work, notes and packages. Everything else is projected afresh.
        session._published_combat_view = None
        try:
            manual.record_event(session, request, dispatch)
            published = session._published_combat_view
        finally:
            del session._published_combat_view
        if (
            projector is campaign_player.project
            and published is not None
            and published[0] is session._work
            and all(
                getattr(session, name, None) is None
                for name in ('_pending_check', '_pending_object_round', '_pending_quiet_cast',
                             '_pending_quiet_movement', '_arc_combat')
            )
        ):
            return published[1]
        return projector(session)


def restore_regional_live_checkpoint(
    store,
    campaign_id: str,
    *,
    revision: int,
    checkpoint_id: str,
) -> campaign_player.PlayerCampaignSession:
    """Verify and deterministically replay a stored regional live combat checkpoint (TKT-127).

    Contract (`docs/live-combat-checkpoints.md` Section 4.3):
    1. Assesses the stored row against durable `(record, region)` and fails closed
       without touching disk or live state if disabled, stale, foreign, damaged,
       build-mismatched, package-mismatched, or mismatched on `(revision, checkpoint_id)`.
    2. Replays `checkpoint.events` in an isolated `ReplayStore(origin, region=origin_region)`
       with zero disk writes (revision does not advance).
    3. On regional playback acknowledgments (`settle_move`, `settle_combat`, `cancel_move`),
       verifies `event.request.playback_id == replay._arc_combat.game._pending.id` before
       applying with `validate_playback=False` so rotated `playback_epoch` values survive
       multiple restarts.
    4. Verifies post-replay `saved_record() == record`, `saved_region() == region`,
       active arc & encounter identity, arena RNG == `checkpoint.rng`, and
       `regional_combat_digest == checkpoint.digest` BEFORE activating.
    5. On verified activation: binds `store`, rotates `_playback_epoch`, restores the
       regional in-memory stream (`_arc_combat_live`), and keeps district `_manual_events` empty.
    """
    from uuid import uuid4

    from adventure.campaign_state import RandomState
    from adventure.campaign_store import CampaignConflict
    from campaign_arcs import RegionalLiveStream, execute_regional_arc_intent
    from campaign_live_checkpoint import (
        assess_live_checkpoint,
        decode_checkpoint,
        regional_combat_digest,
    )
    import campaign_packages
    from runtime_ids import identities
    from storage_records import RecordUnavailable

    if type(revision) is not int or revision < 0:
        raise CampaignConflict("Expected revision must be a nonnegative integer.")
    record, region = store.get_with_region(campaign_id)
    if record.revision != revision:
        raise CampaignConflict("Campaign revision changed; reload before retrying.")
    setting_on = store.get_preferences(campaign_id).preferences.live_combat_autosave
    live_read = store.get_live_checkpoint(campaign_id)
    assessment = assess_live_checkpoint(
        record,
        region,
        index=live_read.index,
        row_present=live_read.row_present,
        payload=live_read.payload,
        current_engine_fingerprint=manual.engine_fingerprint(),
        setting_on=setting_on,
    )
    if assessment.status != "available":
        if assessment.status in (None, "stale"):
            raise CampaignConflict(assessment.reason or "Live combat checkpoint is no longer current.")
        raise RecordUnavailable(assessment.reason or f"live_checkpoint_unavailable:{assessment.status}")
    if assessment.owner != "regional":
        raise RecordUnavailable("live_checkpoint_owner_not_regional")
    if assessment.checkpoint_id != checkpoint_id or assessment.revision != record.revision:
        raise CampaignConflict("Live combat checkpoint identity no longer matches the stored fight.")

    checkpoint = decode_checkpoint(live_read.payload)
    if (
        checkpoint.owner != "regional"
        or checkpoint.revision != record.revision
        or checkpoint.checkpoint_id != checkpoint_id
    ):
        raise CampaignConflict("Live combat checkpoint binding mismatch.")

    replay_store = manual.ReplayStore(checkpoint.origin, region=checkpoint.origin_region)
    ir, catalog, bindings, _ = campaign_packages.package()
    replay = campaign_player.PlayerCampaignSession.resume(
        replay_store,
        campaign_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.registered_districts(),
    )

    try:
        first, rest = checkpoint.events[0], checkpoint.events[1:]
        with identities(first.identities):
            execute_regional_arc_intent(
                replay,
                arc=first.request.intent.arc,
                method=first.request.intent.method,
                params=dict(first.request.intent.params),
                expected_revision=first.request.revision,
            )
        ctx = getattr(replay, "_arc_combat", None)
        if ctx is None or ctx.arc != checkpoint.arc or ctx.encounter_id != checkpoint.encounter_id:
            raise RecordUnavailable("live_checkpoint_replay_launch_mismatch")

        for event in rest:
            ctx = getattr(replay, "_arc_combat", None)
            if ctx is None or getattr(ctx, "game", None) is None:
                raise RecordUnavailable("live_checkpoint_replay_arena_ended")
            action_type = getattr(event.request.action, "type", None)
            if action_type in PLAYBACK_ACK_ACTION_TYPES:
                pending = getattr(ctx.game, "_pending", None)
                if (
                    pending is None
                    or isinstance(event.request.playback_id, bool)
                    or event.request.playback_id != pending.id
                ):
                    raise RecordUnavailable("live_checkpoint_replay_playback_mismatch")
            with identities(event.identities):
                outcome = execute_regional_combat_action(
                    replay, event.request, validate_playback=False
                )
            if outcome.settled:
                raise RecordUnavailable("live_checkpoint_replay_unexpected_settlement")

        ctx = getattr(replay, "_arc_combat", None)
        if (
            ctx is None
            or getattr(ctx, "game", None) is None
            or ctx.arc != checkpoint.arc
            or ctx.encounter_id != checkpoint.encounter_id
        ):
            raise RecordUnavailable("live_checkpoint_replay_context_mismatch")
        if replay.saved_record() != record or replay.saved_region() != region:
            raise RecordUnavailable("live_checkpoint_replay_record_mismatch")
        if RandomState.capture(ctx.game.rng.getstate()) != checkpoint.rng:
            raise RecordUnavailable("live_checkpoint_replay_rng_mismatch")
        if region is None:
            raise RecordUnavailable("live_checkpoint_replay_digest_mismatch")
        digest_ok = any(
            regional_combat_digest(
                replay,
                region=region,
                digest_kind=checkpoint.digest_kind,
                region_shape=shape,
            )
            == checkpoint.digest
            for shape in ("v8", *region.historical_digest_shapes())
        )
        if not digest_ok:
            raise RecordUnavailable("live_checkpoint_replay_digest_mismatch")
    except RecordUnavailable:
        raise
    except Exception as exc:
        raise RecordUnavailable(f"live_checkpoint_replay_failed:{exc}") from exc

    # Verified activation: attach durable store, rotate playback_epoch, restore regional stream.
    replay._store = store
    replay._arc_combat.game._playback_epoch = str(uuid4())
    replay._arc_combat_live = RegionalLiveStream(
        origin=checkpoint.origin.model_copy(deep=True),
        origin_region=checkpoint.origin_region.model_copy(deep=True),
        events=[event.model_copy(deep=True) for event in checkpoint.events],
        parent_checkpoint_id=checkpoint.checkpoint_id,
    )
    replay._manual_origin = replay.saved_record()
    replay._manual_events = []
    return replay
