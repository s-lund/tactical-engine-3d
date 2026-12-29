"""Named-party endpoints. Only the backend chooses ownership and checkpoint branches."""
from uuid import uuid4

from fastapi import APIRouter, HTTPException

from adventure.catalog import ADVENTURE_FILES, load_adventure
from adventure.world import WorldSession
from models import PartyCreateRequest, PartyAdventureRequest, PartyRenameRequest, SavedParty, GameState
from parties import begin_adventure, checkpoint, new_party, save_world
from persist import get_store, now_iso

router = APIRouter()


def lookup(party_id: str) -> SavedParty:
    try:
        return get_store().get_party(party_id)
    except KeyError as exc:
        raise HTTPException(404, 'Party not found') from exc


def require_exploration(*, allow_all_down_recovery: bool = False):
    import main
    from campaign_api import require_campaign_switchable
    require_campaign_switchable()
    world = main.current_runtime().world_session
    if world is not None and world.mode == 'combat':
        if allow_all_down_recovery and world.party_all_down_in_combat():
            return
        raise HTTPException(409, 'Finish combat before switching parties or adventures.')


def activate(world: WorldSession, save_id: str, scenario_id: str, notice: str | None = None) -> GameState:
    import main
    main.current_runtime().campaign_session = None
    main.current_runtime().world_session = world
    main.current_runtime().active_save_id, main.current_runtime().active_scenario_id = save_id, scenario_id
    state = main.decorate(world.to_state())
    state.party_notice = notice
    return state


@router.get('/parties', response_model=list[SavedParty])
def list_parties():
    return get_store().list_parties()


@router.post('/parties', response_model=SavedParty)
def create_party(body: PartyCreateRequest):
    import main
    with main.current_runtime()._action_lock:
        try:
            party = new_party(body.name, main._load_party(body.character_ids))
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return get_store().put_party(party)


@router.get('/parties/{party_id}', response_model=SavedParty)
def get_party(party_id: str):
    return lookup(party_id)


@router.patch('/parties/{party_id}', response_model=SavedParty)
def rename_party(party_id: str, body: PartyRenameRequest):
    import main
    with main.current_runtime()._action_lock:
        party = lookup(party_id)
        if party.revision != body.revision:
            raise HTTPException(409, 'Party changed. Refresh before renaming it.')
        if not body.name.strip():
            raise HTTPException(400, 'Give your party a name.')
        party.name, party.updated_at = body.name.strip(), now_iso()
        if main.current_runtime().world_session is not None and main.current_runtime().world_session.saved_party is not None and main.current_runtime().world_session.saved_party.id == party.id:
            main.current_runtime().world_session.saved_party.name = party.name
        # A rename changes neither the checkpoint's progress nor its revision.
        return get_store().put_party(party)


@router.post('/parties/{party_id}/adventures', response_model=GameState)
def start_adventure(party_id: str, body: PartyAdventureRequest):
    import main
    with main.current_runtime()._action_lock:
        require_exploration()
        if body.scenario_id not in ADVENTURE_FILES:
            raise HTTPException(400, 'Choose a playable adventure for this party.')
        party = lookup(party_id)
        if party.revision != body.revision:
            raise HTTPException(409, 'Party has newer progress. Refresh before departing.')
        if main.current_runtime().world_session is not None and main.current_runtime().world_session.saved_party is not None:
            main.autosave()
            party = lookup(party_id)
        world = begin_adventure(party, body.scenario_id)
        save_id = str(uuid4())
        updated, save = checkpoint(world, world.saved_party, save_id, body.scenario_id)
        get_store().commit_party(updated, save)
        world.saved_party = updated
        return activate(world, save_id, body.scenario_id, 'Party progress and supplies carried into this adventure.')


