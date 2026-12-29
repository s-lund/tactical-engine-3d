from __future__ import annotations
import os
from demo_catalog import SPECIAL_DEMOS

from threading import RLock
from session_runtime import current_runtime, SessionMiddleware
from storage_records import RecordUnavailable
from fastapi.responses import JSONResponse

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from adventure.catalog import list_adventures, load_adventure, normalize_adventure
from adventure.world import WorldSession
from game import GameSession
from consumables import ConsumableStock
from models import (
    ActionRequest,
    Cardinal,
    CharacterDraft,
    CharacterAppearanceUpdate,
    CharacterOptions,
    CharacterRecord,
    EncounterKind,
    GameStartRequest,
    GameState,
    SaveRecord,
    SaveSummary,
    ScenarioView,
    SpellChoiceView,
)
from persist import get_store, new_save_id, now_iso
from srd.character import character_options, finalize_character

app = FastAPI(title="Tactical Engine Backend", version="0.1.0")
app.add_middleware(SessionMiddleware)


@app.exception_handler(RecordUnavailable)
async def unavailable_record(request: Request, exc: RecordUnavailable):
    return JSONResponse({'detail': str(exc)}, status_code=409)


@app.exception_handler(OSError)
async def storage_failure(request: Request, exc: OSError):
    return JSONResponse({'detail': 'Could not read or save progress. Check storage and retry; existing records were preserved.'}, status_code=503)

_extra_cors = [o.strip() for o in os.environ.get("ENGINE_CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", *_extra_cors],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-State-Revision", "X-Game-Incarnation"],
)

session = GameSession()
world_session: WorldSession | None = None
campaign_session = None
active_save_id: str | None = None
active_scenario_id: str | None = None
_action_lock = RLock()


def _truthy_query(raw: str) -> bool:
    return raw.strip().lower() in ("1", "true", "yes", "on")


def decorate(state: GameState) -> GameState:
    state.state_revision = getattr(current_runtime(), 'revision', 0)
    state.session_instance = getattr(current_runtime(), 'incarnation', None)
    game = current_runtime().world_session.game if current_runtime().world_session else current_runtime().session
    state.playback_epoch = game._playback_epoch
    state.save_id = current_runtime().active_save_id
    state.scenario_id = current_runtime().active_scenario_id
    state.can_save = (
        current_runtime().world_session is not None
        and current_runtime().world_session.mode == "explore"
        and state.pending_decision is None
        and current_runtime().active_save_id is not None
    )
    if current_runtime().world_session is not None and current_runtime().world_session.saved_party is not None:
        from parties import money_label, world_money
        state.saved_party_id = current_runtime().world_session.saved_party.id
        state.saved_party_name = current_runtime().world_session.saved_party.name
        if state.world is not None:
            state.world.currency_display = money_label(world_money(current_runtime().world_session))
    return state


def _load_party(party_ids: list[str]) -> list[CharacterRecord]:
    if not party_ids:
        raise ValueError("Pick at least one character")
    if len(party_ids) > 4:
        raise ValueError("Party may have at most 4 characters")
    if len(set(party_ids)) != len(party_ids):
        raise ValueError("A character cannot occupy two party slots")
    store = get_store()
    records: list[CharacterRecord] = []
    for character_id in party_ids:
        try:
            records.append(store.get_character(character_id))
        except KeyError as exc:
            raise ValueError(f"Unknown character: {character_id}") from exc
    return records


