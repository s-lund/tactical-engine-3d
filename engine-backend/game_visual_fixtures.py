"""Deterministic visual QA fixtures (F1–F9) for the Drowned Borderland redesign.

Diagnostics only; gameplay authority remains in GameSession. Every fixture seeds
RNG explicitly so consecutive ?visualQA=1 captures are byte-identical.
SRD-derived creatures/spells: rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from __future__ import annotations

from dataclasses import replace
import math
import random

from combat import apply_kind_stats
from game_setup import _hero
from models import (
    AreaEffect,
    EndTurnAction,
    SelectAction,
    Unit,
    UnitKind,
    Vec2,
    Vec3,
)
from srd.dice import ScriptedRng


def _scenery_prop(
    unit_id: str,
    name: str,
    kind: UnitKind,
    tile: tuple[int, int],
    *,
    footprint: tuple[int, int] = (1, 1),
) -> Unit:
    return Unit(
        id=unit_id,
        name=name,
        kind=kind,
        controller="scenery",
        position=Vec3(x=tile[0], y=tile[1], z=0),
        facing="S",
        movement_max=0,
        movement_remaining=0,
        hp_max=1,
        hp=1,
        footprint_w=footprint[0],
        footprint_h=footprint[1],
    )


def _circle_tiles(cx: int, cy: int, radius: float, width: int, height: int) -> list[Vec2]:
    r = int(math.ceil(radius))
    return [
        Vec2(x=x, y=y)
        for y in range(max(0, cy - r), min(height, cy + r + 1))
        for x in range(max(0, cx - r), min(width, cx + r + 1))
        if math.hypot(x - cx, y - cy) <= radius + 1e-9
    ]


def _square_tiles(cx: int, cy: int, radius: int, width: int, height: int) -> list[Vec2]:
    return [
        Vec2(x=x, y=y)
        for y in range(max(0, cy - radius), min(height, cy + radius + 1))
        for x in range(max(0, cx - radius), min(width, cx + radius + 1))
    ]


def _install_fixed_initiative(session, ordered_ids: list[str], active_id: str) -> None:
    session.deployment_pending = False
    session.show_deployment_zone = False
    session.initiative_order = list(ordered_ids)
    session.initiative_counts = {
        uid: 20 - idx for idx, uid in enumerate(ordered_ids)
    }
    session.initiative_rolls = {
        uid: [max(1, 20 - idx)] for idx, uid in enumerate(ordered_ids)
    }
    session.initiative_ties = []
    session.round_number = 1
    session.initiative_index = ordered_ids.index(active_id)
    session.active_unit_id = active_id
    actor = session.units.get(active_id)
    if actor is not None:
        session.active_side = "player" if actor.controller == "player" else "enemy"


class VisualFixturesMixin:
    """Fixed-seed F1–F9 diagnostic setups exposed via ?check=visual_f1..f9."""

    def place_visual_f1_demo(self) -> None:
        """F1: Pre-combat 3×3 formation deployment overview."""
        self.rng = random.Random(1001)
        self.reset(encounter="attacking", approach="S")
        self.begin_deployment()
        self.selected_unit_id = "fighter-1"

    def place_visual_f2_demo(self) -> None:
        """F2 (& F3 at yaw=1): Spirit Guardians + Sleet Storm, caster ready for Spells drawer."""
        self.rng = random.Random(1002)
        self.reset(encounter="attacking", approach="S")
        self.place_c5_demo()

        cleric = self.units.get("cleric-1")
        mage = self.units.get("mage-1")
        if cleric is not None:
            cleric.position = Vec3(x=8, y=10, z=0)
            cleric.facing = "N"
            sg_tiles = _circle_tiles(
                cleric.position.x, cleric.position.y, 2.0, self.grid.width, self.grid.height
            )
            cleric.area_effects = [
                AreaEffect(
                    id=f"spirit_guardians:{cleric.id}",
                    ability_id="spirit_guardians",
                    source_id=cleric.id,
                    origin=Vec2(x=cleric.position.x, y=cleric.position.y),
                    tiles=sg_tiles,
                    slot_level=3,
                    meta={"damage_type": "radiant", "slot_level": 3, "hit_this_turn": []},
                )
            ]
            if "spirit_guardians" not in cleric.conditions:
                cleric.conditions.append("spirit_guardians")
            cleric.concentrating_ability = "spirit_guardians"
            cleric.concentration_rounds_left = 10

        if mage is not None:
            mage.position = Vec3(x=6, y=12, z=0)
            mage.facing = "N"
            sleet_tiles = _circle_tiles(7, 6, 2.0, self.grid.width, self.grid.height)
            mage.area_effects = [
                AreaEffect(
                    id=f"sleet_storm:{mage.id}",
                    ability_id="sleet_storm",
                    source_id=mage.id,
                    origin=Vec2(x=7, y=6),
                    tiles=sleet_tiles,
                    slot_level=3,
                    meta={"slot_level": 3},
                )
            ]
            mage.concentrating_ability = "sleet_storm"
            mage.concentration_rounds_left = 10

        combatants = [
            uid
            for uid in ("mage-1", "cleric-1", "fighter-1", "rogue-1")
            if uid in self.units
        ] + sorted(
            u.id for u in self.units.values() if u.controller == "ai" and not u.dead
        )
        _install_fixed_initiative(self, combatants, "mage-1")
        self.discovered_cells = {
            (x, y) for x in range(self.grid.width) for y in range(self.grid.height)
        }
        self._refresh_visibility()
        self.apply(SelectAction(unit_id="mage-1"))

    def place_visual_f4_demo(self) -> None:
        """F4: Outdoor marsh with active Fog Cloud persistent field vs ambient mist."""
        self.rng = random.Random(1004)
        self.reset(encounter="attacking", approach="S")
        self.show_deployment_zone = False

        # Keep central cloud pocket free of scenery while preserving perimeter trees/rocks.
        for uid in [
            k
            for k, u in list(self.units.items())
            if u.controller == "scenery"
            and 4 <= u.position.x <= 10
            and 4 <= u.position.y <= 10
        ]:
            self.units.pop(uid, None)

        mage = self.units.get("mage-1")
        if mage is not None:
            if "fog_cloud" not in mage.granted_abilities:
                mage.granted_abilities.append("fog_cloud")
            fog_tiles = _circle_tiles(7, 7, 2.25, self.grid.width, self.grid.height)
            mage.area_effects = [
                AreaEffect(
                    id=f"fog_cloud:{mage.id}",
                    ability_id="fog_cloud",
                    source_id=mage.id,
                    origin=Vec2(x=7, y=7),
                    tiles=fog_tiles,
                    slot_level=1,
                    meta={"slot_level": 1},
                )
            ]
            mage.concentrating_ability = "fog_cloud"
            mage.concentration_rounds_left = 10

        combatants = [
            uid
            for uid in ("mage-1", "fighter-1", "cleric-1", "rogue-1")
            if uid in self.units
        ] + sorted(
            u.id for u in self.units.values() if u.controller == "ai" and not u.dead
        )
        _install_fixed_initiative(self, combatants, "mage-1")
        self.discovered_cells = {
            (x, y) for x in range(self.grid.width) for y in range(self.grid.height)
        }
        self._refresh_visibility()
        self.apply(SelectAction(unit_id="mage-1"))

    def place_visual_f5_demo(self) -> None:
        """F5: Shared hero sight with boulder LOS shadows + Hollowbeck no-floor shaft."""
        self.rng = random.Random(1005)
        self.reset_arena(15, 15)
        self.show_deployment_zone = False

        heroes = [
            _hero("fighter-1", "Fighter", "fighter", (5, 11), "N"),
            _hero("mage-1", "Mage", "mage", (6, 12), "N"),
            _hero("cleric-1", "Cleric", "cleric", (8, 12), "N"),
            _hero("rogue-1", "Elf Rogue", "elf_rogue", (9, 11), "N"),
        ]
        visible_goblin = apply_kind_stats(
            Unit(
                id="spear-1",
                name="Goblin Spear",
                kind="goblin_spear",
                controller="ai",
                position=Vec3(x=7, y=5, z=0),
                facing="S",
            )
        )
        hidden_goblin = apply_kind_stats(
            Unit(
                id="shaman-1",
                name="Goblin Shaman",
                kind="goblin_shaman",
                controller="ai",
                position=Vec3(x=3, y=3, z=0),
                facing="S",
            )
        )
        hidden_skeleton = apply_kind_stats(
            Unit(
                id="skeleton-1",
                name="Burial Skeleton",
                kind="burial_skeleton",
                controller="ai",
                position=Vec3(x=12, y=3, z=0),
                facing="S",
            )
        )

        boulder_w = _scenery_prop(
            "boulder-w", "Huge boulder", "huge_boulder", (3, 7), footprint=(2, 2)
        )
        boulder_w.cover_degree = "total"
        boulder_e = _scenery_prop(
            "boulder-e", "Huge boulder", "huge_boulder", (10, 7), footprint=(2, 2)
        )
        boulder_e.cover_degree = "total"
        oak_mem = _scenery_prop(
            "oak-mem", "Oak tree", "oak_tree", (1, 4), footprint=(2, 2)
        )
        menhir = _scenery_prop(
            "menhir-1", "Cracked menhir", "cracked_menhir", (12, 9), footprint=(1, 1)
        )
        shrub = _scenery_prop(
            "shrub-1", "Dead scrub", "dead_scrub", (2, 11), footprint=(1, 1)
        )

        self.units = {
            u.id: u
            for u in (
                *heroes,
                visible_goblin,
                hidden_goblin,
                hidden_skeleton,
                boulder_w,
                boulder_e,
                oak_mem,
                menhir,
                shrub,
            )
        }
        # Hollowbeck-style no-floor shaft in front-center of the party.
        self.void_tiles = {(6, 8), (7, 8), (6, 9), (7, 9)}

        order = [
            "fighter-1",
            "mage-1",
            "cleric-1",
            "rogue-1",
            "spear-1",
            "shaman-1",
            "skeleton-1",
        ]
        _install_fixed_initiative(self, order, "fighter-1")
        # Seed a band behind the west boulder as previously discovered terrain memory,
        # while the east shadow stays completely undiscovered.
        self.discovered_cells = {
            (x, y) for x in range(0, 6) for y in range(2, 8)
        }
        self._refresh_visibility()
        self.apply(SelectAction(unit_id="fighter-1"))

    def place_visual_f6_demo(self) -> None:
        """F6: Botanical measured room, 2×2 Giant Spiders, cabinet & raised 3D ledges."""
        from adventure.botanical_geometry import BotanicalArenaContext
        from adventure.candidate_v6 import ArenaGeometry, Surface
        from srd.monsters_v6 import apply_v6_block, resolve

        self.rng = random.Random(1006)
        self.reset_arena(12, 12)
        self.show_deployment_zone = False
        self.arena_encounter_id = "botanical.measured_room"

        surfaces: list[Surface] = []
        heights: list[tuple[int, int, int]] = []
        for y in range(12):
            for x in range(12):
                # Raised 10-ft masonry gallery along the north and west room walls.
                h = 10 if (y <= 1 or x <= 1) else 0
                surfaces.append(Surface(x=x, y=y, height_feet=h))
                heights.append((x, y, h))

        geometry = ArenaGeometry(
            profile="uniform-stand-surfaces-v1",
            surfaces=surfaces,
            blocked_cells=[],
            ceiling_feet=20,
            climb_links=[],
        )
        self.grid = replace(self.grid, heights=tuple(sorted(heights)))
        self.botanical_context = BotanicalArenaContext(
            encounter_id="encounter.visual_f6",
            location="location.botanical_room",
            geometry=geometry,
        )

        heroes = [
            _hero("fighter-1", "Fighter", "fighter", (4, 10), "N"),
            _hero("mage-1", "Mage", "mage", (5, 10), "N"),
            _hero("cleric-1", "Cleric", "cleric", (6, 10), "N"),
            _hero("rogue-1", "Elf Rogue", "elf_rogue", (7, 10), "N"),
        ]

        spider_block = resolve("Giant Spider")
        spider_a = Unit(
            id="spider-1",
            name="Giant Spider",
            kind="giant_spider_natural",
            controller="ai",
            position=Vec3(x=4, y=3, z=0),
            facing="S",
        )
        apply_v6_block(spider_a, spider_block)
        spider_b = Unit(
            id="spider-2",
            name="Brood Spider",
            kind="giant_spider_natural",
            controller="ai",
            position=Vec3(x=8, y=4, z=0),
            facing="SW",
        )
        apply_v6_block(spider_b, spider_block)

        cabinet = Unit(
            id="object-cabinet",
            name="Specimen Cabinet",
            kind="authored_object",
            controller="scenery",
            creature_type="object",
            position=Vec3(x=3, y=6, z=0),
            facing="S",
            footprint_w=2,
            footprint_h=1,
            hp=18,
            hp_max=18,
            armor_class=15,
            object_damageable=True,
            object_flammable=True,
        )
        web = Unit(
            id="monster-web-1",
            name="Spider Web",
            kind="monster_web",
            controller="scenery",
            creature_type="object",
            position=Vec3(x=6, y=6, z=0),
            facing="S",
            footprint_w=2,
            footprint_h=2,
            hp=5,
            hp_max=5,
            armor_class=10,
            object_damageable=True,
            object_flammable=True,
        )

        self.units = {
            u.id: u for u in (*heroes, spider_a, spider_b, cabinet, web)
        }
        order = ["fighter-1", "mage-1", "cleric-1", "rogue-1", "spider-1", "spider-2"]
        _install_fixed_initiative(self, order, "fighter-1")
        self.discovered_cells = {
            (x, y) for x in range(self.grid.width) for y in range(self.grid.height)
        }
        self._refresh_visibility()
        self.apply(SelectAction(unit_id="fighter-1"))

    def place_visual_f7_demo(self) -> None:
        """F7: Shield reaction decision pause mid-attack."""
        self.rng = ScriptedRng([14] + [3] * 200)
        self.reset_arena(11, 11)
        self.show_deployment_zone = False

        mage = _hero("mage-1", "Mage", "mage", (5, 6), "N")
        mage.granted_abilities = ["fire_bolt", "magic_missile", "shield"]
        mage.spell_slots_1 = 2
        mage.spell_slots_1_max = 2
        mage.armor_class = 13
        mage.reaction_available = True

        fighter = _hero("fighter-1", "Fighter", "fighter", (4, 7), "NE")
        cleric = _hero("cleric-1", "Cleric", "cleric", (6, 7), "NW")
        rogue = _hero("rogue-1", "Elf Rogue", "elf_rogue", (5, 8), "N")

        attacker = apply_kind_stats(
            Unit(
                id="spear-1",
                name="Goblin Spear",
                kind="goblin_spear",
                controller="ai",
                position=Vec3(x=5, y=5, z=0),
                facing="S",
            )
        )
        flanker = apply_kind_stats(
            Unit(
                id="club-1",
                name="Goblin Raider",
                kind="goblin_club_shield",
                controller="ai",
                position=Vec3(x=7, y=4, z=0),
                facing="SW",
            )
        )
        boulder = _scenery_prop("boulder-1", "Huge boulder", "huge_boulder", (1, 3), footprint=(2, 2))
        tree = _scenery_prop("pine-1", "Pine tree", "pine_tree", (9, 3), footprint=(1, 1))

        self.units = {
            u.id: u
            for u in (mage, fighter, cleric, rogue, attacker, flanker, boulder, tree)
        }
        order = ["spear-1", "mage-1", "fighter-1", "cleric-1", "rogue-1", "club-1"]
        _install_fixed_initiative(self, order, "spear-1")
        self.discovered_cells = {
            (x, y) for x in range(self.grid.width) for y in range(self.grid.height)
        }
        self._refresh_visibility()
        # Trigger Goblin Spear's real melee attack against Mage (d20=14 hits AC 13)
        # so the session pauses immediately on the genuine Shield Reaction decision.
        self._try_resolve_combat("spear-1", "mage-1")

    def place_visual_f8_demo(self) -> None:
        """F8: Active hero selected with open 4+ tile corridor for hover/path preview."""
        self.rng = random.Random(1008)
        self.reset(encounter="attacking", approach="S")
        self.show_deployment_zone = False

        # Clear central lane so (7, 12) -> (7, 8) (4 tiles north) is guaranteed reachable.
        for uid in [
            k
            for k, u in list(self.units.items())
            if u.controller == "scenery"
            and 5 <= u.position.x <= 9
            and 6 <= u.position.y <= 13
        ]:
            self.units.pop(uid, None)

        fighter = self.units.get("fighter-1")
        mage = self.units.get("mage-1")
        cleric = self.units.get("cleric-1")
        rogue = self.units.get("rogue-1")
        if fighter is not None:
            fighter.position = Vec3(x=7, y=12, z=0)
            fighter.facing = "N"
            fighter.movement_remaining = 6.0
        if mage is not None:
            mage.position = Vec3(x=5, y=12, z=0)
            mage.facing = "N"
        if cleric is not None:
            cleric.position = Vec3(x=9, y=12, z=0)
            cleric.facing = "N"
        if rogue is not None:
            rogue.position = Vec3(x=7, y=13, z=0)
            rogue.facing = "N"

        # Ensure no enemy blocks the corridor (5..9, 7..12).
        for unit in self.units.values():
            if unit.controller == "ai" and unit.position.y >= 6:
                unit.position = Vec3(x=unit.position.x, y=min(5, unit.position.y), z=0)

        order = [
            uid
            for uid in ("fighter-1", "mage-1", "cleric-1", "rogue-1")
            if uid in self.units
        ] + sorted(
            u.id for u in self.units.values() if u.controller == "ai" and not u.dead
        )
        _install_fixed_initiative(self, order, "fighter-1")
        self.discovered_cells = {
            (x, y) for x in range(self.grid.width) for y in range(self.grid.height)
        }
        self._refresh_visibility()
        self.apply(SelectAction(unit_id="fighter-1"))

    def place_visual_f9_demo(self) -> None:
        """F9: Combat aftermath with downed enemies, wounded survivors, and combat log."""
        from srd.monsters_v6 import apply_v6_block, resolve

        self.rng = random.Random(1009)
        self.reset(encounter="attacking", approach="S")
        self.show_deployment_zone = False

        for uid in [
            k
            for k, u in list(self.units.items())
            if u.controller == "scenery"
            and 4 <= u.position.x <= 10
            and 5 <= u.position.y <= 12
        ]:
            self.units.pop(uid, None)

        fighter = self.units.get("fighter-1")
        mage = self.units.get("mage-1")
        cleric = self.units.get("cleric-1")
        rogue = self.units.get("rogue-1")
        if fighter is not None:
            fighter.position = Vec3(x=6, y=9, z=0)
            fighter.facing = "N"
            fighter.hp = max(1, fighter.hp_max // 2)
        if mage is not None:
            mage.position = Vec3(x=5, y=11, z=0)
            mage.facing = "NE"
            mage.hp = max(1, mage.hp_max // 2)
        if cleric is not None:
            cleric.position = Vec3(x=8, y=10, z=0)
            cleric.facing = "NW"
        if rogue is not None:
            rogue.position = Vec3(x=4, y=9, z=0)
            rogue.facing = "NE"

        spear = self.units.get("spear-1")
        if spear is not None:
            spear.position = Vec3(x=6, y=8, z=0)
            spear.facing = "S"
            spear.hp = 0
            spear.dead = True

        burial = apply_kind_stats(
            Unit(
                id="burial-1",
                name="Burial Skeleton",
                kind="burial_skeleton",
                controller="ai",
                creature_type="undead",
                position=Vec3(x=8, y=8, z=0),
                facing="S",
            )
        )
        burial.hp = 0
        burial.dead = True
        self.units[burial.id] = burial

        spider = Unit(
            id="spider-aftermath",
            name="Giant Spider",
            kind="giant_spider_natural",
            controller="ai",
            position=Vec3(x=8, y=6, z=0),
            facing="SW",
        )
        apply_v6_block(spider, resolve("Giant Spider"))
        spider.hp = 12
        self.units[spider.id] = spider

        club = self.units.get("club-1")
        if club is not None:
            club.position = Vec3(x=5, y=7, z=0)
            club.facing = "SE"
            club.hp = 3

        self._push_log("attack", actor="Fighter", target="Goblin Spear", text="Fighter strikes Goblin Spear with Longsword (crit!) for 13 slashing damage.")
        self._push_log("downed", actor="Goblin Spear", text="Goblin Spear falls.")
        self._push_log("spell", actor="Mage", target="Burial Skeleton", text="Mage casts Fire Bolt at Burial Skeleton for 9 fire damage.")
        self._push_log("downed", actor="Burial Skeleton", text="Burial Skeleton shatters into bone and dust.")
        self._push_log("attack", actor="Giant Spider", target="Fighter", text="Giant Spider bites Fighter for 6 piercing damage.")

        order = [
            uid
            for uid in ("fighter-1", "mage-1", "cleric-1", "rogue-1")
            if uid in self.units
        ] + sorted(
            u.id for u in self.units.values() if u.controller == "ai"
        )
        _install_fixed_initiative(self, order, "fighter-1")
        self.discovered_cells = {
            (x, y) for x in range(self.grid.width) for y in range(self.grid.height)
        }
        self._refresh_visibility()
        self.apply(SelectAction(unit_id="fighter-1"))
