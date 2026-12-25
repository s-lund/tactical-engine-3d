"""Verbatim SRD 5.2 stat-block & pure resolver tests for Ostrobard Heartland & Dragonbane.

Canonical rules authority: ``rules/SRD_CC_v5.2.pdf`` (see repo-root ``NOTICE``):
- Centaur Trooper (p. 269)
- Griffon (p. 292)
- Hippogriff (p. 295)
- Roc (p. 317)
"""
from __future__ import annotations

import random

from models import Unit, Vec3
from srd.creatures_legacy import block_for_any
from srd.creatures_ostrobard import (
    CAMDEN_IRON_RAIDER,
    CENTAUR_OUTRIDER_CAPTAIN,
    CENTAUR_TROOPER,
    GRIFFON,
    HIPPOGRIFF,
    IRONHILLS_RAIDER_BOSS,
    OSTROBARD_BY_ID,
    OSTROBARD_EXACT_BLOCKS,
    ROC,
    apply_ostrobard_block,
    has_flyby,
    resolve_claw_grapple,
    resolve_ostrobard_creature,
    resolve_ostrobard_parry,
    resolve_roc_swoop_drop,
    resolve_trampling_charge,
)
from srd.dice import Dice


def _make_unit(uid: str = "u-1", kind: str = "centaur_trooper") -> Unit:
    return Unit(
        id=uid,
        name=uid,
        kind=kind,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=4, y=4, z=0),
        facing="S",
    )


def test_verbatim_srd_5_2_stat_blocks() -> None:
    # Centaur Trooper (p. 269)
    assert CENTAUR_TROOPER.page == 269
    assert CENTAUR_TROOPER.size == "large"
    assert CENTAUR_TROOPER.footprint_squares == 2
    assert CENTAUR_TROOPER.creature_type == "fey"
    assert CENTAUR_TROOPER.armor_class == 16
    assert CENTAUR_TROOPER.hp == 45
    assert CENTAUR_TROOPER.speed_feet == 50
    assert CENTAUR_TROOPER.cr == "2" and CENTAUR_TROOPER.xp == 450
    assert CENTAUR_TROOPER.trampling_charge is not None
    assert CENTAUR_TROOPER.trampling_charge.save_dc == 14
    assert not CENTAUR_TROOPER.is_x1_adaptation

    # Hippogriff (p. 295)
    assert HIPPOGRIFF.page == 295
    assert HIPPOGRIFF.size == "large"
    assert HIPPOGRIFF.armor_class == 11
    assert HIPPOGRIFF.hp == 26
    assert HIPPOGRIFF.speed_feet == 40 and HIPPOGRIFF.fly_feet == 60
    assert HIPPOGRIFF.flyby is True
    assert HIPPOGRIFF.cr == "1" and HIPPOGRIFF.xp == 200
    assert not HIPPOGRIFF.is_x1_adaptation

    # Griffon (p. 292)
    assert GRIFFON.page == 292
    assert GRIFFON.size == "large"
    assert GRIFFON.armor_class == 12
    assert GRIFFON.hp == 59
    assert GRIFFON.speed_feet == 30 and GRIFFON.fly_feet == 80
    assert GRIFFON.claw_grapple is not None
    assert GRIFFON.claw_grapple.escape_dc == 14
    assert GRIFFON.claw_grapple.applies_restrained is False
    assert GRIFFON.cr == "2" and GRIFFON.xp == 450
    assert not GRIFFON.is_x1_adaptation

    # Roc (p. 317) — zero downscaling!
    assert ROC.page == 317
    assert ROC.size == "gargantuan"
    assert ROC.footprint_squares == 4
    assert ROC.armor_class == 15
    assert ROC.hp == 248
    assert ROC.speed_feet == 20 and ROC.fly_feet == 120
    assert ROC.initiative == 8
    assert ROC.cr == "11" and ROC.xp == 7200
    assert ROC.claw_grapple is not None
    assert ROC.claw_grapple.escape_dc == 19
    assert ROC.claw_grapple.applies_restrained is True
    assert ROC.roc_swoop is not None
    assert not ROC.is_x1_adaptation

    # X1 adaptations explicitly flagged
    for x1 in (CENTAUR_OUTRIDER_CAPTAIN, IRONHILLS_RAIDER_BOSS, CAMDEN_IRON_RAIDER):
        assert x1.is_x1_adaptation is True
        assert x1.adaptation_basis
        assert resolve_ostrobard_creature(x1.id) is x1

    assert set(OSTROBARD_EXACT_BLOCKS) == {"Centaur Trooper", "Hippogriff", "Griffon", "Roc"}
    assert len(OSTROBARD_BY_ID) == 7