def _write_character_hp() -> None:
    if current_runtime().world_session is None:
        return
    store = get_store()
    for slot in current_runtime().world_session.party_slots:
        if slot.record is None:
            continue
        try:
            stored = store.get_character(slot.id)
        except KeyError:
            continue
        stored.hp, stored.hp_max = current_runtime().world_session.party_hp.get(
            slot.id, (stored.hp, stored.hp_max)
        )
        stored.equipped = slot.record.equipped.model_copy(deep=True)
        stored.carried = [item.model_copy(deep=True) for item in slot.record.carried]
        from copy import deepcopy
        stored.light_state = deepcopy(slot.record.light_state)
        unit = current_runtime().world_session._resource_units().get(slot.id)
        if unit is not None:
            from srd.spells_l4_l6.magic_jar import own, possessing
            stored.class_level = unit.class_level
            stored.lore_skills = list(unit.lore_skills)
            stored.metamagic_choices = unit.metamagic_choices
            stored.hunters_prey = unit.hunters_prey
            stored.style_choice_level = unit.style_choice_level
            stored.rogue_language = unit.rogue_language
            stored.level_four_feat = unit.level_four_feat
            stored.advancement_feats = dict(unit.advancement_feats)
            stored.level_choices = dict(unit.level_choices)
            stored.magical_discoveries = list(unit.magical_discoveries)
            from srd.magic_initiate import grants_of
            stored.magic_initiate = grants_of(unit)
            stored.draconic_hp_levels = unit.draconic_hp_levels
            stored.mastery_weapons = list(unit.mastery_weapons)
            stored.wild_shape_forms = None if unit.wild_shape_forms is None else list(unit.wild_shape_forms)
            for score in ('strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'):
                setattr(stored, score, own(unit, score))
            if possessing(unit):  # Magic Jar: the library hero keeps their own body.
                stored.hp, stored.hp_max = own(unit, 'hp'), own(unit, 'hp_max')
            stored.skills = list(unit.skills)
            stored.tools = list(unit.tools)
            stored.expertise_skills = list(unit.expertise_skills)
            stored.languages = list(unit.languages)
            stored.subclass = unit.subclass
            stored.fighting_style = unit.fighting_style
        if unit is not None and unit.spell_selection is not None:
            stored.spell_selection = unit.spell_selection.model_copy(deep=True)
            stored.spell_selection_level = unit.spell_selection_level
            stored.class_level = unit.class_level
            stored.granted_abilities = list(unit.granted_abilities)
        store.put_character(stored)


def _persist_character_stash(record: CharacterRecord) -> None:
    if current_runtime().world_session is not None and current_runtime().world_session.saved_party is not None:
        return  # The party checkpoint owns this stash; never write its library template.
    store = get_store()
    try:
        stored = store.get_character(record.id)
    except KeyError as exc:
        raise ValueError("Character no longer exists; cannot save personal stash") from exc
    stored.stash = list(record.stash)
    if current_runtime().world_session is not None and current_runtime().world_session.mode == "explore" and current_runtime().active_save_id:
        save = store.get_save(current_runtime().active_save_id)
        save.world = current_runtime().world_session.snapshot()
        save.stash_transfers = dict(current_runtime().world_session.stash_transfers)
        save.updated_at = now_iso()
        store.commit_stash_transfer(stored, save)
    else:
        store.put_character(stored)


def autosave() -> None:
    if current_runtime().world_session is None or current_runtime().active_save_id is None:
        return
    if current_runtime().world_session.mode != "explore":
        return
    if current_runtime().world_session.game.pending_decision is not None:
        return
    if current_runtime().world_session.saved_party is not None:
        from parties import save_world
        save_world(get_store(), current_runtime().world_session, current_runtime().active_save_id, current_runtime().active_scenario_id)
        return
    store = get_store()
    try:
        current = store.get_save(current_runtime().active_save_id)
    except KeyError:
        return
    current.world = current_runtime().world_session.snapshot()
    current.updated_at = now_iso()
    current.party_names = [slot.name for slot in current_runtime().world_session.party_slots]
    store.put_save(current)
    _write_character_hp()


def _new_save(scenario_id: str, party: list[CharacterRecord], title: str) -> str:
    save_id = new_save_id()
    world = current_runtime().world_session.snapshot() if current_runtime().world_session is not None else None
    record = SaveRecord(
        id=save_id,
        title=title,
        scenario_id=scenario_id,
        party_ids=[record.id for record in party],
        party_names=[record.name for record in party],
        updated_at=now_iso(),
        world=world,
    )
    get_store().put_save(record)
    current_runtime().active_save_id = save_id
    return save_id


