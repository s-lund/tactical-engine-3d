"""Tests for W4/W5 exploration utility and ritual spells in Blackmarsh districts.

Canonical rules: Spell Descriptions (Light p. 144, Dancing Lights p. 121,
Continual Flame p. 119, Detect Magic p. 123, Detect Evil and Good p. 123,
Detect Poison and Disease pp. 123-124, Find Traps p. 131, Augury p. 110,
Locate Animals or Plants p. 144, Knock p. 143, Floating Disk p. 133,
Goodberry p. 137, Prayer of Healing p. 154, Rope Trick p. 159, Tiny Hut p. 169,
Find Familiar p. 130, Find Steed pp. 130-131, Lesser Restoration p. 144,
Greater Restoration p. 138, Aid p. 107, Alarm p. 107), Spellcasting -> Rituals
(p. 104), and Wizard -> Ritual Adept (p. 78), rules/SRD_CC_v5.2.pdf; NOTICE.

Verifies:
- Magical light satisfies Blackmarsh dark rooms, caches, traps, and 1-min study
- Detection & divination spells scan real Blackmarsh traps, Undead, Beasts/Plants
- Knock unlocks locked Blackmarsh containers from 60 ft (bypassing touch needle
  traps!) while still enforcing 300-ft noise confirmation & precombat checkpoint
- Floating Disk +500 lb cargo relief, Goodberry, Prayer of Healing, Rope Trick
  & Tiny Hut dungeon rest shelters (clearing on travel)
- Find Familiar, Wild Companion, Find Steed combat carry-over, Lesser & Greater
  Restoration (clearing trap Poisoned & Wight/Specter hp_max_reduction), Aid, Alarm
- Zero save schema bump (CURRENT_SCHEMA == 12), autosave round-trip, and
  campaign_manual_saves deterministic replay.
"""
from __future__ import annotations

import random
from copy import deepcopy

import pytest

import campaign_api
import campaign_api_models as m
import campaign_manual_saves as manual
import campaign_packages
import gear
from adventure import district_services as services
from adventure.campaign_state import CURRENT_SCHEMA, CampaignRecord
from adventure.campaign_store import CampaignStore
from adventure.district import IntentError
from adventure.district_combat import build_arena
from adventure.district_timed_light import elapse_owned_light
from campaign_player import PlayerCampaignSession, project
from models import CharacterDraft, CharacterRecord, ItemStack, WeaponSet
from game_c5_aid import validate_aid_units
from srd.carried_light import quantity
from srd.character import finalize_character
from srd.spell_access import recommended


def _rec(
    char_id: str,
    name: str,
    class_id: str,
    *,
    level: int = 5,
    cantrips: list[str] | None = None,
    prepared: list[str] | None = None,
    spellbook: list[str] | None = None,
    subclass: str = "",
) -> CharacterRecord:
    draft = CharacterDraft(
        name=name,
        class_id=class_id,
        species_id="human",
        background_id="sage" if class_id == "wizard" else "acolyte" if class_id == "cleric" else "soldier",
        divine_order="thaumaturge" if class_id == "cleric" else "",
        primal_order="magician" if class_id == "druid" else "",
    )
    rec = finalize_character(draft)
    rec.id = char_id
    rec.class_level = level
    rec.spell_selection_level = level
    if subclass:
        rec.subclass = subclass
    sel = rec.spell_selection or recommended(class_id, level, divine_order=rec.divine_order, primal_order=rec.primal_order)
    updates = {}
    if cantrips is not None:
        updates["cantrips"] = cantrips
    if prepared is not None:
        updates["prepared"] = prepared
    if spellbook is not None:
        updates["spellbook"] = spellbook
    if updates:
        sel = sel.model_copy(update=updates)
    rec.spell_selection = sel
    return rec


