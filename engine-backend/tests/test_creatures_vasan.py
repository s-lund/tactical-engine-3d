"""Unit tests for exact SRD 5.2 Vasan creature blocks and pure resolvers."""
from __future__ import annotations

from models import Unit, Vec3
from srd.creatures_vasan import (
    BERSERKER,
    CHIEF_BJARNI,
    CHIEF_KALFVALD,
    CHIEF_YNGVAR,
    DRUID,
    EGIL_LONGHAIR,
    GIANT_CRAB,
    HAMDIR,
    KING_RAGNAR,
    KOSTBERA_SEERESS,
    PIRATE,
    PIRATE_CAPTAIN,
    PRIEST,
    REEF_CRAB_MATRIARCH,
    TAVIS_MANNANN,
    VASAN_BY_ID,
    VASAN_EXACT_BLOCKS,
    VASAN_HUSCARL,
    WARRIOR_INFANTRY,
    apply_ragnar_stupor_state,
    apply_vasan_block,
    berserker_bloodied_frenzy,
    check_holmgang_yield,
    compute_egil_raid_modifiers,
    resolve_giant_crab_claw_grapple,
    resolve_vasan_creature,
    resolve_vasan_parry,
    warrior_pack_tactics,
)
from srd.dice import ability_modifier


def _dummy_unit(unit_id: str = "u1") -> Unit:
    return Unit(
        id=unit_id,
        name=unit_id,
        kind="fighter",
        controller="ai",
        position=Vec3(x=2, y=2, z=0),
        hp=10,
        hp_max=10,
        armor_class=10,
        melee_defense=10,
        movement_max=6,
        movement_remaining=6,
    )


def test_module_is_registered_in_shared_block_lookup() -> None:
    """Sequential integration: Vasan blocks resolve through the shared live-combat lookup."""
    from srd.creatures_legacy import block_for_any

    class _U:
        stat_block = "giant_crab"

    assert block_for_any(_U()) is GIANT_CRAB


def test_exact_srd52_stat_blocks_and_pages() -> None:
    # Animals -> Giant Crab (p. 347, 3d8 = 3 HD)
    assert GIANT_CRAB.page == 347
    assert GIANT_CRAB.armor_class == 15
    assert GIANT_CRAB.hp == 13
    assert GIANT_CRAB.hit_dice == "3d8"
    assert GIANT_CRAB.swim_feet == 30
    assert GIANT_CRAB.blindsight_feet == 30
    assert GIANT_CRAB.attacks[0].bonus == 3
    assert GIANT_CRAB.claw_grapple is not None and GIANT_CRAB.claw_grapple.escape_dc == 11

    # Monsters -> Berserker (p. 260)
    assert BERSERKER.page == 260
    assert BERSERKER.armor_class == 13
    assert BERSERKER.hp == 67
    assert BERSERKER.bloodied_frenzy is True
    assert BERSERKER.attacks[0].bonus == 5 and BERSERKER.attacks[0].die == 12

    # Monsters -> Warriors -> Warrior Infantry (pp. 333–334)
    assert WARRIOR_INFANTRY.page == 333
    assert WARRIOR_INFANTRY.armor_class == 13
    assert WARRIOR_INFANTRY.hp == 9
    assert WARRIOR_INFANTRY.pack_tactics is True

    # Monsters -> Priests -> Priest (p. 313)
    assert PRIEST.page == 313
    assert PRIEST.armor_class == 13
    assert PRIEST.hp == 38
    assert PRIEST.skills["medicine"] == 7
    assert PRIEST.spellcasting is not None and PRIEST.spellcasting.save_dc == 13

    # Monsters -> Druid (p. 279) & Pirates (p. 311)
    assert DRUID.page == 279 and DRUID.hp == 44
    assert PIRATE.page == 311 and PIRATE.hp == 33
    assert PIRATE_CAPTAIN.page == 311 and PIRATE_CAPTAIN.hp == 84 and PIRATE_CAPTAIN.riposte is not None

    for ref in ("Giant Crab", "Berserker", "Warrior Infantry", "Priest", "Druid", "Pirate", "Pirate Captain"):
        assert resolve_vasan_creature(ref) is VASAN_EXACT_BLOCKS[ref]


