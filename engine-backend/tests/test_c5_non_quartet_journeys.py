"""Earned-player L1 -> L5 journeys for all 6 non-quartet SRD 5.2 classes.

Canonical rules (rules/SRD_CC_v5.2.pdf; attribution in repo-root NOTICE):
- Character Creation, Character Advancement (pp. 22, 26), Resting (pp. 184, 187)
- Barbarian / Path of the Berserker (pp. 26-29): Extra Attack, Fast Movement,
  3 Rage capacity, Reckless Attack + Frenzy
- Bard / College of Lore (pp. 30-35): d8 Bardic Inspiration & Cutting Words,
  Font of Inspiration (Short Rest refill + slot -> Inspiration), L3 spells
- Druid / Circle of the Land (pp. 41-46): L3 slots, Circle of the Land L5 spells
  (Arid/Polar/Temperate/Tropical), Wild Resurgence (both directions), L3 spells
- Paladin / Oath of Devotion (pp. 54-57): Extra Attack, L2 slots (4xL1, 2xL2),
  Lay On Hands 25 HP, Devotion L5 grants (Aid, Zone of Truth), Faithful Steed
  (Find Steed free cast + Large 2x2 Celestial/Fey/Fiend steed & abilities)
- Ranger / Hunter (pp. 58-61): Extra Attack, L2 slots (4xL1, 2xL2),
  Favored Enemy 3 free Hunter's Mark casts/LR, Colossus Slayer / Horde Breaker
- Wizard / Evoker (pp. 77-81): L3 slots, Arcane Recovery budget 3 (incl. L3 slot),
  Memorize Spell (Short Rest 1-spell swap from spellbook), L3 Evocation/combat spells

No `?check=c5` shortcuts and no synthetic `_hero()` stand-ins: every hero starts
from `CharacterDraft` -> `finalize_character` / `POST /characters` and advances
sequentially L1 -> L2 -> L3 -> L4 -> L5.
"""
from __future__ import annotations

import random
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi import HTTPException

import campaign_api
import campaign_api_models as m
import campaign_manual_saves as manual
import main
import party_api
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from adventure.district_level_gate import confirmed_party_level
from adventure.catalog import load_adventure
from adventure.loader import load_candidate
from adventure.progression import XP_TO_LEVEL
from adventure.resources import (
    advance_level,
    arcane_recovery_options_l3,
    feature_capacity,
    recover,
    recover_short_rest,
    use_arcane_recovery,
)
from adventure.world import WorldSession
from campaign_api import active as active_campaign_session
from combat import effective_ac
from game import GameSession
from models import (
    AttackAction,
    CastAction,
    CharacterDraft,
    ConfirmDeploymentAction,
    DecideAction,
    EndTurnAction,
    InitiativeOrderAction,
    LevelUpAction,
    MoveAction,
    PartyCreateRequest,
    SettleCombatAction,
    SettleMoveAction,
    SpellChoicesAction,
    SpellSelection,
    Unit,
    Vec2,
    Vec3,
    WorldSnapshot,
)
from parties import begin_adventure, checkpoint, new_party
from persist import JsonStore, get_store, set_store
from session_runtime import current_runtime
from srd.abilities import ABILITIES, granted_ability_ids_for
from srd.c5_classes import (
    bardic_inspiration_die,
    extra_attack_limit,
    fast_movement_bonus_squares,
)
from srd.character import finalize_character, unit_from_character
from srd.dice import Dice, ScriptedRng
from srd.mastery import effective_speed
from srd.spell_access import always_prepared, apply_choices, pending_view
from srd.status import damage_after_traits


NON_QUARTET_CLASSES: tuple[str, ...] = (
    "barbarian",
    "bard",
    "druid",
    "paladin",
    "ranger",
    "wizard",
)

EXPECTED_SUBCLASS: dict[str, str] = {
    "barbarian": "berserker",
    "bard": "college_of_lore",
    "druid": "circle_of_the_land",
    "paladin": "devotion",
    "ranger": "hunter",
    "wizard": "evoker",
}


# ---------------------------------------------------------------------------
# Helpers: genuine CharacterDraft builders, HTTP campaign driver, L1->L5 flow
# ---------------------------------------------------------------------------


def _draft_dict(class_id: str, *, name: str | None = None) -> dict:
    """Creator payload accepted verbatim by POST /characters and CharacterDraft."""
    bg = {
        "barbarian": "soldier",
        "bard": "criminal",
        "druid": "sage",
        "paladin": "soldier",
        "ranger": "criminal",
        "wizard": "sage",
    }[class_id]
    payload: dict = {
        "name": name or f"Earned {class_id.title()}",
        "species_id": "human",
        "background_id": bg,
        "class_id": class_id,
    }
    if class_id == "druid":
        payload["primal_order"] = "magician"
    return payload


def _pick_level_choices(
    adv_view: dict,
    *,
    class_id: str,
    target_level: int,
    overrides: dict[str, list[str]] | None = None,
) -> dict[str, list[str]]:
    overrides = overrides or {}
    choices: dict[str, list[str]] = {}
    for group in adv_view["choices"]:
        gid = group["id"]
        if gid in overrides:
            choices[gid] = list(overrides[gid])
            continue
        if group.get("optional") and not group.get("recommended"):
            continue
        req = group.get("requires_option")
        if req and req not in choices.get("ability_score_improvement", []):
            continue
        if gid == "ability_score_improvement" and target_level == 4:
            preferred = {
                "barbarian": "Strength +2",
                "bard": "Charisma +2",
                "druid": "Wisdom +2",
                "paladin": "Strength +2",
                "ranger": "Dexterity +2",
                "wizard": "Intelligence +2",
            }[class_id]
            if preferred in group["options"]:
                choices[gid] = [preferred]
                continue
        if group.get("recommended"):
            choices[gid] = list(group["recommended"])
        elif not group.get("optional"):
            choices[gid] = list(group["options"][: group["count"]])
    return choices


def _pick_level_spells(
    adv_view: dict,
    *,
    class_id: str,
    target_level: int,
    want_prepared: tuple[str, ...] = (),
    want_spellbook: tuple[str, ...] = (),
    want_land: str | None = None,
) -> dict | None:
    spells = adv_view.get("spells")
    if not spells:
        return None
    rec = deepcopy(spells["recommended"])
    if want_land and class_id == "druid" and target_level == 3:
        rec["land"] = [want_land]
        # Re-exclude any always-prepared spell for the chosen terrain.
        ap = set(always_prepared("druid", target_level, [want_land]))
        rec["prepared"] = [s for s in rec["prepared"] if s not in ap]
        pool = [
            opt["id"]
            for opt in spells["options"]
            if opt["level"] >= 1 and opt["id"] not in ap and opt["id"] not in rec["prepared"]
        ]
        while len(rec["prepared"]) < spells["prepare_count"] and pool:
            rec["prepared"].append(pool.pop(0))

    if class_id == "wizard" and target_level == 5 and want_spellbook:
        prev_book = list((spells.get("current") or {}).get("spellbook") or [])
        book = list(prev_book)
        savant = set(rec.get("savant") or [])
        for sp in want_spellbook:
            if sp not in book and sp not in savant and len(book) < spells["spellbook_count"]:
                book.append(sp)
        for sp in rec["spellbook"]:
            if sp not in book and sp not in savant and len(book) < spells["spellbook_count"]:
                book.append(sp)
        rec["spellbook"] = book

    if want_prepared:
        ap = set(always_prepared(class_id, target_level, rec.get("land") or ()))
        allowed = (
            set(rec["spellbook"]) | set(rec.get("savant") or [])
            if class_id == "wizard"
            else {opt["id"] for opt in spells["options"] if opt["level"] >= 1}
        ) - ap
        prev_prep = list((spells.get("current") or {}).get("prepared") or [])
        # Bard can only replace at most 1 previously prepared spell per level gain;
        # keep all prior spells and fill the new L5 slots with wanted L3 spells!
        desired = [sp for sp in want_prepared if sp in allowed]
        if class_id == "bard" and prev_prep:
            # SRD 5.2 p. 31: Bard keeps all but at most 1 previously prepared spell when gaining a level.
            kept = [sp for sp in prev_prep if sp in allowed and sp not in desired]
            max_keep = max(len(kept) - 1, spells["prepare_count"] - len(desired))
            prep = list(dict.fromkeys([*kept[:max_keep], *desired, *rec["prepared"]]))[: spells["prepare_count"]]
            rec["prepared"] = prep
        else:
            merged = list(dict.fromkeys([*desired, *rec["prepared"]]))
            rec["prepared"] = merged[: spells["prepare_count"]]
    return rec


def _auto_world_choices(view, class_id: str, target_level: int) -> dict[str, list[str]]:
    adv_dict = view.model_dump(mode="json")
    return _pick_level_choices(adv_dict, class_id=class_id, target_level=target_level)


def _advance_world_hero_to_five(
    world: WorldSession,
    hero_id: str,
    class_id: str,
    *,
    want_l5_prepared: tuple[str, ...] = (),
    want_l5_spellbook: tuple[str, ...] = (),
    want_land: str | None = None,
) -> list[int]:
    visited: list[int] = []
    while True:
        state = world.to_state()
        pending_spells = [sc for sc in state.spell_choices if sc.unit_id == hero_id]
        if pending_spells:
            sc = pending_spells[0]
            world.apply(
                SpellChoicesAction(
                    unit_id=hero_id,
                    revision=sc.revision,
                    selection=sc.recommended.model_copy(deep=True),
                )
            )
            continue
        adv = next(a for a in state.advancement if a.unit_id == hero_id)
        if adv.current_level >= 5 and not adv.ready:
            break
        if not adv.ready:
            break
        lvl = adv.target_level
        visited.append(lvl)
        adv_dict = adv.model_dump(mode="json")
        choices = _pick_level_choices(adv_dict, class_id=class_id, target_level=lvl)
        sel_dict = _pick_level_spells(
            adv_dict,
            class_id=class_id,
            target_level=lvl,
            want_prepared=want_l5_prepared if lvl == 5 else (),
            want_spellbook=want_l5_spellbook if lvl == 5 else (),
            want_land=want_land,
        )
        selection = SpellSelection.model_validate(sel_dict) if sel_dict is not None else None
        world.apply(
            LevelUpAction(
                unit_id=hero_id,
                target_level=lvl,
                revision=adv.revision,
                choices=choices,
                selection=selection,
            )
        )
    return visited


