"""Separate campaign endpoints; legacy adventures keep their existing lifecycle."""
from fastapi import APIRouter, HTTPException

from adventure.campaign import JoinDeferred, UpgradeDeferred, join_districts, upgrade_districts
from adventure.campaign_store import CampaignStore, CampaignConflict
from campaign_arcs import ArcPlaybackConflict
from campaign_combat import (
    execute_campaign_combat,
    execute_regional_combat_action,
    has_active_regional_combat,
)
import campaign_packages
from campaign_packages import package
from campaign_player import PlayerCampaignSession, portable_party, project
import campaign_api_models as m
import campaign_live_checkpoint as live_checkpoint
import campaign_manual_saves as manual
from persist import get_store
from session_runtime import current_runtime
from storage_records import RecordUnavailable

router = APIRouter()

_PACKAGE_COMPAT_ERROR_PREFIXES = (
    'campaign_package_missing:',
    'campaign_package_mismatch:',
    'campaign_package_changed:',
    'campaign_package_index_changed:',
    'campaign_text_index_changed:',
    'campaign_state_incompatible:',
    'district_join_refused:',
    'district_upgrade_refused:',
)


def store():
    return CampaignStore(get_store().root)


def active():
    return getattr(current_runtime(), 'campaign_session', None)


def require_switchable(*, resume_id=None):
    require_campaign_switchable(resume_id=resume_id)
    world = current_runtime().world_session
    if world is not None and world.mode == 'combat':
        raise HTTPException(409, 'Finish combat before switching expeditions.')


def require_campaign_switchable(*, resume_id=None):
    campaign = active()
    if campaign is not None:
        campaign.require_no_object_round()
    if campaign is not None and (campaign.state.mode == 'combat' or has_active_regional_combat(campaign)):
        # A different tab may have recovered or completed this expedition. Its
        # obsolete arena cannot accept intents, so allow rejoining that same
        # durable owner. Resume still requires explicit interrupted recovery.
        if resume_id == campaign.instance_id and arena_superseded(campaign):
            return
        raise HTTPException(409, 'Finish combat before switching expeditions.')


def arena_superseded(campaign):
    """Whether another tab has moved this expedition past our in-memory arena.

    Regional actions keep the launch revision, so a restart elsewhere shows only
    as a live checkpoint that this arena's stream did not publish.
    """
    durable, saved = store(), campaign.saved_record()
    if durable.get(campaign.instance_id).revision != saved.revision:
        return True
    stream = getattr(campaign, '_arc_combat_live', None)
    if stream is None or not has_active_regional_combat(campaign):
        return False
    index = durable.get_live_checkpoint(campaign.instance_id).index
    return (index is not None and index.revision == saved.revision
            and index.checkpoint_id != stream.parent_checkpoint_id)


def require_campaign(instance_id):
    session = active()
    if session is None or session.instance_id != instance_id:
        raise HTTPException(409, 'Resume this expedition before sending an action.')
    return session


def activate(session):
    runtime = current_runtime()
    runtime.campaign_session = session
    runtime.world_session = None
    runtime.active_save_id = None
    runtime.active_scenario_id = None  # /game/state remains the legacy response contract.


def join_registered(instance_id, *, campaign_store=None):
    """Run the explicit district upgrade, then join, migrations; defer them outside
    exploration. Returns the upgrade steps committed now (BM17), if any."""
    primary = campaign_packages.primary_package()
    campaign_store = store() if campaign_store is None else campaign_store
    steps = []
    try:
        _, steps = upgrade_districts(campaign_store, instance_id, primary, campaign_packages.registered_districts(),
                                     campaign_packages.district_upgrades())
    except UpgradeDeferred:
        pass  # Combat/recovery checkpoints upgrade after returning to exploration.
    try:
        join_districts(campaign_store, instance_id, primary, campaign_packages.registered_districts(),
                       campaign_packages.readable_districts())
    except JoinDeferred:
        pass  # Combat/recovery checkpoints join after returning to exploration.
    return steps


def resume_joined(instance_id, *, recover_interrupted=False, upgraded=()):
    upgraded = [*upgraded, *join_registered(instance_id)]
    ir, catalog, bindings, _ = package()
    session = PlayerCampaignSession.resume(store(), instance_id, ir, catalog=catalog, bindings=bindings,
        recover_interrupted=recover_interrupted, districts=campaign_packages.readable_districts())
    session.announce(campaign_packages.upgrade_notes(upgraded, session.state))
    return session


