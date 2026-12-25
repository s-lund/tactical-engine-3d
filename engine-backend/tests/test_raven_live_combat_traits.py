"""Live GameSession & initiative integration tests for Raven SRD 5.2 combat traits.

Grounded strictly in `rules/SRD_CC_v5.2.pdf` (verbatim attribution in `NOTICE`):
- Monsters -> Hydra (p. 297): 3x3 Huge, 10 ft Bite reach, Multiattack == living heads,
  25+ single-turn damage severs 1 head, 2-for-1 head regrowth + 20 HP at turn end unless
  Fire damage intervened, dies at 0 HP or 0 living heads, Reactive Heads extra OAs.
- Equipment -> Alchemist's Fire (p. 94), Oil (pp. 98-99), Torch (p. 100);
  Rules Glossary -> Burning [Hazard] (p. 178); Extra Attack replacement.
- Orc Species -> Relentless Endurance (p. 86) & Gladiator/Knight Parry (+3/+2 AC).
- Tough Boss / Warrior Infantry -> Pack Tactics.
"""
from __future__ import annotations

import random

from combat import attack_roll_preview
from consumables import ConsumableStock
from game import GameSession
from models import (
    AttackAction,
    CastAction,
    DecideAction,
    EndTurnAction,
    SettleCombatAction,
    SettleMoveAction,
    StashItem,
    Unit,
    Vec3,
)
from srd.attack import AttackResult
from srd.creatures_raven import (
    HYDRA,
    KING_SUDUK,
    KINKARIS,
    WARRIOR_INFANTRY,
    apply_raven_block,
    get_hydra_state,
    save_hydra_state,
)
from srd.dice import Dice
from srd.opportunity import opportunity_observers
from srd.sheets import apply_sheet


def _make_session(seed: int = 41) -> GameSession:
    game = GameSession(rng=random.Random(seed))
    game.reset_arena(14, 14)
    game.deployment_pending = False
    game.arena_encounter_id = "test.raven.live"
    game.clear_combat_log()
    return game


def _hero(unit_id: str, name: str, x: int, y: int, *, kind: str = "fighter", level: int = 6) -> Unit:
    u = apply_sheet(
        Unit(
            id=unit_id,
            name=name,
            kind=kind,  # type: ignore[arg-type]
            controller="player",
            position=Vec3(x=x, y=y, z=0),
            facing="E",
            class_level=level,
            subclass="champion" if kind == "fighter" else "",
        )
    )
    u.class_level = level
    if kind == "fighter" and not u.subclass:
        u.subclass = "champion"
    u.hp = u.hp_max = 75
    return u


def _flush(game: GameSession) -> None:
    while game._pending is not None or game.pending_decision is not None:
        if game.pending_decision is not None:
            game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=game.pending_decision.options[-1].id))
        else:
            act = SettleMoveAction() if hasattr(game._pending, "path") else SettleCombatAction()
            game.apply(act)


def _raven_unit(unit_id: str, name: str, block, x: int, y: int, *, kind: str = "troll") -> Unit:
    u = Unit(
        id=unit_id,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="W",
    )
    apply_raven_block(u, block)
    return u


def test_live_hydra_head_severance_regrowth_fire_suppression_and_zero_head_death() -> None:
    """SRD 5.2 Hydra (p. 297): 25+ turn damage severs 1 head; regrows 2+20 HP unless Fire taken."""
    game = _make_session(seed=101)
    h1 = _hero("h1", "Alden", 2, 5)
    h2 = _hero("h2", "Bryn", 2, 6)
    hydra = _raven_unit("hydra1", "Drowned Mill Hydra", HYDRA, 6, 5)
    assert hydra.footprint_w == 3 and hydra.footprint_h == 3
    game.units = {h1.id: h1, h2.id: h2, hydra.id: hydra}
    game.initiative_order = [h1.id, h2.id, hydra.id]
    game.initiative_counts = {h1.id: 20, h2.id: 15, hydra.id: 10}
    game.initiative_rolls = {h1.id: [20], h2.id: [15], hydra.id: [10]}
    game.initiative_index = 0
    game.round_number = 1
    game.active_unit_id = h1.id
    game.active_side = "player"

    # Turn 1 (Alden): deal 15 + 12 = 27 non-Fire damage -> severs 1 head (5 -> 4).
    game._hurt(hydra, 15, Dice(game.rng), damage_type="slashing", source=h1)
    assert get_hydra_state(hydra).living_heads == 5
    game._hurt(hydra, 12, Dice(game.rng), damage_type="piercing", source=h1)
    assert get_hydra_state(hydra).living_heads == 4
    assert hydra.hp == 157

    # End Alden's turn -> per-turn 25-damage window resets, but heads remain 4.
    game._end_individual_turn(h1)
    assert get_hydra_state(hydra).turn_damage_accumulated == 0
    assert get_hydra_state(hydra).living_heads == 4

    # Bryn deals 20 cold (< 25) -> no second head severed.
    game._hurt(hydra, 20, Dice(game.rng), damage_type="cold", source=h2)
    assert get_hydra_state(hydra).living_heads == 4
    assert hydra.hp == 137

    # Hydra takes its turn with 4 heads (Multiattack == 4 Bite attacks!).
    assert game._block_turn_plan(hydra, [h1, h2], h1) == 4

    # Hydra ends its own turn with NO Fire taken -> regrows 2 heads (4 -> 6) and +20 HP (137 -> 157)!
    game._end_individual_turn(hydra)
    assert get_hydra_state(hydra).living_heads == 6
    assert hydra.hp == 157
    assert game._block_turn_plan(hydra, [h1, h2], h1) == 6

    # Now deal 28 slashing + 5 fire -> severs 1 head (6 -> 5), Fire suppresses regrowth!
    game._hurt(hydra, 28, Dice(game.rng), damage_type="slashing", source=h1)
    assert get_hydra_state(hydra).living_heads == 5
    game._hurt(hydra, 5, Dice(game.rng), damage_type="fire", source=h2)
    game._end_individual_turn(hydra)
    assert get_hydra_state(hydra).living_heads == 5, "Fire must suppress Hydra head regrowth"
    assert hydra.hp == 124

    # Severing all remaining heads across turns kills Hydra even if HP > 0.
    for _ in range(5):
        st = get_hydra_state(hydra)
        st.turn_damage_accumulated = 0
        st.severed_this_turn = False
        save_hydra_state(hydra, st)
        if hydra.dead:
            break
        game._hurt(hydra, 25, Dice(game.rng), damage_type="fire", source=h1)
    assert get_hydra_state(hydra).living_heads == 0
    assert hydra.dead is True
    assert hydra.hp == 0


