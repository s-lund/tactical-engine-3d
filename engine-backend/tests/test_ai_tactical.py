"""Comprehensive deterministic tests for the Tactical Enemy AI Overhaul (ai_tactical.py).

Rules baseline: rules/SRD_CC_v5.2.pdf (see root NOTICE):
- Actions in Combat (Dash, Disengage, Dodge, Hide, Attack): pp. 179–183.
- Cover (Half +2, Three-Quarters +5, Total): p. 15.
- Opportunity Attacks & Flyby: pp. 185, 283, 295.
- Concentration & Damage Immunities: pp. 16–17, 179.
- Goblins (Nimble Escape Bonus Disengage / Hide, Stealth +6): p. 287.
- Red Dragon Fire Breath Cones & Legendary Actions: pp. 315–316.
"""
from __future__ import annotations

import random

from ai_tactical import (
    choose_best_aoe_aim,
    choose_best_breath_cone,
    choose_tactical_target,
    classify_archetype,
    collect_hazard_costs,
    hazard_aware_path_toward,
    hazard_aware_reachable,
)
from combat import apply_kind_stats
from game import GameSession, _hero, _scenery_prop
from grid import Grid
from los import cover_between
from models import (
    AreaEffect,
    EndTurnAction,
    SettleCombatAction,
    SettleMoveAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.creatures_dragon_mountain import (
    ADULT_RED_DRAGON,
    DM_ARCHMAGE,
    GARGOYLE,
    YOUNG_RED_DRAGON,
    apply_dragon_mountain_block,
)
from srd.creatures_legacy import MAGE, apply_legacy_block
from srd.creatures_raven import PRIEST, apply_raven_block
from srd.dice import ScriptedRng
from srd.hide import apply_hide_success, has_hide_condition
from srd.monsters import BLOCKS, apply_block
from srd.monsters_v5 import SPECTER, apply_v5_block


def _make_session(
    units: list[Unit],
    *,
    width: int = 16,
    height: int = 16,
    ai_policy: str = "tactical",
    rng=None,
) -> GameSession:
    s = GameSession(rng=rng or random.Random(42))
    s.reset_arena(width, height)
    s.ai_policy = ai_policy
    s.rng = rng or random.Random(42)
    s.units = {u.id: u for u in units}
    s.show_deployment_zone = False
    s.deployment_pending = False
    s.active_side = "player"
    s.clear_combat_log()
    return s


def _drain(session: GameSession, max_steps: int = 80) -> None:
    for _ in range(max_steps):
        st = session.to_state()
        if st.playback is None:
            return
        if st.playback.kind == "move":
            session.apply(SettleMoveAction())
        else:
            session.apply(SettleCombatAction())


def _enemy(
    uid: str,
    kind: str,
    pos: tuple[int, int],
    *,
    name: str | None = None,
    hp: int | None = None,
    facing: str = "S",
) -> Unit:
    u = apply_kind_stats(
        Unit(
            id=uid,
            name=name or kind.replace("_", " ").title(),
            kind=kind,
            controller="ai",
            position=Vec3(x=pos[0], y=pos[1], z=0),
            facing=facing,
        )
    )
    if hp is not None:
        u.hp = hp
        u.hp_max = max(u.hp_max, hp)
    return u


def _block_enemy(uid: str, block_ref: str, kind: str, pos: tuple[int, int], *, name: str | None = None) -> Unit:
    u = apply_kind_stats(
        Unit(
            id=uid,
            name=name or block_ref,
            kind=kind,
            controller="ai",
            position=Vec3(x=pos[0], y=pos[1], z=0),
            facing="S",
        )
    )
    apply_block(u, BLOCKS[block_ref])
    return u


def _make_area(
    owner: Unit,
    ability_id: str,
    tiles: list[tuple[int, int]],
    *,
    meta: dict | None = None,
) -> AreaEffect:
    return AreaEffect(
        id=f"area:{ability_id}:{owner.id}",
        ability_id=ability_id,
        source_id=owner.id,
        origin=Vec2(x=tiles[0][0], y=tiles[0][1]),
        tiles=[Vec2(x=x, y=y) for x, y in tiles],
        slot_level=3,
        rounds_left=10,
        meta=meta or {},
    )


# ---------------------------------------------------------------------------
# 1. Archetype Classification
# ---------------------------------------------------------------------------


def test_archetype_classification_covers_all_five_roles() -> None:
    zombie = _block_enemy("z1", "Zombie", "zombie", (5, 5))
    goblin = _enemy("g1", "goblin_spear", (5, 5))
    archer = _enemy("a1", "goblin_spear", (5, 5))
    archer.attack_kind = "ranged_weapon"
    archer.range_feet = 80
    fanatic = _block_enemy("f1", "Cultist Fanatic", "cultist_fanatic", (5, 5))

    mage = _enemy("m1", "mage", (5, 5))
    apply_legacy_block(mage, MAGE)

    dragon = _enemy("d1", "fighter", (5, 5))
    apply_dragon_mountain_block(dragon, YOUNG_RED_DRAGON)

    gargoyle = _enemy("ga1", "fighter", (5, 5))
    apply_dragon_mountain_block(gargoyle, GARGOYLE)

    assert classify_archetype(zombie) == "melee_brute"
    assert classify_archetype(goblin) == "skirmisher"
    assert classify_archetype(archer) == "ranged_kiter"
    assert classify_archetype(fanatic) == "spellcaster"
    assert classify_archetype(mage) == "spellcaster"
    assert classify_archetype(dragon) == "boss_flyer"
    assert classify_archetype(gargoyle) == "boss_flyer"


# ---------------------------------------------------------------------------
# 2. Hazard-Aware Pathfinding (Wall of Fire, Spirit Guardians, Spike Growth,
#    Cloudkill, Web, Grease + Immunity & Ally-Safe Awareness)
# ---------------------------------------------------------------------------


def test_hazard_aware_pathfinding_routes_around_wall_of_fire_and_spike_growth() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (10, 5), "W")
    cleric = _hero("cleric-1", "Cleric", "cleric", (11, 5), "W")
    # Place a vertical Wall of Fire blocking the direct horizontal corridor x=7, y=4..6
    wall_tiles = [(7, 4), (7, 5), (7, 6)]
    hot_tiles = [(6, 4), (6, 5), (6, 6)]
    cleric.area_effects.append(
        _make_area(cleric, "wall_of_fire", wall_tiles, meta={"hot_tiles": hot_tiles})
    )
    brute = _block_enemy("z1", "Zombie", "zombie", (5, 5))
    brute.speed_feet = 40
    brute.movement_max = 8.0
    brute.movement_remaining = 8.0

    session = _make_session([fighter, cleric, brute], width=14, height=11)
    hazards = collect_hazard_costs(session, brute)
    for cell in wall_tiles + hot_tiles:
        assert hazards.get(cell, 0.0) > 0.0

    # Route from (5,5) to (9,5) within budget 8: direct line crosses (6,5) & (7,5),
    # while detouring north through y=3 avoids all fire tiles!
    reached = hazard_aware_reachable(
        session.grid, (5, 5), 8.0, set(), hazards=hazards
    )
    assert (9, 5) in reached
    res, hz = reached[(9, 5)]
    assert hz == 0.0
    assert res.cost <= 8.0 + 1e-9
    assert not (set(res.path) & set(wall_tiles + hot_tiles))


