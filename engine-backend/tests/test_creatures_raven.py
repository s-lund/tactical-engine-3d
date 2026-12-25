"""Tests for exact SRD 5.2 Raven creatures, Hydra mechanics, Fire gear & X1 commanders."""
from __future__ import annotations

import random

import pytest

from models import Unit, Vec3
from srd.creatures_raven import (
    ASSASSIN,
    AUTARCH_ELANA,
    BERSERKER,
    GLADIATOR,
    HYDRA,
    KING_SUDUK,
    KINKARIS,
    KNIGHT,
    MAGE,
    ORC_GUARD_VETERAN,
    ORC_RAIDER,
    RAVEN_ELF_SCOUT,
    RINISAR_ANOTHIL,
    SCOUT,
    SHAMAN_GMUNG,
    TOUGH,
    TOUGH_BOSS,
    WARRIOR_VETERAN,
    HydraState,
    apply_hydra_damage_event,
    apply_orc_relentless_endurance,
    apply_raven_block,
    hydra_multiattack_count,
    reset_hydra_turn_damage_window,
    resolve_alchemists_fire_throw,
    resolve_hydra_end_of_turn,
    resolve_hydra_start_of_turn,
    resolve_oil_flask_throw,
    resolve_parry,
    resolve_raven_creature,
    spend_hydra_opportunity_reaction,
)
from srd.dice import Dice


def test_hydra_exact_srd_5_2_stat_block():
    """Verify Monsters -> Hydra (p. 297, rules/SRD_CC_v5.2.pdf)."""
    block = resolve_raven_creature("Hydra")
    assert block is HYDRA
    assert block.page == 297
    assert block.size == "huge"
    assert block.footprint_squares == 3
    assert block.creature_type == "monstrosity"
    assert block.armor_class == 15
    assert block.hp == 184
    assert block.hit_dice == "16d12 + 80"
    assert block.speed_feet == 40
    assert block.swim_feet == 40
    assert block.scores == (20, 12, 20, 2, 10, 7)
    assert block.initiative == 4
    assert block.skills == {"perception": 6}
    assert block.cr == "8"
    assert block.xp == 3900
    assert block.proficiency_bonus == 3
    assert set(block.condition_immunities) == {
        "blinded",
        "charmed",
        "deafened",
        "frightened",
        "stunned",
        "unconscious",
    }
    bite = block.attacks[0]
    assert bite.bonus == 8
    assert bite.dice == 1 and bite.die == 10 and bite.modifier == 5
    assert bite.damage_type == "piercing"
    assert bite.reach_feet == 10
    assert len(block.multiattack) == 5


def test_hydra_multiple_heads_regrowth_and_fire_suppression():
    """SRD 5.2 p. 297: 25+ damage/turn severs 1 head; regrows 2 + 20 HP unless Fire taken."""
    h = HydraState()
    hp = HYDRA.hp
    # Two non-fire hits totaling 27 on hero A's turn -> 1 head dies
    out1, hp = apply_hydra_damage_event(h, hp=hp, damage_amount=14, damage_type="slashing")
    assert not out1.head_severed
    out2, hp = apply_hydra_damage_event(h, hp=hp, damage_amount=13, damage_type="piercing")
    assert out2.head_severed
    assert h.living_heads == 4
    assert h.extra_opportunity_reactions_remaining == 3
    assert hp == 157

    # End hero A's turn; start hero B's turn and sever another head WITHOUT Fire
    reset_hydra_turn_damage_window(h)
    out3, hp = apply_hydra_damage_event(h, hp=hp, damage_amount=30, damage_type="slashing")
    assert out3.head_severed
    assert h.living_heads == 3
    assert h.heads_died_since_last_turn == 2
    assert hp == 127

    # Hydra end of turn without Fire -> regrows 4 heads (3 + 4 = 7) and regains 20 HP
    end1, hp = resolve_hydra_end_of_turn(h, hp=hp)
    assert not end1.regrowth_suppressed_by_fire
    assert end1.regrew_heads == 4
    assert end1.hp_regained == 20
    assert h.living_heads == 7
    assert hydra_multiattack_count(h) == 7
    assert hp == 147

    # Now sever 1 head and touch Hydra with 1 Fire damage (e.g., Torch!) -> suppresses regrowth
    reset_hydra_turn_damage_window(h)
    out4, hp = apply_hydra_damage_event(h, hp=hp, damage_amount=26, damage_type="slashing")
    assert out4.head_severed
    assert h.living_heads == 6
    out_torch, hp = apply_hydra_damage_event(h, hp=hp, damage_amount=1, damage_type="fire")
    assert out_torch.fire_applied
    end2, hp = resolve_hydra_end_of_turn(h, hp=hp)
    assert end2.regrowth_suppressed_by_fire
    assert end2.regrew_heads == 0
    assert end2.hp_regained == 0
    assert h.living_heads == 6
    assert hp == 120


