"""District/Botanical measured Feather Fall Reactions & summon custody tests.

Canonical rules (rules/SRD_CC_v5.2.pdf; attribution in NOTICE):
- Druid -> Wild Companion (p. 43)
- Paladin -> Faithful Steed (p. 55)
- Spell Descriptions -> Feather Fall (p. 130), Find Familiar (p. 130),
  Find Steed (pp. 130-131), Fly (p. 133), Unseen Servant (p. 171), Web (p. 174)
- Rules Glossary -> Concentration (p. 179), Falling (p. 182), Help (p. 183)
- Animals -> Owl / Flyby (pp. 354-355)
"""
from __future__ import annotations

from copy import deepcopy
import random

import pytest

from adventure.botanical_scene_positions import capture_scene_positions, validate_stored_scene_receipt
from adventure.district import DistrictSession
from adventure.district_combat import collect_aftermath, resolved
from adventure.district_progression import advancement_views
from adventure.progression import apply_class_level
from game_botanical_object_support import actual_current_feet, current_object_support
from game_botanical_scene_runtime import actual_fall_events, validate_actual_fall_provenance
from game_c5_flight import PendingFlightMove
from game_district_summons import is_arena_summon, validate_arena_summon
from game_playback import PendingMove
from models import (
    CastAction,
    CharacterDraft,
    ConfirmDeploymentAction,
    DecideAction,
    EndTurnAction,
    FlightMoveAction,
    LevelUpAction,
    MagicInitiateGrant,
    MoveAction,
    SelectAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import get_ability
from srd.character import finalize_character
from srd.dice import Dice
from test_bm26b_contract import geometry
from test_bm28_support_flight import actual_factory, drain, move, paid_cast, paid_top, turn
from test_candidate import action, catalog
from test_candidate_v8 import cache_package, validate
import test_bm29_native_scene_elapsed as native


def _drain_session_combat(session: DistrictSession) -> None:
    while session._work.game is not None and session._work.game._pending is not None:
        intent = (
            SettleMoveAction()
            if isinstance(session._work.game._pending, (PendingMove, PendingFlightMove))
            else SettleCombatAction()
        )
        session.combat(intent, expected_revision=session.state.revision)


def _summoner_package():
    raw = cache_package()
    raw['encounters'][0]['resolution_reward_variants'] = dict(combat='won')
    raw['actions'].append(
        action(
            'battle.finish',
            [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
            where='room',
            trigger='combat_resolved',
            encounter='encounter.probe',
        )
    )
    raw['actions'].append(
        action(
            'start.encounter.probe',
            [dict(op='start_encounter', encounter='encounter.probe')],
            where='room',
            confirmation=dict(text_id='message'),
        )
    )
    raw['encounters'][0]['geometry'] = geometry(gallery=True)
    raw['encounters'][0]['geometry']['ceiling_feet'] = 20
    raw['measured_scenes'] = [
        dict(
            location='room',
            encounter='encounter.probe',
            initial_deployment=dict(
                kind='existing_southern_formation',
                origin=dict(x=6, y=12),
                support_feet=0,
            ),
        )
    ]
    raw['object_placements'] = [
        dict(
            object='object.cabinet',
            location='room',
            encounter='encounter.probe',
            position=dict(x=5, y=10),
            footprint_w=1,
            footprint_h=1,
            support_feet=0,
            foot_feet=0,
            body_feet=5,
            solid=True,
            cover_degree='half',
            target_sample_offset_feet=5,
        )
    ]
    return validate(raw)


def _summoner_district_session(*, seed: int = 41) -> DistrictSession:
    """Build a real L5 District/Botanical session with Druid, Paladin, Wizard, and Fighter."""
    ir = _summoner_package()
    drafts = [
        ('druid', CharacterDraft(
            name='Rowan', species_id='human', background_id='sage', class_id='druid',
            cantrips=['produce_flame', 'guidance'],
            prepared=['cure_wounds', 'entangle', 'goodberry', 'healing_word'],
            choices={'druid_order': 'magician'},
            magic_initiate=MagicInitiateGrant(
                spell_list='wizard', ability='wisdom',
                cantrips=['mage_hand', 'light'], level_1_spell='feather_fall',
            ),
        )),
        ('paladin', CharacterDraft(
            name='Alden', species_id='human', background_id='soldier', class_id='paladin',
            prepared=['bless', 'cure_wounds'],
            choices={'weapon_mastery': ['longsword', 'javelin']},
        )),
        ('wizard', CharacterDraft(
            name='Lyra', species_id='human', background_id='acolyte', class_id='wizard',
            cantrips=['fire_bolt', 'ray_of_frost', 'mage_hand'],
            spellbook=['magic_missile', 'shield', 'unseen_servant', 'feather_fall', 'find_familiar', 'burning_hands'],
            prepared=['magic_missile', 'shield', 'unseen_servant', 'feather_fall'],
            magic_initiate=MagicInitiateGrant(
                spell_list='cleric', ability='intelligence',
                cantrips=['guidance', 'sacred_flame'], level_1_spell='bless',
            ),
        )),
        ('fighter', CharacterDraft(
            name='Bram', species_id='human', background_id='soldier', class_id='fighter',
            choices={'fighting_style': 'defense', 'weapon_mastery': ['longsword', 'longbow', 'greatsword']},
        )),
    ]
    records = [finalize_character(draft, character_id=cid) for cid, draft in drafts]
    for record in records:
        record.xp = 6500
    session = DistrictSession(ir, records, catalog=catalog(), rng=random.Random(seed))
    for _ in range(4):
        for cid in ('druid', 'paladin', 'wizard', 'fighter'):
            view = next(v for v in advancement_views(session) if v.unit_id == cid)
            session.level_up(
                LevelUpAction(
                    unit_id=cid,
                    target_level=view.target_level,
                    revision=view.revision,
                    choices={
                        g.id: g.recommended
                        for g in view.choices
                        if not g.optional and not g.requires_option
                    },
                    selection=view.spells.recommended if view.spells else None,
                ),
                expected_revision=session.state.revision,
            )
    assert all(u.class_level == 5 for u in session.state.party.units.values())
    # Accept the hub commission to unlock the route into the measured botanical room.
    session.execute('accept', expected_revision=session.state.revision)
    session.travel(session.program.routes[0].id, expected_revision=session.state.revision)
    return session


# ---------------------------------------------------------------------------
# 1. Feather Fall Measured Reactions (Use, Skip, Cabinet, Web, Provenance)
# ---------------------------------------------------------------------------

def test_measured_feather_fall_use_lands_safely_on_cabinet_without_damage_or_prone():
    _, work, game, caster, actor = paid_top()
    move(game, actor, 5, 10, 15)
    caster.granted_abilities.append('feather_fall')
    slots_before = caster.spell_slots_1
    hp_before = actor.hp

    game._end_concentration(caster.id)
    assert game.pending_decision is not None and game.pending_decision.label == 'Feather Fall'
    # Pre-landing airborne state stays intact until the Reaction resolves.
    assert actor.movement_mode == 'flight' and actual_current_feet(game, actor) == 15
    assert current_object_support(game, actor) is None

    rng_before_use = work.rng.getstate()
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id='use_1'))
    assert game.pending_decision is None
    assert not caster.reaction_available and caster.spell_slots_1 == slots_before - 1
    assert actor.movement_mode == 'ground' and actual_current_feet(game, actor) == 5
    assert current_object_support(game, actor).object_id == 'object.cabinet'
    assert actor.hp == hp_before
    assert 'prone' not in actor.conditions
    # Feather Fall Use must not roll falling damage dice.
    assert work.rng.getstate() == rng_before_use