def test_hazard_costs_respect_immunities_ally_auras_and_flight() -> None:
    cleric = _hero("cleric-1", "Cleric", "cleric", (6, 6), "N")
    cleric.area_effects.append(
        _make_area(cleric, "spirit_guardians", [(6, 5), (6, 6), (6, 7)], meta={"damage_type": "radiant"})
    )
    cleric.area_effects.append(
        _make_area(cleric, "cloudkill", [(8, 5), (8, 6)])
    )
    cleric.area_effects.append(
        _make_area(cleric, "spike_growth", [(4, 5), (4, 6)])
    )
    cleric.area_effects.append(
        _make_area(cleric, "web", [(2, 5), (2, 6)])
    )
    cleric.area_effects.append(
        _make_area(cleric, "grease", [(10, 5), (10, 6)])
    )

    # Enemy priest has its own friendly Spirit Guardians
    priest = _enemy("p1", "cultist_fanatic", (2, 2))
    apply_raven_block(priest, PRIEST)
    priest.area_effects.append(
        _make_area(priest, "spirit_guardians", [(2, 2), (2, 3)], meta={"damage_type": "necrotic"})
    )

    skeleton = _block_enemy("sk1", "Skeleton", "skeleton", (3, 3))  # poison immune!
    goblin = _enemy("g1", "goblin_spear", (3, 4))
    flyer = _enemy("f1", "fighter", (3, 2))
    apply_dragon_mountain_block(flyer, YOUNG_RED_DRAGON)
    flyer.flight_altitude_feet = 15  # airborne over ground hazards + fire immune

    session = _make_session([cleric, priest, skeleton, goblin, flyer], width=14, height=12)

    # Goblin avoids hostile Spirit Guardians, Cloudkill, Spike Growth, Web, Grease,
    # but ignores allied Priest's Spirit Guardians!
    g_haz = collect_hazard_costs(session, goblin)
    assert g_haz.get((6, 5), 0.0) > 0.0
    assert g_haz.get((8, 5), 0.0) > 0.0
    assert g_haz.get((4, 5), 0.0) > 0.0
    assert g_haz.get((2, 5), 0.0) > 0.0
    assert g_haz.get((10, 5), 0.0) > 0.0
    assert g_haz.get((2, 3), 0.0) == 0.0  # allied Spirit Guardians is safe

    # Poison-immune Skeleton ignores Cloudkill, but still avoids Spike Growth
    s_haz = collect_hazard_costs(session, skeleton)
    assert s_haz.get((8, 5), 0.0) == 0.0
    assert s_haz.get((4, 5), 0.0) > 0.0

    # Airborne Flyer ignores ground-only Spike Growth / Web / Grease
    f_haz = collect_hazard_costs(session, flyer)
    assert f_haz.get((4, 5), 0.0) == 0.0
    assert f_haz.get((2, 5), 0.0) == 0.0
    assert f_haz.get((10, 5), 0.0) == 0.0