def failure(exc):
    if isinstance(exc, KeyError):
        return HTTPException(404, 'Campaign or saved party not found.')
    if isinstance(exc, RecordUnavailable):
        message = str(exc)
        if message.startswith(_PACKAGE_COMPAT_ERROR_PREFIXES):
            return HTTPException(400, message)
        return HTTPException(409, message)
    if isinstance(exc, ArcPlaybackConflict):
        return HTTPException(409, str(exc) or 'That animation has already ended. Refresh the expedition.')
    if isinstance(exc, CampaignConflict) or str(exc) in {'stale_revision', 'stale_check_decision'}:
        return HTTPException(409, 'The expedition changed. Resume its latest checkpoint before trying again.')
    if str(exc) == 'interrupted_combat_requires_explicit_recovery':
        return HTTPException(409, 'Combat was interrupted. Explicitly restore its exploration checkpoint to continue.')
    if str(exc) == 'lock_tool_required':
        return HTTPException(400, "Choose an acting hero carrying Thieves' Tools.")
    from adventure.district import WEB_DEPARTURE_BLOCKED_REASON
    player_messages = {
        'selected_reader_must_carry_bound_document': 'The reader must carry this document.',
        'living_visual_reader_required': 'The reader must be conscious and able to see.',
        'document_method_already_learned': 'This method is already learned.',
        'insufficient_carried_light': 'Light enough for the full minute is required.',
        'cache_requires_light': 'Light is required to collect this cache.',
        'disarm_tool_required': "Choose an acting hero carrying Thieves' Tools to disarm this trap.",
        'disarm_item_required': 'A living party member must carry the required item to disarm this trap.',
        'disarm_requires_light': 'Light is required to disarm this trap.',
        'campaign_web_departure': WEB_DEPARTURE_BLOCKED_REASON,
        'botanical_flight_checked_quartet_required': (
            'The tactical room map and out-of-combat flight are only available to supported '
            'level 1–5 parties (and level 3–5 Champion Fighter, Draconic Sorcerer, Life Cleric, '
            'and Thief Rogue builds for flight).'
        ),
        'botanical_runtime_checked_ground_hero_required': (
            'The tactical room map is only available to supported level 1–5 parties.'
        ),
        'botanical_runtime_lower_level_ground_only': (
            'Level 1–2 heroes must remain on the ground on the tactical room map.'
        ),
        'measured_airborne_departure_requires_actual_landing': (
            'Land all flying party members on the Room map before leaving this room.'
        ),
        'measured_object_top_departure_requires_actual_local_descent': (
            'Step down from elevated objects on the Room map before leaving this room.'
        ),
        'insufficient_gold': 'Not enough gold.',
        'no_capacity': 'No party member has enough carrying capacity for those items.',
        'quiet_move_hero_cannot_move': 'That hero cannot move right now.',
    }
    if str(exc) in player_messages:
        return HTTPException(400, player_messages[str(exc)])
    return HTTPException(400, str(exc))


def summarize(record, region, preferences, live, *, fingerprint=None):
    """Read-only expedition row with its assessed recovery choices."""
    setting_on = preferences.preferences.live_combat_autosave
    assessment = None
    if live.row_present:
        assessment = live_checkpoint.assess_live_checkpoint(
            record, region, index=live.index, row_present=True, payload=live.payload,
            current_engine_fingerprint=fingerprint or manual.engine_fingerprint(), setting_on=setting_on)
    return m.CampaignSummary(id=record.id, party_id=record.party_id, party_name=record.party_name,
        hero_names=[r.name for r in record.snapshot.state.party.records.values()], revision=record.revision,
        mode='combat' if record.interrupted_combat else record.snapshot.state.mode,
        interrupted_combat=record.interrupted_combat, live_combat_autosave=setting_on,
        recovery_options=live_checkpoint.recovery_options(record, assessment))


@router.get('/campaigns', response_model=list[m.CampaignSummary])
def list_campaigns():
    entries = store().list_entries()
    needed = any(entry.live_checkpoint is not None and entry.live_checkpoint.row_present for entry in entries)
    fingerprint = manual.engine_fingerprint() if needed else None
    return [
        m.CampaignSummary(id=entry.id, unavailable_reason=entry.unavailable_reason) if entry.record is None
        else summarize(entry.record, entry.region, entry.preferences, entry.live_checkpoint, fingerprint=fingerprint)
        for entry in entries
    ]


