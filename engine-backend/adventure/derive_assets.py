"""Derive an asset manifest from gameplay IR. Never hand-edit the result."""

from __future__ import annotations

from typing import Any

from adventure.ir import AdventureIR, EncounterTerrain, Location

# Tone contract for this fixture. Later adventures infer style from source text.
_MUNDANE_STYLE = {
    "palette": ["wet_stone_grey", "rot_black", "rust_brown", "tallow_yellow"],
    "lighting": "low, single_source, damp",
    "register": "mundane",
    "period_cues": ["pre_industrial", "timber_and_iron", "water_powered"],
    "forbidden": ["glowing_runes", "crystal", "ornate_armour", "heroic_scale"],
}

_HOLLOWBECK_STYLE = {
    "palette": [
        "wet_slate",
        "peat_brown",
        "bone_grey",
        "tallow_yellow",
        "birch_white",
    ],
    "lighting": "overcast_exterior, lantern_interior, no_ambient_underground",
    "register": "mundane",
    "period_cues": ["pre_industrial", "fieldstone", "timber", "iron", "hand_tools"],
    "forbidden": [
        "glowing_runes",
        "ornate_armour",
        "heroic_scale",
        "arcane_geometry",
        "skull_motif_decoration",
    ],
}

_ICON_ONLY_TYPES = {"key", "currency", "treasure"}
_ARENA_GRIDS = {
    "encounter.dogs": "8x8",
    "encounter.bandits": "12x10",
    "encounter.kessel": "10x10",
}


def _suffix(node_id: str) -> str:
    return node_id.split(".", 1)[-1]


def _motifs(seed: str) -> list[str]:
    parts = [part.strip(" .") for part in seed.replace("\n", " ").split(".") if part.strip()]
    if not parts:
        return [seed.strip()]
    return [parts[0].lower().replace(" ", "_")[:48]]


def _elevation_ids(terrain: EncounterTerrain) -> list[str]:
    names: list[str] = []
    for item in terrain.elevation:
        if isinstance(item, str):
            names.append(item)
        else:
            names.append(item.id)
    return names


def _cover_ids(terrain: EncounterTerrain) -> list[str]:
    if terrain.cover is None or terrain.cover == "none":
        return []
    return [f"barricade_{item.at.removeprefix('ledge_')}" for item in terrain.cover]


def _reuse_key(location: Location, arena_playable: bool, mill: bool) -> str | None:
    if location.reuse_key is not None:
        return location.reuse_key
    if not mill:
        if location.site == "site.village" and location.id in {
            "loc.tavern",
            "loc.chapel",
        }:
            return "village_interior"
        if location.id == "loc.m3":
            return "mine_wet"
        if location.site == "site.mine" and location.water_depth == "none":
            return "mine_dry"
        return None
    if location.water_depth == "none" and not arena_playable:
        return "mill_interior_dry"
    if location.water_depth in {"ankle", "knee"} and arena_playable:
        return "mill_interior_wet"
    return None


