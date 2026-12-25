"""Live GameSession combat rehearsal for Blackmarsh — Atacyl's Legacy (Slice 1).

Exercises exact SRD 5.2 Legacy creatures (Wraith, Darkheart Wraith, Coven Warlock, Mage)
inside a real ``GameSession`` instance alongside live engine spells already shipped in
``game_c5_l3.py`` and ``game_c5_l4_l6.py`` (``Daylight``, ``Aura of Life``, ``Death Ward``,
``Greater Restoration``, ``Sunbeam``, and ``Spell Scrolls``), with zero edits to shared
engine files.

Also explicitly verifies the three live shared-engine integration seams documented in
``docs/adventures/blackmarsh/legacy/INTEGRATION_HANDOFF.md`` §3A.
"""
from __future__ import annotations

from dataclasses import replace

from game import GameSession
from models import Unit, Vec2, Vec3
from srd.abilities import ABILITIES, AbilityDef
from srd.c5_l3_spells import C5_L3_SPELLS
from srd.c5_l4_l6_spells import install_c5_l4_l6_abilities, set_spell_slots
from srd.c5_scrolls import make_scroll_stack, scroll_stats
from srd.creatures_legacy import (
    COVEN_WARLOCK,
    DARKHEART_WRAITH,
    MAGE,
    WRAITH,
    LifeDrainOutcome,
    SunlightZone,
    apply_legacy_block,
    check_commanders_order,
    check_create_specter,
    extract_sunlight_zones_from_units,
    incorporeal_object_damage,
    resolve_life_drain,
    resolve_parry,
    sunlight_sensitivity_disadvantage,
)
from srd.dice import Dice, ScriptedRng
from adventure.legacy_balance import scroll_legal_for_class


L4_L6_ABILITIES: dict[str, AbilityDef] = {}
install_c5_l4_l6_abilities(L4_L6_ABILITIES)


class LegacyRehearsalSession(GameSession):
    """Standalone rehearsal subclass over real GameSession (zero edits to game.py)."""

    def cast_l4_l6(
        self,
        caster: Unit,
        ability_id: str,
        *,
        targets: list[Unit] | None = None,
        aim: Vec2 | None = None,
        slot_level: int | None = None,
    ):
        ab = L4_L6_ABILITIES[ability_id]
        if slot_level is not None:
            ab = replace(ab, paid_slot_level=slot_level)
        return self._resolve_c5_l4_l6_ability(caster, ab, list(targets or ()), aim=aim)

    def cast_l3(
        self,
        caster: Unit,
        ability_id: str,
        *,
        targets: list[Unit] | None = None,
        aim: Vec2 | None = None,
    ):
        ab = ABILITIES[ability_id]
        return self._resolve_c5_l3_ability(caster, ab, list(targets or ()), aim=aim)

    def active_sunlight_zones(self) -> tuple[SunlightZone, ...]:
        """Project live GameSession Daylight AreaEffects & Sunbeam motes into SunlightZones."""
        return extract_sunlight_zones_from_units(self.units.values())

    def apply_rehearsal_life_drain(self, target: Unit, *, raw_necrotic: int) -> LifeDrainOutcome:
        """Apply exact SRD 5.2 Life Drain honoring live GameSession Aura of Life & Death Ward."""
        out = resolve_life_drain(
            hp=target.hp,
            hp_max=target.hp_max,
            hp_max_reduction=target.hp_max_reduction,
            raw_necrotic=raw_necrotic,
            necrotic_resistant=("necrotic" in target.damage_resistances),
            necrotic_immune=("necrotic" in target.damage_immunities),
            aura_of_life_active=self._aura_of_life_protects(target),
            death_ward_active=("death_ward" in target.conditions),
            temp_hp=target.temp_hp,
        )
        target.hp = out.hp_after
        target.hp_max = out.hp_max_after
        target.hp_max_reduction = out.hp_max_reduction_total
        if out.dead_from_hp_max_zero:
            target.dead = True
        if out.death_ward_triggered:
            target.conditions = [c for c in target.conditions if c != "death_ward"]
        return out