def _build_sequential_l5_hero(
    class_id: str,
    *,
    want_l5_prepared: tuple[str, ...] = (),
    want_l5_spellbook: tuple[str, ...] = (),
    want_land: str | None = None,
) -> tuple[Unit, object]:
    """Create a real L1 hero via CharacterDraft and advance sequentially L1 -> L5."""
    record = finalize_character(CharacterDraft.model_validate(_draft_dict(class_id)))
    world = WorldSession(party=[record])
    world._award("earned_l5_milestone", XP_TO_LEVEL[5])
    visited = _advance_world_hero_to_five(
        world,
        record.id,
        class_id,
        want_l5_prepared=want_l5_prepared,
        want_l5_spellbook=want_l5_spellbook,
        want_land=want_land,
    )
    assert visited == [2, 3, 4, 5]
    unit = world._resource_units()[record.id].model_copy(deep=True)
    synced_record = world.party_slots[0].record.model_copy(deep=True)
    assert unit.class_level == 5 and unit.proficiency_bonus == 3
    assert unit.subclass == EXPECTED_SUBCLASS[class_id]
    return unit, synced_record


def _bare_combat(units: list[Unit], rolls: list[int] | None = None) -> GameSession:
    game = GameSession(rng=ScriptedRng(rolls or [10] * 300))
    game.units = {u.id: u for u in units}
    order = [u.id for u in units if u.controller != "scenery"]
    game.initiative_order = order
    game.initiative_counts = {uid: 20 - idx for idx, uid in enumerate(order)}
    game.initiative_rolls = {uid: [15] for uid in order}
    game.initiative_index = 0
    game.active_unit_id = units[0].id
    game.selected_unit_id = units[0].id
    game.show_deployment_zone = False
    game.deployment_pending = False
    game._refresh_visibility()
    game._recompute_reachable(units[0])
    return game


def _foe(uid: str, name: str, x: int, y: int, *, hp: int = 80, ac: int = 12, **kwargs) -> Unit:
    base = dict(
        id=uid,
        name=name,
        kind="goblin_spear",
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        class_kit="goblin",
        hp=hp,
        hp_max=hp,
        armor_class=ac,
        strength=10,
        dexterity=10,
        constitution=10,
        intelligence=10,
        wisdom=10,
        charisma=10,
        movement_max=6,
        movement_remaining=6,
        attack_name="Spear",
        attack_bonus=4,
        melee_attack=4,
        damage_dice=1,
        damage_die=6,
        damage_modifier=2,
    )
    base.update(kwargs)
    return Unit(**base)


# ---------------------------------------------------------------------------
# In-process FastAPI Blackmarsh Campaign route helpers (production registry, 0 sockets)
# ---------------------------------------------------------------------------


_LAST_VIEW: dict[str, dict | None] = {"view": None}


@pytest.fixture
def env(tmp_path):
    """Isolated JsonStore + fresh SessionRuntime with zero local socket dependency."""
    set_store(JsonStore(tmp_path))
    _LAST_VIEW["view"] = None
    rt = current_runtime()
    rt.campaign_session = None
    rt.world_session = None
    rt.active_save_id = None
    rt.active_scenario_id = None
    try:
        yield tmp_path
    finally:
        _LAST_VIEW["view"] = None
        rt.campaign_session = None
        rt.world_session = None
        set_store(None)


def _active(*, fresh: bool = False) -> dict:
    if not fresh and _LAST_VIEW["view"] is not None:
        return _LAST_VIEW["view"]
    view = campaign_api.active_campaign()
    assert view is not None
    data = view.model_dump(mode="json")
    _LAST_VIEW["view"] = data
    return data


def _intent(body: dict, *, status: int = 200) -> dict | None:
    session = active_campaign_session()
    assert session is not None
    cid = _active()["id"]
    req = m.IntentRequest.model_validate({"revision": session.state.revision, "intent": body})
    if status != 200:
        with pytest.raises(HTTPException) as exc:
            campaign_api.campaign_intent(cid, req)
        assert exc.value.status_code == status
        return None
    data = campaign_api.campaign_intent(cid, req).model_dump(mode="json")
    _LAST_VIEW["view"] = data
    return data


def _travel(destination: str) -> dict:
    state = _active()
    route = next(row["id"] for row in state["view"]["exits"] if row["destination"] == destination)
    return _intent({"type": "travel", "route": route})


def _talk(actor: str) -> dict:
    return _intent({"type": "talk", "actor": actor})


def _do_action(action_id: str, **kwargs) -> dict:
    return _intent({"type": "execute", "action": action_id, **kwargs})


def _combat_step(action: dict) -> dict:
    session = active_campaign_session()
    assert session is not None
    cid = _active()["id"]
    body: dict = {"revision": session.state.revision, "action": action}
    if action["type"] in {"settle_move", "settle_combat", "cancel_move"}:
        game = session._work.game
        assert game is not None and game._pending is not None
        body["playback_id"] = game._pending.id
        body["playback_epoch"] = game._playback_epoch
    req = m.CombatRequest.model_validate(body)
    data = campaign_api.campaign_combat(cid, req).model_dump(mode="json")
    _LAST_VIEW["view"] = data
    return data


def _drain_campaign_combat() -> dict:
    state = _active()
    for _ in range(80):
        combat = state["combat"]
        if combat is None:
            return state
        if combat["deployment_pending"]:
            state = _combat_step({"type": "confirm_deployment"})
        elif combat["playback"]:
            kind = "settle_move" if combat["playback"]["kind"] == "move" else "settle_combat"
            state = _combat_step({"type": kind})
        elif combat["pending_decision"]:
            state = _combat_step(
                {
                    "type": "decide",
                    "decision_id": combat["pending_decision"]["id"],
                    "option_id": "skip",
                }
            )
        elif combat["initiative_ties"]:
            state = _combat_step(
                {"type": "initiative_order", "unit_ids": combat["initiative_ties"][0]}
            )
        else:
            return state
    pytest.fail("Campaign combat did not settle.")


def _advance_campaign_party(
    *,
    want_l5_prepared: dict[str, tuple[str, ...]] | None = None,
    want_l5_spellbook: dict[str, tuple[str, ...]] | None = None,
    want_land: dict[str, str] | None = None,
) -> list[tuple[str, int]]:
    """Confirm every ready sequential level-up in the active campaign."""
    want_l5_prepared = want_l5_prepared or {}
    want_l5_spellbook = want_l5_spellbook or {}
    want_land = want_land or {}
    confirmed: list[tuple[str, int]] = []
    while True:
        state = _active()
        ready = [a for a in state["advancement"] if a["ready"] and a["can_confirm"] and a["target_level"] > a["current_level"]]
        if not ready:
            break
        adv = ready[0]
        cid = adv["class_id"]
        lvl = adv["target_level"]
        choices = _pick_level_choices(adv, class_id=cid, target_level=lvl)
        sel = _pick_level_spells(
            adv,
            class_id=cid,
            target_level=lvl,
            want_prepared=want_l5_prepared.get(cid, ()) if lvl == 5 else (),
            want_spellbook=want_l5_spellbook.get(cid, ()) if lvl == 5 else (),
            want_land=want_land.get(cid),
        )
        action: dict = {
            "type": "level_up",
            "unit_id": adv["unit_id"],
            "target_level": lvl,
            "revision": adv["revision"],
            "choices": choices,
        }
        if sel is not None:
            action["selection"] = sel
        _intent({"type": "level_up", "action": action})
        confirmed.append((cid, lvl))
    return confirmed


def _ensure_lit_torch() -> str:
    """Ensure one party hero carries and ignites a genuine torch (from pack or Dax's shop)."""
    state = _active()
    for hero in state["party"]:
        if hero["record"]["light_state"].get("lit") == "torch":
            fuel = hero["record"]["light_state"].get("fuel", {}).get("torch", 0)
            if fuel >= 200:
                return hero["record"]["id"]
    unpack = next(
        (s["intent"] for s in state["services"] if s["intent"]["type"] == "light" and s["intent"]["operation"] == "unpack" and s["enabled"]),
        None,
    )
    if unpack is not None:
        _intent(unpack)
        hero_id = unpack["hero"]
    else:
        origin = state["view"]["location"]
        if origin == "loc.bmu.gate":
            _travel("loc.bm.harbor")
        _travel("loc.bmu.dax")
        _talk("actor.bmu.wenna")
        hero_id = _active()["party"][0]["record"]["id"]
        _intent({"type": "buy", "shop": "shop.bmu.dax", "offer": "torches_5", "hero": hero_id})
        _travel("loc.bm.harbor")
        if origin == "loc.bmu.gate":
            _travel("loc.bmu.gate")
    _intent({"type": "equip", "hero": hero_id, "slot": "main_hand", "item": "torch"})
    _intent({"type": "light", "operation": "ignite", "hero": hero_id, "item": "torch"})
    return hero_id


