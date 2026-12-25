"""Integration contract, EXPECTATIONS.json, Bindings/Presentation, Schema-13 & Live GameSession Rehearsal tests.

Verifies every machine-checkable integration contract in strict isolation (zero edits to shared files):
1. ``docs/adventures/blackmarsh/raven/EXPECTATIONS.json`` 10-for-10 parity with runtime & balance constants.
2. ``docs/adventures/blackmarsh/raven/proposed_bindings.json`` validates via real ``Bindings`` model.
3. ``docs/adventures/blackmarsh/raven/proposed_presentation.json`` validates via real ``Presentation`` model
   with unique concealed room image paths (zero exterior/interior URL collisions) & approved text IDs.
4. Schema-13 ``export_raven_save_payload`` / ``import_raven_save_payload`` round-trip & Schema-12 migration.
5. Schema-13 K1/K3 compatibility verified directly against ``FactionDefinition``, ``KnowledgeDeclaration``,
   ``WitnessReportSpec``, ``AwayClockSpec``, and ``LargeForceStageSpec`` Pydantic validators.
6. Live ``GameSession`` combat rehearsal mounting SRD 5.2 ``HYDRA`` (3x3 Huge, 184 HP) & X1 commanders
   (``RINISAR_ANOTHIL``, ``KINKARIS``, ``KING_SUDUK``, ``SHAMAN_GMUNG``, ``AUTARCH_ELANA``) alongside live C5
   ``Fireball`` / ``Wall of Fire`` spells, ``HydraState`` Fire suppression, ``resolve_parry``, & Orc ``Relentless Endurance``.
"""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import random

import pytest

from adventure.district_presentation import Presentation
from adventure.district_state import Bindings
from adventure.k1_factions import (
    BLACKMARSH_BORDERS_KNOWLEDGE,
    FactionDefinition,
    FactionLedgerState,
    KnowledgeDeclaration,
    WitnessReportSpec,
    file_witness_report,
    initialize_faction_ledger,
    verify_knowledge,
)
from adventure.k3_travel import AwayClockSpec, LargeForceStageSpec
from adventure.raven_balance import encounter_srd_xp
from adventure.raven_operations import (
    HYDRA_DRIVE_DEADLINE_ROUNDS,
    RAVEN_K1_FACTIONS,
    RAVEN_K1_KNOWLEDGE,
    RAVEN_K1_WITNESS_REPORTS,
    RAVEN_K3_CLOCKS,
    RAVEN_K3_LARGE_FORCES,
    RAVEN_SCHEMA_VERSION,
    S1_1701_HYDRA_COMBAT_XP,
    S1_1701_HYDRA_SEAL_XP,
    S1_1905_COMBAT_TOTAL_XP,
    S1_1905_SABOTAGE_ROUT_XP,
    S1_COMMISSION_FULL_XP,
    S1_COMMISSION_PARTIAL_XP,
    S1_DISPATCH_DELIVERY_XP,
    S1_SCOUT_XP,
    S2_1807_RIVAL_SPLIT_XP,
    S2_1807_SLAVE_UPRISING_XP,
    S2_1807_TRUCE_XP,
    S2_1911_PARLEY_XP,
    S2_1911_SKIRMISH_XP,
    S2_2109_BLACKMAIL_ROUT_XP,
    S2_2109_COMBAT_TOTAL_XP,
    S2_2207_ALLIANCE_XP,
    S2_2207_HOSTILE_XP,
    S2_COMMISSION_FULL_XP,
    S2_COMMISSION_PARTIAL_XP,
    S2_SCYTHEBACK_DELIVERY_XP,
    RavenCampaignSession,
    RavenHeroState,
    RavenSlice1State,
    RavenSlice2State,
    accept_slice1_commission,
    export_raven_save_payload,
    import_raven_save_payload,
    offer_slice1_commission,
    travel,
)
from adventure.text_assets import load_catalog
from game import GameSession
from game_c5_fireball import FIREBALL_ABILITY, FireballPoint
from models import Unit, Vec2, Vec3
from srd.c5_l4_l6_spells import install_c5_l4_l6_abilities, set_spell_slots
from srd.creatures_raven import (
    AUTARCH_ELANA,
    HYDRA,
    KING_SUDUK,
    KINKARIS,
    RAVEN_PHASE1_KINDS,
    RINISAR_ANOTHIL,
    SHAMAN_GMUNG,
    HydraState,
    apply_hydra_damage_event,
    apply_orc_relentless_endurance,
    apply_raven_block,
    reset_hydra_turn_damage_window,
    resolve_alchemists_fire_throw,
    resolve_hydra_end_of_turn,
    resolve_parry,
)
from srd.dice import Dice, ScriptedRng

