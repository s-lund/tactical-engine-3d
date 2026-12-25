"""Formation is user-approved pre-combat setup, with no resource cost."""
import random
import pytest
from game import GameSession
from models import SelectAction, DeployAction, ConfirmDeploymentAction, EndTurnAction, Vec2, CharacterDraft
from srd.character import finalize_character
from game_deployment import cells


@pytest.mark.parametrize('encounter', ['attacking', 'defended', 'stumble'])
@pytest.mark.parametrize('approach', ['N', 'E', 'S', 'W'])
def test_formation_swaps_cost_nothing_and_confirmation_unlocks(encounter, approach):
    game = GameSession(random.Random(3))
    game.reset(encounter=encounter, approach=approach)
    game.begin_deployment()
    heroes = [u for u in game.units.values() if u.controller == 'player']
    a, b = heroes[:2]
    before = {u.id: u.model_dump(exclude={'position'}) for u in heroes}
    origin, target = a.position.model_copy(), Vec2(x=b.position.x, y=b.position.y)
    state = game.apply(SelectAction(unit_id=a.id))
    assert not state.reachable_tiles and not state.combat_actions
    with pytest.raises(ValueError, match='Confirm formation'):
        game.apply(EndTurnAction())
    game.apply(DeployAction(unit_id=a.id, target=target))
    assert b.position == origin
    assert (a.position.x, a.position.y) == (target.x, target.y)
    assert before == {u.id: u.model_dump(exclude={'position'}) for u in heroes}
    with pytest.raises(ValueError):
        game.apply(DeployAction(unit_id=a.id, target=Vec2(x=-1, y=-1)))
    state = game.apply(ConfirmDeploymentAction())
    assert not state.deployment_pending and not state.show_deployment_zone
    with pytest.raises(ValueError):
        game.apply(DeployAction(unit_id=a.id, target=target))


def test_art_choice_and_request_do_not_change_mechanics():
    draft = CharacterDraft(name='Appearance', species_id='human', class_id='fighter', background_id='soldier')
    original = finalize_character(draft, character_id='same')
    changed = finalize_character(draft.model_copy(update={'appearance_kind': 'mage', 'art_prompt': 'Red coat'}), character_id='same')
    assert changed.kind == 'mage' and changed.art_prompt == 'Red coat'
    assert original.model_dump(exclude={'kind', 'art_prompt'}) == changed.model_dump(exclude={'kind', 'art_prompt'})
    with pytest.raises(ValueError, match='indexed player appearance'):
        finalize_character(draft.model_copy(update={'appearance_kind': 'oak_tree'}))


@pytest.mark.parametrize('scenario', ['drowned_mill','hollowbeck'])
def test_every_authored_arena_reserves_the_whole_zone(scenario):
    from adventure.catalog import load_adventure
    from adventure.world import WorldSession
    ir=load_adventure(scenario)
    for encounter in ir.encounters:
        world=WorldSession(ir=ir,rng=random.Random(7))
        world._start_combat(encounter)
        g=world.game
        assert g.deployment_pending
        assert len(g.deployment_zone)==9
        assert all(not cells(u)&g.deployment_zone for u in g.units.values() if u.controller!='player')
        assert all(cells(u)<=g.deployment_zone for u in g.units.values() if u.controller=='player')
        assert len(set().union(*(cells(u) for u in g.units.values())))==sum(len(cells(u)) for u in g.units.values())


def test_confirm_is_once_only_and_downed_hero_can_be_placed():
    game=GameSession(random.Random(4)); game.begin_deployment()
    hero=next(u for u in game.units.values() if u.controller=='player')
    hero.hp=0
    game.apply(SelectAction(unit_id=hero.id))
    target=game.deployment_targets()[0]
    game.apply(DeployAction(unit_id=hero.id,target=target))
    assert hero.hp==0
    game.apply(ConfirmDeploymentAction())
    before=game.to_state()
    with pytest.raises(ValueError,match='already been confirmed'):
        game.apply(ConfirmDeploymentAction())
    assert game.to_state()==before


def test_binding_accepted_art_preserves_saved_progress(tmp_path, monkeypatch):
    import main
    from models import CharacterAppearanceUpdate
    from persist import JsonStore
    store=JsonStore(tmp_path)
    monkeypatch.setattr(main,'get_store',lambda:store)
    record=finalize_character(CharacterDraft(name='Art binding',species_id='human',class_id='fighter',background_id='soldier',art_prompt='Red coat'))
    record.class_level=4
    record.hp=2
    record.gold_gp=0
    store.put_character(record)
    before=store.get_character(record.id).model_dump(exclude={'kind'})
    main.patch_character_appearance(record.id,CharacterAppearanceUpdate(kind='mage'))
    after=store.get_character(record.id)
    assert after.kind=='mage'
    assert after.model_dump(exclude={'kind'})==before