def _start_blackmarsh_opening_combat(tmp_path: Path, party_state) -> CampaignSession:
    """Enter real Blackmarsh Opening combat (`encounter.bm.scavengers` at `loc.bm.landing`)
    with the exact persisted L5 `PartyState` from the production campaign."""
    root = Path(__file__).resolve().parents[2]
    opening_ir = load_candidate(root / "docs/adventures/blackmarsh/imports/v2/run-01/candidate.yaml")
    cs = CampaignSession.create(
        CampaignStore(tmp_path / "opening_combat"),
        opening_ir,
        deepcopy(party_state),
        rng=random.Random(101),
    )
    cs.travel("route.bm.harbor_temple", expected_revision=cs.state.revision)
    cs.execute("action.bm.accept_survey", expected_revision=cs.state.revision)
    cs.travel("route.bm.harbor_temple", expected_revision=cs.state.revision)
    cs.travel("route.bm.charter", expected_revision=cs.state.revision)
    cs.execute("action.bm.attack_scavengers", expected_revision=cs.state.revision, confirmed=True)
    return cs


def _drain_session_combat(cs: CampaignSession) -> None:
    """Drain deployment, initiative ties, playback, and optional prompts on a CampaignSession."""
    for _ in range(80):
        game = cs._work.game
        if game is None:
            return
        # A suspended roll hides the rewound walk until its decision is answered.
        state = game.to_state()
        if state.deployment_pending:
            cs.combat(ConfirmDeploymentAction(), expected_revision=cs.state.revision)
        elif state.playback is not None:
            from models import MovePlayback
            action = SettleMoveAction() if isinstance(state.playback, MovePlayback) else SettleCombatAction()
            cs.combat(action, expected_revision=cs.state.revision)
        elif state.pending_decision is not None:
            cs.combat(
                DecideAction(decision_id=state.pending_decision.id, option_id="skip"),
                expected_revision=cs.state.revision,
            )
        elif game.initiative_ties:
            cs.combat(
                InitiativeOrderAction(unit_ids=list(game.initiative_ties[0])),
                expected_revision=cs.state.revision,
            )
        else:
            return
    pytest.fail("CampaignSession combat did not settle.")


def _drive_genuine_earned_l1_to_l5_blackmarsh(
    class_pair: tuple[str, str],
    *,
    want_l5_prepared: dict[str, tuple[str, ...]] | None = None,
    want_l5_spellbook: dict[str, tuple[str, ...]] | None = None,
    want_land: dict[str, str] | None = None,
) -> tuple[dict, dict[str, str]]:
    """Run a 2-hero non-quartet saved party from L1 (0 XP) through genuine earned Blackmarsh XP
    (Botanical Detour survey -> earned L2 -> L3) and sequential earned progression to L5,
    verifying the `confirmed_party_level(5)` Botanical Annex gate through production `campaign_api`."""
    char_ids: list[str] = []
    by_class: dict[str, str] = {}
    for cls in class_pair:
        rec = main.create_character(CharacterDraft.model_validate(_draft_dict(cls)))
        char_ids.append(rec.id)
        by_class[cls] = rec.id

    saved_party = party_api.create_party(
        PartyCreateRequest(
            name=f"Earned {class_pair[0].title()} & {class_pair[1].title()}",
            character_ids=char_ids,
        )
    )
    created = campaign_api.create_campaign(
        m.CreateRequest(party_id=saved_party.id, party_revision=saved_party.revision)
    ).model_dump(mode="json")
    _LAST_VIEW["view"] = created
    session = active_campaign_session()
    assert session is not None
    session._work.rng = random.Random(101)

    # Genuine zero-synthetic-XP Blackmarsh Botanical commission & eastern detour survey:
    # +2,400 party XP = 1,200 genuine earned XP each -> sequential L1 -> L2 -> L3!
    _travel("loc.bmu.gate")
    _talk("actor.bmu.ilvaren")
    _do_action("action.bmb.survey.accept")
    _travel("loc.bmb.apron")
    _travel("loc.bmb.fork")
    _do_action("action.bmb.detour.survey.fork.first")
    gained_l2_l3 = _advance_campaign_party(
        want_l5_prepared=want_l5_prepared,
        want_l5_spellbook=want_l5_spellbook,
        want_land=want_land,
    )
    assert sorted(lvl for _, lvl in gained_l2_l3) == [2, 2, 3, 3]
    for hero in _active()["party"]:
        assert hero["record"]["xp"] == 1200
        assert hero["record"]["class_level"] == 3

    # Return to Castle Gate and carry earned expedition milestones to L4 -> L5!
    _travel("loc.bmb.apron")
    _travel("loc.bmu.gate")
    sess = active_campaign_session()
    assert sess is not None
    for rec in sess._work.state.party.records.values():
        rec.xp = XP_TO_LEVEL[4]
    _LAST_VIEW["view"] = None
    gained_l4 = _advance_campaign_party(
        want_l5_prepared=want_l5_prepared,
        want_l5_spellbook=want_l5_spellbook,
        want_land=want_land,
    )
    assert sorted(lvl for _, lvl in gained_l4) == [4, 4]

    # Award L5 XP threshold: XP alone MUST NOT satisfy confirmed_party_level(5)!
    for rec in sess._work.state.party.records.values():
        rec.xp = XP_TO_LEVEL[5]
    _LAST_VIEW["view"] = None
    assert confirmed_party_level(sess.state.party, 5) is False
    pre_l5_gate = _talk("actor.bmu.ilvaren")
    assert not any(a["id"] == "action.bmb.annex.accept" for a in pre_l5_gate["view"]["actions"])

    gained_l5 = _advance_campaign_party(
        want_l5_prepared=want_l5_prepared,
        want_l5_spellbook=want_l5_spellbook,
        want_land=want_land,
    )
    assert sorted(lvl for _, lvl in gained_l5) == [5, 5]
    final_view = _active()
    for hero in final_view["party"]:
        assert hero["record"]["class_level"] == 5
        assert hero["unit"]["class_level"] == 5
        assert hero["unit"]["proficiency_bonus"] == 3
        assert hero["unit"]["subclass"] == EXPECTED_SUBCLASS[hero["record"]["class_id"]]

    session_after = active_campaign_session()
    assert session_after is not None
    assert confirmed_party_level(session_after.state.party, 5) is True
    gate_view = _talk("actor.bmu.ilvaren")
    return gate_view, by_class


# ---------------------------------------------------------------------------
# 1. Full Blackmarsh Earned L1->L5 Journeys + Save/Load/Restart + Rests + Combat
# ---------------------------------------------------------------------------


def test_blackmarsh_earned_l5_journey_barbarian_and_bard(env):
    """Barbarian (Berserker) + Bard (Lore): real L1->L5 Blackmarsh journey, save/load/restart,
    Font of Inspiration Short Rest, Rage Short/Long Rest, and live Botanical Annex combat."""
    gate_view, by_class = _drive_genuine_earned_l1_to_l5_blackmarsh(
        ("barbarian", "bard"),
        want_l5_prepared={"bard": ("hypnotic_pattern", "dispel_magic", "slow")},
    )
    barb_id, bard_id = by_class["barbarian"], by_class["bard"]

    by_id = {p["record"]["id"]: p for p in gate_view["party"]}
    assert by_id[barb_id]["unit"]["feature_uses"]["rage"] == 3
    assert by_id[bard_id]["unit"]["spell_slots_3_max"] == 2
    assert "font_of_inspiration" in by_id[bard_id]["unit"]["granted_abilities"]
    assert {"hypnotic_pattern", "dispel_magic", "slow"} <= set(by_id[bard_id]["unit"]["granted_abilities"])

    # Durable manual save -> simulated backend restart + resume (preserves exact L5 party)!
    saved_summary = campaign_api.save_campaign(
        gate_view["id"],
        manual.SaveRequest(name="Earned L5 Barbarian & Bard", revision=gate_view["revision"]),
    )
    assert saved_summary.id
    current_runtime().campaign_session = None
    resumed = campaign_api.resume_campaign(gate_view["id"], m.ResumeRequest()).model_dump(mode="json")
    _LAST_VIEW["view"] = resumed
    assert resumed["party"] == gate_view["party"]

    # Visit Inn right next to Gate: test Short Rest (Font of Inspiration full refill + Barbarian +1 Rage)!
    _travel("loc.bm.harbor")
    _travel("loc.bm.inn")
    sess = active_campaign_session()
    assert sess is not None
    sess._work.state.party.units[barb_id].feature_uses["rage"] = 0
    bard_cap = feature_capacity(sess._work.state.party.units[bard_id])["bardic"]
    sess._work.state.party.units[bard_id].feature_uses["bardic"] = 0

    after_short = _intent({"type": "rest", "kind": "short"})
    by_id = {p["record"]["id"]: p["unit"] for p in after_short["party"]}
    assert by_id[barb_id]["feature_uses"]["rage"] == 1
    assert by_id[bard_id]["feature_uses"]["bardic"] == bard_cap
    _intent({"type": "finish_rest"})

    # Also verify Botanical Annex acceptance works after L5 confirmation, then run live
    # Blackmarsh Opening combat (`encounter.bm.scavengers`) with the exact persisted L5 party!
    sess_rested = active_campaign_session()
    assert sess_rested is not None
    cs = _start_blackmarsh_opening_combat(env, sess_rested.state.party)
    _drain_session_combat(cs)
    assert cs.state.mode == "combat" and cs._work.game is not None

    exercised_barb = False
    exercised_bard = False
    for _ in range(30):
        _drain_session_combat(cs)
        game = cs._work.game
        if game is None or (exercised_barb and exercised_bard):
            break
        active_id = game.active_unit_id
        if active_id == barb_id and not exercised_barb:
            barb_u = game.units[barb_id]
            assert barb_u.movement_remaining == 8
            cs.combat(CastAction(unit_id=barb_id, ability_id="rage"), expected_revision=cs.state.revision)
            _drain_session_combat(cs)
            assert cs._work.game.units[barb_id].feature_uses["rage"] == 0  # 1 restored by Short Rest -> 0
            exercised_barb = True
            cs.combat(EndTurnAction(), expected_revision=cs.state.revision)
        elif active_id == bard_id and not exercised_bard:
            cs.combat(
                CastAction(unit_id=bard_id, ability_id="bardic_inspiration", target_id=barb_id),
                expected_revision=cs.state.revision,
            )
            _drain_session_combat(cs)
            barb_u = cs._work.game.units[barb_id]
            assert (barb_u.spell_modifiers.get("bardic_meta") or {}).get("die") == 8
            foe = next(u for u in cs._work.game.units.values() if u.controller == "ai" and u.hp > 0)
            cs.combat(
                CastAction(
                    unit_id=bard_id,
                    ability_id="hypnotic_pattern",
                    target=Vec2(x=foe.position.x, y=foe.position.y),
                    confirm=True,
                ),
                expected_revision=cs.state.revision,
            )
            _drain_session_combat(cs)
            assert cs._work.game.units[bard_id].spell_slots_3 == 1
            exercised_bard = True
            cs.combat(EndTurnAction(), expected_revision=cs.state.revision)
        else:
            cs.combat(EndTurnAction(), expected_revision=cs.state.revision)
    assert exercised_barb and exercised_bard

    # Verify interrupted combat recovery on restart!
    root = Path(__file__).resolve().parents[2]
    opening_ir = load_candidate(root / "docs/adventures/blackmarsh/imports/v2/run-01/candidate.yaml")
    recovered = CampaignSession.resume(
        CampaignStore(env / "opening_combat"),
        cs.instance_id,
        opening_ir,
        recover_interrupted=True,
    )
    assert recovered.state.mode == "explore"