def derive_manifest(ir: AdventureIR) -> dict[str, Any]:
    """IR minus any hand-written manifest → deterministic asset list."""
    mill = ir.adventure.id == "adv.drowned_mill"
    encounter_by_location = {item.location: item for item in ir.encounters}
    obstacles_by_location = {item.location: item for item in ir.obstacles}

    environments: list[dict[str, Any]] = []
    for location in ir.locations:
        encounter = encounter_by_location.get(location.id)
        arena_playable = encounter is not None
        env: dict[str, Any] = {
            "id": f"asset.env.{_suffix(location.id)}",
            "derived_from": location.id,
            "kind": _env_kind(location, arena_playable, obstacles_by_location.get(location.id) is not None),
            "motifs": _motifs(location.description_seed),
            "arena_playable": arena_playable,
            "navigable": True,
        }
        reuse = _reuse_key(location, arena_playable, mill)
        if reuse:
            env["reuse_key"] = reuse
        if location.id == "loc.loft":
            env["note"] = "Deliberately bare. Do not furnish."
        if location.id == "loc.sluice_gate":
            env["interactive_focus"] = "obstacle.sluice"
            env["state_variants"] = [
                {"state": "closed", "default": True},
                {"state": "open", "triggered_by": "flag.sluice_open"},
            ]
        if arena_playable and encounter is not None:
            terrain = encounter.terrain
            spec: dict[str, Any] = {
                "water_depth": terrain.water_depth or location.water_depth,
                "elevation_features": _elevation_ids(terrain),
                "cover_features": _cover_ids(terrain),
                "approx_grid": terrain.approx_grid or _ARENA_GRIDS.get(encounter.id, "10x10"),
            }
            if terrain.water_depth_when:
                spec["water_depth_variant"] = dict(terrain.water_depth_when)
            if encounter.id == "encounter.bandits":
                spec["sightlines"] = "ledges_overlook_water"
            env["arena_spec"] = spec
            if terrain.water_depth_when:
                env["state_variants"] = [
                    {"state": "water_low", "default": True},
                    {
                        "state": "water_high",
                        "triggered_by": next(iter(terrain.water_depth_when)),
                    },
                ]
        if location.id == "loc.wheel_pit":
            env["state_variants"] = [
                {"state": "wheel_jammed", "default": True},
                {"state": "wheel_turning", "triggered_by": "flag.wheel_running"},
            ]
        environments.append(env)

    characters: list[dict[str, Any]] = []
    for actor in ir.actors:
        if actor.role == "corpse":
            characters.append(
                {
                    "id": "asset.char.miller_corpse",
                    "derived_from": actor.id,
                    "kind": "set_dressing_body",
                    "outputs": ["world_model"],
                    "searchable_affordance": True,
                }
            )
            continue
        characters.append(
            {
                "id": f"asset.char.{_suffix(actor.id)}",
                "derived_from": actor.id,
                "kind": "npc",
                "outputs": ["portrait", "world_model"],
                "combat_capable": actor.combatant,
                "traits": list(actor.condition),
                "pose_states": ["wedged_hiding", "seated_talking"],
                "note": "Non-combatant. Does not need an attack animation set.",
            }
        )

    seen_stats: set[str] = set()
    for encounter in ir.encounters:
        for stat_ref, stats in encounter.stats.items():
            if stat_ref in seen_stats:
                continue
            seen_stats.add(stat_ref)
            suffix = _suffix(stat_ref)
            if encounter.shape == "solo_boss":
                characters.append(
                    {
                        "id": f"asset.creature.{suffix}",
                        "derived_from": stat_ref,
                        "kind": "boss",
                        "outputs": ["world_model", "combat_rig", "portrait"],
                        "scale": "medium_humanoid",
                        "animation_set": [
                            "idle_submerged",
                            "move_wading",
                            "melee_attack",
                            "ability_undertow",
                            "hurt",
                            "die",
                            "walk_away",
                        ],
                        "ability_visual": {
                            "ref": "ability.undertow",
                            "requirement": (
                                "The pull and the hold-under must be legible "
                                "from the grid."
                            ),
                        },
                    }
                )
            elif stats.ranged:
                characters.append(
                    {
                        "id": f"asset.creature.{suffix}",
                        "derived_from": stat_ref,
                        "kind": "combatant",
                        "outputs": ["world_model", "combat_rig"],
                        "scale": "medium_humanoid",
                        "animation_set": [
                            "idle",
                            "move",
                            "ranged_attack",
                            "reload",
                            "hurt",
                            "surrender",
                            "die",
                        ],
                        "variants": next(
                            spec.count
                            for spec in encounter.combatants
                            if spec.stat_ref == stat_ref
                        ),
                        "equipment_visible": ["crossbow", "river_leathers"],
                        "reuse_key": "humanoid_bandit",
                    }
                )
            else:
                characters.append(
                    {
                        "id": f"asset.creature.{suffix}",
                        "derived_from": stat_ref,
                        "kind": "combatant",
                        "outputs": ["world_model", "combat_rig"],
                        "scale": "small_quadruped",
                        "animation_set": ["idle", "move", "melee_attack", "hurt", "die"],
                        "variants": next(
                            spec.count
                            for spec in encounter.combatants
                            if spec.stat_ref == stat_ref
                        ),
                        "reuse_key": "beast_small_quadruped",
                    }
                )

    seen_srd: set[str] = set()
    for encounter in ir.encounters:
        for spec in encounter.combatants:
            if not spec.srd_ref or spec.srd_ref in seen_srd:
                continue
            seen_srd.add(spec.srd_ref)
            stem = spec.srd_ref.lower().replace(" ", "_")
            characters.append(
                {
                    "id": f"asset.creature.{stem}",
                    "derived_from": f"srd:{spec.srd_ref}",
                    "kind": "combatant",
                    "outputs": ["world_model", "combat_rig"],
                    "srd_ref": spec.srd_ref,
                    "animation_set": ["idle", "move", "melee_attack", "hurt", "die"],
                    "note": "Burial clothes, not armoured warriors.",
                }
            )

    props: list[dict[str, Any]] = []
    seen_items: set[str] = set()
    for container in ir.containers:
        props.append(
            {
                "id": f"asset.prop.{_suffix(container.id)}",
                "derived_from": container.id,
                "kind": "interactable",
                "outputs": ["world_model"],
                "state_variants": ["locked", "open"],
            }
        )
    for item in ir.items:
        if item.id in seen_items:
            continue
        seen_items.add(item.id)
        icon_only = item.type in _ICON_ONLY_TYPES and item.type != "quest_item"
        world_model = (
            not item.icon_only
            if item.icon_only is not None
            else item.id not in {"item.strongbox_key", "item.foremans_seal", "item.silver_sixty"}
        )
        outputs = ["inventory_icon"]
        if world_model:
            outputs.insert(0, "world_model")
        if item.type == "quest_item" and "ledger" in item.id:
            outputs.append("document_page")
        entry: dict[str, Any] = {
            "id": f"asset.prop.{_suffix(item.id)}",
            "derived_from": item.id,
            "kind": (
                "currency"
                if item.type == "currency"
                else "carryable_readable"
                if "document_page" in outputs
                else "carryable"
            ),
            "outputs": outputs,
        }
        if not world_model:
            entry["world_model"] = False
        if item.type == "currency":
            entry["reuse_key"] = "currency_silver"
        if item.id == "item.strongbox_key":
            entry["note"] = "Never seen in world. Icon only. Do not over-produce."
        props.append(entry)

    style = (
        ir.adventure.style.model_dump(by_alias=True)
        if ir.adventure.style is not None
        else dict(_MUNDANE_STYLE if mill else _HOLLOWBECK_STYLE)
    )
    return {
        "style": style,
        "site_map": [
            {
                "id": "asset.map.mill" if mill else ("asset.map.overland" if ir.sites else f"asset.map.{_suffix(ir.adventure.id)}"),
                "derived_from": ir.adventure.id,
                "kind": "site_map",
                "generated_from": "travel" if ir.travel is not None else "location_graph",
                "nodes": len(ir.sites) if ir.sites else len(ir.locations),
                "requirements": [
                    "vertical_relationship_visible",
                    "water_extent_shown",
                    *(
                        [{"blocked_exit_marked": "obstacle.sluice"}]
                        if mill
                        else ([{"node_locked_state_visible": "site.mine"}] if any(s.id == "site.mine" for s in ir.sites) else [])
                    ),
                ],
            }
        ],
        "environments": environments,
        "characters": characters,
        "props": props,
    }


def _env_kind(location: Location, arena: bool, mechanism: bool) -> str:
    if location.env_kind:
        return location.env_kind
    if mechanism:
        return "interior_mechanism"
    if location.water_depth == "none" and location.id == "loc.loft":
        return "interior_dry_empty"
    if location.water_depth == "none" and location.id == "loc.millers_room":
        return "interior_dry_small"
    if location.water_depth == "none":
        return "interior_dry"
    if arena and location.water_depth in {"knee", "chest", "waist"}:
        return "interior_deep_water"
    return "interior_shallow_water"