def test_live_hydra_reactive_heads_extra_opportunity_attacks() -> None:
    """SRD 5.2 Hydra Reactive Heads (p. 297): extra OA Reactions within 10 ft reach of 3x3 base."""
    game = _make_session(seed=202)
    h1 = _hero("h1", "Alden", 5, 5)
    h2 = _hero("h2", "Bryn", 9, 6)
    hydra = _raven_unit("hydra1", "Marsh Hydra", HYDRA, 6, 5)  # occupies [6..8, 5..7], reach 10 ft (2 tiles)
    game.units = {h1.id: h1, h2.id: h2, hydra.id: hydra}

    # Both heroes step away past the 10-ft reach ring of the 3x3 Hydra.
    obs1 = opportunity_observers(h1, (4, 5), (3, 5), game.units.values())
    assert hydra in obs1
    # Hydra still has reaction_available AND extra OA reactions -> can also OA hero 2!
    hydra.reaction_available = False
    obs2 = opportunity_observers(h2, (10, 6), (11, 6), game.units.values())
    assert hydra in obs2

    # Refresh OAs cleanly on Hydra start of turn.
    st = get_hydra_state(hydra)
    st.extra_opportunity_reactions_remaining = 0
    save_hydra_state(hydra, st)
    game._raven_start_turn(hydra)
    assert get_hydra_state(hydra).extra_opportunity_reactions_remaining == 4