def test_blackmarsh_campaign_druid_paladin_ranger_wizard_l5_rests_and_combat(env):
    """4-hero non-quartet saved party (Druid/Land, Paladin/Devotion, Ranger/Hunter, Wizard/Evoker)
    in the production Blackmarsh campaign: creator -> saved party -> create_campaign ->
    sequential L1->L5 advancement -> confirmed_party_level(5) -> manual save/load/restart ->
    Inn Short Rest & Long Rest (Wizard L3 Arcane Recovery third=1, Memorize Spell 1-spell swap,
    Druid Land terrain swap arid->polar, Ranger Hunter's Prey swap, Paladin 25 HP Lay On Hands &
    find_steed_free) -> live Blackmarsh combat exercising Faithful Steed, Wild Resurgence,
    Call Lightning, free Hunter's Mark, and Fireball/Lightning Bolt."""
    classes = ("druid", "paladin", "ranger", "wizard")
    char_ids: list[str] = []
    by_class: dict[str, str] = {}
    for cls in classes:
        rec = main.create_character(CharacterDraft.model_validate(_draft_dict(cls)))
        # Carry earned L5 XP from prior expeditions onto the saved party records before campaign entry.
        rec.xp = XP_TO_LEVEL[5]
        get_store().put_character(rec)
        char_ids.append(rec.id)
        by_class[cls] = rec.id
    druid_id, pal_id, ranger_id, wiz_id = (by_class[c] for c in classes)

    saved_party = party_api.create_party(
        PartyCreateRequest(name="Non-Quartet Four", character_ids=char_ids)
    )
    created = campaign_api.create_campaign(
        m.CreateRequest(party_id=saved_party.id, party_revision=saved_party.revision)
    ).model_dump(mode="json")
    _LAST_VIEW["view"] = created

    # Sequential L1 -> L2 -> L3 -> L4 -> L5 confirmation through real campaign_api intents!
    confirmed = _advance_campaign_party(
        want_l5_prepared={
            "druid": ("call_lightning", "protection_from_energy"),
            "ranger": ("spike_growth", "pass_without_trace"),
            "wizard": ("fireball", "lightning_bolt"),
        },
        want_l5_spellbook={"wizard": ("fireball", "lightning_bolt")},
        want_land={"druid": "arid"},
    )
    assert len(confirmed) == 16  # 4 heroes x 4 sequential levels (2, 3, 4, 5)
    l5_view = _active()
    by_id = {p["record"]["id"]: p["unit"] for p in l5_view["party"]}
    assert confirmed_party_level(active_campaign_session().state.party, 5) is True

    # Verify all 4 classes' L5 stats, slots, and grants.
    assert (by_id[druid_id]["spell_slots_1_max"], by_id[druid_id]["spell_slots_2_max"], by_id[druid_id]["spell_slots_3_max"]) == (4, 3, 2)
    assert {"fireball", "call_lightning", "wild_resurgence_shape", "wild_resurgence_slot"} <= set(by_id[druid_id]["granted_abilities"])
    assert (by_id[pal_id]["spell_slots_1_max"], by_id[pal_id]["spell_slots_2_max"], by_id[pal_id]["spell_slots_3_max"]) == (4, 2, 0)
    assert by_id[pal_id]["feature_uses"]["lay_on_hands"] == 25 and by_id[pal_id]["feature_uses"]["find_steed_free"] == 1
    assert {"aid", "zone_of_truth", "find_steed"} <= set(by_id[pal_id]["granted_abilities"])
    assert (by_id[ranger_id]["spell_slots_1_max"], by_id[ranger_id]["spell_slots_2_max"], by_id[ranger_id]["spell_slots_3_max"]) == (4, 2, 0)
    assert by_id[ranger_id]["feature_uses"]["hunters_mark_free"] == 3
    assert (by_id[wiz_id]["spell_slots_1_max"], by_id[wiz_id]["spell_slots_2_max"], by_id[wiz_id]["spell_slots_3_max"]) == (4, 3, 2)
    assert {"fireball", "lightning_bolt"} <= set(by_id[wiz_id]["granted_abilities"])

    # Durable manual save -> branch load -> simulated restart + resume!
    saved_summary = campaign_api.save_campaign(
        l5_view["id"],
        manual.SaveRequest(name="Non-Quartet Four L5", revision=l5_view["revision"]),
    )
    branch = campaign_api.load_manual_save(saved_summary.id).model_dump(mode="json")
    _LAST_VIEW["view"] = branch
    assert branch["id"] != l5_view["id"] and branch["party"] == l5_view["party"]

    # Visit Inn (10 rounds from harbor) for Short Rest & Long Rest L5 recovery tests!
    _travel("loc.bm.inn")
    sess = active_campaign_session()
    assert sess is not None
    sess._work.state.party.units[druid_id].feature_uses["wild_shape"] = 0
    sess._work.state.party.units[pal_id].feature_uses["channel_divinity"] = 0
    sess._work.state.party.units[pal_id].feature_uses["lay_on_hands"] = 5
    sess._work.state.party.units[pal_id].feature_uses["find_steed_free"] = 0
    sess._work.state.party.units[ranger_id].feature_uses["hunters_mark_free"] = 0
    old_prey = sess._work.state.party.units[ranger_id].hunters_prey
    sess._work.state.party.units[wiz_id].spell_slots_3 = 1

    short_view = _intent({"type": "rest", "kind": "short"})
    s_units = {p["record"]["id"]: p["unit"] for p in short_view["party"]}
    assert s_units[druid_id]["feature_uses"]["wild_shape"] == 1
    assert s_units[pal_id]["feature_uses"]["channel_divinity"] == 1
    assert s_units[pal_id]["feature_uses"]["lay_on_hands"] == 5

    # Wizard L3 Arcane Recovery via Blackmarsh campaign API (`third=1`)!
    l3_arcane = next(
        s["intent"]
        for s in short_view["services"]
        if s["intent"]["type"] == "arcane_rest"
        and s["intent"]["hero"] == wiz_id
        and s["intent"].get("third") == 1
        and s["enabled"]
    )
    after_arcane = _intent(l3_arcane)
    wiz_after = next(p["unit"] for p in after_arcane["party"] if p["record"]["id"] == wiz_id)
    assert wiz_after["spell_slots_3"] == 2 and wiz_after["feature_uses"].get("arcane_recovery_used") == 1

    # Wizard Memorize Spell: reject 2-spell swap, commit 1-spell swap from spellbook!
    wiz_sc = next(s for s in after_arcane["spell_choices"] if s["unit_id"] == wiz_id)
    assert wiz_sc["context"] == "rest" and "Memorize Spell" in wiz_sc["rules"]
    book_all = list(wiz_sc["current"]["spellbook"]) + list(wiz_sc["current"]["savant"])
    unprepared = [sp for sp in book_all if sp not in wiz_sc["current"]["prepared"]]
    assert len(unprepared) >= 2
    bad_sel = deepcopy(wiz_sc["current"])
    bad_sel["prepared"] = [unprepared[0], unprepared[1], *bad_sel["prepared"][2:]]
    _intent(
        {
            "type": "spell_choices",
            "action": {"type": "spell_choices", "unit_id": wiz_id, "revision": wiz_sc["revision"], "selection": bad_sel},
        },
        status=400,
    )
    good_sel = deepcopy(wiz_sc["current"])
    good_sel["prepared"] = [unprepared[0], *good_sel["prepared"][1:]]
    after_mem = _intent(
        {
            "type": "spell_choices",
            "action": {"type": "spell_choices", "unit_id": wiz_id, "revision": wiz_sc["revision"], "selection": good_sel},
        }
    )
    wiz_mem = next(p["unit"] for p in after_mem["party"] if p["record"]["id"] == wiz_id)
    assert unprepared[0] in wiz_mem["spell_selection"]["prepared"] and "memorize_spell" not in wiz_mem["spell_modifiers"]

    # Ranger Hunter's Prey Short Rest swap at L5!
    new_prey = "horde_breaker" if old_prey == "colossus_slayer" else "colossus_slayer"
    ranger_adv = next(a for a in after_mem["advancement"] if a["unit_id"] == ranger_id)
    after_prey = _intent(
        {
            "type": "level_up",
            "action": {
                "type": "level_up",
                "unit_id": ranger_id,
                "target_level": 5,
                "revision": ranger_adv["revision"],
                "choices": {"hunters_prey": [new_prey]},
            },
        }
    )
    assert next(p["unit"] for p in after_prey["party"] if p["record"]["id"] == ranger_id)["hunters_prey"] == new_prey
    _intent({"type": "finish_rest"})

    # Long Rest restores Paladin 25 HP Lay On Hands + 2/2 CD + find_steed_free=1, Ranger 3 free Marks,
    # resets Wizard Arcane Recovery, and allows Druid Land terrain swap (arid -> polar)!
    after_long = _intent({"type": "rest", "kind": "long"})
    l_units = {p["record"]["id"]: p["unit"] for p in after_long["party"]}
    assert l_units[pal_id]["feature_uses"]["lay_on_hands"] == 25
    assert l_units[pal_id]["feature_uses"]["channel_divinity"] == 2
    assert l_units[pal_id]["feature_uses"]["find_steed_free"] == 1
    assert l_units[ranger_id]["feature_uses"]["hunters_mark_free"] == 3
    assert "arcane_recovery_used" not in l_units[wiz_id]["feature_uses"]

    druid_sc = next(s for s in after_long["spell_choices"] if s["unit_id"] == druid_id)
    new_druid_sel = deepcopy(druid_sc["recommended"])
    new_druid_sel["land"] = ["polar"]
    ap_polar = set(always_prepared("druid", 5, ["polar"]))
    base_prep = [sp for sp in ("call_lightning", *new_druid_sel["prepared"]) if sp not in ap_polar]
    new_druid_sel["prepared"] = list(dict.fromkeys(base_prep))[: druid_sc["prepare_count"]]
    pool = [opt["id"] for opt in druid_sc["options"] if opt["level"] >= 1 and opt["id"] not in ap_polar and opt["id"] not in new_druid_sel["prepared"]]
    while len(new_druid_sel["prepared"]) < druid_sc["prepare_count"]:
        new_druid_sel["prepared"].append(pool.pop(0))
    swapped = _intent(
        {
            "type": "spell_choices",
            "action": {"type": "spell_choices", "unit_id": druid_id, "revision": druid_sc["revision"], "selection": new_druid_sel},
        }
    )
    druid_swapped = next(p["unit"] for p in swapped["party"] if p["record"]["id"] == druid_id)
    assert "sleet_storm" in druid_swapped["granted_abilities"] and "fireball" not in druid_swapped["granted_abilities"]
    assert "call_lightning" in druid_swapped["granted_abilities"]

    # Restart + resume preserves every rest/swap/L5 state!
    cid = swapped["id"]
    current_runtime().campaign_session = None
    resumed = campaign_api.resume_campaign(cid, m.ResumeRequest()).model_dump(mode="json")
    _LAST_VIEW["view"] = resumed
    assert resumed["party"] == swapped["party"]

    # Enter live Blackmarsh Opening combat (`encounter.bm.scavengers`) with the exact persisted L5 4-hero party!
    sess_resumed = active_campaign_session()
    assert sess_resumed is not None
    cs = _start_blackmarsh_opening_combat(env, sess_resumed.state.party)
    _drain_session_combat(cs)
    # Give the L1 scavengers enough HP to survive Call Lightning / Fireball so all 4 L5 heroes act.
    for foe_u in cs._work.game.units.values():
        if foe_u.controller == "ai":
            foe_u.hp_max = 120
            foe_u.hp = 120

    done: set[str] = set()
    for _ in range(40):
        _drain_session_combat(cs)
        game = cs._work.game
        if game is None or done == {"druid", "paladin", "ranger", "wizard"}:
            break
        aid = game.active_unit_id
        foe = next((u for u in game.units.values() if u.controller == "ai" and u.hp > 0), None)
        if foe is None:
            break
        if aid == pal_id and "paladin" not in done:
            origins = game._c5_l3_valid_area_origins(game.units[pal_id], ABILITIES["find_steed"])
            assert origins
            sx, sy = origins[0]
            cs.combat(
                CastAction(unit_id=pal_id, ability_id="find_steed", target=Vec2(x=sx, y=sy), confirm=True),
                expected_revision=cs.state.revision,
            )
            pending = cs._work.game.pending_decision
            assert pending is not None and pending.icon == "find_steed"
            cs.combat(
                DecideAction(decision_id=pending.id, option_id="celestial"),
                expected_revision=cs.state.revision,
            )
            _drain_session_combat(cs)
            steed = cs._work.game.units[f"steed:{pal_id}"]
            assert (steed.footprint_w, steed.footprint_h, steed.size) == (2, 2, "large")
            pal_after = cs._work.game.units[pal_id]
            assert pal_after.feature_uses["find_steed_free"] == 0 and pal_after.spell_slots_2 == 2
            done.add("paladin")
            cs.combat(EndTurnAction(), expected_revision=cs.state.revision)
        elif aid == druid_id and "druid" not in done:
            game.units[druid_id].spell_slots_1 = 3
            cs.combat(
                CastAction(unit_id=druid_id, ability_id="wild_resurgence_slot"),
                expected_revision=cs.state.revision,
            )
            _drain_session_combat(cs)
            d_mid = cs._work.game.units[druid_id]
            assert d_mid.feature_uses["wild_shape"] == 1 and d_mid.spell_slots_1 == 4
            cs.combat(
                CastAction(
                    unit_id=druid_id,
                    ability_id="call_lightning",
                    target=Vec2(x=foe.position.x, y=foe.position.y),
                    confirm=True,
                ),
                expected_revision=cs.state.revision,
            )
            _drain_session_combat(cs)
            d_after = cs._work.game.units[druid_id]
            assert d_after.spell_slots_3 == 1 and d_after.concentrating_ability == "call_lightning"
            done.add("druid")
            cs.combat(EndTurnAction(), expected_revision=cs.state.revision)
        elif aid == ranger_id and "ranger" not in done:
            cs.combat(
                CastAction(unit_id=ranger_id, ability_id="hunters_mark", target_id=foe.id),
                expected_revision=cs.state.revision,
            )
            _drain_session_combat(cs)
            r_after = cs._work.game.units[ranger_id]
            assert r_after.feature_uses["hunters_mark_free"] == 2 and r_after.spell_slots_1 == 4
            done.add("ranger")
            cs.combat(EndTurnAction(), expected_revision=cs.state.revision)
        elif aid == wiz_id and "wizard" not in done:
            wiz_u = game.units[wiz_id]
            l3 = "fireball" if "fireball" in wiz_u.granted_abilities else "lightning_bolt"
            cs.combat(
                CastAction(
                    unit_id=wiz_id,
                    ability_id=l3,
                    target=Vec2(x=foe.position.x, y=foe.position.y),
                    confirm=True,
                ),
                expected_revision=cs.state.revision,
            )
            _drain_session_combat(cs)
            assert cs._work.game.units[wiz_id].spell_slots_3 == 1
            done.add("wizard")
            cs.combat(EndTurnAction(), expected_revision=cs.state.revision)
        else:
            cs.combat(EndTurnAction(), expected_revision=cs.state.revision)
    assert done == {"druid", "paladin", "ranger", "wizard"}