def _build_road_state(party: SavedParty):
    import main
    import campaign_api_models as m
    from adventure.road_handover import party_needs_handover
    from adventure.road_memory import collect_party_road_stops
    from adventure.road_remarks import road_text
    from adventure.road_story_cards import (
        ASH_RIVER_ROUTE,
        ASH_VALLEY_MAP_URL,
        CASTLE_SCENARIO_ID,
        ROAD_STORY_CARDS,
        TRACK_NORTH_URL,
    )

    store = get_store()
    stops_map = collect_party_road_stops(party, store)
    world = main.current_runtime().world_session
    active_stop_id: str | None = None
    leave_warning: str | None = None
    if (
        world is not None
        and world.saved_party is not None
        and world.saved_party.id == party.id
        and main.current_runtime().active_scenario_id in {'drowned_mill', 'hollowbeck'}
    ):
        active_stop_id = main.current_runtime().active_scenario_id
        if active_stop_id == 'hollowbeck' and 'flag.quest_accepted' in world.flags and 'flag.quest_complete' not in world.flags and 'flag.too_late' not in world.flags:
            leave_warning = road_text('road.leave.warning_hollowbeck')
        else:
            leave_warning = road_text('road.leave.warning')

    outcome_labels = {
        'drowned_mill': {
            'completed': 'Settled',
            'abandoned': 'Left behind',
            'failed': 'Fallen',
        },
        'hollowbeck': {
            'saved': 'Prisoners brought home',
            'vale_stopped': 'Vale stopped',
            'bargain': 'Bargain struck',
            'left_alone': 'Left unsettled',
            'too_late': 'Six days ran out',
            'abandoned': 'Abandoned',
            'none': 'Passed by',
        },
    }

    stop_views: list[m.RoadStopView] = []
    for card in ROAD_STORY_CARDS:
        if card.stage == 'campaign_destination':
            stop_views.append(
                m.RoadStopView(
                    id=card.id,
                    stage=card.stage,
                    title=card.title,
                    place_label=card.place_label,
                    hex_id=card.hex_id,
                    summary=road_text(card.summary_text_id),
                    x=card.map_pin.x,
                    y=card.map_pin.y,
                    status='available',
                    can_enter=True,
                )
            )
            continue

        recorded = stops_map.get(card.id)
        if active_stop_id == card.id:
            status = 'active'
            can_enter = False
            reason = 'Currently at this stop.'
            outcome_label = 'In progress'
        elif recorded is not None:
            status = recorded.status
            can_enter = False
            reason = 'Each stop on the road can be played once.'
            if card.id == 'drowned_mill':
                outcome_label = 'Mill running' if recorded.mill_running else outcome_labels['drowned_mill'].get(recorded.status, 'Visited')
            elif card.id == 'hollowbeck':
                outcome_label = outcome_labels['hollowbeck'].get(recorded.hollowbeck_outcome, 'Visited')
            else:
                outcome_label = recorded.status.title()
        else:
            status = 'available'
            can_enter = True
            reason = None
            outcome_label = None

        stop_views.append(
            m.RoadStopView(
                id=card.id,
                stage=card.stage,
                title=card.title,
                place_label=card.place_label,
                hex_id=card.hex_id,
                summary=road_text(card.summary_text_id),
                x=card.map_pin.x,
                y=card.map_pin.y,
                status=status,
                can_enter=can_enter,
                reason=reason,
                outcome_label=outcome_label,
            )
        )

    # River marker position along ASH_RIVER_ROUTE (0=Southland, 1=Mill, 3=Hollowbeck, 4=Marsh mouth).
    if 'hollowbeck' in stops_map or active_stop_id == 'hollowbeck':
        marker_index = 4 if 'hollowbeck' in stops_map and active_stop_id is None else 3
    elif 'drowned_mill' in stops_map or active_stop_id == 'drowned_mill':
        marker_index = 2 if 'drowned_mill' in stops_map and active_stop_id is None else 1
    else:
        marker_index = 0

    intro_seen = bool(
        (party.road_progress is not None and party.road_progress.intro_seen)
        or bool(stops_map)
        or active_stop_id is not None
    )
    return m.RoadStateView(
        party_id=party.id,
        party_name=party.name,
        party_revision=party.revision,
        intro_seen=intro_seen,
        intro_title=road_text('road.intro.title'),
        intro_text=road_text('road.intro.track'),
        track_art_url=TRACK_NORTH_URL,
        map_art_url=ASH_VALLEY_MAP_URL,
        route_waypoints=[[x, y] for x, y in ASH_RIVER_ROUTE],
        marker_index=marker_index,
        stops=stop_views,
        needs_handover=party_needs_handover(party, store) or bool(party.road_progress and party.road_progress.entered_via_road),
        active_stop_id=active_stop_id,
        leave_warning=leave_warning,
    )


import campaign_api_models as _cm


@router.get('/parties/{party_id}/road', response_model=_cm.RoadStateView)
def get_party_road(party_id: str):
    import main
    with main.current_runtime()._action_lock:
        party = lookup(party_id)
        return _build_road_state(party)


@router.post('/parties/{party_id}/road/intro-seen', response_model=_cm.RoadStateView)
def mark_road_intro_seen(party_id: str):
    import main
    from adventure.road_memory import PartyRoadProgress
    with main.current_runtime()._action_lock:
        party = lookup(party_id)
        progress = party.road_progress.model_copy(deep=True) if party.road_progress is not None else PartyRoadProgress()
        progress.entered_via_road = True
        progress.intro_seen = True
        party.road_progress = progress
        party.updated_at = now_iso()
        get_store().put_party(party)
        return _build_road_state(party)


@router.post('/parties/{party_id}/road/start', response_model=GameState)
def start_road_stop(party_id: str, body: _cm.RoadStartRequest):
    """Launch a road stop once-only (DESIGN.md §2 & Appendix)."""
    import main
    from adventure.road_memory import PartyRoadProgress, collect_party_road_stops
    with main.current_runtime()._action_lock:
        require_exploration()
        party = lookup(party_id)
        if party.revision != body.revision:
            raise HTTPException(409, 'Party has newer progress. Refresh before departing.')
        store = get_store()
        recorded = collect_party_road_stops(party, store)
        if body.scenario_id in recorded:
            raise HTTPException(409, 'This stop on the road can only be played once.')
        if main.current_runtime().world_session is not None and main.current_runtime().world_session.saved_party is not None:
            main.autosave()
            party = lookup(party_id)
        progress = party.road_progress.model_copy(deep=True) if party.road_progress is not None else PartyRoadProgress()
        progress.entered_via_road = True
        progress.intro_seen = True
        party.road_progress = progress
        world = begin_adventure(party, body.scenario_id)
        save_id = str(uuid4())
        updated, save = checkpoint(world, world.saved_party, save_id, body.scenario_id)
        store.commit_party(updated, save)
        world.saved_party = updated
        return activate(world, save_id, body.scenario_id, 'On the road north: progress and supplies carried into this stop.')


