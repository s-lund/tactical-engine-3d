"""Measured Room Map control read and actual action submission checks."""
from copy import deepcopy

from adventure.candidate_v6 import HeldWeapon
from campaign_api_models import IntentRequest
from models import Vec2
from test_bm29_measured_object_round import measured_session


def test_room_map_read_offers_only_actual_cabinet_attacks_without_committing(tmp_path):
    session, store = measured_session(tmp_path, ceiling_feet=20)
    before = deepcopy(session.saved_record())
    assert session.quiet_room_map_available()
    assert session.quiet_movement_view(include_idle=False) is None

    fighter_view = session.quiet_movement_view(hero='fighter')
    assert fighter_view.pending is None
    assert fighter_view.destinations
    [attack] = fighter_view.object_attacks
    assert attack.action == 'strike.cabinet'
    assert attack.target == 'object.cabinet'
    assert attack.operation.hero_id == 'fighter'
    assert attack.operation.attack == HeldWeapon(kind='held_weapon', attack_id=None)
    assert attack.label == session.state.party.units['fighter'].attack_name
    assert session.quiet_movement_view(hero='cleric').object_attacks == ()
    assert session.saved_record() == store.get(session.instance_id) == before
    assert session._work.game is None

    request = IntentRequest.model_validate({
        'revision': session.state.revision,
        'intent': {
            'type': 'object_round_begin', 'action': attack.action,
            'operation': attack.operation.model_dump(), 'confirmed': True,
        },
    })
    opened = session.begin_object_round(request.intent.action, request.intent.operation,
        session.object_round_frame(request.intent.action), expected_revision=request.revision,
        confirmed=request.intent.confirmed)
    assert opened.game.playback is not None
    assert not session.quiet_room_map_available()
    assert session.saved_record() == before


def test_replay_offered_ground_destination_keeps_actual_path_and_clock(tmp_path):
    from game_botanical_quiet_movement import QuietMoveBegin, QuietMoveContinue

    session, _ = measured_session(tmp_path, ceiling_feet=20)
    before = session.state
    view = session.quiet_movement_view(hero='fighter')
    destination = next(row for row in view.destinations if (row.target.x, row.target.y) == (6, 11))
    pending = session.begin_quiet_movement(
        QuietMoveBegin(type='quiet_move_begin', hero='fighter', target=destination.target),
        expected_revision=before.revision, include_idle=False)
    assert pending.game.playback.path[-1] == Vec2(x=6, y=11)
    request = QuietMoveContinue(type='quiet_move_continue',
        transaction_id=pending.pending.transaction_id, movement_revision=pending.pending.movement_revision,
        action={'type': 'settle_move'}, playback_id=pending.game.playback.id,
        playback_epoch=pending.game.playback_epoch)
    assert session.continue_quiet_movement(request, expected_revision=before.revision, include_idle=False) is None
    state = session.state
    assert state.revision == before.revision + 1
    assert state.elapsed_rounds == before.elapsed_rounds + destination.duration_rounds
    hero = next(row for row in state.scene_positions['room'].heroes if row.hero_id == 'fighter')
    assert (hero.x, hero.y, hero.absolute_feet) == (6, 11, 0)


def test_unmeasured_rest_area_explains_disabled_quiet_fly_on_revisits(tmp_path):
    from adventure.campaign_store import CampaignStore
    from adventure.district_presentation import Presentation
    from campaign_player import project
    from test_bm29_native_scene_elapsed import source_session

    session = source_session(store=CampaignStore(tmp_path), area_spell='fly', rest_hub=True)
    presentation = Presentation(package_id=session.ir.id,
        assets=[dict(request='map', url='/assets/test/quiet-scene.png')],
        maps=[dict(id='site', site='site', title_text_id='label', background='map',
            nodes=[dict(location='hub', x=20, y=20), dict(location='room', x=70, y=70)],
            edges=[dict(route='door')])])

    for _ in range(2):
        measured = project(session, presentation=presentation)
        fly = next(row for row in measured.services if row.id == 'quiet-cast:fly:sorcerer')
        assert fly.enabled and fly.reason is None

        session.travel('door', expected_revision=session.state.revision)
        assert session.state.location == 'hub'
        before = session.saved_record()
        unmeasured = project(session, presentation=presentation)
        fly = next(row for row in unmeasured.services if row.id == 'quiet-cast:fly:sorcerer')
        assert any(row.id == 'rest:short' and row.enabled for row in unmeasured.services)
        assert not fly.enabled
        assert fly.reason == 'Casting this spell outside combat requires a tactical map with elevations.'
        assert session.quiet_cast_reason('sorcerer') == 'measured_quiet_current_source_frame_required'
        assert session.saved_record() == before
        session.travel('door', expected_revision=session.state.revision)