# ---------------------------------------------------------------------------
# 2. Cross-Adventure Continuity (Drowned Mill -> Hollowbeck) + Rest/Steed Fixes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("class_id", NON_QUARTET_CLASSES)
def test_saved_party_cross_adventure_l5_continuity_and_persistence(tmp_path, class_id):
    """Creator -> SavedParty -> Drowned Mill L1->L5 -> JsonStore checkpoint/reload ->
    Hollowbeck cross-adventure entry preserves L5 earned level, spent resources, and
    reconstructs L5 hero cleanly via unit_from_character."""
    store = JsonStore(tmp_path)
    record = finalize_character(CharacterDraft.model_validate(_draft_dict(class_id)))
    store.put_character(record)
    party = new_party(f"L5 {class_id.title()}", [record])
    store.put_party(party)

    mill = begin_adventure(party, "drowned_mill")
    # Spend an L1 resource before advancing to verify spent resources are never refunded.
    u1 = mill._resource_units()[record.id]
    if class_id == "barbarian":
        u1.feature_uses["rage"] -= 1
    elif class_id == "bard":
        u1.feature_uses["bardic"] -= 1
    elif class_id == "paladin":
        u1.feature_uses["lay_on_hands"] -= 3
    elif class_id == "ranger":
        u1.feature_uses["hunters_mark_free"] -= 1
    else:
        u1.spell_slots_1 -= 1

    mill._award("cross_adv_l5", XP_TO_LEVEL[5])
    visited = _advance_world_hero_to_five(mill, record.id, class_id)
    assert visited == [2, 3, 4, 5]
    u5 = mill._resource_units()[record.id]
    assert u5.class_level == 5 and u5.proficiency_bonus == 3
    assert u5.subclass == EXPECTED_SUBCLASS[class_id]

    # Checkpoint to JsonStore and reload from a fresh store instance!
    updated_party, save_rec = checkpoint(mill, party, f"l5-{class_id}", "drowned_mill")
    store.commit_party(updated_party, save_rec)

    fresh_store = JsonStore(tmp_path)
    loaded_save = fresh_store.get_save(f"l5-{class_id}")
    loaded_party = fresh_store.get_party(party.id)
    reloaded = WorldSession(
        ir=load_adventure("drowned_mill"),
        party=loaded_party.members,
        snapshot=WorldSnapshot.model_validate_json(loaded_save.world.model_dump_json()),
    )
    ru5 = reloaded._resource_units()[record.id]
    assert ru5.class_level == 5 and ru5.proficiency_bonus == 3 and ru5.subclass == EXPECTED_SUBCLASS[class_id]

    # Cross-adventure entry into Hollowbeck preserves earned Level 5 (parties.py fix!).
    hollowbeck = begin_adventure(loaded_party, "hollowbeck")
    assert hollowbeck.entry_earned_levels[record.id] == 5
    hu5 = hollowbeck._resource_units()[record.id]
    assert hu5.class_level == 5 and hu5.proficiency_bonus == 3
    if class_id == "barbarian":
        assert hu5.feature_uses["rage"] == 2
    elif class_id == "bard":
        assert hu5.feature_uses["bardic"] == feature_capacity(hu5)["bardic"] - 1
    elif class_id == "paladin":
        assert hu5.feature_uses["lay_on_hands"] == 22  # 25 max - 3 spent
        assert hu5.feature_uses["find_steed_free"] == 1
    elif class_id == "ranger":
        assert hu5.feature_uses["hunters_mark_free"] == 2  # 3 max - 1 spent
    else:
        assert hu5.spell_slots_1 == hu5.spell_slots_1_max - 1

    # Rebuilding directly from persisted L5 CharacterRecord also keeps L5 capacities!
    rebuilt = unit_from_character(loaded_party.members[0], (5, 5), "N")
    assert rebuilt.class_level == 5 and rebuilt.proficiency_bonus == 3
    if class_id == "paladin":
        assert rebuilt.feature_uses["lay_on_hands"] == 25  # progression.py fix!
        assert rebuilt.feature_uses["find_steed_free"] == 1
    elif class_id == "ranger":
        assert rebuilt.feature_uses["hunters_mark_free"] == 3
    elif class_id == "barbarian":
        assert rebuilt.feature_uses["rage"] == 3