def test_enemy_live_turn_detours_around_spike_growth_without_taking_spike_damage() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (9, 5), "W")
    druid = _hero("druid-1", "Cleric", "cleric", (10, 5), "W")
    spike_tiles = [(6, 4), (6, 5), (6, 6), (7, 4), (7, 5), (7, 6)]
    druid.area_effects.append(_make_area(druid, "spike_growth", spike_tiles))

    goblin = _enemy("g1", "goblin_club_shield", (4, 5), hp=20)
    session = _make_session([fighter, druid, goblin], width=14, height=11)

    session.apply(EndTurnAction())
    _drain(session)

    # Goblin should route around (never enter spike_tiles -> takes 0 spike damage!)
    assert goblin.hp == 20
    assert (goblin.position.x, goblin.position.y) not in set(spike_tiles)
    assert goblin.position.x > 4  # made progress around the hazard


# ---------------------------------------------------------------------------
# 3. Dash to Close Distance
# ---------------------------------------------------------------------------


def test_distant_melee_enemy_dashes_to_close_distance() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (13, 6), "W")
    goblin = _enemy("g1", "goblin_club_shield", (2, 6))  # Speed 30 = 6 sq; 11 sq away

    session = _make_session([fighter, goblin], width=16, height=12)
    session.apply(EndTurnAction())
    _drain(session)

    # With normal speed (6 sq), max x would be 8. Dashing advances past x=8!
    assert goblin.position.x >= 10
    assert any("Dash" in e.text for e in session.combat_log)


# ---------------------------------------------------------------------------
# 4. Disengage + Kiting + Cover-Seeking (Ranged & Spellcasters)
# ---------------------------------------------------------------------------


def test_ranged_kiter_disengages_from_melee_threat_with_zero_oa() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (6, 6), "E")
    archer = _enemy("r1", "goblin_spear", (7, 6))
    # Remove goblin kind so we test Action Disengage (non-Nimble-Escape ranged kiter)
    archer.kind = "skeleton"
    archer.name = "Archer"
    archer.attack_kind = "ranged_weapon"
    archer.attack_name = "Shortbow"
    archer.range_feet = 80
    archer.intelligence = 10

    session = _make_session([fighter, archer], width=15, height=13)
    session.apply(EndTurnAction())
    _drain(session)

    # Must Disengage cleanly: fighter never spent Reaction on OA, archer retreated >= 3 sq!
    assert fighter.reaction_available is True
    assert any("Disengage" in e.text for e in session.combat_log)
    dist = max(abs(archer.position.x - fighter.position.x), abs(archer.position.y - fighter.position.y))
    assert dist >= 3


