"""Build a GameSession arena from an IR encounter. Deterministic layout."""

from __future__ import annotations
from dataclasses import replace

from combat import apply_kind_stats
from game import GameSession, _hero
from models import Facing, GameState, PartySlot, SceneryPlacement, Unit, UnitKind, Vec2, Vec3
from srd.character import unit_from_character
from srd.sheets import apply_sheet

from adventure.ir import Actor, CreatureStats, Encounter
from adventure.progression import apply_class_level
from adventure.srd_ref import resolve_creature

_KIND_BY_STAT: dict[str, UnitKind] = {
    "creature.scavenger_dog": "scavenger_dog",
    "creature.river_bandit": "river_bandit",
    "creature.kessel": "kessel",
}

_SPEED_FEET = {"fast": 40, "medium": 30, "slow": 20}

# Fixture placeholders do not list ability scores. Kessel's +5 attack is treated
# as STR 16 (+3) + PB 2 for contested undertow escapes.
_IMPLIED_STR = {
    "creature.scavenger_dog": 12,
    "creature.river_bandit": 12,
    "creature.kessel": 16,
}
_IMPLIED_DEX = {
    "creature.scavenger_dog": 15,
    "creature.river_bandit": 14,
    "creature.kessel": 12,
}


def parse_damage(expr: str) -> tuple[int, int]:
    text = expr.strip().lower()
    if "d" not in text:
        raise ValueError(f"Unparseable damage: {expr}")
    count_s, die_s = text.split("d", 1)
    return int(count_s or "1"), int(die_s)