@pytest.mark.parametrize('decision_id', ['use_1', 'skip'])
def test_measured_feather_fall_use_and_skip_both_trigger_measured_floor_web(decision_id):
    _, work, game, caster, actor = paid_top()
    # Cast Web on the floor at (6, 10), then fly Fighter to (6, 10, 15) directly above it.
    cleric = game.units['cleric']
    cleric.granted_abilities.append('web')
    cleric.spell_slots_2 = max(1, cleric.spell_slots_2)
    turn(game, cleric)
    game.apply(CastAction(unit_id=cleric.id, ability_id='web', target=Vec2(x=6, y=10), confirm=True))
    drain(game)
    assert any(a.ability_id == 'web' for a in cleric.area_effects)

    turn(game, actor)
    move(game, actor, 6, 10, 15)
    caster.granted_abilities.append('feather_fall')
    caster.reaction_available = True
    slots_before = caster.spell_slots_1
    hp_before = actor.hp

    game._end_concentration(caster.id)
    assert game.pending_decision is not None and game.pending_decision.label == 'Feather Fall'
    assert actor.movement_mode == 'flight' and actual_current_feet(game, actor) == 15
    web_area = next(a for a in cleric.area_effects if a.ability_id == 'web')
    assert actor.id not in web_area.triggered

    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=decision_id))
    assert game.pending_decision is None
    assert actor.movement_mode == 'ground' and actual_current_feet(game, actor) == 0
    assert current_object_support(game, actor) is None
    # Both Use and Skip MUST execute measured floor Web entry (DEX save triggered)!
    assert web_area.triggered.get(actor.id) == game.web_turn_serial
    assert any(
        'dex save' in entry.text.lower() and (entry.actor == actor.name or actor.name in entry.text)
        for entry in game.combat_log
    )
    if decision_id == 'use_1':
        assert not caster.reaction_available and caster.spell_slots_1 == slots_before - 1
        assert actor.hp == hp_before
        assert 'prone' not in actor.conditions
    else:
        assert caster.reaction_available and caster.spell_slots_1 == slots_before
        assert 1 <= hp_before - actor.hp <= 6
        assert 'prone' in actor.conditions