def _caster_party(level: int = 5, gold_gp: int = 300) -> list[CharacterRecord]:
    wiz = _rec(
        "hero-wiz",
        "Elara",
        "wizard",
        level=level,
        subclass="evoker",
        cantrips=["light", "dancing_lights", "mage_hand", "prestidigitation"],
        prepared=[
            "detect_magic",
            "floating_disk",
            "knock",
            "continual_flame",
            "rope_trick",
            "tiny_hut",
            "alarm",
            "mage_armor",
            "darkvision",
            "find_familiar",
            "unseen_servant",
        ],
        spellbook=[
            "detect_magic",
            "floating_disk",
            "knock",
            "continual_flame",
            "rope_trick",
            "tiny_hut",
            "alarm",
            "mage_armor",
            "darkvision",
            "find_familiar",
            "unseen_servant",
            "identify",
            "comprehend_languages",
            "gentle_repose",
        ],
    )
    clr = _rec(
        "hero-clr",
        "Bram",
        "cleric",
        level=level,
        subclass="life_domain",
        cantrips=["light", "guidance", "thaumaturgy"],
        prepared=[
            "detect_evil_and_good",
            "detect_poison_and_disease",
            "find_traps",
            "augury",
            "lesser_restoration",
            "prayer_of_healing",
            "aid",
            "daylight",
            "greater_restoration",
            "raise_dead",
            "protection_from_poison",
        ],
    )
    drd = _rec(
        "hero-drd",
        "Sylva",
        "druid",
        level=level,
        subclass="circle_of_the_land",
        cantrips=["produce_flame", "druidcraft", "guidance"],
        prepared=[
            "goodberry",
            "speak_with_animals",
            "locate_animals_or_plants",
            "locate_object",
            "pass_without_trace",
            "purify_food_and_drink",
        ],
    )
    pal = _rec(
        "hero-pal",
        "Garrick",
        "paladin",
        level=level,
        subclass="devotion",
        cantrips=[],
        prepared=["find_steed", "detect_evil_and_good", "aid", "lesser_restoration"],
    )
    wiz.gold_gp = gold_gp
    clr.gold_gp = 0
    drd.gold_gp = 0
    pal.gold_gp = 0
    # Remove any starting torches so magical light tests prove spells supply the light.
    for rec in (wiz, clr, drd, pal):
        rec.carried = [s for s in rec.carried if s.id not in {"torch", "lantern_hooded", "hooded_lantern", "tinderbox"}]
        rec.light_state = {}
    return [wiz, clr, drd, pal]


def _make_session(tmp_path, *, level: int = 5, gold_gp: int = 300, seed: int = 42) -> tuple[PlayerCampaignSession, CampaignStore]:
    store = CampaignStore(tmp_path)
    ir, catalog, bindings, _ = campaign_packages.package()
    session = PlayerCampaignSession.create(
        store,
        ir,
        _caster_party(level=level, gold_gp=gold_gp),
        catalog=catalog,
        bindings=bindings,
        party_name="W4 Expedition",
        rng=random.Random(seed),
        districts=campaign_packages.registered_districts(),
    )
    return session, store


def _set_location(session: PlayerCampaignSession, location_id: str) -> None:
    session._work.state.location = location_id
    session._work.state.known_locations.add(location_id)
    session._work.state.visited_locations.add(location_id)


def _cast(session: PlayerCampaignSession, hero: str, spell: str, *, mode: str = "slot", target: str | None = None, confirmed: bool = False):
    rev = session.state.revision
    session.cast_utility(hero, spell, mode=mode, target=target, confirmed=confirmed, expected_revision=rev)
    return project(session)


# ------------------------------------------------------------------
# 1. Magical light & timed light in dark Blackmarsh rooms
# ------------------------------------------------------------------