def _apply_fixture_stats(unit: Unit, stats: CreatureStats, stat_ref: str) -> Unit:
    dice, die = parse_damage(stats.damage)
    speed_feet = _SPEED_FEET.get(stats.speed or "medium", 30)
    squares = float(speed_feet // 5)
    unit.armor_class = stats.armour
    unit.hp_max = stats.hitpoints
    unit.hp = stats.hitpoints
    unit.attack_bonus = stats.attack_bonus
    unit.melee_attack = stats.attack_bonus
    unit.melee_defense = stats.armour
    unit.damage_dice = dice
    unit.damage_die = die
    unit.damage_modifier = 0
    unit.melee_damage = 0
    unit.speed_feet = speed_feet
    unit.movement_max = squares
    unit.movement_remaining = squares
    unit.action_available = True
    unit.strength = _IMPLIED_STR.get(stat_ref, 10)
    unit.dexterity = _IMPLIED_DEX.get(stat_ref, 10)
    unit.constitution = 10
    if stats.ranged:
        unit.attack_kind = "ranged_weapon"
        unit.attack_name = "Crossbow"
        unit.range_feet = 80
        unit.projectile_asset = "crossbow_bolt"
        unit.projectile_style = "missile"
        unit.damage_type = "piercing"
    else:
        unit.attack_kind = "melee"
        unit.attack_name = "Bite" if "dog" in stat_ref else "Slam"
        unit.range_feet = 5
        unit.damage_type = "piercing" if "dog" in stat_ref else "bludgeoning"
    if stat_ref == "creature.kessel":
        unit.attack_name = "Boat hook"
        unit.size = "medium"
    if "dog" in stat_ref:
        unit.size = "small"
        unit.creature_type = "beast"
    return unit


DEFAULT_PARTY: tuple[tuple[str, str, UnitKind], ...] = (
    ("fighter-1", "Fighter", "fighter"),
    ("mage-1", "Mage", "mage"),
    ("cleric-1", "Cleric", "cleric"),
    ("rogue-1", "Elf Rogue", "elf_rogue"),
)


def _party_units(
    tiles: list[tuple[int, int]],
    facing: Facing,
    hp: dict[str, tuple[int, int]],
    party: list[PartySlot] | None = None,
    party_level: int = 1,
) -> list[Unit]:
    slots = party or [
        PartySlot(id=unit_id, name=name, kind=kind)
        for unit_id, name, kind in DEFAULT_PARTY
    ]
    if not slots:
        raise ValueError("Party is empty")
    if len(slots) > len(tiles):
        raise ValueError("Party is larger than the arena spawn row")
    units: list[Unit] = []
    for slot, tile in zip(slots, tiles, strict=False):
        if slot.record is not None:
            unit = unit_from_character(slot.record, tile, facing, unit_id=slot.id)
        else:
            unit = _hero(slot.id, slot.name, slot.kind, tile, facing)
        if party_level > 1:
            apply_class_level(unit, party_level)
        current, maximum = hp.get(slot.id, (unit.hp, unit.hp_max))
        unit.hp_max = maximum
        unit.hp = max(0, min(current, maximum))
        units.append(unit)
    return units


def load_encounter(
    session: GameSession,
    encounter: Encounter,
    *,
    party_hp: dict[str, tuple[int, int]],
    water_depth: str,
    party: list[PartySlot] | None = None,
    party_level: int = 1,
    winch_flank: bool = False,
    escort: list[str] | None = None,
    alarm: bool = False,
    actors: dict[str, Actor] | None = None,
    flank: bool = False,
) -> None:
    if encounter.id == "encounter.dogs":
        _load_dogs(session, encounter, party_hp, water_depth, party)
    elif encounter.id == "encounter.bandits":
        _load_bandits(session, encounter, party_hp, water_depth, party)
    elif encounter.id == "encounter.kessel":
        _load_kessel(session, encounter, party_hp, water_depth, party)
    else:
        _load_spec(
            session,
            encounter,
            party_hp,
            water_depth,
            party,
            party_level=party_level,
            winch_flank=winch_flank,
            escort=escort or [],
            alarm=alarm,
            actors=actors or {},
            flank=flank,
        )
    swimming = frozenset(encounter.terrain.swimming_tiles)
    if any(not session.grid.in_bounds(x, y) for x, y in swimming):
        raise ValueError('Authored swimming tiles must be inside the encounter grid.')
    session.grid = replace(session.grid, swimming_tiles=swimming)
    session.water_tiles.update(swimming)
    session.tactical_interactions = [row.model_copy(deep=True) for row in encounter.interactions]
    session.interaction_loot = {}
    session.clear_combat_log()
    session.arena_encounter_id = encounter.id
    session.mark_arena_started()


def _enemy(
    unit_id: str,
    name: str,
    stat_ref: str,
    stats: CreatureStats,
    tile: tuple[int, int],
    facing: Facing,
    kind: UnitKind | None = None,
) -> Unit:
    resolved = kind or _KIND_BY_STAT[stat_ref]
    unit = Unit(
        id=unit_id,
        name=name,
        kind=resolved,
        controller="ai",
        position=Vec3(x=tile[0], y=tile[1], z=0),
        facing=facing,
    )
    # Authored fixture equipment; never derive armor from an AC number.
    unit.recoverable_gear = {'creature.river_bandit': ['light_crossbow', 'leather'],
                             'creature.kessel': ['boat_hook']}.get(stat_ref, [])
    return _apply_fixture_stats(unit, stats, stat_ref)


def _scenery(unit_id: str, name: str, kind: UnitKind, tile: tuple[int, int]) -> Unit:
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name=name,
            kind=kind,
            controller="scenery",
            position=Vec3(x=tile[0], y=tile[1], z=0),
            facing="S",
        )
    )


def _load_dogs(
    session: GameSession,
    encounter: Encounter,
    party_hp: dict[str, tuple[int, int]],
    water_depth: str,
    party: list[PartySlot] | None = None,
) -> None:
    del water_depth
    width, height = 8, 8
    session.reset_arena(width, height)
    heap = {(3, 2), (4, 2), (3, 3), (4, 3)}
    session.elevation_tiles = set(heap)
    session.water_tiles = {
        (x, y)
        for x in range(width)
        for y in range(height)
        if (x, y) not in heap and y < 7
    }
    session.difficult_terrain = set(session.water_tiles)
    session.ai_policy = "chase"
    stats = encounter.stats["creature.scavenger_dog"]
    dog_tiles = [(3, 2), (4, 2), (3, 3)]
    dog_kinds: tuple[UnitKind, ...] = (
        "scavenger_dog",
        "scavenger_dog_lean",
        "scavenger_dog_brindle",
    )
    dogs = [
        _enemy(
            f"dog-{index + 1}",
            "Scavenger dog",
            "creature.scavenger_dog",
            stats,
            tile,
            "S",
            kind=dog_kinds[index],
        )
        for index, tile in enumerate(dog_tiles)
    ]
    party = _party_units([(2, 7), (3, 7), (4, 7), (5, 7)], "N", party_hp, party)
    session.units = {unit.id: unit for unit in party + dogs}