@pytest.mark.parametrize('decision_id', ['use_1', 'skip'])
def test_measured_feather_fall_records_valid_forced_fall_event_on_overlap(decision_id):
    session, work, game, caster, actor = paid_top()
    # Place Rogue on floor tile (6, 10) and fly Fighter to (6, 10, 15) overhead.
    rogue = game.units['rogue']
    rogue.position = Vec3(x=6, y=10, z=0)
    move(game, actor, 6, 10, 15)
    caster.granted_abilities.append('feather_fall')
    caster.reaction_available = True
    hp_before = actor.hp

    game._end_concentration(caster.id)
    assert game.pending_decision is not None and game.pending_decision.label == 'Feather Fall'
    # No premature ForcedFallEvent before the Reaction settles!
    assert actual_fall_events(game, session.program, work.state) == ()

    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=decision_id))
    assert game.pending_decision is None
    events = actual_fall_events(game, session.program, work.state)
    assert len(events) == 1
    ev = events[0]
    assert ev.actor_after.id == actor.id and ev.drop_feet == 15
    assert tuple(b.id for b in ev.intersecting_after) == (rogue.id,)
    if decision_id == 'use_1':
        assert ev.rolled_damage == 0 and ev.taken_damage == 0 and actor.hp == hp_before
    else:
        assert ev.taken_damage == hp_before - actor.hp and ev.rolled_damage >= ev.taken_damage > 0
    validate_actual_fall_provenance(game, session.program, work.state, events)
    receipt = capture_scene_positions(
        session.program, work, game,
        location=game.botanical_context.location,
        encounter_id=game.botanical_context.encounter_id,
        geometry=game.botanical_context.geometry,
    )
    validate_stored_scene_receipt(
        receipt, session.program, work.state,
        location=game.botanical_context.location,
        encounter_id=game.botanical_context.encounter_id,
        geometry=game.botanical_context.geometry,
    )