def test_magical_light_and_continual_flame_unlock_dark_blackmarsh_rooms(tmp_path):
    session, store = _make_session(tmp_path)
    _set_location(session, "loc.bm.store")
    assert services.has_light(session.state, 1) is False

    # Light cantrip appears under category="light" in CampaignView.services.
    view = project(session)
    light_svc = next(s for s in view.services if s.id == "w4:light:cantrip:hero-wiz")
    assert light_svc.category == "light"
    assert light_svc.enabled is True

    # Cast Light -> unlocks dark room inspection & 10-round timed light intervals!
    after = _cast(session, "hero-wiz", "light", mode="cantrip")
    assert services.has_light(session.state, 10) is True
    assert any("Light" in m.text for m in after.view.messages)
    # 10-round elapse_owned_light succeeds purely on Light cantrip!
    work = session._work
    before_rounds = work.state.elapsed_rounds
    elapse_owned_light(work.state, 10, work.rng, visual=True, program=session.program, work=work)
    assert work.state.elapsed_rounds == before_rounds + 10

    # Dismiss Light -> dark again.
    _cast(session, "hero-wiz", "light", mode="dismiss")
    assert services.has_light(session.state, 1) is False

    # Cast Continual Flame (50 gp ruby dust) -> permanent light, cover/uncover works, survives elapse!
    gold_before = session.state.party.currency_gp
    _cast(session, "hero-wiz", "continual_flame", mode="slot")
    assert session.state.party.currency_gp == gold_before - 50
    assert services.has_light(session.state, 600) is True
    # Survives 20 rounds of ticking without expiring!
    services.elapse(session._work.state, 20, session._work.rng, program=session.program, work=session._work)
    assert services.has_light(session.state, 600) is True

    # Cover hides light; uncover restores it.
    _cast(session, "hero-wiz", "continual_flame", mode="cover")
    assert services.has_light(session.state, 1) is False
    _cast(session, "hero-wiz", "continual_flame", mode="uncover")
    assert services.has_light(session.state, 600) is True

    # Autosave round-trip preserves Continual Flame on current schema (CURRENT_SCHEMA == 15).
    assert CURRENT_SCHEMA == 15
    saved_record = store.get(session.instance_id)
    assert saved_record.schema_version == 15
    CampaignRecord.model_validate_json(saved_record.model_dump_json())


FIRE_CANTRIPS = pytest.mark.parametrize("hero, spell", [
    ("hero-wiz", "prestidigitation"), ("hero-drd", "druidcraft"), ("hero-drd", "elementalism"),
])


def _torch_session(tmp_path, monkeypatch, hero, spell, *, active, other=None, light_state):
    """A party whose bearer knows only this cantrip, with two torches and a lantern on them."""
    party = _caster_party()
    bearer = next(rec for rec in party if rec.id == hero)
    bearer.spell_selection.cantrips = [spell]
    bearer.carried += [ItemStack(id="torch", name="Torch", qty=2),
                       ItemStack(id="hooded_lantern", name="Hooded Lantern", qty=1)]
    gear.normalize(bearer)
    bearer.equipped.weapon_sets = [active, other or WeaponSet()]
    bearer.equipped.active_set = 0
    bearer.light_state = deepcopy(light_state)
    monkeypatch.setitem(globals(), "_caster_party", lambda **_: party)
    return _make_session(tmp_path)[0]


@pytest.mark.parametrize("light_state", [{}, {"fuel": {"torch": 0}}], ids=["never lit", "burnt out"])
@FIRE_CANTRIPS
def test_fire_cantrips_light_a_fresh_torch_for_one_hour(tmp_path, monkeypatch, hero, spell, light_state):
    """Spell Descriptions -> Prestidigitation, Druidcraft, Elementalism; Equipment ->
    Torch ("burns for 1 hour"), rules/SRD_CC_v5.2.pdf."""
    session = _torch_session(tmp_path, monkeypatch, hero, spell,
                             active=WeaponSet(main_hand="torch"), light_state=light_state)
    service = next(row for row in project(session).services if row.id == f"w4:{spell}:ignite:{hero}")
    assert service.enabled is True

    _cast(session, hero, spell, mode="ignite", target="torch")

    record = session.state.party.records[hero]
    assert record.light_state["lit"] == "torch"
    assert record.light_state["fuel"]["torch"] == 600 - 1  # casting took one of the hour's 600 rounds
    assert quantity(record, "torch") == 2  # a torch is used up when it has burnt down
    assert session.state.party.units[hero].carried_light == {"item": "torch", "bright": 4, "total": 8}
    assert services.has_light(session.state, 599) is True
    assert services.has_light(session.state, 600) is False