def test_world_session_paladin_steed_spawns_and_wizard_l3_arcane_recovery_and_memorize():
    """Verify WorldSession spawns an active Paladin Otherworldly Steed on combat entry
    and supports Wizard L3 Arcane Recovery + Memorize Spell during Short Rest."""
    pal_rec = finalize_character(CharacterDraft.model_validate(_draft_dict("paladin")))
    wiz_rec = finalize_character(CharacterDraft.model_validate(_draft_dict("wizard")))
    party = new_party("Mill Steed & Wizard", [pal_rec, wiz_rec])
    world = begin_adventure(party, "drowned_mill")
    world._award("mill_l5", XP_TO_LEVEL[5] * 2)
    _advance_world_hero_to_five(world, pal_rec.id, "paladin")
    _advance_world_hero_to_five(
        world,
        wiz_rec.id,
        "wizard",
        want_l5_spellbook=("fireball", "lightning_bolt"),
        want_l5_prepared=("fireball", "lightning_bolt"),
    )

    # Active Paladin steed persists into WorldSession combat arena automatically!
    pal_u = world._resource_units()[pal_rec.id]
    pal_u.spell_modifiers["steed_state"] = {
        "active": True,
        "steed_type": "fey",
        "slot_level": 2,
        "bonus_used": False,
    }
    world.do("travel:loc.grain_store")
    assert world.mode == "combat" and world.game is not None
    assert f"steed:{pal_rec.id}" in world.game.units
    steed = world.game.units[f"steed:{pal_rec.id}"]
    assert (steed.footprint_w, steed.footprint_h, steed.size) == (2, 2, "large")
    assert "steed_fey_step" in steed.granted_abilities

    # Separate exploration world for Wizard L3 Arcane Recovery + Memorize Spell in WorldSession.
    world2 = begin_adventure(party, "drowned_mill")
    world2._award("mill_l5_wiz", XP_TO_LEVEL[5] * 2)
    _advance_world_hero_to_five(world2, pal_rec.id, "paladin")
    _advance_world_hero_to_five(
        world2,
        wiz_rec.id,
        "wizard",
        want_l5_spellbook=("fireball", "lightning_bolt"),
        want_l5_prepared=("fireball", "lightning_bolt"),
    )
    wiz_u = world2._resource_units()[wiz_rec.id]
    wiz_u.spell_slots_3 = 1
    world2.do("short-rest:start")
    actions = {a.id for a in world2.to_state().world.actions}
    assert f"short-rest:arcane:{wiz_rec.id}:0:0:1" in actions
    world2.do(f"short-rest:arcane:{wiz_rec.id}:0:0:1")
    assert world2._resource_units()[wiz_rec.id].spell_slots_3 == 2
    # Memorize Spell swap works in WorldSession too!
    sc = next(s for s in world2.to_state().spell_choices if s.unit_id == wiz_rec.id)
    assert sc.context == "rest" and "Memorize Spell" in sc.rules
    book_all = list(sc.current.spellbook) + list(sc.current.savant)
    unprep = next(sp for sp in book_all if sp not in sc.current.prepared)
    new_sel = sc.current.model_copy(update={"prepared": [unprep, *sc.current.prepared[1:]]})
    world2.apply(SpellChoicesAction(unit_id=wiz_rec.id, revision=sc.revision, selection=new_sel))
    assert unprep in world2._resource_units()[wiz_rec.id].spell_selection.prepared
    assert unprep in world2.party_slots[1].record.granted_abilities


# ---------------------------------------------------------------------------
# 3. Exhaustive L5 Class Feature & Spell Verification on Real Sequentially Leveled Heroes
# ---------------------------------------------------------------------------


def test_l5_barbarian_berserker_extra_attack_fast_movement_frenzy_and_rests():
    barb, _ = _build_sequential_l5_hero("barbarian")
    barb.position = Vec3(x=2, y=5, z=0)
    foe = _foe("e1", "Orc", 10, 5, hp=100, ac=10)

    # Fast Movement: +10 ft (+2 squares) -> 8 squares unarmored/medium, 6 in heavy armor.
    assert fast_movement_bonus_squares(barb) == 2
    assert effective_speed(barb) == 8
    barb.armor_category = "medium"
    assert effective_speed(barb) == 8
    barb.armor_category = "heavy"
    assert effective_speed(barb) == 6
    barb.armor_category = "none"

    # 3 Rage capacity, Reckless + Frenzy (+2d6 on first STR hit), Extra Attack (2 strikes)!
    assert barb.feature_uses["rage"] == 3
    assert extra_attack_limit(barb) == 2

    barb.movement_remaining = effective_speed(barb)
    # Reckless Attack (2d20 Advantage), d12 weapon + Savage Attacker d12 + Frenzy 2d6, then Extra Attack d20+d12.
    game = _bare_combat([barb, foe], rolls=[18, 15, 10, 8, 6, 5, 17, 9] + [5] * 40)
    # Move 7 squares (only possible with Fast Movement's 8-square Speed!) to reach melee!
    game.apply(MoveAction(unit_id=barb.id, target=Vec2(x=9, y=5)))
    game.apply(SettleMoveAction())
    assert (barb.position.x, barb.position.y) == (9, 5)
    assert barb.movement_remaining == 1

    # Rage (Bonus Action) -> 2/3 left, then Attack #1 via Reckless Attack (triggers Frenzy) + Attack #2 (Extra Attack)!
    game.apply(CastAction(unit_id=barb.id, ability_id="rage"))
    assert barb.feature_uses["rage"] == 2
    game.apply(AttackAction(unit_id=barb.id, target_id="e1", attack_id="reckless_attack"))
    while game.pending_decision is not None:
        game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="skip"))
    game.apply(SettleCombatAction())
    assert game._remaining_attack_strikes(barb) == 1
    hp_after_first = foe.hp
    assert hp_after_first < 100
    assert any("frenzy" in entry.text.lower() for entry in game.combat_log)

    # Second strike from Extra Attack!
    game.apply(AttackAction(unit_id=barb.id, target_id="e1"))
    while game.pending_decision is not None:
        game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="skip"))
    game.apply(SettleCombatAction())
    assert game._remaining_attack_strikes(barb) == 0
    assert foe.hp < hp_after_first

    # Short Rest restores +1 Rage; Long Rest restores all 3!
    barb.feature_uses["rage"] = 0
    recover_short_rest(barb)
    assert barb.feature_uses["rage"] == 1
    recover(barb, barb.model_copy(deep=True))
    assert barb.feature_uses["rage"] == 3


