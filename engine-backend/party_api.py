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