@router.post('/parties/{party_id}/road/leave', response_model=_cm.RoadStateView)
def leave_road_stop(party_id: str, body: _cm.RoadLeaveRequest):
    """Leave an active road adventure outside combat, locking that stop permanently."""
    import main
    from adventure.road_memory import PartyRoadProgress, extract_stop_record
    with main.current_runtime()._action_lock:
        require_exploration()
        party = lookup(party_id)
        if party.revision != body.revision:
            raise HTTPException(409, 'Party has newer progress. Refresh before returning to the road.')
        rt = main.current_runtime()
        world = rt.world_session
        scenario_id = rt.active_scenario_id
        if world is None or world.saved_party is None or world.saved_party.id != party.id or scenario_id not in {'drowned_mill', 'hollowbeck'}:
            raise HTTPException(409, 'This party is not currently inside a road adventure.')
        if not body.confirmed:
            raise HTTPException(400, 'Confirm leaving this stop before returning to the Ash valley road.')
        save_id = rt.active_save_id or str(uuid4())
        updated, save = checkpoint(world, party, save_id, scenario_id)
        progress = updated.road_progress.model_copy(deep=True) if updated.road_progress is not None else PartyRoadProgress()
        progress.entered_via_road = True
        progress.intro_seen = True
        progress.completed_stops[scenario_id] = extract_stop_record(
            scenario_id,
            save.world,
            save_id=save.id,
            recorded_at=updated.updated_at,
        )
        updated.road_progress = progress
        updated.active_save_id = None
        save.party_snapshot = updated
        get_store().commit_party(updated, save)
        rt.world_session = None
        rt.active_save_id = None
        rt.active_scenario_id = None
        return _build_road_state(updated)


def load_party_save(save_id: str) -> GameState:
    """Resume the latest checkpoint or fork an older party snapshot, never merge timelines."""
    import main
    with main.current_runtime()._action_lock:
        require_exploration(allow_all_down_recovery=True)
        store = get_store()
        try:
            save = store.get_save(save_id)
        except KeyError as exc:
            raise HTTPException(404, 'Save not found') from exc
        if save.party_snapshot is None or save.world is None:
            raise HTTPException(409, 'This save needs to be imported as a party first.')
        if save.world.mode != 'explore':
            raise HTTPException(409, 'Cannot load a combat checkpoint.')
        party = save.party_snapshot.model_copy(deep=True)
        try:
            latest = store.get_party(party.id)
        except KeyError:
            latest = None
        branch = latest is None or latest.active_save_id != save.id or latest.revision != party.revision
        if branch:
            party.id = str(uuid4())
            party.name = f'{party.name} (branch)'
            party.revision = 0
            save_id = str(uuid4())
        elif latest is not None:
            party.name = latest.name
        world = WorldSession(ir=load_adventure(save.scenario_id), party=party.members, snapshot=save.world)
        world.saved_party = party
        if branch:
            updated, branch_save = checkpoint(world, party, save_id, save.scenario_id)
            store.commit_party(updated, branch_save)
            world.saved_party = updated
        return activate(world, save_id, save.scenario_id,
            'Older checkpoint resumed as a separate party branch. Later progress is unchanged.' if branch else None)


@router.post('/saves/{save_id}/import-party', response_model=GameState)
def import_legacy_save(save_id: str):
    import main
    with main.current_runtime()._action_lock:
        require_exploration(allow_all_down_recovery=True)
        store = get_store()
        try:
            save = store.get_save(save_id)
        except KeyError as exc:
            raise HTTPException(404, 'Save not found') from exc
        if save.party_snapshot is not None:
            return load_party_save(save_id)
        if save.world is None or save.world.mode != 'explore':
            raise HTTPException(409, 'This save has no exploration checkpoint to import.')
        try:
            members = main._load_party(save.party_ids)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        world = WorldSession(ir=load_adventure(save.scenario_id), party=members, snapshot=save.world)
        world.reconcile_stash_transfers(save.stash_transfers)
        party = new_party('Imported party', members)
        world.hero_xp = {m.id: save.world.party_xp // len(members) for m in members}
        world.xp_remainder = save.world.party_xp % len(members)
        world.entry_earned_levels = dict(save.world.entry_earned_levels)
        party.adventure_history = [save.scenario_id]
        new_id = str(uuid4())
        updated, imported = checkpoint(world, party, new_id, save.scenario_id)
        store.commit_party(updated, imported)
        world.saved_party = updated
        return activate(world, new_id, save.scenario_id,
            'Imported as an independent party. The original save and hero library are unchanged.')
