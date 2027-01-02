"""End-to-end tests for SRD 5.2.1 Staged Barter Cart, Tiered Merchants, Buyback, Attunement, Identify, Boss Loot & Relics.

Rules authority: rules/SRD_CC_v5.2.1.pdf (Equipment pp. 89–103; Magic Items pp. 204–253; see NOTICE).
"""
from __future__ import annotations

import pytest

from adventure import merchants
from adventure.campaign_store import CampaignStore
from campaign_api import dispatch
from campaign_api_models import (
    Attune,
    Barter,
    BarterBuyLine,
    BarterSellLine,
    IdentifyItem,
    IntentRequest,
    UseItem,
)
import campaign_packages
from campaign_player import PlayerCampaignSession, portable_party, project
from models import CharacterDraft, SavedParty
from srd.character import finalize_character


def _start_campaign(tmp_path, *, level: int = 1, gold_gp: int = 500):
    fighter = finalize_character(
        CharacterDraft(name="Alden", species_id="human", background_id="soldier", class_id="fighter", score_method="class_array")
    )
    wizard = finalize_character(
        CharacterDraft(name="Elara", species_id="elf", lineage="high_elf", background_id="sage", class_id="wizard", score_method="class_array")
    )
    cleric = finalize_character(
        CharacterDraft(name="Bram", species_id="dwarf", background_id="acolyte", class_id="cleric", score_method="class_array")
    )
    rogue = finalize_character(
        CharacterDraft(name="Kira", species_id="halfling", size="small", background_id="criminal", class_id="rogue", score_method="class_array")
    )
    for rec, sub in ((fighter, "champion"), (wizard, "evoker"), (cleric, "life_domain"), (rogue, "thief")):
        rec.class_level = level
        rec.subclass = sub if level >= 3 else ""
    saved = SavedParty(
        id="party-barter-test",
        name="Barter Testers",
        members=[fighter, wizard, cleric, rogue],
        money_cp=gold_gp * 100,
        updated_at="2027-01-01T00:00:00Z",
    )
    party = portable_party(saved)
    store = CampaignStore(tmp_path)
    ir, catalog, bindings, _ = campaign_packages.package()
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name=saved.name,
        districts=campaign_packages.registered_districts(),
    )
    return session, fighter.id, wizard.id, cleric.id, rogue.id