def test_ranged_kiter_kites_freely_and_shoots_when_adjacent_hero_has_no_reaction() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (6, 6), "E")
    fighter.reaction_available = False  # Already spent OA!
    archer = _enemy("r1", "skeleton", (7, 6), name="Archer")
    archer.attack_kind = "ranged_weapon"
    archer.attack_name = "Shortbow"
    archer.range_feet = 80
    archer.intelligence = 10

    session = _make_session([fighter, archer], width=15, height=13, rng=ScriptedRng([18, 5, 18, 5]))
    session.apply(EndTurnAction())
    _drain(session)

    # Retreated without wasting Action on Disengage, and shot Fighter cleanly!
    assert not any("Disengage" in e.text for e in session.combat_log)
    assert max(abs(archer.position.x - 6), abs(archer.position.y - 6)) >= 3
    assert any("Shortbow" in e.text for e in session.combat_log)


def test_ranged_kiter_seeks_cover_behind_pillar_before_shooting() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (3, 6), "E")
    # Place a half-cover obstacle at (6, 6) so (7, 6) or (8, 6) gets cover from (3, 6)
    cover_prop = _scenery_prop("sacks-1", "Grain sacks", "grain_sacks", (6, 6))
    archer = _enemy("r1", "skeleton", (8, 4), name="Crossbowman")
    archer.attack_kind = "ranged_weapon"
    archer.attack_name = "Light Crossbow"
    archer.range_feet = 80
    archer.intelligence = 10

    session = _make_session([fighter, cover_prop, archer], width=14, height=12, rng=ScriptedRng([15, 4]))
    assert cover_between(fighter, archer, session.units.values()) == "none"

    session.apply(EndTurnAction())
    _drain(session)

    # Archer should reposition into cover and still fire its crossbow
    assert cover_between(fighter, archer, session.units.values()) in ("half", "three_quarters")
    assert any("Light Crossbow" in e.text for e in session.combat_log)


def test_spellcaster_uses_misty_step_bonus_action_to_escape_melee() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (6, 6), "E")
    mage = _enemy("m1", "mage", (7, 6), name="Enemy Mage")
    apply_legacy_block(mage, MAGE)
    # Remove AoE uses so we specifically observe Misty Step escape + Arcane Burst
    mage.feature_uses["block:fireball"] = 0
    mage.feature_uses["block:cone_of_cold"] = 0

    session = _make_session([fighter, mage], width=14, height=12)
    before_uses = mage.feature_uses["block:misty_step"]
    session.apply(EndTurnAction())
    _drain(session)

    assert mage.feature_uses["block:misty_step"] == before_uses - 1
    assert fighter.reaction_available is True  # Teleport does not provoke OA!
    assert max(abs(mage.position.x - 6), abs(mage.position.y - 6)) >= 3
    assert any("teleports with Misty Step" in e.text for e in session.combat_log)


# ---------------------------------------------------------------------------
# 5. Goblin Nimble Escape (Bonus Disengage & Bonus Hide with Stealth +6)
# ---------------------------------------------------------------------------


def test_goblin_nimble_escape_bonus_disengage_and_ranged_attack() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (6, 6), "E")
    goblin = _enemy("g1", "goblin_spear", (7, 6), name="Goblin Archer")
    goblin.attack_kind = "ranged_weapon"
    goblin.attack_name = "Shortbow"
    goblin.range_feet = 80

    session = _make_session([fighter, goblin], width=15, height=13, rng=ScriptedRng([16, 4, 16, 4]))
    session.apply(EndTurnAction())
    _drain(session)

    # Bonus Action Nimble Escape (Disengage) -> zero OA -> retreated AND still shot!
    assert fighter.reaction_available is True
    assert any("Nimble Escape (Disengage)" in e.text for e in session.combat_log)
    assert any("Shortbow" in e.text for e in session.combat_log)
    assert max(abs(goblin.position.x - 6), abs(goblin.position.y - 6)) >= 2


def test_goblin_nimble_escape_melee_hit_and_run_disengage() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (6, 6), "E")
    goblin = _enemy("g1", "goblin_spear", (7, 6), name="Goblin Skirmisher")
    goblin.hp = 4  # Wounded -> triggers post-attack Nimble Escape Disengage retreat!

    session = _make_session([fighter, goblin], width=14, height=12, rng=ScriptedRng([18, 4]))
    session.apply(EndTurnAction())
    _drain(session)

    assert fighter.reaction_available is True  # Retreated with zero OA!
    assert any("Nimble Escape (Disengage)" in e.text for e in session.combat_log)
    assert any("Goblin Skirmisher attacks Fighter" in e.text for e in session.combat_log)
    assert max(abs(goblin.position.x - 6), abs(goblin.position.y - 6)) >= 3