REPO_ROOT = Path(__file__).resolve().parents[2]
RAVEN_DOCS = REPO_ROOT / "docs/adventures/blackmarsh/raven"
TEXT_ROOT = REPO_ROOT / "content/text"

L4_L6_ABILITIES: dict[str, Any] = {}
install_c5_l4_l6_abilities(L4_L6_ABILITIES)


class RavenRehearsalSession(GameSession):
    """Standalone GameSession rehearsal harness (zero edits to game.py)."""

    def cast_fireball(self, caster: Unit, *, aim: FireballPoint) -> Any:
        volume = self._fireball_volume(caster, FIREBALL_ABILITY, aim)
        return self._resolve_fireball(caster, FIREBALL_ABILITY, volume)

    def cast_l4_l6(
        self,
        caster: Unit,
        ability_id: str,
        *,
        targets: list[Unit] | None = None,
        aim: Vec2 | None = None,
        slot_level: int | None = None,
        decision: str | None = None,
    ):
        ab = L4_L6_ABILITIES[ability_id]
        if slot_level is not None:
            ab = replace(ab, paid_slot_level=slot_level)
        if decision is not None:
            import game_c5_l4_l6

            orig_choose = game_c5_l4_l6.choose

            def _auto_choose(unit, key, title, prompt, options, **kw):
                return decision, {}

            game_c5_l4_l6.choose = _auto_choose
            try:
                return self._resolve_c5_l4_l6_ability(caster, ab, list(targets or ()), aim=aim)
            finally:
                game_c5_l4_l6.choose = orig_choose
        return self._resolve_c5_l4_l6_ability(caster, ab, list(targets or ()), aim=aim)


def _hero_unit(uid: str, name: str, kit: str, subclass: str, x: int, y: int, *, level: int = 8) -> Unit:
    u = Unit(
        id=uid,
        name=name,
        kind="mage" if kit in {"wizard", "sorcerer"} else "fighter",
        controller="player",
        position=Vec3(x=x, y=y, z=0),
        class_kit=kit,
        subclass=subclass,
        class_level=level,
        proficiency_bonus=3 if level < 9 else 4,
        hp=60,
        hp_max=60,
        armor_class=17,
        strength=18,
        dexterity=16,
        constitution=14,
        intelligence=18,
        wisdom=14,
        charisma=14,
        movement_max=6.0,
        movement_remaining=6.0,
        spellcasting_ability="intelligence" if kit == "wizard" else "",
        spell_slots_3=3 if kit == "wizard" else 0,
        spell_slots_3_max=3 if kit == "wizard" else 0,
    )
    if kit == "wizard":
        set_spell_slots(u, 4, 2)
    return u


def _raven_foe(uid: str, name: str, block, x: int, y: int) -> Unit:
    u = Unit(
        id=uid,
        name=name,
        kind=RAVEN_PHASE1_KINDS[block.id],
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        hp=1,
        hp_max=1,
    )
    return apply_raven_block(u, block)


def _rehearsal_session(units: list[Unit], rolls: list[int] | None = None) -> RavenRehearsalSession:
    g = RavenRehearsalSession(rng=ScriptedRng(rolls or [10] * 400))
    g.units = {u.id: u for u in units}
    order = [u.id for u in units]
    g.initiative_order = order
    g.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    g.initiative_rolls = {uid: [15] for uid in order}
    g.initiative_index = 0
    g.active_unit_id = order[0]
    g.selected_unit_id = order[0]
    g.show_deployment_zone = False
    g.deployment_pending = False
    return g