def test_apply_ostrobard_block_and_block_for_any_lookup() -> None:
    roc_u = apply_ostrobard_block(_make_unit("roc-1", "roc"), ROC)
    assert roc_u.size == "gargantuan"
    assert roc_u.footprint_w == 4 and roc_u.footprint_h == 4
    assert roc_u.hp_max == 248 and roc_u.armor_class == 15
    assert roc_u.speed_feet == 120 and roc_u.movement_max == 24.0
    assert block_for_any(roc_u) is ROC

    hip_u = apply_ostrobard_block(_make_unit("hip-1", "hippogriff"), HIPPOGRIFF)
    assert has_flyby(hip_u) is True
    assert hip_u.footprint_w == 2 and hip_u.footprint_h == 2
    assert block_for_any(hip_u) is HIPPOGRIFF


def test_pure_trait_resolvers() -> None:
    centaur = apply_ostrobard_block(_make_unit("c-1", "centaur_trooper"), CENTAUR_TROOPER)
    hero = Unit(id="h-1", name="Hero", kind="fighter", controller="player", position=Vec3(x=4, y=5, z=0), strength=8)
    # Deterministic low roll fails DC 14 STR save -> deals 1d6+4 Bludgeoning + Prone
    out_fail = resolve_trampling_charge(centaur, hero, Dice(random.Random(2)))
    if out_fail["saved"]:
        # Force deterministic seed that rolls low on d20
        for seed in range(50):
            cand = resolve_trampling_charge(centaur, hero, Dice(random.Random(seed)))
            if not cand["saved"]:
                out_fail = cand
                break
    assert out_fail["eligible"] is True
    assert out_fail["saved"] is False
    assert 5 <= out_fail["damage"] <= 10
    assert out_fail["prone"] is True

    # Griffon Rend grapple DC 14 vs Medium hero; Roc Talons DC 19 + Restrained
    griff = apply_ostrobard_block(_make_unit("g-1", "griffon"), GRIFFON)
    g_res = resolve_claw_grapple(griff, hero, attack_id="rend")
    assert g_res["applied"] is True and g_res["escape_dc"] == 14 and g_res["applies_restrained"] is False

    roc = apply_ostrobard_block(_make_unit("r-1", "roc"), ROC)
    r_res = resolve_claw_grapple(roc, hero, attack_id="talons")
    assert r_res["applied"] is True and r_res["escape_dc"] == 19 and r_res["applies_restrained"] is True

    # Roc Swoop drop mitigated by Feather Fall vs full 4d6 + Prone
    drop_ff = resolve_roc_swoop_drop(roc, hero, Dice(random.Random(7)), feather_fall_active=True)
    assert drop_ff["mitigated_by"] == "feather_fall" and drop_ff["damage"] == 0 and drop_ff["prone"] is False
    drop_raw = resolve_roc_swoop_drop(roc, hero, Dice(random.Random(7)), feather_fall_active=False)
    assert drop_raw["mitigated_by"] is None and 4 <= drop_raw["damage"] <= 24 and drop_raw["prone"] is True

    # Ostrobard Parry (+2 AC on Captain)
    cap = apply_ostrobard_block(_make_unit("cap-1", "centaur_trooper"), CENTAUR_OUTRIDER_CAPTAIN)
    cap.reaction_available = True
    parried, bonus = resolve_ostrobard_parry(cap, cap.armor_class + 1)
    assert parried is True and bonus == CENTAUR_OUTRIDER_CAPTAIN.parry_ac_bonus and cap.reaction_available is False