@router.put('/campaigns/{instance_id}/live-combat-autosave', response_model=m.CampaignSummary)
def set_live_combat_autosave(instance_id: str, body: m.LiveCombatAutosaveRequest):
    """Change the expedition's preference without advancing its revision.

    Turning it off retires the stored live fight; the current arena and the
    before-combat checkpoint are untouched.
    """
    with current_runtime()._action_lock:
        try:
            campaign_store = store()
            campaign_store.set_live_combat_autosave(instance_id, enabled=body.enabled)
            return summarize(*campaign_store.get_with_live_state(instance_id))
        except (KeyError, ValueError) as exc:
            raise failure(exc) from exc


@router.get('/campaigns/optional-arcs')
def list_optional_arcs():
    return list(campaign_packages.optional_arc_packages())


@router.get('/campaigns/active', response_model=m.CampaignView | None)
def active_campaign():
    session = active()
    if session is None:
        return None
    try:
        return project(session)
    except (KeyError, ValueError) as exc:
        raise failure(exc) from exc


@router.post('/campaigns/handover/preview', response_model=m.HandoverPreview)
def preview_campaign_handover(body: m.HandoverPreviewRequest):
    """Read-only preview of what travels on the barge to Castle Blackmarsh."""
    with current_runtime()._action_lock:
        try:
            saved = get_store().get_party(body.party_id)
            if saved.revision != body.party_revision:
                raise CampaignConflict('Saved party changed.')
            from adventure.road_handover import preview_handover
            return preview_handover(saved, get_store(), wand_bearer_id=body.wand_bearer_id)
        except (KeyError, ValueError) as exc:
            raise failure(exc) from exc


@router.post('/campaigns', response_model=m.CampaignView)
def create_campaign(body: m.CreateRequest):
    with current_runtime()._action_lock:
        require_switchable()
        try:
            saved = get_store().get_party(body.party_id)
            if saved.revision != body.party_revision:
                raise CampaignConflict('Saved party changed.')
            ir, catalog, bindings, _ = package()
            if body.handover is not None:
                from adventure.road_handover import prepare_handover_party
                party, road_memory, elapsed_rounds, last_rest_round = prepare_handover_party(
                    saved,
                    get_store(),
                    wand_bearer_id=body.handover.wand_bearer_id,
                )
            else:
                party = portable_party(saved)
                road_memory = None
                elapsed_rounds = saved.elapsed_rounds
                last_rest_round = saved.last_rest_round
            session = PlayerCampaignSession.create(
                store(), ir, party, catalog=catalog,
                bindings=bindings, party_name=saved.name, elapsed_rounds=elapsed_rounds,
                last_rest_round=last_rest_round,
                road_memory=road_memory,
                districts=campaign_packages.registered_districts(),
            )
            result = project(session, notice='A separate expedition now owns this party copy. The original saved party is unchanged.')
            activate(session)
            return result
        except (KeyError, ValueError) as exc:
            raise failure(exc) from exc


@router.post('/campaigns/{instance_id}/resume', response_model=m.CampaignView)
def resume_campaign(instance_id: str, body: m.ResumeRequest):
    with current_runtime()._action_lock:
        try:
            require_switchable(resume_id=instance_id)
            path = body.resume_path()
            if path == 'live_checkpoint':
                # Never join or upgrade districts here: that would advance the saved fight's revision.
                session = live_checkpoint.restore_live_checkpoint(store(), instance_id,
                    revision=body.revision, checkpoint_id=body.checkpoint_id, dispatch=dispatch)
                result = project(session)
                activate(session)
                return result
            if body.revision is not None and store().get(instance_id).revision != body.revision:
                # Reject a stale explicit choice before any join, upgrade or recovery commit.
                raise CampaignConflict('Campaign revision changed; reload before retrying.')
            session = resume_joined(instance_id, recover_interrupted=path == 'precombat')
            result = project(session)
            if path == 'precombat':
                # A district rewind already retired its row. A regional rewind reopens the
                # unchanged launch revision, so its abandoned fight is retired explicitly.
                store().clear_live_checkpoint(instance_id, expected_revision=session.state.revision)
            activate(session)
            return result
        except (KeyError, ValueError) as exc:
            raise failure(exc) from exc