def test_goblin_nimble_escape_bonus_hide_uses_printed_stealth_plus_6() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (3, 6), "E")
    # Opaque 2x2 boulder at (6,5)-(7,6) blocks LOS to (8,5)-(9,6)
    boulder = _scenery_prop("boulder-1", "Huge boulder", "huge_boulder", (6, 5), footprint=(2, 2))
    goblin = _enemy("g1", "goblin_spear", (6, 4), name="Goblin Sniper")
    goblin.attack_kind = "ranged_weapon"
    goblin.attack_name = "Shortbow"
    goblin.range_feet = 80

    # Attack roll 19 + 4 hits cleanly (even if repositioned near cover), dmg 4,
    # then Stealth d20 = 10 -> 10 + 6 = 16 >= DC 15!
    # (Without printed +6 Stealth, d20=10 + DEX 2 = 12 would FAIL DC 15!)
    session = _make_session(
        [fighter, boulder, goblin],
        width=14,
        height=12,
        rng=ScriptedRng([19, 4, 10, 10, 10]),
    )
    session.apply(EndTurnAction())
    _drain(session)

    assert any("Nimble Escape (Hide)" in e.text for e in session.combat_log)
    assert not any("Guidance" in e.text for e in session.combat_log)
    assert has_hide_condition(goblin)
    assert "invisible" in goblin.conditions
    assert goblin.stealth_dc == 16  # d20(10) + printed Stealth(+6)


# ---------------------------------------------------------------------------
# 6. Dodge When Bottlenecked (and Speed-0 Guard + Hidden Heroes Guard)
# ---------------------------------------------------------------------------


def test_bottlenecked_melee_enemy_takes_dodge_action() -> None:
    # Hero sits in a 1-wide dead-end pocket behind a wall of scenery pillars
    fighter = _hero("hero-1", "Fighter", "fighter", (2, 5), "E")
    walls = [
        _scenery_prop(f"w-{y}", "Menhir", "cracked_menhir", (4, y))
        for y in range(10)
    ]
    zombie = _block_enemy("z1", "Zombie", "zombie", (6, 5))

    session = _make_session([fighter, zombie, *walls], width=10, height=10)
    session.apply(EndTurnAction())
    _drain(session)

    assert "dodge" in zombie.conditions
    assert any("takes the Dodge action" in e.text for e in session.combat_log)


def test_restrained_enemy_never_illegally_dodges() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (12, 5), "W")
    goblin = _enemy("g1", "goblin_club_shield", (2, 5))
    goblin.conditions.append("restrained")  # SRD 5.2: Speed is 0 -> cannot benefit from Dodge!

    session = _make_session([fighter, goblin], width=14, height=10)
    session.apply(EndTurnAction())
    _drain(session)

    assert "dodge" not in goblin.conditions


def test_enemy_dodges_instead_of_sniping_when_all_heroes_are_hidden() -> None:
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (3, 6), "E")
    boulder = _scenery_prop("boulder-1", "Huge boulder", "huge_boulder", (5, 5), footprint=(2, 2))
    apply_hide_success(rogue, 25)
    archer = _enemy("a1", "skeleton", (9, 6), name="Archer")
    archer.attack_kind = "ranged_weapon"
    archer.attack_name = "Shortbow"
    archer.range_feet = 80

    session = _make_session([rogue, boulder, archer], width=14, height=12)
    session.apply(EndTurnAction())
    _drain(session)

    assert "dodge" in archer.conditions
    assert not any("attacks Elf Rogue" in e.text for e in session.combat_log)


# ---------------------------------------------------------------------------
# 7. Smart Concentration-Breaker & Wounded-Target Scoring
# ---------------------------------------------------------------------------


def test_tactical_enemy_prioritizes_concentrating_caster_over_tank() -> None:
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 6), "E")
    cleric = _hero("cleric-1", "Cleric", "cleric", (5, 4), "E")
    cleric.concentrating_ability = "spirit_guardians"

    archer = _enemy("a1", "skeleton", (9, 5), name="Bandit Archer")
    archer.attack_kind = "ranged_weapon"
    archer.attack_name = "Shortbow"
    archer.range_feet = 80
    archer.intelligence = 12

    session = _make_session([fighter, cleric, archer], width=14, height=12)
    chosen = choose_tactical_target(session, archer, [fighter, cleric])
    assert chosen is not None and chosen.id == "cleric-1"