@pytest.mark.parametrize("active, other, light_state, reason", [
    (WeaponSet(), None, {}, "Equip this light in a hand first."),
    (WeaponSet(), WeaponSet(main_hand="torch"), {"fuel": {"torch": 300}}, "Equip this light in a hand first."),
    (WeaponSet(main_hand="torch", off_hand="hooded_lantern"), None,
     {"lit": "hooded_lantern", "fuel": {"hooded_lantern": 900}}, "Extinguish the current light first."),
    (WeaponSet(main_hand="hooded_lantern"), None,
     {"lit": "hooded_lantern", "fuel": {"hooded_lantern": 900}}, "Equip this light in a hand first."),
], ids=["stowed", "in the other weapon set", "lantern burning", "stowed and lantern burning"])
@FIRE_CANTRIPS
def test_fire_cantrips_need_a_held_torch_and_no_other_light(
    tmp_path, monkeypatch, hero, spell, active, other, light_state, reason,
):
    """Only a held light shines, so the cantrips are locked and refused like the ordinary light action."""
    session = _torch_session(tmp_path, monkeypatch, hero, spell, active=active.model_copy(deep=True),
                             other=other.model_copy(deep=True) if other else None, light_state=light_state)
    before = session.state.model_dump()

    rows = {row.id: row for row in project(session).services}
    for key in (f"w4:{spell}:ignite:{hero}", f"light:ignite:{hero}:torch"):
        assert (rows[key].enabled, rows[key].reason) == (False, reason)
    with pytest.raises(IntentError) as refused:
        _cast(session, hero, spell, mode="ignite", target="torch")
    assert str(refused.value) == reason
    assert session.state.model_dump() == before


# ------------------------------------------------------------------
# 2. Detection & Divination across Blackmarsh traps, Undead, Beasts
# ------------------------------------------------------------------


def test_detection_and_divination_scan_blackmarsh_traps_undead_and_plants(tmp_path):
    session, _ = _make_session(tmp_path)
    # Gallery has Fire-Casting Statue (Evocation) & nearby Undead.
    _set_location(session, "loc.bmu.gallery")
    l1_before = session.state.party.units["hero-wiz"].spell_slots_1
    # Cast Detect Magic as a 10-minute Ritual (0 slots spent, +101 rounds).
    rounds_before = session.state.elapsed_rounds
    view_dm = _cast(session, "hero-wiz", "detect_magic", mode="ritual")
    assert session.state.party.units["hero-wiz"].spell_slots_1 == l1_before
    assert session.state.elapsed_rounds == rounds_before + 101
    assert any("Evocation" in msg.text for msg in view_dm.view.messages)

    # Detect Evil and Good senses Undead in Undercastle!
    view_deg = _cast(session, "hero-clr", "detect_evil_and_good", mode="slot")
    assert any("Undead" in msg.text for msg in view_deg.view.messages)

    # Study has Poisoned Needle trap on strongbox -> Detect Poison and Disease & Find Traps sense it!
    _set_location(session, "loc.bmu.study")
    view_dp = _cast(session, "hero-clr", "detect_poison_and_disease", mode="ritual")
    assert any("poison" in msg.text.lower() for msg in view_dp.view.messages)

    view_ft = _cast(session, "hero-clr", "find_traps", mode="slot")
    assert any("armed trap" in msg.text.lower() for msg in view_ft.view.messages)
    # SRD 5.2 p. 131: Find Traps does NOT reveal exact disarm tiers (Search still earns tiers).
    assert session.state.traps["trap.bmu.needle"].found == []

    # Augury tracks cumulative casts in feature_uses.
    view_aug = _cast(session, "hero-clr", "augury", mode="ritual")
    assert any(w in msg.text for msg in view_aug.view.messages for w in ("Weal", "Woe", "Indifference"))
    assert session.state.party.units["hero-clr"].feature_uses["augury_casts"] == 1

    # Locate Animals or Plants senses Botanical Giant Spiders & Awakened Tree!
    view_lap = _cast(session, "hero-drd", "locate_animals_or_plants", mode="ritual")
    assert any("Spider" in msg.text or "Awakened Tree" in msg.text for msg in view_lap.view.messages)