@app.post("/game/init", response_model=GameState)
def game_init(
    request: Request,
    encounter: EncounterKind = "attacking",
    approach: Cardinal = "S",
    projectile_demo: bool = False,
    downed_demo: bool = False,
    bandit_demo: bool = False,
    fire_bolt_demo: bool = False,
    sacred_flame_demo: bool = False,
    guidance_demo: bool = False,
    thaumaturgy_demo: bool = False,
    bless_demo: bool = False,
    cure_wounds_demo: bool = False,
    guiding_bolt_demo: bool = False,
    shield_of_faith_demo: bool = False,
    sneak_preview_demo: bool = False,
    adventure: str | None = Query(default=None),
) -> GameState:
    from campaign_api import require_campaign_switchable
    require_campaign_switchable()
    current_runtime().campaign_session = None
    current_runtime().active_save_id = None
    adventure_id = normalize_adventure(adventure)
    if adventure_id in {"drowned_mill", "hollowbeck"}:
        current_runtime().world_session = WorldSession(ir=load_adventure(adventure_id))
        current_runtime().active_scenario_id = adventure_id
        return decorate(current_runtime().world_session.to_state())
    current_runtime().world_session = None
    current_runtime().active_scenario_id = "sandbox"
    state = current_runtime().session.reset(encounter=encounter, approach=approach)
    demos = (
        (projectile_demo, current_runtime().session.place_projectile_demo),
        (fire_bolt_demo, current_runtime().session.place_fire_bolt_demo),
        (downed_demo, current_runtime().session.place_downed_demo),
        (bandit_demo, current_runtime().session.place_bandit_demo),
        (sacred_flame_demo, current_runtime().session.place_sacred_flame_demo),
        (guidance_demo, current_runtime().session.place_guidance_demo),
        (thaumaturgy_demo, current_runtime().session.place_thaumaturgy_demo),
        (bless_demo, current_runtime().session.place_bless_demo),
        (cure_wounds_demo, current_runtime().session.place_cure_wounds_demo),
        (guiding_bolt_demo, current_runtime().session.place_guiding_bolt_demo),
        (shield_of_faith_demo, current_runtime().session.place_shield_of_faith_demo),
        (sneak_preview_demo, current_runtime().session.place_sneak_preview_demo),
    )
    for flag, place in demos:
        if flag:
            place()
            return decorate(current_runtime().session.to_state())
    specials = {key: getattr(current_runtime().session, method) for key, method in SPECIAL_DEMOS.items()}
    for key, raw in request.query_params.multi_items():
        if not key.endswith("_demo") or not _truthy_query(raw):
            continue
        stem = key[: -len("_demo")]
        placer = specials.get(stem)
        if placer is not None:
            placer()
            return decorate(current_runtime().session.to_state())
        if current_runtime().session.place_ability_demo(stem):
            return decorate(current_runtime().session.to_state())
    current_runtime().session.ai_policy = "tactical"
    current_runtime().session.begin_deployment()
    return decorate(current_runtime().session.to_state())


@app.get("/game/state", response_model=GameState)
def game_state() -> GameState:
    if current_runtime().world_session is not None:
        return decorate(current_runtime().world_session.to_state())
    return decorate(current_runtime().session.to_state())


@app.post("/game/action", response_model=GameState)
def game_action(request: ActionRequest) -> GameState:
    # Two heroes cannot concurrently spend the last item or overwrite a stash.
    with current_runtime()._action_lock:
        return _game_action(request)


def _game_action(request: ActionRequest) -> GameState:
    if getattr(current_runtime(), 'campaign_session', None) is not None:
        raise HTTPException(409, 'Use the active expedition controls for this campaign.')
    rollback = None
    try:
        if current_runtime().world_session is not None:
            if current_runtime().world_session.saved_party is not None:
                from copy import deepcopy
                if get_store().get_party(current_runtime().world_session.saved_party.id).revision != current_runtime().world_session.saved_party.revision:
                    raise HTTPException(409, 'Party has newer progress. Resume its latest checkpoint.')
                rollback = deepcopy(current_runtime().world_session)
            current_runtime().world_session.persist_stash = _persist_character_stash
            state = current_runtime().world_session.apply(request.action)
            transferred = request.action.type == "world" and request.action.action_id.startswith("stash:")
            if current_runtime().world_session.mode == "explore" and (not transferred or current_runtime().world_session.saved_party is not None):
                autosave()
            return decorate(state)
        return decorate(current_runtime().session.apply(request.action))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OSError as exc:
        if rollback is not None:
            current_runtime().world_session = rollback
        raise HTTPException(status_code=503, detail="Could not save inventory; check storage and try again") from exc