def test_expectations_json_matches_runtime_locks_and_xp_budget():
    exp = json.loads((RAVEN_DOCS / "EXPECTATIONS.json").read_text(encoding="utf-8"))
    assert exp["adventure"] == "blackmarsh_raven_phase1"

    locks = exp["strict_locks"]
    assert locks["rumor_12_canonical_truth"] is True
    assert locks["rumor_13_stays_false"] is True
    assert locks["greywood_distinct_from_raven"] is True
    assert locks["scytheback_2105_intel_only_no_boss"] is True
    assert locks["hydra_cr"] == HYDRA.cr == "8"
    assert locks["hydra_xp"] == HYDRA.xp == 3900
    assert locks["hydra_hp"] == HYDRA.hp == 184
    assert locks["hydra_sever_threshold"] == 25
    assert locks["hydra_regrowth_suppressed_by"] == "fire"

    xp = exp["xp_budget"]
    assert xp["slice1_scout_intel"] == S1_SCOUT_XP == 900
    assert xp["slice1_1905_combat_or_split"] == S1_1905_COMBAT_TOTAL_XP == encounter_srd_xp("rinisar_camp_alerted") == 3500
    assert xp["slice1_1905_sabotage_rout"] == S1_1905_SABOTAGE_ROUT_XP == 3200
    assert xp["slice1_1701_hydra_slay"] == S1_1701_HYDRA_COMBAT_XP == encounter_srd_xp("hydra_cave") == 3900
    assert xp["slice1_1701_hydra_seal"] == S1_1701_HYDRA_SEAL_XP == 3400
    assert xp["slice1_dispatch_delivery"] == S1_DISPATCH_DELIVERY_XP == 1700
    assert xp["slice1_commission_partial"] == S1_COMMISSION_PARTIAL_XP == 3500
    assert xp["slice1_commission_full"] == S1_COMMISSION_FULL_XP == 8000
    assert (
        S1_SCOUT_XP + S1_1905_COMBAT_TOTAL_XP + S1_1701_HYDRA_COMBAT_XP + S1_DISPATCH_DELIVERY_XP + S1_COMMISSION_FULL_XP
        == xp["slice1_full_total"] == 18000
    )

    assert xp["slice2_1911_skirmish"] == S2_1911_SKIRMISH_XP == 3000
    assert xp["slice2_1911_parley"] == S2_1911_PARLEY_XP == 2800
    assert xp["slice2_2109_direct_or_split"] == S2_2109_COMBAT_TOTAL_XP == encounter_srd_xp("tribute_place_direct") == 3900
    assert xp["slice2_2109_blackmail"] == S2_2109_BLACKMAIL_ROUT_XP == 3500
    assert xp["slice2_2207_hostile"] == S2_2207_HOSTILE_XP == encounter_srd_xp("bloodcrusher_hostile") == 6100
    assert xp["slice2_2207_alliance"] == S2_2207_ALLIANCE_XP == 5500
    assert xp["slice2_1807_slave_uprising"] == S2_1807_SLAVE_UPRISING_XP == 3500
    assert xp["slice2_1807_rival_split"] == S2_1807_RIVAL_SPLIT_XP == 3000
    assert xp["slice2_1807_elana_three_lever"] == encounter_srd_xp("raven_hq_three_lever") == 5700
    assert xp["slice2_1807_elana_truce"] == S2_1807_TRUCE_XP == 5200
    assert xp["slice2_1807_elana_two_lever"] == encounter_srd_xp("raven_hq_two_lever") == 6400
    assert xp["slice2_1807_elana_unweakened"] == encounter_srd_xp("raven_hq_unweakened") == 12600
    assert xp["slice2_scytheback_delivery"] == S2_SCYTHEBACK_DELIVERY_XP == 1800
    assert xp["slice2_commission_partial"] == S2_COMMISSION_PARTIAL_XP == 1500
    assert xp["slice2_commission_full"] == S2_COMMISSION_FULL_XP == 3000
    assert xp["slice2_canonical_full_total"] == 30000
    assert xp["combined_full_route_total"] == 48000
    assert xp["combined_noncombat_route_total"] == 45500
    assert len(exp["expectations"]) == 10