def _hero(
    uid: str,
    name: str,
    kit: str,
    subclass: str,
    x: int,
    y: int,
    *,
    level: int = 7,
    hp: int = 56,
    hp_max: int = 56,
    s3: int = 3,
    s4: int = 2,
    s5: int = 1,
    s6: int = 1,
) -> Unit:
    spell_ab = (
        "intelligence" if kit == "wizard"
        else "wisdom" if kit in {"cleric", "druid", "ranger"}
        else "charisma" if kit in {"bard", "sorcerer", "paladin"}
        else ""
    )
    u = Unit(
        id=uid,
        name=name,
        kind="mage" if kit in {"wizard", "sorcerer"} else "cleric",
        controller="player",
        position=Vec3(x=x, y=y, z=0),
        class_kit=kit,
        subclass=subclass,
        class_level=level,
        proficiency_bonus=3 if level < 9 else 4,
        hp=hp,
        hp_max=hp_max,
        armor_class=16,
        strength=14,
        dexterity=14,
        constitution=14,
        intelligence=18,
        wisdom=18,
        charisma=16,
        movement_max=6.0,
        movement_remaining=6.0,
        spellcasting_ability=spell_ab,
        spell_slots_3=s3,
        spell_slots_3_max=s3,
    )
    set_spell_slots(u, 4, s4)
    set_spell_slots(u, 5, s5)
    set_spell_slots(u, 6, s6)
    return u


def _legacy_foe(uid: str, name: str, block, x: int, y: int) -> Unit:
    u = Unit(
        id=uid,
        name=name,
        kind="skeleton",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        hp=1,
        hp_max=1,
    )
    return apply_legacy_block(u, block)


def _session(units: list[Unit], rolls: list[int] | None = None) -> LegacyRehearsalSession:
    g = LegacyRehearsalSession(rng=ScriptedRng(rolls or [10] * 400))
    g.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller != "scenery"]
    g.initiative_order = order
    g.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    g.initiative_rolls = {uid: [15] for uid in order}
    g.initiative_index = 0
    g.active_unit_id = order[0]
    g.selected_unit_id = order[0]
    g.show_deployment_zone = False
    g.deployment_pending = False
    return g


def test_rehearsal_legacy_blocks_instantiate_cleanly_in_live_game_session():
    """All 4 new Legacy blocks mount cleanly onto live GameSession Units."""
    cleric = _hero("dawn", "Dawn", "cleric", "life_domain", 2, 5, level=7)
    wraith = _legacy_foe("w1", "Wraith", WRAITH, 5, 5)
    darkheart = _legacy_foe("dh", "Sir Autse Darkheart", DARKHEART_WRAITH, 6, 5)
    maren = _legacy_foe("mv", "Elder Maren Vael", COVEN_WARLOCK, 8, 5)
    arch = _legacy_foe("mg", "Coven Archmage", MAGE, 9, 5)

    g = _session([cleric, wraith, darkheart, maren, arch])
    state = g.to_state()
    ids = {u.id for u in state.units}
    assert ids == {"dawn", "w1", "dh", "mv", "mg"}
    assert g.units["w1"].hp_max == 67 and g.units["w1"].armor_class == 13
    assert g.units["dh"].hp_max == 127 and g.units["dh"].armor_class == 16
    assert g.units["mv"].hp_max == 65 and g.units["mv"].creature_type == "humanoid"
    assert g.units["mg"].hp_max == 81 and g.units["mg"].armor_class == 15


def test_rehearsal_live_aura_of_life_and_greater_restoration_against_wraith_drain():
    """Live GameSession Aura of Life blocks drain; Greater Restoration restores unshielded drain."""
    cleric = _hero("dawn", "Dawn", "cleric", "life_domain", 4, 5, level=9, hp=66, hp_max=66)
    fighter = _hero("ada", "Ada", "fighter", "champion", 5, 5, level=7, hp=60, hp_max=60)
    wraith = _legacy_foe("w1", "Wraith", WRAITH, 6, 5)
    g = _session([cleric, fighter, wraith])

    # 1. Cast LIVE Aura of Life in GameSession -> verify real _aura_of_life_protects(fighter)
    g.cast_l4_l6(cleric, "aura_of_life")
    assert g._aura_of_life_protects(fighter) is True

    shielded = g.apply_rehearsal_life_drain(fighter, raw_necrotic=24)
    assert shielded.damage_taken == 12  # Necrotic resistance halved 24 -> 12
    assert shielded.hp_max_reduction_delta == 0
    assert shielded.aura_of_life_blocked_drain is True
    assert fighter.hp == 48 and fighter.hp_max == 60 and fighter.hp_max_reduction == 0

    # End Aura of Life concentration -> unshielded hero suffers real Wraith Life Drain
    g._end_concentration(cleric.id)
    assert g._aura_of_life_protects(fighter) is False
    unshielded = g.apply_rehearsal_life_drain(fighter, raw_necrotic=22)
    assert unshielded.hp_max_reduction_delta == 22
    assert fighter.hp_max == 38 and fighter.hp_max_reduction == 22

    # 2. Cast LIVE Greater Restoration in GameSession -> clears Wraith max-HP reduction!
    cleric.action_available = True
    cleric.leveled_spell_this_turn = False
    g.cast_l4_l6(cleric, "greater_restoration", targets=[fighter])
    assert fighter.hp_max == 60
    assert fighter.hp_max_reduction == 0