def test_hub_merchants_tiered_locks_and_staged_barter_buyback_refresh(tmp_path):
    session, fid, wid, cid, rid = _start_campaign(tmp_path, level=1, gold_gp=800)
    cv = project(session)

    # All 3 specialized Blackmarsh hub merchants are available at the Hub!
    avail_ids = {m.id for m in cv.available_merchants}
    assert {"shop.bmu.dax", "shop.bm.temple", "shop.bm.emporium"}.issubset(avail_ids)
    assert cv.merchant is not None
    assert cv.merchant.party_tier == 1
    assert (cv.merchant.gold_gp or 0) > 0

    # Tier-2 Rare rotating curios are visible in Dax's Emporium with locked_reason at L1!
    dax_view = merchants.project_merchant_view(session.state, session.program, shop_id="shop.bmu.dax")
    assert dax_view is not None
    locked_t2 = next(o for o in dax_view.offers if o.locked_reason and "Tier 2" in o.locked_reason and o.rarity == "rare")
    assert locked_t2.rotating is True

    # Attempting to barter a locked Tier-2 item at L1 fails cleanly!
    with pytest.raises(ValueError, match="Tier 2"):
        dispatch(
            session,
            IntentRequest(
                revision=session.state.revision,
                intent=Barter(
                    type="barter",
                    shop="shop.bmu.dax",
                    buyer_hero=fid,
                    buy=[BarterBuyLine(offer=locked_t2.id, qty=1)],
                ),
            ),
        )

    # Give Fighter an unequipped spare Longsword & +1 Dagger to test simultaneous buy + sell barter
    spare = merchants.acquire_item(session._work.state, session._work.state.party.records[fid], "longsword", qty=1, identified=True)
    magic_sell = merchants.acquire_item(session._work.state, session._work.state.party.records[fid], "dagger_plus1", qty=1, identified=True)
    assert spare.acquired_seq < magic_sell.acquired_seq

    # Pick an unlocked Tier-1 finite-stock rotating curio (Uncommon, stock=3) in Dax's current window
    t1_curio = next(
        o for o in dax_view.offers
        if o.rotating and not o.locked_reason and o.stock == 3 and o.price_gp <= 600
    )

    # Atomic Staged Barter Cart: buy rotating Uncommon curio + Rapier (25 gp)
    # and sell spare Longsword (7 gp) + Dagger +1 (201 gp)
    gold_before = session.state.party.currency_gp
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=Barter(
                type="barter",
                shop="shop.bmu.dax",
                buyer_hero=fid,
                buy=[
                    BarterBuyLine(offer=t1_curio.id, qty=1),
                    BarterBuyLine(offer="rapier", qty=1),
                ],
                sell=[
                    BarterSellLine(hero=fid, item="longsword", qty=1, instance_id=spare.instance_id),
                    BarterSellLine(hero=fid, item="dagger_plus1", qty=1, instance_id=magic_sell.instance_id),
                ],
            ),
        ),
    )
    assert session.state.party.currency_gp == gold_before - (t1_curio.price_gp + 25 - 7 - 201)
    f_rec = session.state.party.records[fid]
    bought_st = next(s for s in f_rec.carried if s.id == t1_curio.item)
    assert bought_st.identified is True  # Shop items pre-identified!
    assert bought_st.acquired_seq > magic_sell.acquired_seq

    # Finite stock decremented on Uncommon rotating curio (3 -> 2), and sold items live in Buyback queue!
    dax_after = merchants.project_merchant_view(session.state, session.program, shop_id="shop.bmu.dax")
    assert dax_after is not None
    curio_offer = next(o for o in dax_after.offers if o.item == t1_curio.item)
    assert curio_offer.stock == 2
    bb_dagger = next(o for o in dax_after.buyback if o.item == "dagger_plus1")
    assert bb_dagger.from_buyback is True and bb_dagger.price_gp == 201

    # Buy back the +1 Dagger from the buyback queue!
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=Barter(
                type="barter",
                shop="shop.bmu.dax",
                buyer_hero=fid,
                buy=[BarterBuyLine(offer=bb_dagger.id, qty=1, from_buyback=True)],
            ),
        ),
    )
    assert any(s.id == "dagger_plus1" for s in session.state.party.records[fid].carried)

    # Finite merchant gold purse protects merchant from going negative when player sells very expensive item
    expensive = merchants.acquire_item(session._work.state, session._work.state.party.records[fid], "plate_plus2", qty=1, identified=True)
    with pytest.raises(ValueError, match="only has"):
        dispatch(
            session,
            IntentRequest(
                revision=session.state.revision,
                intent=Barter(
                    type="barter",
                    shop="shop.bmu.dax",
                    buyer_hero=fid,
                    sell=[BarterSellLine(hero=fid, item="plate_plus2", qty=1, instance_id=expensive.instance_id)],
                ),
            ),
        )

    # Merchant gold, finite stock, and rotating curio window refresh after 3 campaign days (T1 interval)
    rot_day0 = {o.item for o in dax_after.offers if o.rotating}
    session._work.state.elapsed_rounds += 3 * merchants.ROUNDS_PER_DAY
    dax_refreshed = merchants.project_merchant_view(session.state, session.program, shop_id="shop.bmu.dax")
    assert dax_refreshed is not None
    rot_day3 = {o.item for o in dax_refreshed.offers if o.rotating}
    assert rot_day3 != rot_day0
    assert dax_refreshed.gold_gp == dax_refreshed.max_gold_gp
    assert all(
        o.stock == o.max_stock
        for o in dax_refreshed.offers
        if o.max_stock is not None
    )