def test_castellan_speaker_name_room_map_gating_error_copy_and_web_bound_exits(tmp_path):
    """Regressions: Thale portrait_names fallback, L6+ room_map_available=False, friendly errors, web-bound exits."""
    import random
    import campaign_api
    import campaign_packages
    from adventure import district_state as d
    from adventure.botanical_scene_positions import first_native_scene_receipt, first_scene_receipt
    from adventure.botanical_state import MonsterWebState, WebContactCell
    from adventure.campaign_store import CampaignStore
    from adventure.district import IntentError, WEB_DEPARTURE_BLOCKED_REASON
    from campaign_player import PlayerCampaignSession, project
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character

    ir, catalog, bindings, _ = campaign_packages.package()
    districts = campaign_packages.registered_districts()

    def _make(subdir: str, level: int, caster: str, subclass: str):
        heroes_spec = [
            ('fighter', 'Bram', 'champion', 'soldier'),
            ('cleric', 'Sera', 'life_domain', 'acolyte'),
            (caster, 'Tamsin', subclass, 'sage'),
            ('rogue', 'Corin', 'thief', 'criminal'),
        ]
        records, units = {}, {}
        for idx, (cls_id, name, sub, bg) in enumerate(heroes_spec):
            hid = f'hero-{cls_id}'
            rec = finalize_character(
                CharacterDraft(name=name, species_id='human', background_id=bg, class_id=cls_id),
                character_id=hid,
            )
            rec.class_level = level
            rec.subclass = sub if level >= 3 else ''
            rec.gold_gp = 500 if idx == 0 else 0
            u = unit_from_character(rec, (0, 0), 'N', unit_id=hid)
            rec.hp = rec.hp_max = u.hp = u.hp_max = 10 * level + 10
            records[hid], units[hid] = rec, u
        return PlayerCampaignSession.create(
            CampaignStore(tmp_path / subdir),
            ir,
            d.Party(records=records, units=units, currency_gp=500, xp_remainder=0),
            catalog=catalog,
            bindings=bindings,
            party_name=f'Party {subdir}',
            districts=districts,
            rng=random.Random(7),
        )

    # 1. Castellan's Hall: actor.bmu2.thale has no portrait image, yet portrait_names MUST provide his display name.
    s_thale = _make('thale', 5, 'sorcerer', 'draconic_sorcery')
    s_thale._work.state.location = 'loc.bmu2.castellan'
    s_thale._work.state.known_locations.add('loc.bmu2.castellan')
    s_thale._work.state.visited_locations.add('loc.bmu2.castellan')
    thale_view = project(s_thale)
    assert 'actor.bmu2.thale' in thale_view.view.speakers
    assert 'actor.bmu2.thale' not in thale_view.scene.portraits
    assert thale_view.scene.speaker_names.get('actor.bmu2.thale') == 'Castellan Voryn Thale'

    # 2. Level 6 party in Herbarium: room_map_available MUST be False (not advertised only to reject),
    #    and quiet-cast reasons must never leak bare snake_case error codes.
    s_l6 = _make('l6', 6, 'sorcerer', 'draconic_sorcery')
    st6 = s_l6._work.state
    st6.location = 'loc.bmb.herbarium'
    st6.known_locations.add('loc.bmb.herbarium')
    st6.scene_positions['loc.bmb.herbarium'] = first_scene_receipt(s_l6.program, st6)
    st6.native_scene_receipts['loc.bmb.herbarium'] = first_native_scene_receipt(s_l6.program, st6)
    st6.visited_locations.add('loc.bmb.herbarium')
    v6 = project(s_l6)
    assert v6.room_map_available is False
    for svc in v6.services:
        if svc.reason:
            assert 'botanical_flight_checked_quartet_required' not in svc.reason
            assert 'botanical_runtime_checked_ground_hero_required' not in svc.reason

    # 3. Level 5 party in Herbarium with a live spider web: exits carry blocked_reason guiding the player
    #    to the Room map + Attack the binding web, and travel raises campaign_web_departure which
    #    campaign_api.failure translates to a clear sentence.
    s_l5 = _make('l5', 5, 'sorcerer', 'draconic_sorcery')
    st5 = s_l5._work.state
    st5.campaign_facts.add('fact.bmb.admitted')
    st5.location = 'loc.bmb.herbarium'
    st5.known_locations.update({'loc.bmb.fork', 'loc.bmb.herbarium'})
    st5.scene_positions['loc.bmb.herbarium'] = first_scene_receipt(s_l5.program, st5)
    st5.native_scene_receipts['loc.bmb.herbarium'] = first_native_scene_receipt(s_l5.program, st5)
    st5.visited_locations.add('loc.bmb.herbarium')
    assert project(s_l5).room_map_available is True

    fighter_pos = next(
        h for h in st5.scene_positions['loc.bmb.herbarium'].heroes if h.hero_id == 'hero-fighter'
    )
    st5.monster_webs['web.bmb.herbarium.1'] = MonsterWebState(
        owner_actor='actor.bmb.spider_1',
        encounter='encounter.bmb.herbarium',
        location='loc.bmb.herbarium',
        target_hero='hero-fighter',
        contact_cells=[
            WebContactCell(x=fighter_pos.x, y=fighter_pos.y, height_feet=fighter_pos.absolute_feet)
        ],
        hp=5,
        created_round=0,
        destroyed_round=None,
    )
    webbed_view = project(s_l5)
    assert webbed_view.view.exits
    for ex in webbed_view.view.exits:
        assert ex.blocked_reason == WEB_DEPARTURE_BLOCKED_REASON
        assert 'Room map' in ex.blocked_reason
        assert 'Attack the binding web' in ex.blocked_reason

    first_exit = webbed_view.view.exits[0]
    try:
        s_l5.travel(first_exit.id, expected_revision=st5.revision)
        raise AssertionError('Expected travel to refuse while webbed')
    except IntentError as exc:
        assert str(exc) == 'campaign_web_departure'
        http_err = campaign_api.failure(exc)
        assert http_err.status_code == 400
        assert http_err.detail == WEB_DEPARTURE_BLOCKED_REASON

    # 4. Friendly API translations for other bare district error codes.
    for code in (
        'botanical_flight_checked_quartet_required',
        'botanical_runtime_checked_ground_hero_required',
        'disarm_tool_required',
        'campaign_web_departure',
    ):
        err = campaign_api.failure(ValueError(code))
        assert err.status_code == 400
        assert err.detail != code
        assert '_' not in err.detail