def test_low_int_zombie_stays_on_engaged_fighter_instead_of_provoking_oa() -> None:
    fighter = _hero("fighter-1", "Fighter", "fighter", (5, 5), "E")
    cleric = _hero("cleric-1", "Cleric", "cleric", (2, 5), "E")
    cleric.concentrating_ability = "bless"
    zombie = _block_enemy("z1", "Zombie", "zombie", (6, 5))  # INT 3, adjacent to fighter!

    session = _make_session([fighter, cleric, zombie], width=12, height=10)
    chosen = choose_tactical_target(session, zombie, [fighter, cleric])
    assert chosen is not None and chosen.id == "fighter-1"


def test_tactical_enemy_avoids_immune_target_for_vulnerable_target() -> None:
    immune_hero = _hero("h-imm", "Fighter", "fighter", (5, 5), "E")
    immune_hero.damage_immunities.append("slashing")
    normal_hero = _hero("h-norm", "Cleric", "cleric", (7, 5), "W")
    orc = _enemy("o1", "goblin_club_shield", (6, 5))
    orc.damage_type = "slashing"

    session = _make_session([immune_hero, normal_hero, orc], width=12, height=10)
    chosen = choose_tactical_target(session, orc, [immune_hero, normal_hero])
    assert chosen is not None and chosen.id == "h-norm"


# ---------------------------------------------------------------------------
# 8. Friendly-Fire-Aware AoE Placement (Fireball, Cone of Cold, Spirit Guardians,
#    Red Dragon Fire Breath Cone)
# ---------------------------------------------------------------------------


def test_mage_fireball_aims_to_hit_heroes_while_avoiding_ally() -> None:
    h1 = _hero("h1", "Fighter", "fighter", (8, 5), "W")
    h2 = _hero("h2", "Cleric", "cleric", (9, 5), "W")
    ally = _enemy("ally-1", "goblin_club_shield", (6, 5), name="Goblin Guard")
    mage = _enemy("m1", "mage", (2, 5), name="Enemy Mage")
    apply_legacy_block(mage, MAGE)
    mage.feature_uses["block:cone_of_cold"] = 0

    session = _make_session([h1, h2, ally, mage], width=16, height=12)
    ability = session._block_ability(mage, "fireball")
    pick = choose_best_aoe_aim(session, mage, ability, damage_or_effect="fire", heroes=[h1, h2])
    assert pick is not None
    aim, _score, h_hits, a_hits = pick
    assert h_hits == 2
    assert a_hits == 0
    # Aim shifted away from ally at (6,5) so the 20-ft (4-sq) sphere skips the ally!
    assert (aim.x - 6) ** 2 + (aim.y - 5) ** 2 > 16

    # Verify live Fireball execution spends block:fireball and leaves ally unharmed!
    ally_hp_before = ally.hp
    session.apply(EndTurnAction())
    _drain(session)
    assert mage.feature_uses["block:fireball"] == 1
    assert ally.hp == ally_hp_before
    assert h1.hp < h1.hp_max and h2.hp < h2.hp_max


def test_mage_skips_fireball_when_it_would_roast_own_allies() -> None:
    h1 = _hero("h1", "Fighter", "fighter", (8, 5), "W")
    # Surround hero tightly with 3 goblin allies -> any fireball hitting h1 blasts allies
    allies = [
        _enemy("a1", "goblin_club_shield", (7, 5)),
        _enemy("a2", "goblin_club_shield", (9, 5)),
        _enemy("a3", "goblin_club_shield", (8, 4)),
    ]
    mage = _enemy("m1", "mage", (2, 5), name="Enemy Mage")
    apply_legacy_block(mage, MAGE)

    session = _make_session([h1, *allies, mage], width=16, height=12)
    ability = session._block_ability(mage, "fireball")
    pick = choose_best_aoe_aim(session, mage, ability, damage_or_effect="fire", heroes=[h1])
    assert pick is None