def _load_bandits(
    session: GameSession,
    encounter: Encounter,
    party_hp: dict[str, tuple[int, int]],
    water_depth: str,
    party: list[PartySlot] | None = None,
) -> None:
    del water_depth
    width, height = 12, 10
    session.reset_arena(width, height)
    north = {(x, 0) for x in range(width)}
    south = {(x, 9) for x in range(width)}
    session.elevation_tiles = north | south
    from dataclasses import replace
    # Authored three-foot ledges: story/fixture-drowned-mill.md, B2.
    # Climbing, rules/SRD_CC_v5.2.pdf; flat map art does not invent height.
    session.grid = replace(session.grid, heights=tuple((x,y,3) for x,y in sorted(north|south)))
    session.water_tiles = {
        (x, y) for x in range(width) for y in range(1, 9)
    }
    session.difficult_terrain = set(session.water_tiles)
    # B2 has a barricade beside each bandit, one pair on each dry ledge.
    sacks = [(4, 0), (5, 0), (7, 9), (8, 9)]
    scenery = [
        _scenery(f"sacks-{index + 1}", "Grain sacks", "grain_sacks", tile)
        for index, tile in enumerate(sacks)
    ]
    session.cover_tiles = set(sacks)
    session.ai_policy = "hold_and_shoot"
    session.surrender_trigger = "one_combatant_down"
    stats = encounter.stats["creature.river_bandit"]
    bandits = [
        _enemy("bandit-1", "River bandit", "creature.river_bandit", stats, (6, 0), "S"),
        _enemy("bandit-2", "River bandit", "creature.river_bandit", stats, (6, 9), "N"),
    ]
    party = _party_units([(11, 3), (11, 4), (11, 5), (11, 6)], "W", party_hp, party)
    session.units = {unit.id: unit for unit in party + bandits + scenery}


def _load_kessel(
    session: GameSession,
    encounter: Encounter,
    party_hp: dict[str, tuple[int, int]],
    water_depth: str,
    party: list[PartySlot] | None = None,
) -> None:
    del water_depth
    width, height = 10, 10
    session.reset_arena(width, height)
    rim = {(9, y) for y in range(height)}
    session.elevation_tiles = set(rim)
    session.water_tiles = {
        (x, y) for x in range(width) for y in range(height) if (x, y) not in rim
    }
    session.difficult_terrain = set(session.water_tiles)
    session.ai_policy = "stay_in_water"
    stats = encounter.stats["creature.kessel"]
    boss = _enemy("kessel-1", "Kessel Vane", "creature.kessel", stats, (4, 5), "E")
    session.undertow_unit_id = boss.id
    uses = 1
    if stats.abilities:
        uses = stats.abilities[0].uses
    session.undertow_remaining = uses
    party = _party_units([(9, 3), (9, 4), (9, 5), (9, 6)], "W", party_hp, party)
    session.units = {unit.id: unit for unit in party + [boss]}


def parse_grid(spec: str | None) -> tuple[int, int]:
    text = (spec or "10x10").lower().replace("×", "x")
    width_s, height_s = text.split("x", 1)
    return max(6, int(width_s)), max(6, int(height_s))


def _srd_enemy(
    unit_id: str,
    srd_ref: str,
    tile: tuple[int, int],
    facing: Facing,
    *,
    hover_z: int = 0,
) -> Unit:
    kind = resolve_creature(srd_ref)
    unit = apply_sheet(
        Unit(
            id=unit_id,
            name=srd_ref,
            kind=kind,
            controller="ai",
            position=Vec3(x=tile[0], y=tile[1], z=hover_z),
            facing=facing,
        )
    )
    unit.hover_z = hover_z
    # Monsters → Gear, rules/SRD_CC_v5.2.pdf. Pact Blade is not physical loot.
    unit.recoverable_gear = {'Skeleton': ['shortbow', 'shortsword'],
        'Cultist': ['leather', 'sickle'], 'Cultist Fanatic': ['leather', 'holy_symbol']}.get(srd_ref, [])
    return unit


_BYSTANDER_KIND: dict[str, UnitKind] = {
    "actor.tam": "npc_tam",
    "actor.sela": "npc_sela",
    "actor.ned": "npc_ned",
    "actor.hessian": "npc_hessian",
}
_BYSTANDER_NAME: dict[str, str] = {
    "actor.tam": "Tam Vetch",
    "actor.sela": "Sela Corry",
    "actor.ned": "Ned",
    "actor.hessian": "The Southlander",
}