def test_rehearsal_live_death_ward_vs_zero_hp_and_hp_max_zero():
    """Live GameSession Death Ward saves dropping to 0 HP while hp_max > 0, never bypasses hp_max == 0."""
    cleric = _hero("dawn", "Dawn", "cleric", "life_domain", 4, 5, level=7)
    sorc = _hero("ember", "Ember", "sorcerer", "draconic_sorcery", 5, 5, level=6, hp=18, hp_max=36)
    g = _session([cleric, sorc])

    # Cast LIVE Death Ward in GameSession
    g.cast_l4_l6(cleric, "death_ward", targets=[sorc])
    assert "death_ward" in sorc.conditions

    # Case A: 22 Necrotic drops HP below 0 while hp_max drops 36 -> 14 (> 0) -> Death Ward saves at 1 HP!
    res_save = g.apply_rehearsal_life_drain(sorc, raw_necrotic=22)
    assert res_save.death_ward_triggered is True
    assert res_save.dead_from_hp_max_zero is False
    assert sorc.hp == 1 and sorc.hp_max == 14 and not sorc.dead
    assert "death_ward" not in sorc.conditions

    # Case B: Re-cast Death Ward, then take 20 Necrotic while hp_max is 14 -> hp_max hits 0 -> instant death!
    cleric.action_available = True
    cleric.leveled_spell_this_turn = False
    g.cast_l4_l6(cleric, "death_ward", targets=[sorc])
    assert "death_ward" in sorc.conditions
    res_kill = g.apply_rehearsal_life_drain(sorc, raw_necrotic=20)
    assert res_kill.dead_from_hp_max_zero is True
    assert res_kill.death_ward_triggered is False
    assert sorc.hp_max == 0 and sorc.dead is True


def test_rehearsal_live_daylight_and_sunbeam_trigger_sunlight_sensitivity():
    """Live Daylight (L3) and Sunbeam (L6) casts create real sunlight zones punishing Wraith & Darkheart."""
    cleric = _hero("dawn", "Dawn", "cleric", "life_domain", 2, 5, level=11)
    wizard = _hero("sable", "Sable", "wizard", "evoker", 2, 6, level=11)
    wraith = _legacy_foe("w1", "Wraith", WRAITH, 6, 5)
    darkheart = _legacy_foe("dh", "Sir Autse Darkheart", DARKHEART_WRAITH, 7, 6)
    maren = _legacy_foe("mv", "Elder Maren Vael", COVEN_WARLOCK, 6, 6)

    # Rolls for Sunbeam damage (6d8 = all 4s = 24) + CON saves (2 = fail on Darkheart, 19 = pass on Maren)
    g = _session([cleric, wizard, wraith, darkheart, maren], rolls=[4] * 6 + [2, 19, 10, 10])

    # Before sunlight in dark room: no Sunlight Sensitivity disadvantage
    assert not sunlight_sensitivity_disadvantage(
        WRAITH, (int(wraith.position.x), int(wraith.position.y)), g.active_sunlight_zones()
    )

    # Cast LIVE Daylight (L3, 60-ft sphere, NO Concentration, SRD 5.2 p. 122)
    assert "daylight" in C5_L3_SPELLS
    g.cast_l3(cleric, "daylight", aim=Vec2(x=6, y=5))
    zones = g.active_sunlight_zones()
    assert any(z.source_spell == "daylight" for z in zones)
    assert sunlight_sensitivity_disadvantage(
        WRAITH, (int(wraith.position.x), int(wraith.position.y)), zones
    ) is True
    assert sunlight_sensitivity_disadvantage(
        DARKHEART_WRAITH, (int(darkheart.position.x), int(darkheart.position.y)), zones
    ) is True
    assert sunlight_sensitivity_disadvantage(
        COVEN_WARLOCK, (int(maren.position.x), int(maren.position.y)), zones
    ) is False

    # Cast LIVE Sunbeam (L6, 60-ft line + 30-ft sunlight mote, SRD 5.2 pp. 166-167) by no-Cleric Wizard!
    dh_hp_before = darkheart.hp
    g.cast_l4_l6(wizard, "sunbeam", aim=Vec2(x=7, y=6))
    assert darkheart.hp < dh_hp_before  # Undead took Radiant damage from Sunbeam!
    sunbeam_zones = tuple(z for z in g.active_sunlight_zones() if z.source_spell == "sunbeam")
    assert len(sunbeam_zones) == 1
    assert sunlight_sensitivity_disadvantage(
        DARKHEART_WRAITH, (int(darkheart.position.x), int(darkheart.position.y)), sunbeam_zones
    ) is True