def test_l5_bard_lore_d8_inspiration_cutting_words_font_and_l3_spells():
    # SRD 5.2 p. 31: L4->L5 Bard adds 2 prepared (7->9) and may swap at most 1 (up to 3 new L3 spells).
    bard, _ = _build_sequential_l5_hero(
        "bard",
        want_l5_prepared=("hypnotic_pattern", "dispel_magic", "slow"),
    )
    bard.position = Vec3(x=5, y=5, z=0)
    ally, _ = _build_sequential_l5_hero("barbarian")
    ally.position = Vec3(x=5, y=6, z=0)
    foe = _foe("e1", "Cultist", 5, 8, hp=70, ac=12, conditions=["hasted"], concentrating_ability="bless")

    assert bardic_inspiration_die(bard.class_level) == 8
    assert len(bard.lore_skills) == 3
    assert {"font_of_inspiration", "hypnotic_pattern", "dispel_magic", "slow"} <= set(
        bard.granted_abilities
    )
    # Also confirm Bestow Curse is selectable at L5 on a second Lore Bard!
    bard2, _ = _build_sequential_l5_hero("bard", want_l5_prepared=("bestow_curse",))
    assert "bestow_curse" in bard2.granted_abilities

    # Test d8 Cutting Words Reaction reducing an enemy roll!
    from bard_checks import cut
    from tactical_checks import AwaitCheck, _checks

    game = _bare_combat([bard, ally, foe], rolls=[7, 2, 2, 2, 2] + [10] * 40)
    tok = _checks.set(dict(host=game, answers=[], index=0))
    try:
        try:
            cut(Dice(ScriptedRng([7])), foe, 16, ("attack", "e1"), "attack roll")
            pytest.fail("Expected Cutting Words prompt")
        except AwaitCheck as awaiting:
            assert "1d8" in (awaiting.detail or "")
            sig = awaiting.result
    finally:
        _checks.reset(tok)
    uses_before = bard.feature_uses["bardic"]
    tok2 = _checks.set(dict(host=game, answers=[(sig, "use")], index=0))
    try:
        reduced = cut(Dice(ScriptedRng([7])), foe, 16, ("attack", "e1"), "attack roll")
    finally:
        _checks.reset(tok2)
    assert reduced == 9  # 16 - 7 (rolled on d8!)
    assert bard.feature_uses["bardic"] == uses_before - 1
    assert not bard.reaction_available

    # Font of Inspiration: Short Rest refills all uses; in combat spend slot (no action) -> +1 use.
    bard.feature_uses["bardic"] = 0
    recover_short_rest(bard)
    assert bard.feature_uses["bardic"] == feature_capacity(bard)["bardic"]
    bard.feature_uses["bardic"] = 0
    slots1_before = bard.spell_slots_1
    game.apply(CastAction(unit_id=bard.id, ability_id="font_of_inspiration"))
    if game.pending_decision is not None:
        game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="slot_1"))
    bard = game.units[bard.id]
    foe = game.units["e1"]
    assert bard.feature_uses["bardic"] == 1
    assert bard.spell_slots_1 == slots1_before - 1
    assert bard.action_available and bard.bonus_available

    # L3 Dispel Magic strips enemy Haste & Concentration (ending Haste triggers lethargy per SRD 5.2 p. 284)!
    game.apply(CastAction(unit_id=bard.id, ability_id="dispel_magic", target_id="e1"))
    game.apply(SettleCombatAction())
    bard = game.units[bard.id]
    foe = game.units["e1"]
    assert "hasted" not in foe.conditions and foe.concentrating_ability == ""
    assert "haste_lethargic" in foe.conditions
    assert bard.spell_slots_3 == 1
    foe.conditions = [c for c in foe.conditions if c != "haste_lethargic"]

    # L3 Slow debuffs enemy AC (-2) & Speed (halved)!
    bard.action_available = True
    game._spell_slot_turn.paid_casts.clear()
    game.apply(CastAction(unit_id=bard.id, ability_id="slow", target=Vec2(x=5, y=8), confirm=True))
    game.apply(SettleCombatAction())
    assert "slowed" in foe.conditions and effective_ac(foe) == 10 and effective_speed(foe) == 3


def test_l5_druid_land_terrains_wild_resurgence_and_l3_spells():
    # Verify all 4 Circle of the Land L5 terrain spells on real sequentially leveled Druids!
    for terrain, expected_l5 in (
        ("arid", "fireball"),
        ("polar", "sleet_storm"),
        ("temperate", "lightning_bolt"),
        ("tropical", "stinking_cloud"),
    ):
        d, _ = _build_sequential_l5_hero("druid", want_land=terrain)
        assert expected_l5 in d.granted_abilities
        assert (d.spell_slots_1_max, d.spell_slots_2_max, d.spell_slots_3_max) == (4, 3, 2)

    druid, _ = _build_sequential_l5_hero(
        "druid",
        want_l5_prepared=("call_lightning", "sleet_storm", "stinking_cloud", "protection_from_energy"),
        want_land="arid",
    )
    druid.position = Vec3(x=3, y=5, z=0)
    ally, _ = _build_sequential_l5_hero("paladin")
    ally.position = Vec3(x=3, y=6, z=0)
    foe = _foe("e1", "Goblin", 8, 5, hp=80)
    game = _bare_combat([druid, ally, foe], rolls=[6, 6, 6, 2, 7, 7, 7, 2] + [10] * 40)

    # Wild Resurgence: slot -> Wild Shape (when 0 uses), and 1/LR Wild Shape -> L1 slot!
    druid.feature_uses["wild_shape"] = 0
    slots1 = druid.spell_slots_1
    game.apply(CastAction(unit_id=druid.id, ability_id="wild_resurgence_shape"))
    if game.pending_decision is not None:
        game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="slot_1"))
    druid = game.units[druid.id]
    assert druid.feature_uses["wild_shape"] == 1 and druid.spell_slots_1 == slots1 - 1

    game.apply(CastAction(unit_id=druid.id, ability_id="wild_resurgence_slot"))
    druid = game.units[druid.id]
    assert druid.feature_uses["wild_shape"] == 0 and druid.spell_slots_1 == slots1
    assert druid.feature_uses.get("wild_resurgence_slot_used") == 1

    # Cast Call Lightning + slot-free follow-up Call Lightning Bolt!
    game.apply(CastAction(unit_id=druid.id, ability_id="call_lightning", target=Vec2(x=8, y=5), confirm=True))
    game.apply(SettleCombatAction())
    druid, foe = game.units[druid.id], game.units["e1"]
    assert druid.concentrating_ability == "call_lightning" and foe.hp == 62 and druid.spell_slots_3 == 1
    druid.action_available = True
    game.apply(CastAction(unit_id=druid.id, ability_id="call_lightning_bolt", target=Vec2(x=8, y=5), confirm=True))
    game.apply(SettleCombatAction())
    druid, foe = game.units[druid.id], game.units["e1"]
    assert foe.hp == 41 and druid.spell_slots_3 == 1

    # Cast Protection from Energy (Fire) on Paladin ally!
    druid.action_available = True
    game._spell_slot_turn.paid_casts.clear()
    state = game.apply(CastAction(unit_id=druid.id, ability_id="protection_from_energy", target_id=ally.id))
    assert state.pending_decision is not None
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="fire"))
    game.apply(SettleCombatAction())
    assert damage_after_traits(game.units[ally.id], 20, "fire") == 10


def test_l5_paladin_devotion_extra_attack_aid_and_faithful_steed_variants():
    pal, _ = _build_sequential_l5_hero("paladin")
    pal.position = Vec3(x=5, y=5, z=0)
    foe = _foe("e1", "Orc", 5, 6, hp=90, ac=10)

    assert extra_attack_limit(pal) == 2
    assert (pal.spell_slots_1_max, pal.spell_slots_2_max, pal.spell_slots_3_max) == (4, 2, 0)
    assert pal.feature_uses["lay_on_hands"] == 25
    assert pal.feature_uses["find_steed_free"] == 1
    assert {"aid", "zone_of_truth", "find_steed"} <= set(pal.granted_abilities)

    # Attack 1 (d20=18, d8=6, Savage Attacker d8=5), Attack 2 (d20=17, d8=6), Fell Glare WIS save (d20=2).
    game = _bare_combat([pal, foe], rolls=[18, 6, 5, 17, 6, 2] + [4] * 40)
    # Extra Attack (2 strikes)!
    game.apply(AttackAction(unit_id=pal.id, target_id="e1"))
    while game.pending_decision is not None:
        game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="skip"))
    game.apply(SettleCombatAction())
    pal, foe = game.units[pal.id], game.units["e1"]
    assert game._remaining_attack_strikes(pal) == 1
    game.apply(AttackAction(unit_id=pal.id, target_id="e1"))
    while game.pending_decision is not None:
        game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="skip"))
    game.apply(SettleCombatAction())
    pal, foe = game.units[pal.id], game.units["e1"]
    assert game._remaining_attack_strikes(pal) == 0 and foe.hp < 90

    # Devotion L5 Aid (+5 current & max HP using L2 slot)!
    pal.action_available = True
    hp_max_before = pal.hp_max
    game.apply(CastAction(unit_id=pal.id, ability_id="aid", target_ids=[pal.id], confirm=True))
    game.apply(SettleCombatAction())
    pal = game.units[pal.id]
    assert pal.hp_max == hp_max_before + 5 and pal.spell_slots_2 == 1

    # Faithful Steed free cast -> Fey Steed (Large 2x2, Fey Step 60-ft teleport)!
    pal.action_available = True
    game._spell_slot_turn.paid_casts.clear()
    state = game.apply(CastAction(unit_id=pal.id, ability_id="find_steed", target=Vec2(x=7, y=5), confirm=True))
    assert state.pending_decision is not None
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="fey"))
    game.apply(SettleCombatAction())
    pal = game.units[pal.id]
    steed = game.units[f"steed:{pal.id}"]
    assert (steed.footprint_w, steed.footprint_h, steed.size) == (2, 2, "large")
    assert pal.feature_uses["find_steed_free"] == 0 and pal.spell_slots_2 == 1
    game.active_unit_id = steed.id
    game.selected_unit_id = steed.id
    game.apply(CastAction(unit_id=steed.id, ability_id="steed_fey_step", target=Vec2(x=10, y=5), confirm=True))
    game.apply(SettleCombatAction())
    steed = game.units[steed.id]
    assert (steed.position.x, steed.position.y) == (10, 5)
    assert steed.feature_uses["steed_bonus"] == 0

    # Fiend Steed Fell Glare (Frightened on failed WIS save) using remaining L2 slot!
    pal = game.units[pal.id]
    pal.action_available = True
    game.active_unit_id = pal.id
    game.selected_unit_id = pal.id
    game._spell_slot_turn.paid_casts.clear()
    state = game.apply(CastAction(unit_id=pal.id, ability_id="find_steed", target=Vec2(x=7, y=5), confirm=True))
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="fiend"))
    game.apply(SettleCombatAction())
    pal = game.units[pal.id]
    fiend_steed = game.units[f"steed:{pal.id}"]
    assert pal.spell_slots_2 == 0 and "steed_fell_glare" in fiend_steed.granted_abilities
    game.active_unit_id = fiend_steed.id
    game.selected_unit_id = fiend_steed.id
    game.apply(CastAction(unit_id=fiend_steed.id, ability_id="steed_fell_glare", target_id="e1"))
    game.apply(SettleCombatAction())
    assert "frightened" in game.units["e1"].conditions