@router.get('/campaigns/{instance_id}/state', response_model=m.CampaignView)
def campaign_state(instance_id: str):
    try:
        return project(require_campaign(instance_id))
    except (KeyError, ValueError) as exc:
        raise failure(exc) from exc


@router.get('/campaigns/{instance_id}/merchant', response_model=m.ShopView | None)
def campaign_merchant(instance_id: str, shop_id: str | None = None):
    try:
        session = require_campaign(instance_id)
        from adventure import merchants
        active_arc = session.active_regional_arc() if hasattr(session, 'active_regional_arc') else None
        return merchants.project_merchant_view(
            session.state, session.program, shop_id=shop_id, active_arc=active_arc, text_fn=session._text
        )
    except (KeyError, ValueError) as exc:
        raise failure(exc) from exc


@router.get('/campaigns/{instance_id}/quiet-movement', response_model=m.QuietMovementView | None)
def quiet_movement_state(instance_id: str, hero: str | None = None):
    with current_runtime()._action_lock:
        try:
            return require_campaign(instance_id).quiet_movement_view(hero=hero)
        except (KeyError, ValueError) as exc:
            raise failure(exc) from exc


@router.post('/campaigns/{instance_id}/intent', response_model=m.CampaignView)
def campaign_intent(instance_id: str, body: m.IntentRequest):
    with current_runtime()._action_lock:
        session = require_campaign(instance_id)
        try:
            manual.record_event(session, body, dispatch)
            return project(session)
        except (KeyError, ValueError) as exc:
            raise failure(exc) from exc


@router.post('/campaigns/{instance_id}/combat', response_model=m.CampaignView)
def campaign_combat(instance_id: str, body: m.CombatRequest):
    with current_runtime()._action_lock:
        session = require_campaign(instance_id)
        try:
            return execute_campaign_combat(session, body, dispatch=dispatch, project_view=project)
        except (KeyError, ValueError) as exc:
            raise failure(exc) from exc