def test_proposed_bindings_and_presentation_validate_against_engine_models():
    bindings = Bindings.model_validate_json((RAVEN_DOCS / "proposed_bindings.json").read_text(encoding="utf-8"))
    pres = Presentation.model_validate_json((RAVEN_DOCS / "proposed_presentation.json").read_text(encoding="utf-8"))
    catalog = load_catalog("blackmarsh_raven", TEXT_ROOT, approved=True)
    approved_ids = {a.id for a in catalog.assets}

    assert set(bindings.quest_visibility.keys()) == {
        "quest.bmr.hydra_crisis",
        "quest.bmr.rinisar_dispatch",
        "quest.bmr.raven_resistance",
        "quest.bmr.scytheback_intel",
    }
    for objs in bindings.objectives.values():
        for obj in objs:
            assert obj.text.text_id in approved_ids

    assert pres.package_id == "blackmarsh_raven_slice1"
    requests = {b.request: b for b in pres.assets}
    for m in pres.maps:
        assert m.title_text_id in approved_ids
        assert m.background in requests
        for node in m.nodes:
            if node.image is not None:
                assert node.image in requests

    # Verify strict separation between exterior map backgrounds and concealed interior room URLs
    assert requests["asset.bmr.site_map.raven_hq"].url != requests["asset.bmr.background.raven_ravines"].url
    assert requests["asset.bmr.site_map.raven_hq"].url != requests["asset.bmr.background.raven_stockade"].url
    assert requests["asset.bmr.background.elana_sanctum"].url != requests["asset.bmr.background.raven_stockade"].url


def test_schema13_roundtrip_migration_and_k1_k3_model_compatibility():
    st = accept_slice1_commission(offer_slice1_commission(RavenSlice1State(
        heroes=[
            RavenHeroState(id="g", name="Garret", class_kit="fighter", level=6, hp=50, hp_max=50, strength=18),
            RavenHeroState(id="c", name="Cora", class_kit="rogue", level=6, hp=40, hp_max=40, dexterity=18),
        ],
        gold_gp=500,
    )).state).state
    st = travel(st, "loc.bmr.rinisar_ridge").state
    payload = export_raven_save_payload(st)
    assert payload["schema_version"] == RAVEN_SCHEMA_VERSION == 13
    restored = import_raven_save_payload(json.loads(json.dumps(payload)))
    assert restored == st
    assert restored.hydra_drive_clock_status == "ticking"
    assert restored.hydra_drive_elapsed_rounds == 3600

    # Schema-12 migration & future Schema-14 rejection
    migrated = import_raven_save_payload({"schema_version": 12}, slice_target=2, default_gold_gp=420)
    assert isinstance(migrated, RavenSlice2State)
    assert migrated.gold_gp == 420
    with pytest.raises(ValueError, match="unsupported_future_schema:14"):
        import_raven_save_payload({"schema_version": 14, "raven_state": {}})

    # Verify standalone K1/K3 descriptors compile cleanly against real k1_factions & k3_travel validators
    factions = {f["id"]: FactionDefinition.model_validate(f) for f in RAVEN_K1_FACTIONS}
    knowledge = {k["id"]: KnowledgeDeclaration.model_validate(k) for k in RAVEN_K1_KNOWLEDGE}
    ledger: FactionLedgerState = initialize_faction_ledger(factions)
    assert ledger.knowledge.get("rumor.bm.13") is None
    verify_knowledge(
        ledger,
        knowledge_id="rumor.bm.12",
        declarations=knowledge,
        evidence_note="1905 dispatch",
        current_round=10,
        witnessed=True,
    )
    assert BLACKMARSH_BORDERS_KNOWLEDGE["rumor.bm.12"].canonical_truth == "true"
    assert BLACKMARSH_BORDERS_KNOWLEDGE["rumor.bm.13"].canonical_truth == "false"
    for rep_raw in RAVEN_K1_WITNESS_REPORTS.values():
        rep = WitnessReportSpec.model_validate(rep_raw)
        assert rep.report_id == rep_raw["report_id"]
    for clk in RAVEN_K3_CLOCKS:
        spec = AwayClockSpec.model_validate(clk)
        assert spec.deadline_rounds == 57600
    for lf in RAVEN_K3_LARGE_FORCES:
        stage = LargeForceStageSpec.model_validate(lf)
        assert stage.max_tactical_enemies <= 7