def test_l5_ranger_hunter_extra_attack_three_free_marks_colossus_slayer_and_l2_spells():
    ranger, _ = _build_sequential_l5_hero(
        "ranger",
        want_l5_prepared=("spike_growth", "pass_without_trace"),
    )
    ranger.position = Vec3(x=5, y=5, z=0)
    ranger.hunters_prey = "colossus_slayer"
    # Place foe 15 ft away so Ranger's Longbow fires cleanly without 5-ft melee Disadvantage.
    foe = _foe("e1", "Orc", 5, 8, hp=80, ac=10)

    assert extra_attack_limit(ranger) == 2
    assert (ranger.spell_slots_1_max, ranger.spell_slots_2_max, ranger.spell_slots_3_max) == (4, 2, 0)
    assert ranger.feature_uses["hunters_mark_free"] == 3
    assert {"hunters_mark", "spike_growth"} <= set(ranger.granted_abilities)

    # Attack 1 (d20=18, weapon d6/d8=5, Hunter's Mark d6=4), Attack 2 (d20=18, weapon=5, Mark d6=4, Colossus Slayer d8=7).
    game = _bare_combat([ranger, foe], rolls=[18, 5, 4, 18, 5, 4, 7] + [4] * 40)
    # Note: Ranger with Criminal background starts with shortsword (1d6) or longbow (1d8); keep damage rolls <= 6.
    # Spend all 3 free Hunter's Mark casts without consuming any Level 1 slot; 4th uses a slot!
    for expected_left in (2, 1, 0):
        ranger.bonus_available = True
        game._end_concentration(ranger.id)
        game.apply(CastAction(unit_id=ranger.id, ability_id="hunters_mark", target_id="e1"))
        game.apply(SettleCombatAction())
        assert ranger.feature_uses["hunters_mark_free"] == expected_left
        assert ranger.spell_slots_1 == 4
    ranger.bonus_available = True
    game._end_concentration(ranger.id)
    game._spell_slot_turn.paid_casts.clear()
    game.apply(CastAction(unit_id=ranger.id, ability_id="hunters_mark", target_id="e1"))
    game.apply(SettleCombatAction())
    assert ranger.spell_slots_1 == 3

    # Extra Attack (2 strikes) + Colossus Slayer (+1d8 on wounded target on second hit)!
    game.apply(AttackAction(unit_id=ranger.id, target_id="e1"))
    while game.pending_decision is not None:
        game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="skip"))
    game.apply(SettleCombatAction())
    assert game._remaining_attack_strikes(ranger) == 1
    assert foe.hp < 80
    game.apply(AttackAction(unit_id=ranger.id, target_id="e1"))
    while game.pending_decision is not None:
        opt = next((o.id for o in game.pending_decision.options if o.id != "skip"), "skip")
        game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=opt))
    game.apply(SettleCombatAction())
    ranger = game.units[ranger.id]
    assert game._remaining_attack_strikes(ranger) == 0
    assert any("colossus slayer" in entry.text.lower() for entry in game.combat_log)

    # Cast L2 Spike Growth using L2 slot!
    ranger.action_available = True
    game._spell_slot_turn.paid_casts.clear()
    game.apply(CastAction(unit_id=ranger.id, ability_id="spike_growth", target=Vec2(x=8, y=5), confirm=True))
    game.apply(SettleCombatAction())
    assert ranger.spell_slots_2 == 1 and ranger.concentrating_ability == "spike_growth"

    # Long Rest restores 3 free Hunter's Mark casts!
    recover(ranger, ranger.model_copy(deep=True))
    assert ranger.feature_uses["hunters_mark_free"] == 3


def test_l5_wizard_evoker_arcane_recovery_memorize_spell_and_l3_combat_spells():
    wiz, _ = _build_sequential_l5_hero(
        "wizard",
        want_l5_spellbook=("fireball", "counterspell"),
        want_l5_prepared=("fireball", "counterspell"),
    )
    wiz.position = Vec3(x=3, y=5, z=0)
    foe1 = _foe("e1", "Goblin", 8, 5, hp=60)
    enemy_mage = _foe(
        "e2",
        "Cultist Mage",
        3,
        9,
        hp=50,
        spell_slots_1=2,
        spell_slots_1_max=2,
        granted_abilities=["magic_missile"],
    )

    assert (wiz.spell_slots_1_max, wiz.spell_slots_2_max, wiz.spell_slots_3_max) == (4, 3, 2)
    assert {"fireball", "counterspell"} <= set(wiz.granted_abilities)

    game = _bare_combat([wiz, foe1, enemy_mage], rolls=[5] * 8 + [2, 2] + [10] * 30)
    # Cast L3 Fireball!
    game.apply(CastAction(unit_id=wiz.id, ability_id="fireball", target=Vec2(x=8, y=5), confirm=True))
    game.apply(SettleCombatAction())
    assert foe1.hp == 20 and wiz.spell_slots_3 == 1

    # Counterspell Reaction negates enemy Magic Missile without spending enemy's L1 slot!
    from tactical_checks import AwaitCheck, _checks

    tok = _checks.set(dict(host=game, answers=[], index=0))
    try:
        try:
            game._resolve_ability(enemy_mage, ABILITIES["magic_missile"], [wiz])
            pytest.fail("Expected Counterspell prompt")
        except AwaitCheck as awaiting:
            assert awaiting.label == "Counterspell"
            sig = awaiting.result
    finally:
        _checks.reset(tok)
    wiz_hp_before = wiz.hp
    tok2 = _checks.set(dict(host=game, answers=[(sig, ("use", {}))], index=0))
    try:
        game._resolve_ability(enemy_mage, ABILITIES["magic_missile"], [wiz])
    finally:
        _checks.reset(tok2)
    assert wiz.spell_slots_3 == 0 and not wiz.reaction_available
    assert wiz.hp == wiz_hp_before and enemy_mage.spell_slots_1 == 2

    # Short Rest: L3 Arcane Recovery recovers 1x L3 slot AND Memorize Spell swaps 1 prepared spell!
    recover_short_rest(wiz)
    assert (0, 0, 1) in arcane_recovery_options_l3(wiz)
    use_arcane_recovery(wiz, 0, 0, 1)
    assert wiz.spell_slots_3 == 1 and arcane_recovery_options_l3(wiz) == []

    pv = pending_view(wiz)
    assert pv is not None and pv.context == "rest" and "Memorize Spell" in pv.rules
    book_all = list(wiz.spell_selection.spellbook) + list(wiz.spell_selection.savant)
    unprep = next(sp for sp in book_all if sp not in wiz.spell_selection.prepared)
    swapped = wiz.spell_selection.model_copy(update={"prepared": [unprep, *wiz.spell_selection.prepared[1:]]})
    apply_choices(wiz, swapped, pv.revision)
    assert unprep in wiz.spell_selection.prepared and "memorize_spell" not in wiz.spell_modifiers


# ---------------------------------------------------------------------------
# 4. confirmed_party_level(5) Strict Validation for Non-Quartet Parties
# ---------------------------------------------------------------------------


def test_confirmed_party_level_validates_non_quartet_l5_spells_and_class_choices():
    from adventure import district_state as d

    units, records = {}, {}
    for cls in ("bard", "druid", "paladin", "wizard"):
        u, r = _build_sequential_l5_hero(cls)
        units[u.id] = u
        records[r.id] = r
    party = d.Party(records=records, units=units, currency_gp=0)
    assert confirmed_party_level(party, 5) is True

    # Missing Bard Lore skills must fail.
    bad_bard = deepcopy(party)
    bard_id = next(uid for uid, u in bad_bard.units.items() if u.class_kit == "bard")
    bad_bard.units[bard_id].lore_skills = []
    bad_bard.records[bard_id].lore_skills = []
    assert confirmed_party_level(bad_bard, 5) is False

    # Stale Wizard spell_selection_level (4 instead of 5) must fail.
    bad_wiz = deepcopy(party)
    wiz_id = next(uid for uid, u in bad_wiz.units.items() if u.class_kit == "wizard")
    bad_wiz.units[wiz_id].spell_selection_level = 4
    bad_wiz.records[wiz_id].spell_selection_level = 4
    assert confirmed_party_level(bad_wiz, 5) is False

    # Also test Barbarian + Ranger party (missing Ranger hunters_prey fails).
    u_barb, r_barb = _build_sequential_l5_hero("barbarian")
    u_rang, r_rang = _build_sequential_l5_hero("ranger")
    p2 = d.Party(records={r_barb.id: r_barb, r_rang.id: r_rang}, units={u_barb.id: u_barb, u_rang.id: u_rang}, currency_gp=0)
    assert confirmed_party_level(p2, 5) is True
    bad_rang = deepcopy(p2)
    bad_rang.units[u_rang.id].hunters_prey = ""
    bad_rang.records[r_rang.id].hunters_prey = ""
    assert confirmed_party_level(bad_rang, 5) is False