@app.get("/meta/spell-options", response_model=SpellChoiceView)
def meta_spell_options(class_id: str, divine_order: str = '', primal_order: str = '') -> SpellChoiceView:
    from srd.kits import SANDBOX_BY_CLASS
    from srd.spell_access import choice_view
    if class_id not in SANDBOX_BY_CLASS:
        raise HTTPException(status_code=400, detail='Unknown playable class.')
    return choice_view(class_id, divine_order=divine_order, primal_order=primal_order)


@app.get("/meta/character-options", response_model=CharacterOptions)
def meta_character_options() -> CharacterOptions:
    return character_options()


@app.get('/meta/appearances')
def meta_appearances():
    from character_art import appearance_options
    return appearance_options()


@app.get('/meta/portraits', include_in_schema=False)
def meta_portraits():
    from character_art import portrait_options
    return portrait_options()


@app.get("/meta/scenarios", response_model=list[ScenarioView])
def meta_scenarios() -> list[ScenarioView]:
    return list_adventures()


@app.get("/meta/adventure-packages")
def meta_adventure_packages() -> list[dict]:
    from adventure.catalog import inspect_registered_adventures
    return [item.model_dump() for item in inspect_registered_adventures()]


@app.get("/game/adventures", response_model=list[ScenarioView])
def game_adventures() -> list[ScenarioView]:
    return list_adventures()


@app.get("/characters", response_model=list[CharacterRecord])
def list_characters() -> list[CharacterRecord]:
    return get_store().list_characters()


@app.post("/characters", response_model=CharacterRecord)
def create_character(draft: CharacterDraft) -> CharacterRecord:
    try:
        record = finalize_character(draft)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return get_store().put_character(record)


@app.post("/characters/preview")
def preview_character(draft: CharacterDraft) -> dict[str, object]:
    """Resolve exactly as Create does, without allocating an ID or writing storage."""
    from srd.character import armor_class
    try:
        record = finalize_character(draft, character_id="preview")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"record": record.model_dump(), "armor_class": armor_class(record)}