def test_attune_identify_use_item_boss_loot_and_relic_promotion(tmp_path):
    session, fid, wid, cid, rid = _start_campaign(tmp_path, level=7, gold_gp=5000)

    # Boss encounter drops party-fitted unidentified SRD 5.2.1 magic items!
    notes = merchants.grant_encounter_magic_loot(session._work.state, "encounter.bmgw.0605_planar_fire_breach", recipient_hero=fid)
    assert any("Unidentified Magic" in n for n in notes)
    f_rec = session.state.party.records[fid]
    unid_st = next(s for s in f_rec.carried if not s.identified)
    assert unid_st.identified is False
    from srd.item_registry import get_item
    unid_meta = get_item(unid_st.id)
    assert unid_meta is not None and unid_meta.magic

    # Ensure we also have an attunable unidentified Flame Tongue for strict attunement-before-identify testing
    if not unid_meta.requires_attunement:
        ft_st = merchants.acquire_item(session._work.state, session._work.state.party.records[fid], "flame_tongue_greatsword", qty=1, identified=False)
    else:
        ft_st = unid_st

    # Cannot attune before identifying
    with pytest.raises(ValueError, match="Identify"):
        dispatch(
            session,
            IntentRequest(
                revision=session.state.revision,
                intent=Attune(type="attune", hero=fid, item=ft_st.id, instance_id=ft_st.instance_id),
            ),
        )

    # Wizard casts Identify (method='spell') on Fighter's unidentified magic item!
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=IdentifyItem(
                type="identify_item",
                hero=wid,
                owner_hero=fid,
                item=ft_st.id,
                instance_id=ft_st.instance_id,
                method="spell",
            ),
        ),
    )
    assert next(s for s in session.state.party.records[fid].carried if s.instance_id == ft_st.instance_id).identified is True

    # Now Fighter attunes cleanly & attuned item cannot be sold while attuned!
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=Attune(type="attune", hero=fid, item=ft_st.id, instance_id=ft_st.instance_id),
        ),
    )
    cv = project(session)
    f_eq = next(e for e in cv.equipment if e.id == fid)
    assert f_eq.attuned_count == 1
    assert f_eq.max_attunement_slots == 3
    with pytest.raises(ValueError, match="Unattune"):
        dispatch(
            session,
            IntentRequest(
                revision=session.state.revision,
                intent=Barter(
                    type="barter",
                    shop="shop.bmu.dax",
                    buyer_hero=fid,
                    sell=[BarterSellLine(hero=fid, item=ft_st.id, qty=1, instance_id=ft_st.instance_id)],
                ),
            ),
        )

    # Buy Greater Healing Potion at Temple of Thor & drink out of combat via UseItem!
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=Barter(
                type="barter",
                shop="shop.bm.temple",
                buyer_hero=cid,
                buy=[BarterBuyLine(offer="potion_greater_healing", qty=1)],
            ),
        ),
    )
    session._work.state.party.units[fid].hp = max(1, session._work.state.party.units[fid].hp_max - 20)
    # Regression check: injured hero + Greater Healing Potion projects cleanly into CampaignView.services (Heal intent)
    cv_injured = project(session)
    assert any(
        s.intent.type == "heal" and s.intent.ability == "potion_greater_healing"
        for s in cv_injured.services
    )
    hp_before = session.state.party.units[fid].hp
    dispatch(
        session,
        IntentRequest(
            revision=session.state.revision,
            intent=UseItem(type="use_item", hero=cid, item="potion_greater_healing", target=fid),
        ),
    )
    assert session.state.party.units[fid].hp > hp_before

    # Relic promotion turns legacy Blackmarsh relics into real equippable carried items idempotently
    st1 = merchants.promote_relic_to_carried(session._work.state, "cloak_of_the_tides", fid)
    st2 = merchants.promote_relic_to_carried(session._work.state, "cloak_of_the_tides", fid)
    assert st1 is not None and st2 is not None and st1.instance_id == st2.instance_id


def test_shop_magic_showcase_demo_loads():
    from game import GameSession
    g = GameSession()
    g.place_shop_magic_demo()
    st = g.to_state()
    assert any(u.id == "hero-fighter" for u in st.units)
    assert any(u.id == "troll-1" for u in st.units)
    fighter = g.units["hero-fighter"]
    assert "flame_tongue_toggle" in fighter.granted_abilities
    assert "potion_greater_healing" in fighter.granted_abilities


def test_all_gear_and_registry_items_resolve_to_existing_catalog_icons():
    """Regression test: every baseline gear, starting pack, and registry item resolves to an existing catalog PNG."""
    import gear
    from srd import w7_equipment
    from srd.item_registry import _load_raw

    reg_ids = {item["id"] for item in _load_raw().get("items", ()) if isinstance(item, dict) and "id" in item}
    all_ids = set(gear.ITEM_NAMES) | set(w7_equipment.ITEM_NAMES) | set(gear.WEIGHTS) | reg_ids
    missing: list[tuple[str, str]] = []
    for item_id in sorted(all_ids):
        url = merchants._icon_url(item_id)
        stem = url.rsplit("/", 1)[-1].removesuffix(".png")
        if stem not in merchants._AVAILABLE_ICON_KEYS:
            missing.append((item_id, url))
    assert not missing, f"Items resolving to missing catalog PNGs: {missing[:10]}"