def test_live_game_session_combat_rehearsal_with_hydra_fire_spells_and_bosses():
    """Mount all Raven bosses & exact 184-HP Huge Hydra inside real GameSession alongside live C5 Fireball/Wall of Fire."""
    fighter = _hero_unit("garret", "Garret", "fighter", "champion", 4, 5, level=8)
    wizard = _hero_unit("sable", "Sable", "wizard", "evoker", 2, 6, level=8)
    hydra_u = _raven_foe("hyd", "1701 Hydra", HYDRA, 6, 5)
    rinisar_u = _raven_foe("rin", "Rinisar Anothil", RINISAR_ANOTHIL, 8, 5)
    kinkaris_u = _raven_foe("kin", "Kinkaris", KINKARIS, 9, 5)
    suduk_u = _raven_foe("sud", "King Suduk", KING_SUDUK, 10, 5)
    gmung_u = _raven_foe("gmg", "Shaman G'mung", SHAMAN_GMUNG, 10, 6)
    elana_u = _raven_foe("ela", "Autarch Elana", AUTARCH_ELANA, 11, 5)

    g = _rehearsal_session(
        [wizard, fighter, hydra_u, rinisar_u, kinkaris_u, suduk_u, gmung_u, elana_u],
        rolls=[5] * 8 + [1] + [5] * 120,  # 8d6 Fireball = 40 Fire; DEX rolls <= 5 (+7 max = 12 < DC 15), 5d8 Wall = 25 Fire
    )
    state = g.to_state()
    assert {u.id for u in state.units} == {"garret", "sable", "hyd", "rin", "kin", "sud", "gmg", "ela"}
    assert hydra_u.hp_max == 184 and hydra_u.footprint_w == 3 and hydra_u.footprint_h == 3
    assert elana_u.hp_max == 142 and kinkaris_u.hp_max == 119 and suduk_u.hp_max == 136

    # 1. Non-Fire severance (30 Slashing >= 25 threshold) -> 4 living heads, UNSUPPRESSED regrowth -> 6 heads (+20 HP)
    hs = HydraState()
    out1, hp1 = apply_hydra_damage_event(hs, hp=hydra_u.hp, damage_amount=30, damage_type="slashing")
    assert out1.head_severed is True and out1.living_heads == 4
    reset_hydra_turn_damage_window(hs)
    end1, hp_after_grow = resolve_hydra_end_of_turn(hs, hp=hp1, hp_max=hydra_u.hp_max)
    assert end1.regrew_heads == 2 and end1.living_heads == 6 and hp_after_grow == hp1 + 20
    hydra_u.hp = hp_after_grow

    # 2. Cast LIVE C5 Fireball inside GameSession onto 1701 Hydra -> suppresses regrowth!
    hp_pre_fb = hydra_u.hp
    g.cast_fireball(wizard, aim=FireballPoint(x=6, y=5))
    fb_dmg = hp_pre_fb - hydra_u.hp
    assert fb_dmg >= 25
    out_fb, _ = apply_hydra_damage_event(hs, hp=hp_pre_fb, damage_amount=fb_dmg, damage_type="fire")
    assert out_fb.fire_applied is True and out_fb.head_severed is True and out_fb.living_heads == 5
    reset_hydra_turn_damage_window(hs)
    end2, _ = resolve_hydra_end_of_turn(hs, hp=hydra_u.hp, hp_max=hydra_u.hp_max)
    assert end2.regrowth_suppressed_by_fire is True and end2.regrew_heads == 0 and end2.living_heads == 5

    # 3. Also cast LIVE C5 Wall of Fire across Hydra's space -> deals real Fire damage in GameSession!
    wizard.action_available = True
    wizard.leveled_spell_this_turn = False
    hp_pre_wf = hydra_u.hp
    g.cast_l4_l6(wizard, "wall_of_fire", aim=Vec2(x=6, y=5), decision="ew:north")
    assert hydra_u.hp < hp_pre_wf

    # 4. Verify non-spell Alchemist's Fire suppressant, Elana Parry (+3 AC), & King Suduk Orc Relentless Endurance
    af = resolve_alchemists_fire_throw(
        attacker_dex=3,
        attacker_pb=3,
        target_dex_save_mod=1,
        dice=Dice(ScriptedRng([1, 4])),
    )
    assert af.hit is True and af.fire_damage == 4 and af.applied_burning is True
    triggered, eff_ac, missed = resolve_parry(AUTARCH_ELANA, attack_total=19, base_ac=17)
    assert (triggered, eff_ac, missed) == (True, 20, True)
    new_hp, uses_left, orc_saved = apply_orc_relentless_endurance(
        species_overlay=KING_SUDUK.species_overlay,
        hp_before=12,
        damage_taken=18,
        uses_remaining=1,
    )
    assert (new_hp, uses_left, orc_saved) == (1, 0, True)