@app.get("/characters/{character_id}", response_model=CharacterRecord)
def get_character(character_id: str) -> CharacterRecord:
    try:
        return get_store().get_character(character_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Character not found") from exc


@app.patch("/characters/{character_id}", response_model=CharacterRecord)
def patch_character(character_id: str, draft: CharacterDraft) -> CharacterRecord:
    store = get_store()
    try:
        existing = store.get_character(character_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Character not found") from exc
    try:
        record = finalize_character(draft, character_id=character_id)
        record.stash = list(existing.stash)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return store.put_character(record)


@app.patch("/characters/{character_id}/appearance", response_model=CharacterRecord)
def patch_character_appearance(character_id: str, choice: CharacterAppearanceUpdate) -> CharacterRecord:
    """Art-only binding after preview acceptance; never re-finalize mechanics."""
    from character_art import appearance_options, resolve_portrait
    if choice.kind not in {row['kind'] for row in appearance_options()}:
        raise HTTPException(400, 'Choose a complete indexed player appearance.')
    portrait_updated = 'portrait' in choice.model_fields_set
    resolved_portrait = None
    if portrait_updated:
        try:
            resolved_portrait = resolve_portrait(choice.portrait)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
    try:
        record = get_store().get_character(character_id)
    except KeyError as exc:
        raise HTTPException(404, 'Character not found') from exc
    record.kind = choice.kind
    if portrait_updated:
        record.portrait = resolved_portrait
    if choice.art_prompt is not None:
        record.art_prompt = choice.art_prompt.strip()
    return get_store().put_character(record)


@app.delete("/characters/{character_id}")
def delete_character(character_id: str) -> dict[str, str]:
    try:
        get_store().delete_character(character_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Character not found") from exc
    return {"ok": "deleted"}


@app.get("/saves", response_model=list[SaveSummary])
def list_saves() -> list[SaveSummary]:
    return get_store().list_saves()


@app.get("/saves/{save_id}", response_model=SaveRecord)
def get_save(save_id: str) -> SaveRecord:
    try:
        return get_store().get_save(save_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Save not found") from exc


@app.delete("/saves/{save_id}")
def delete_save(save_id: str) -> dict[str, str]:
    try:
        get_store().delete_save(save_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Save not found") from exc
    return {"ok": "deleted"}


@app.post("/saves", response_model=SaveRecord)
def write_save() -> SaveRecord:
    if current_runtime().world_session is None:
        raise HTTPException(status_code=409, detail="No adventure to save")
    if current_runtime().world_session.mode == "combat":
        raise HTTPException(status_code=409, detail="Cannot save during combat")
    if current_runtime().world_session.game.pending_decision is not None:
        raise HTTPException(status_code=409, detail="Resolve the pending decision before saving")
    if current_runtime().world_session.saved_party is not None:
        from parties import save_world
        with current_runtime()._action_lock:
            return save_world(get_store(), current_runtime().world_session, current_runtime().active_save_id, current_runtime().active_scenario_id)
    store = get_store()
    if current_runtime().active_save_id:
        try:
            record = store.get_save(current_runtime().active_save_id)
            record.world = current_runtime().world_session.snapshot()
            record.updated_at = now_iso()
            record.party_names = [slot.name for slot in current_runtime().world_session.party_slots]
            store.put_save(record)
            _write_character_hp()
            return record
        except KeyError:
            pass
    party = [slot.record for slot in current_runtime().world_session.party_slots if slot.record is not None]
    title = current_runtime().world_session.ir.adventure.title
    save_id = _new_save(current_runtime().active_scenario_id or "drowned_mill", party, title)
    return store.get_save(save_id)


@app.post("/saves/{save_id}/load", response_model=GameState)
def load_save(save_id: str) -> GameState:
    from campaign_api import require_campaign_switchable
    require_campaign_switchable()
    if current_runtime().world_session is not None and current_runtime().world_session.saved_party is not None:
        from party_api import require_exploration
        require_exploration(allow_all_down_recovery=True)
    store = get_store()
    try:
        record = store.get_save(save_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Save not found") from exc
    if record.world is None:
        raise HTTPException(status_code=409, detail="This save has no world checkpoint")
    if record.world.mode == "combat":
        raise HTTPException(status_code=409, detail="Cannot load a mid-combat snapshot")
    if record.party_snapshot is not None:
        from party_api import load_party_save
        return load_party_save(save_id)
    try:
        party = _load_party(record.party_ids)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    for member in party:
        hp = record.world.party_hp.get(member.id)
        if hp:
            member.hp, member.hp_max = hp
    ir = None
    if record.scenario_id in {"drowned_mill", "hollowbeck"}:
        ir = load_adventure(record.scenario_id)
    current_runtime().world_session = WorldSession(ir=ir, party=party, snapshot=record.world)
    current_runtime().world_session.reconcile_stash_transfers(record.stash_transfers)
    current_runtime().active_save_id = record.id
    current_runtime().active_scenario_id = record.scenario_id
    current_runtime().campaign_session = None
    return decorate(current_runtime().world_session.to_state())


@app.post("/game/start", response_model=GameState)
def game_start(body: GameStartRequest) -> GameState:
    from campaign_api import require_campaign_switchable
    require_campaign_switchable()
    if current_runtime().world_session is not None and current_runtime().world_session.saved_party is not None:
        from party_api import require_exploration
        require_exploration()
    try:
        party = _load_party(body.party_ids)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if body.scenario_id == "sandbox":
        current_runtime().campaign_session = None
        current_runtime().world_session = None
        current_runtime().active_scenario_id = "sandbox"
        current_runtime().active_save_id = None
        current_runtime().session.reset(party=party)
        current_runtime().session.ai_policy = "tactical"
        current_runtime().session.begin_deployment()
        current_runtime().session.consumable_stock = ConsumableStock({}, party, _persist_character_stash)
        return decorate(current_runtime().session.to_state())
    if body.scenario_id in {"drowned_mill", "hollowbeck"}:
        current_runtime().campaign_session = None
        current_runtime().world_session = WorldSession(ir=load_adventure(body.scenario_id), party=party)
        current_runtime().active_scenario_id = body.scenario_id
        title = current_runtime().world_session.ir.adventure.title
        _new_save(body.scenario_id, party, title)
        return decorate(current_runtime().world_session.to_state())
    raise HTTPException(status_code=400, detail="Unknown scenario")


from party_api import router as party_router
app.include_router(party_router)
from campaign_api import router as campaign_router
app.include_router(campaign_router)
from borders_api import router as borders_router
app.include_router(borders_router)
from legacy_api import router as legacy_router
app.include_router(legacy_router)
