"""Shared set-up for the regional regression tests of 28 December 2026.

`warp` commits a saved region with its party at another site, so a test can start the fight
it is about without playing the whole arc first. Everything after that uses the same paths
as the game: the intent dispatcher, the live arena, and the settlement transaction.
"""
from __future__ import annotations

import importlib
import json
from typing import Any

from adventure.campaign_regions import RegionalSnapshot
from adventure.campaign_state import CampaignRecord
from campaign_arcs import _load_working_arc_record, settle_active_arc_combat_if_done
from test_regional_downed_recovery import _make_campaign, _send_arc

SPEC_ARCS = (
    "smoking_bay",
    "ostrobard",
    "dragon_mountain",
    "western_wilds",
    "southern_frontier",
    "greywoods_shire",
    "northeast_wilds",
)


def encounter_specs(arc: str) -> dict[str, dict[str, Any]]:
    return importlib.import_module(f"campaign_arcs_{arc}").ENCOUNTER_SPECS


def warp(session, arc: str, *, part: str | None = None, **fields: Any) -> None:
    """Commit the arc's saved state with `fields` changed."""
    holder: list[Any] = []

    def mutate(work) -> None:
        stored, provenance = _load_working_arc_record(session)
        payload = json.loads(getattr(stored, f"{arc}_json"))
        target = payload.get("state", payload)
        unknown = set(fields) - set(target)
        assert not unknown, f"{arc} has no saved field {sorted(unknown)}"
        target.update(fields)
        setattr(stored, f"{arc}_json", json.dumps(payload))
        if part is not None:
            setattr(stored, f"{arc}_slice", part)
        holder[:] = [stored, provenance]

    session._transaction_with_region(
        session.state.revision,
        mutate,
        region=lambda work: RegionalSnapshot.from_stored_arc(
            holder[0],
            campaign_id=session.instance_id,
            revision=work.state.revision,
            provenance=holder[1],
        ),
    )


# What the game asks for before it offers a fight: saved fields, or one more action on site.
_NEEDS: dict[str, dict[str, Any]] = {
    "encounter.bmo.1706_roc_isolated": {"roc_distraction_active": True},
    "encounter.bmdm.1309_slopes_flyers": {"slopes_1309_ascended": True},
    "encounter.bmww.0616_ruchill_gorge_bridge": {"ruchill_0616_crossed": True},
    "encounter.bmnw.2401_cube_sentinel": {"warrens_2401_queen_outcome": "queen_slain"},
}
_FULL_MOON = {
    "encounter.bmsf.1709_weretiger_monolith": "wait_for_full_moon_1709",
    "encounter.bmnw.2201_cursed_castle_fullmoon": "wait_for_full_moon_2201",
}


def launch(session, arc: str, encounter_id: str, *, part: str = "slice2", **fields: Any):
    """Stand at the encounter's site and start the live fight. Returns the arena."""
    fields = {**_NEEDS.get(encounter_id, {}), **fields}
    site = encounter_specs(arc)[encounter_id]["location"]
    if part == "slice2":
        # Each region marks its opened second part in its own way.
        if arc in {"smoking_bay", "ostrobard"}:
            fields.setdefault("slice_unlocked", 2)
        else:
            fields.setdefault("slice2_unlocked", True)
            fields.setdefault("slice_id", "slice2")
    warp(session, arc, part=part, location_id=site, **fields)
    if encounter_id in _FULL_MOON:
        _send_arc(session, arc, _FULL_MOON[encounter_id])
    _send_arc(session, arc, "start_tactical_combat", {"encounter_id": encounter_id})
    ctx = session._arc_combat
    assert ctx is not None and ctx.encounter_id == encounter_id
    ctx.game.deployment_pending = False
    return ctx.game


def enter(root, arc: str, *, level: int = 9, seed: int = 1228):
    session, _store = _make_campaign(root, level=level, seed=seed)
    _send_arc(session, "hub", f"enter_{arc}", {"slice": "slice1"})
    return session


def win(session, game) -> None:
    """End the live fight as a victory and settle it."""
    for unit in game.units.values():
        if unit.controller == "ai":
            unit.hp = 0
            unit.dead = True
    game._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True
    assert session._arc_combat is None


def assert_saves_and_loads(session) -> CampaignRecord:
    """The saved campaign must read back: every `spell_modifiers` value has to be a dict."""
    for unit in session.state.party.units.values():
        assert all(isinstance(v, dict) for v in unit.spell_modifiers.values()), unit.spell_modifiers
    return CampaignRecord.model_validate_json(session.saved_record().model_dump_json())