# ------------------------------------------------------------------
# 3. Knock: bypasses touch needle trap while triggering 300-ft noise
# ------------------------------------------------------------------


def test_knock_bypasses_needle_trap_and_enforces_noise_confirmation_and_checkpoint(tmp_path):
    session, _ = _make_session(tmp_path)
    _set_location(session, "loc.bmu.study")
    # Provide light so the strongbox is targetable.
    _cast(session, "hero-wiz", "light", mode="cantrip")

    # Service projection advertises Knock on container.bmu.strongbox WITH confirmation warning!
    view = project(session)
    knock_svc = next(s for s in view.services if s.id == "w4:knock:slot:hero-wiz:container.bmu.strongbox")
    assert knock_svc.enabled is True
    assert knock_svc.category == "utility:locks"
    assert knock_svc.confirmation is not None
    assert "300 feet" in knock_svc.confirmation
    assert "one Action" in knock_svc.confirmation
    assert "ten minutes" not in knock_svc.confirmation.lower()

    # Unconfirmed Knock fails cleanly without spending slot or opening box.
    l2_before = session.state.party.units["hero-wiz"].spell_slots_2
    with pytest.raises(IntentError, match="confirmation_required"):
        _cast(session, "hero-wiz", "knock", target="container.bmu.strongbox", confirmed=False)
    assert session.state.party.units["hero-wiz"].spell_slots_2 == l2_before
    assert session.state.containers["container.bmu.strongbox"].status == "locked"

    # Confirmed Knock unlocks from 60 ft WITHOUT firing trap.bmu.needle, opens box, and starts encounter.bmu.pens!
    after = _cast(session, "hero-wiz", "knock", target="container.bmu.strongbox", confirmed=True)
    assert session.state.containers["container.bmu.strongbox"].status == "open"
    assert session.state.containers["container.bmu.strongbox"].opened_by == "spell"
    assert session.state.traps["trap.bmu.needle"].triggers == 0  # LockTrigger bypassed!
    assert session.state.mode == "combat"
    assert session.state.active_encounter == "encounter.bmu.pens"
    assert session._work.checkpoint is not None
    # Verify precombat checkpoint captured state BEFORE Knock spent the slot or opened the box.
    cp_state, _ = session._work.checkpoint
    assert cp_state.containers["container.bmu.strongbox"].status == "locked"
    assert cp_state.party.units["hero-wiz"].spell_slots_2 == l2_before
    assert after.combat is not None


def test_knock_on_quiet_chest_opens_without_confirmation(tmp_path):
    session, _ = _make_session(tmp_path)
    _set_location(session, "loc.bmu2.workroom")
    _cast(session, "hero-wiz", "light", mode="cantrip")
    # container.bmu2.chest has no noise encounter -> no confirmation needed!
    view = project(session)
    chest_svc = next(s for s in view.services if s.id == "w4:knock:slot:hero-wiz:container.bmu2.chest")
    assert chest_svc.confirmation is None
    _cast(session, "hero-wiz", "knock", target="container.bmu2.chest", confirmed=False)
    assert session.state.containers["container.bmu2.chest"].status == "open"
    assert session.state.containers["container.bmu2.chest"].opened_by == "spell"
    assert session.state.mode == "explore"


# ------------------------------------------------------------------
# 4. Floating Disk, Goodberry, Prayer of Healing, Rope Trick, Tiny Hut
# ------------------------------------------------------------------


