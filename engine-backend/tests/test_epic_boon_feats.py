"""Comprehensive SRD 5.2 test suite for all 7 Epic Boon Feats (Level 19+, cap 30).

Canonical authority: Feats → Epic Boon Feats (p. 88), Rules Glossary →
D20 Test (p. 180), Darkness (p. 180), Dim Light (p. 181), Invisible (p. 184),
Teleportation (p. 190), Truesight (p. 192), rules/SRD_CC_v5.2.pdf;
attribution in repo-root NOTICE.
"""
from __future__ import annotations

import random

import pytest

from adventure.advancement import preview as advancement_preview
from adventure.level_choices import apply_level_choices, choices_for
from adventure.progression import apply_class_level
from adventure.resources import recover, recover_short_rest
from combat import resolve_unit_attack
from combat_preview import weapon_target_preview
from game import GameSession
from models import (
    AreaEffect,
    AttackAction,
    CastAction,
    DecideAction,
    EndTurnAction,
    SelectAction,
    SettleCombatAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import get_ability
from srd.character import CharacterDraft, CharacterRecord, finalize_character, unit_from_character
from srd.dice import Dice
from srd.effects import collect_unit_effects
from srd.epic_boons import (
    EPIC_BOON_IDS,
    SPELLCASTING_FEATURE_CLASSES,
    boon_of_fate_can_flip,
    has_merge_with_shadows,
    sync_epic_boon_traits,
    tile_lighting,
    unit_in_dim_or_dark,
)
from srd.feature_rules import has_feat
from srd.hide import observer_can_see
from srd.saves import resolve_save
from srd.status import damage_after_traits, remove_status, sync_status


class _ScriptedRng(random.Random):
    """Deterministic RNG yielding scripted randint rolls before falling back."""

    def __init__(self, rolls: list[int] | tuple[int, ...] = ()):
        super().__init__(42)
        self._rolls = list(rolls)

    def __deepcopy__(self, memo):
        clone = _ScriptedRng(list(self._rolls))
        clone.setstate(self.getstate())
        return clone

    def randint(self, a: int, b: int) -> int:
        if self._rolls:
            val = self._rolls.pop(0)
            return max(a, min(b, val))
        return super().randint(a, b)


def _fresh_game() -> GameSession:
    game = GameSession(rng=random.Random(7))
    game.show_deployment_zone = False
    # Clear scenery around center so LOS/movement tests stay deterministic.
    for uid in [
        k for k, u in list(game.units.items())
        if u.controller == "scenery"
    ]:
        game.units.pop(uid, None)
    return game


def _make_hero(
    game: GameSession,
    unit_id: str = "fighter-1",
    *,
    kit: str = "fighter",
    subclass: str = "champion",
    level: int = 19,
    boons: tuple[str, ...] = (),
    pos: tuple[int, int] = (5, 5),
    **stats: int,
) -> Unit:
    u = game.units[unit_id]
    u.class_kit = kit
    u.subclass = subclass
    u.advancement_feats = {str(19 - i): b for i, b in enumerate(boons)}
    apply_class_level(u, level)
    for k, v in stats.items():
        setattr(u, k, v)
    sync_epic_boon_traits(u)
    recover(u, u)
    u.position = Vec3(x=pos[0], y=pos[1], z=0)
    u.action_available = True
    u.bonus_available = True
    u.reaction_available = True
    return u


def _make_enemy(
    game: GameSession,
    *,
    pos: tuple[int, int] = (6, 5),
    hp: int = 150,
    ac: int = 15,
    resists: list[str] | None = None,
    immunities: list[str] | None = None,
    vulnerabilities: list[str] | None = None,
) -> Unit:
    enemies = [u for u in game.units.values() if u.controller == "ai"]
    foe = enemies[0]
    for extra in enemies[1:]:
        game.units.pop(extra.id, None)
    foe.position = Vec3(x=pos[0], y=pos[1], z=0)
    foe.hp = foe.hp_max = hp
    foe.armor_class = foe.melee_defense = ac
    foe.damage_resistances = list(resists or [])
    foe.damage_immunities = list(immunities or [])
    foe.damage_vulnerabilities = list(vulnerabilities or [])
    return foe


def _settle_if_pending(game: GameSession) -> None:
    for _ in range(10):
        if game._pending is not None:
            game.apply(SettleCombatAction(type="settle_combat"))
        else:
            break


# ===========================================================================
# 1. Prerequisites, Ability Cap 30, Non-Repeatability & Persistence (p. 88)
# ===========================================================================

def test_epic_boon_prerequisites_cap_30_non_repeatable_and_persistence():
    """SRD 5.2 p. 88: Level 19+, cap 30, Spellcasting prereq for Spell Recall, non-repeatable."""
    game = _fresh_game()
    wiz = _make_hero(game, "mage-1", kit="wizard", subclass="evoker", level=18, intelligence=20, constitution=20)
    wiz.advancement_feats = {"4": "ability_score_improvement", "8": "alert", "12": "ability_score_improvement", "16": "skilled"}
    wiz.level_choices = {"spell_mastery_1": "magic_missile", "spell_mastery_2": "misty_step"}

    # Below level 19: zero Epic Boons offered.
    wiz16 = wiz.model_copy(deep=True)
    wiz16.class_level = 15
    wiz16.advancement_feats.pop("16", None)
    opts16 = next(c for c in choices_for(wiz16, 16) if c.id == "ability_score_improvement").options
    assert not any(o.startswith("Boon of ") for o in opts16)

    # Direct bypass below L19 rejected.
    with pytest.raises(ValueError, match="level 19|eligible"):
        apply_level_choices(wiz16, 16, {"ability_score_improvement": ["Boon of Fate: Intelligence +1"]})

    # At L19: Wizard (Spellcasting) gets all 7 Epic Boons, including INT 20 -> 21.
    opts19 = next(c for c in choices_for(wiz, 19) if c.id == "ability_score_improvement").options
    assert "Boon of Spell Recall: Intelligence +1" in opts19
    assert "Boon of Spell Recall: Strength +1" not in opts19  # INT/WIS/CHA only
    assert "Boon of Irresistible Offense: Strength +1" in opts19
    assert "Boon of Irresistible Offense: Intelligence +1" not in opts19  # STR/DEX only

    # Warlock (Pact Magic, NOT Spellcasting feature) is excluded from Boon of Spell Recall.
    lock = _make_hero(game, "rogue-1", kit="warlock", subclass="fiend_patron", level=18, charisma=20)
    lock.advancement_feats = {"4": "alert", "8": "skilled", "12": "savage_attacker", "16": "ability_score_improvement"}
    lock_opts19 = next(c for c in choices_for(lock, 19) if c.id == "ability_score_improvement").options
    assert not any(o.startswith("Boon of Spell Recall:") for o in lock_opts19)
    assert any(o.startswith("Boon of Fate:") for o in lock_opts19)

    # Apply Boon of Spell Recall +1 INT (20 -> 21) and verify cap 30 + non-repeatability.
    apply_level_choices(wiz, 19, {"ability_score_improvement": ["Boon of Spell Recall: Intelligence +1"]})
    assert wiz.intelligence == 21
    assert has_feat(wiz, "boon_of_spell_recall")

    # Non-repeatable: cannot take Boon of Spell Recall a second time.
    wiz.advancement_feats = {"16": "boon_of_spell_recall"}
    opts_again = next(c for c in choices_for(wiz, 19) if c.id == "ability_score_improvement").options
    assert not any(o.startswith("Boon of Spell Recall:") for o in opts_again)

    # Cap 30: 29 -> 30 succeeds, 30 is excluded from Epic Boon options; ASI still caps at 20.
    ftr = _make_hero(game, "fighter-1", kit="fighter", subclass="champion", level=18, strength=29, dexterity=30)
    ftr.advancement_feats = {"4": "alert", "6": "skilled", "8": "savage_attacker", "12": "ability_score_improvement", "14": "ability_score_improvement", "16": "ability_score_improvement"}
    ftr.level_four_feat = "alert"
    ftr.fighting_style = "great_weapon_fighting"
    ftr.style_choice_level = 1
    ftr.level_choices["additional_fighting_style"] = "defense"
    ftr.mastery_weapons = ["longsword", "longbow", "greatsword", "dagger", "quarterstaff", "shortbow"]
    ftr_opts = next(c for c in choices_for(ftr, 19) if c.id == "ability_score_improvement").options
    assert "Boon of Irresistible Offense: Strength +1" in ftr_opts
    assert "Boon of Irresistible Offense: Dexterity +1" not in ftr_opts  # already 30
    assert not any(o.startswith("Strength +") for o in ftr_opts)  # ASI still caps at 20
    apply_level_choices(ftr, 19, {"ability_score_improvement": ["Boon of Irresistible Offense: Strength +1"]})
    assert ftr.strength == 30
    assert ftr.level_choices["boon_irresistible_ability"] == "strength"

    # Character sheet preview surfaces chosen Epic Boon summary lines.
    ftr.class_level = 19
    sheet = advancement_preview(ftr, earned_level=19, party_xp=305000, party_size=1, can_confirm=True)
    assert any("Boon of Irresistible Offense" in line and "+30 Strength" in line for line in sheet.gains)

    # CharacterRecord round-trip persistence preserves Epic Boons, >20 score, senses, and abilities.
    for boon_id, check in (
        ("boon_of_the_night_spirit", lambda u: "merge_with_shadows" in u.granted_abilities),
        ("boon_of_truesight", lambda u: "truesight_60" in u.senses),
        ("boon_of_dimensional_travel", lambda u: "blink_steps" in u.granted_abilities),
        ("boon_of_fate", lambda u: u.feature_uses.get("boon_of_fate") == 1),
    ):
        rec = finalize_character(CharacterDraft(name="Sera", class_id="cleric", species_id="human", background_id="acolyte"))
        rec.class_level = 19
        rec.subclass = "life_domain"
        rec.wisdom = 24
        rec.advancement_feats = {"19": boon_id}
        dumped = CharacterRecord.model_validate_json(rec.model_dump_json())
        restored = unit_from_character(dumped, (5, 5), "N", unit_id="cleric-1")
        assert restored.wisdom == 24
        assert has_feat(restored, boon_id)
        assert check(restored)


# ===========================================================================
# 2. Boon of Combat Prowess — Peerless Aim (SRD 5.2 p. 88)
# ===========================================================================

def test_combat_prowess_weapon_nat1_skip_once_per_turn_and_lore_bard_safety():
    """Peerless Aim turns weapon/nat-1 misses into hits, never reverted by Cutting Words, 1/turn."""
    game = _fresh_game()
    fighter = _make_hero(game, "fighter-1", kit="fighter", subclass="champion", level=19, boons=("boon_of_combat_prowess",), pos=(5, 5), strength=20)
    # Put a Lore Bard on the board too so Cutting Words checks execute on hits!
    bard = _make_hero(game, "cleric-1", kit="bard", subclass="college_of_lore", level=19, pos=(5, 6), charisma=20)
    bard.feature_uses["bardic"] = 5
    foe = _make_enemy(game, pos=(6, 5), hp=200, ac=25)
    game.apply(SelectAction(type="select", unit_id=fighter.id))

    # Nat 1 weapon miss -> Peerless Aim prompts! Skip preserves the use.
    game.rng = _ScriptedRng([1, 5, 1, 6])
    st = game.apply(AttackAction(type="attack", unit_id=fighter.id, target_id=foe.id))
    assert st.pending_decision is not None
    assert st.pending_decision.label == "Boon of Combat Prowess"
    assert st.pending_decision.icon == "boon_of_combat_prowess"
    st = game.apply(DecideAction(type="decide", decision_id=st.pending_decision.id, option_id="skip"))
    _settle_if_pending(game)
    assert game.units[foe.id].hp == 200
    assert not game.units[fighter.id].feature_uses.get("combat_prowess_used", 0)

    # Second strike (Extra Attack) also rolls nat 1 -> Peerless Aim prompts again; Use turns it into a hit!
    game.rng = _ScriptedRng([1, 6, 4])
    st = game.apply(AttackAction(type="attack", unit_id=fighter.id, target_id=foe.id))
    assert st.pending_decision is not None
    assert st.pending_decision.label == "Boon of Combat Prowess"
    st = game.apply(DecideAction(type="decide", decision_id=st.pending_decision.id, option_id="use"))
    # Lore Bard on board may offer Cutting Words on the resulting damage roll; skip it if prompted.
    if st.pending_decision is not None and st.pending_decision.label == "Cutting Words":
        st = game.apply(DecideAction(type="decide", decision_id=st.pending_decision.id, option_id="skip"))
    _settle_if_pending(game)
    assert game.units[foe.id].hp < 200, "Peerless Aim hit must deal damage and never be reverted by Cutting Words block!"
    assert game.units[fighter.id].feature_uses.get("combat_prowess_used", 0) == 1

    # Third strike same turn misses -> NO Peerless Aim prompt (1/until start of next turn).
    hp_mid = game.units[foe.id].hp
    game.rng = _ScriptedRng([2])
    st = game.apply(AttackAction(type="attack", unit_id=fighter.id, target_id=foe.id))
    assert st.pending_decision is None
    _settle_if_pending(game)
    assert game.units[foe.id].hp == hp_mid

    # Start of fighter's next turn resets combat_prowess_used.
    game._tier4_turn_start(game.units[fighter.id])
    assert not game.units[fighter.id].feature_uses.get("combat_prowess_used", 0)


def test_combat_prowess_spell_attack_and_shield_rescue():
    """Peerless Aim works on spell attack misses AND when Shield turns a hit into a miss."""
    game = _fresh_game()
    wiz = _make_hero(game, "mage-1", kit="wizard", subclass="evoker", level=19, boons=("boon_of_combat_prowess",), pos=(5, 5), intelligence=20)
    if "fire_bolt" not in wiz.granted_abilities:
        wiz.granted_abilities.append("fire_bolt")
    foe = _make_enemy(game, pos=(8, 5), hp=200, ac=25)
    game.apply(SelectAction(type="select", unit_id=wiz.id))

    # Missed Fire Bolt spell attack -> Peerless Aim rescues it!
    game.rng = _ScriptedRng([2, 8, 8, 8, 8])
    st = game.apply(CastAction(type="cast", unit_id=wiz.id, ability_id="fire_bolt", target_id=foe.id))
    assert st.pending_decision is not None
    assert st.pending_decision.label == "Boon of Combat Prowess"
    st = game.apply(DecideAction(type="decide", decision_id=st.pending_decision.id, option_id="use"))
    _settle_if_pending(game)
    assert game.units[foe.id].hp < 200

    # Shield turning a hit into a miss -> Peerless Aim rescues it!
    game2 = _fresh_game()
    fighter = _make_hero(game2, "fighter-1", kit="fighter", subclass="champion", level=19, boons=("boon_of_combat_prowess",), pos=(5, 5), strength=20)
    # Give enemy Shield reaction (test via resolve_shield_decision directly or player-side Shield).
    # In engine, Shield reaction prompts for player targets, so let's verify the Shield->Peerless Aim path via resolve_shield_decision!
    from game_reactions import resolve_shield_decision, session_reaction_callbacks
    from srd.attack import AttackResult
    from models import DecisionOption
    target = _make_hero(game2, "mage-1", kit="wizard", subclass="evoker", level=19, pos=(6, 5), intelligence=20)
    target.spell_slots_1 = 2
    if "shield" not in target.granted_abilities:
        target.granted_abilities.append("shield")
    hit_result = AttackResult(d20=10, d20_other=None, d20_total=18, target_ac=16, outcome="hit", critical=False, damage=12, damage_faces=(7,))
    captured = {}

    def _capture_cont(result, **_kw):
        captured["result"] = result
        return None

    game2._test_shield_cont = _capture_cont
    data = {
        "result": hit_result,
        "continuation": "_test_shield_cont",
        "context": {"attacker": fighter, "defender": target, "dice": Dice(_ScriptedRng([6]))},
        "weapon": False,
        "subtle": False,
        "profile_unit": fighter,
        "profile": {},
    }
    from tactical_checks import AwaitCheck, _checks
    # First pass without answers: Shield turns 18 vs 16 into 18 vs 21 (miss) -> raises AwaitCheck for Boon of Combat Prowess!
    tok = _checks.set({"host": game2, "answers": [], "index": 0})
    try:
        with pytest.raises(AwaitCheck) as exc_info:
            resolve_shield_decision(
                target, DecisionOption(id="use_1", label="L1"), data,
                DecideAction(type="decide", decision_id=1, option_id="use_1"),
                units=game2.units.values(), paid_casts=(), callbacks=session_reaction_callbacks(game2),
            )
        assert exc_info.value.kind == "boon_of_combat_prowess"
        sig = exc_info.value.result
    finally:
        _checks.reset(tok)

    # Replay answering "use" -> Shield-blocked attack turns back into a hit!
    remove_status(target, spell="shield")
    game2._spell_slot_turn.reset()
    target.reaction_available = True
    target.spell_slots_1 = 2
    fighter.feature_uses.pop("combat_prowess_used", None)
    tok = _checks.set({"host": game2, "answers": [(sig, "use")], "index": 0})
    try:
        resolve_shield_decision(
            target, DecisionOption(id="use_1", label="L1"), data,
            DecideAction(type="decide", decision_id=1, option_id="use_1"),
            units=game2.units.values(), paid_casts=(), callbacks=session_reaction_callbacks(game2),
        )
    finally:
        _checks.reset(tok)
    assert captured["result"].outcome == "hit"
    assert captured["result"].damage > 0
    assert fighter.feature_uses.get("combat_prowess_used") == 1


# ===========================================================================
# 3. Boon of Dimensional Travel — Blink Steps (SRD 5.2 p. 88)
# ===========================================================================

def test_dimensional_travel_magic_action_extra_attack_action_surge_and_exclusions():
    """Blink Steps auto-prompts on Magic/final Attack strike, HUD button mid-Extra-Attack ends remaining strikes, skips Bonus/OA/Dash."""
    game = _fresh_game()
    wiz = _make_hero(game, "mage-1", kit="wizard", subclass="evoker", level=19, boons=("boon_of_dimensional_travel",), pos=(5, 5), intelligence=20)
    for aid in ("fire_bolt", "misty_step", "blink_steps"):
        if aid not in wiz.granted_abilities:
            wiz.granted_abilities.append(aid)
    foe = _make_enemy(game, pos=(8, 5), hp=200, ac=10)
    game.apply(SelectAction(type="select", unit_id=wiz.id))

    # Bonus Action spell (Misty Step) must NOT trigger Blink Steps!
    st = game.apply(CastAction(type="cast", unit_id=wiz.id, ability_id="misty_step", target=Vec2(x=5, y=6)))
    _settle_if_pending(game)
    assert game.pending_decision is None
    assert not wiz.feature_uses.get("blink_steps_ready", 0)

    # Magic Action (Fire Bolt) auto-prompts Blink Steps tile picker after playback settles!
    game.rng = _ScriptedRng([15, 5, 5, 5, 5])
    st = game.apply(CastAction(type="cast", unit_id=wiz.id, ability_id="fire_bolt", target_id=foe.id))
    _settle_if_pending(game)
    assert game.pending_decision is not None
    assert game.pending_decision.label == "Blink Steps"
    assert game.pending_decision.icon == "blink_steps"
    # Pick a tile 30 ft away (6 squares east from (5,6) -> (11,6) or (5,12))
    dest_opt = next(o for o in game.pending_decision.options if o.target and (o.target.x, o.target.y) == (5, 11))
    st = game.apply(DecideAction(type="decide", decision_id=game.pending_decision.id, option_id=dest_opt.id))
    _settle_if_pending(game)
    assert (wiz.position.x, wiz.position.y) == (5, 11)
    assert not wiz.feature_uses.get("blink_steps_ready", 0)

    # Extra Attack (L19 Fighter = 3 strikes): strike 1 leaves remaining == 2 -> NO auto-popup, free HUD button enabled!
    fighter = _make_hero(game, "fighter-1", kit="fighter", subclass="champion", level=19, boons=("boon_of_dimensional_travel",), pos=(7, 5), strength=20)
    game.apply(SelectAction(type="select", unit_id=fighter.id))
    game.rng = _ScriptedRng([15, 5])
    game.apply(AttackAction(type="attack", unit_id=fighter.id, target_id=foe.id))
    _settle_if_pending(game)
    assert game._remaining_attack_strikes(fighter) == 2
    assert game.pending_decision is None
    assert fighter.feature_uses.get("blink_steps_ready", 0) == 1

    # Clicking Blink Steps mid-Extra-Attack teleports AND ends remaining strikes (User Decision A3)!
    game.apply(CastAction(type="cast", unit_id=fighter.id, ability_id="blink_steps", target=Vec2(x=7, y=10)))
    _settle_if_pending(game)
    assert (fighter.position.x, fighter.position.y) == (7, 10)
    assert game._remaining_attack_strikes(fighter) == 0

    # Action Surge opening a second Attack action re-arms Blink Steps, and final strike auto-prompts!
    fighter.position = Vec3(x=7, y=5, z=0)
    fighter.extra_action = True
    for _ in range(3):
        game.rng = _ScriptedRng([15, 4])
        game.apply(AttackAction(type="attack", unit_id=fighter.id, target_id=foe.id))
        _settle_if_pending(game)
    assert game._remaining_attack_strikes(fighter) == 0
    assert game.pending_decision is not None
    assert game.pending_decision.label == "Blink Steps"
    game.apply(DecideAction(type="decide", decision_id=game.pending_decision.id, option_id="skip"))
    _settle_if_pending(game)

    # Light Bonus Action offhand attack must NOT arm Blink Steps!
    fighter = game.units["fighter-1"]
    fighter.feature_uses.pop("blink_steps_ready", None)
    fighter.feature_uses.pop("blink_steps_auto", None)
    fighter.action_available = False
    fighter.extra_action = False
    fighter.bonus_available = True
    fighter.weapon_properties = ["light"]
    fighter.light_extra_ready = True
    game.rng = _ScriptedRng([15, 4])
    game.apply(AttackAction(type="attack", unit_id=fighter.id, target_id=foe.id))
    _settle_if_pending(game)
    assert fighter.feature_uses.get("blink_steps_ready", 0) == 0
    assert game.pending_decision is None


def test_dimensional_travel_grapple_escape_and_sight_restrictions():
    """Blink Steps escapes Grapple, refuses Blinded / Fog Cloud / >30 ft / occupied tiles."""
    game = _fresh_game()
    hero = _make_hero(game, "fighter-1", kit="fighter", subclass="champion", level=19, boons=("boon_of_dimensional_travel",), pos=(5, 5))
    foe = _make_enemy(game, pos=(6, 5), hp=150, ac=10)
    # Grapple hero by foe
    from srd.grapple import apply_grapple
    apply_grapple(foe, hero, game.units.values(), dc=15, free_hands=2)
    assert "grappled" in hero.conditions

    hero.feature_uses["blink_steps_ready"] = 1
    # Place Fog Cloud over (5, 9) so it cannot be seen!
    foe.area_effects.append(
        AreaEffect(id="fog1", ability_id="fog_cloud", source_id=foe.id, origin=Vec2(x=5, y=9), tiles=[Vec2(x=5, y=9)], slot_level=1)
    )
    game._refresh_area_projection()
    legal = {(t.x, t.y) for t in game._blink_steps_tiles(hero)}
    assert (5, 9) not in legal, "Fog Cloud tile is unseen and illegal for Blink Steps"
    assert (5, 11) not in legal, "Tile directly behind Fog Cloud has blocked sight and is illegal"
    assert (6, 5) not in legal, "Occupied tile is illegal for Blink Steps"
    assert (12, 5) not in legal, ">30 ft (7 squares) is illegal for Blink Steps"
    assert (11, 5) in legal, "Unoccupied visible tile 30 ft east (6 squares) is legal"

    # Blinded -> zero legal tiles!
    hero.conditions.append("blinded")
    assert game._blink_steps_tiles(hero) == []
    hero.conditions.remove("blinded")

    # Teleporting 30 ft away escapes Grapple cleanly!
    game.apply(SelectAction(type="select", unit_id=hero.id))
    game.apply(CastAction(type="cast", unit_id=hero.id, ability_id="blink_steps", target=Vec2(x=11, y=5)))
    _settle_if_pending(game)
    assert (hero.position.x, hero.position.y) == (11, 5)
    assert "grappled" not in hero.conditions


# ===========================================================================
# 4. Boon of Fate — Improve Fate ±2d4 (SRD 5.2 p. 88)
# ===========================================================================

def test_boon_of_fate_bonus_penalty_a2_guards_range_and_recharge():
    """Improve Fate adds +2d4 to ally fails and -2d4 to enemy passes within 60 ft, obeys A2 flip guards, recharges on Init/SR/LR."""
    game = _fresh_game()
    cleric = _make_hero(game, "cleric-1", kit="cleric", subclass="life_domain", level=19, boons=("boon_of_fate",), pos=(5, 5), wisdom=20)
    fighter = _make_hero(game, "fighter-1", kit="fighter", subclass="champion", level=19, pos=(6, 5), strength=20)
    foe = _make_enemy(game, pos=(7, 5), hp=200, ac=19)

    # Pure A2 filter checks
    # Ally miss by 4 (total 15 vs AC 19) -> bonus prompt!
    assert boon_of_fate_can_flip(fighter, cleric, succeeded=False, total=15, target=19, d20=4, kind="attack") == "bonus"
    # Ally miss by 9 (total 10 vs AC 19, max +8 = 18 < 19) -> skipped!
    assert boon_of_fate_can_flip(fighter, cleric, succeeded=False, total=10, target=19, d20=2, kind="attack") is None
    # Ally nat 1 attack or death save -> skipped!
    assert boon_of_fate_can_flip(fighter, cleric, succeeded=False, total=15, target=19, d20=1, kind="attack") is None
    assert boon_of_fate_can_flip(fighter, cleric, succeeded=False, total=5, target=10, d20=1, kind="death") is None
    # Ally non-nat-1 failed death save -> bonus prompt!
    assert boon_of_fate_can_flip(fighter, cleric, succeeded=False, total=6, target=10, d20=6, kind="death") == "bonus"
    # Enemy hit by 4 (total 22 vs AC 18, non-crit) -> penalty prompt!
    assert boon_of_fate_can_flip(foe, cleric, succeeded=True, total=22, target=18, d20=14, kind="attack") == "penalty"
    # Enemy hit by 9 (total 27 vs AC 18, 27-8=19 >= 18) -> skipped!
    assert boon_of_fate_can_flip(foe, cleric, succeeded=True, total=27, target=18, d20=19, kind="attack") is None
    # Enemy nat 20 / critical hit -> skipped!
    assert boon_of_fate_can_flip(foe, cleric, succeeded=True, total=22, target=18, d20=20, kind="attack", critical=True) is None
    # Beyond 60 ft (13 squares) -> skipped!
    foe_far = foe.model_copy(deep=True)
    foe_far.position = Vec3(x=18, y=5, z=0)
    assert boon_of_fate_can_flip(foe_far, cleric, succeeded=True, total=22, target=18, d20=14, kind="attack") is None

    # Live combat test 1: Ally missed attack rescued with +2d4!
    game.apply(SelectAction(type="select", unit_id=fighter.id))
    # Fighter attack bonus at L19 STR 20 (+5) + PB (+6) = +11. Roll d20=5 -> total 16 vs AC 19 (miss by 3!).
    # Boon of Fate rolls 2d4 = [3, 3] = +6 -> 22 >= 19 -> HIT!
    game.rng = _ScriptedRng([5, 3, 3, 6])
    st = game.apply(AttackAction(type="attack", unit_id=fighter.id, target_id=foe.id))
    assert st.pending_decision is not None
    assert st.pending_decision.label == "Boon of Fate"
    assert st.pending_decision.icon == "boon_of_fate"
    st = game.apply(DecideAction(type="decide", decision_id=st.pending_decision.id, option_id="use"))
    _settle_if_pending(game)
    assert game.units[foe.id].hp < 200
    assert game.units[cleric.id].feature_uses["boon_of_fate"] == 0

    # Turn start does NOT recharge Boon of Fate; Short Rest & Initiative DO!
    live_cleric = game.units[cleric.id]
    live_foe = game.units[foe.id]
    game._tier4_turn_start(live_cleric)
    assert live_cleric.feature_uses["boon_of_fate"] == 0
    recover_short_rest(live_cleric)
    assert live_cleric.feature_uses["boon_of_fate"] == 1
    live_cleric.feature_uses["boon_of_fate"] = 0
    game._tier4_on_initiative(live_cleric)
    assert live_cleric.feature_uses["boon_of_fate"] == 1

    # Live combat test 2: Enemy passes Sacred Flame DEX save -> Cleric subtracts 2d4 to flip it into a FAILURE!
    if "sacred_flame" not in live_cleric.granted_abilities:
        live_cleric.granted_abilities.append("sacred_flame")
    live_foe.dexterity = 14  # +2 mod
    hp_before = live_foe.hp
    game.apply(SelectAction(type="select", unit_id=live_cleric.id))
    # Cleric save DC = 8 + 5 + 6 = 19. Foe rolls d20=18 -> 20 >= 19 (passes by 1!).
    # Boon of Fate subtracts 2d4 = [3, 3] = -6 -> 14 < 19 -> FAIL! Sacred Flame deals full damage!
    game.rng = _ScriptedRng([18, 3, 3, 6, 6, 6, 6])
    st = game.apply(CastAction(type="cast", unit_id=live_cleric.id, ability_id="sacred_flame", target_id=live_foe.id))
    assert st.pending_decision is not None
    assert st.pending_decision.label == "Boon of Fate"
    assert "subtract 2d4" in st.pending_decision.detail
    st = game.apply(DecideAction(type="decide", decision_id=st.pending_decision.id, option_id="use"))
    _settle_if_pending(game)
    # Live combat test 3: Enemy weapon attack hits hero -> Cleric subtracts 2d4 to flip HIT into MISS!
    from combat import effective_ac
    live_cleric = game.units[cleric.id]
    live_fighter = game.units[fighter.id]
    live_foe = game.units[foe.id]
    live_cleric.feature_uses["boon_of_fate"] = 1
    eff_ac = effective_ac(live_fighter)
    # Set enemy attack bonus so d20=14 beats Fighter's effective AC by exactly 2 (flippable by -2d4!).
    live_foe.mastery_marks.clear()
    live_foe.melee_attack = live_foe.attack_bonus = (eff_ac + 2) - 14
    from tactical_checks import AwaitCheck, _checks
    tok = _checks.set({"host": game, "answers": [], "index": 0})
    try:
        with pytest.raises(AwaitCheck) as exc_atk:
            resolve_unit_attack(live_foe, live_fighter, Dice(_ScriptedRng([14, 4])), game.units.values())
        assert exc_atk.value.kind == "boon_of_fate"
        assert "subtract 2d4" in exc_atk.value.detail
        atk_sig = exc_atk.value.result
    finally:
        _checks.reset(tok)
    tok = _checks.set({"host": game, "answers": [(atk_sig, "use")], "index": 0})
    try:
        penalized_res = resolve_unit_attack(live_foe, live_fighter, Dice(_ScriptedRng([14, 3, 3])), game.units.values())
    finally:
        _checks.reset(tok)
    assert penalized_res.outcome == "miss" and penalized_res.damage == 0
    assert live_cleric.feature_uses["boon_of_fate"] == 0


# ===========================================================================
# 5. Boon of Irresistible Offense (SRD 5.2 p. 88)
# ===========================================================================

def test_irresistible_offense_overcome_defenses_and_overwhelming_strike():
    """Overcome Defenses ignores B/P/S Resistance (not Immunity); Overwhelming Strike adds flat score on nat 20 across normal/deferred/spell attacks."""
    game = _fresh_game()
    fighter = _make_hero(game, "fighter-1", kit="fighter", subclass="champion", level=19, boons=("boon_of_irresistible_offense",), pos=(5, 5), strength=22, dexterity=14)
    fighter.level_choices["boon_irresistible_ability"] = "strength"
    foe = _make_enemy(game, pos=(6, 5), hp=300, ac=10, resists=["bludgeoning", "piercing", "slashing", "fire"])

    # Overcome Defenses: B/P/S ignores Resistance; Fire does NOT; Immunity still returns 0; Vulnerability doubles!
    assert game._l6_12_damage_after_traits(foe, 20, "slashing", source=fighter) == 20
    assert game._l6_12_damage_after_traits(foe, 20, "bludgeoning", source=fighter) == 20
    assert game._l6_12_damage_after_traits(foe, 20, "piercing", source=fighter) == 20
    assert game._l6_12_damage_after_traits(foe, 20, "fire", source=fighter) == 10
    assert damage_after_traits(foe, 20, "slashing", source=fighter) == 20

    # Immunity still blocks damage!
    foe_imm = foe.model_copy(deep=True)
    foe_imm.damage_immunities = ["slashing"]
    assert game._l6_12_damage_after_traits(foe_imm, 20, "slashing", source=fighter) == 0

    # Vulnerability still doubles!
    foe_vuln = foe.model_copy(deep=True)
    foe_vuln.damage_vulnerabilities = ["slashing"]
    assert game._l6_12_damage_after_traits(foe_vuln, 20, "slashing", source=fighter) == 40

    # Preview accurately reflects bypassed Resistance (trait='none', full bounds)
    fighter.damage_type = "slashing"
    prev = weapon_target_preview(game, fighter, foe)
    assert prev.damage_trait == "none"

    # Overwhelming Strike: nat 20 adds +22 (STR score, NOT doubled!), Champion 19 crit adds +0!
    fighter.damage_dice = 1
    fighter.damage_die = 8
    fighter.damage_modifier = 6
    # Champion 19 crit (NOT nat 20!): 2d8 (rolled 4+4=8) + 6 = 14, NO +22 bonus!
    res19 = resolve_unit_attack(fighter, foe, Dice(_ScriptedRng([19, 4, 4])), game.units.values())
    assert res19.critical is True and res19.d20 == 19
    assert res19.damage == 14

    # Natural 20: 2d8 (rolled 4+4=8) + 6 + 22 (STR score!) = 36!
    res20 = resolve_unit_attack(fighter, foe, Dice(_ScriptedRng([20, 4, 4])), game.units.values())
    assert res20.critical is True and res20.d20 == 20
    assert res20.damage == 36

    # Deferred weapon attack (Rogue/Thief on board -> defer_damage=True) ALSO adds +21 on nat 20!
    rogue = _make_hero(game, "rogue-1", kit="rogue", subclass="thief", level=19, boons=("boon_of_irresistible_offense",), pos=(6, 6), dexterity=21)
    rogue.level_choices["boon_irresistible_ability"] = "dexterity"
    rogue.attack_name, rogue.attack_kind = "Shortsword", "melee"
    rogue.damage_dice, rogue.damage_die, rogue.damage_modifier, rogue.damage_type = 1, 6, 5, "piercing"
    game.apply(SelectAction(type="select", unit_id=rogue.id))
    # Prevent sneak attack so exact math is crystal clear (no advantage, no flank, foe facing rogue)
    foe.facing = "S"
    game._sneak_used_this_turn.add(rogue.id)
    hp_pre = game.units[foe.id].hp
    game.rng = _ScriptedRng([20, 3, 3])  # nat 20, crit 2d6 = 6 + mod 5 + Overwhelming Strike 21 (DEX) = 32!
    game.apply(AttackAction(type="attack", unit_id=rogue.id, target_id=foe.id))
    _settle_if_pending(game)
    assert hp_pre - game.units[foe.id].hp == 32, f"Expected 32 (6+5+21), dealt {hp_pre - game.units[foe.id].hp}"

    # Spell attack (Fire Bolt) ALSO adds Overwhelming Strike on nat 20!
    wiz = _make_hero(game, "mage-1", kit="wizard", subclass="evoker", level=19, boons=("boon_of_irresistible_offense",), pos=(4, 5), dexterity=21, intelligence=20)
    wiz.level_choices["boon_irresistible_ability"] = "dexterity"
    if "fire_bolt" not in wiz.granted_abilities:
        wiz.granted_abilities.append("fire_bolt")
    game.units[foe.id].damage_resistances = []  # clear fire resist for exact math
    hp_pre = game.units[foe.id].hp
    game.apply(SelectAction(type="select", unit_id=wiz.id))
    # L19 Fire Bolt = 4d10; nat 20 crit = 8d10 (rolled 1 each = 8) + Overwhelming Strike 21 = 29!
    game.rng = _ScriptedRng([20, 1, 1, 1, 1, 1, 1, 1, 1])
    game.apply(CastAction(type="cast", unit_id=wiz.id, ability_id="fire_bolt", target_id=foe.id))
    _settle_if_pending(game)
    assert hp_pre - game.units[foe.id].hp == 29


# ===========================================================================
# 6. Boon of Spell Recall — Free Casting (SRD 5.2 p. 88)
# ===========================================================================

def test_spell_recall_l1_to_l4_slot_turn_freedom_and_exclusions():
    """Spell Recall rolls 1d4 on L1–4 spell casts, preserves slot + skips SpellSlotTurn on match, ignores L5–9 & conversions."""
    game = _fresh_game()
    wiz = _make_hero(game, "mage-1", kit="wizard", subclass="evoker", level=19, boons=("boon_of_spell_recall",), pos=(5, 5), intelligence=20)
    for aid in ("magic_missile", "misty_step", "fireball", "blight", "cone_of_cold"):
        if aid not in wiz.granted_abilities:
            wiz.granted_abilities.append(aid)
    foe = _make_enemy(game, pos=(8, 5), hp=300, ac=10)
    game.apply(SelectAction(type="select", unit_id=wiz.id))

    # Cast L2 Misty Step (Bonus Action) and roll 2 on 1d4 -> slot NOT expended AND SpellSlotTurn NOT recorded!
    slots2_before = wiz.spell_slots_2
    game.rng = _ScriptedRng([2])
    game.apply(CastAction(type="cast", unit_id=wiz.id, ability_id="misty_step", target=Vec2(x=5, y=6)))
    _settle_if_pending(game)
    assert wiz.spell_slots_2 == slots2_before, "Recalled L2 slot must not be expended!"
    assert wiz.id not in game._spell_slot_turn.paid_casts, "Recalled slot must NOT block one-slot-per-turn!"

    # Therefore Wizard CAN cast a second slotted spell (L1 Magic Missile) on the SAME turn!
    slots1_before = wiz.spell_slots_1
    game.rng = _ScriptedRng([4, 2, 2, 2])  # 1d4=4 != 1 -> expends slot normally
    game.apply(CastAction(type="cast", unit_id=wiz.id, ability_id="magic_missile", target_ids=[foe.id, foe.id, foe.id]))
    _settle_if_pending(game)
    assert wiz.spell_slots_1 == slots1_before - 1
    assert wiz.id in game._spell_slot_turn.paid_casts

    # L5+ slot NEVER triggers Spell Recall (even if next RNG roll is 5 or 1)!
    wiz.action_available = True
    game._spell_slot_turn.reset()
    slots5_before = wiz.spell_slots_5
    game.rng = _ScriptedRng([1, 1, 1, 1, 1, 1, 1, 1, 1, 1])
    game._spend_spell_slot(wiz, 5)
    assert wiz.spell_slots_5 == slots5_before - 1

    # Non-spell slot conversion (Sorcerer Font of Magic convert L1 slot -> SP) NEVER triggers Spell Recall!
    sorc = _make_hero(game, "cleric-1", kit="sorcerer", subclass="draconic_sorcery", level=19, boons=("boon_of_spell_recall",), pos=(4, 5), charisma=20)
    sorc.feature_uses["sorcery_points"] = 5
    s1_before = sorc.spell_slots_1
    game.rng = _ScriptedRng([1])
    game.apply(SelectAction(type="select", unit_id=sorc.id))
    game.apply(CastAction(type="cast", unit_id=sorc.id, ability_id="font_convert_slot"))
    _settle_if_pending(game)
    assert sorc.spell_slots_1 == s1_before - 1

    # Exploration spell healing (district_healing) honors Boon of Spell Recall on L1-4!
    from adventure.district_healing import heal as district_heal
    from adventure.district_state import Party, State
    healer = _make_hero(game, "cleric-1", kit="cleric", subclass="life_domain", level=19, boons=("boon_of_spell_recall",), wisdom=20)
    healer.hp = healer.hp_max - 30
    if "cure_wounds" not in healer.granted_abilities:
        healer.granted_abilities.append("cure_wounds")
    healer_rec = finalize_character(CharacterDraft(name="Healer", class_id="cleric", species_id="human", background_id="acolyte"))
    state = State(
        instance_id="test",
        package_id="pkg",
        location="loc",
        quests={},
        flags={},
        encounters={},
        actor_outcomes={},
        party=Party(records={healer.id: healer_rec}, units={healer.id: healer}),
    )
    c1_before = healer.spell_slots_1
    district_heal(state, "bright", healer.id, "cure_wounds", healer.id, _ScriptedRng([1, 5, 5]), slot_level=1)
    assert healer.spell_slots_1 == c1_before, "Exploration L1 Cure Wounds must honor Boon of Spell Recall!"

    # Hunter's Mark and Divine Smite non-free L1 casts honor Boon of Spell Recall & skip SpellSlotTurn!
    ranger = _make_hero(game, "fighter-1", kit="ranger", subclass="hunter", level=19, boons=("boon_of_spell_recall",), pos=(5, 5), wisdom=20)
    ranger.feature_uses["hunters_mark_free"] = 0
    if "hunters_mark" not in ranger.granted_abilities:
        ranger.granted_abilities.append("hunters_mark")
    r1_before = ranger.spell_slots_1
    game._spell_slot_turn.reset()
    game.rng = _ScriptedRng([1])
    game.apply(SelectAction(type="select", unit_id=ranger.id))
    game.apply(CastAction(type="cast", unit_id=ranger.id, ability_id="hunters_mark", target_id=foe.id))
    _settle_if_pending(game)
    assert ranger.spell_slots_1 == r1_before
    assert ranger.id not in game._spell_slot_turn.paid_casts


# ===========================================================================
# 7. Boon of the Night Spirit — Dim/Dark, Merge with Shadows, Shadowy Form (p. 88)
# ===========================================================================

def test_night_spirit_real_lighting_no_timer_action_breaks_and_no_double_halving():
    """Night Spirit checks real Dim/Dark (even with Darkvision/Truesight), has no 10-round timer, ends on action/BA/Reaction, never double-halves."""
    game = _fresh_game()
    # Give Elf Darkvision (60 ft) + Truesight (60 ft) + Night Spirit!
    elf = _make_hero(game, "rogue-1", kit="rogue", subclass="thief", level=19, boons=("boon_of_the_night_spirit", "boon_of_truesight"), pos=(5, 5), dexterity=21)
    elf.darkvision_feet = 60
    foe = _make_enemy(game, pos=(6, 5), hp=200, ac=10)

    # 1. Bright daylight -> NOT in Dim/Dark; daylight Web does NOT qualify!
    game.arena_dark = False
    game.arena_dim = False
    foe.area_effects.append(AreaEffect(id="w1", ability_id="web", source_id=foe.id, origin=Vec2(x=5, y=5), tiles=[Vec2(x=5, y=5)], slot_level=2))
    game._refresh_area_projection()
    assert tile_lighting(game, (5, 5)) == "bright"
    assert not unit_in_dim_or_dark(elf, session=game)
    en, reason, _ = game._ability_enablement(elf, get_ability("merge_with_shadows"), game.units.values())
    assert not en and "Dim Light or Darkness" in (reason or "")
    assert not any(e.id == "shadowy_form" for e in collect_unit_effects(elf, game.units.values(), session=game))
    foe.area_effects.clear()

    # 2. Dim arena (`arena_dim = True`) -> IN Dim Light EVEN WITH Darkvision + Truesight!
    game.arena_dim = True
    game._refresh_area_projection()
    assert tile_lighting(game, (5, 5)) == "dim"
    assert unit_in_dim_or_dark(elf, session=game)
    assert any(e.id == "shadowy_form" for e in collect_unit_effects(elf, game.units.values(), session=game))

    # 3. Shadowy Form resists all except Psychic & Radiant, NEVER double-halves with Warding Bond!
    assert game._l6_12_damage_after_traits(elf, 20, "fire") == 10
    assert game._l6_12_damage_after_traits(elf, 20, "force") == 10
    assert game._l6_12_damage_after_traits(elf, 20, "psychic") == 20
    assert game._l6_12_damage_after_traits(elf, 20, "radiant") == 20
    elf.conditions.append("warding_bond")
    assert game._l6_12_damage_after_traits(elf, 20, "fire") == 10, "Shadowy Form + Warding Bond must NOT double-halve to 5!"
    elf.conditions.remove("warding_bond")

    # Irresistible Offense bypasses Shadowy Form for B/P/S damage!
    io_attacker = _make_hero(game, "fighter-1", kit="fighter", subclass="champion", level=19, boons=("boon_of_irresistible_offense",), pos=(4, 5))
    assert game._l6_12_damage_after_traits(elf, 20, "slashing", source=io_attacker) == 20

    # 4. Merge with Shadows: Bonus Action -> Invisible with NO 10-round timer; hybrid no-op when already merged!
    game.apply(SelectAction(type="select", unit_id=elf.id))
    game.apply(CastAction(type="cast", unit_id=elf.id, ability_id="merge_with_shadows"))
    _settle_if_pending(game)
    assert has_merge_with_shadows(elf) and "invisible" in elf.conditions
    mws_fx = next(e for e in collect_unit_effects(elf, game.units.values(), session=game) if e.id == "merge_with_shadows")
    assert mws_fx.remaining_rounds is None
    assert mws_fx.detail == "Invisible until you take an action, Bonus Action, or Reaction."
    elf.bonus_available = True
    en2, reason2, _ = game._ability_enablement(elf, get_ability("merge_with_shadows"), game.units.values())
    assert not en2 and "already merged" in (reason2 or "").lower()

    # Persists past 15 rounds AND persists upon stepping into Bright Light!
    game.arena_dim = False
    for _ in range(15):
        game._tick_timed_conditions("player", unit_id=elf.id)
        game._status_tick("player", end=False, unit_id=elf.id)
        game._status_tick("player", end=True, unit_id=elf.id)
    assert has_merge_with_shadows(elf) and "invisible" in elf.conditions

    # Ends immediately after taking an Action (Dash)!
    game._spend_dash(elf)
    assert not has_merge_with_shadows(elf) and "invisible" not in elf.conditions

    # Ends immediately after taking a Reaction (Opportunity Attack), WITHOUT stripping independent Invisibility!
    game.arena_dark = True
    elf.bonus_available = True
    game.apply(CastAction(type="cast", unit_id=elf.id, ability_id="merge_with_shadows"))
    _settle_if_pending(game)
    elf.status_sources.append({"spell": "invisibility", "source": "mage-1", "side": "player", "conditions": ["invisible"], "rounds": 10})
    sync_status(elf)
    from game_reactions import spend_opportunity_reaction
    spend_opportunity_reaction(elf)
    assert not has_merge_with_shadows(elf)
    assert "invisible" in elf.conditions, "Ending Merge with Shadows must preserve independent Invisibility spell!"

    # Ends immediately when a Bard spends a Reaction on Countercharm!
    bard = _make_hero(game, "cleric-1", kit="bard", subclass="college_of_lore", level=19, boons=("boon_of_the_night_spirit",), pos=(6, 6))
    bard.reaction_available = True
    game.apply(SelectAction(type="select", unit_id=bard.id))
    game.apply(CastAction(type="cast", unit_id=bard.id, ability_id="merge_with_shadows"))
    _settle_if_pending(game)
    assert has_merge_with_shadows(bard)
    from srd.saves import SaveResult
    failed_fear = SaveResult(d20=3, d20_other=None, modifier=0, extra=0, total=3, dc=15, success=False, ability="WIS", advantage=False, disadvantage=False)
    game._l6_12_try_countercharm(elf, failed_fear, condition="frightened", dice=Dice(_ScriptedRng([14, 18])), bard=bard)
    assert not has_merge_with_shadows(bard) and "invisible" not in bard.conditions


# ===========================================================================
# 8. Boon of Truesight — 60-ft Range, Illusions, Ethereal, Fog Cloud (pp. 88, 192)
# ===========================================================================

def test_truesight_60ft_darkness_invis_illusions_ethereal_and_fog_cloud_block():
    """Truesight 60 ft pierces Darkness/Invis/Mirror Image/Hypnotic Pattern/Ethereal within 60 ft, never >60 ft, never Fog Cloud."""
    game = _fresh_game()
    pal = _make_hero(game, "fighter-1", kit="paladin", subclass="devotion", level=19, boons=("boon_of_truesight",), pos=(2, 5))
    foe = _make_enemy(game, pos=(14, 5), hp=200, ac=10)  # 12 squares = exact 60 ft!

    # 1. Pierces normal Darkness (arena_dark), magical Darkness spell, and Invisibility within 60 ft!
    game.arena_dark = True
    foe.status_sources.append({"spell": "invisibility", "source": foe.id, "side": "ai", "conditions": ["invisible"], "rounds": 10})
    foe.area_effects.append(AreaEffect(id="dk1", ability_id="darkness", source_id=foe.id, origin=Vec2(x=14, y=5), tiles=[Vec2(x=14, y=5)], slot_level=2))
    sync_status(foe)
    game._refresh_area_projection()
    assert observer_can_see(pal, foe, game.units.values()) is True

    # 2. Beyond 60 ft (13 squares = 65 ft): does NOT pierce Darkness / Invisibility!
    foe.position = Vec3(x=15, y=5, z=0)
    foe.area_effects[0].origin = Vec2(x=15, y=5)
    foe.area_effects[0].tiles = [Vec2(x=15, y=5)]
    game._refresh_area_projection()
    assert observer_can_see(pal, foe, game.units.values()) is False

    # 3. Physical Fog Cloud within 60 ft STILL BLOCKS Truesight!
    game.arena_dark = False
    foe.status_sources.clear()
    sync_status(foe)
    foe.position = Vec3(x=6, y=5, z=0)  # 20 ft away
    foe.area_effects = [
        AreaEffect(id="fg1", ability_id="fog_cloud", source_id=foe.id, origin=Vec2(x=4, y=5), tiles=[Vec2(x=4, y=5)], slot_level=1)
    ]
    game._refresh_area_projection()
    assert observer_can_see(pal, foe, game.units.values()) is False, "Truesight must NEVER pierce physical Fog Cloud!"

    # 4. Mirror Image bypassed within 60 ft (even on d6=6), NOT bypassed >60 ft!
    foe.area_effects.clear()
    foe.status_sources.append({"spell": "mirror_image", "source": foe.id, "side": "ai", "conditions": ["mirror_image"], "rounds": 10, "duplicates": 3})
    sync_status(foe)
    game._refresh_area_projection()
    res_near = resolve_unit_attack(pal, foe, Dice(_ScriptedRng([15, 4, 6, 6, 6])), game.units.values(), attack_kind="ranged_weapon", attack_bonus=10)
    assert res_near.outcome == "hit" and not res_near.intercepted

    # 5. Visual illusion save auto-success: Hypnotic Pattern auto-fails to affect Truesight hero!
    wiz = _make_hero(game, "mage-1", kit="wizard", subclass="evoker", level=19, pos=(2, 6), intelligence=24)
    if "hypnotic_pattern" not in wiz.granted_abilities:
        wiz.granted_abilities.append("hypnotic_pattern")
    game.rng = _ScriptedRng([1])  # would fail WIS save without Truesight
    game.apply(SelectAction(type="select", unit_id=wiz.id))
    game._resolve_hypnotic_pattern(wiz, get_ability("hypnotic_pattern"), Vec2(x=2, y=5))
    assert "hypnotic_pattern" not in pal.conditions
    assert "charmed" not in pal.conditions

    # 6. Etherealness creature within 60 ft is visible to Truesight, invisible to non-Truesight!
    foe.status_sources.clear()
    foe.conditions = ["etherealness", "invisible"]
    game._refresh_area_projection()
    assert observer_can_see(pal, foe, game.units.values()) is True
    assert observer_can_see(wiz, foe, game.units.values()) is False

    # 7. Ending True Seeing (truesight_120) preserves Boon of Truesight (truesight_60)!
    pal.status_sources.append({"spell": "true_seeing", "source": wiz.id, "side": "player", "conditions": ["true_seeing"], "rounds": 10})
    sync_status(pal)
    assert "truesight_120" in pal.senses and "truesight_60" in pal.senses
    remove_status(pal, spell="true_seeing")
    assert "truesight_120" not in pal.senses
    assert "truesight_60" in pal.senses


# ===========================================================================
# 9. Live Demo Showcase (?check=epic_boons) Contract
# ===========================================================================

def test_epic_boons_live_demo_loads_all_seven_boons_cleanly():
    """?check=epic_boons mounts a dim-lit L19 showcase covering all 7 Epic Boons."""
    game = GameSession(rng=random.Random(11))
    assert game.place_ability_demo("epic_boons") is True
    assert game.arena_dim is True
    party = [u for u in game.units.values() if u.controller == "player"]
    held = {b for u in party for b in EPIC_BOON_IDS if has_feat(u, b)}
    assert held == EPIC_BOON_IDS

    rogue = game.units["rogue-1"]
    assert any(e.id == "shadowy_form" for e in collect_unit_effects(rogue, game.units.values(), session=game))
    en, reason, _ = game._ability_enablement(rogue, get_ability("merge_with_shadows"), game.units.values())
    assert en is True and reason is None

    fighter = game.units["fighter-1"]
    assert fighter.attack_bonus == 12 and fighter.damage_modifier == 6
    assert rogue.attack_bonus == 11 and rogue.damage_modifier == 5
    sentinel = next(u for u in game.units.values() if u.name == "Ironclad Sentinel")
    prev = weapon_target_preview(game, fighter, sentinel)
    assert prev.damage_trait == "none"

    cleric = game.units["cleric-1"]
    veiled = next(u for u in game.units.values() if u.name == "Veiled Illusionist")
    assert observer_can_see(cleric, veiled, game.units.values()) is True


def test_eldritch_blast_triggers_combat_prowess_fate_overwhelming_strike_and_blink_steps():
    """Warlock Eldritch Blast beams honor Peerless Aim, Boon of Fate, Overwhelming Strike, and Blink Steps."""
    game = _fresh_game()
    lock = _make_hero(
        game, "mage-1", kit="warlock", subclass="fiend_patron", level=19,
        boons=("boon_of_combat_prowess", "boon_of_dimensional_travel", "boon_of_irresistible_offense"),
        pos=(5, 5), charisma=20, dexterity=24,
    )
    lock.level_choices["boon_irresistible_ability"] = "dexterity"
    lock.granted_abilities = list(dict.fromkeys([*lock.granted_abilities, "eldritch_blast", "blink_steps"]))
    cleric = _make_hero(game, "cleric-1", kit="cleric", subclass="life_domain", level=19, boons=("boon_of_fate",), pos=(5, 6), wisdom=20)
    foe = _make_enemy(game, pos=(9, 5), hp=300, ac=20)
    game.apply(SelectAction(type="select", unit_id=lock.id))

    # L19 Warlock fires 4 beams (spell attack +11 vs AC 20):
    # Beam 1: d20=6 -> total 17 vs 20 (miss by 3) -> Boon of Fate prompts -> Skip -> Boon of Combat Prowess prompts -> Use! (1d10=5 force)
    # Beam 2: d20=20 -> crit! 2d10 = 4+6 = 10 + 24 (Overwhelming Strike DEX 24) = 34 force!
    # Beam 3: d20=10 -> total 21 hit, 1d10=7 force
    # Beam 4: d20=2 -> total 13 miss (Boon of Fate prompts +2d4? 13+8=21 >= 20 -> Use! 2d4=4+4=8 -> 21 hit! 1d10=8 force)
    # Total damage = 5 + 34 + 7 + 8 = 54 force, followed immediately by Blink Steps auto-prompt!
    game.rng = _ScriptedRng([6, 5, 20, 4, 6, 10, 7, 2, 4, 4, 8])
    st = game.apply(CastAction(type="cast", unit_id=lock.id, ability_id="eldritch_blast", target_id=foe.id))
    assert st.pending_decision is not None and st.pending_decision.label == "Boon of Fate"
    st = game.apply(DecideAction(type="decide", decision_id=st.pending_decision.id, option_id="skip"))
    assert st.pending_decision is not None and st.pending_decision.label == "Boon of Combat Prowess"
    st = game.apply(DecideAction(type="decide", decision_id=st.pending_decision.id, option_id="use"))
    assert st.pending_decision is not None and st.pending_decision.label == "Boon of Fate"
    st = game.apply(DecideAction(type="decide", decision_id=st.pending_decision.id, option_id="use"))
    _settle_if_pending(game)

    foe = game.units[foe.id]
    assert foe.hp == 300 - 54
    # Fiend Patron's Hurl Through Hell triggers on hit first; after skipping it, Blink Steps auto-prompts!
    assert game.pending_decision is not None
    if game.pending_decision.label == "Hurl Through Hell":
        game.apply(DecideAction(type="decide", decision_id=game.pending_decision.id, option_id="skip"))
        _settle_if_pending(game)
    assert game.pending_decision is not None
    assert game.pending_decision.label == "Blink Steps"
    assert game.units[cleric.id].feature_uses["boon_of_fate"] == 0