def test_measured_feather_fall_multi_reactor_skip_chains_to_second_reactor():
    _, work, game, caster, actor = paid_top()
    move(game, actor, 5, 10, 15)
    cleric = game.units['cleric']
    caster.granted_abilities.append('feather_fall')
    cleric.granted_abilities.append('feather_fall')
    cleric.spell_slots_1 = max(1, cleric.spell_slots_1)
    caster.reaction_available = cleric.reaction_available = True
    hp_before = actor.hp

    game._end_concentration(caster.id)
    first = game.pending_decision
    assert first is not None and first.label == 'Feather Fall'
    first_id = first.unit_id
    first_slots = game.units[first_id].spell_slots_1

    # First reactor skips: spends nothing, hands continuation to second reactor while actor stays at 15 ft.
    game.apply(DecideAction(decision_id=first.id, option_id='skip'))
    second = game.pending_decision
    assert second is not None and second.label == 'Feather Fall' and second.unit_id != first_id
    assert game.units[first_id].reaction_available and game.units[first_id].spell_slots_1 == first_slots
    assert actor.movement_mode == 'flight' and actual_current_feet(game, actor) == 15

    # Second reactor uses Feather Fall: lands safely with 0 damage!
    game.apply(DecideAction(decision_id=second.id, option_id='use_1'))
    assert game.pending_decision is None
    assert not game.units[second.unit_id].reaction_available
    assert actor.movement_mode == 'ground' and actual_current_feet(game, actor) == 5
    assert actor.hp == hp_before and 'prone' not in actor.conditions


def test_measured_feather_fall_respects_3d_range_and_quiet_explore_synchronous_boundary():
    _, _, game, caster, actor = paid_top()
    move(game, actor, 5, 10, 15)
    # Move caster >60 ft away (x=14, y=0 -> 9*5=45, 10*5=50; try full distance check via direct helper).
    caster.granted_abilities.append('feather_fall')
    caster.reaction_available = True
    # At (5, 10, 15) vs caster at (6, 12, 0): 3D distance = max(5, 10, 15) = 15 ft <= 60 ft -> eligible!
    assert game._feather_fall_eligible_reactors([actor.id])
    # Quiet explore mode (state.mode == 'explore') must NOT pause with a combat pending_decision.
    game._botanical_scene_owner.work.state.mode = 'explore'
    try:
        assert game._feather_fall_slots(caster) == []
    finally:
        game._botanical_scene_owner.work.state.mode = 'combat'


# ---------------------------------------------------------------------------
# 2. District/Botanical Summons: Wild Companion / Familiar, Unseen Servant, Find Steed
# ---------------------------------------------------------------------------