def _bystander(
    unit_id: str,
    actor_id: str,
    tile: tuple[int, int],
    actor: Actor | None = None,
) -> Unit:
    kind: UnitKind = (
        actor.bystander_kind  # type: ignore[assignment]
        if actor is not None and actor.bystander_kind
        else _BYSTANDER_KIND.get(actor_id, "npc_tam")
    )
    name = (
        actor.name
        if actor is not None and actor.name
        else _BYSTANDER_NAME.get(actor_id, actor_id.rsplit(".", 1)[-1].title())
    )
    unit = apply_sheet(
        Unit(
            id=unit_id,
            name=name,
            kind=kind,
            controller="ai",
            position=Vec3(x=tile[0], y=tile[1], z=0),
            facing="S",
        )
    )
    unit.bystander = True
    unit.attack_name = ""
    unit.action_available = False
    unit.hp_max = 8
    unit.hp = 8
    return unit


def _lantern(unit_id: str, tile: tuple[int, int]) -> Unit:
    unit = apply_kind_stats(
        Unit(
            id=unit_id,
            name="Hanging lantern",
            kind="hanging_lantern",
            controller="ai",
            position=Vec3(x=tile[0], y=tile[1], z=0),
            facing="S",
        )
    )
    unit.bystander = True
    unit.hp_max = 5
    unit.hp = 5
    return unit


# M1 keeps the ore near the zombies and the supplies beside the guard at
# (5, 3). The feature names stay attached to the same props if a layout moves.
_ADIT_CRATES = {(2, 2): "ore", (6, 3): "chest", (7, 3): "tools"}