def test_live_fire_gear_oil_torch_and_alchemists_fire_extra_attack_synergy() -> None:
    """SRD 5.2 Oil (+5 Fire), Torch Strike, Alchemist's Fire + Burning suppress Hydra regrowth."""
    game = _make_session(seed=303)
    hero = _hero("h1", "Alden", 4, 5, kind="fighter", level=6)
    hero.carried_light = {"item": "torch", "bright": 4, "total": 8, "rounds": 60}
    hero.strength = 18
    hero.dexterity = 18
    hero.proficiency_bonus = 3
    hydra = _raven_unit("hydra1", "Marsh Hydra", HYDRA, 5, 5)  # adjacent at (5..7, 5..7)
    hydra.dexterity = 10  # Ensure reliable save testing with high hero DC (15)
    game.units = {hero.id: hero, hydra.id: hydra}
    game.initiative_order = [hero.id, hydra.id]
    game.initiative_counts = {hero.id: 20, hydra.id: 5}
    game.initiative_rolls = {hero.id: [20], hydra.id: [5]}
    game.initiative_index = 0
    game.active_unit_id = hero.id
    game.selected_unit_id = hero.id
    game.active_side = "player"

    # Give hero real stash items via ConsumableStock.
    from models import CharacterRecord
    rec = CharacterRecord(
        id=hero.id,
        name=hero.name,
        species_id="human",
        background_id="soldier",
        class_id="fighter",
        class_level=hero.class_level,
        kind=hero.kind,
        hp=hero.hp,
        hp_max=hero.hp_max,
        stash=[
            StashItem(id="item.oil_flask", name="Flask of Oil", type="consumable"),
            StashItem(id="item.alchemists_fire", name="Alchemist's Fire", type="consumable"),
        ],
    )
    game.consumable_stock = ConsumableStock({}, [rec])
    game._refresh_consumables()
    assert hero.feature_uses["oil_flask"] == 1
    assert hero.feature_uses["alchemists_fire"] == 1

    # Force guaranteed failed DEX save for deterministic coating & burning check (DC 18 vs -5 DEX save).
    hero.dexterity = 24
    # 1. Sever a head first cleanly with high slashing hit, then use Extra Attack Oil + Torch!
    game._hurt(hydra, 30, Dice(game.rng), damage_type="slashing", source=hero)
    assert get_hydra_state(hydra).living_heads == 4

    # Hero throws Oil flask (Attack 1 of L6 Fighter's Extra Attack!)
    hydra.dexterity = 1
    state = game.apply(CastAction(unit_id=hero.id, ability_id="oil_flask", target_id=hydra.id))
    assert state is not None
    _flush(game)
    assert hero.feature_uses["oil_flask"] == 0
    assert get_hydra_state(hydra).oil_coated_rounds == 10
    assert "oil_coated" in hydra.conditions

    # Still same turn (Extra Attack strike #2 remaining!): swing Torch (`torch_strike`)!
    assert game._remaining_attack_strikes(hero) >= 1
    # Guarantee torch strike hits AC 15 cleanly:
    hero.attack_bonus = 20
    hp_before_torch = hydra.hp
    game.apply(AttackAction(unit_id=hero.id, target_id=hydra.id, attack_id="torch_strike"))
    _flush(game)
    # Held torch deals 1 Fire + 5 Oil bonus = 6 Fire damage!
    assert hp_before_torch - hydra.hp == 6
    assert get_hydra_state(hydra).oil_coated_rounds == 0
    assert get_hydra_state(hydra).took_fire_since_last_turn is True
    assert "oil_coated" not in hydra.conditions

    # End turn -> Hydra takes turn & does NOT regrow heads because Torch + Oil dealt Fire damage!
    game.apply(EndTurnAction())
    _flush(game)
    assert get_hydra_state(hydra).living_heads == 4

    # On hero's next turn, throw Alchemist's Fire -> Burning ticks 1d4 Fire on Hydra's next turn start!
    game.apply(CastAction(unit_id=hero.id, ability_id="alchemists_fire", target_id=hydra.id))
    _flush(game)
    assert "burning" in hydra.conditions
    assert get_hydra_state(hydra).burning is True
    hp_before_burn = hydra.hp
    game._raven_start_turn(hydra)
    assert 1 <= hp_before_burn - hydra.hp <= 4

    # Player hero with Burning can spend an Action to Extinguish Flames.
    hero.conditions.append("burning")
    hero.action_available = True
    hero.extra_action = False
    game._attack_actions.pop(hero.id, None)
    game.apply(CastAction(unit_id=hero.id, ability_id="extinguish_burning", target_id=hero.id))
    _flush(game)
    assert "burning" not in hero.conditions


def test_live_orc_relentless_endurance_parry_warchief_roar_and_pack_tactics() -> None:
    """SRD 5.2 Orc Relentless Endurance (p. 86), Gladiator Parry (+3 AC), King Suduk Roar, Pack Tactics."""
    game = _make_session(seed=404)
    hero = _hero("h1", "Alden", 4, 5)
    kinkaris = _raven_unit("k1", "Kinkaris", KINKARIS, 5, 5, kind="human_male_fighter_two_handed_sword")
    suduk = _raven_unit("s1", "King Suduk", KING_SUDUK, 6, 5, kind="barbarian")
    infantry = _raven_unit("i1", "Bloodcrusher Grunt", WARRIOR_INFANTRY, 4, 6, kind="goblin_spear")
    game.units = {hero.id: hero, kinkaris.id: kinkaris, suduk.id: suduk, infantry.id: infantry}

    # 1. Pack Tactics works through RavenBlock (`WARRIOR_INFANTRY`).
    preview = attack_roll_preview(infantry, hero, game.units.values())
    assert preview.advantage is True

    # 2. Kinkaris uses Gladiator-class Parry (+3 AC -> 17 becomes 20 vs roll 18).
    hit = AttackResult(
        d20=11,
        d20_other=None,
        d20_total=18,
        target_ac=17,
        outcome="hit",
        critical=False,
        damage=10,
        damage_faces=(5, 5),
        advantage=False,
        disadvantage=False,
    )
    parried = game._block_parry_reaction(hero, kinkaris, hit)
    assert parried.outcome == "miss" and parried.target_ac == 20
    assert kinkaris.reaction_available is False

    # 3. King Suduk Warchief's Roar rallies nearby allies (+6 Temp HP) and spends 1/SR charge.
    count = game._block_turn_plan(suduk, [hero], hero)
    assert count == 3
    assert suduk.temp_hp == 6 and kinkaris.temp_hp == 6 and infantry.temp_hp == 6
    assert suduk.feature_uses["warchief_roar"] == 0

    # 4. Orc Relentless Endurance (p. 86): dropping Suduk from 50 -> 0 stops at 1 HP once!
    suduk.temp_hp = 0
    suduk.hp = 20
    game._hurt(suduk, 30, Dice(game.rng), damage_type="slashing", source=hero)
    assert suduk.hp == 1 and suduk.dead is False
    assert suduk.feature_uses["relentless_endurance"] == 0

    # Second lethal drop kills cleanly (without draining below max HP).
    game._hurt(suduk, 30, Dice(game.rng), damage_type="slashing", source=hero)
    assert suduk.hp == 0 and suduk.dead is True