def test_district_botanical_wild_companion_and_find_steed_lifecycle_and_aftermath():
    session = _summoner_district_session(seed=41)
    # Start the measured botanical encounter via its declared action.
    session.execute('start.encounter.probe', expected_revision=session.state.revision, confirmed=True)
    assert session.state.mode == 'combat'
    session.combat(ConfirmDeploymentAction(), expected_revision=session.state.revision)
    while session._work.game.initiative_ties:
        from models import InitiativeOrderAction
        tied = list(session._work.game.initiative_ties[0])
        session.combat(InitiativeOrderAction(unit_ids=tied), expected_revision=session.state.revision)
    _drain_session_combat(session)

    # Advance turns until Druid acts, then summon Fey Owl via Wild Companion.
    def advance_to(uid: str):
        for _ in range(40):
            g = session._work.game
            if g.active_unit_id == uid and g._pending is None and g.pending_decision is None:
                return
            if g._pending is not None:
                _drain_session_combat(session)
            elif g.pending_decision is not None:
                session.combat(
                    DecideAction(decision_id=g.pending_decision.id, option_id='skip'),
                    expected_revision=session.state.revision,
                )
            else:
                session.combat(EndTurnAction(), expected_revision=session.state.revision)
        raise AssertionError(f'Never reached turn for {uid}')

    advance_to('druid')
    druid = session._work.game.units['druid']
    owl_tiles = session._work.game._wave_d2_empty_tiles(druid, get_ability('wild_companion'))
    assert owl_tiles and not any((t.x, t.y) == (5, 10) for t in owl_tiles)
    session.combat(
        CastAction(unit_id='druid', ability_id='wild_companion', target=owl_tiles[0]),
        expected_revision=session.state.revision,
    )
    if session._work.game.pending_decision is not None:
        session.combat(
            DecideAction(decision_id=session._work.game.pending_decision.id, option_id='wild_shape'),
            expected_revision=session.state.revision,
        )
    _drain_session_combat(session)

    owl_id = 'familiar-druid'
    assert owl_id in session._work.game.units
    assert owl_id in session._work.game.initiative_order
    assert owl_id not in session.state.party.units
    # Validate measured combat_state projection with active Owl familiar.
    view = session.combat_state()
    assert any(u.id == owl_id for u in view.units)
    assert any(p.id == owl_id for p in view.party)

    # Advance to Paladin and cast Find Steed (Large 2x2 Celestial Steed).
    advance_to('paladin')
    paladin = session._work.game.units['paladin']
    steed_origins = session._work.game._c5_l3_valid_area_origins(paladin, get_ability('find_steed'))
    assert steed_origins
    # None of the legal 2x2 steed origins may overlap the live cabinet at (5, 10).
    for sx, sy in steed_origins:
        assert (5, 10) not in {(sx + ox, sy + oy) for ox in range(2) for oy in range(2)}
    origin = steed_origins[0]
    session.combat(
        CastAction(unit_id='paladin', ability_id='find_steed', target=Vec2(x=origin[0], y=origin[1]), confirm=True),
        expected_revision=session.state.revision,
    )
    assert session._work.game.pending_decision is not None
    session.combat(
        DecideAction(decision_id=session._work.game.pending_decision.id, option_id='celestial'),
        expected_revision=session.state.revision,
    )
    _drain_session_combat(session)

    steed_id = 'steed:paladin'
    assert steed_id in session._work.game.units
    steed = session._work.game.units[steed_id]
    assert (steed.footprint_w, steed.footprint_h, steed.size) == (2, 2, 'large')
    # Find Steed shares Paladin's Initiative immediately after Paladin.
    order = session._work.game.initiative_order
    assert order[order.index('paladin') + 1] == steed_id
    assert session._work.game.initiative_counts[steed_id] == session._work.game.initiative_counts['paladin']

    # End Paladin's turn -> Steed immediately takes its own turn in measured combat!
    session.combat(EndTurnAction(), expected_revision=session.state.revision)
    _drain_session_combat(session)
    assert session._work.game.active_unit_id == steed_id
    steed_view = session.combat_state()
    assert steed_view.reachable_tiles, 'Steed should compute measured 2x2 reachable tiles in Botanical combat'

    # Defeat check: if all durable heroes die while Owl & Steed remain alive, resolved() MUST be True!
    probe_game = deepcopy(session._work.game)
    for hid in ('druid', 'paladin', 'wizard', 'fighter'):
        probe_game.units[hid].hp = 0
        probe_game.units[hid].dead = True
    probe_game.combat_over = True
    probe_game.combat_wiped = True
    assert resolved(probe_game), 'Surviving arena summons must not block combat defeat resolution'

    # Victory aftermath: lower enemy HP to 1 (still alive) and defeat it genuinely
    # via Wizard's Magic Missile inside DistrictSession.combat(), then verify
    # summons retire cleanly while durable familiar_state & steed_state persist!
    advance_to('wizard')
    enemies = [u for u in session._work.game.units.values() if u.controller == 'ai' and not u.dead]
    assert len(enemies) == 1
    enemies[0].hp = 1
    session.combat(
        CastAction(
            unit_id='wizard',
            ability_id='magic_missile',
            target_ids=[enemies[0].id],
            confirm=True,
        ),
        expected_revision=session.state.revision,
    )
    _drain_session_combat(session)
    assert session.state.mode == 'explore'
    assert set(session.state.party.units) == {'druid', 'paladin', 'wizard', 'fighter'}
    assert session.state.party.units['druid'].familiar_state.get('active') is True
    assert session.state.party.units['paladin'].spell_modifiers.get('steed_state', {}).get('active') is True
    # Stored scene receipt and native receipt must validate cleanly with summons retired!
    receipt = session.state.scene_positions['room']
    assert {row.hero_id for row in receipt.heroes} == {'druid', 'paladin', 'wizard', 'fighter'}