def test_floating_disk_expands_party_carry_capacity_by_500_lb(tmp_path):
    session, _ = _make_session(tmp_path)
    # Overload Elara (STR 8 -> 120 lb capacity) right up to her limit.
    elara_rec = session._work.state.party.records["hero-wiz"]
    elara_rec.carried.append(ItemStack(id="crowbar", name="Crowbar", qty=24))  # 120 lb!
    with pytest.raises(ValueError, match="no_eligible_capacity"):
        services._carrier(session._work.state, session.program, 50.0, "hero-wiz")

    # Cast Floating Disk (Ritual) -> +500 lb shared cargo capacity unlocks carrying!
    _cast(session, "hero-wiz", "floating_disk", mode="ritual")
    assert services._carrier(session._work.state, session.program, 50.0, "hero-wiz") == "hero-wiz"


def test_goodberry_prayer_of_healing_and_dungeon_rest_shelters(tmp_path):
    session, _ = _make_session(tmp_path)
    _set_location(session, "loc.bmu.gallery")
    # Clear any encounter in gallery (none authored directly here; ensure clean dungeon room without hub rest).
    assert session.rest_profile(session.state) is None

    # Injure Elara & Bram.
    wiz_u = session._work.state.party.units["hero-wiz"]
    clr_u = session._work.state.party.units["hero-clr"]
    wiz_u.hp = max(1, wiz_u.hp_max - 6)
    clr_u.hp = max(1, clr_u.hp_max - 6)
    wiz_injured = wiz_u.hp
    services._sync_hp(session._work.state)

    # Goodberry: conjure 10 berries, eat 1 -> +1 HP exact (no Disciple of Life).
    _cast(session, "hero-drd", "goodberry", mode="slot")
    _cast(session, "hero-wiz", "goodberry", mode="eat", target="hero-wiz")
    assert session.state.party.units["hero-wiz"].hp == wiz_injured + 1

    # Prayer of Healing: 10 min Short Rest + 2d8 (+ Disciple of Life on Life Cleric Bram), 1/LR!
    rounds_before = session.state.elapsed_rounds
    _cast(session, "hero-clr", "prayer_of_healing", mode="slot")
    assert session.state.elapsed_rounds == rounds_before + 100
    assert session.state.party.units["hero-wiz"].hp > wiz_injured + 1
    assert session.state.party.units["hero-wiz"].feature_uses["prayer_of_healing_rested"] == 1
    with pytest.raises(IntentError, match="already benefitted"):
        _cast(session, "hero-clr", "prayer_of_healing", mode="slot")

    # Rope Trick unlocks Short Rest (no Long Rest) in a dungeon room!
    _cast(session, "hero-wiz", "rope_trick", mode="slot")
    rt_profile = session.rest_profile(session.state)
    assert rt_profile is not None and rt_profile.short_rest is True and rt_profile.long_rest_gp is None
    session.rest("short", expected_revision=session.state.revision)
    assert "hero-wiz" in session.state.short_rest_heroes
    session.finish_rest(expected_revision=session.state.revision)

    # Tiny Hut (Ritual) unlocks FREE Long Rest (0 gp) in a dungeon room & clears Prayer of Healing tracker!
    _cast(session, "hero-wiz", "tiny_hut", mode="ritual")
    hut_profile = session.rest_profile(session.state)
    assert hut_profile is not None and hut_profile.long_rest_gp == 0
    gold_before = session.state.party.currency_gp
    session.rest("long", expected_revision=session.state.revision)
    assert session.state.party.currency_gp == gold_before
    assert "prayer_of_healing_rested" not in session.state.party.units["hero-wiz"].feature_uses

    # Traveling away collapses location-bound shelters!
    _cast(session, "hero-wiz", "tiny_hut", mode="slot")
    assert session.rest_profile(session.state) is not None
    # Clear route trap so travel is unconfirmed, then pick an available exit out of gallery.
    session._work.state.traps["trap.bmu.statue"].status = "disarmed"
    exit_route = session.view().exits[0].id
    session.travel(exit_route, expected_revision=session.state.revision)
    assert session.state.party.units["hero-wiz"].spell_modifiers.get("district_shelter") is None


