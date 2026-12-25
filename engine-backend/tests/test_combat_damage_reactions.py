"""R6 C4a parity and contract tests for extracted damage resolution and reaction callbacks.

Verifies:
1. `game_damage.py` and `game_reactions.py` have zero top-level runtime imports of `game`
   or `game_*` mixins and import cleanly in any order alongside `game.py`.
2. `GameSession` MRO and backwards-compatible imports (`settle_authored_object_damage`,
   `AuthoredObjectAttackMixin._hurt`, `ReactionMixin`) remain intact.
3. Explicit area, creature, concentration, reaction, and death callbacks work cleanly in
   isolation without constructing a full `GameSession`.
4. Live `GameSession` multi-component damage, interrupted Shield/Parry reactions,
   concentration checks, death cleanup, authored-object destruction, and combat-over
   aftermath preserve exact state, RNG, and wire behavior.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import random
import subprocess
import sys
from types import SimpleNamespace

import pytest

from combat_trace import compare_traces, load_fixture, record_scenario
from game import GameSession, _GameSessionBase, _hero
from game_authored_object_attack import (
    AuthoredObjectAttackMixin,
    AuthoredObjectUnit,
    settle_authored_object_damage as reexported_settle_object_damage,
)
from game_damage import (
    AreaDamageCallbacks,
    ConcentrationDamageCallbacks,
    CreatureDamageCallbacks,
    DamageCallbacks,
    DeathCallbacks,
    ReactionDamageCallbacks,
    apply_savage_attacker,
    apply_weapon_damage_cut,
    remove_dead_creature,
    remove_dead_object,
    resolve_authored_object_hurt,
    resolve_concentration_damage,
    resolve_creature_hurt,
    settle_authored_object_damage,
    settle_combat_aftermath,
)
from game_monster_web import MonsterWebMixin
from game_reactions import (
    ReactionCallbacks,
    ReactionMixin,
    dispatch_attack_damage_reactions,
    offer_shield_reaction,
    resolve_pre_damage_attack_reactions,
    resolve_shield_decision,
    run_magic_missile_reactions,
    spend_familiar_touch_reaction,
    try_counterspell_reaction,
    try_dissonant_whispers_flee_reaction,
)
from models import (
    AttackAction,
    CastAction,
    DecideAction,
    SettleCombatAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.attack import AttackResult
from srd.dice import Dice
from srd.sheets import apply_sheet


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _bare_unit(
    unit_id: str,
    *,
    name: str = "Hero",
    controller: str = "player",
    hp: int = 24,
    hp_max: int = 24,
    x: int = 3,
    y: int = 3,
) -> Unit:
    return Unit(
        id=unit_id,
        name=name,
        kind="fighter",
        controller=controller,
        position=Vec3(x=x, y=y, z=0),
        facing="N",
        hp=hp,
        hp_max=hp_max,
        armor_class=14,
        constitution=14,
        damage_dice=1,
        damage_die=8,
        damage_modifier=3,
    )


def test_zero_circular_runtime_imports_and_mro_preserved() -> None:
    for filename in ("game_damage.py", "game_reactions.py"):
        tree = ast.parse((BACKEND_DIR / filename).read_text(encoding="utf-8"))
        top_level: set[str] = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                top_level.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                top_level.add(node.module)
        forbidden = {
            name for name in top_level if name == "game" or name.startswith("game_")
        }
        assert forbidden == set(), f"{filename} unexpected top-level imports: {forbidden}"

    from game_action_dispatch import HURT_INTERCEPTOR_HOOKS
    assert reexported_settle_object_damage is settle_authored_object_damage
    assert GameSession._hurt is _GameSessionBase._hurt
    assert HURT_INTERCEPTOR_HOOKS == (
        "_intercept_authored_object_hurt",
        "_intercept_monster_web_hurt",
    )
    assert GameSession._intercept_authored_object_hurt is AuthoredObjectAttackMixin._intercept_authored_object_hurt
    assert GameSession._intercept_monster_web_hurt is MonsterWebMixin._intercept_monster_web_hurt
    mro = GameSession.__mro__
    assert mro.index(AuthoredObjectAttackMixin) < mro.index(MonsterWebMixin)
    assert mro.index(MonsterWebMixin) < mro.index(_GameSessionBase)
    assert mro.index(_GameSessionBase) < mro.index(ReactionMixin)


@pytest.mark.parametrize(
    "imports",
    [
        "import game_damage; import game_reactions; import game",
        "import game_reactions; import game_damage; import game",
        "import game; import game_damage; import game_reactions",
    ],
)
def test_import_order_independence(imports: str) -> None:
    proc = subprocess.run(
        [sys.executable, "-c", imports],
        cwd=str(BACKEND_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr


def test_resolve_creature_hurt_explicit_callbacks_nonlethal_and_lethal() -> None:
    events: list[tuple[str, object]] = []
    source = _bare_unit("caster-1", name="Mage", controller="player", x=1, y=1)
    source.concentrating_ability = "hunters_mark"
    source.concentration_target_ids = ["foe-1"]
    source.spell_modifiers = {"fireball": {"damage_type": "cold"}}

    victim = _bare_unit("foe-1", name="Goblin", controller="ai", hp=20, hp_max=20, x=2, y=2)
    victim.temp_hp = 3
    victim.conditions = ["oil_coated", "hypnotic_pattern", "hunters_mark"]
    victim.timed_conditions = {"oil_coated": 10}
    victim.concentrating_ability = "bless"
    victim.damage_resistances = []

    callbacks = DamageCallbacks(
        area=AreaDamageCallbacks(
            ignite_webs=lambda cells, src, height: events.append(("ignite_webs", (len(list(cells)), src.id if src else None, height))),
            aura_of_life_protects=lambda u: True,
            sync_warding_bonds=lambda: events.append(("sync_warding_bonds", None)),
        ),
        creature=CreatureDamageCallbacks(
            on_smoking_bay_damage=lambda u, comps: events.append(("smoking_bay", list(comps))),
            on_resistance_reduction=lambda u, comps, d: 2,
            on_status_damage=lambda u, amt, src: events.append(("status_damage", amt)),
            on_calm_emotions_witness=lambda u, amt: events.append(("calm_emotions", amt)),
            on_warding_bond_transfer=lambda u, amt, d: events.append(("warding_bond", amt)),
            on_hideous_laughter_damage=lambda u, amt: events.append(("hideous_laughter", amt)),
            on_break_sanctuary=lambda src, reason: events.append(("break_sanctuary", (src.id, reason))),
            on_l4_l6_damage=lambda u, amt, src: events.append(("l4_l6", amt)),
            on_l6_12_damage_taken=lambda u, src, amt, d, **kw: events.append(("l6_12", amt)),
            on_log=lambda kind, **kw: events.append(("log", kind)),
        ),
        concentration=ConcentrationDamageCallbacks(
            on_concentration_damage=lambda u, amt, d: events.append(("conc_damage", amt)),
            on_clear_turned_undead=lambda uid: events.append(("clear_turned", uid)),
        ),
        reaction=ReactionDamageCallbacks(
            on_species_damage_reaction=lambda u, src, amt: events.append(("species_react", amt)),
            on_warlock_hellish_rebuke=lambda u, src, amt: events.append(("hellish_rebuke", amt)),
        ),
        death=DeathCallbacks(
            on_warlock_enemy_downed=lambda u, src: events.append(("enemy_downed", u.id)),
            on_observe_death=lambda u, was_dead, cause: events.append(("observe_death", (u.id, was_dead, cause))),
            on_end_hide=lambda u, reason: events.append(("end_hide", reason)),
        ),
    )

    dice = Dice(random.Random(11))
    units = {source.id: source, victim.id: victim}

    # Non-lethal multi-component hit: fire triggers ignite_webs & oil (+5), resistance reduces by 2.
    # Raw: 4 slashing + 6 fire = 10; oil +5 = 15; resistance -2 = 13. Temp HP 3 absorbs 3 -> 10 HP dmg -> HP=10.
    taken = resolve_creature_hurt(
        units,
        victim,
        10,
        dice,
        components=[(4, "slashing"), (6, "fire")],
        source=source,
        callbacks=callbacks,
    )
    assert taken == 13
    assert victim.temp_hp == 0
    assert victim.hp == 10
    # Temporary Aura of Life necrotic resistance must be cleaned up.
    assert "necrotic" not in victim.damage_resistances
    assert "oil_coated" not in victim.conditions
    assert "hypnotic_pattern" not in victim.conditions
    assert ("ignite_webs", (1, "caster-1", None)) in events
    assert ("conc_damage", 13) in events
    assert ("species_react", 13) in events
    assert ("hellish_rebuke", 13) in events
    assert not any(ev[0] == "enemy_downed" for ev in events)

    # Lethal hit drops victim to 0 HP & triggers death callbacks instead of reaction callbacks.
    # Aura of Life halves 30 necrotic -> 15, and mock resistance reduces by 2 -> 13 (> HP 10).
    events.clear()
    lethal = resolve_creature_hurt(
        units,
        victim,
        30,
        dice,
        damage_type="necrotic",  # Halved by Aura of Life temporary resistance -> 15 -> -2 -> 13 > HP 10.
        source=source,
        callbacks=callbacks,
    )
    assert lethal == 13
    assert victim.hp == 0
    assert victim.dead is True
    assert ("enemy_downed", "foe-1") in events
    assert ("sync_warding_bonds", None) in events
    assert ("end_hide", "downed") in events
    assert ("clear_turned", "foe-1") in events
    assert ("observe_death", ("foe-1", False, "combat")) in events
    assert not any(ev[0] in {"species_react", "hellish_rebuke"} for ev in events)
    # Hunter's Mark concentration stays active on caster, target ID pruned.
    assert source.concentrating_ability == "hunters_mark"
    assert source.concentration_target_ids == []
    assert "hunters_mark" not in victim.conditions


def test_concentration_and_death_callbacks_isolated() -> None:
    ended: list[str] = []
    unit = _bare_unit("wiz-1", hp=12, hp_max=12)
    unit.concentrating_ability = "bless"
    # Huge damage -> DC 30, guaranteed fail with normal stats -> ends concentration.
    broke = resolve_concentration_damage(
        unit,
        60,
        Dice(random.Random(1)),
        on_end_concentration=ended.append,
    )
    assert broke is True
    assert ended == ["wiz-1"]

    # remove_dead_creature sets downed, strips dodge, and fires explicit DeathCallbacks.
    observed: list[tuple[str, bool, str]] = []
    cleared_sel: list[str] = []
    unit.controller = "ai"
    unit.hp = 0
    unit.conditions = ["dodge"]
    unit.timed_conditions = {"dodge": 1}
    unit.action_available = True
    unit.bonus_available = True
    unit.reaction_available = True
    unit.movement_remaining = 6.0
    ended.clear()

    remove_dead_creature(
        {unit.id: unit},
        unit.id,
        callbacks=DeathCallbacks(
            on_observe_death=lambda u, was_dead, cause: observed.append((u.id, was_dead, cause)),
            on_end_concentration=ended.append,
            on_clear_selection=cleared_sel.append,
        ),
    )
    assert unit.dead is True
    assert "downed" in unit.conditions
    assert "dodge" not in unit.conditions
    assert not unit.action_available and not unit.bonus_available and not unit.reaction_available
    assert unit.movement_remaining == 0.0
    assert observed == [("wiz-1", False, "combat")]
    assert ended == ["wiz-1"]
    assert cleared_sel == ["wiz-1"]

    # settle_combat_aftermath calls remove_dead_fn, surrender/combat_over when not native fear, and advance_queue.
    order: list[str] = []
    res = settle_combat_aftermath(
        "def-1",
        "atk-1",
        ["extra-1"],
        native_fear_active=False,
        remove_dead_fn=lambda uid: order.append(f"rm:{uid}"),
        callbacks=DeathCallbacks(
            on_check_surrender=lambda: order.append("surrender"),
            on_check_combat_over=lambda: order.append("combat_over"),
            on_advance_queue=lambda: order.append("advance") or "OK",
        ),
    )
    assert res == "OK"
    assert order == ["rm:def-1", "rm:atk-1", "rm:extra-1", "surrender", "combat_over", "advance"]


def test_authored_object_hurt_and_removal_callbacks() -> None:
    support_losses: list[str] = []
    unit = AuthoredObjectUnit(
        id="obj.crate",
        name="Crate",
        position=Vec3(x=1, y=1, z=0),
        hp=5,
        hp_max=5,
        armor_class=10,
        object_damageable=True,
        speed_feet=0,
        movement_max=0,
        movement_remaining=0,
        action_available=False,
        bonus_available=False,
        reaction_available=False,
    )
    # Test stale expected HP guard on remove_dead_object.
    with pytest.raises(ValueError, match="stale_object_destruction_projection"):
        remove_dead_object({unit.id: unit}, unit.id, expected_hp=1)

    units = {unit.id: unit}
    remove_dead_object(units, unit.id, expected_hp=0)
    assert unit.id not in units

    # Verify resolve_authored_object_hurt delegates support-loss callback cleanly.
    import game_damage

    orig_settle = game_damage.settle_authored_object_damage
    try:
        fake_state = SimpleNamespace(
            authored_objects={"obj.crate": SimpleNamespace(hp=0, burning=None)}
        )
        fake_owner = SimpleNamespace(program="prog", state=fake_state)
        game_damage.settle_authored_object_damage = lambda *a, **kw: 5
        unit.hp = 5
        taken = resolve_authored_object_hurt(
            unit,
            5,
            damage_type="slashing",
            check_projection=lambda u: None,
            get_owner=lambda: fake_owner,
            has_support_loss=lambda oid: oid == "obj.crate",
            on_support_loss=support_losses.append,
        )
        assert taken == 5
        assert unit.hp == 0
        assert support_losses == ["obj.crate"]
    finally:
        game_damage.settle_authored_object_damage = orig_settle


def test_weapon_damage_cut_and_savage_attacker() -> None:
    logs: list[str] = []
    attacker = _bare_unit("atk", name="Fighter")
    attacker.origin_feat = "savage_attacker"
    attacker.attack_kind = "melee"
    attacker.damage_dice = 1
    attacker.damage_die = 8
    defender = _bare_unit("def", name="Goblin", controller="ai")
    used: set[str] = set()
    initial = AttackResult(
        d20=15,
        d20_other=None,
        d20_total=19,
        target_ac=14,
        outcome="hit",
        critical=False,
        damage=4,
        damage_faces=(1,),
        advantage=False,
        disadvantage=False,
    )
    rerolled = apply_savage_attacker(
        attacker,
        defender,
        Dice(random.Random(3)),
        initial,
        savage_used_this_turn=used,
        push_log=lambda kind, **kw: logs.append(kw["text"]),
    )
    assert "atk" in used
    assert rerolled.damage >= initial.damage

    cut_res, sneak_x, mark_x, dealt, force_x = apply_weapon_damage_cut(
        replace(rerolled, damage=6),
        sneak_extra=4,
        mark_extra=3,
        dealt=10,
        force_extra=3,
        cut_total=5,
    )
    assert cut_res.damage == 0
    assert sneak_x == 2
    assert mark_x == 3
    assert dealt == 2
    assert force_x == 3


def test_reaction_lifecycle_explicit_callbacks() -> None:
    defender = _bare_unit("hero-1", name="Wizard", controller="player", hp=20, hp_max=20)
    defender.granted_abilities = ["shield"]
    defender.spell_slots_1 = 1
    defender.reaction_available = True
    attacker = _bare_unit("gob-1", name="Goblin", controller="ai")
    attacker.attack_kind = "melee"

    hit_result = AttackResult(
        d20=12,
        d20_other=None,
        d20_total=16,
        target_ac=14,
        outcome="hit",
        critical=False,
        damage=7,
        damage_faces=(5,),
        advantage=False,
        disadvantage=False,
    )

    # 1. Parry callback converts hit -> miss and skips Shield offer.
    continuations: list[dict] = []
    out = resolve_pre_damage_attack_reactions(
        attacker,
        defender,
        hit_result,
        "_finish_held_weapon",
        {"result": hit_result},
        units=[defender, attacker],
        paid_casts=set(),
        callbacks=ReactionCallbacks(
            is_own_turn=lambda u: False,
            parry_reaction=lambda atk, dfn, res: replace(res, outcome="miss", damage=0, damage_faces=(), target_ac=17),
            resolve_continuation=lambda cont, ctx: (continuations.append(ctx), "CONT")[1],
        ),
        weapon=True,
        profile_unit=attacker,
    )
    assert out == "CONT"
    assert len(continuations) == 1
    assert continuations[0]["result"].outcome == "miss"

    # 2. Without Parry, Shield reaction decision is offered and resolves hit -> miss on +5 AC.
    offered: list[dict] = []
    enqueued: list[object] = []
    cleared: list[bool] = []
    recorded_slots: list[tuple[str, int]] = []
    statuses: list[str] = []
    logs: list[str] = []
    continuations.clear()

    cb = ReactionCallbacks(
        is_own_turn=lambda u: False,
        offer_decision=lambda unit, label, detail, **kw: offered.append(kw),
        to_state=lambda: "STATE",
        push_log=lambda kind, **kw: logs.append(kw["text"]),
        enqueue=enqueued.append,
        status_break_invisibility=lambda u: None,
        end_hide=lambda u, r: None,
        add_status=lambda c, t, sp, conds, **kw: statuses.append(sp),
        record_spell_slot_turn=lambda uid, lvl: recorded_slots.append((uid, lvl)),
        clear_pending_decision=lambda: cleared.append(True),
        resolve_continuation=lambda cont, ctx: (continuations.append(ctx), "WEAPON_BEAT")[1],
    )

    ret = offer_shield_reaction(
        defender,
        hit_result,
        "_finish_held_weapon",
        {"result": hit_result},
        units=[defender, attacker],
        paid_casts=set(),
        callbacks=cb,
        weapon=True,
        profile_unit=attacker,
    )
    assert ret is None  # weapon=True returns None until decision resolves
    assert len(offered) == 1
    decision_data = offered[0]["data"]

    ans = resolve_shield_decision(
        defender,
        SimpleNamespace(id="use_1"),
        decision_data,
        SimpleNamespace(allocations={}),
        units=[defender, attacker],
        paid_casts=set(),
        callbacks=cb,
    )
    assert ans == "STATE"
    assert defender.spell_slots_1 == 0
    assert defender.reaction_available is False
    assert recorded_slots == [("hero-1", 1)]
    assert statuses == ["shield"]
    assert cleared == [True]
    assert enqueued == ["WEAPON_BEAT"]
    assert continuations[0]["result"].outcome == "miss"
    assert continuations[0]["result"].target_ac == 19

    # 3. Magic Missile multi-target Shield sequence finishes cleanly via on_finish when no slots remain.
    finished: list[int] = []
    mm_cb = replace(
        cb,
        resolve_continuation=lambda cont, ctx: (
            run_magic_missile_reactions(
                caster=ctx["caster"],
                ability=ctx["ability"],
                per_target=ctx["per_target"],
                index=ctx["index"],
                units=[defender, attacker],
                paid_casts=set(),
                callbacks=mm_cb,
                on_finish=lambda c, a, pt: (finished.append(len(pt)), "MM_DONE")[1],
            )
            if cont == "_magic_missile_reactions"
            else cb.resolve_continuation(cont, ctx)
        ),
    )
    mm_out = run_magic_missile_reactions(
        caster=attacker,
        ability=SimpleNamespace(id="magic_missile"),
        per_target=[(defender, [2, 2, 2], 6)],
        index=0,
        units=[defender, attacker],
        paid_casts=set(),
        callbacks=mm_cb,
        on_finish=lambda c, a, pt: (finished.append(len(pt)), "MM_DONE")[1],
    )
    assert mm_out == "MM_DONE"
    assert finished == [1]

    # 4. Counterspell, Familiar Touch, Dissonant Whispers flee, and Monk attack-damage reaction dispatch.
    disarmed: list[bool] = []
    spent_action: list[str] = []
    assert try_counterspell_reaction(
        attacker,
        SimpleNamespace(cost="action"),
        consume_action=lambda u, magic=True: spent_action.append(u.id),
        disarm=lambda: disarmed.append(True),
        counterspell_check=lambda u, a: True,
    )
    assert spent_action == ["gob-1"] and disarmed == [True]

    familiar = _bare_unit("fam-1", name="Owl", controller="player")
    familiar.reaction_available = True
    assert spend_familiar_touch_reaction(
        familiar,
        defender,
        SimpleNamespace(label="Cure Wounds"),
        defender,
        units={familiar.id: familiar, defender.id: defender},
        pending_decision=None,
        push_log=lambda *a, **kw: None,
    )
    assert familiar.reaction_available is False

    flee_queued: list[list[tuple[int, int]]] = []
    defender.reaction_available = True
    assert try_dissonant_whispers_flee_reaction(
        defender,
        attacker,
        SimpleNamespace(label="Dissonant Whispers"),
        save_success=False,
        plan_flee_route=lambda t, c: SimpleNamespace(path=[(3, 3), (4, 4)], facings=["N"]),
        push_log=lambda *a, **kw: None,
        queue_walk_with_oa=lambda u, path, facings, cancellable=False: flee_queued.append(path),
    )
    assert defender.reaction_available is False
    assert flee_queued == [[(3, 3), (4, 4)]]

    monk_calls: list[tuple] = []
    dispatch_attack_damage_reactions(
        defender,
        attacker,
        7,
        damage_type="slashing",
        attack_kind="melee",
        on_monk_attack_damage_reaction=lambda *a, **kw: monk_calls.append((a, kw)),
    )
    assert len(monk_calls) == 1 and monk_calls[0][1] == {"attack_kind": "melee"}


def test_live_gamesession_damage_reaction_concentration_and_aftermath() -> None:
    session = GameSession(rng=random.Random(101))
    session.show_deployment_zone = False
    session.deployment_pending = False
    session.deployment_zone = frozenset()
    session._pending = None
    session._playback_queue = []
    session.arena_encounter_id = "test.arena"

    wizard = _hero("hero-wiz", "Wizard", "mage", (4, 4), "N")
    wizard.granted_abilities = [*wizard.granted_abilities, "shield", "magic_missile"]
    wizard.spell_slots_1 = 2
    wizard.concentrating_ability = "bless"
    wizard.concentration_target_ids = ["hero-wiz"]

    goblin = apply_sheet(
        Unit(
            id="goblin-1",
            name="Goblin",
            kind="goblin_spear",
            controller="ai",
            position=Vec3(x=4, y=3, z=0),
            facing="S",
        )
    )
    session.units = {wizard.id: wizard, goblin.id: goblin}
    session.active_side = "player"
    session.selected_unit_id = wizard.id
    session.mark_arena_started()
    session._recompute_reachable(wizard)

    # Test Shield interruption on goblin attack via _resolve_held_weapon -> _decide_shield -> _settle_combat.
    session.active_side = "enemy"
    goblin.action_available = True
    # Force an attack roll that hits base AC but misses with +5 Shield AC.
    session.pending_decision = None
    offer = session._shield_attack(
        wizard,
        AttackResult(
            d20=13,
            d20_other=None,
            d20_total=wizard.armor_class + 1,
            target_ac=wizard.armor_class,
            outcome="hit",
            critical=False,
            damage=5,
            damage_faces=(3,),
            advantage=False,
            disadvantage=False,
        ),
        "_finish_held_weapon",
        {
            "attacker": goblin,
            "bless_d4": 0,
            "cleave": False,
            "horde": False,
            "multiattack": False,
            "dark": False,
            "defender": wizard,
            "defender_facing_at_strike": wizard.facing,
            "dice": Dice(session.rng),
            "invis_dis": False,
            "light_bonus": False,
            "mockery": False,
            "opportunity": False,
            "origin": (4, 3),
            "target": (4, 4),
            "was_hidden": False,
            "saved_stealth_dc": None,
        },
        weapon=True,
        profile_unit=goblin,
    )
    assert offer is None
    assert session.pending_decision is not None
    assert session.pending_decision.unit_id == wizard.id

    # Invalid allocation on Shield must reject with zero state/RNG mutation.
    before_rng = session.rng.getstate()
    before_slots = wizard.spell_slots_1
    with pytest.raises(ValueError, match="Shield does not allocate resources"):
        session.apply(
            DecideAction(
                decision_id=session.pending_decision.id,
                option_id="use_1",
                allocations={wizard.id: 1},
            )
        )
    assert session.rng.getstate() == before_rng
    assert wizard.spell_slots_1 == before_slots
    assert session.pending_decision is not None

    state = session.apply(
        DecideAction(decision_id=session.pending_decision.id, option_id="use_1")
    )
    assert state.pending_decision is None
    assert "shield" in wizard.conditions
    assert wizard.spell_slots_1 == 1
    assert state.playback is not None and state.playback.outcome == "miss"

    # Settle combat playback and then finish goblin with Magic Missile -> death -> aftermath.
    state = session.apply(SettleCombatAction())
    assert state.playback is None

    session.active_side = "player"
    session.selected_unit_id = wizard.id
    wizard.action_available = True
    goblin.hp = 1
    state = session.apply(CastAction(unit_id=wizard.id, ability_id="magic_missile", target_id=goblin.id))
    assert goblin.hp == 0
    state = session.apply(SettleCombatAction())
    assert goblin.dead is True
    assert session.combat_over is True


@pytest.mark.parametrize(
    "scenario_id",
    [
        "sandbox_deployment_and_combat",
        "sandbox_interruption_reactions_concentration",
        "sandbox_area_and_limited_resources",
        "regional_borders_combat",
    ],
)
def test_c1_damage_and_reaction_traces_unchanged(scenario_id: str) -> None:
    expected = load_fixture(scenario_id)
    actual = record_scenario(scenario_id)
    diffs = compare_traces(expected, actual)
    assert diffs == [], f"Trace drift in {scenario_id}:\n" + "\n".join(diffs[:20])