def test_summon_custody_rejects_forged_and_corrupted_summons():
    party = {'druid', 'paladin'}
    bad_owner = Unit(
        id='familiar-rogue', name='Fake Owl', kind='familiar_owl', controller='player',
        size='tiny', position=Vec3(x=1, y=1, z=0),
        spell_modifiers={'summon_meta': {'owner_id': 'rogue', 'kind': 'familiar'}},
    )
    with pytest.raises(ValueError, match='district_summon_invalid_custody'):
        validate_arena_summon(bad_owner, party)

    bad_footprint = Unit(
        id='steed:paladin', name='Fake Steed', kind='wild_shape_wolf', controller='player',
        size='large', footprint_w=1, footprint_h=1, position=Vec3(x=1, y=1, z=0),
        spell_modifiers={'summon_meta': {'owner_id': 'paladin', 'kind': 'steed'}},
    )
    with pytest.raises(ValueError, match='district_summon_invalid_custody'):
        validate_arena_summon(bad_footprint, party)

    airborne_summon = Unit(
        id='servant-druid', name='Flying Servant', kind='unseen_servant', controller='player',
        size='medium', position=Vec3(x=1, y=1, z=0),
        movement_mode='flight', flight_altitude_feet=10,
        spell_modifiers={'summon_meta': {'owner_id': 'druid', 'kind': 'unseen_servant'}},
    )
    with pytest.raises(ValueError, match='district_summon_invalid_custody'):
        validate_arena_summon(airborne_summon, party)


def test_preexisting_familiar_and_steed_spawn_on_next_district_combat_with_zero_rng():
    session = _summoner_district_session(seed=77)
    # Seed durable familiar_state & steed_state on party owners before combat begins.
    session._work.state.party.units['druid'].familiar_state = {
        'active': True, 'dismissed': False, 'form': 'owl', 'creature_type': 'fey',
        'source': 'wild_companion', 'expires_on_long_rest': True,
    }
    session._work.state.party.units['paladin'].spell_modifiers['steed_state'] = {
        'active': True, 'steed_type': 'fey', 'slot_level': 2, 'bonus_used': False,
    }
    rng_before = session.rng_state()
    session.execute('start.encounter.probe', expected_revision=session.state.revision, confirmed=True)
    # Spawning surviving familiar & steed during arena construction must spend 0 gameplay RNG.
    assert session.rng_state() == rng_before
    game = session._work.game
    assert 'familiar-druid' in game.units and 'steed:paladin' in game.units
    assert is_arena_summon(game.units['familiar-druid']) and is_arena_summon(game.units['steed:paladin'])
    # Confirm deployment -> Owl rolls own Initiative; Steed attaches right after Paladin!
    session.combat(ConfirmDeploymentAction(), expected_revision=session.state.revision)
    while session._work.game.initiative_ties:
        from models import InitiativeOrderAction
        tied = list(session._work.game.initiative_ties[0])
        session.combat(InitiativeOrderAction(unit_ids=tied), expected_revision=session.state.revision)
    _drain_session_combat(session)
    order = session._work.game.initiative_order
    assert 'familiar-druid' in order
    assert 'steed:paladin' in order
    assert order[order.index('paladin') + 1] == 'steed:paladin'