def test_archmage_casts_block_cone_of_cold_without_pc_slots() -> None:
    h1 = _hero("h1", "Fighter", "fighter", (7, 5), "W")
    h2 = _hero("h2", "Cleric", "cleric", (8, 5), "W")
    arch = _enemy("arch-1", "mage", (3, 5), name="Archmage")
    apply_dragon_mountain_block(arch, DM_ARCHMAGE)
    arch.feature_uses["block:lightning_bolt"] = 0

    session = _make_session([h1, h2, arch], width=14, height=10)
    session.apply(EndTurnAction())
    _drain(session)

    assert arch.feature_uses["block:cone_of_cold"] == 0
    assert any("Cone of Cold" in e.text for e in session.combat_log)
    assert h1.hp < h1.hp_max and h2.hp < h2.hp_max


def test_priest_casts_spirit_guardians_without_prompting_player() -> None:
    h1 = _hero("h1", "Fighter", "fighter", (5, 5), "E")
    h2 = _hero("h2", "Cleric", "cleric", (5, 6), "E")
    priest = _enemy("p1", "cultist_fanatic", (7, 5), name="Enemy Priest")
    apply_raven_block(priest, PRIEST)

    session = _make_session([h1, h2, priest], width=12, height=10)
    session.apply(EndTurnAction())
    _drain(session)

    assert session.pending_decision is None
    assert priest.concentrating_ability == "spirit_guardians"
    assert priest.feature_uses["block:spirit_guardians"] == 0
    assert any("Spirit Guardians" in e.text for e in session.combat_log)


def test_red_dragon_fire_breath_cone_avoids_non_immune_ally_but_ignores_fire_immune_ally() -> None:
    h1 = _hero("h1", "Fighter", "fighter", (3, 5), "E")
    h2 = _hero("h2", "Cleric", "cleric", (11, 5), "W")
    h3 = _hero("h3", "Mage", "mage", (11, 6), "W")
    vuln_ally = _enemy("a-vuln", "goblin_club_shield", (5, 5))
    dragon = _enemy("dr1", "fighter", (7, 5), name="Young Red Dragon")
    apply_dragon_mountain_block(dragon, YOUNG_RED_DRAGON)

    session = _make_session([h1, h2, h3, vuln_ally, dragon], width=16, height=12)
    choice = choose_best_breath_cone(session, dragon, 30, [h1, h2, h3])
    assert choice is not None
    aim, hit_heroes, hit_allies = choice
    assert {h.id for h in hit_heroes} == {"h2", "h3"}
    assert hit_allies == []
    assert aim[0] > 7

    # Now place ONLY h1 west with a fire-immune ally in front of h1: dragon happily breathes!
    immune_ally = _enemy("a-imm", "goblin_club_shield", (5, 5))
    immune_ally.damage_immunities.append("fire")
    session2 = _make_session([h1, immune_ally, dragon], width=16, height=12)
    choice2 = choose_best_breath_cone(session2, dragon, 30, [h1])
    assert choice2 is not None
    _, hit_h2, _ = choice2
    assert [h.id for h in hit_h2] == ["h1"]


# ---------------------------------------------------------------------------
# 9. Boss Flyer (Flyby Swoop-and-Retreat & Smart Legendary Action)
# ---------------------------------------------------------------------------


def test_gargoyle_flyby_swoops_attacks_and_retreats_with_zero_oa() -> None:
    fighter = _hero("hero-1", "Fighter", "fighter", (6, 6), "E")
    gargoyle = _enemy("ga1", "fighter", (9, 6), name="Gargoyle")
    apply_dragon_mountain_block(gargoyle, GARGOYLE)
    # Give enough speed (60 ft = 12 sq) to swoop 2 sq in, attack, and retreat >= 3 sq back!
    gargoyle.speed_feet = 60
    gargoyle.movement_max = 12.0
    gargoyle.movement_remaining = 12.0

    session = _make_session([fighter, gargoyle], width=16, height=12, rng=random.Random(7))
    session.apply(EndTurnAction())
    _drain(session)

    assert fighter.reaction_available is True  # Flyby provokes 0 OA!
    assert any("Gargoyle attacks Fighter" in e.text for e in session.combat_log)
    assert max(abs(gargoyle.position.x - 6), abs(gargoyle.position.y - 6)) >= 3