def test_hydra_reactive_heads_and_burning_oil_synergy():
    """Reactive Heads OA reactions + Oil (+5 Fire) + Alchemist's Fire Burning start-of-turn."""
    h = HydraState(living_heads=5, extra_opportunity_reactions_remaining=4)
    # 1 standard reaction + 4 extra OA reactions = 5 OAs
    std_avail = True
    oas = 0
    for _ in range(6):
        ok, std_avail = spend_hydra_opportunity_reaction(h, std_avail)
        if ok:
            oas += 1
    assert oas == 5
    assert not std_avail
    assert h.extra_opportunity_reactions_remaining == 0

    # Oil + Torch triggers +5 bonus Fire damage and suppresses regrowth
    h.oil_coated_rounds = 10
    h.heads_died_since_last_turn = 1
    h.living_heads = 4
    out, hp = apply_hydra_damage_event(h, hp=100, damage_amount=1, damage_type="fire")
    assert out.oil_bonus_fire_dealt == 5
    assert hp == 94
    assert h.took_fire_since_last_turn

    # Burning applies start-of-turn Fire damage automatically
    h.burning = True
    burn_dmg, hp = resolve_hydra_start_of_turn(h, hp=hp, dice=Dice(random.Random(42)))
    assert 1 <= burn_dmg <= 4
    assert hp == 94 - burn_dmg
    assert h.took_fire_since_last_turn


def test_alchemists_fire_and_oil_dc_and_throws():
    """SRD 5.2 pp. 94, 98: DC 8 + DEX + PB."""
    res_af = resolve_alchemists_fire_throw(
        attacker_dex=16, attacker_pb=3, target_dex_save_mod=1, dice=Dice(random.Random(1))
    )
    assert res_af.dc == 14
    res_oil = resolve_oil_flask_throw(
        attacker_dex=16, attacker_pb=3, target_dex_save_mod=1, dice=Dice(random.Random(1))
    )
    assert res_oil.dc == 14


def test_exact_humanoid_and_x1_commander_blocks():
    """Verify exact SRD 5.2 templates, X1 commanders, and Orc Relentless Endurance."""
    assert SCOUT.xp == 100 and SCOUT.page == 319
    assert WARRIOR_VETERAN.xp == 700 and WARRIOR_VETERAN.page == 334
    assert KNIGHT.xp == 700 and KNIGHT.page == 299
    assert TOUGH.xp == 100 and TOUGH.page == 329
    assert TOUGH_BOSS.xp == 1100 and TOUGH_BOSS.page == 329
    assert BERSERKER.xp == 450 and BERSERKER.page == 260
    assert GLADIATOR.xp == 1800 and GLADIATOR.page == 286
    assert ASSASSIN.xp == 3900 and ASSASSIN.page == 257
    assert MAGE.xp == 2300 and MAGE.page == 302

    # Grill Q2 Kinkaris (Ftr7 Chaotic masking behind Ftr6 Lawful Raven commission)
    assert KINKARIS.is_x1_adaptation
    assert KINKARIS.species_overlay == "orc"
    assert KINKARIS.cr == "6" and KINKARIS.xp == 2300
    assert "blackmarsh.hex.2109" in KINKARIS.source_anchor

    # Rinisar Anothil (1905), King Suduk (2207), Shaman G'mung (2207), Autarch Elana (1807)
    assert RINISAR_ANOTHIL.species_overlay == "elf" and RINISAR_ANOTHIL.cr == "4"
    assert KING_SUDUK.species_overlay == "orc" and KING_SUDUK.cr == "7"
    assert SHAMAN_GMUNG.species_overlay == "orc" and SHAMAN_GMUNG.cr == "6"
    assert AUTARCH_ELANA.species_overlay == "elf" and AUTARCH_ELANA.cr == "9"

    # Parry (+3 AC vs melee, never blocks nat-20 crit)
    parried, eff_ac, missed = resolve_parry(KINKARIS, attack_total=19, base_ac=17, is_melee_attack=True)
    assert parried and eff_ac == 20 and missed
    crit_parry, _, _ = resolve_parry(KINKARIS, attack_total=19, base_ac=17, is_critical=True)
    assert not crit_parry

    # Orc Relentless Endurance (p. 86)
    new_hp, uses, trig = apply_orc_relentless_endurance(
        species_overlay="orc", hp_before=12, damage_taken=18, uses_remaining=1
    )
    assert trig and new_hp == 1 and uses == 0


def test_apply_raven_block_sets_unit_cleanly():
    u = Unit(id="e1", name="Hydra", kind="wild_shape_black_bear", controller="ai", position=Vec3(x=5, y=5, z=0))
    apply_raven_block(u, HYDRA)
    assert u.hp_max == 184 and u.hp == 184
    assert u.footprint_w == 3 and u.footprint_h == 3
    assert u.size == "huge"
    assert u.feature_uses["hydra_living_heads"] == 5

    u2 = Unit(id="e2", name="Kinkaris", kind="fighter", controller="ai", position=Vec3(x=2, y=2, z=0))
    apply_raven_block(u2, KINKARIS)
    assert u2.species_id == "orc"
    assert u2.feature_uses["adrenaline_rush"] == 3
    assert u2.feature_uses["relentless_endurance"] == 1
    assert u2.feature_uses["parry_ac_bonus"] == 3

    u3 = Unit(id="e3", name="Elana", kind="elf_mage", controller="ai", position=Vec3(x=3, y=3, z=0))
    apply_raven_block(u3, AUTARCH_ELANA)
    assert u3.species_id == "elf"
    assert u3.sleeps is False
    assert u3.feature_uses["reaction:protective_magic"] == 3

    with pytest.raises(ValueError):
        resolve_raven_creature("Invented Monster")
    assert ORC_RAIDER.species_overlay == "orc"
    assert ORC_GUARD_VETERAN.species_overlay == "orc"
    assert RAVEN_ELF_SCOUT.species_overlay == "elf"