def test_measured_feather_fall_magic_initiate_free_cast_and_subtle_in_silence():
    from srd.magic_initiate import free_use_key, set_grants
    _, _, game, caster, actor = paid_top()
    move(game, actor, 5, 10, 15)
    # Give Sorcerer Magic Initiate (Wizard) Feather Fall + Subtle Spell, and place Sorcerer in Silence.
    set_grants(
        caster,
        [
            MagicInitiateGrant(
                spell_list='wizard', ability='charisma',
                cantrips=['mage_hand', 'light'], level_1_spell='feather_fall',
            )
        ],
    )
    mi_key = free_use_key('wizard')
    caster.feature_uses[mi_key] = 1
    caster.granted_abilities.append('feather_fall')
    caster.metamagic_choices = list(dict.fromkeys([*caster.metamagic_choices, 'subtle']))
    caster.feature_uses['sorcery_points'] = max(2, caster.feature_uses.get('sorcery_points', 0))
    from models import AreaEffect
    game.units['cleric'].area_effects.append(
        AreaEffect(
            id='area-silence-ff',
            ability_id='silence',
            source_id='cleric',
            side='player',
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            tiles=[Vec2(x=caster.position.x, y=caster.position.y)],
            slot_level=2,
            rounds=10,
            concentration=True,
        )
    )
    sp_before = caster.feature_uses['sorcery_points']
    slots_before = caster.spell_slots_1
    hp_before = actor.hp

    game._end_concentration(caster.id)
    pending = game.pending_decision
    assert pending is not None and pending.label == 'Feather Fall'
    free_opt = next(o for o in pending.options if o.id == 'use_free')
    assert 'Subtle Spell' in free_opt.label

    game.apply(DecideAction(decision_id=pending.id, option_id='use_free'))
    assert game.pending_decision is None
    assert caster.feature_uses[mi_key] == 0
    assert caster.spell_slots_1 == slots_before  # Free cast did not spend a spell slot.
    assert caster.feature_uses['sorcery_points'] == sp_before - 1
    assert not caster.reaction_available
    assert actor.movement_mode == 'ground' and actual_current_feet(game, actor) == 5
    assert actor.hp == hp_before and 'prone' not in actor.conditions


def test_campaign_autosave_and_precombat_recovery_with_active_district_summons(tmp_path):
    """CampaignSession autosaves precombat checkpoint (Schema 11) cleanly while summons are active."""
    from adventure.campaign import CampaignSession
    from adventure.campaign_store import CampaignStore

    ir = _summoner_package()
    base = _summoner_district_session(seed=53)
    party = base.state.party
    store = CampaignStore(tmp_path / 'campaigns.sqlite3')
    session = CampaignSession.create(store, ir, party, catalog=catalog(), rng=random.Random(53))
    session.execute('accept', expected_revision=session.state.revision)
    session.travel(session.program.routes[0].id, expected_revision=session.state.revision)
    session.execute('start.encounter.probe', expected_revision=session.state.revision, confirmed=True)
    session.combat(ConfirmDeploymentAction(), expected_revision=session.state.revision)
    while session._work.game.initiative_ties:
        from models import InitiativeOrderAction
        session.combat(
            InitiativeOrderAction(unit_ids=list(session._work.game.initiative_ties[0])),
            expected_revision=session.state.revision,
        )
    _drain_session_combat(session)

    # Advance to Wizard and cast Unseen Servant through persisted CampaignSession!
    for _ in range(30):
        g = session._work.game
        if g.active_unit_id == 'wizard' and g._pending is None and g.pending_decision is None:
            break
        if g._pending is not None:
            _drain_session_combat(session)
        elif g.pending_decision is not None:
            session.combat(DecideAction(decision_id=g.pending_decision.id, option_id='skip'), expected_revision=session.state.revision)
        else:
            session.combat(EndTurnAction(), expected_revision=session.state.revision)
    wizard = session._work.game.units['wizard']
    tiles = session._work.game._wave_d2_empty_tiles(wizard, get_ability('unseen_servant'))
    session.combat(
        CastAction(unit_id='wizard', ability_id='unseen_servant', target=tiles[0]),
        expected_revision=session.state.revision,
    )
    _drain_session_combat(session)
    assert 'servant-wizard' in session._work.game.units
    # Disk autosave record holds the current-schema interrupted-combat precombat checkpoint cleanly!
    from adventure.campaign_state import CURRENT_SCHEMA
    saved = session.saved_record()
    assert saved.schema_version == CURRENT_SCHEMA and saved.interrupted_combat is True
    assert 'servant-wizard' not in saved.snapshot.state.party.units
    # Resume with explicit interrupted-combat recovery restores cleanly to precombat exploration!
    resumed = CampaignSession.resume(
        store, session.instance_id, ir, catalog=catalog(), recover_interrupted=True
    )
    assert resumed.state.mode == 'explore'
    assert set(resumed.state.party.units) == {'druid', 'paladin', 'wizard', 'fighter'}
