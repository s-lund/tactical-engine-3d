"""E7 accepted shared sight/discovery contract; Vision, pinned SRD 5.2 / NOTICE."""
from models import Unit, Vec3, MoveAction, SettleMoveAction, Vec2
from test_status_spells import battle


def arena():
    game,hero,enemy=battle()
    hero.position=Vec3(x=2,y=5,z=0)
    enemy.position=Vec3(x=6,y=5,z=0)
    wall=Unit(id='wall',name='Wall',kind='grain_sacks',controller='scenery',position=Vec3(x=4,y=3,z=0),footprint_h=5,cover_degree='total')
    # Use a solid object kind; its explicit cover declaration is authoritative.
    game.units[wall.id]=wall
    game.initiative_order=[hero.id,enemy.id]
    game.initiative_counts={hero.id:15,enemy.id:10}
    game.initiative_rolls={hero.id:[15],enemy.id:[10]}
    game.active_unit_id=hero.id
    game.initiative_index=0
    game.round_number=1
    return game,hero,enemy


def test_hidden_enemy_absent_then_shared_sight_and_terrain_persist():
    game,hero,enemy=arena()
    state=game.to_state()
    assert enemy.id not in {u.id for u in state.units}
    scout=hero.model_copy(deep=True,update={'id':'scout','position':Vec3(x=7,y=5,z=0)})
    game.units[scout.id]=scout
    state=game.to_state()
    assert enemy.id in {u.id for u in state.units}
    known={(t.x,t.y) for t in state.discovered_tiles}
    scout.conditions=['blinded']
    state=game.to_state()
    assert enemy.id not in {u.id for u in state.units}
    assert known <= {(t.x,t.y) for t in state.discovered_tiles}


def test_discovery_truncates_actual_move_preserving_unused_budget():
    game,hero,enemy=arena()
    hero.movement_remaining=15
    game._recompute_reachable(hero)
    path=[(2,5),(2,4),(2,3),(2,2),(3,1),(4,1),(5,1),(6,2)]
    clipped,facings=game._discovery_path(hero,path,['N']*7)
    assert 1<len(clipped)<len(path)
    original=hero.movement_remaining
    game._queue_walk_with_oa(hero,path,['N']*7,cancellable=True)
    state=game.apply(SettleMoveAction())
    assert hero.movement_remaining>original-(len(path)-1)
    assert enemy.id in {u.id for u in state.units}


def test_discovery_does_not_probe_route_when_every_live_enemy_is_visible(monkeypatch):
    game, hero, enemy = arena()
    game.units.pop('wall')
    visibility = game._visibility
    _, visible = visibility()
    assert enemy.id in visible
    observations = []

    def observe():
        observations.append((hero.position.x, hero.position.y))
        return visibility()

    monkeypatch.setattr(game, '_visibility', observe)
    path = [(2, 5), (2, 4), (2, 3), (2, 2)]
    facings = ['N'] * 3
    assert game._discovery_path(hero, path, facings) == (path, facings)
    assert observations == [path[0]]


def test_reset_clears_only_tactical_knowledge():
    game,hero,enemy=arena()
    game.to_state()
    assert game.discovered_cells
    game.reset_arena(8,8)
    assert not game.discovered_cells