def test_red_dragon_legendary_action_targets_concentrating_hero_under_tactical() -> None:
    tank = _hero("tank", "Fighter", "fighter", (5, 5), "E")
    tank.hp = tank.hp_max = 90
    caster = _hero("caster", "Cleric", "cleric", (5, 6), "E")
    caster.hp = caster.hp_max = 60
    caster.concentrating_ability = "spirit_guardians"
    dragon = _enemy("dr1", "fighter", (7, 5), name="Adult Red Dragon")
    apply_dragon_mountain_block(dragon, ADULT_RED_DRAGON)

    session = _make_session([tank, caster, dragon], width=14, height=12, ai_policy="tactical")
    session._dragon_mountain_end_any_turn(ending_unit_id="tank")

    assert any("Legendary Action" in e.text and "Cleric" in e.text for e in session.combat_log)


# ---------------------------------------------------------------------------
# 10. Regression & Determinism Checks (Incorporeal OA Split & Legacy Policies)
# ---------------------------------------------------------------------------


def test_melee_enemy_switches_off_boxed_in_mage_and_advances_on_frontline() -> None:
    """Regression: boxed-in backliner behind Oak + allies must not cause distant enemies to stall & Dodge."""
    fighter = _hero("fighter-1", "Fighter", "fighter", (6, 12), "N")
    mage = _hero("mage-1", "Mage", "mage", (7, 12), "N")
    cleric = _hero("cleric-1", "Cleric", "cleric", (8, 12), "N")
    rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (7, 13), "N")
    oak = _scenery_prop("oak-tree-1", "Oak", "oak_tree", (7, 10), footprint=(2, 2))
    skeleton = _enemy("sk-1", "skeleton", (10, 3), name="Skeleton")

    session = _make_session([fighter, mage, cleric, rogue, oak, skeleton], width=15, height=15)
    session.apply(EndTurnAction())
    _drain(session)

    # Must Dash toward accessible frontline (Cleric/Fighter/Rogue), NOT stand still Dodging at (10,3)!
    assert skeleton.position.y >= 9
    assert "dodge" not in skeleton.conditions
    assert any("takes the Dash action" in e.text for e in session.combat_log)


def test_incorporeal_specter_does_not_forfeit_turn_on_corpse_oa_split() -> None:
    """Regression: Specter must not choose an OA path that splits on a no_stand corpse."""
    ada = _hero("ada", "Fighter", "fighter", (6, 6), "N")
    dawn = _hero("dawn", "Cleric", "cleric", (8, 6), "N")
    ember = _hero("ember", "Mage", "mage", (7, 6), "N")
    ember.hp = 0
    ember.dead = True
    ember.conditions = ["downed", "incapacitated", "prone", "unconscious"]

    sp1 = _enemy("sp1", "specter", (6, 5))
    apply_v5_block(sp1, SPECTER)
    sp2 = _enemy("sp2", "specter", (8, 5))
    apply_v5_block(sp2, SPECTER)
    sp3 = _enemy("sp3", "specter", (7, 5))
    apply_v5_block(sp3, SPECTER)

    session = _make_session([ada, dawn, ember, sp1, sp2, sp3], width=15, height=13)
    session.active_side = "enemy"
    session._plan_enemy_turn([sp3])
    _drain(session)

    # sp3 must have moved cleanly and actually executed an attack!
    assert any("Specter attacks" in e.text for e in session.combat_log)


def test_legacy_chase_policy_remains_untouched_and_tactical_is_deterministic() -> None:
    # Legacy chase must NOT dash when 10 squares away (stops at speed 6)
    f_chase = _hero("h1", "Fighter", "fighter", (12, 6), "W")
    g_chase = _enemy("g1", "goblin_club_shield", (2, 6))
    s_chase = _make_session([f_chase, g_chase], width=16, height=12, ai_policy="chase")
    s_chase.apply(EndTurnAction())
    _drain(s_chase)
    assert g_chase.position.x == 8
    assert not any("Dash" in e.text for e in s_chase.combat_log)

    # Determinism check: two identical tactical sessions with same seed produce identical logs & positions
    def _run(seed: int):
        s = GameSession(rng=random.Random(seed))
        s.ai_policy = "tactical"
        s.show_deployment_zone = False
        for _ in range(2):
            s.apply(EndTurnAction())
            _drain(s)
        return (
            [(u.id, u.position.x, u.position.y, u.hp, tuple(u.conditions)) for u in sorted(s.units.values(), key=lambda x: x.id)],
            [e.text for e in s.combat_log],
        )

    assert _run(12345) == _run(12345)
