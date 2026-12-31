"""Campaign integration for Blackmarsh — Smoking Bay Exploration & Viz (L8–12).

Adapts the deterministic ``adventure.smoking_bay_operations`` state machine onto
normal Blackmarsh campaigns (``campaign_arcs.py``):
- Real party HP, XP, gold, elapsed campaign rounds, Schema-13 ``k1_factions`` / ``k3_travel``
- Real **Underwater Combat** (SRD 5.2 p. 16), **Swimming** (p. 189), and **Suffocation** (p. 189)
  inside live 3D ``GameSession`` tactical battles via ``configure_underwater_arena(...)``
- Real **Viz Economy** (slotless casting, 100 gp/Viz crafting, Mazardan 200 gp/Viz trade,
  The Viz Club auctions, and 2410 Six Submerged Viz Pillars resonance)
- Real **28-day Lunar Calendar** triggers (2114 Full Moon 4d6 Viz transformation & pilgrimage,
  2714 Crystalline Skeleton reconstruction surge)
- Exact unmodified SRD 5.2 **Water Elemental** (p. 334), **Dragon Turtle** (CR 17, p. 278),
  **Sharks**, **Chuul**, **Giant Octopus**, **Merrow**, **Merfolk Skirmisher**, plus X1 bosses.

A3 Adapter & A4 Registration / Legacy Retirement Notes:
- Implements ``SmokingBayArcAdapter`` (factory ``build_smoking_bay_adapter()``) conforming to
  ``campaign_arc_contract.RegionalArcAdapter`` with zero direct storage commits and
  zero imports from ``campaign_arcs``.
- A4 Registration (``engine-backend/campaign_arcs.py``):
    from campaign_arcs_smoking_bay import build_smoking_bay_adapter
    REGIONAL_ARC_REGISTRY.register(build_smoking_bay_adapter())
- A4 Arena Wiring Note (``_build_arc_combat_context`` in ``campaign_arcs.py``):
  Consume ``setup.underwater`` (``ArcUnderwaterConfig``): apply ``water_breathing``,
  ``cloak_of_the_tides``, and ``trident_of_the_reef_plus1`` conditions/weapon flags
  to ``controller == "player"`` units and call
  ``arena.configure_underwater_arena(depth_feet=..., rough_water=..., pillar_blessing_active=...)``
  so adapter-launched Smoking Bay underwater battles match ``_launch_smoking_bay_combat``.
- A4 Legacy Retirement (after ``SmokingBayArcAdapter`` is registered):
  Retire the transitional ``smoking_bay`` branches in ``campaign_arcs.py``
  (``enter_smoking_bay``, ``advance_smoking_bay_slice2``, ``apply_smoking_bay_intent``,
  ``settle_smoking_bay_victory``, ``smoking_bay_hub_hooks``, ``build_smoking_bay_view``,
  and the ``ctx.arc == "smoking_bay"`` defeat/retreat/concede blocks). Keep
  ``spawn_smoking_bay_unit`` for ``_spawn_arc_unit`` (or route via ``smoking_bay:``).

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure import district_services as services
from adventure.k1_factions import (
    BLACKMARSH_FACTIONS,
    STANDING_PRICE_MULTIPLIERS,
    FactionLedgerState,
    FactionStanding,
    tier_for_reputation,
)
from adventure.k3_travel import TravelLedgerState
from adventure.lunar_calendar import ROUNDS_PER_HOUR, full_moon_cycle_key
from adventure.smoking_bay_operations import (
    LOCATION_DEPTH_FEET,
    LOCATIONS_HEX,
    SMOKING_BAY_K3_CLOCKS,
    SMOKING_BAY_KNOWLEDGE,
    SmokingBaySession,
)
from adventure.loader import load_catalog_fast as load_catalog
from adventure.viz_economy import (
    MAZARDAN_OFFER_GP,
    VIZ_CLUB_ENTRY_FEE_GP,
    VIZ_CRAFT_CATALOG,
    active_pillar_tier,
)
from campaign_arc_contract import (
    ArcAdapterDescriptor,
    ArcCombatResultInput,
    ArcCombatSetup,
    ArcCombatSetupOutcome,
    ArcCombatSetupRequest,
    ArcCombatantSpec,
    ArcCommandOutcome,
    ArcCommandRequest,
    ArcCorruptStateError,
    ArcEntryOutcome,
    ArcEntryRequest,
    ArcEntryTransition,
    ArcHeroDelta,
    ArcInvalidParamsError,
    ArcLaunchIntentSpec,
    ArcProjectedAction,
    ArcProjectedOption,
    ArcProjectionOutcome,
    ArcProjectionRequest,
    ArcResourceDelta,
    ArcRestRecoveryKind,
    ArcResumeOutcome,
    ArcResumeRequest,
    ArcSettlementOutcome,
    ArcSharedResources,
    ArcSlice,
    ArcSliceSnapshot,
    ArcTransitionRejectedError,
    ArcUnderwaterConfig,
    ArcUnknownCommandError,
    NatInt,
    PosInt,
    StrictBool,
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)
from models import Unit, Vec3
from srd.creatures_smoking_bay import (
    SMOKING_BAY_STANDIN_KINDS,
    apply_smoking_bay_block,
    resolve_smoking_bay_creature,
)
from srd.underwater import assess_dive_readiness

SMOKING_BAY_MAP_URL = "/assets/scenes/blackmarsh_smoking_bay/smoking_bay_chart-v1.png"
SMOKING_BAY_SLICE2_MAP_URL = "/assets/scenes/blackmarsh_smoking_bay/azure_grottos_2416-v1.png"

SMOKING_BAY_SCENES: dict[str, str] = {
    "loc.bmsb.harbor_viz_club": "/assets/scenes/blackmarsh_smoking_bay/harbor_viz_club_0913-v1.png",
    "loc.bmsb.neptar_grotto": "/assets/scenes/blackmarsh_smoking_bay/neptar_grotto_1107-v1.png",
    "loc.bmsb.maelstrom_0909": "/assets/scenes/blackmarsh_smoking_bay/maelstrom_0909-v1.png",
    "loc.bmsb.imperial_fleet_1112": "/assets/scenes/blackmarsh_smoking_bay/imperial_fleet_1112-v1.png",
    "loc.bmsb.ochre_lagoon_1816": "/assets/scenes/blackmarsh_smoking_bay/ochre_lagoon_1816-v1.png",
    "loc.bmsb.ochre_ship_2618": "/assets/scenes/blackmarsh_smoking_bay/ochre_ship_2618-v1.png",
    "loc.bmsb.mermaid_isle_2114": "/assets/scenes/blackmarsh_smoking_bay/mermaid_lagoon_2114-v1.png",
    "loc.bmsb.viz_pillars_2410": "/assets/scenes/blackmarsh_smoking_bay/viz_pillars_2410-v1.png",
    "loc.bmsb.azure_grottos_2416": "/assets/scenes/blackmarsh_smoking_bay/azure_grottos_2416-v1.png",
    "loc.bmsb.crystalline_2714": "/assets/scenes/blackmarsh_smoking_bay/crystalline_trench_2714-v1.png",
    "loc.bmsb.dragon_turtle_1914": "/assets/scenes/blackmarsh_smoking_bay/dragon_turtle_1914-v1.png",
}

SMOKING_BAY_LOCATION_TITLES: dict[str, str] = {
    "loc.bmsb.harbor_viz_club": "Castle Blackmarsh Harbor & Viz Club",
    "loc.bmsb.neptar_grotto": "King Neptar's Funeral Grotto",
    "loc.bmsb.maelstrom_0909": "Western Bay Maelstrom",
    "loc.bmsb.imperial_fleet_1112": "Sunken Imperial Treasure Fleet",
    "loc.bmsb.ochre_lagoon_1816": "Sunken Ochre Expedition Lagoon",
    "loc.bmsb.ochre_ship_2618": "Ochre Empire Search Ship",
    "loc.bmsb.mermaid_isle_2114": "Moonlit Mermaid Isle",
    "loc.bmsb.viz_pillars_2410": "Six Submerged Viz Pillars",
    "loc.bmsb.azure_grottos_2416": "Azure King's Seamount Grottos",
    "loc.bmsb.crystalline_2714": "Foaming Trench & Crystalline Skeleton",
    "loc.bmsb.dragon_turtle_1914": "Sheltered Bay (Sleeping Dragon Turtle)",
}

SMOKING_BAY_LOCATION_TEXT: dict[str, tuple[str, str]] = {
    "loc.bmsb.harbor_viz_club": ("blackmarsh_smoking_bay_slice1", "bmsb1.loc.harbor_viz_club"),
    "loc.bmsb.neptar_grotto": ("blackmarsh_smoking_bay_slice1", "bmsb1.loc.neptar_grotto"),
    "loc.bmsb.maelstrom_0909": ("blackmarsh_smoking_bay_slice1", "bmsb1.loc.maelstrom_0909"),
    "loc.bmsb.imperial_fleet_1112": ("blackmarsh_smoking_bay_slice1", "bmsb1.loc.imperial_fleet_1112"),
    "loc.bmsb.ochre_lagoon_1816": ("blackmarsh_smoking_bay_slice1", "bmsb1.loc.ochre_lagoon_1816"),
    "loc.bmsb.ochre_ship_2618": ("blackmarsh_smoking_bay_slice1", "bmsb1.loc.ochre_ship_2618"),
    "loc.bmsb.mermaid_isle_2114": ("blackmarsh_smoking_bay_slice2", "bmsb2.loc.mermaid_isle_2114"),
    "loc.bmsb.viz_pillars_2410": ("blackmarsh_smoking_bay_slice2", "bmsb2.loc.viz_pillars_2410"),
    "loc.bmsb.azure_grottos_2416": ("blackmarsh_smoking_bay_slice2", "bmsb2.loc.azure_grottos_2416"),
    "loc.bmsb.crystalline_2714": ("blackmarsh_smoking_bay_slice2", "bmsb2.loc.crystalline_2714"),
    "loc.bmsb.dragon_turtle_1914": ("blackmarsh_smoking_bay_slice2", "bmsb2.loc.dragon_turtle_1914"),
}

SMOKING_BAY_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "thil": ("Thil the Cowled", "Viz Club & Arcane Emporium", "/assets/sprites/portraits/thil_cowled/thil_cowled_portrait.png"),
    "neptar": ("King Neptar", "Merfolk Lord of the Kelp Grotto", "/assets/sprites/portraits/king_neptar/king_neptar_portrait.png"),
    "maelstrom": ("Maelstrom Water Elemental", "Western Bay Vortex", "/assets/sprites/portraits/water_elemental/water_elemental_portrait.png"),
    "serpent": ("Giant Sea Serpent", "Sunken Imperial Fleet", "/assets/sprites/portraits/giant_sea_serpent/giant_sea_serpent_portrait.png"),
    "travvarn": ("Lord Travvarn", "Ochre Empire Search Captain", "/assets/sprites/portraits/lord_travvarn/lord_travvarn_portrait.png"),
    "devers": ("Archon Devers", "Church of Sarrath", "/assets/sprites/portraits/archon_devers/archon_devers_portrait.png"),
    "mermaid": ("Moonlit Mermaids", "Crystal Pool Keepers", "/assets/sprites/portraits/smoking_bay_mermaid/smoking_bay_mermaid_portrait.png"),
    "azure_king": ("The Azure King", "Sovereign of the Seamount Grottos", "/assets/sprites/portraits/azure_king/azure_king_portrait.png"),
    "sapphire": ("Sapphire Enchantress", "Court Advisor of the Seamount Grottos", "/assets/sprites/portraits/sapphire_enchantress/sapphire_enchantress_portrait.png"),
    "crystalline": ("Crystalline Skeleton", "Foaming Abyssal Trench", "/assets/sprites/portraits/crystalline_skeleton/crystalline_skeleton_portrait.png"),
    "dragon_turtle": ("Sleeping Dragon Turtle", "Sheltered Bay Leviathan", "/assets/sprites/portraits/dragon_turtle/dragon_turtle_portrait.png"),
}

ENCOUNTER_SPECS: dict[str, dict[str, Any]] = {
    "encounter.bmsb.0909_maelstrom": {
        "title": "Western Bay Maelstrom",
        "location": "loc.bmsb.maelstrom_0909",
        "underwater": True,
        "depth_feet": 50,
        "rough_water": True,
        "enemies": [
            ("maelstrom_elder", "Maelstrom Water Elemental", "maelstrom_water_elemental"),
            ("water_elem_1", "Water Elemental", "water_elemental"),
        ],
    },
    "encounter.bmsb.1112_wreck": {
        "title": "Sunken Imperial Fleet (Sea Serpent & Sharks)",
        "location": "loc.bmsb.imperial_fleet_1112",
        "underwater": True,
        "depth_feet": 60,
        "rough_water": False,
        "enemies": [
            ("sea_serpent", "Giant Sea Serpent", "giant_sea_serpent"),
            ("shark_1", "Hunter Shark", "hunter_shark"),
            ("shark_2", "Hunter Shark", "hunter_shark"),
        ],
    },
    "encounter.bmsb.1816_lagoon": {
        "title": "Sunken Ochre Lagoon Scavengers",
        "location": "loc.bmsb.ochre_lagoon_1816",
        "underwater": True,
        "depth_feet": 40,
        "rough_water": False,
        "enemies": [
            ("chuul_1", "Lagoon Chuul", "chuul"),
            ("chuul_2", "Reef Chuul", "chuul"),
            ("octopus_1", "Giant Octopus", "giant_octopus"),
        ],
    },
    "encounter.bmsb.2618_ochre_ship": {
        "title": "Ochre Empire Search Ship Deck",
        "location": "loc.bmsb.ochre_ship_2618",
        "underwater": False,
        "depth_feet": 0,
        "rough_water": False,
        "enemies": [
            ("travvarn", "Lord Travvarn", "lord_travvarn"),
            ("devers", "Archon Devers", "archon_devers"),
            ("marine_1", "Ochre Marine", "merrow"),
        ],
    },
    "encounter.bmsb.2416_azure_trial": {
        "title": "Azure King's Deep Arena Trial",
        "location": "loc.bmsb.azure_grottos_2416",
        "underwater": True,
        "depth_feet": 80,
        "rough_water": False,
        "enemies": [
            ("azure_king", "The Azure King", "azure_king"),
            ("grotto_guard_1", "Grotto Champion", "merrow"),
            ("grotto_guard_2", "Grotto Champion", "merrow"),
        ],
    },
    "encounter.bmsb.2714_skeleton": {
        "title": "Rebuilding Crystalline Skeleton",
        "location": "loc.bmsb.crystalline_2714",
        "underwater": True,
        "depth_feet": 100,
        "rough_water": False,
        "enemies": [
            ("crystalline_boss", "Crystalline Skeleton", "crystalline_skeleton_partial"),
            ("trench_chuul", "Abyssal Chuul", "chuul"),
        ],
    },
    "encounter.bmsb.1914_dragon_turtle": {
        "title": "Sheltered Bay Dragon Turtle",
        "location": "loc.bmsb.dragon_turtle_1914",
        "underwater": True,
        "depth_feet": 30,
        "rough_water": True,
        "enemies": [
            ("dragon_turtle", "Dragon Turtle", "dragon_turtle"),
        ],
    },
}


def dump_smoking_bay_session(sess: SmokingBaySession) -> str:
    return json.dumps(sess.export_schema13_payload(), sort_keys=True)


def current_description(sess: SmokingBaySession) -> str:
    cat_name, asset_id = SMOKING_BAY_LOCATION_TEXT[sess.state.location_id]
    cat = load_catalog(cat_name, approved=True)
    by_id = {asset.id: asset.text for asset in cat.assets}
    return by_id[asset_id]


def _sync_campaign_into_smoking_bay(state, sess: SmokingBaySession) -> None:
    sess.state.party_gp = max(0, int(state.party.currency_gp))
    sess.state.party_xp = sum(int(r.xp) for r in state.party.records.values())
    sess.state.party_size = max(1, len(state.party.records))
    sess.state.elapsed_rounds = max(sess.state.elapsed_rounds, int(state.elapsed_rounds))


def load_smoking_bay_session(state, stored) -> SmokingBaySession | None:
    if not stored.smoking_bay_json:
        return None
    sess = SmokingBaySession.from_payload(json.loads(stored.smoking_bay_json))
    _sync_campaign_into_smoking_bay(state, sess)
    return sess


def create_fresh_smoking_bay_session(state, req_slice: Literal["slice1", "slice2"] = "slice1") -> SmokingBaySession:
    sess = SmokingBaySession(slice_unlocked=2 if req_slice == "slice2" else 1)
    _sync_campaign_into_smoking_bay(state, sess)
    if req_slice == "slice2":
        sess.state.location_id = "loc.bmsb.mermaid_isle_2114"
        if "loc.bmsb.mermaid_isle_2114" not in sess.state.visited_locations:
            sess.state.visited_locations.append("loc.bmsb.mermaid_isle_2114")
    return sess


def sync_smoking_bay_to_k1_k3(state, sess: SmokingBaySession) -> None:
    """Fold Smoking Bay factions, rumors, and clocks cleanly into Schema-13 State9."""
    for fid, fstanding in sess.state.k1.standings.items():
        if fid in BLACKMARSH_FACTIONS:
            state.k1_factions.standings[fid] = FactionStanding(
                faction_id=fid,
                reputation=fstanding.reputation,
                tier=tier_for_reputation(fstanding.reputation),
                known_to_party=fstanding.known_to_party,
                history=list(fstanding.history),
            )
    for kid, kentry in sess.state.k1.knowledge.items():
        state.k1_factions.knowledge[kid] = kentry.model_copy(deep=True)
    for cid, cstate in sess.state.k3.clocks.items():
        if cid in SMOKING_BAY_K3_CLOCKS:
            state.k3_travel.clocks[cid] = cstate.model_copy(deep=True)


def finish_smoking_bay_transaction(
    session,
    work,
    stored,
    sess: SmokingBaySession,
    *,
    xp_before: int,
    rounds_before: int,
) -> None:
    """Commit gold, earned XP, elapsed rounds, and Schema-13 K1/K3 ledgers atomically."""
    from campaign_arcs import _award_party_xp_to_state, _sync_gold_to_state

    st = work.state
    _award_party_xp_to_state(st, max(0, int(sess.state.party_xp) - int(xp_before)))
    _sync_gold_to_state(st, max(0, int(sess.state.party_gp)))
    rounds_delta = max(0, int(sess.state.elapsed_rounds) - int(rounds_before))
    if rounds_delta > 0:
        services.elapse(st, rounds_delta, work.rng, program=session.program, work=work, advance_k3=False)
    sync_smoking_bay_to_k1_k3(st, sess)
    stored.smoking_bay_slice = "slice2" if sess.state.slice_unlocked >= 2 else "slice1"
    stored.smoking_bay_json = dump_smoking_bay_session(sess)


# Playing on a Grid and Cover, rules/SRD_CC_v5.2.pdf. Each connected
# obstacle is one static object. Its full footprint blocks movement and
# supplies directional half cover. Treasure still belongs to the arc reward.
# ID, name, northwest cell, width and depth in squares, facing.
_OBSTACLES = {
    "encounter.bmsb.1112_wreck": (
        ("fleet-frames", "Broken galley", 4, 6, 3, 1, "S"),
        ("fleet-port", "Sealed cargo", 3, 7, 1, 1, "S"),
        ("fleet-hold", "Spilled cargo", 7, 6, 1, 1, "N"),
    ),
    "encounter.bmsb.2416_azure_trial": (
        ("garden-west", "West reef", 3, 6, 2, 2, "S"),
        ("garden-east", "East reef", 8, 5, 2, 2, "N"),
    ),
    "encounter.bmsb.2714_skeleton": (
        ("trench-ribs", "Crystal ribs", 2, 5, 3, 3, "S"),
        ("trench-spine", "Broken spine", 5, 6, 2, 1, "S"),
        ("trench-drift", "Drifting vertebrae", 8, 5, 2, 1, "N"),
    ),
}


def smoking_bay_obstacles(encounter_id: str) -> list[Unit]:
    return [
        Unit(
            id=key, name=name, kind="authored_object", controller="scenery",
            position=Vec3(x=x, y=y, z=0), footprint_w=w, footprint_h=h,
            facing=facing, cover_degree="half",
        )
        for key, name, x, y, w, h, facing in _OBSTACLES.get(encounter_id, ())
    ]


def spawn_smoking_bay_unit(actor_id: str, name: str, creature_id: str, x: int, y: int) -> Unit:
    """Create a live 3D tactical Unit backed by exact SRD 5.2 / X1 Smoking Bay stats."""
    block = resolve_smoking_bay_creature(creature_id)
    standin = SMOKING_BAY_STANDIN_KINDS.get(creature_id, "hydra")
    # The stat block alone defines this creature. No sandbox class sheet goes under it, or
    # Fighter features (Savage Attacker, Second Wind) would survive into its combat rules.
    unit = Unit(
        id=actor_id,
        name=name,
        kind=standin,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="S",
    )
    apply_smoking_bay_block(unit, block)
    return unit


def _launch_smoking_bay_combat(
    session,
    work,
    stored,
    sess: SmokingBaySession,
    encounter_id: str,
    new_combat: list[Any],
) -> None:
    from campaign_arcs import ArcCombatContext, _build_arc_arena

    spec = ENCOUNTER_SPECS.get(encounter_id)
    if spec is None:
        raise ValueError(f"unknown_smoking_bay_encounter:{encounter_id}")
    enemies = list(spec["enemies"])
    # Swap 2714 boss block dynamically based on reconstruction stage!
    if encounter_id == "encounter.bmsb.2714_skeleton":
        boss_id = (
            "crystalline_skeleton_colossus"
            if sess.state.crystalline_stage == "complete"
            else "crystalline_skeleton_partial"
        )
        enemies[0] = ("crystalline_boss", "Crystalline Skeleton Colossus" if boss_id.endswith("colossus") else "Partial Crystalline Skeleton", boss_id)

    enemy_specs = [(eid, ename, f"smoking_bay:{cid}") for eid, ename, cid in enemies]
    game = _build_arc_arena(
        work.state,
        work.rng,
        encounter_id=encounter_id,
        title=str(spec["title"]),
        combatant_specs=enemy_specs,
    )

    # Apply live SRD 5.2 Underwater Combat, Water Breathing, Cloak of the Tides, & Reef Trident!
    if spec["underwater"]:
        pillar_blessing = sess.has_pillar_tier(1)
        wb_active = sess.has_water_breathing_active()
        has_cloak = "cloak_of_the_tides" in sess.state.viz.permanent_items
        has_trident = "trident_of_the_reef_plus1" in sess.state.viz.permanent_items
        for u in game.units.values():
            if u.controller == "player":
                if wb_active and "water_breathing" not in u.conditions:
                    u.conditions.append("water_breathing")
                if has_cloak and "cloak_of_the_tides" not in u.conditions:
                    u.conditions.append("cloak_of_the_tides")
                if has_trident and u.attack_kind == "melee":
                    u.damage_type = "piercing"
                    if "magic_weapon" not in u.conditions:
                        u.conditions.append("magic_weapon")
        rough = bool(spec["rough_water"]) and not sess.has_pillar_tier(2) and not sess.state.maelstrom_calmed
        game.configure_underwater_arena(
            depth_feet=int(spec["depth_feet"]),
            rough_water=rough,
            pillar_blessing_active=pillar_blessing,
        )

    new_combat.append(
        ArcCombatContext(
            arc="smoking_bay",
            encounter_id=encounter_id,
            title=str(spec["title"]),
            game=game,
            can_retreat_bluff=False,
            can_withdraw=True,
            sunlight_active=False,
            coven_ward_active=False,
        )
    )


def settle_smoking_bay_victory(
    sess: SmokingBaySession,
    encounter_id: str,
) -> str:
    """Apply deterministic adventure outcome when a live Smoking Bay battle is won."""
    if encounter_id == "encounter.bmsb.0909_maelstrom":
        return sess.resolve_maelstrom_0909(outcome="defeated")
    if encounter_id == "encounter.bmsb.1112_wreck":
        return sess.salvage_imperial_fleet_1112(mode="cleared_combat")
    if encounter_id == "encounter.bmsb.1816_lagoon":
        return sess.salvage_ochre_lagoon_1816()
    if encounter_id == "encounter.bmsb.2618_ochre_ship":
        return sess.resolve_ochre_ship_2618(mode="defeated")
    if encounter_id == "encounter.bmsb.2416_azure_trial":
        return sess.resolve_azure_grottos_2416(mode="champion_trial_won")
    if encounter_id == "encounter.bmsb.2714_skeleton":
        return sess.resolve_crystalline_2714(outcome="shattered_combat")
    if encounter_id == "encounter.bmsb.1914_dragon_turtle":
        return sess.resolve_dragon_turtle_1914(mode="defeated")
    return f"Victory at {encounter_id}."


def apply_smoking_bay_intent(
    session,
    work,
    stored,
    method: str,
    params: dict[str, Any],
    new_combat: list[Any],
) -> None:
    """Dispatch one backend-authoritative Smoking Bay regional_arc intent."""
    st = work.state
    sess = load_smoking_bay_session(st, stored)
    if sess is None:
        sess = create_fresh_smoking_bay_session(st, "slice1")
    stored.active_arc = "smoking_bay"
    xp_before = sess.state.party_xp
    rounds_before = sess.state.elapsed_rounds

    if method == "start_tactical_combat":
        enc_id = str(params.get("encounter_id", ""))
        _launch_smoking_bay_combat(session, work, stored, sess, enc_id, new_combat)
        finish_smoking_bay_transaction(session, work, stored, sess, xp_before=xp_before, rounds_before=rounds_before)
        stored.smoking_bay_messages = [f"Engaged {ENCOUNTER_SPECS[enc_id]['title']}!"]
        return

    note = ""
    if method == "travel_to":
        note = sess.travel_to(str(params["destination"]))
    elif method == "unlock_slice2":
        note = sess.unlock_slice2()
    elif method == "short_rest":
        note = sess.short_rest()
    elif method == "long_rest":
        note = sess.long_rest()
        for u in st.party.units.values():
            if not u.dead:
                u.hp = u.hp_max
    elif method == "wait_for_full_moon":
        note = sess.wait_for_full_moon()
    elif method == "activate_water_breathing":
        via = str(params.get("via", "ritual"))
        note = sess.activate_water_breathing(via=via)  # type: ignore[arg-type]
    elif method == "cast_spell_with_viz":
        note = sess.cast_spell_with_viz(
            spell_level=int(params.get("spell_level", 3)),
            spell_id=str(params.get("spell_id", "water_breathing")),
        )
    elif method == "sell_viz_mazardan":
        note = sess.sell_viz_mazardan(int(params.get("amount", 1)))
    elif method == "join_viz_club":
        note = sess.join_viz_club(by_invitation=bool(params.get("by_invitation", False)))
    elif method == "craft_viz_item":
        note = sess.craft_viz_item(
            str(params["item_id"]),
            viz_to_spend=int(params.get("viz_to_spend", 0)),
        )
    elif method == "attend_neptar_funeral":
        note = sess.attend_neptar_funeral(pledge_vengeance=bool(params.get("pledge_vengeance", True)))
    elif method == "resolve_maelstrom_stealth":
        note = sess.resolve_maelstrom_0909(outcome="calmed_stealth")
    elif method == "salvage_imperial_stealth":
        note = sess.salvage_imperial_fleet_1112(mode="stealth_hull_dive")
    elif method == "salvage_ochre_lagoon":
        note = sess.salvage_ochre_lagoon_1816()
    elif method == "resolve_ochre_ship":
        note = sess.resolve_ochre_ship_2618(mode=str(params["mode"]))  # type: ignore[arg-type]
    elif method == "harvest_mermaid_full_moon":
        note = sess.harvest_mermaid_full_moon_2114(mode=str(params.get("mode", "escort_pilgrimage")))  # type: ignore[arg-type]
    elif method == "infuse_pillars_2410":
        note = sess.infuse_pillars_2410(count=int(params.get("count", 2)))
    elif method == "resolve_azure_grottos":
        note = sess.resolve_azure_grottos_2416(mode=str(params["mode"]))  # type: ignore[arg-type]
    elif method == "survey_crystalline_2714":
        note = sess.survey_crystalline_2714()
    elif method == "seal_crystalline_2714":
        note = sess.resolve_crystalline_2714(outcome="sealed_with_pillars")
    elif method == "resolve_dragon_turtle":
        note = sess.resolve_dragon_turtle_1914(
            mode=str(params["mode"]),  # type: ignore[arg-type]
            tribute_gp=int(params.get("tribute_gp", 500)),
        )
    else:
        raise ValueError(f"unknown_smoking_bay_method:{method}")

    finish_smoking_bay_transaction(session, work, stored, sess, xp_before=xp_before, rounds_before=rounds_before)
    stored.smoking_bay_messages = [note] if note else [current_description(sess)]


def smoking_bay_hub_hooks(state, stored, at_hub: bool) -> list[Any]:
    from campaign_arcs import ArcActionButton

    if not at_hub:
        return []
    sl = stored.smoking_bay_slice or "slice1"
    return [
        ArcActionButton(
            id="hub:smoking_bay:enter",
            label=(
                f"Smoking Bay Exploration & Viz ({'Resume ' + sl.upper() if stored.smoking_bay_json else 'Optional L8–12 Maritime Arc'})"
            ),
            detail=(
                "0909 Maelstrom, 1107 Neptar's Funeral, 1112 Sunken Imperial Fleet, 1816/2618 Ochre Ship, "
                "2114 Moonlit Viz, 2410 Submerged Pillars, 2416 Azure Grottos, 2714 Crystalline Skeleton & 1914 Dragon Turtle."
            ),
            arc="hub",
            method="enter_smoking_bay",
            params={"slice": sl},
            variant="travel",
        )
    ]


def _portrait_keys(sess: SmokingBaySession) -> list[str]:
    """Who the party meets here. A foe who is dead, beaten or gone is no longer shown."""
    st = sess.state
    ochre_here = st.ochre_ship_outcome == "unresolved"  # Every other outcome ends with the ship leaving.
    court_here = st.azure_audience_outcome != "confronted_defeated"
    return {
        "loc.bmsb.harbor_viz_club": ["thil"],
        "loc.bmsb.neptar_grotto": ["neptar"],
        # The pillars can calm the water from afar; its Elemental then still waits below.
        "loc.bmsb.maelstrom_0909": [] if st.maelstrom_defeated else ["maelstrom"],
        "loc.bmsb.imperial_fleet_1112": [] if st.imperial_wreck_cleared else ["serpent"],
        "loc.bmsb.ochre_lagoon_1816": ["travvarn"] if ochre_here else [],
        "loc.bmsb.ochre_ship_2618": ["travvarn", "devers"] if ochre_here else [],
        "loc.bmsb.mermaid_isle_2114": ["mermaid"],
        "loc.bmsb.viz_pillars_2410": ["sapphire"] if court_here else [],
        "loc.bmsb.azure_grottos_2416": ["azure_king", "sapphire"] if court_here else [],
        "loc.bmsb.crystalline_2714": [] if st.crystalline_resolved else ["crystalline"],
        "loc.bmsb.dragon_turtle_1914": [] if st.dragon_turtle_outcome == "defeated" else ["dragon_turtle"],
    }.get(st.location_id, [])


def _portraits_for_location(sess: SmokingBaySession) -> list[Any]:
    from campaign_arcs import ArcPortraitView

    out = []
    for k in _portrait_keys(sess):
        name, role, url = SMOKING_BAY_PORTRAITS[k]
        out.append(ArcPortraitView(id=f"sb:{k}", name=name, role=role, url=url))
    return out


def build_smoking_bay_view(state, sess: SmokingBaySession, stored) -> Any:
    from campaign_arcs import (
        ArcActionButton,
        ArcClockRow,
        ArcFactionRow,
        ArcKnowledgeRow,
        SmokingBayArcView,
    )

    loc = sess.state.location_id
    depth = LOCATION_DEPTH_FEET.get(loc, 0)
    lunar = sess.lunar()
    tier = active_pillar_tier(sess.state.viz.pillars_infused)
    wb_active = sess.has_water_breathing_active()
    dive = assess_dive_readiness(
        state.party.units.values(),
        depth_feet=depth,
        rough_water=(loc == "loc.bmsb.maelstrom_0909" and not sess.state.maelstrom_calmed),
        pillar_blessing_active=(wb_active or sess.has_pillar_tier(1)),
    )

    travel_legs: list[ArcActionButton] = []
    for dest, rounds, cost in sess.available_destinations():
        hrs = max(1, rounds // ROUNDS_PER_HOUR)
        d_depth = LOCATION_DEPTH_FEET.get(dest, 0)
        depth_str = f" · {d_depth} ft dive" if d_depth > 0 else " · Surface"
        cost_str = f" · {cost} gp" if cost > 0 else ""
        travel_legs.append(
            ArcActionButton(
                id=f"sb:travel:{dest}",
                label=f"Sail to {SMOKING_BAY_LOCATION_TITLES[dest]}",
                detail=f"{hrs} hr{cost_str}{depth_str}",
                arc="smoking_bay",
                method="travel_to",
                params={"destination": dest},
                enabled=sess.state.party_gp >= cost,
                reason=f"Requires {cost} gp charter fee." if sess.state.party_gp < cost else None,
                variant="travel",
            )
        )

    actions: list[ArcActionButton] = []

    # Universal Underwater Prep & Rest Actions
    if depth > 0 and not wb_active:
        actions.append(
            ArcActionButton(
                id="sb:prep:wb_ritual",
                label="Cast Water Breathing Ritual (24 hr, +10 min)",
                detail="Allows up to 10 willing creatures to breathe underwater for 24 hours.",
                arc="smoking_bay",
                method="activate_water_breathing",
                params={"via": "ritual"},
                variant="primary",
                category="prep",
            )
        )
        if sess.state.viz.total_viz >= 3:
            actions.append(
                ArcActionButton(
                    id="sb:prep:wb_viz",
                    label="Spend 3 Viz — Slotless Water Breathing (24 hr)",
                    detail="Consumes 3 Viz to cast Water Breathing without expending a spell slot.",
                    arc="smoking_bay",
                    method="cast_spell_with_viz",
                    params={"spell_level": 3, "spell_id": "water_breathing"},
                    variant="primary",
                    category="prep",
                )
            )
        if sess.state.viz.consumable_stock.get("potion_water_breathing", 0) > 0:
            actions.append(
                ArcActionButton(
                    id="sb:prep:wb_potion",
                    label="Drink Draught of Water Breathing (Party Vial)",
                    detail="Consumes 1 vial from stock for 24-hour underwater respiration.",
                    arc="smoking_bay",
                    method="activate_water_breathing",
                    params={"via": "potion"},
                    variant="primary",
                    category="prep",
                )
            )

    # Site-specific actions
    if loc == "loc.bmsb.harbor_viz_club":
        if sess.state.slice_unlocked < 2:
            actions.append(
                ArcActionButton(
                    id="sb:unlock_slice2",
                    label="Chart Deep Smoking Bay Waters (Mermaid Isle, Pillars, Azure Grottos, Trench & Dragon Turtle)",
                    detail="Opens deep-bay sea routes for Levels 10–12.",
                    arc="smoking_bay",
                    method="unlock_slice2",
                    variant="primary",
                )
            )
        if sess.state.viz.total_viz >= 1:
            actions.append(
                ArcActionButton(
                    id="sb:viz:sell_mazardan",
                    label=f"Sell 1 Viz to Lord Mazardan's Factor (+{MAZARDAN_OFFER_GP} gp)",
                    detail="Rumor 7 partial truth: pays 200 gp per Viz (not the rumored 1,000 gp).",
                    arc="smoking_bay",
                    method="sell_viz_mazardan",
                    params={"amount": 1},
                )
            )
        if not sess.state.viz.viz_club_member:
            if sess.state.viz.viz_club_invited:
                actions.append(
                    ArcActionButton(
                        id="sb:viz:join_club_invite",
                        label="Accept Explorer Invitation to The Viz Club (Fee Waived)",
                        detail="Unlocks Viz Club high-tier commissions (Cloak of the Tides, Pearl of Power).",
                        arc="smoking_bay",
                        method="join_viz_club",
                        params={"by_invitation": True},
                        variant="primary",
                    )
                )
            else:
                actions.append(
                    ArcActionButton(
                        id="sb:viz:join_club_fee",
                        label=f"Pay Viz Club Entrance Fee ({VIZ_CLUB_ENTRY_FEE_GP:,} gp)",
                        detail="Non-member auction entry fee for high-value items above 1,000 gp.",
                        arc="smoking_bay",
                        method="join_viz_club",
                        params={"by_invitation": False},
                        enabled=sess.state.party_gp >= VIZ_CLUB_ENTRY_FEE_GP,
                        reason=f"Requires {VIZ_CLUB_ENTRY_FEE_GP:,} gp or explorer invitation." if sess.state.party_gp < VIZ_CLUB_ENTRY_FEE_GP else None,
                    )
                )
        for item_id in ("potion_water_breathing", "trident_of_the_reef_plus1", "scroll_cone_of_cold", "cloak_of_the_tides"):
            spec = VIZ_CRAFT_CATALOG[item_id]
            if not spec.consumable and item_id in sess.state.viz.permanent_items:
                continue
            viz_use = min(sess.state.viz.total_viz, spec.gp_value // 100)
            gp_need = max(0, spec.gp_value - viz_use * 100)
            can_buy = (not spec.requires_viz_club or sess.state.viz.viz_club_member) and sess.state.party_gp >= gp_need
            reason = None
            if spec.requires_viz_club and not sess.state.viz.viz_club_member:
                reason = "Requires Viz Club membership."
            elif sess.state.party_gp < gp_need:
                reason = f"Requires {viz_use} Viz + {gp_need} gp."
            actions.append(
                ArcActionButton(
                    id=f"sb:craft:{item_id}",
                    label=f"Commission {spec.name} ({viz_use} Viz + {gp_need} gp)",
                    detail=spec.summary,
                    arc="smoking_bay",
                    method="craft_viz_item",
                    params={"item_id": item_id, "viz_to_spend": viz_use},
                    enabled=can_buy,
                    reason=reason,
                )
            )

    elif loc == "loc.bmsb.neptar_grotto":
        if not sess.state.neptar_funeral_attended:
            actions.append(
                ArcActionButton(
                    id="sb:1107:pledge",
                    label="Attend Funeral & Pledge Vengeance on the Western Bay Maelstrom",
                    detail="Earns King Neptar's gratitude (+20 Azure Court standing), +3 Azure-Pearl Viz & 24-hr Water Breathing.",
                    arc="smoking_bay",
                    method="attend_neptar_funeral",
                    params={"pledge_vengeance": True},
                    variant="primary",
                )
            )
            actions.append(
                ArcActionButton(
                    id="sb:1107:observe",
                    label="Pay Respects in Silence (No Oath)",
                    detail="Learns of the Maelstrom Water Elemental (+10 Azure Court standing).",
                    arc="smoking_bay",
                    method="attend_neptar_funeral",
                    params={"pledge_vengeance": False},
                )
            )

    elif loc == "loc.bmsb.maelstrom_0909":
        if not sess.state.maelstrom_defeated:
            actions.append(
                ArcActionButton(
                    id="sb:0909:fight",
                    label="Dive into the Western Bay Maelstrom",
                    detail="Underwater battle against the great Water Elemental: Whelm, Cold slows it, Fire Resistance & impeded melee weapons.",
                    arc="smoking_bay",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmsb.0909_maelstrom"},
                    variant="combat",
                )
            )
        if not sess.state.maelstrom_treasure_salvaged:
            can_stealth = sess.has_pillar_tier(2) or sess.state.neptar_blessing_granted
            actions.append(
                ArcActionButton(
                    id="sb:0909:stealth",
                    label="Ride Calmed Bearings to Salvage Seabed Basin (+900 gp, +6 Viz)",
                    detail="Requires King Neptar's bearings or the Submerged Pillars calmed at 4/6 Viz.",
                    arc="smoking_bay",
                    method="resolve_maelstrom_stealth",
                    enabled=can_stealth,
                    reason="Requires King Neptar's bearings or 4/6 Submerged Pillars infused." if not can_stealth else None,
                    variant="primary",
                )
            )

    elif loc == "loc.bmsb.imperial_fleet_1112":
        if not sess.state.imperial_wreck_cleared:
            actions.append(
                ArcActionButton(
                    id="sb:1112:fight",
                    label="Engage Giant Sea Serpent & Hunter Sharks",
                    detail="Underwater battle at 60 ft depth: Blood Frenzy sharks and the Giant Sea Serpent (+1,400 gp, +10 Viz).",
                    arc="smoking_bay",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmsb.1112_wreck"},
                    variant="combat",
                )
            )
        if not sess.state.imperial_wreck_looted:
            actions.append(
                ArcActionButton(
                    id="sb:1112:stealth",
                    label="Stealth-Dive Outer Galley Hulls (+900 gp, +6 Imperial Viz)",
                    detail="Slip past the circling sharks to haul sealed Bright Empire Viz crates without combat.",
                    arc="smoking_bay",
                    method="salvage_imperial_stealth",
                    variant="primary",
                )
            )

    elif loc == "loc.bmsb.ochre_lagoon_1816":
        if not sess.state.ochre_wreck_salvaged:
            actions.append(
                ArcActionButton(
                    id="sb:1816:fight",
                    label="Clear Lagoon Chuuls & Giant Octopus",
                    detail="Underwater lagoon battle at 40 ft depth; yields bribery gold (+750 gp), supplies & Ochre scout ledger.",
                    arc="smoking_bay",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmsb.1816_lagoon"},
                    variant="combat",
                )
            )
            actions.append(
                ArcActionButton(
                    id="sb:1816:salvage",
                    label="Quietly Recover Ochre Bribery Chests & Scout Ledger (+750 gp)",
                    detail="Retrieves the five-year-old scout manifest refuting Rumor 17 and opening parley with Lord Travvarn.",
                    arc="smoking_bay",
                    method="salvage_ochre_lagoon",
                    variant="primary",
                )
            )

    elif loc == "loc.bmsb.ochre_ship_2618":
        if sess.state.ochre_ship_outcome == "unresolved":
            actions.append(
                ArcActionButton(
                    id="sb:2618:accord",
                    label="Deliver Recovered Scout Ledger to Lord Travvarn (+600 gp & Peaceful Accord)",
                    detail="Honors Sarrath discipline, refutes Rumor 17, and earns +30 Ochre Empire standing.",
                    arc="smoking_bay",
                    method="resolve_ochre_ship",
                    params={"mode": "diplomatic_accord"},
                    enabled=sess.state.ochre_logs_recovered,
                    reason="Recover the Ochre scout ledger at the Sunken Ochre Expedition Lagoon first." if not sess.state.ochre_logs_recovered else None,
                    variant="primary",
                )
            )
            actions.append(
                ArcActionButton(
                    id="sb:2618:misdirect",
                    label="Misdirect Archon Devers Away from Blackmarsh",
                    detail="Refutes Rumor 17 and sends the search vessel clear of coastal settlements without bloodshed.",
                    arc="smoking_bay",
                    method="resolve_ochre_ship",
                    params={"mode": "misdirected"},
                )
            )
            actions.append(
                ArcActionButton(
                    id="sb:2618:fight",
                    label="Board the Search Ship — Battle Lord Travvarn & Archon Devers",
                    detail="Quarterdeck battle against Lord Travvarn, Archon Devers, and their marines (+500 gp).",
                    arc="smoking_bay",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmsb.2618_ochre_ship"},
                    variant="combat",
                )
            )

    elif loc == "loc.bmsb.mermaid_isle_2114":
        if not lunar.is_full_moon:
            days = lunar.days_until_full_moon
            cost = max(1, days) * 4
            actions.append(
                ArcActionButton(
                    id="sb:2114:wait_moon",
                    label=f"Camp & Wait {days} Day(s) for Full Moon ({cost} gp upkeep)",
                    detail=f"Current phase: {lunar.phase_label} ({lunar.illumination_pct}%). Advances real campaign rounds and active clocks.",
                    arc="smoking_bay",
                    method="wait_for_full_moon",
                    enabled=sess.state.party_gp >= cost,
                    reason=f"Requires {cost} gp charter upkeep." if sess.state.party_gp < cost else None,
                    variant="primary",
                )
            )
        else:
            cycle_key = full_moon_cycle_key(
                "src.bmsb.2114_moonlit",
                sess.state.elapsed_rounds,
                offset_days=sess.state.lunar_offset_days,
            )
            already_harvested = cycle_key is not None and cycle_key in sess.state.viz.claimed_sources
            harvest_reason = "Already harvested during this Full Moon cycle (28-day lunar rhythm)." if already_harvested else None
            actions.append(
                ArcActionButton(
                    id="sb:2114:escort",
                    label="Witness Full Moon Pool (4d6 Viz) & Escort Mermaids to the Azure Grottos",
                    detail="Earns half of the Moonlit-Seashell Viz plus +20 Azure Court standing.",
                    arc="smoking_bay",
                    method="harvest_mermaid_full_moon",
                    params={"mode": "escort_pilgrimage"},
                    enabled=not already_harvested,
                    reason=harvest_reason,
                    variant="primary",
                )
            )
            actions.append(
                ArcActionButton(
                    id="sb:2114:raid",
                    label="Seize All Full-Moon Viz Shells by Force (-35 Azure Court)",
                    detail="Claims full 4d6 Viz transformation at severe diplomatic cost to the Azure Court.",
                    arc="smoking_bay",
                    method="harvest_mermaid_full_moon",
                    params={"mode": "raid_shells"},
                    enabled=not already_harvested,
                    reason=harvest_reason,
                    variant="warning",
                )
            )

    elif loc == "loc.bmsb.viz_pillars_2410":
        rem = 6 - sess.state.viz.pillars_infused
        if rem > 0:
            batch = min(2, rem)
            actions.append(
                ArcActionButton(
                    id="sb:2410:infuse2",
                    label=f"Insert {batch} Viz into Submerged Pillars ({sess.state.viz.pillars_infused}/6 -> {sess.state.viz.pillars_infused + batch}/6)",
                    detail="2 Viz: Tide Blessing · 4 Viz: Calm Western Maelstrom · 6 Viz: Disrupt Crystalline Skeleton.",
                    arc="smoking_bay",
                    method="infuse_pillars_2410",
                    params={"count": batch},
                    enabled=sess.state.viz.total_viz >= batch,
                    reason=f"Requires {batch} Viz in ledger." if sess.state.viz.total_viz < batch else None,
                    variant="primary",
                )
            )

    elif loc == "loc.bmsb.azure_grottos_2416":
        if sess.state.azure_audience_outcome == "unresolved":
            rep = sess.state.k1.standings["faction.bm.azure_court"].reputation
            actions.append(
                ArcActionButton(
                    id="sb:2416:treaty",
                    label="Seal Maritime Viz Treaty with Azure King & Sapphire Enchantress",
                    detail="Requires Azure Court standing >= +15 (via King Neptar, the Maelstrom, or the Mermaid Isle). Grants +8 Viz & Wizard of the Isle counsel.",
                    arc="smoking_bay",
                    method="resolve_azure_grottos",
                    params={"mode": "allied_treaty"},
                    enabled=rep >= 15,
                    reason=f"Azure Court standing is {rep} (need +15)." if rep < 15 else None,
                    variant="primary",
                )
            )
            actions.append(
                ArcActionButton(
                    id="sb:2416:trial",
                    label="Enter the Azure King's Underwater Champion Trial",
                    detail="Test steel against the Azure King and his Grotto Champions at 80 ft depth.",
                    arc="smoking_bay",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmsb.2416_azure_trial"},
                    variant="combat",
                )
            )

    elif loc == "loc.bmsb.crystalline_2714":
        if not sess.state.crystalline_surveyed:
            actions.append(
                ArcActionButton(
                    id="sb:2714:survey",
                    label="Dive 100 ft to Survey the Foaming Crystalline Trench",
                    detail="Charts the lunar reconstruction timetable and reveals vulnerability to Bludgeoning strikes.",
                    arc="smoking_bay",
                    method="survey_crystalline_2714",
                    variant="primary",
                )
            )
        if not sess.state.crystalline_resolved:
            if sess.has_pillar_tier(3):
                actions.append(
                    ArcActionButton(
                        id="sb:2714:seal_pillars",
                        label="Channel Six-Pillar Harmonic to Fracture & Seal Skeleton (+8 Viz)",
                        detail="Uses full 6/6 Viz Pillar resonance to shatter the skeleton without direct combat.",
                        arc="smoking_bay",
                        method="seal_crystalline_2714",
                        variant="primary",
                    )
                )
            actions.append(
                ArcActionButton(
                    id="sb:2714:fight",
                    label=f"Shatter the Crystalline Skeleton ({sess.state.crystalline_stage.replace('_', ' ').title()})",
                    detail="Underwater battle at 100 ft depth (vulnerable to Bludgeoning; grows stronger if left to finish rebuilding).",
                    arc="smoking_bay",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmsb.2714_skeleton"},
                    variant="combat",
                )
            )

    elif loc == "loc.bmsb.dragon_turtle_1914":
        if sess.state.dragon_turtle_outcome in {"sleeping", "withdrew"}:
            actions.append(
                ArcActionButton(
                    id="sb:1914:stealth",
                    label="Quietly Harvest Barnacle-Crystal Viz While Asleep (+5 Viz)",
                    detail="Safe stealth survey and shell harvest without waking the sleeping Dragon Turtle.",
                    arc="smoking_bay",
                    method="resolve_dragon_turtle",
                    params={"mode": "surveyed_harvested"},
                    variant="primary",
                )
            )
            actions.append(
                ArcActionButton(
                    id="sb:1914:tribute",
                    label="Offer 500 gp Draconic/Aquan Tribute Accord (+4 Viz)",
                    detail="Parley peacefully so the Dragon Turtle steers clear of Smoking Bay shipping lanes.",
                    arc="smoking_bay",
                    method="resolve_dragon_turtle",
                    params={"mode": "tribute_accord", "tribute_gp": 500},
                    enabled=sess.state.party_gp >= 500,
                    reason="Requires 500 gp tribute." if sess.state.party_gp < 500 else None,
                    variant="primary",
                )
            )
            actions.append(
                ArcActionButton(
                    id="sb:1914:withdraw",
                    label="Withdraw Quietly from Sheltered Bay",
                    detail="Leave the sleeping Dragon Turtle undisturbed.",
                    arc="smoking_bay",
                    method="resolve_dragon_turtle",
                    params={"mode": "withdrew"},
                )
            )
            actions.append(
                ArcActionButton(
                    id="sb:1914:fight",
                    label="Wake & Battle the Dragon Turtle (Extreme Danger)",
                    detail="Colossal sea leviathan whose scalding steam breath burns even underwater.",
                    arc="smoking_bay",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmsb.1914_dragon_turtle"},
                    variant="warning",
                )
            )

    # Rest actions
    actions.append(
        ArcActionButton(
            id="sb:rest:short",
            label="Short Rest Aboard Vessel (1 hr)",
            arc="smoking_bay",
            method="short_rest",
            category="rest",
        )
    )
    actions.append(
        ArcActionButton(
            id="sb:rest:long",
            label="Long Rest at Safe Anchorage (8 hr)",
            arc="smoking_bay",
            method="long_rest",
            category="rest",
        )
    )

    from adventure.k1_factions import STANDING_PRICE_MULTIPLIERS

    factions = [
        ArcFactionRow(
            faction_id=fid,
            name=BLACKMARSH_FACTIONS[fid].name,
            leader=BLACKMARSH_FACTIONS[fid].leader_name,
            reputation=fs.reputation,
            tier=fs.tier,
            price_multiplier=STANDING_PRICE_MULTIPLIERS.get(fs.tier, 1.0),
            known=fs.known_to_party,
        )
        for fid, fs in sess.state.k1.standings.items()
        if fid in BLACKMARSH_FACTIONS
    ]
    knowledge = [
        ArcKnowledgeRow(
            knowledge_id=kid,
            status=ke.status,
            summary=SMOKING_BAY_KNOWLEDGE[kid].summary,
            canonical_truth=SMOKING_BAY_KNOWLEDGE[kid].canonical_truth,
            evidence_note=ke.evidence_note,
        )
        for kid, ke in sess.state.k1.knowledge.items()
        if kid in SMOKING_BAY_KNOWLEDGE and ke.status != "unheard"
    ]
    clocks = [
        ArcClockRow(
            clock_id=cid,
            label=SMOKING_BAY_K3_CLOCKS[cid].label,
            status=cs.status,
            elapsed_rounds=cs.elapsed_rounds,
            deadline_rounds=cs.deadline_rounds,
            stage=cs.stage,
            max_stages=cs.max_stages,
            stages_fired=list(cs.stages_fired),
        )
        for cid, cs in sess.state.k3.clocks.items()
        if cid in SMOKING_BAY_K3_CLOCKS
    ]

    return SmokingBayArcView(
        slice="slice2" if sess.state.slice_unlocked >= 2 else "slice1",
        title="Smoking Bay Exploration & Viz",
        location_id=loc,
        location_name=SMOKING_BAY_LOCATION_TITLES[loc],
        hex_code=LOCATIONS_HEX[loc],
        depth_feet=depth,
        description=current_description(sess),
        scene_url=SMOKING_BAY_SCENES[loc],
        map_url=SMOKING_BAY_MAP_URL,
        portraits=_portraits_for_location(sess),
        party_xp=sess.state.party_xp,
        party_gp=sess.state.party_gp,
        elapsed_rounds=sess.state.elapsed_rounds,
        viz_total=sess.state.viz.total_viz,
        viz_by_form=dict(sess.state.viz.by_form),
        viz_club_member=sess.state.viz.viz_club_member,
        viz_club_invited=sess.state.viz.viz_club_invited,
        pillars_infused=sess.state.viz.pillars_infused,
        pillar_tier_title=tier.title if tier is not None else "Unlit (0/6 Viz)",
        water_breathing_active=wb_active,
        dive_warnings=list(dive.warnings),
        lunar_phase=lunar.phase_label,
        lunar_illumination_pct=lunar.illumination_pct,
        is_full_moon=lunar.is_full_moon,
        days_until_full_moon=lunar.days_until_full_moon,
        campaign_day=lunar.campaign_day,
        site_status={
            "1107_neptar": "blessed" if sess.state.neptar_blessing_granted else ("attended" if sess.state.neptar_funeral_attended else "unvisited"),
            "0909_maelstrom": "defeated" if sess.state.maelstrom_defeated else ("calmed" if sess.state.maelstrom_calmed else "active_vortex"),
            "1112_imperial_fleet": "cleared" if sess.state.imperial_wreck_cleared else ("salvaged" if sess.state.imperial_wreck_looted else "guarded"),
            "1816_ochre_lagoon": "salvaged" if sess.state.ochre_wreck_salvaged else "sunken",
            "2618_ochre_ship": sess.state.ochre_ship_outcome,
            "2114_mermaids": f"pilgrimages:{sess.state.full_moon_pilgrimages_escorted}" if sess.state.full_moon_pilgrimages_escorted else ("hostile" if sess.state.mermaids_hostile else "awaiting_full_moon"),
            "2410_pillars": f"{sess.state.viz.pillars_infused}/6",
            "2416_azure_grottos": sess.state.azure_audience_outcome,
            "2714_crystalline": sess.state.crystalline_stage,
            "1914_dragon_turtle": sess.state.dragon_turtle_outcome,
        },
        factions=factions,
        knowledge=knowledge,
        clocks=clocks,
        travel_legs=travel_legs,
        actions=actions,
        messages=list(stored.smoking_bay_messages or sess.state.log[-3:]),
    )


# ---------------------------------------------------------------------------
# SmokingBayArcAdapter (R6 Task A3 — Conforms to `campaign_arc_contract.py`)
# ---------------------------------------------------------------------------

VALID_SMOKING_BAY_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})

SMOKING_BAY_PRESERVED_SLICE2_NOTE = (
    "Your Smoking Bay voyage has already opened the deep-bay charts; "
    "resumed your current expedition instead of restarting near the harbor."
)

SMOKING_BAY_SLICE1_ALLOWED_METHODS: frozenset[str] = frozenset({
    "start_tactical_combat",
    "travel_to",
    "unlock_slice2",
    "short_rest",
    "long_rest",
    "activate_water_breathing",
    "cast_spell_with_viz",
    "sell_viz_mazardan",
    "join_viz_club",
    "craft_viz_item",
    "attend_neptar_funeral",
    "resolve_maelstrom_stealth",
    "salvage_imperial_stealth",
    "salvage_ochre_lagoon",
    "resolve_ochre_ship",
})

SMOKING_BAY_SLICE2_ALLOWED_METHODS: frozenset[str] = SMOKING_BAY_SLICE1_ALLOWED_METHODS | frozenset({
    "wait_for_full_moon",
    "harvest_mermaid_full_moon",
    "infuse_pillars_2410",
    "resolve_azure_grottos",
    "survey_crystalline_2714",
    "seal_crystalline_2714",
    "resolve_dragon_turtle",
})


class _SmokingBayStrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _SmokingBayEmptyParams(_SmokingBayStrictParams):
    pass


class _SmokingBayStartCombatParams(_SmokingBayStrictParams):
    encounter_id: StrictStr = Field(min_length=1)


class _SmokingBayTravelParams(_SmokingBayStrictParams):
    destination: StrictStr = Field(min_length=1)


class _SmokingBayWaterBreathingParams(_SmokingBayStrictParams):
    via: Literal["ritual", "potion"] = "ritual"


class _SmokingBayCastVizParams(_SmokingBayStrictParams):
    spell_level: PosInt = 3
    spell_id: StrictStr = Field(default="water_breathing", min_length=1)


class _SmokingBaySellVizParams(_SmokingBayStrictParams):
    amount: PosInt = 1


class _SmokingBayJoinVizClubParams(_SmokingBayStrictParams):
    by_invitation: StrictBool = False


class _SmokingBayCraftVizParams(_SmokingBayStrictParams):
    item_id: StrictStr = Field(min_length=1)
    viz_to_spend: NatInt = 0


class _SmokingBayFuneralParams(_SmokingBayStrictParams):
    pledge_vengeance: StrictBool = True


class _SmokingBayOchreShipParams(_SmokingBayStrictParams):
    mode: Literal["diplomatic_accord", "misdirected"]


class _SmokingBayHarvestMermaidParams(_SmokingBayStrictParams):
    mode: Literal["escort_pilgrimage", "raid_shells"] = "escort_pilgrimage"


class _SmokingBayInfusePillarsParams(_SmokingBayStrictParams):
    count: PosInt = 2


class _SmokingBayAzureGrottosParams(_SmokingBayStrictParams):
    mode: Literal["allied_treaty"]


class _SmokingBayDragonTurtleParams(_SmokingBayStrictParams):
    mode: Literal["surveyed_harvested", "tribute_accord", "withdrew"]
    tribute_gp: NatInt = 500


_SMOKING_BAY_PARAM_SCHEMAS: dict[str, type[BaseModel]] = {
    "start_tactical_combat": _SmokingBayStartCombatParams,
    "travel_to": _SmokingBayTravelParams,
    "unlock_slice2": _SmokingBayEmptyParams,
    "short_rest": _SmokingBayEmptyParams,
    "long_rest": _SmokingBayEmptyParams,
    "wait_for_full_moon": _SmokingBayEmptyParams,
    "activate_water_breathing": _SmokingBayWaterBreathingParams,
    "cast_spell_with_viz": _SmokingBayCastVizParams,
    "sell_viz_mazardan": _SmokingBaySellVizParams,
    "join_viz_club": _SmokingBayJoinVizClubParams,
    "craft_viz_item": _SmokingBayCraftVizParams,
    "attend_neptar_funeral": _SmokingBayFuneralParams,
    "resolve_maelstrom_stealth": _SmokingBayEmptyParams,
    "salvage_imperial_stealth": _SmokingBayEmptyParams,
    "salvage_ochre_lagoon": _SmokingBayEmptyParams,
    "resolve_ochre_ship": _SmokingBayOchreShipParams,
    "harvest_mermaid_full_moon": _SmokingBayHarvestMermaidParams,
    "infuse_pillars_2410": _SmokingBayInfusePillarsParams,
    "resolve_azure_grottos": _SmokingBayAzureGrottosParams,
    "survey_crystalline_2714": _SmokingBayEmptyParams,
    "seal_crystalline_2714": _SmokingBayEmptyParams,
    "resolve_dragon_turtle": _SmokingBayDragonTurtleParams,
}


def _sb_resources_party_xp(resources: ArcSharedResources) -> int:
    return max(0, sum(int(getattr(r, "xp", 0)) for r in resources.party_records.values()))


def _sync_smoking_bay_from_resources(sess: SmokingBaySession, resources: ArcSharedResources) -> None:
    sess.state.party_gp = max(0, int(resources.party_gp))
    sess.state.party_xp = _sb_resources_party_xp(resources)
    sess.state.party_size = max(1, len(resources.party_records))
    sess.state.elapsed_rounds = max(sess.state.elapsed_rounds, int(resources.elapsed_rounds))


def _load_smoking_bay_from_resources(
    snapshot: ArcSliceSnapshot,
    resources: ArcSharedResources,
) -> SmokingBaySession | None:
    if snapshot.snapshot_json is None:
        return None
    if snapshot.slice is not None and snapshot.slice not in VALID_SMOKING_BAY_SLICES:
        raise ArcCorruptStateError(
            f"invalid_stored_smoking_bay_slice:{snapshot.slice!r}",
            code="invalid_stored_smoking_bay_slice",
            arc="smoking_bay",
        )
    try:
        sess = SmokingBaySession.from_payload(json.loads(snapshot.snapshot_json))
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_stored_smoking_bay_snapshot:{exc}",
            code="corrupt_stored_smoking_bay_snapshot",
            arc="smoking_bay",
        ) from exc
    _sync_smoking_bay_from_resources(sess, resources)
    return sess


def _create_fresh_smoking_bay_from_resources(
    resources: ArcSharedResources,
    req_slice: Literal["slice1", "slice2"] = "slice1",
) -> SmokingBaySession:
    sess = SmokingBaySession(slice_unlocked=2 if req_slice == "slice2" else 1)
    _sync_smoking_bay_from_resources(sess, resources)
    if req_slice == "slice2":
        sess.state.location_id = "loc.bmsb.mermaid_isle_2114"
        if "loc.bmsb.mermaid_isle_2114" not in sess.state.visited_locations:
            sess.state.visited_locations.append("loc.bmsb.mermaid_isle_2114")
    return sess


def _merged_smoking_bay_ledgers(
    resources: ArcSharedResources,
    sess: SmokingBaySession,
) -> tuple[FactionLedgerState, TravelLedgerState]:
    k1 = resources.k1_factions.model_copy(deep=True)
    for fid, fstanding in sess.state.k1.standings.items():
        if fid in BLACKMARSH_FACTIONS:
            k1.standings[fid] = FactionStanding(
                faction_id=fid,
                reputation=fstanding.reputation,
                tier=tier_for_reputation(fstanding.reputation),
                known_to_party=fstanding.known_to_party,
                history=list(fstanding.history),
            )
    for kid, kentry in sess.state.k1.knowledge.items():
        k1.knowledge[kid] = kentry.model_copy(deep=True)

    k3 = resources.k3_travel.model_copy(deep=True)
    for cid, cstate in sess.state.k3.clocks.items():
        if cid in SMOKING_BAY_K3_CLOCKS:
            k3.clocks[cid] = cstate.model_copy(deep=True)
    return k1, k3


def _build_smoking_bay_view_dict(
    resources: ArcSharedResources,
    sess: SmokingBaySession,
    stored_messages: list[str],
) -> dict[str, Any]:
    loc = sess.state.location_id
    depth = LOCATION_DEPTH_FEET.get(loc, 0)
    lunar = sess.lunar()
    tier = active_pillar_tier(sess.state.viz.pillars_infused)
    wb_active = sess.has_water_breathing_active()
    dive = assess_dive_readiness(
        resources.party_units.values(),
        depth_feet=depth,
        rough_water=(loc == "loc.bmsb.maelstrom_0909" and not sess.state.maelstrom_calmed),
        pillar_blessing_active=(wb_active or sess.has_pillar_tier(1)),
    )

    travel_legs: list[dict[str, Any]] = []
    for dest, rounds, cost in sess.available_destinations():
        hrs = max(1, rounds // ROUNDS_PER_HOUR)
        d_depth = LOCATION_DEPTH_FEET.get(dest, 0)
        depth_str = f" · {d_depth} ft dive" if d_depth > 0 else " · Surface"
        cost_str = f" · {cost} gp" if cost > 0 else ""
        travel_legs.append(
            {
                "id": f"sb:travel:{dest}",
                "label": f"Sail to {SMOKING_BAY_LOCATION_TITLES[dest]}",
                "detail": f"{hrs} hr{cost_str}{depth_str}",
                "arc": "smoking_bay",
                "method": "travel_to",
                "params": {"destination": dest},
                "enabled": sess.state.party_gp >= cost,
                "reason": f"Requires {cost} gp charter fee." if sess.state.party_gp < cost else None,
                "category": "action",
                "variant": "travel",
            }
        )

    def _act(
        id_: str,
        label: str,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        detail: str | None = None,
        enabled: bool = True,
        reason: str | None = None,
        category: str = "action",
        variant: str = "default",
    ) -> dict[str, Any]:
        return {
            "id": id_,
            "label": label,
            "detail": detail,
            "arc": "smoking_bay",
            "method": method,
            "params": dict(params or {}),
            "enabled": enabled,
            "reason": reason,
            "category": category,
            "variant": variant,
        }

    actions: list[dict[str, Any]] = []
    if depth > 0 and not wb_active:
        actions.append(
            _act(
                "sb:prep:wb_ritual",
                "Cast Water Breathing Ritual (24 hr, +10 min)",
                "activate_water_breathing",
                {"via": "ritual"},
                detail="Allows up to 10 willing creatures to breathe underwater for 24 hours.",
                category="prep",
                variant="primary",
            )
        )
        if sess.state.viz.total_viz >= 3:
            actions.append(
                _act(
                    "sb:prep:wb_viz",
                    "Spend 3 Viz — Slotless Water Breathing (24 hr)",
                    "cast_spell_with_viz",
                    {"spell_level": 3, "spell_id": "water_breathing"},
                    detail="Consumes 3 Viz to cast Water Breathing without expending a spell slot.",
                    category="prep",
                    variant="primary",
                )
            )
        if sess.state.viz.consumable_stock.get("potion_water_breathing", 0) > 0:
            actions.append(
                _act(
                    "sb:prep:wb_potion",
                    "Drink Draught of Water Breathing (Party Vial)",
                    "activate_water_breathing",
                    {"via": "potion"},
                    detail="Consumes 1 vial from stock for 24-hour underwater respiration.",
                    category="prep",
                    variant="primary",
                )
            )

    if loc == "loc.bmsb.harbor_viz_club":
        if sess.state.slice_unlocked < 2:
            actions.append(
                _act(
                    "sb:unlock_slice2",
                    "Chart Deep Smoking Bay Waters (Mermaid Isle, Pillars, Azure Grottos, Trench & Dragon Turtle)",
                    "unlock_slice2",
                    detail="Opens deep-bay sea routes for Levels 10–12.",
                    variant="primary",
                )
            )
        if sess.state.viz.total_viz >= 1:
            actions.append(
                _act(
                    "sb:viz:sell_mazardan",
                    f"Sell 1 Viz to Lord Mazardan's Factor (+{MAZARDAN_OFFER_GP} gp)",
                    "sell_viz_mazardan",
                    {"amount": 1},
                    detail="Rumor 7 partial truth: pays 200 gp per Viz (not the rumored 1,000 gp).",
                )
            )
        if not sess.state.viz.viz_club_member:
            if sess.state.viz.viz_club_invited:
                actions.append(
                    _act(
                        "sb:viz:join_club_invite",
                        "Accept Explorer Invitation to The Viz Club (Fee Waived)",
                        "join_viz_club",
                        {"by_invitation": True},
                        detail="Unlocks Viz Club high-tier commissions (Cloak of the Tides, Pearl of Power).",
                        variant="primary",
                    )
                )
            else:
                actions.append(
                    _act(
                        "sb:viz:join_club_fee",
                        f"Pay Viz Club Entrance Fee ({VIZ_CLUB_ENTRY_FEE_GP:,} gp)",
                        "join_viz_club",
                        {"by_invitation": False},
                        detail="Non-member auction entry fee for high-value items above 1,000 gp.",
                        enabled=sess.state.party_gp >= VIZ_CLUB_ENTRY_FEE_GP,
                        reason=f"Requires {VIZ_CLUB_ENTRY_FEE_GP:,} gp or explorer invitation." if sess.state.party_gp < VIZ_CLUB_ENTRY_FEE_GP else None,
                    )
                )
        for item_id in ("potion_water_breathing", "trident_of_the_reef_plus1", "scroll_cone_of_cold", "cloak_of_the_tides"):
            spec = VIZ_CRAFT_CATALOG[item_id]
            if not spec.consumable and item_id in sess.state.viz.permanent_items:
                continue
            viz_use = min(sess.state.viz.total_viz, spec.gp_value // 100)
            gp_need = max(0, spec.gp_value - viz_use * 100)
            can_buy = (not spec.requires_viz_club or sess.state.viz.viz_club_member) and sess.state.party_gp >= gp_need
            reason = None
            if spec.requires_viz_club and not sess.state.viz.viz_club_member:
                reason = "Requires Viz Club membership."
            elif sess.state.party_gp < gp_need:
                reason = f"Requires {viz_use} Viz + {gp_need} gp."
            actions.append(
                _act(
                    f"sb:craft:{item_id}",
                    f"Commission {spec.name} ({viz_use} Viz + {gp_need} gp)",
                    "craft_viz_item",
                    {"item_id": item_id, "viz_to_spend": viz_use},
                    detail=spec.summary,
                    enabled=can_buy,
                    reason=reason,
                )
            )
    elif loc == "loc.bmsb.neptar_grotto":
        if not sess.state.neptar_funeral_attended:
            actions.append(
                _act(
                    "sb:1107:pledge",
                    "Attend Funeral & Pledge Vengeance on the Western Bay Maelstrom",
                    "attend_neptar_funeral",
                    {"pledge_vengeance": True},
                    detail="Earns King Neptar's gratitude (+20 Azure Court standing), +3 Azure-Pearl Viz & 24-hr Water Breathing.",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "sb:1107:observe",
                    "Pay Respects in Silence (No Oath)",
                    "attend_neptar_funeral",
                    {"pledge_vengeance": False},
                    detail="Learns of the Maelstrom Water Elemental (+10 Azure Court standing).",
                )
            )
    elif loc == "loc.bmsb.maelstrom_0909":
        if not sess.state.maelstrom_defeated:
            actions.append(
                _act(
                    "sb:0909:fight",
                    "Dive into the Western Bay Maelstrom",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmsb.0909_maelstrom"},
                    detail="Underwater battle against the great Water Elemental: Whelm, Cold slows it, Fire Resistance & impeded melee weapons.",
                    variant="combat",
                )
            )
        if not sess.state.maelstrom_treasure_salvaged:
            can_stealth = sess.has_pillar_tier(2) or sess.state.neptar_blessing_granted
            actions.append(
                _act(
                    "sb:0909:stealth",
                    "Ride Calmed Bearings to Salvage Seabed Basin (+900 gp, +6 Viz)",
                    "resolve_maelstrom_stealth",
                    detail="Requires King Neptar's bearings or the Submerged Pillars calmed at 4/6 Viz.",
                    enabled=can_stealth,
                    reason="Requires King Neptar's bearings or 4/6 Submerged Pillars infused." if not can_stealth else None,
                    variant="primary",
                )
            )
    elif loc == "loc.bmsb.imperial_fleet_1112":
        if not sess.state.imperial_wreck_cleared:
            actions.append(
                _act(
                    "sb:1112:fight",
                    "Engage Giant Sea Serpent & Hunter Sharks",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmsb.1112_wreck"},
                    detail="Underwater battle at 60 ft depth: Blood Frenzy sharks and the Giant Sea Serpent (+1,400 gp, +10 Viz).",
                    variant="combat",
                )
            )
        if not sess.state.imperial_wreck_looted:
            actions.append(
                _act(
                    "sb:1112:stealth",
                    "Stealth-Dive Outer Galley Hulls (+900 gp, +6 Imperial Viz)",
                    "salvage_imperial_stealth",
                    detail="Slip past the circling sharks to haul sealed Bright Empire Viz crates without combat.",
                    variant="primary",
                )
            )
    elif loc == "loc.bmsb.ochre_lagoon_1816":
        if not sess.state.ochre_wreck_salvaged:
            actions.append(
                _act(
                    "sb:1816:fight",
                    "Clear Lagoon Chuuls & Giant Octopus",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmsb.1816_lagoon"},
                    detail="Underwater lagoon battle at 40 ft depth; yields bribery gold (+750 gp), supplies & Ochre scout ledger.",
                    variant="combat",
                )
            )
            actions.append(
                _act(
                    "sb:1816:salvage",
                    "Quietly Recover Ochre Bribery Chests & Scout Ledger (+750 gp)",
                    "salvage_ochre_lagoon",
                    detail="Retrieves the five-year-old scout manifest refuting Rumor 17 and opening parley with Lord Travvarn.",
                    variant="primary",
                )
            )
    elif loc == "loc.bmsb.ochre_ship_2618":
        if sess.state.ochre_ship_outcome == "unresolved":
            actions.append(
                _act(
                    "sb:2618:accord",
                    "Deliver Recovered Scout Ledger to Lord Travvarn (+600 gp & Peaceful Accord)",
                    "resolve_ochre_ship",
                    {"mode": "diplomatic_accord"},
                    detail="Honors Sarrath discipline, refutes Rumor 17, and earns +30 Ochre Empire standing.",
                    enabled=sess.state.ochre_logs_recovered,
                    reason="Recover the Ochre scout ledger at the Sunken Ochre Expedition Lagoon first." if not sess.state.ochre_logs_recovered else None,
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "sb:2618:misdirect",
                    "Misdirect Archon Devers Away from Blackmarsh",
                    "resolve_ochre_ship",
                    {"mode": "misdirected"},
                    detail="Refutes Rumor 17 and sends the search vessel clear of coastal settlements without bloodshed.",
                )
            )
            actions.append(
                _act(
                    "sb:2618:fight",
                    "Board the Search Ship — Battle Lord Travvarn & Archon Devers",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmsb.2618_ochre_ship"},
                    detail="Quarterdeck battle against Lord Travvarn, Archon Devers, and their marines (+500 gp).",
                    variant="combat",
                )
            )
    elif loc == "loc.bmsb.mermaid_isle_2114":
        if not lunar.is_full_moon:
            days = lunar.days_until_full_moon
            cost = max(1, days) * 4
            actions.append(
                _act(
                    "sb:2114:wait_moon",
                    f"Camp & Wait {days} Day(s) for Full Moon ({cost} gp upkeep)",
                    "wait_for_full_moon",
                    detail=f"Current phase: {lunar.phase_label} ({lunar.illumination_pct}%). Advances real campaign rounds and active clocks.",
                    enabled=sess.state.party_gp >= cost,
                    reason=f"Requires {cost} gp charter upkeep." if sess.state.party_gp < cost else None,
                    variant="primary",
                )
            )
        else:
            cycle_key = full_moon_cycle_key(
                "src.bmsb.2114_moonlit",
                sess.state.elapsed_rounds,
                offset_days=sess.state.lunar_offset_days,
            )
            already_harvested = cycle_key is not None and cycle_key in sess.state.viz.claimed_sources
            harvest_reason = "Already harvested during this Full Moon cycle (28-day lunar rhythm)." if already_harvested else None
            actions.append(
                _act(
                    "sb:2114:escort",
                    "Witness Full Moon Pool (4d6 Viz) & Escort Mermaids to the Azure Grottos",
                    "harvest_mermaid_full_moon",
                    {"mode": "escort_pilgrimage"},
                    detail="Earns half of the Moonlit-Seashell Viz plus +20 Azure Court standing.",
                    enabled=not already_harvested,
                    reason=harvest_reason,
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "sb:2114:raid",
                    "Seize All Full-Moon Viz Shells by Force (-35 Azure Court)",
                    "harvest_mermaid_full_moon",
                    {"mode": "raid_shells"},
                    detail="Claims full 4d6 Viz transformation at severe diplomatic cost to the Azure Court.",
                    enabled=not already_harvested,
                    reason=harvest_reason,
                    variant="warning",
                )
            )
    elif loc == "loc.bmsb.viz_pillars_2410":
        rem = 6 - sess.state.viz.pillars_infused
        if rem > 0:
            batch = min(2, rem)
            actions.append(
                _act(
                    "sb:2410:infuse2",
                    f"Insert {batch} Viz into Submerged Pillars ({sess.state.viz.pillars_infused}/6 -> {sess.state.viz.pillars_infused + batch}/6)",
                    "infuse_pillars_2410",
                    {"count": batch},
                    detail="2 Viz: Tide Blessing · 4 Viz: Calm Western Maelstrom · 6 Viz: Disrupt Crystalline Skeleton.",
                    enabled=sess.state.viz.total_viz >= batch,
                    reason=f"Requires {batch} Viz in ledger." if sess.state.viz.total_viz < batch else None,
                    variant="primary",
                )
            )
    elif loc == "loc.bmsb.azure_grottos_2416":
        if sess.state.azure_audience_outcome == "unresolved":
            rep = sess.state.k1.standings["faction.bm.azure_court"].reputation
            actions.append(
                _act(
                    "sb:2416:treaty",
                    "Seal Maritime Viz Treaty with Azure King & Sapphire Enchantress",
                    "resolve_azure_grottos",
                    {"mode": "allied_treaty"},
                    detail="Requires Azure Court standing >= +15 (via King Neptar, the Maelstrom, or the Mermaid Isle). Grants +8 Viz & Wizard of the Isle counsel.",
                    enabled=rep >= 15,
                    reason=f"Azure Court standing is {rep} (need +15)." if rep < 15 else None,
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "sb:2416:trial",
                    "Enter the Azure King's Underwater Champion Trial",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmsb.2416_azure_trial"},
                    detail="Test steel against the Azure King and his Grotto Champions at 80 ft depth.",
                    variant="combat",
                )
            )
    elif loc == "loc.bmsb.crystalline_2714":
        if not sess.state.crystalline_surveyed:
            actions.append(
                _act(
                    "sb:2714:survey",
                    "Dive 100 ft to Survey the Foaming Crystalline Trench",
                    "survey_crystalline_2714",
                    detail="Charts the lunar reconstruction timetable and reveals vulnerability to Bludgeoning strikes.",
                    variant="primary",
                )
            )
        if not sess.state.crystalline_resolved:
            if sess.has_pillar_tier(3):
                actions.append(
                    _act(
                        "sb:2714:seal_pillars",
                        "Channel Six-Pillar Harmonic to Fracture & Seal Skeleton (+8 Viz)",
                        "seal_crystalline_2714",
                        detail="Uses full 6/6 Viz Pillar resonance to shatter the skeleton without direct combat.",
                        variant="primary",
                    )
                )
            actions.append(
                _act(
                    "sb:2714:fight",
                    f"Shatter the Crystalline Skeleton ({sess.state.crystalline_stage.replace('_', ' ').title()})",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmsb.2714_skeleton"},
                    detail="Underwater battle at 100 ft depth (vulnerable to Bludgeoning; grows stronger if left to finish rebuilding).",
                    variant="combat",
                )
            )
    elif loc == "loc.bmsb.dragon_turtle_1914":
        if sess.state.dragon_turtle_outcome in {"sleeping", "withdrew"}:
            actions.append(
                _act(
                    "sb:1914:stealth",
                    "Quietly Harvest Barnacle-Crystal Viz While Asleep (+5 Viz)",
                    "resolve_dragon_turtle",
                    {"mode": "surveyed_harvested"},
                    detail="Safe stealth survey and shell harvest without waking the sleeping Dragon Turtle.",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "sb:1914:tribute",
                    "Offer 500 gp Draconic/Aquan Tribute Accord (+4 Viz)",
                    "resolve_dragon_turtle",
                    {"mode": "tribute_accord", "tribute_gp": 500},
                    detail="Parley peacefully so the Dragon Turtle steers clear of Smoking Bay shipping lanes.",
                    enabled=sess.state.party_gp >= 500,
                    reason="Requires 500 gp tribute." if sess.state.party_gp < 500 else None,
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "sb:1914:withdraw",
                    "Withdraw Quietly from Sheltered Bay",
                    "resolve_dragon_turtle",
                    {"mode": "withdrew"},
                    detail="Leave the sleeping Dragon Turtle undisturbed.",
                )
            )
            actions.append(
                _act(
                    "sb:1914:fight",
                    "Wake & Battle the Dragon Turtle (Extreme Danger)",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmsb.1914_dragon_turtle"},
                    detail="Colossal sea leviathan whose scalding steam breath burns even underwater.",
                    variant="warning",
                )
            )

    actions.append(_act("sb:rest:short", "Short Rest Aboard Vessel (1 hr)", "short_rest", category="rest"))
    actions.append(_act("sb:rest:long", "Long Rest at Safe Anchorage (8 hr)", "long_rest", category="rest"))

    factions = [
        {
            "faction_id": fid,
            "name": BLACKMARSH_FACTIONS[fid].name,
            "leader": BLACKMARSH_FACTIONS[fid].leader_name,
            "reputation": fs.reputation,
            "tier": fs.tier,
            "price_multiplier": STANDING_PRICE_MULTIPLIERS.get(fs.tier, 1.0),
            "known": fs.known_to_party,
        }
        for fid, fs in sess.state.k1.standings.items()
        if fid in BLACKMARSH_FACTIONS
    ]
    knowledge = [
        {
            "knowledge_id": kid,
            "status": ke.status,
            "summary": SMOKING_BAY_KNOWLEDGE[kid].summary,
            "canonical_truth": SMOKING_BAY_KNOWLEDGE[kid].canonical_truth,
            "evidence_note": ke.evidence_note,
        }
        for kid, ke in sess.state.k1.knowledge.items()
        if kid in SMOKING_BAY_KNOWLEDGE and ke.status != "unheard"
    ]
    clocks = [
        {
            "clock_id": cid,
            "label": SMOKING_BAY_K3_CLOCKS[cid].label,
            "status": cs.status,
            "elapsed_rounds": cs.elapsed_rounds,
            "deadline_rounds": cs.deadline_rounds,
            "stage": cs.stage,
            "max_stages": cs.max_stages,
            "stages_fired": list(cs.stages_fired),
        }
        for cid, cs in sess.state.k3.clocks.items()
        if cid in SMOKING_BAY_K3_CLOCKS
    ]
    portrait_keys = _portrait_keys(sess)
    portraits = [
        {
            "id": f"sb:{k}",
            "name": SMOKING_BAY_PORTRAITS[k][0],
            "role": SMOKING_BAY_PORTRAITS[k][1],
            "url": SMOKING_BAY_PORTRAITS[k][2],
        }
        for k in portrait_keys
    ]
    return {
        "slice": "slice2" if sess.state.slice_unlocked >= 2 else "slice1",
        "title": "Smoking Bay Exploration & Viz",
        "location_id": loc,
        "location_name": SMOKING_BAY_LOCATION_TITLES[loc],
        "hex_code": LOCATIONS_HEX[loc],
        "depth_feet": depth,
        "description": current_description(sess),
        "scene_url": SMOKING_BAY_SCENES[loc],
        "map_url": SMOKING_BAY_MAP_URL,
        "portraits": portraits,
        "party_xp": sess.state.party_xp,
        "party_gp": sess.state.party_gp,
        "elapsed_rounds": sess.state.elapsed_rounds,
        "viz_total": sess.state.viz.total_viz,
        "viz_by_form": dict(sess.state.viz.by_form),
        "viz_club_member": sess.state.viz.viz_club_member,
        "viz_club_invited": sess.state.viz.viz_club_invited,
        "pillars_infused": sess.state.viz.pillars_infused,
        "pillar_tier_title": tier.title if tier is not None else "Unlit (0/6 Viz)",
        "water_breathing_active": wb_active,
        "dive_warnings": list(dive.warnings),
        "lunar_phase": lunar.phase_label,
        "lunar_illumination_pct": lunar.illumination_pct,
        "is_full_moon": lunar.is_full_moon,
        "days_until_full_moon": lunar.days_until_full_moon,
        "campaign_day": lunar.campaign_day,
        "site_status": {
            "1107_neptar": "blessed" if sess.state.neptar_blessing_granted else ("attended" if sess.state.neptar_funeral_attended else "unvisited"),
            "0909_maelstrom": "defeated" if sess.state.maelstrom_defeated else ("calmed" if sess.state.maelstrom_calmed else "active_vortex"),
            "1112_imperial_fleet": "cleared" if sess.state.imperial_wreck_cleared else ("salvaged" if sess.state.imperial_wreck_looted else "guarded"),
            "1816_ochre_lagoon": "salvaged" if sess.state.ochre_wreck_salvaged else "sunken",
            "2618_ochre_ship": sess.state.ochre_ship_outcome,
            "2114_mermaids": f"pilgrimages:{sess.state.full_moon_pilgrimages_escorted}" if sess.state.full_moon_pilgrimages_escorted else ("hostile" if sess.state.mermaids_hostile else "awaiting_full_moon"),
            "2410_pillars": f"{sess.state.viz.pillars_infused}/6",
            "2416_azure_grottos": sess.state.azure_audience_outcome,
            "2714_crystalline": sess.state.crystalline_stage,
            "1914_dragon_turtle": sess.state.dragon_turtle_outcome,
        },
        "factions": factions,
        "knowledge": knowledge,
        "clocks": clocks,
        "travel_legs": travel_legs,
        "actions": actions,
        "messages": list(stored_messages or sess.state.log[-3:]),
    }


class SmokingBayArcAdapter:
    """Typed `RegionalArcAdapter` implementation for Blackmarsh Smoking Bay (Slice 1 + 2)."""

    descriptor = ArcAdapterDescriptor(
        arc="smoking_bay",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_smoking_bay", "advance_smoking_bay_slice2"),
        slice2_advance_methods=("advance_smoking_bay_slice2",),
        combat_launch_method="start_tactical_combat",
        method_aliases={},
        allowed_methods_by_slice={
            "slice1": SMOKING_BAY_SLICE1_ALLOWED_METHODS,
            "slice2": SMOKING_BAY_SLICE2_ALLOWED_METHODS,
        },
    )

    def enter(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcEntryRequest,
    ) -> ArcEntryOutcome:
        reject_destructive_params(
            request.params,
            arc="smoking_bay",
            method=request.method,
            code_prefix="destructive_smoking_bay_transition_rejected",
        )
        is_advance = bool(request.advance_slice2 or request.method == "advance_smoking_bay_slice2")
        allowed_keys = set() if is_advance else {"slice"}
        extra_keys = sorted(k for k in request.params if k not in allowed_keys)
        if extra_keys:
            raise ArcInvalidParamsError(
                f"unexpected_smoking_bay_entry_params:{','.join(extra_keys)}",
                code="unexpected_smoking_bay_entry_params",
                arc="smoking_bay",
                method=request.method,
            )

        if is_advance:
            req_slice: str = "slice2"
        elif "slice" in request.params:
            raw_slice = request.params["slice"]
            if type(raw_slice) is not str or raw_slice not in VALID_SMOKING_BAY_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_smoking_bay_slice:{raw_slice!r}",
                    code="invalid_smoking_bay_slice",
                    arc="smoking_bay",
                    method=request.method,
                )
            req_slice = raw_slice
        elif request.requested_slice is not None:
            if request.requested_slice not in VALID_SMOKING_BAY_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_smoking_bay_slice:{request.requested_slice!r}",
                    code="invalid_smoking_bay_slice",
                    arc="smoking_bay",
                    method=request.method,
                )
            req_slice = request.requested_slice
        else:
            req_slice = snapshot.slice or "slice1"

        if snapshot.snapshot_json is None and snapshot.slice is not None:
            raise ArcCorruptStateError(
                f"missing_stored_smoking_bay_snapshot:{snapshot.slice!r}",
                code="missing_stored_smoking_bay_snapshot",
                arc="smoking_bay",
            )

        res = resources.clone()
        notes: list[str] = []
        sbsess = _load_smoking_bay_from_resources(snapshot, res)
        if sbsess is None:
            sbsess = _create_fresh_smoking_bay_from_resources(res, req_slice)  # type: ignore[arg-type]
            transition: ArcEntryTransition = "fresh"
        elif sbsess.state.slice_unlocked >= 2 and req_slice == "slice1":
            transition = "preserved_slice2_over_slice1"
            notes.append(SMOKING_BAY_PRESERVED_SLICE2_NOTE)
        elif sbsess.state.slice_unlocked < 2 and req_slice == "slice2":
            sbsess.unlock_slice2()
            transition = "promoted_slice2"
        else:
            transition = "resumed"

        xp_before = _sb_resources_party_xp(res)
        gp_before = res.party_gp
        rounds_before = res.elapsed_rounds
        effective_slice: ArcSlice = "slice2" if sbsess.state.slice_unlocked >= 2 else "slice1"
        messages = notes + [current_description(sbsess)]
        xp_delta = max(0, int(sbsess.state.party_xp) - xp_before)
        gp_delta = int(sbsess.state.party_gp) - gp_before
        rounds_delta = max(0, int(sbsess.state.elapsed_rounds) - rounds_before)
        k1, k3 = _merged_smoking_bay_ledgers(res, sbsess)

        staged = ArcSliceSnapshot(
            arc="smoking_bay",
            slice=effective_slice,
            snapshot_json=dump_smoking_bay_session(sbsess),
            messages=messages,
        )
        return ArcEntryOutcome(
            arc="smoking_bay",
            effective_slice=effective_slice,
            transition=transition,
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                elapsed_rounds_delta=rounds_delta,
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=list(messages),
        )

    def resume(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcResumeRequest,
    ) -> ArcResumeOutcome:
        if snapshot.snapshot_json is None:
            if snapshot.slice is not None and request.strict:
                raise ArcCorruptStateError(
                    f"missing_stored_smoking_bay_snapshot:{snapshot.slice!r}",
                    code="missing_stored_smoking_bay_snapshot",
                    arc="smoking_bay",
                )
            return ArcResumeOutcome(
                arc="smoking_bay",
                present=False,
                staged_snapshot=snapshot.model_copy(deep=True),
            )
        res = resources.clone()
        sbsess = _load_smoking_bay_from_resources(snapshot, res)
        assert sbsess is not None
        effective_slice: ArcSlice = "slice2" if sbsess.state.slice_unlocked >= 2 else "slice1"
        k1, k3 = _merged_smoking_bay_ledgers(res, sbsess)
        staged = ArcSliceSnapshot(
            arc="smoking_bay",
            slice=effective_slice,
            snapshot_json=dump_smoking_bay_session(sbsess),
            messages=list(snapshot.messages),
        )
        return ArcResumeOutcome(
            arc="smoking_bay",
            present=True,
            effective_slice=effective_slice,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=list(staged.messages),
        )

    def validate_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ValidatedArcCommand:
        if request.method in self.descriptor.slice2_advance_methods:
            reject_destructive_params(
                request.params,
                arc="smoking_bay",
                method=request.method,
                code_prefix="destructive_smoking_bay_transition_rejected",
            )
            if request.params:
                extra = sorted(request.params)
                raise ArcInvalidParamsError(
                    f"unexpected_smoking_bay_entry_params:{','.join(extra)}",
                    code="unexpected_smoking_bay_entry_params",
                    arc="smoking_bay",
                    method=request.method,
                )
            return ValidatedArcCommand(
                arc="smoking_bay",
                method=request.method,
                canonical_method=request.method,
                params={},
                hub_hook=request.hub_hook,
                is_slice_advance=True,
            )

        effective_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_SMOKING_BAY_SLICES else "slice1"
        allowed = self.descriptor.allowed_methods_by_slice.get(effective_slice, frozenset())
        if request.method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_smoking_bay_method:{request.method}",
                code="unknown_smoking_bay_method",
                arc="smoking_bay",
                method=request.method,
            )
        reject_destructive_params(
            request.params,
            arc="smoking_bay",
            method=request.method,
            code_prefix="destructive_smoking_bay_transition_rejected",
        )
        schema = _SMOKING_BAY_PARAM_SCHEMAS[request.method]
        validated = validate_typed_params(
            schema,
            request.params,
            arc="smoking_bay",
            method=request.method,
            code_prefix="invalid_smoking_bay_params",
        )
        return ValidatedArcCommand(
            arc="smoking_bay",
            method=request.method,
            canonical_method=request.method,
            params=validated.model_dump(),
            hub_hook=request.hub_hook,
            is_combat_launch=(request.method == self.descriptor.combat_launch_method),
        )

    def apply_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ArcCommandOutcome:
        validated = self.validate_command(snapshot, resources, request)
        if validated.is_slice_advance:
            entry_out = self.enter(
                snapshot,
                resources,
                ArcEntryRequest(method=request.method, advance_slice2=True, params=dict(request.params)),
            )
            return ArcCommandOutcome(
                arc="smoking_bay",
                method=request.method,
                activate_arc=entry_out.activate_arc,
                staged_snapshot=entry_out.staged_snapshot,
                resource_delta=entry_out.resource_delta,
                messages=entry_out.messages,
                rng_state=entry_out.rng_state,
            )

        if validated.is_combat_launch:
            setup_out = self.setup_combat(
                snapshot,
                resources,
                ArcCombatSetupRequest(encounter_id=validated.params["encounter_id"]),
            )
            return ArcCommandOutcome(
                arc="smoking_bay",
                method=request.method,
                activate_arc=setup_out.activate_arc,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
                rng_state=setup_out.rng_state,
            )

        res = resources.clone()
        sbsess = _load_smoking_bay_from_resources(snapshot, res)
        if sbsess is None:
            sbsess = _create_fresh_smoking_bay_from_resources(res, "slice1")

        xp_before = sbsess.state.party_xp
        gp_before = sbsess.state.party_gp
        rounds_before = sbsess.state.elapsed_rounds
        method = validated.canonical_method
        params = validated.params
        rest_recovery: ArcRestRecoveryKind = "none"
        update_last_rest_round = False
        hero_updates: dict[str, ArcHeroDelta] = {}
        note = ""

        try:
            if method == "travel_to":
                note = sbsess.travel_to(str(params["destination"]))
            elif method == "unlock_slice2":
                note = sbsess.unlock_slice2()
            elif method == "short_rest":
                note = sbsess.short_rest()
                rest_recovery = "short"
            elif method == "long_rest":
                note = sbsess.long_rest()
                rest_recovery = "long"
                update_last_rest_round = True
            elif method == "wait_for_full_moon":
                note = sbsess.wait_for_full_moon()
            elif method == "activate_water_breathing":
                note = sbsess.activate_water_breathing(via=params["via"])
            elif method == "cast_spell_with_viz":
                note = sbsess.cast_spell_with_viz(
                    spell_level=int(params["spell_level"]),
                    spell_id=str(params["spell_id"]),
                )
            elif method == "sell_viz_mazardan":
                note = sbsess.sell_viz_mazardan(int(params["amount"]))
            elif method == "join_viz_club":
                note = sbsess.join_viz_club(by_invitation=bool(params["by_invitation"]))
            elif method == "craft_viz_item":
                note = sbsess.craft_viz_item(
                    str(params["item_id"]),
                    viz_to_spend=int(params["viz_to_spend"]),
                )
            elif method == "attend_neptar_funeral":
                note = sbsess.attend_neptar_funeral(pledge_vengeance=bool(params["pledge_vengeance"]))
            elif method == "resolve_maelstrom_stealth":
                note = sbsess.resolve_maelstrom_0909(outcome="calmed_stealth")
            elif method == "salvage_imperial_stealth":
                note = sbsess.salvage_imperial_fleet_1112(mode="stealth_hull_dive")
            elif method == "salvage_ochre_lagoon":
                note = sbsess.salvage_ochre_lagoon_1816()
            elif method == "resolve_ochre_ship":
                note = sbsess.resolve_ochre_ship_2618(mode=params["mode"])
            elif method == "harvest_mermaid_full_moon":
                note = sbsess.harvest_mermaid_full_moon_2114(mode=params["mode"])
            elif method == "infuse_pillars_2410":
                note = sbsess.infuse_pillars_2410(count=int(params["count"]))
            elif method == "resolve_azure_grottos":
                note = sbsess.resolve_azure_grottos_2416(mode=params["mode"])
            elif method == "survey_crystalline_2714":
                note = sbsess.survey_crystalline_2714()
            elif method == "seal_crystalline_2714":
                note = sbsess.resolve_crystalline_2714(outcome="sealed_with_pillars")
            elif method == "resolve_dragon_turtle":
                note = sbsess.resolve_dragon_turtle_1914(
                    mode=params["mode"],
                    tribute_gp=int(params["tribute_gp"]),
                )
        except (ValueError, KeyError) as exc:
            raise ArcTransitionRejectedError(str(exc), arc="smoking_bay", method=request.method) from exc

        effective_slice: ArcSlice = "slice2" if sbsess.state.slice_unlocked >= 2 else "slice1"
        messages = [note] if note else [current_description(sbsess)]
        xp_delta = max(0, int(sbsess.state.party_xp) - int(xp_before))
        gp_delta = int(sbsess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(sbsess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_smoking_bay_ledgers(res, sbsess)

        staged = ArcSliceSnapshot(
            arc="smoking_bay",
            slice=effective_slice,
            snapshot_json=dump_smoking_bay_session(sbsess),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="smoking_bay",
            method=request.method,
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                elapsed_rounds_delta=rounds_delta,
                rest_recovery=rest_recovery,
                update_last_rest_round=update_last_rest_round,
                hero_updates=hero_updates,
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=list(messages),
        )

    def project_view(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcProjectionRequest,
    ) -> ArcProjectionOutcome:
        res = resources.clone() if snapshot.snapshot_json else resources
        sbsess = _load_smoking_bay_from_resources(snapshot, res) if snapshot.snapshot_json else None
        sb_in_slice2 = (snapshot.slice == "slice2" or (sbsess is not None and sbsess.state.slice_unlocked >= 2)) and bool(snapshot.snapshot_json)

        available_options: list[ArcProjectedOption] = []
        if not sb_in_slice2:
            available_options.append(
                ArcProjectedOption(
                    id="blackmarsh_smoking_bay_slice1",
                    arc="smoking_bay",
                    slice="slice1",
                    title="Smoking Bay — Maelstrom, Wrecks & Search Ship",
                    subtitle="Maelstrom Water Elemental, King Neptar's Funeral, Imperial Wreck Fleet & Ochre Search Ship",
                    level_band=[8, 10],
                    map_url=SMOKING_BAY_MAP_URL,
                    started=(snapshot.slice == "slice1" and bool(snapshot.snapshot_json)),
                    active=(request.active_arc == "smoking_bay" and snapshot.slice == "slice1"),
                    launch_intent=ArcLaunchIntentSpec(
                        arc="hub",
                        method="enter_smoking_bay",
                        params={"slice": "slice1"},
                    ),
                )
            )
        available_options.append(
            ArcProjectedOption(
                id="blackmarsh_smoking_bay_slice2",
                arc="smoking_bay",
                slice="slice2",
                title="Smoking Bay — Azure Court & Abyssal Viz",
                subtitle="Moonlit Mermaid Viz, Six Submerged Pillars, Azure King's Grottos, Crystalline Skeleton & Dragon Turtle",
                level_band=[10, 12],
                map_url=SMOKING_BAY_SLICE2_MAP_URL,
                started=sb_in_slice2,
                active=(request.active_arc == "smoking_bay" and snapshot.slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_smoking_bay",
                    params={"slice": "slice2"},
                ),
            )
        )

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none" and request.at_castle_hub:
            sb_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_SMOKING_BAY_SLICES else "slice1"
            resume_part = "Outer Bay" if sb_slice == "slice1" else "Deep Bay"
            hub_hooks.append(
                ArcProjectedAction(
                    id="hub:smoking_bay:enter",
                    label=f"Smoking Bay Exploration & Viz (Resume — {resume_part})" if snapshot.snapshot_json else "Smoking Bay Exploration & Viz (Levels 8–12)",
                    detail=(
                        "Western Maelstrom, King Neptar's Funeral, Sunken Imperial Fleet, Ochre Search Ship, "
                        "Moonlit Mermaid Isle, Submerged Pillars, Azure Grottos, Crystalline Trench & Dragon Turtle."
                    ),
                    arc="hub",
                    method="enter_smoking_bay",
                    params={"slice": sb_slice},
                    variant="travel",
                )
            )

        arc_view = _build_smoking_bay_view_dict(res, sbsess, list(snapshot.messages)) if sbsess is not None else None
        return ArcProjectionOutcome(
            arc="smoking_bay",
            available_options=available_options,
            hub_hooks=hub_hooks,
            arc_view=arc_view,
            can_advance_slice2=(sbsess is not None and sbsess.state.slice_unlocked < 2),
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        res = resources.clone()
        sbsess = _load_smoking_bay_from_resources(snapshot, res)
        if sbsess is None:
            sbsess = _create_fresh_smoking_bay_from_resources(res, "slice1")
        effective_slice: ArcSlice = "slice2" if sbsess.state.slice_unlocked >= 2 else "slice1"

        enc_id = request.encounter_id
        spec = ENCOUNTER_SPECS.get(enc_id)
        if spec is None:
            raise ArcTransitionRejectedError(
                f"unknown_smoking_bay_encounter:{enc_id}",
                code="unknown_smoking_bay_encounter",
                arc="smoking_bay",
                method="start_tactical_combat",
            )
        enemies = list(spec["enemies"])
        if enc_id == "encounter.bmsb.2714_skeleton":
            boss_id = (
                "crystalline_skeleton_colossus"
                if sbsess.state.crystalline_stage == "complete"
                else "crystalline_skeleton_partial"
            )
            enemies[0] = (
                "crystalline_boss",
                "Crystalline Skeleton Colossus" if boss_id.endswith("colossus") else "Partial Crystalline Skeleton",
                boss_id,
            )

        combatant_specs = [
            ArcCombatantSpec(
                actor_id=eid,
                name=ename,
                creature_ref=f"smoking_bay:{cid}",
            )
            for eid, ename, cid in enemies
        ]
        underwater: ArcUnderwaterConfig | None = None
        if spec["underwater"]:
            rough = bool(spec["rough_water"]) and not sbsess.has_pillar_tier(2) and not sbsess.state.maelstrom_calmed
            underwater = ArcUnderwaterConfig(
                depth_feet=int(spec["depth_feet"]),
                rough_water=rough,
                pillar_blessing_active=sbsess.has_pillar_tier(1),
                water_breathing_active=sbsess.has_water_breathing_active(),
                has_cloak_of_the_tides="cloak_of_the_tides" in sbsess.state.viz.permanent_items,
                has_trident_of_the_reef="trident_of_the_reef_plus1" in sbsess.state.viz.permanent_items,
            )

        msg = f"Engaged {spec['title']}!"
        staged = ArcSliceSnapshot(
            arc="smoking_bay",
            slice=effective_slice,
            snapshot_json=dump_smoking_bay_session(sbsess),
            messages=[msg],
        )
        k1, k3 = _merged_smoking_bay_ledgers(res, sbsess)
        return ArcCombatSetupOutcome(
            arc="smoking_bay",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                sync_gold=True,
                k1_factions=k1,
                k3_travel=k3,
            ),
            combat_setup=ArcCombatSetup(
                arc="smoking_bay",
                encounter_id=enc_id,
                title=str(spec["title"]),
                combatant_specs=combatant_specs,
                can_withdraw=True,
                underwater=underwater,
            ),
            messages=[msg],
        )

    def settle_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        if not result.won:
            note = f"Defeated in {result.title}. The party regroups safely to prepare another approach."
            staged = ArcSliceSnapshot(
                arc="smoking_bay",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="smoking_bay",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        res = resources.clone()
        sbsess = _load_smoking_bay_from_resources(snapshot, res)
        if sbsess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="smoking_bay",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="smoking_bay",
                    slice=snapshot.slice,
                    snapshot_json=snapshot.snapshot_json,
                    messages=[note],
                ),
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        xp_before = sbsess.state.party_xp
        gp_before = sbsess.state.party_gp
        rounds_before = sbsess.state.elapsed_rounds
        sb_note = settle_smoking_bay_victory(sbsess, result.encounter_id)
        # Read after settlement: winning here may itself unlock Slice 2.
        effective_slice: ArcSlice = "slice2" if sbsess.state.slice_unlocked >= 2 else "slice1"
        messages = [f"Victory in {result.title}!", sb_note]
        xp_delta = max(0, int(sbsess.state.party_xp) - int(xp_before))
        gp_delta = int(sbsess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(sbsess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_smoking_bay_ledgers(res, sbsess)

        staged = ArcSliceSnapshot(
            arc="smoking_bay",
            slice=effective_slice,
            snapshot_json=dump_smoking_bay_session(sbsess),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="smoking_bay",
            outcome_kind="victory",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                recover_all_downed_to_1hp=True,
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                elapsed_rounds_delta=rounds_delta,
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=messages,
        )

    def retreat_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        if not (result.can_retreat_bluff or result.can_withdraw):
            raise ArcTransitionRejectedError(
                "retreat_not_available",
                code="retreat_not_available",
                arc="smoking_bay",
                method="retreat",
            )
        note = f"Surfaced and withdrew from {result.title} back to the charter vessel."
        staged = ArcSliceSnapshot(
            arc="smoking_bay",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="smoking_bay",
            outcome_kind="retreat",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )

    def concede_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
        *,
        confirmed: bool,
        all_players_downed: bool,
    ) -> ArcSettlementOutcome:
        if confirmed is not True:
            raise ArcTransitionRejectedError(
                "confirmation_required",
                code="confirmation_required",
                arc="smoking_bay",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "accept_defeat_unavailable",
                code="accept_defeat_unavailable",
                arc="smoking_bay",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party regroups safely to rest and prepare another approach."
        staged = ArcSliceSnapshot(
            arc="smoking_bay",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="smoking_bay",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_smoking_bay_adapter() -> SmokingBayArcAdapter:
    """Return a fresh `SmokingBayArcAdapter` instance for registry registration."""
    return SmokingBayArcAdapter()