def test_rehearsal_darkheart_tactics_create_specter_and_scroll_legality():
    """Live rehearsal of Parry, Commander's Order, Create Specter timing/cap, Incorporeal damage, and Scrolls."""
    fighter = _hero("garret", "Garret", "fighter", "champion", 5, 5, level=6)
    wizard = _hero("sable", "Sable", "wizard", "evoker", 3, 5, level=6)
    bard = _hero("pip", "Pip", "bard", "lore", 3, 6, level=6)
    darkheart = _legacy_foe("dh", "Sir Autse Darkheart", DARKHEART_WRAITH, 6, 5)
    wight = _legacy_foe("wg", "Wight Lieutenant", WRAITH, 10, 5)  # 20 ft from Darkheart

    # 1. Parry Reaction (+3 AC turns attack roll 18 vs AC 16 into a miss!)
    parry = resolve_parry(
        DARKHEART_WRAITH,
        attack_total=18,
        base_ac=darkheart.armor_class,
        is_melee_attack=True,
        reaction_available=True,
    )
    assert parry.triggered is True and parry.effective_ac == 19 and parry.turned_into_miss is True

    # 2. Commander's Order Bonus Action rallies undead ally within 30 ft (20 ft), refuses at 35 ft (7 squares)
    ok_close = check_commanders_order(
        DARKHEART_WRAITH,
        commander_pos=(int(darkheart.position.x), int(darkheart.position.y)),
        ally_pos=(int(wight.position.x), int(wight.position.y)),
        ally_creature_type="undead",
        ally_alive=True,
        ally_reaction_available=True,
    )
    ok_far = check_commanders_order(
        DARKHEART_WRAITH,
        commander_pos=(6, 5),
        ally_pos=(13, 5),  # 35 ft away
        ally_creature_type="undead",
        ally_alive=True,
        ally_reaction_available=True,
    )
    assert ok_close.allowed is True
    assert ok_far.allowed is False and "30ft" in ok_far.reason

    # 3. Create Specter timing (<= 10 rounds = 1 minute) & max 7 cap
    fighter.dead = True
    fighter.hp = 0
    fighter.hp_max = 0
    can_raise = check_create_specter(
        WRAITH,
        wraith_pos=(6, 5),
        corpse_pos=(5, 5),
        corpse_dead=True,
        corpse_creature_type="humanoid",
        rounds_since_death=4,
        controlled_specters=2,
    )
    too_late = check_create_specter(
        WRAITH,
        wraith_pos=(6, 5),
        corpse_pos=(5, 5),
        corpse_dead=True,
        corpse_creature_type="humanoid",
        rounds_since_death=11,
        controlled_specters=2,
    )
    at_cap = check_create_specter(
        WRAITH,
        wraith_pos=(6, 5),
        corpse_pos=(5, 5),
        corpse_dead=True,
        corpse_creature_type="humanoid",
        rounds_since_death=2,
        controlled_specters=7,
    )
    assert can_raise.allowed is True and too_late.allowed is False and at_cap.allowed is False

    # 4. Incorporeal Movement damage when ending turn inside a solid conclave pillar (1d10 Force)
    dmg = incorporeal_object_damage(DARKHEART_WRAITH, ended_inside_object=True, dice=Dice(ScriptedRng([7])))
    assert dmg == 7

    # 5. Live SRD 5.2 Spell Scroll stats & class legality (pp. 241-242)
    stack_sb = make_scroll_stack("sunbeam")
    assert stack_sb.id == "spell_scroll:sunbeam"
    lvl, rarity, dc, atk = scroll_stats("sunbeam")
    assert (lvl, rarity, dc, atk) == (6, "Very Rare", 17, 9)
    assert scroll_legal_for_class(wizard.class_kit, "sunbeam") is True
    assert scroll_legal_for_class(bard.class_kit, "greater_restoration") is True
    assert scroll_legal_for_class(fighter.class_kit, "daylight") is False
    assert scroll_legal_for_class(wizard.class_kit, "aura_of_life") is False