def _cover_from_terrain(encounter: Encounter, width: int, height: int) -> set[tuple[int, int]]:
    cover: set[tuple[int, int]] = set()
    raw = encounter.terrain.cover
    if raw is None or raw == "none":
        return cover
    labels = [item.source if hasattr(item, "source") else str(item) for item in raw]
    joined = " ".join(labels).lower()
    if "headstone" in joined:
        cover.update((x, 2) for x in range(1, width - 1, 2))
    if "shelf" in joined:
        cover.update((1, y) for y in range(1, height - 1))
        cover.update((width - 2, y) for y in range(1, height - 1))
    if encounter.id == "encounter.adit" and "crates_half_cover" in labels:
        cover.update(_ADIT_CRATES)
    elif "crate" in joined or "timber" in joined:
        cover.update({(2, 2), (width - 3, 2), (2, height - 3)})
    if "spoil" in joined:
        cover.update((x, height // 2) for x in range(2, width - 2, 3))
    if "iron_door" in joined:
        cover.add((width // 2, 1))
    return cover


def project_scenery(state: GameState, session: GameSession, adventure_id: str, encounter: Encounter) -> None:
    """Decorate a fresh view, without changing the arena or consuming its RNG."""
    seen = None if state.visible_tiles is None else {(p.x, p.y) for p in state.visible_tiles}
    key = (adventure_id, encounter.id)
    if key == ("adv.drowned_mill", "encounter.bandits"):
        # These two ledges have measured heights on Grid, unlike generic raised tiles.
        for x, y, height in session.grid.heights:
            if seen is None or (x, y) in seen:
                state.support_heights_feet.setdefault(f"{x},{y}", height)
        for unit in state.units:
            if unit.kind != "grain_sacks" or unit.controller != "scenery" or unit.concealed:
                continue
            x, y = unit.position.x, unit.position.y
            if seen is None or (x, y) in seen:
                state.scenery_placements.append(SceneryPlacement(
                    feature_id=f"{encounter.id}/{unit.id}", family="grain_sacks",
                    tile=Vec2(x=x, y=y), facing="S" if y == 0 else "N",
                    anchor="unit", unit_id=unit.id,
                ))
        return

    if adventure_id == "adv.hollowbeck" and encounter.id in {
        "encounter.dig_floor", "encounter.pen_guard", "encounter.ghoul",
    }:
        from .hollowbeck_scenery import project_room

        project_room(state, session, encounter, seen)
        return

    # Bind the original fixture feature, not every tile in the combined cover layer.
    source = {
        ("adv.hollowbeck", "encounter.row_skeletons"): "headstones_half_cover",
        ("adv.hollowbeck", "encounter.adit"): "crates_half_cover",
    }.get(key)
    if not source or not isinstance(encounter.terrain.cover, list):
        return
    feature = next((f for f in encounter.terrain.cover if f.source == source), None)
    if feature is None:
        return
    single = encounter.model_copy(update={"terrain": encounter.terrain.model_copy(update={"cover": [feature]})})
    cells = _cover_from_terrain(single, state.width, state.height)
    occupied = {cell for u in state.units if u.controller == "scenery" for cell in u.occupied_cells()}
    reserved = {(i.x, i.y) for i in session.tactical_interactions} | occupied | session.void_tiles
    graves = source == "headstones_half_cover"
    for x, y in sorted(cells & session.cover_tiles):
        # Both rows face south from the north edge of the cover tile.
        pair = {(x, y), (x, y - 1)}
        if pair & reserved or (seen is not None and not pair <= seen):
            continue
        name = f"{x},{y}" if graves else _ADIT_CRATES[x, y]
        state.scenery_placements.append(SceneryPlacement(
            feature_id=f"{encounter.id}/{source}/{name}",
            family="headstone" if graves else "crate", tile=Vec2(x=x, y=y),
            facing="S", anchor="edge",
        ))


def _load_spec(
    session: GameSession,
    encounter: Encounter,
    party_hp: dict[str, tuple[int, int]],
    water_depth: str,
    party: list[PartySlot] | None,
    *,
    party_level: int,
    winch_flank: bool,
    escort: list[str],
    alarm: bool,
    actors: dict[str, Actor] | None = None,
    flank: bool = False,
) -> None:
    width, height = parse_grid(encounter.terrain.approx_grid)
    session.reset_arena(width, height)
    session.ai_policy = encounter.ai_policy or "tactical"
    session.cover_tiles = _cover_from_terrain(encounter, width, height) | set(encounter.terrain.cover_tiles)
    declarations = encounter.terrain.cover
    if isinstance(declarations, list):
        for feature in declarations:
            # Existing fixture layouts are deterministic. Preserve each feature's
            # declared degree rather than turning the purple tint into a wall.
            single = encounter.model_copy(deep=True)
            single.terrain.cover = [feature]
            degree = {'half':'half','three_quarters':'three_quarters','total':'total'}.get(feature.type)
            if degree:
                for x,y in _cover_from_terrain(single,width,height):
                    session.mechanical_cover[f'{x},{y}'] = degree
    for x, y in encounter.terrain.cover_tiles:
        session.mechanical_cover.setdefault(f'{x},{y}', 'half')
    session.elevation_tiles = set(encounter.terrain.elevation_tiles)
    session.water_tiles = set(encounter.terrain.water_tiles)
    session.difficult_terrain = set(encounter.terrain.difficult_tiles) | set(encounter.terrain.water_tiles)
    if encounter.terrain.void_tiles:
        session.void_tiles = set(encounter.terrain.void_tiles)

    if encounter.terrain.water_depth in {"knee", "ankle", "waist"} or water_depth in {
        "knee",
        "ankle",
        "waist",
    }:
        if not encounter.terrain.water_tiles:
            session.water_tiles = {
                (x, y) for x in range(width) for y in range(height) if y < height - 1
            }
            session.difficult_terrain.update(session.water_tiles)
    if "grave" in " ".join(encounter.terrain.hazards).lower():
        graves = {(x, 3) for x in range(2, width - 2, 3)}
        session.difficult_terrain.update(graves)
    if encounter.terrain.vertical or encounter.id == "encounter.specter":
        session.elevation_tiles.update(
            {(x, 0) for x in range(width)} | {(x, height - 1) for x in range(width)}
        )
    if encounter.id == 'encounter.specter':
        # M4 has a platform above an unmeasured shaft. Do not invent a fall depth.
        # The original grid layout reserves its central 2x2 for the shaft.
        session.void_tiles = {(x,y) for x in (width//2-1,width//2) for y in (height//2-1,height//2)}
    if encounter.id == "encounter.dig_floor":
        session.elevation_tiles = {(x, 2) for x in range(3, width - 3)}

    enemies: list[Unit] = []
    index = 0
    north_row = 1 if encounter.id != "encounter.specter" else 2
    for spec in encounter.combatants:
        count = max(1, spec.count)
        kind_name = spec.srd_ref or spec.stat_ref
        for n in range(count):
            index += 1
            if spec.x is not None and spec.y is not None:
                tile = (min(width - 1, spec.x + n), min(height - 1, spec.y))
            elif encounter.id == "encounter.row_skeletons":
                tile = (2 + n * 3, 3)
            elif encounter.id == "encounter.ghoul":
                tile = (width // 2, 1)
            elif encounter.id == "encounter.adit":
                tile = (2 + n, 2) if "Zombie" in kind_name else (width // 2, 3)
            elif encounter.id == "encounter.rats":
                tile = (3, 3) if n == 0 else (width - 4, 4)
            elif encounter.id == "encounter.specter":
                tile = (width // 2, height // 2)
            elif encounter.id == "encounter.pen_guard":
                tile = (width // 2, 2)
            elif encounter.id == "encounter.dig_floor":
                # n restarts for each creature spec; mixed cultist/zombie groups
                # must use the encounter-wide index to avoid stacking actors.
                tile = (3 + (index - 1) * 2, 4)
            elif encounter.id == "encounter.vale":
                if "Fanatic" in kind_name:
                    tile = (width // 2, 1)
                elif "Zombie" in kind_name:
                    tile = (width // 2 - 1 + n, 3)
                else:
                    tile = (2 + n * (width - 5), 4)
            else:
                tile = (2 + (index % max(1, width - 4)), north_row)
            hover = spec.hover_z or (2 if encounter.id == "encounter.specter" else 0)
            enemy_facing: Facing = spec.facing or "S"
            if spec.srd_ref:
                unit = _srd_enemy(
                    f"hb-{index}",
                    spec.srd_ref,
                    tile,
                    enemy_facing,
                    hover_z=hover,
                )
                if spec.kind:
                    unit.kind = spec.kind  # type: ignore[assignment]
                if spec.name:
                    unit.name = spec.name
                enemies.append(unit)
            elif spec.stat_ref in encounter.stats:
                resolved_kind: UnitKind | None = (
                    spec.kind  # type: ignore[assignment]
                    if spec.kind
                    else _KIND_BY_STAT.get(spec.stat_ref, "goblin")
                )
                enemies.append(
                    _enemy(
                        f"hb-{index}",
                        spec.name or spec.stat_ref,
                        spec.stat_ref,
                        encounter.stats[spec.stat_ref],
                        tile,
                        enemy_facing,
                        kind=resolved_kind,
                    )
                )
            if spec.recoverable_gear is not None:
                enemies[-1].recoverable_gear = list(spec.recoverable_gear)
            if alarm and "Cultist" in kind_name and "Fanatic" not in kind_name:
                enemies[-1].name = "Alerted cultist"

    bystanders: list[Unit] = []
    actor_lookup = actors or {}
    names = encounter.terrain.bystanders or []
    for i, actor_id in enumerate(names):
        tile = (1 + i, height - 3)
        if encounter.id == "encounter.pen_guard":
            tile = (2 + i, height - 2)
        if encounter.id == "encounter.dig_floor":
            tile = (width - 5 + i, 6)
        bystanders.append(_bystander(f"bystander-{i+1}", actor_id, tile, actor=actor_lookup.get(actor_id)))

    lanterns: list[Unit] = []
    if encounter.terrain.lighting_destructible:
        lanterns = [
            _lantern("lantern-1", (2, 1)),
            _lantern("lantern-2", (width - 3, 1)),
        ]

    resolved_approach = encounter.flank_approach if (flank and encounter.flank_approach) else encounter.approach
    if (winch_flank and encounter.id == "encounter.vale") or resolved_approach == "N":
        party_tiles = [(2, 1), (3, 1), (4, 1), (5, 1)]
        facing: Facing = "S"
    elif resolved_approach == "E":
        party_tiles = [(width - 1, max(0, height // 2 - 2 + i)) for i in range(4)]
        facing = "W"
    elif resolved_approach == "W":
        party_tiles = [(0, max(0, height // 2 - 2 + i)) for i in range(4)]
        facing = "E"
    else:
        party_tiles = [
            (max(1, width // 2 - 2 + i), height - 1) for i in range(4)
        ]
        facing = "N"
    heroes = _party_units(
        party_tiles, facing, party_hp, party, party_level=party_level
    )
    session.units = {
        unit.id: unit for unit in heroes + enemies + bystanders + lanterns
    }
    session.arena_dark = encounter.terrain.lighting in {"dark", "none_but_carried"}
    session.lantern_ids = {unit.id for unit in lanterns}