def dispatch(session, request):
    if isinstance(request, m.CombatRequest):
        if has_active_regional_combat(session):
            execute_regional_combat_action(session, request)
            return
        session.combat(request.action, expected_revision=request.revision)
        return
    intent, rev = request.intent, {"expected_revision": request.revision}
    match intent:
        case m.RegionalArcIntent():
            from campaign_arcs import execute_regional_arc_intent
            execute_regional_arc_intent(session, arc=intent.arc, method=intent.method, params=intent.params, **rev)
        case m.QuietCastBegin(): session.begin_quiet_cast(intent, **rev)
        case m.QuietCastContinue(): session.continue_quiet_cast(intent, **rev)
        case m.QuietCastFinish(): session.finish_quiet_cast(intent, **rev)
        case m.QuietCastCancel(): session.cancel_quiet_cast(intent, **rev)
        case m.QuietMoveBegin(): session.begin_quiet_movement(intent, include_idle=False, **rev)
        case m.QuietMoveContinue(): session.continue_quiet_movement(intent, include_idle=False, **rev)
        case m.ObjectRoundBegin():
            session.begin_object_round(intent.action,intent.operation,
                session.object_round_frame(intent.action),confirmed=intent.confirmed,**rev)
        case m.ObjectRoundContinue():
            session.object_round_action(intent.action,transaction_id=intent.transaction_id,
                round_revision=intent.round_revision,playback_id=intent.playback_id,
                playback_epoch=intent.playback_epoch,**rev)
        case m.ObjectRoundFinish():
            session.finish_object_round(transaction_id=intent.transaction_id,
                round_revision=intent.round_revision,**rev)
        case m.Execute(): session.execute(intent.action, hero=intent.hero, confirmed=intent.confirmed, **rev)
        case m.Travel(): session.travel(intent.route, confirmed=intent.confirmed, **rev)
        case m.Talk(): session.talk(intent.actor, **rev)
        case m.TransferSource(): session.transfer_source(intent.source, intent.hero, **rev)
        case m.LeaveSource(): session.leave_source(intent.source, **rev)
        case m.CollectCache(): session.collect_cache(intent.cache, hero=intent.hero, **rev)
        case m.CollectContainer(): session.collect_container(intent.container, intent.hero, **rev)
        case m.ReadDocument(): session.read_document(intent.document, **rev)
        case m.StudyDocument(): session.study_document(intent.document, intent.hero, **rev)
        case m.Light(): session.player_light(intent.operation, intent.hero, intent.item, **rev)
        case m.Rest(): session.rest(intent.kind, **rev)
        case m.Salvage(): session.collect_salvage(intent.encounter, intent.item, hero=intent.hero, **rev)
        case m.HitDie(): session.spend_rest_die(intent.hero, **rev)
        case m.Arcane(): session.arcane_rest(intent.hero, intent.first, intent.second, intent.third, intent.fourth, intent.fifth, **rev)
        case m.SorcerousRestoration(): session.sorcerous_restoration(intent.hero, intent.amount, **rev)
        case m.RevivalIntent(): session.revivify(intent, **rev)
        case m.Heal(): session.heal(intent.hero, intent.ability, intent.target, slot_level=intent.slot_level, **rev)
        case m.UtilitySpell(): session.cast_utility(intent.hero, intent.spell, mode=intent.mode,
                                                    target=intent.target, confirmed=intent.confirmed, **rev)
        case m.Equip(): session.equip(intent.hero, intent.slot, intent.item, preset=intent.preset, **rev)
        case m.Transfer(): session.transfer_gear(intent.sender, intent.recipient, intent.item,
                                                 quality=intent.quality, **rev)
        case m.Buy(): session.buy(intent.shop, intent.offer, intent.hero, **rev)
        case m.TempleSupply(): session.buy_temple_supply(intent.item, intent.hero, **rev)
        case m.Sell(): session.sell(intent.shop, intent.hero, intent.item, quality=intent.quality, **rev)
        case m.Barter(): session.barter_trade(intent.shop, intent.buyer_hero, intent.buy, intent.sell, **rev)
        case m.Attune(): session.attune_gear(intent.hero, intent.item, intent.type, instance_id=intent.instance_id, **rev)
        case m.IdentifyItem(): session.identify_gear(intent.hero, intent.item, owner_hero=intent.owner_hero, method=intent.method, instance_id=intent.instance_id, **rev)
        case m.UseItem(): session.use_carried_item(intent.hero, intent.item, target=intent.target, instance_id=intent.instance_id, **rev)
        case m.Concede():
            if getattr(session, '_arc_combat', None) is not None:
                from campaign_arcs import concede_active_arc_combat
                concede_active_arc_combat(session, confirmed=intent.confirmed, **rev)
            else:
                session.accept_defeat(confirmed=intent.confirmed, **rev)
        case m.Switch(): session.switch_weapons(intent.hero, intent.preset, **rev)
        case m.Check(): session.decide_check(intent.decision, intent.option, **rev)
        case m.Level(): session.level_up(intent.action, **rev)
        case m.Spells(): session.choose_spells(intent.action, **rev)
        case m.Simple(type='close_document'): session.close_document(**rev)
        case m.Simple(type='finish_rest'): session.finish_rest(**rev)
        case m.Simple(type='cancel'): session.cancel(**rev)
        case m.Simple(type='recover'): session.restore_precombat(**rev)
        case _: raise ValueError('Unsupported campaign intent.')


@router.get('/campaign-saves', response_model=list[manual.Summary])
def list_manual_saves():
    return manual.ManualStore(get_store().root).summaries()


@router.post('/campaigns/{instance_id}/saves', response_model=manual.Summary)
def save_campaign(instance_id: str, body: manual.SaveRequest):
    with current_runtime()._action_lock:
        try:
            return manual.write(require_campaign(instance_id), body, get_store().root)
        except (KeyError, ValueError) as exc:
            raise failure(exc) from exc


@router.post('/campaign-saves/{save_id}/load', response_model=m.CampaignView)
def load_manual_save(save_id: str, body: manual.LoadRequest | None = None):
    with current_runtime()._action_lock:
        try:
            if active() is not None:
                active().require_no_object_round()
            # Explicit Load is permitted during campaign combat. It creates a
            # branch; the former expedition keeps its existing recovery record.
            if current_runtime().world_session is not None and current_runtime().world_session.mode == 'combat':
                raise HTTPException(409, 'Finish this adventure combat before loading a campaign save.')
            recovery = body.recovery if body is not None else 'default'
            session, result = manual.load_branch(save_id, get_store().root, store(), dispatch,
                                                 join_registered=join_registered, recovery=recovery)
            activate(session)
            return result
        except (KeyError, ValueError) as exc:
            raise failure(exc) from exc