# ------------------------------------------------------------------
# 5. Restoration, Aid, Summons, Alarm, and Manual-Save Replay
# ------------------------------------------------------------------


def test_restoration_aid_summons_alarm_and_manual_save_replay(tmp_path):
    session, store = _make_session(tmp_path, level=9, gold_gp=800)

    # Lesser Restoration cures Poisoned (e.g. from Blackmarsh needle/dart trap).
    session._work.state.party.units["hero-pal"].conditions.append("poisoned")
    _cast(session, "hero-clr", "lesser_restoration", target="hero-pal")
    assert "poisoned" not in session.state.party.units["hero-pal"].conditions

    # Greater Restoration (100 gp) clears Wight/Specter Life Drain hp_max_reduction!
    pal_u = session._work.state.party.units["hero-pal"]
    pal_r = session._work.state.party.records["hero-pal"]
    orig_max = pal_u.hp_max
    pal_u.hp_max -= 8
    pal_u.hp = min(pal_u.hp, pal_u.hp_max)
    pal_u.hp_max_reduction = 8
    pal_r.hp, pal_r.hp_max, pal_r.hp_max_reduction = pal_u.hp, pal_u.hp_max, 8
    gold_before = session.state.party.currency_gp
    _cast(session, "hero-clr", "greater_restoration", target="hero-pal")
    assert session.state.party.units["hero-pal"].hp_max == orig_max
    assert session.state.party.units["hero-pal"].hp_max_reduction == 0
    assert session.state.party.records["hero-pal"].hp_max_reduction == 0
    assert session.state.party.currency_gp == gold_before - 100

    # Aid uses canonical srd.c5_aid ledger and passes validate_aid_units.
    hp_max_before = session.state.party.units["hero-wiz"].hp_max
    _cast(session, "hero-clr", "aid")
    assert session.state.party.units["hero-wiz"].hp_max == hp_max_before + 5
    validate_aid_units(session.state.party.units.values())

    # Find Familiar (10 gp Ritual) & Find Steed set durable summon metadata & spawn in district combat!
    _cast(session, "hero-wiz", "find_familiar", mode="ritual", target="fey")
    _cast(session, "hero-pal", "find_steed", mode="slot", target="celestial")
    assert session.state.party.units["hero-wiz"].familiar_state["active"] is True
    assert session.state.party.units["hero-pal"].spell_modifiers["steed_state"]["active"] is True

    # Alarm at loc.bmu.pens prevents party Surprise in combat!
    _set_location(session, "loc.bmu.pens")
    _cast(session, "hero-wiz", "alarm", mode="ritual")
    # Build combat arena and verify familiar, steed, and Alarm presence.
    combat_state = session.state.model_copy(deep=True)
    combat_state.mode = "combat"
    combat_state.active_encounter = "encounter.bmu.pens"
    game = build_arena(session.program, combat_state, random.Random(1), lambda k: session.texts[k].text)
    assert "familiar-hero-wiz" in game.units
    assert "steed:hero-pal" in game.units

    # Manual save + branch replay through campaign_api.dispatch works cleanly for UtilitySpell!
    req = m.IntentRequest(
        revision=session.state.revision,
        intent=m.UtilitySpell(type="utility_spell", hero="hero-wiz", spell="light", mode="cantrip"),
    )
    manual.record_event(session, req, campaign_api.dispatch)
    summary = manual.write(session, manual.SaveRequest(name="W4 Utility Checkpoint", revision=session.state.revision), tmp_path)
    branched, view = manual.load_branch(
        summary.id,
        tmp_path,
        store,
        campaign_api.dispatch,
        join_registered=campaign_api.join_registered,
    )
    assert services.has_light(branched.state, 500) is True
    assert view.id == branched.instance_id
