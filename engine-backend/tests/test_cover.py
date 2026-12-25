"""Playing the Game → Cover, rules/SRD_CC_v5.2.pdf; see NOTICE."""
from models import Unit, Vec3
from los import cover_between, cover_bonus, occluder_cells, has_los
from combat import resolve_unit_attack, hit_chance
from srd.dice import Dice, ScriptedRng
from srd.saves import resolve_save
from srd.abilities import get_ability, legal_targets
from test_status_spells import battle


def setup(degree):
    game, hero, enemy = battle()
    hero.position = Vec3(x=7,y=10,z=0)
    enemy.position = Vec3(x=7,y=5,z=0)
    wall = Unit(id='wall',name='Cover',kind='grain_sacks',controller='scenery',
        position=Vec3(x=6,y=7,z=0),footprint_w=3,cover_degree=degree)
    game.units[wall.id] = wall
    return game, hero, enemy, wall


def test_half_three_quarters_and_nonstacking_directional_cover():
    game, hero, enemy, wall = setup('half')
    assert cover_between(hero, enemy, game.units.values()) == 'half'
    assert cover_bonus(hero, enemy, game.units.values()) == 2
    other = wall.model_copy(deep=True, update={'id':'other'})
    game.units[other.id] = other
    assert cover_bonus(hero, enemy, game.units.values()) == 2
    other.cover_degree = 'three_quarters'
    assert cover_bonus(hero, enemy, game.units.values()) == 5
    hero.position = Vec3(x=7,y=4,z=0)
    assert cover_bonus(hero, enemy, game.units.values()) == 0


def test_cover_changes_attack_resolution_and_preview():
    game, hero, enemy, wall = setup('half')
    result = resolve_unit_attack(hero, enemy, Dice(ScriptedRng([10])), game.units.values())
    assert result.target_ac == enemy.armor_class + 2
    covered = hit_chance(hero, enemy, game.units.values())
    wall.cover_degree = 'none'
    assert hit_chance(hero, enemy, game.units.values()) == covered + 10


def test_total_cover_refuses_direct_spells_but_low_cover_does_not_block_los():
    game, hero, enemy, wall = setup('total')
    assert enemy not in legal_targets(hero, get_ability('magic_missile'), game.units.values())
    wall.cover_degree = 'half'
    assert enemy in legal_targets(hero, get_ability('magic_missile'), game.units.values())
    assert has_los((7,10),(7,5),occluder_cells(game.units.values(),hero.id,enemy.id))


def test_dexterity_saves_and_explicit_ignore_cover():
    game, hero, enemy, _ = setup('three_quarters')
    for ignore, expected in ((False,True),(True,False)):
        save = resolve_save(Dice(ScriptedRng([8])),score=10,dc=12,ability='DEX',
            target=enemy,source=hero,units=game.units.values(),ignore_cover=ignore)
        assert save.success is expected