def test_ability_modifiers_match_vasan_leader_stats() -> None:
    leaders = (
        CHIEF_BJARNI,
        EGIL_LONGHAIR,
        HAMDIR,
        CHIEF_KALFVALD,
        KING_RAGNAR,
        CHIEF_YNGVAR,
        TAVIS_MANNANN,
        KOSTBERA_SEERESS,
        VASAN_HUSCARL,
        REEF_CRAB_MATRIARCH,
    )
    for block in leaders:
        assert block.id in VASAN_BY_ID
        str_mod = ability_modifier(block.scores[0])
        assert block.saves["STR"] >= str_mod
        assert block.armor_class >= 13
    # No downscaling: Yngvar (Ftr12 -> CR 9) > Ragnar (Ftr9 -> CR 7) > Egil (Ftr8 -> CR 6)
    assert CHIEF_YNGVAR.hp == 170 and CHIEF_YNGVAR.cr == "9"
    assert KING_RAGNAR.hp == 136 and KING_RAGNAR.cr == "7"
    assert EGIL_LONGHAIR.hp == 119 and EGIL_LONGHAIR.cr == "6"


def test_giant_crab_claw_grapple_two_claw_limit() -> None:
    held: list[str] = []
    out1 = resolve_giant_crab_claw_grapple(
        GIANT_CRAB, target_size="medium", currently_grappled_ids=held, target_id="hero_1"
    )
    assert out1.grappled is True and out1.escape_dc == 11 and out1.claws_used == 1
    held.append("hero_1")

    out2 = resolve_giant_crab_claw_grapple(
        GIANT_CRAB, target_size="small", currently_grappled_ids=held, target_id="hero_2"
    )
    assert out2.grappled is True and out2.claws_used == 2
    held.append("hero_2")

    out3 = resolve_giant_crab_claw_grapple(
        GIANT_CRAB, target_size="medium", currently_grappled_ids=held, target_id="hero_3"
    )
    assert out3.grappled is False and out3.reason == "both_claws_occupied"

    too_big = resolve_giant_crab_claw_grapple(
        GIANT_CRAB, target_size="large", currently_grappled_ids=[], target_id="giant_1"
    )
    assert too_big.grappled is False and too_big.reason == "target_too_large"


def test_berserker_bloodied_frenzy_and_pack_tactics() -> None:
    assert berserker_bloodied_frenzy(BERSERKER, hp=34, hp_max=67) is False
    assert berserker_bloodied_frenzy(BERSERKER, hp=33, hp_max=67) is True
    assert berserker_bloodied_frenzy(BERSERKER, hp=0, hp_max=67) is False
    assert warrior_pack_tactics(WARRIOR_INFANTRY, ally_within_5ft_non_incapacitated=True) is True
    assert warrior_pack_tactics(WARRIOR_INFANTRY, ally_within_5ft_non_incapacitated=False) is False


def test_parry_riposte_ragnar_stupor_and_holmgang_yield() -> None:
    turned, ac, riposte = resolve_vasan_parry(CHIEF_YNGVAR, attack_total=20, base_ac=18)
    assert turned is True and ac == 22 and riposte is False

    crit_hit, _, _ = resolve_vasan_parry(CHIEF_YNGVAR, attack_total=20, base_ac=18, is_critical=True)
    assert crit_hit is False

    pirate_miss, pirate_ac, triggers_riposte = resolve_vasan_parry(
        PIRATE_CAPTAIN, attack_total=19, base_ac=17
    )
    assert pirate_miss is True and pirate_ac == 20 and triggers_riposte is True

    ragnar_drunk = apply_vasan_block(_dummy_unit("ragnar"), KING_RAGNAR, ragnar_sober=False)
    assert "ragnar_drunken_stupor" in ragnar_drunk.spell_modifiers
    assert ragnar_drunk.feature_uses["indomitable"] == 0

    apply_ragnar_stupor_state(ragnar_drunk, sober=True)
    assert "ragnar_drunken_stupor" not in ragnar_drunk.spell_modifiers
    assert ragnar_drunk.feature_uses["indomitable"] == 1

    not_yet = check_holmgang_yield(CHIEF_YNGVAR, hp=60, hp_max=170, mode="holmgang")
    assert not_yet.yielded is False
    yielded = check_holmgang_yield(CHIEF_YNGVAR, hp=40, hp_max=170, mode="holmgang")
    assert yielded.yielded is True
    betrayed = check_holmgang_yield(CHIEF_YNGVAR, hp=40, hp_max=170, mode="holmgang", betrayed=True)
    assert betrayed.yielded is False


def test_egil_raid_modifiers_stay_bounded() -> None:
    unprepared = compute_egil_raid_modifiers(
        supply_guards_broken=False, provisions_burned=False, signal_warned=False
    )
    sabotaged = compute_egil_raid_modifiers(
        supply_guards_broken=True, provisions_burned=True, signal_warned=True
    )
    assert unprepared.nominal_warriors == 150
    assert unprepared.egil_frenzied_start is True
    assert sabotaged.egil_frenzied_start is False
    assert sabotaged.vanguard_berserkers + sabotaged.vanguard_infantry < unprepared.vanguard_berserkers + unprepared.vanguard_infantry
    assert sabotaged.dawn_deadline_bonus_rounds > 0
