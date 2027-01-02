from __future__ import annotations
from game_measured_playback import measured_playback

from srd.barbarian import strength_weapon_attack
from srd.spell_access import SPELLS
from game_deployment import DeploymentMixin
from game_initiative import InitiativeMixin
from game_reactions import (
    ReactionMixin,
    dispatch_attack_damage_reactions,
    resolve_pre_damage_attack_reactions,
    run_magic_missile_reactions,
    session_reaction_callbacks,
    spend_familiar_touch_reaction,
    spend_opportunity_reaction,
    try_counterspell_reaction,
    try_dissonant_whispers_flee_reaction,
)
from game_damage import (
    apply_savage_attacker,
    apply_weapon_damage_cut,
    check_combat_over,
    check_surrender,
    remove_dead_creature,
    resolve_concentration_damage,
    resolve_creature_hurt,
    session_damage_callbacks,
    settle_combat_aftermath,
)
from game_c1_support import C1SupportMixin
from game_c5_actions import C5ActionMixin, AttackActionBudget
from game_c5_slots import C5SlotMixin
from game_c5_casters import C5CasterMixin
from game_c5_rogue import C5RogueMixin, attack_components
from game_c5_fear import C5FearMixin
from game_c5_flight import C5FlightMixin
from game_botanical_navigation import BotanicalNavigationMixin
from srd.c1_support import thief
from game_web import WebMixin
from game_chromatic import ChromaticMixin

import random
from game_playback import PlaybackQueueMixin, PendingMove, PendingCombat, PendingPlayback
from dataclasses import replace
from collections.abc import Iterable
from typing import cast

from ai import nearest_unit
from combat import (
    attack_roll_preview,
    apply_kind_stats,
    attack_action_id,
    can_ranged_from,
    chebyshev_distance,
    effective_ac,
    facing_toward,
    has_ranged_disadvantage,
    hit_chance,
    is_dodging,
    is_ranged,
    overshoot_tile,
    resolve_unit_attack,
    unseen_attack_flags,
)
from combat_log import (
    entry as combat_entry,
    format_ability_line,
    format_attack_line,
    format_buff_line,
    format_check_line,
    format_damage_line,
    format_downed_line,
    format_end_turn_line,
    format_heal_line,
    format_save_line,
    format_sneak_line,
    format_sound_line,
)
from deployment import (
    DEFAULT_APPROACH,
    DEFAULT_ENCOUNTER,
    deployment_origin,
    deployment_tiles,
    party_spawns,
    party_spawn_slots,
    pick_warband_tiles,
    warband_facing,
)
from grid import NEIGHBOR_STEPS, Grid
from models import (
    AttackableUnit,
    AttackKind,
    Cardinal,
    CastAction,
    CharacterRecord,
    CombatActionView,
    CombatDelivery,
    Controller,
    CombatLogEntry,
    CombatPlayback,
    CombatTargetResult,
    EncounterKind,
    Facing,
    GameAction,
    GameState,
    ReachableRouteView,
    ImpactSpec,
    ImplicitEffectView,
    MoveInfoView,
    MovePlayback,
    PartyMemberView,
    ProjectileSpec,
    Side,
    Unit,
    UnitKind,
    Vec2,
    Vec3,
    weapon_projectile_asset,
)
from srd.abilities import (
    ABILITIES,
    ACTION_SPENT_REASON,
    ACTION_SURGE_MAGIC_REASON,
    ALREADY_SURGED_REASON,
    BONUS_SPENT_REASON,
    BUFF_CONDITION,
    DASH_DESCRIPTION,
    DODGE_DESCRIPTION,
    FULL_HP_REASON,
    GUIDING_BOLT_SIDES,
    HEAL_IDS,
    GUIDANCE_NEED_SKILL_REASON,
    MAGE_ARMOR_ARMORED_REASON,
    MAGIC_MISSILE_DARTS,
    MAGIC_MISSILE_MAX_TARGETS,
    MAGIC_MISSILE_ONE_TARGET_REASON,
    NO_POOL_REASON,
    NO_SLOTS_REASON,
    NO_USES_REASON,
    NO_WEAPON_HIT_REASON,
    BARDIC_SELF_REASON,
    _wearing_armor,
    ability_has_ranged_disadvantage,
    ability_hud_description,
    enablement,
    get_ability,
    granted_ability_ids_for,
    is_magic_action,
    is_ranged_ability,
    is_weapon_attack,
    spellcasting_modifier,
    unit_spell_attack_bonus,
    unit_spell_save_dc,
    weapon_description,
)
from srd.character import unit_from_character
from srd.opportunity import DISENGAGE_DESCRIPTION
from game_movement import (
    build_move_info as _move_info,
    compute_move_layers,
    compute_walk_cost,
    format_squares as _format_squares,
    occupied_cells as movement_occupied_cells,
    plan_ai_chase_route,
    plan_dissonant_whispers_flee_route,
    plan_frightened_ai_route,
    plan_player_move,
    recompute_reachable,
    resolve_cancel_move_stop,
    walk_events_with_oa,
)
from game_l2 import L2AbilityMixin
from game_status import StatusAbilityMixin
from srd.status import sync_status, remove_status, damage_after_traits, charmed_by
from srd.status_catalog import STATUS_SPELLS, AREA_SPELLS, CONTEXT_ACTIONS
from game_demos import DemoSetupMixin
from game_setup import TREE_PINE_TILE, _hero
from srd.checks import HIDE_DC, SKILL_ABILITY, resolve_contested_check, resolve_skill_check
from srd.classes import ALL_SKILLS
from srd.dice import Dice, ability_modifier
from srd.effects import collect_unit_effects, sneak_implicit_effects
from srd.hide import (
    CUNNING_HIDE_DESCRIPTION,
    HIDE_DESCRIPTION,
    SEARCH_DESCRIPTION,
    apply_hide_success,
    can_attempt_hide,
    end_hide,
    has_hide_condition,
    notice_hidden,
    observer_can_see,
    share_find,
)
from srd.saves import resolve_save
from srd.sheets import has_darkvision, squares_from_speed
from srd.sneak import SneakCheck, evaluate_sneak
from pathfinding import PathResult

GRID_SIZE = 15
BUSH_COUNT = 3
# Fixed near the south party so map-checks can compare scale. Outside the
# default attacking-from-south zone (6..8, 12..14) and goblin half (y<=6).
STONE_COBBLE_TILE = (3, 12)
STONE_MENHIR_TILE = (11, 12)
STONE_BOULDER_ORIGIN = (4, 7)  # 2Ã—2 occupies (4,7)(5,7)(4,8)(5,8)
# Trees near the south party for scale/LOD checks. Oak is 2Ã—2 (pivot at the
# four-tile junction). Birch and pine are 1Ã—1 (pivot at tile center).
TREE_OAK_ORIGIN = (7, 10)  # 2Ã—2 north of mage (7,12)
TREE_BIRCH_TILE = (4, 10)

# Roster order is back-then-front; tiles are sorted farthest-from-party first.
GOBLIN_WARBAND: tuple[tuple[str, str, UnitKind], ...] = (
    ("spear-1", "Goblin spear", "goblin_spear"),
    ("shaman-1", "Goblin shaman", "goblin_shaman"),
    ("spear-2", "Goblin spear", "goblin_spear"),
    ("club-1", "Goblin club", "goblin_club_shield"),
    ("spear-3", "Goblin spear", "goblin_spear"),
    ("club-2", "Goblin club", "goblin_club_shield"),
)

# Grandfathered kind `skeleton` (not skeleton_no_armor_sword). Adds to the
# goblin warband on default init — does not replace it.
SKELETON_TEAM: tuple[tuple[str, str, UnitKind], ...] = (
    ("skeleton-1", "Skeleton", "skeleton"),
    ("skeleton-2", "Skeleton", "skeleton"),
    ("skeleton-3", "Skeleton", "skeleton"),
)









def _random_free_tiles(count: int, blocked: set[tuple[int, int]], rng: random.Random) -> list[tuple[int, int]]:
    candidates = [
        (x, y)
        for x in range(GRID_SIZE)
        for y in range(GRID_SIZE)
        if (x, y) not in blocked
    ]
    if len(candidates) < count:
        raise ValueError("Not enough free tiles for scenery")
    return rng.sample(candidates, count)


def _footprint_cells(
    origin: tuple[int, int], width: int, height: int
) -> list[tuple[int, int]]:
    ox, oy = origin
    return [
        (ox + dx, oy + dy)
        for dy in range(height)
        for dx in range(width)
    ]


def _footprint_free(
    origin: tuple[int, int],
    width: int,
    height: int,
    blocked: set[tuple[int, int]],
) -> bool:
    ox, oy = origin
    if ox < 0 or oy < 0:
        return False
    if ox + width > GRID_SIZE or oy + height > GRID_SIZE:
        return False
    return all(cell not in blocked for cell in _footprint_cells(origin, width, height))


def _place_footprint(
    preferred: tuple[int, int],
    width: int,
    height: int,
    blocked: set[tuple[int, int]],
    rng: random.Random,
) -> tuple[int, int]:
    if _footprint_free(preferred, width, height, blocked):
        return preferred
    candidates = [
        (x, y)
        for x in range(GRID_SIZE - width + 1)
        for y in range(GRID_SIZE - height + 1)
        if _footprint_free((x, y), width, height, blocked)
    ]
    if not candidates:
        raise ValueError("Not enough free tiles for scenery footprint")
    return rng.choice(candidates)


def _scenery_prop(
    unit_id: str,
    name: str,
    kind: UnitKind,
    start: tuple[int, int],
    *,
    footprint: tuple[int, int] = (1, 1),
) -> Unit:
    x, y = start
    fw, fh = footprint
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name=name,
            kind=kind,
            controller="scenery",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
            footprint_w=fw,
            footprint_h=fh,
        )
    )


def _ai_combatant(
    unit_id: str,
    name: str,
    kind: UnitKind,
    start: tuple[int, int],
    facing: Facing,
) -> Unit:
    x, y = start
    return apply_kind_stats(
        Unit(
            id=unit_id,
            name=name,
            kind=kind,
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing=facing,
        )
    )


_PARTY_KIND_ORDER: tuple[str, ...] = ("fighter", "mage", "cleric", "elf_rogue")


def party_views_from_units(units: list[Unit]) -> list[PartyMemberView]:
    """Player-controlled roster for the portrait bar. Formation order, then extras."""
    from character_art import effective_unit_portrait

    players = [
        unit for unit in units
        if unit.controller == "player" and not unit.bystander and unit.summon_kind != "unseen_servant"
    ]

    def sort_key(unit: Unit) -> tuple[int, str]:
        try:
            return (_PARTY_KIND_ORDER.index(unit.kind), unit.id)
        except ValueError:
            return (99, unit.id)

    players.sort(key=sort_key)
    return [
        PartyMemberView(
            id=unit.id,
            name=unit.name,
            kind=unit.kind,
            portrait=effective_unit_portrait(unit),
            hp=unit.hp,
            hp_max=unit.hp_max,
            hp_max_reduction=unit.hp_max_reduction,
            downed=unit.hp <= 0 or "downed" in unit.conditions,
            action_available=unit.action_available,
            bonus_available=unit.bonus_available,
        )
        for unit in players
    ]


from game_decisions import DecisionMixin
from los import cover_bonus


from game_targeting import (
    area_aim_tiles_for_session,
    can_weapon_target,
    legal_ability_target_map,
    project_targeting_lists,
)
from game_visibility import (
    VisibilityMixin,
    is_target_visible_to_party,
    is_unit_concealed,
    is_unit_visible_in_state,
    observer_sees_target,
)

from game_action_dispatch import dispatch_combat_action
from game_ability_dispatch import (
    prepare_cast_ability,
    resolve_ability_dispatch,
    spend_ability_cast,
    validate_ability_enabled,
    validate_single_target_preconditions,
)


from game_focused_spells import FocusedSpellMixin
from game_monsters import MonsterMixin


from game_c5_spells import C5SpellMixin
from game_c5_aid import C5AidMixin


from game_c5_revivify import C5RevivifyMixin
from game_c5_fireball import C5FireballMixin
from game_botanical_fireball_volume import BotanicalFireballVolumeMixin

class _GameSessionBase(C5FireballMixin, C5RevivifyMixin, C5FlightMixin, C5FearMixin, C5RogueMixin, C5AidMixin, C5SpellMixin, C5SlotMixin, C5CasterMixin, BotanicalNavigationMixin, C5ActionMixin, MonsterMixin, FocusedSpellMixin, C1SupportMixin, ChromaticMixin, WebMixin, ReactionMixin, VisibilityMixin, DecisionMixin, InitiativeMixin, DeploymentMixin, PlaybackQueueMixin, DemoSetupMixin, L2AbilityMixin, StatusAbilityMixin):
    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng if rng is not None else random.Random()
        self.consumable_stock = None
        self.grid = Grid(width=GRID_SIZE, height=GRID_SIZE)
        self.units: dict[str, Unit] = {}
        self._attack_actions: dict[str, AttackActionBudget] = {}
        self.selected_unit_id: str | None = None
        self.active_side: Side = "player"
        self.encounter: EncounterKind = DEFAULT_ENCOUNTER
        self.approach: Cardinal = DEFAULT_APPROACH
        self.deployment_zone: frozenset[tuple[int, int]] = frozenset()
        self.show_deployment_zone: bool = True
        self.deployment_pending = False
        self.difficult_terrain: set[tuple[int, int]] = set()
        self._reachable: dict[tuple[int, int], PathResult] = {}
        self._pending: PendingPlayback | None = None
        self._playback_queue: list[PendingPlayback] = []
        self._playback_seq: int = 0
        self.pending_decision = None
        self._decision_seq = 0
        self._decision_data = {}
        self._decision_queue = []
        from runtime_ids import new_id
        self._playback_epoch = new_id()
        self.combat_log: list[CombatLogEntry] = []
        self._combat_log_seq: int = 0
        self._death_save_seq: int = 0
        self._death_save_callout = None
        self._sneak_used_this_turn: set[str] = set()
        self._savage_used_this_turn: set[str] = set()
        self._resistance_used_this_turn: set[str] = set()
        self._pending_ai_bonus_hide: set[str] = set()
        from game_spell_slot_turn import SpellSlotTurn
        self._spell_slot_turn: SpellSlotTurn = SpellSlotTurn()
        self.armed_action_id: str | None = None
        self.selected_target_ids: list[str] = []
        self.ai_policy: str = "chase"
        self.surrender_trigger: str | None = None
        self.holmgang_leader_id: str | None = None
        self.water_tiles: set[tuple[int, int]] = set()
        self.underwater: bool = False
        self.underwater_depth_feet: int = 0
        self.rough_water: bool = False
        self._pillar_blessing_active: bool = False
        self.elevation_tiles: set[tuple[int, int]] = set()
        self.cover_tiles: set[tuple[int, int]] = set()
        self.undertow_remaining: int = 0
        self.undertow_unit_id: str | None = None
        self.arena_encounter_id: str | None = None
        self.allow_arena_summons = True
        self.environment_events: list[str] = []
        self.tactical_interactions = []
        self.interaction_loot = {}
        self.web_turn_serial = 0
        self.combat_over: bool = False
        self.combat_surrendered: bool = False
        self.combat_wiped: bool = False
        self._land_before_aftermath = False
        self._aftermath_landing_announced = False
        self._arena_ai_start_count: int = 0
        self.arena_dark: bool = False
        self.arena_dim: bool = False
        self.lantern_ids: set[str] = set()
        self.cultist_fled: bool = False
        self.w4_beast_parley_attempted: bool = False
        self.w4_beast_parley_won: bool = False
        self.w4_beast_parley_notes: list[str] = []
        self.w4_has_food: bool = False
        self.w4_food_offered: bool = False
        self.w4_held_torch_ids: set[str] = set()
        self.w4_torch_events: list[tuple[str, str]] = []
        self.w4_continual_flame_purse_ok: bool = True
        self.w4_continual_flame_casts: int = 0
        self.reset()

    def reset(
        self,
        encounter: EncounterKind = DEFAULT_ENCOUNTER,
        approach: Cardinal = DEFAULT_APPROACH,
        party: list[CharacterRecord] | None = None,
        dice: random.Random | None = None,
    ) -> GameState:
        self.consumable_stock = None
        self._clear_arena_hooks()
        if dice is not None:
            self._lend_dice(dice)
        self.encounter = encounter
        self.approach = approach
        origin = deployment_origin(
            self.grid.width, self.grid.height, encounter, approach
        )
        self.deployment_zone = deployment_tiles(origin)
        self.show_deployment_zone = True
        self.difficult_terrain = set()
        slots = party_spawn_slots(origin, encounter, approach)
        if party:
            if not party or len(party) > 4:
                raise ValueError("Party must be 1–4 characters")
            heroes = [
                unit_from_character(record, tile, facing)
                for record, (tile, facing) in zip(party, slots, strict=False)
            ]
        else:
            spawns = party_spawns(origin, encounter, approach)
            (sx, sy), mage_facing = spawns["mage-1"]
            (fx, fy), fighter_facing = spawns["fighter-1"]
            (cx, cy), cleric_facing = spawns["cleric-1"]
            (rx, ry), rogue_facing = spawns["rogue-1"]
            heroes = [
                _hero("fighter-1", "Fighter", "fighter", (fx, fy), fighter_facing),
                _hero("mage-1", "Mage", "mage", (sx, sy), mage_facing),
                _hero("cleric-1", "Cleric", "cleric", (cx, cy), cleric_facing),
                _hero("rogue-1", "Elf Rogue", "elf_rogue", (rx, ry), rogue_facing),
            ]
        party_tiles = [(hero.position.x, hero.position.y) for hero in heroes]
        goblin_tiles = pick_warband_tiles(
            self.grid.width,
            self.grid.height,
            set(self.deployment_zone),
            encounter,
            approach,
            party_tiles=party_tiles,
            count=len(GOBLIN_WARBAND),
            rng=self.rng,
        )
        enemy_facing = warband_facing(encounter, approach)
        goblins = [
            _ai_combatant(unit_id, name, kind, tile, enemy_facing)
            for (unit_id, name, kind), tile in zip(
                GOBLIN_WARBAND, goblin_tiles, strict=True
            )
        ]
        reserved = set(self.deployment_zone)
        reserved.update((unit.position.x, unit.position.y) for unit in goblins)
        skeleton_tiles = pick_warband_tiles(
            self.grid.width,
            self.grid.height,
            reserved,
            encounter,
            approach,
            party_tiles=party_tiles,
            count=len(SKELETON_TEAM),
            rng=self.rng,
        )
        skeletons = [
            _ai_combatant(unit_id, name, kind, tile, enemy_facing)
            for (unit_id, name, kind), tile in zip(
                SKELETON_TEAM, skeleton_tiles, strict=True
            )
        ]
        reserved.update((unit.position.x, unit.position.y) for unit in skeletons)
        cobble_tile = _place_footprint(STONE_COBBLE_TILE, 1, 1, reserved, self.rng)
        reserved.update(_footprint_cells(cobble_tile, 1, 1))
        menhir_tile = _place_footprint(STONE_MENHIR_TILE, 1, 1, reserved, self.rng)
        reserved.update(_footprint_cells(menhir_tile, 1, 1))
        boulder_origin = _place_footprint(STONE_BOULDER_ORIGIN, 2, 2, reserved, self.rng)
        reserved.update(_footprint_cells(boulder_origin, 2, 2))
        mossy_cobble = _scenery_prop(
            "mossy-cobble-1", "Mossy cobble", "mossy_cobble", cobble_tile
        )
        cracked_menhir = _scenery_prop(
            "cracked-menhir-1", "Cracked menhir", "cracked_menhir", menhir_tile
        )
        huge_boulder = _scenery_prop(
            "huge-boulder-1",
            "Huge boulder",
            "huge_boulder",
            boulder_origin,
            footprint=(2, 2),
        )
        oak_origin = _place_footprint(TREE_OAK_ORIGIN, 2, 2, reserved, self.rng)
        reserved.update(_footprint_cells(oak_origin, 2, 2))
        birch_tile = _place_footprint(TREE_BIRCH_TILE, 1, 1, reserved, self.rng)
        reserved.update(_footprint_cells(birch_tile, 1, 1))
        pine_tile = _place_footprint(TREE_PINE_TILE, 1, 1, reserved, self.rng)
        reserved.update(_footprint_cells(pine_tile, 1, 1))
        oak_tree = _scenery_prop(
            "oak-tree-1", "Oak", "oak_tree", oak_origin, footprint=(2, 2)
        )
        birch_tree = _scenery_prop(
            "birch-tree-1", "Birch", "birch_tree", birch_tile, footprint=(1, 1)
        )
        pine_tree = _scenery_prop(
            "pine-tree-1", "Pine", "pine_tree", pine_tile, footprint=(1, 1)
        )
        bush_tiles = _random_free_tiles(BUSH_COUNT, reserved, self.rng)
        round_shrub = _scenery_prop(
            "round-shrub-1", "Round shrub", "round_shrub", bush_tiles[0]
        )
        thorny_hedge = _scenery_prop(
            "thorny-hedge-1", "Thorny hedge", "thorny_hedge", bush_tiles[1]
        )
        dead_scrub = _scenery_prop(
            "dead-scrub-1", "Dead scrub", "dead_scrub", bush_tiles[2]
        )
        self.units = {
            **{hero.id: hero for hero in heroes},
            **{unit.id: unit for unit in goblins},
            **{unit.id: unit for unit in skeletons},
            round_shrub.id: round_shrub,
            thorny_hedge.id: thorny_hedge,
            dead_scrub.id: dead_scrub,
            mossy_cobble.id: mossy_cobble,
            cracked_menhir.id: cracked_menhir,
            huge_boulder.id: huge_boulder,
            oak_tree.id: oak_tree,
            birch_tree.id: birch_tree,
            pine_tree.id: pine_tree,
        }
        self.selected_unit_id = None
        self.active_side = "player"
        self._reachable = {}
        self._pending = None
        self._playback_queue = []
        self.armed_action_id = None
        self.selected_target_ids = []
        self.clear_combat_log()
        self._sneak_used_this_turn = set()
        self._savage_used_this_turn = set()
        self._resistance_used_this_turn = set()
        return self.to_state()

    def _lend_dice(self, dice: random.Random) -> None:
        """Fixed dice for one demonstration; the next reset gives the session its own back."""
        self.__dict__.setdefault('_own_dice', self.rng)
        self.rng = dice

    def _clear_arena_hooks(self) -> None:
        self.rng = self.__dict__.pop('_own_dice', self.rng)
        self.plant_departure: dict | None = None
        self.plant_routes: dict[str, dict] = {}
        self.wind_walk_sky = True  # Adventures lower this under a roof.
        self.recall_location: str | None = None
        self.recall_party: set[str] = set()
        self.recall_blocks: dict[str, str | None] = {}
        self.recall_departure: str | None = None
        self.move_earth_surface = ""
        self.complete_move_earth = None
        self.move_earth_base = {}
        self.move_earth_heights = {}
        self.move_earth_unstable = set()
        self.move_earth_materials = {}
        self.move_earth_changes = []
        self._fireball_aim = None
        self._spell_slot_turn.reset()
        self._attack_actions.clear()
        self._fear_turn = None
        self._fear_ended = set()
        self._fear_walk_ids = set()
        self._measured_movement = {}
        self.botanical_context = None
        for attr in (
            '_botanical_scene_owner',
            '_botanical_fall_ledger',
            '_botanical_object_supports',
            '_authored_object_owner',
            '_object_noise',
            '_monster_web_context',
            '_revival_records',
            '_revival_clock_origin',
            '_revival_quiet',
            '_native_corpse_stamps',
            '_native_body_witnesses',
            '_tactical_resume',
        ):
            self.__dict__.pop(attr, None)
        self.void_tiles = set()
        self.mechanical_cover = {}
        self.discovered_cells = set()
        self.visible_cells = None
        self.visible_unit_ids = set()
        self._decision_queue = []
        self.pending_decision = None
        self._decision_data = {}
        self._pending_ai_bonus_hide = set()
        self._reset_initiative()
        self.deployment_pending = False
        self.ai_policy = "chase"
        self.surrender_trigger = None
        self.holmgang_leader_id = None
        self.water_tiles = set()
        self.elevation_tiles = set()
        self.cover_tiles = set()
        self.undertow_remaining = 0
        self.undertow_unit_id = None
        self.arena_encounter_id = None
        self.allow_arena_summons = True
        self.environment_events = []
        self.tactical_interactions = []
        self.interaction_loot = {}
        self.combat_over = False
        self.combat_surrendered = False
        self.combat_wiped = False
        self._land_before_aftermath = False
        self._aftermath_landing_announced = False
        self._arena_ai_start_count = 0
        self.arena_dark = False
        self.arena_dim = False
        self.lantern_ids = set()
        self.cultist_fled = False
        self.w4_beast_parley_attempted = False
        self.w4_beast_parley_won = False
        self.w4_beast_parley_notes = []
        self.w4_has_food = False
        self.w4_food_offered = False
        self.w4_held_torch_ids = set()
        self.w4_torch_events = []
        self.w4_continual_flame_purse_ok = True
        self.w4_continual_flame_casts = 0
        self.grid = Grid(width=GRID_SIZE, height=GRID_SIZE)

    def clear_arena(self) -> None:
        """Drop tiles and units. Explore must not keep a dummy 8Ã—8."""
        self.reset_arena(0, 0)

    def reset_arena(self, width: int, height: int) -> None:
        """Empty grid for an IR-driven encounter. Caller places units."""
        self._clear_arena_hooks()
        self.tactical_interactions = []
        self.interaction_loot = {}
        self.grid = Grid(width=width, height=height)
        self.units = {}
        self.selected_unit_id = None
        self.active_side = "player"
        self.encounter = DEFAULT_ENCOUNTER
        self.approach = DEFAULT_APPROACH
        self.deployment_zone = frozenset()
        self.show_deployment_zone = False
        self.difficult_terrain = set()
        self._reachable = {}
        self._pending = None
        self._playback_queue = []
        self.armed_action_id = None
        self.selected_target_ids = []

    def clear_combat_log(self) -> None:
        """New encounter / POST /game/init. Unbounded while the fight runs."""
        self.combat_log = []
        self._combat_log_seq = 0

    def _push_log(self, kind: str, *, actor: str, text: str, **fields: object) -> None:
        self._combat_log_seq += 1
        self.combat_log.append(
            combat_entry(
                self._combat_log_seq,
                kind,  # type: ignore[arg-type]
                actor=actor,
                text=text,
                **fields,
            )
        )

    def to_state(self) -> GameState:
        from game_action_dispatch import dispatch_state_projection
        from tactical_checks import _checks, shown_after_move
        # Read-only state projection must never trigger interactive AwaitCheck prompts.
        token = _checks.set(None)
        try:
            with shown_after_move(self):
                return dispatch_state_projection(self, self._project_core_state)
        finally:
            _checks.reset(token)

    def _project_core_state(self) -> GameState:
        from srd.feature_rules import incapacitated
        for source in self.units.values():
            if incapacitated(source):
                source.timed_conditions.pop('divine_sense', None)
                self._clear_turned_undead(source.id)
            if (source.dropped_weapon or not source.timed_conditions.get('sacred_weapon')
                    or source.equipment_managed and source.sacred_weapon
                    and source.sacred_weapon.get('weapon_id') not in source.carried_weapon_ids):
                source.sacred_weapon = {}
        self._refresh_area_projection()
        if not hasattr(self, 'discovered_cells'):
            self.discovered_cells = set()
        self._refresh_visibility()
        self._refresh_consumables()
        for unit in self.units.values():
            sync_status(unit)
        if getattr(self, '_botanical_scene_owner', None) is not None:
            from game_botanical_support_actions import _OBSERVATION, _actual_frame_observation
            if _OBSERVATION.get() is None:
                with _actual_frame_observation(self, 'support_actions_projection_observation_changed'):
                    return self._build_projected_game_state()
        return self._build_projected_game_state()

    def _build_projected_game_state(self) -> GameState:
        selected_pos = self._selected_position()
        selected = (
            self.units.get(self.selected_unit_id)
            if self.selected_unit_id is not None
            else None
        )
        reachable_tiles = [
            Vec2(x=x, y=y)
            for (x, y) in sorted(self._reachable.keys())
            if (x, y) != selected_pos
        ]
        reachable_routes = (
            {}
            if self.deployment_pending
            else {
                f"{x},{y}": ReachableRouteView(
                    cost=result.cost,
                    path=[Vec2(x=px, y=py) for px, py in result.preview_path()],
                )
                for (x, y), result in sorted(self._reachable.items())
                if (x, y) != selected_pos
            }
        )
        arena_biome = (
            "underwater"
            if self.underwater
            else ("interior" if self.botanical_context is not None else "marsh")
        )
        strike_tiles, attackable, ability_tiles = self._targeting_lists(selected)

        # A roll that interrupts a settle rewinds to before it, so that playback is
        # pending again. The client has already played it and must see the prompt.
        roll_suspended = getattr(self, '_tactical_resume', None) is not None
        playback = None if roll_suspended else self._playback_model()
        move_playback = playback if isinstance(playback, MovePlayback) else None
        viewed = [
            self._view_unit(unit)
            for unit in self.units.values()
            if is_unit_visible_in_state(self, unit)
        ]
        attackable = [
            item for item in attackable if is_target_visible_to_party(self, item.unit_id)
        ]
        from srd.hunter_devotion import light_cells
        bright, dim = light_cells(self)
        from srd.metamagic import effective
        armed = get_ability(self.armed_action_id) if selected and self.armed_action_id in ABILITIES else None
        armed = self._effective_ability(selected, armed) if armed else None
        if armed and armed.id == 'command':
            armed = replace(armed, max_targets=armed.slot_level)
        has_conscious_hero = any(
            u.controller == "player" and u.hp > 0 and not u.dead
            for u in self.units.values()
        )
        auto_end_turn = bool(
            not self.deployment_pending
            and not self.initiative_ties
            and not self.combat_over
            and self.pending_decision is None
            and playback is None
            and self.initiative_order
            and selected is not None
            and selected.id == self.active_unit_id
            and selected.controller == "player"
            and selected.hp <= 0
            and not selected.dead
            and "unconscious" in selected.conditions
            and has_conscious_hero
        )
        callout = getattr(self, "_death_save_callout", None)
        visible_callout = (
            callout
            if callout is not None
            and (
                is_target_visible_to_party(self, callout.unit_id)
                or (
                    callout.unit_id in self.units
                    and self.units[callout.unit_id].controller == "player"
                )
            )
            else None
        )
        return GameState(
            bright_light_tiles=[Vec2(x=x,y=y) for x,y in sorted(bright)],
            dim_light_tiles=[Vec2(x=x,y=y) for x,y in sorted(dim)],
            void_tiles=[Vec2(x=x,y=y) for x,y in sorted(self.void_tiles)],
            visible_tiles=None if self.visible_cells is None else [Vec2(x=x,y=y) for x,y in sorted(self.visible_cells)],
            discovered_tiles=[Vec2(x=x,y=y) for x,y in sorted(self.discovered_cells)],
            areas=[area for unit in self.units.values() for area in unit.area_effects],
            pending_decision=self.pending_decision if self._pending is None or roll_suspended else None,
            width=self.grid.width,
            height=self.grid.height,
            units=viewed,
            party=party_views_from_units(viewed),
            selected_unit_id=self.selected_unit_id,
            reachable_tiles=[] if self.deployment_pending else reachable_tiles,
            reachable_routes=reachable_routes,
            difficult_tiles=[Vec2(x=x, y=y) for (x, y) in sorted(self.difficult_terrain)],
            arena_biome=arena_biome,
            underwater=self.underwater,
            underwater_depth_feet=self.underwater_depth_feet,
            flight_moves=self._flight_move_views(selected),
            foot_heights_feet=self._measured_view_heights([self.units[row.id] for row in viewed]),
            support_heights_feet=self._measured_view_supports(),
            strike_tiles=[] if self.deployment_pending else strike_tiles,
            attackable_unit_ids=[] if self.deployment_pending else attackable,
            attack_cost=None,
            active_side=self.active_side,
            active_unit_id=self.active_unit_id,
            round_number=self.round_number,
            initiative_order=[
                entry
                for entry in self.initiative_views()
                if is_target_visible_to_party(self, entry["unit_id"])
            ],
            initiative_ties=self.initiative_ties,
            encounter=self.encounter,
            approach=self.approach,
            deployment_tiles=[
                Vec2(x=x, y=y) for (x, y) in sorted(self.deployment_zone)
            ],
            show_deployment_zone=self.show_deployment_zone,
            deployment_pending=self.deployment_pending,
            deployment_targets=self.deployment_targets() if self.deployment_pending else [],
            playback=playback,
            move_playback=move_playback,
            water_tiles=[Vec2(x=x, y=y) for (x, y) in sorted(self.water_tiles)],
            elevation_tiles=[
                Vec2(x=x, y=y) for (x, y) in sorted(self.elevation_tiles)
            ],
            cover_tiles=[Vec2(x=x, y=y) for (x, y) in sorted(self.cover_tiles)],
            move_info=_move_info(selected, maximum=self._measured_view_speed(selected)
                                 if selected is not None else None),
            combat_actions=[] if self.deployment_pending else self._combat_actions(selected),
            combat_log=list(self.combat_log),
            ability_tiles=ability_tiles,
            area_aim_tiles=area_aim_tiles_for_session(self, selected, armed),
            area_target=getattr(self, "status_aim", None) if self.armed_action_id in AREA_SPELLS else None,
            condition_choices=["blinded", "deafened"] if self.armed_action_id == "blindness_deafness" and self.selected_target_ids else [],
            cast_slot_choices=(self._paid_slot_choices(selected, get_ability(self.armed_action_id))
                if selected and self.armed_action_id in ABILITIES and get_ability(self.armed_action_id).slot_level and not self._source_activation(selected, armed) and not self._class_free_spell_use(selected, armed) else []),
            cast_slot_level=getattr(self, "cast_slot_level", None),
            cast_requires_confirmation=bool(armed and armed.multi_confirm),
            cast_target_limit=armed.max_targets if armed and armed.multi_confirm else (2 if self.armed_action_id in {"charm_person", 'animal_friendship', 'command'} and getattr(self, "cast_slot_level", None) == 2 else 1),
            armed_action_id=self.armed_action_id,
            selected_target_ids=list(self.selected_target_ids),
            skill_choices=(
                list(ALL_SKILLS)
                if self.armed_action_id == "guidance" and self.selected_target_ids
                else []
            ),
            auto_end_turn=auto_end_turn,
            death_save_callout=visible_callout,
        )

    def _view_unit(self, unit: Unit) -> Unit:
        from character_art import effective_unit_portrait
        from combat import effective_ac
        inactive = bool(set(unit.conditions) & {"incapacitated", "paralyzed", "unconscious"}) or unit.hp <= 0
        return unit.model_copy(
            update={
                "portrait": effective_unit_portrait(unit),
                "armor_class": effective_ac(unit),
                "movement_max": self._measured_view_speed(unit),
                "effects": collect_unit_effects(unit, self.units.values(), session=self),
                "submerged": "drowning" in unit.conditions or (
                    unit.kind == "kessel" and (unit.position.x, unit.position.y) in self.water_tiles
                ),
                "concealed": is_unit_concealed(unit, self.units.values(), botanical_context=self.botanical_context),
                "action_available": unit.action_available and not inactive,
                "bonus_available": unit.bonus_available and not inactive,
                "reaction_available": unit.reaction_available and not inactive,
            }
        )


    def apply(self, action: GameAction) -> GameState:
        return dispatch_combat_action(self, action)

    def _selected_position(self) -> tuple[int, int] | None:
        if self.selected_unit_id is None:
            return None
        unit = self.units.get(self.selected_unit_id)
        if unit is None:
            return None
        return (unit.position.x, unit.position.y)

    def _occupied(
        self, *, except_unit_id: str | None = None
    ) -> set[tuple[int, int]]:
        return movement_occupied_cells(self, except_unit_id=except_unit_id)

    def _move_layers(
        self, unit: Unit
    ) -> tuple[set[tuple[int, int]], set[tuple[int, int]], set[tuple[int, int]]]:
        """Split occupancy for Playing on a Grid movement."""
        return compute_move_layers(self, unit)

    def _living(self, controller: str) -> list[Unit]:
        from srd.spells_l4_l6.magic_jar import soul_only
        return [
            unit
            for unit in self.units.values()
            if unit.controller == controller
            and unit.hp > 0
            and not unit.surrendered
            and not unit.bystander
            and not soul_only(unit)
        ]

    def _recompute_reachable(self, unit: Unit) -> None:
        recompute_reachable(self, unit)

    def _require_player_turn(self) -> None:
        if self.active_side != "player":
            raise ValueError("Not the player's turn")

    def _walk_events_with_oa(
        self,
        unit: Unit,
        path: list[tuple[int, int]],
        facings: list[str],
        *,
        cancellable: bool,
    ) -> list[PendingPlayback]:
        wrap = getattr(self, "_wrap_support_walk_events_with_oa", None)
        if wrap is not None:
            return wrap(
                unit,
                path,
                facings,
                cancellable=cancellable,
                proceed=lambda: walk_events_with_oa(
                    self, unit, path, facings, cancellable=cancellable
                ),
            )
        return walk_events_with_oa(self, unit, path, facings, cancellable=cancellable)

    def _queue_walk_with_oa(
        self,
        unit: Unit,
        path: list[tuple[int, int]],
        facings: list[str],
        *,
        cancellable: bool,
    ) -> None:
        path, facings = self._discovery_path(unit, path, facings)
        for event in self._walk_events_with_oa(
            unit, path, facings, cancellable=cancellable
        ):
            self._enqueue(event)


    def _try_resolve_combat(
        self, attacker_id: str, defender_id: str, *, opportunity: bool = False, reckless: bool = False, torch: bool = False,
        multiattack: bool = False,
    ) -> PendingCombat | None:
        attacker = self.units.get(attacker_id)
        # Equipment â†’ Light, rules/SRD_CC_v5.2.pdf: use the other held weapon.
        profile = attacker.offhand_profile if (attacker and not opportunity and
            self._uses_light_attack(attacker)) else {}
        if torch:
            from srd.carried_light import torch_profile
            profile = torch_profile(attacker)
        previous = {key: getattr(attacker, key) for key in profile}
        try:
            for key, value in profile.items():
                setattr(attacker, key, value)
            return self._resolve_held_weapon(attacker_id, defender_id, opportunity=opportunity, reckless=reckless,
                                             multiattack=multiattack)
        finally:
            for key, value in previous.items():
                setattr(attacker, key, value)

    def _resolve_held_weapon(
        self, attacker_id: str, defender_id: str, *, opportunity: bool = False, reckless: bool = False, cleave: bool = False, horde: bool = False,
        multiattack: bool = False,
    ) -> PendingCombat | None:
        attacker = self.units.get(attacker_id)
        defender = self.units.get(defender_id)
        if attacker is None or defender is None:
            return None
        if attacker.hp <= 0 or defender.dead:
            return None
        if defender.controller == "scenery" or attacker.controller == "scenery":
            return None
        if attacker.controller == defender.controller:
            return None
        origin = (attacker.position.x, attacker.position.y)
        target = (defender.position.x, defender.position.y)
        occupied = self._occupied(except_unit_id=attacker.id)
        if not can_weapon_target(self, attacker, defender, occupied=occupied):
            return None
        if opportunity:
            from srd.opportunity import can_make_opportunity

            if "disengage" in defender.conditions:
                return None
            from srd.wild_shape import active_form
            form = active_form(defender)
            if form is not None and form.id == 'rat':
                return None
            if not can_make_opportunity(attacker):
                return None
            # Opportunity Attacks, rules/SRD_CC_v5.2.pdf: a creature
            # must still be visible when a retained attack actually resolves.
            if not observer_sees_target(
                attacker,
                defender,
                self.units.values(),
                botanical_context=self.botanical_context,
            ):
                return None
        elif multiattack:
            if set(attacker.conditions) & {"incapacitated", "paralyzed", "unconscious"}:
                return None
        elif not (cleave or horde) and not self._can_afford_attack(attacker):
            return None

        # Sanctuary p159, rules/SRD_CC_v5.2.pdf: WIS save to target a warded creature.
        sanc_mode, sanc_target = self._check_sanctuary_weapon(
            attacker, defender, opportunity=opportunity, cleave=cleave, horde=horde, multiattack=multiattack
        )
        if sanc_mode == "blocked":
            af = facing_toward(origin, target)
            df = facing_toward(target, origin)
            return PendingCombat(
                id=self._next_playback_id(),
                attacker_id=attacker.id,
                defender_id=defender.id,
                attacker_facing=af,
                defender_facing=df,
                outcome="miss",
                damage=0,
                resolved=True,
                opportunity=opportunity,
                delivery="buff",
                impact=ImpactSpec(
                    style="buff",
                    asset="sanctuary",
                    origin=Vec2(x=origin[0], y=origin[1]),
                    target=Vec2(x=target[0], y=target[1]),
                ),
                attack_name="Sanctuary",
            )
        if sanc_mode == "redirect" and sanc_target is not None:
            defender = sanc_target
            target = (defender.position.x, defender.position.y)
        self._break_sanctuary_if_active(attacker, reason="attack roll")

        if attacker.class_kit == 'barbarian':
            from srd.barbarian import record_attack_roll
            record_attack_roll(attacker, reckless=reckless,
                own_turn=self._is_own_turn(attacker),
                enemy=True)
        from srd.hunter_devotion import attack_start
        attack_start(self, attacker, opportunity=opportunity, extra=cleave or horde)
        if defender.id not in attacker.attacked_this_turn:
            attacker.attacked_this_turn.append(defender.id)
        defender_facing_at_strike = defender.facing
        dice = Dice(self.rng)
        bless_d4 = (
            dice.roll(1, 4) if "blessed" in attacker.conditions else 0
        )
        gb_adv = defender.guiding_bolt_advantage_sides > 0
        mockery = "vicious_mockery" in attacker.conditions
        curse_meta = attacker.spell_modifiers.get("bestow_curse") or {}
        curse_dis = (
            "bestow_curse" in attacker.conditions
            and curse_meta.get("mode") == "attack"
            and curse_meta.get("caster") == defender.id
        )
        from srd.hunter_devotion import light_cells
        bright, dim = light_cells(self)
        dark = bool(set(defender.occupied_cells()).issubset(attacker.unlit_cells))
        _, invis_dis = unseen_attack_flags(
            attacker, defender, self.units.values()
        , botanical_context=self.botanical_context)
        light_bonus = (
            not opportunity and not horde and not cleave
            and self._uses_light_attack(attacker)
        )
        saved_mod = attacker.damage_modifier
        from srd.c5_l6_12_classes import has_fighting_style
        if cleave:
            attacker.damage_modifier = min(0, saved_mod)
        elif light_bonus and not has_fighting_style(attacker, "two_weapon_fighting"):
            attacker.damage_modifier = min(0, saved_mod)
        result = resolve_unit_attack(
            attacker,
            defender,
            dice,
            self.units.values(),
            advantage=gb_adv,
            extra_bonus=bless_d4,
            extra_disadvantage=mockery or dark or curse_dis or (opportunity and "boots_of_speed" in defender.conditions),
            defer_damage=self._c5_weapon_pause_needed(attacker, defender),
            botanical_context=self.botanical_context,
        )
        attacker.damage_modifier = saved_mod
        if result.intercepted:
            self._push_log("spell", actor=defender.name, text=f"A Mirror Image duplicate of {defender.name} takes the hit and vanishes.")
        was_hidden = bool(has_hide_condition(attacker))
        saved_stealth_dc = attacker.stealth_dc
        self._end_hide_if_any(attacker, "attack roll")
        if mockery:
            attacker.conditions = [
                item for item in attacker.conditions if item != "vicious_mockery"
            ]
        if gb_adv:
            defender.guiding_bolt_advantage_sides = 0
        from srd.wave_d2 import consume_familiar_help_advantage
        consume_familiar_help_advantage(attacker, defender)
        return resolve_pre_damage_attack_reactions(
            attacker,
            defender,
            result,
            '_finish_held_weapon',
            {'attacker': attacker, 'bless_d4': bless_d4, 'cleave': cleave, 'horde': horde, 'multiattack': multiattack, 'dark': dark, 'defender': defender, 'defender_facing_at_strike': defender_facing_at_strike, 'dice': dice, 'invis_dis': invis_dis, 'light_bonus': light_bonus, 'mockery': mockery, 'opportunity': opportunity, 'origin': origin, 'result': result, 'target': target, 'was_hidden': was_hidden, 'saved_stealth_dc': saved_stealth_dc},
            units=self.units.values(),
            paid_casts=self._spell_slot_turn.paid_casts,
            callbacks=session_reaction_callbacks(self),
            weapon=True,
            profile_unit=attacker,
            shield_attack_fn=self._shield_attack,
        )

    @measured_playback
    def _finish_held_weapon(self, *, attacker, bless_d4, cleave, horde=False, multiattack=False, dark, defender, defender_facing_at_strike, dice, invis_dis, light_bonus, mockery, opportunity, origin, result, target, was_hidden=False, saved_stealth_dc=None):
        if result.deferred_damage is not None:
            return self._start_c5_held_weapon(attacker=attacker, bless_d4=bless_d4, cleave=cleave, horde=horde, multiattack=multiattack, dark=dark, defender=defender, defender_facing_at_strike=defender_facing_at_strike, dice=dice, invis_dis=invis_dis, light_bonus=light_bonus, mockery=mockery, opportunity=opportunity, origin=origin, result=result, target=target, was_hidden=was_hidden, saved_stealth_dc=saved_stealth_dc)
        sneak_faces: list[int] = []
        sneak_extra = 0
        sneak_check = None
        mark_extra = 0
        extra_lines: list[tuple[str, str, int | None]] = []  # Logged with the attack, not before it.
        held_lines: list = []
        hit = result.outcome == "hit"
        if hit:
            attacker.last_weapon_hit_id = defender.id
            attacker.last_weapon_hit_critical = bool(result.critical)
            result = self._apply_savage_attacker(attacker, defender, dice, result)
            sneak_check = evaluate_sneak(
                attacker,
                defender,
                defender_facing=defender_facing_at_strike,
                already_used=attacker.id in self._sneak_used_this_turn,
                advantage=result.advantage,
            )
            if sneak_check.applied:
                n = sneak_check.dice_count * (2 if result.critical else 1)
                sneak_faces = dice.roll_faces(n, 6)
                sneak_extra = sum(sneak_faces)
                self._sneak_used_this_turn.add(attacker.id)
            if (
                attacker.concentrating_ability == "hunters_mark"
                and defender.id in attacker.concentration_target_ids
            ):
                from srd.c5_l6_12_classes import hunters_mark_damage_die
                mark_extra = dice.roll(2 if result.critical else 1, hunters_mark_damage_die(attacker))
            force_extra = mark_extra
            from srd.hunter_devotion import colossus, hit_damage_type
            hunter_extra = colossus(self, attacker, defender, dice, result.critical)
            if hunter_extra:
                extra_lines.append(('damage', f'Colossus Slayer: {hunter_extra} extra damage.', hunter_extra))
            weapon_type = hit_damage_type(attacker)
            from srd.wave_c import choose_preferred_damage_type, shillelagh_active
            if shillelagh_active(attacker):
                weapon_type = choose_preferred_damage_type(defender, "force", weapon_type)
            if result.d20 == 20:
                from srd.epic_boons import irresistible_offense_nat20_bonus
                io_bonus = irresistible_offense_nat20_bonus(attacker)
                if io_bonus > 0:
                    extra_lines.append((
                        'damage',
                        f'Overwhelming Strike (natural 20): +{io_bonus} extra {weapon_type} damage.',
                        io_bonus,
                    ))
            dealt = result.damage + sneak_extra + hunter_extra
            if attacker.class_kit == 'barbarian':
                from srd.barbarian import frenzy_damage
                frenzy = frenzy_damage(attacker, dice, critical=result.critical,
                    own_turn=self._is_own_turn(attacker))
                mark_extra += frenzy
                dealt += frenzy
                if frenzy:
                    extra_lines.append(('check',
                        f'{attacker.name} deals {frenzy} extra {attacker.damage_type} damage with Frenzy.', None))
            if "enfeebled" in attacker.conditions:
                dealt = max(0, dealt - dice.roll(1, 8))
            if "enlarged" in attacker.conditions:
                dealt += dice.roll(2 if result.critical else 1, 4)
            elif "reduced" in attacker.conditions and dealt > 0:
                dealt = max(1, dealt - dice.roll(1, 4))
            total = dealt + force_extra
            if result.damage_faces or sneak_faces or mark_extra:
                total = self._cut_damage_roll(attacker, dice, total, 'weapon damage')
            result, sneak_extra, mark_extra, dealt, force_extra = apply_weapon_damage_cut(
                result, sneak_extra, mark_extra, dealt, force_extra, total
            )
            rider, rider_type = self._block_rider(attacker, dice, result.critical)
            if rider:
                mark_extra += rider
                extra_lines.append(('damage',
                                    f'{attacker.attack_name}: {rider} extra {rider_type.title()} damage.', rider))
            divine_extra = dice.roll(2 if result.critical else 1, 4) if "divine_favor" in attacker.conditions else 0
            if divine_extra:
                mark_extra += divine_extra
                extra_lines.append(('damage', f'Divine Favor: {divine_extra} extra Radiant damage.', divine_extra))
            from srd.magic_items import roll_magic_weapon_extra_damage
            magic_chunks = roll_magic_weapon_extra_damage(attacker, defender, dice, critical=result.critical)
            for mdmg, mdtype in magic_chunks:
                if mdmg > 0:
                    mark_extra += mdmg
                    extra_lines.append(('damage', f'{attacker.attack_name}: {mdmg} extra {mdtype.title()} damage.', mdmg))
            taken = self._hurt(defender, dealt, dice, damage_type=weapon_type, source=attacker,
                critical=result.critical, components=[(dealt, weapon_type), (force_extra, 'force'),
                                                      *([(divine_extra, 'radiant')] if divine_extra else []),
                                                      *([(rider, rider_type)] if rider else []),
                                                      *magic_chunks])
            self._block_on_hit(attacker, defender, dice)
            held_lines = self._prep_damage_on_hit(attacker, defender, dice)
            self._vasan_on_hit(attacker, defender)
            self._block_drain(attacker, defender, taken)
            self._borders_corrosive_on_hit(attacker, defender, dice, taken)
            if hasattr(self, "_warlock_on_pact_weapon_hit"):
                self._warlock_on_pact_weapon_hit(attacker, defender, dice=dice, critical=result.critical)
            from game_spells_l4_l6 import run_attack_hit as _run_l4_l6_attack_hit
            from game_spells_l7_l9 import (
                notify_time_stop_affect as _notify_ts,
                run_attack_hit as _run_l7_l9_attack_hit,
            )

            _run_l4_l6_attack_hit(self, attacker, defender, dice=dice, critical=result.critical)
            _run_l7_l9_attack_hit(
                self, attacker, defender, dice=dice, critical=result.critical,
                melee=(attacker.attack_kind == "melee"),
            )
            _notify_ts(self, attacker, [defender])
            dispatch_attack_damage_reactions(
                defender,
                attacker,
                taken,
                damage_type=weapon_type,
                attack_kind=attacker.attack_kind,
                on_monk_attack_damage_reaction=getattr(self, "_monk_on_attack_damage_reaction", None),
            )
            if hasattr(self, "_monk_offer_stunning_strike") and attacker.attack_kind == "melee":
                self._monk_offer_stunning_strike(attacker, defender)
            if hasattr(self, "_tier4_offer_quivering_palm") and attacker.attack_kind == "melee":
                self._tier4_offer_quivering_palm(attacker, defender)
            if hasattr(self, "_tier4_offer_hurl_through_hell"):
                self._tier4_offer_hurl_through_hell(attacker, defender)
            if hasattr(self, "_species_on_attack_hit"):
                self._species_on_attack_hit(attacker, defender, damage_dealt=taken)
        if "enfeebled_next" in attacker.conditions:
            attacker.conditions = [
                item for item in attacker.conditions if item != "enfeebled_next"
            ]
        if cleave or horde or multiattack:
            pass  # Extra attack, not another Action or Light attack.
        elif opportunity:
            spend_opportunity_reaction(attacker)
        elif attacker.action_available or attacker.extra_action or self._remaining_attack_strikes(attacker):
            self._consume_attack_strike(attacker)
            if "light" in attacker.weapon_properties and (not attacker.equipment_managed or attacker.offhand_profile):
                attacker.light_extra_ready = True
        else:
            from srd.mastery import nick_ready
            if nick_ready(attacker):
                attacker.mastery_used.append('nick')
            else:
                attacker.bonus_available = False
                if hasattr(self, "_end_merge_with_shadows"):
                    self._end_merge_with_shadows(attacker, "Bonus Action")
            attacker.light_extra_ready = False
        attacker_facing = facing_toward(origin, target)
        defender_facing = facing_toward(target, origin)
        attacker.facing = attacker_facing
        defender.facing = defender_facing
        delivery: CombatDelivery = (
            "projectile" if is_ranged(attacker) else "melee"
        )
        projectile: ProjectileSpec | None = None
        if delivery == "projectile":
            miss_x, miss_y = overshoot_tile(origin, target)
            projectile = ProjectileSpec(
                style=attacker.projectile_style or "orb",
                asset=weapon_projectile_asset(attacker),
                origin=Vec2(x=origin[0], y=origin[1]),
                target=Vec2(x=target[0], y=target[1]),
                facing=attacker_facing,
                miss_end=Vec2(x=miss_x, y=miss_y),
            )
        dis_reasons: list[str] = []
        if has_ranged_disadvantage(attacker, self.units.values(), botanical_context=self.botanical_context):
            dis_reasons.append("enemy within 5 ft")
        if is_dodging(defender) and observer_can_see(
            attacker, defender, self.units.values()
        , botanical_context=self.botanical_context):
            dis_reasons.append("target is dodging")
        if invis_dis:
            dis_reasons.append("target is hidden")
        if mockery:
            dis_reasons.append("vicious mockery")
        if dark:
            dis_reasons.append("darkness")
        self._log_resolved_attack(
            attacker,
            defender,
            result_d20=result.d20,
            d20_other=result.d20_other,
            attack_bonus=result.d20_total - result.d20 - bless_d4,
            d20_total=result.d20_total,
            target_ac=result.target_ac,
            hit=hit,
            advantage=result.advantage,
            disadvantage=result.disadvantage,
            disadvantage_reason=(
                ", ".join(dis_reasons) if (result.disadvantage and dis_reasons) else None
            ),
            critical=result.critical,
            damage_faces=list(result.damage_faces),
            weapon_damage=result.damage,
            sneak_check=sneak_check,
            sneak_faces=sneak_faces,
            sneak_extra=sneak_extra,
            extra_bonus=bless_d4,
            damage_type=weapon_type if hit else None,
            extra_lines=extra_lines,
        )
        self._release_log(held_lines)
        self._after_weapon_mastery(attacker, defender, result)
        from srd.hunter_devotion import offer_horde
        offer_horde(self, attacker, defender)
        if not opportunity and not cleave and not light_bonus and self._is_own_turn(attacker):
            self._offer_punch_and_grab(attacker, defender, result)
        total_damage = result.damage + sneak_extra + mark_extra + (hunter_extra if hit else 0)
        resolved_damage_type = weapon_type if hit else (attacker.damage_type or "")
        return PendingCombat(
            id=self._next_playback_id(),
            attacker_id=attacker.id,
            defender_id=defender.id,
            attacker_facing=attacker_facing,
            defender_facing=defender_facing,
            outcome=result.outcome,
            damage=total_damage,
            damage_type=resolved_damage_type,
            resolved=True,
            opportunity=opportunity,
            delivery=delivery,
            projectile=projectile,
            d20=result.d20,
            d20_total=result.d20_total,
            target_ac=result.target_ac,
            disadvantage=result.disadvantage,
            advantage=result.advantage,
            critical=result.critical,
            attack_name=attacker.attack_name,
            target_results=[
                CombatTargetResult(
                    unit_id=defender.id,
                    damage=total_damage if hit else 0,
                    damage_type=resolved_damage_type,
                    outcome=result.outcome,
                    critical=result.critical,
                    downed=defender.hp <= 0,
                )
            ],
        )


    def _log_resolved_attack(
        self,
        attacker: Unit,
        defender: Unit,
        *,
        result_d20: int,
        d20_other: int | None,
        attack_bonus: int,
        d20_total: int,
        target_ac: int,
        hit: bool,
        advantage: bool,
        disadvantage: bool,
        disadvantage_reason: str | None,
        critical: bool,
        damage_faces: list[int],
        weapon_damage: int,
        sneak_check: SneakCheck | None,
        sneak_faces: list[int],
        sneak_extra: int,
        extra_bonus: int = 0,
        damage_type: str | None = None,
        extra_lines: Iterable[tuple[str, str, int | None]] = (),
    ) -> None:
        """Log one attack roll and everything it dealt, in reading order.

        `extra_lines` holds `(kind, text, damage)` for damage riders (stat-block riders,
        Colossus Slayer, Frenzy, Divine Favor). They follow the roll they belong to: logged
        earlier they read as part of the previous strike, even when that one missed.
        """
        kind, text = format_attack_line(
            attacker,
            defender,
            d20=result_d20,
            d20_other=d20_other,
            attack_bonus=attack_bonus,
            d20_total=d20_total,
            target_ac=target_ac,
            hit=hit,
            advantage=advantage,
            disadvantage=disadvantage,
            disadvantage_reason=disadvantage_reason,
            critical=critical,
            extra_bonus=extra_bonus,
        )
        self._push_log(
            kind,
            actor=attacker.name,
            target=defender.name,
            text=text,
            d20=result_d20,
            d20_other=d20_other,
            attack_bonus=attack_bonus,
            d20_total=d20_total,
            target_ac=target_ac,
            advantage=advantage,
            disadvantage=disadvantage,
            disadvantage_reason=disadvantage_reason,
            hit=hit,
            critical=critical,
            attack_name=attacker.attack_name,
        )
        if hit:
            self._push_log(
                "damage",
                actor=attacker.name,
                target=defender.name,
                text=format_damage_line(
                    attacker.model_copy(update={'damage_type': damage_type}) if damage_type else attacker,
                    faces=damage_faces,
                    modifier=weapon_damage - sum(damage_faces),
                    total=weapon_damage,
                    critical=critical,
                ),
                damage=weapon_damage,
                damage_faces=damage_faces,
                attack_name=attacker.attack_name,
                critical=critical,
            )
        if sneak_check is not None and sneak_check.eligible:
            self._push_log(
                "sneak",
                actor=attacker.name,
                target=defender.name,
                text=format_sneak_line(
                    applied=sneak_check.applied,
                    dice_count=sneak_check.dice_count,
                    faces=sneak_faces,
                    reason=sneak_check.reason,
                    critical=critical,
                ),
                sneak_applied=sneak_check.applied,
                sneak_dice=sneak_check.dice_count,
                sneak_faces=sneak_faces,
                sneak_reason=sneak_check.reason,
                damage=sneak_extra if sneak_check.applied else 0,
                critical=critical,
            )
        for extra_kind, extra_text, extra_damage in extra_lines:
            self._push_log(
                extra_kind,
                actor=attacker.name,
                target=defender.name,
                text=extra_text,
                **({} if extra_damage is None else {"damage": extra_damage}),
            )
        if hit and defender.hp <= 0:
            self._push_log(
                "downed",
                actor=defender.name,
                target=defender.name,
                text=format_downed_line(defender),
            )

    def _apply_walk(
        self, unit: Unit, path: list[tuple[int, int]], facings: list[str], stop_index: int, *, forced: bool = False, planning: bool = False, ordinary: bool = True
    ) -> None:
        support_apply = getattr(self, "_support_top_apply_walk", None)
        if support_apply is not None and support_apply(
            unit, path, facings, stop_index, forced=forced, planning=planning, ordinary=ordinary
        ):
            return
        if stop_index < 0 or stop_index >= len(path):
            raise ValueError("Stop is not on the path")
        walked = path[: stop_index + 1]
        if self.botanical_context is not None and not forced and not planning and ordinary:
            self._sync_measured_remaining(unit)
        previous_cells=set(unit.occupied_cells())
        previous_height = None
        if self.botanical_context is not None:
            from adventure.botanical_flight_reach import physical_foot_height
            previous_height = physical_foot_height(self.botanical_context.geometry, unit)
        dest = walked[-1]
        from srd.grapple import held_by
        cost = compute_walk_cost(self, unit, walked, forced=forced)
        if unit.dragging and not forced and not planning:
            for held in held_by(unit,self.units.values()):
                for start, finish in zip(walked, walked[1:]):
                    previous_held_cells=set(held.occupied_cells())
                    prev_held_xy = (held.position.x, held.position.y)
                    next_held_xy = (held.position.x+finish[0]-start[0], held.position.y+finish[1]-start[1])
                    held.position=Vec3(x=next_held_xy[0],y=next_held_xy[1],z=held.position.z)
                    self._web_enter(held,previous_held_cells)
                    self._wave_b_walk_step(held, prev_held_xy, next_held_xy, planning=planning)
                    self._wave_c_walk_step(held, prev_held_xy, next_held_xy, planning=planning)
                    self._w4_illusion_walk_step(held, next_held_xy, planning=planning)
        if not planning and len(walked) > 1:
            for prev_xy, next_xy in zip(walked, walked[1:]):
                unit.position = Vec3(x=next_xy[0], y=next_xy[1], z=unit.position.z)
                self._wave_b_walk_step(unit, prev_xy, next_xy, planning=planning)
                self._wave_c_walk_step(unit, prev_xy, next_xy, planning=planning)
                self._w4_illusion_walk_step(unit, next_xy, planning=planning)
                self._c5_l3_on_unit_moved(unit)
                self._c5_l3_rem_on_unit_moved(unit)
                self._c5_l4_l6_on_unit_moved(unit)
                if unit.hp <= 0:
                    break
        else:
            unit.position = Vec3(x=dest[0], y=dest[1], z=unit.position.z)
        from srd.grapple import refresh_grapples
        if not planning:
            refresh_grapples(self.units.values())
            self._sync_warding_bonds()
            self._sync_silence_units()
            self._sync_spirit_guardians_slow()
        if stop_index > 0 and facings:
            unit.facing = cast(Facing, facings[stop_index - 1])
        unit.moved_this_turn |= len(walked) > 1
        unit.movement_remaining = max(
            0.0, round(unit.movement_remaining - cost, 4)
        )
        if self.botanical_context is not None and not forced and not planning and ordinary:
            self._record_measured_distance(unit, cost)
        if not planning:
            self._web_enter(unit,previous_cells,previous_height_feet=previous_height)
            if getattr(self, '_monster_web_context', None) is not None:
                self.refresh_monster_web_contacts()
            self._notice_hidden_units()

    def _finish_player_after_action(self, unit: Unit | None) -> GameState:
        if (unit is not None and self.selected_unit_id == unit.id
                and self.armed_action_id in {attack_action_id(unit.attack_name), 'reckless_attack'}
                and not self._can_afford_attack(unit)):
            self._disarm()
        if (
            unit is not None
            and self.selected_unit_id == unit.id
            and unit.id in self.units
        ):
            self._recompute_reachable(unit)
        else:
            self._reachable = {}
        if hasattr(self, "_maybe_offer_blink_steps"):
            blink_actor = unit
            if blink_actor is None or not blink_actor.feature_uses.get("blink_steps_auto", 0):
                blink_actor = next(
                    (
                        u for u in self.units.values()
                        if u.controller == "player" and u.feature_uses.get("blink_steps_auto", 0)
                    ),
                    None,
                )
            self._maybe_offer_blink_steps(blink_actor)
        return self.to_state()

    def _begin_player_turn(self) -> GameState:
        self._spell_slot_turn.reset()
        if not self.initiative_order:
            self._aid_elapsed(1, now_round=self._aid_now_round())
            from game_spells_l4_l6.transport_via_plants import expire_links
            expire_links(self)
        self._attack_actions.clear()
        from srd.barbarian import end_turn, start_turn
        for unit in self.units.values():
            if unit.class_kit == 'barbarian':
                end_turn(unit) if unit.controller == 'ai' else start_turn(unit)
        self._status_tick("ai", end=True)
        if not self.initiative_order:
            self._raven_end_any_turn(ending_side="ai")
        self.active_side = "player"
        self._sneak_used_this_turn = set()
        self._savage_used_this_turn = set()
        self._resistance_used_this_turn = set()
        self._tick_concentration("player")
        self._tick_timed_conditions("player")
        self._status_tick("player")
        for unit in self.units.values():
            if unit.controller == "ai" and "vicious_mockery" in unit.conditions:
                unit.conditions = [
                    item for item in unit.conditions if item != "vicious_mockery"
                ]
            unit.last_weapon_hit_id = ""
            unit.last_weapon_hit_critical = False
            if unit.controller == "player" and "displacement_suppressed" in unit.conditions:
                unit.conditions = [c for c in unit.conditions if c != "displacement_suppressed"]
            if unit.controller == "player" and unit.hp > 0:
                if not self.initiative_order:
                    self._raven_start_turn(unit)
                    if hasattr(self, "_tier4_turn_start"):
                        self._tier4_turn_start(unit)
                from srd.c1_support import reset_aim
                reset_aim(unit)
                unit.command_turn = False
                unit.movement_remaining = unit.movement_max
                if {"wind_walk", "magic_jar_soul"}.intersection(unit.conditions):
                    from srd.mastery import effective_speed
                    unit.movement_remaining = effective_speed(unit)
                unit.action_available = True
                unit.bonus_available = True
                unit.reaction_available = True
                unit.extra_action = False
                unit.light_extra_ready = False
                unit.leveled_spell_this_turn = False
                from srd.w7_equipment import reset_turn_weapon_interaction
                reset_turn_weapon_interaction(unit)
                unit.conditions = [
                    item
                    for item in unit.conditions
                    if item not in {"quickened", "quickened_used"}
                ]
        return self.to_state()

    def _advance_queue(self) -> GameState:
        quiet_advance = getattr(self, "_advance_quiet_movement_queue", None)
        if quiet_advance is not None:
            quiet_state = quiet_advance()
            if quiet_state is not None:
                return quiet_state
        from game_botanical_scene_elapsed import native_elapsed_queue
        if native_elapsed_queue(self):
            return self.to_state()
        if self.pending_decision is not None:
            self._pending = None
            return self.to_state()
        if self._decision_queue:
            self._pending = None
            self.pending_decision, self._decision_data = self._decision_queue.pop(0)
            return self.to_state()
        if self._playback_queue:
            self._pending = self._playback_queue.pop(0)
            self._activate_pending()
        else:
            self._pending = None
            from game_spells_l4_l6.wind_walk import finish_climbs
            finish_climbs(self)
            self._check_combat_over()
            if not self.combat_over and self._pending_ai_bonus_hide:
                pending_hides = sorted(self._pending_ai_bonus_hide)
                self._pending_ai_bonus_hide.clear()
                for uid in pending_hides:
                    self._resolve_ai_nimble_hide(uid)
        if self.pending_decision is not None:
            return self.to_state()
        if self._pending is None and self.initiative_order:
            step = self._resume_fear_turn()
            if step == "queued":
                return self.to_state()
            if step == "complete":
                return self._finish_individual_turn()
            active = self.units.get(self.active_unit_id)
            if step == 'released' and active and active.controller == 'ai' and active.hp > 0:
                # Source loss releases compulsion during the same turn. Plan
                # with the remaining paid resources before normal completion.
                self._plan_enemy_turn([active])
                if self._pending is not None or self.pending_decision is not None:
                    return self.to_state()
            if active and (active.controller == 'ai' or active.hp <= 0 or active.command_turn):
                return self._finish_individual_turn()
        if self._pending is None and self.active_side == "enemy" and not self.initiative_order:
            return self._begin_player_turn()
        if self.active_side == "player":
            selected = (
                self.units.get(self.selected_unit_id)
                if self.selected_unit_id
                else None
            )
            return self._finish_player_after_action(selected)
        return self.to_state()

    def _remove_dead(self, unit_id: str) -> None:
        remove_obj = getattr(self, "_remove_dead_authored_object", None)
        if remove_obj is not None and remove_obj(unit_id):
            return
        from game_spells_l4_l6.magic_jar import body_falls
        if body_falls(self, unit_id):
            return
        remove_dead_creature(
            self.units,
            unit_id,
            callbacks=session_damage_callbacks(self).death,
        )

    def _select(self, unit_id: str) -> GameState:
        if self.initiative_order and unit_id != self.active_unit_id:
            raise ValueError('Only the active combatant can act.')
        self._require_player_turn()
        self._require_no_pending()
        unit = self.units.get(unit_id)
        if unit is None:
            raise ValueError(f"Unknown unit: {unit_id}")
        if unit.controller != "player":
            raise ValueError("That unit is AI-controlled")
        if unit.hp <= 0 and not self.deployment_pending:
            raise ValueError("That unit is down")
        self.selected_unit_id = unit_id
        self._disarm()
        self._recompute_reachable(unit)
        return self.to_state()

    def _deselect(self) -> GameState:
        self._require_player_turn()
        self._require_no_pending()
        self.selected_unit_id = None
        self._disarm()
        self._reachable = {}
        return self.to_state()

    def _move(self, unit_id: str, target: Vec2) -> GameState:
        support_move = getattr(self, "_support_top_move", None)
        if support_move is not None:
            state = support_move(unit_id, target)
            if state is not None:
                return state
        return plan_player_move(self, unit_id, target)

    def _consume_action(self, unit: Unit, *, magic: bool = False) -> None:
        if set(unit.conditions) & {"incapacitated", "paralyzed", "unconscious"}:
            raise ValueError("Incapacitated creatures cannot take actions.")
        # Fighter â†’ Action Surge, rules/SRD_CC_v5.2.pdf: preserve the normal
        # action for Magic when a non-Magic action can use the restricted one.
        if unit.extra_action and not magic:
            unit.extra_action = False
            if hasattr(self, "_end_merge_with_shadows"):
                self._end_merge_with_shadows(unit, "Action")
            return
        if unit.action_available:
            unit.action_available = False
            if "slowed" in unit.conditions:
                unit.bonus_available = False
            if hasattr(self, "_end_merge_with_shadows"):
                self._end_merge_with_shadows(unit, "Action")
            return
        if unit.extra_action:
            if magic:
                raise ValueError(ACTION_SURGE_MAGIC_REASON)
            unit.extra_action = False
            if hasattr(self, "_end_merge_with_shadows"):
                self._end_merge_with_shadows(unit, "Action")
            return
        raise ValueError(ACTION_SPENT_REASON)

    def _spend_dash(self, unit: Unit) -> None:
        """Spend an Action to add the unit's current Speed in squares.

        The resolver is shared by every non-scenery combatant so future AI/NPC
        turns use the same action-economy rule as player-controlled heroes.
        """
        if unit.controller == "scenery":
            raise ValueError("Scenery cannot Dash")
        self._consume_action(unit, magic=False)
        from srd.mastery import effective_speed
        extra = self._measured_dash_increase(unit) if self.botanical_context is not None else effective_speed(unit)
        if set(unit.conditions) & {'restrained', 'grappled'}:
            extra = 0.0
        unit.movement_remaining = round(unit.movement_remaining + extra, 4)
        if self.botanical_context is not None:
            self._record_measured_dash(unit, extra)

    def _dash(self, unit_id: str) -> GameState:
        self._require_player_turn()
        self._require_no_pending()
        unit = self.units.get(unit_id)
        if unit is None:
            raise ValueError(f"Unknown unit: {unit_id}")
        if unit.controller != "player":
            raise ValueError("That unit is AI-controlled")
        if self.selected_unit_id != unit_id:
            raise ValueError("Unit must be selected before Dashing")
        self._spend_dash(unit)
        return self._finish_player_after_action(unit)

    def _spend_dodge(self, unit: Unit) -> None:
        """Spend an Action to take the Dodge action (SRD 5.2 Rules Glossary â†’ Dodge [Action]).

        Until the start of the unit's next turn, attacks against it have Disadvantage
        if the attacker can see it, and it makes Dexterity saving throws with Advantage.
        Lost if Incapacitated or if Speed is 0.
        """
        if unit.controller == "scenery":
            raise ValueError("Scenery cannot Dodge")
        if unit.hp <= 0 or "downed" in unit.conditions:
            raise ValueError("Downed units cannot Dodge")
        if "incapacitated" in unit.conditions:
            raise ValueError("Incapacitated units cannot Dodge")
        if "restrained" in unit.conditions or unit.speed_feet <= 0:
            raise ValueError("Cannot Dodge when Speed is 0")
        if "dodge" in unit.conditions:
            raise ValueError("Already Dodging")
        self._consume_action(unit, magic=False)
        self._set_timed(unit, "dodge", 1)

    def _dodge(self, unit_id: str) -> GameState:
        self._require_player_turn()
        self._require_no_pending()
        unit = self.units.get(unit_id)
        if unit is None:
            raise ValueError(f"Unknown unit: {unit_id}")
        if unit.controller != "player":
            raise ValueError("That unit is AI-controlled")
        if self.selected_unit_id != unit_id:
            raise ValueError("Unit must be selected before Dodging")
        self._spend_dodge(unit)
        return self._finish_player_after_action(unit)

    def _spend_disengage(self, unit: Unit) -> None:
        """Rules Glossary â†’ Disengage. Movement does not provoke Opportunity Attacks."""
        if unit.controller == "scenery":
            raise ValueError("Scenery cannot Disengage")
        if unit.hp <= 0 or "downed" in unit.conditions:
            raise ValueError("Downed units cannot Disengage")
        if "incapacitated" in unit.conditions:
            raise ValueError("Incapacitated units cannot Disengage")
        self._consume_action(unit, magic=False)
        self._set_timed(unit, "disengage", 1)

    def _disengage(self, unit_id: str) -> GameState:
        self._require_player_turn()
        self._require_no_pending()
        unit = self.units.get(unit_id)
        if unit is None:
            raise ValueError(f"Unknown unit: {unit_id}")
        if unit.controller != "player":
            raise ValueError("That unit is AI-controlled")
        if self.selected_unit_id != unit_id:
            raise ValueError("Unit must be selected before Disengaging")
        self._spend_disengage(unit)
        return self._finish_player_after_action(unit)

    def _end_hide_if_any(self, unit: Unit, reason: str) -> None:
        if reason in {"attack roll", "Magic action", "downed"}:
            self._status_break_invisibility(unit, reason=reason)
        if not has_hide_condition(unit):
            return
        end_hide(unit)
        self._push_log(
            "check",
            actor=unit.name,
            text=f"{unit.name} is no longer hidden ({reason}).",
        )

    def _notice_hidden_units(self) -> None:
        roster = list(self.units.values())
        for observer in roster:
            for hidden in roster:
                if notice_hidden(observer, hidden, roster):
                    share_find(observer, hidden, roster)
                    dc = hidden.stealth_dc if hidden.stealth_dc is not None else HIDE_DC
                    self._push_log(
                        "check",
                        actor=observer.name,
                        text=(
                            f"{observer.name} notices {hidden.name} "
                            f"(Passive Perception vs DC {dc})."
                        ),
                    )

    def _push_check(
        self,
        unit: Unit,
        *,
        skill: str,
        d20: int,
        modifier: int,
        total: int,
        dc: int,
        success: bool,
        extra_bonus: int = 0,
    ) -> None:
        self._push_log(
            "check",
            actor=unit.name,
            text=format_check_line(
                unit,
                skill=skill,
                d20=d20,
                modifier=modifier,
                total=total,
                dc=dc,
                success=success,
                extra_bonus=extra_bonus,
            ),
        )

    def _require_selected_player(self, unit_id: str, verb: str) -> Unit:
        self._require_player_turn()
        self._require_no_pending()
        unit = self.units.get(unit_id)
        if unit is None:
            raise ValueError(f"Unknown unit: {unit_id}")
        if unit.controller != "player":
            raise ValueError("That unit is AI-controlled")
        if self.selected_unit_id != unit_id:
            self.selected_unit_id = unit_id
            self._recompute_reachable(unit)
        return unit

    def _resolve_hide_check(self, unit: Unit, *, primal_knowledge: bool = False) -> None:
        from srd.wave_b import enhance_ability_adv, pass_without_trace_bonus
        from srd.wave_d import has_heat_metal_disadv
        from srd.w7_equipment import unit_stealth_disadvantage, unit_untrained_armor
        roster = list(self.units.values())
        dice = Dice(self.rng)
        result = resolve_skill_check(
            dice, unit, "stealth", dc=HIDE_DC, roster=roster, primal_knowledge=primal_knowledge,
            advantage=enhance_ability_adv(unit, "dexterity"),
            disadvantage=has_heat_metal_disadv(unit) or unit_untrained_armor(unit) or unit_stealth_disadvantage(unit),
            extra_bonus=pass_without_trace_bonus(unit, roster),
        )
        self._push_check(
            unit,
            skill="stealth",
            d20=result.d20,
            modifier=result.modifier,
            total=result.total,
            dc=HIDE_DC,
            success=result.success,
            extra_bonus=result.extra_bonus,
        )
        if result.success:
            apply_hide_success(unit, result.total)
            self._notice_hidden_units()

    def _resolve_ai_nimble_hide(self, unit_id: str) -> None:
        """Resolve deferred Bonus Action Hide (Goblin Nimble Escape p. 287 / Cunning Action)."""
        unit = self.units.get(unit_id)
        if unit is None or unit.hp <= 0 or unit.dead or unit.surrendered:
            return
        if not unit.bonus_available:
            return
        ok, _reason = can_attempt_hide(
            unit, self.units.values(), botanical_context=self.botanical_context
        )
        if not ok:
            return
        from ai_tactical import goblin_stealth_extra_bonus, has_nimble_escape
        from srd.wave_b import enhance_ability_adv, pass_without_trace_bonus
        from srd.wave_d import has_heat_metal_disadv
        from srd.w7_equipment import unit_stealth_disadvantage, unit_untrained_armor

        label = "Nimble Escape" if has_nimble_escape(unit) else "Cunning Action"
        unit.bonus_available = False
        roster = list(self.units.values())
        dice = Dice(self.rng)
        # Monsters -> Goblins -> Goblin Warrior (p. 287, rules/SRD_CC_v5.2.pdf): printed
        # Stealth +6 (DEX +2, PB +2, Expertise +2). Reflect natively in the Stealth modifier
        # rather than extra_bonus so combat log never labels it as "Guidance".
        check_unit = unit
        if goblin_stealth_extra_bonus(unit) > 0:
            skills = list(unit.skills)
            if "stealth" not in skills:
                skills.append("stealth")
            expertise = list(unit.expertise_skills)
            if "stealth" not in expertise:
                expertise.append("stealth")
            check_unit = unit.model_copy(
                update={"skills": skills, "expertise_skills": expertise}
            )
        extra = pass_without_trace_bonus(unit, roster)
        result = resolve_skill_check(
            dice,
            check_unit,
            "stealth",
            dc=HIDE_DC,
            roster=roster,
            advantage=enhance_ability_adv(unit, "dexterity"),
            disadvantage=(
                has_heat_metal_disadv(unit)
                or unit_untrained_armor(unit)
                or unit_stealth_disadvantage(unit)
            ),
            extra_bonus=extra,
        )
        self._push_log("buff", actor=unit.name, text=f"{unit.name} uses {label} (Hide).")
        self._push_check(
            unit,
            skill="stealth",
            d20=result.d20,
            modifier=result.modifier,
            total=result.total,
            dc=HIDE_DC,
            success=result.success,
            extra_bonus=result.extra_bonus,
        )
        if result.success:
            apply_hide_success(unit, result.total)
            self._notice_hidden_units()

    def _hide(self, unit_id: str, *, primal_knowledge: bool = False) -> GameState:
        unit = self._require_selected_player(unit_id, "Hiding")
        from srd.barbarian import can_use_primal_knowledge
        if primal_knowledge and not can_use_primal_knowledge(unit, 'stealth'):
            raise ValueError('Primal Knowledge requires level-three Barbarian and active Rage.')
        ok, reason = can_attempt_hide(unit, self.units.values(), botanical_context=self.botanical_context)
        if not ok:
            raise ValueError(reason or "Cannot Hide")
        self._consume_action(unit, magic=False)
        self._resolve_hide_check(unit, primal_knowledge=primal_knowledge)
        self.show_deployment_zone = False
        return self._finish_player_after_action(unit)

    def _cunning_hide(self, unit_id: str) -> GameState:
        unit = self._require_selected_player(unit_id, "Hiding")
        if "cunning_action" not in granted_ability_ids_for(unit):
            raise ValueError("Cunning Action is not available")
        if not unit.bonus_available:
            raise ValueError(BONUS_SPENT_REASON)
        ok, reason = can_attempt_hide(unit, self.units.values(), botanical_context=self.botanical_context)
        if not ok:
            raise ValueError(reason or "Cannot Hide")
        unit.bonus_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(unit, "Bonus Action")
        self._resolve_hide_check(unit)
        self.show_deployment_zone = False
        return self._finish_player_after_action(unit)

    def _search(self, unit_id: str, *, primal_knowledge: bool = False) -> GameState:
        unit = self._require_selected_player(unit_id, "Searching")
        from srd.barbarian import can_use_primal_knowledge
        if primal_knowledge and not can_use_primal_knowledge(unit, 'perception'):
            raise ValueError('Primal Knowledge requires level-three Barbarian and active Rage.')
        self._consume_action(unit, magic=False)
        roster = list(self.units.values())
        hidden = [
            other
            for other in roster
            if has_hide_condition(other) and other.controller != unit.controller
        ]
        if not hidden:
            self._push_log(
                "check",
                actor=unit.name,
                text=f"{unit.name} searches and finds no one hidden.",
            )
            self.show_deployment_zone = False
            return self._finish_player_after_action(unit)
        dice = Dice(self.rng)
        found_any = False
        for target in hidden:
            dc = target.stealth_dc if target.stealth_dc is not None else HIDE_DC
            from srd.hide import sight_lightly_obscured
            from srd.wave_b import enhance_ability_adv
            from srd.wave_d import has_heat_metal_disadv
            result = resolve_skill_check(
                dice, unit, "perception", dc=dc, roster=roster, primal_knowledge=primal_knowledge,
                advantage=enhance_ability_adv(unit, "wisdom"),
                disadvantage=sight_lightly_obscured(unit,target) or has_heat_metal_disadv(unit)
            )
            self._push_check(
                unit,
                skill="perception",
                d20=result.d20,
                modifier=result.modifier,
                total=result.total,
                dc=dc,
                success=result.success,
                extra_bonus=result.extra_bonus,
            )
            if result.success:
                share_find(unit, target, roster)
                found_any = True
        if found_any:
            self._push_log(
                "check",
                actor=unit.name,
                text=f"{unit.name} finds a hidden creature.",
            )
        self.show_deployment_zone = False
        return self._finish_player_after_action(unit)

    def _apply_savage_attacker(self, attacker, defender, dice, result):
        """Feats â†’ Origin Feats â†’ Savage Attacker, rules/SRD_CC_v5.2.pdf."""
        return apply_savage_attacker(
            attacker,
            defender,
            dice,
            result,
            savage_used_this_turn=self._savage_used_this_turn,
            push_log=self._push_log,
        )

    def _attack(
        self, unit_id: str, target_id: str, attack_id: str | None = None
    ) -> GameState:
        obj_attack = getattr(self, "_intercept_authored_object_attack", None)
        if obj_attack is not None:
            obj_state = obj_attack(unit_id, target_id, attack_id)
            if obj_state is not None:
                return obj_state
        self._require_player_turn()
        self._require_no_pending()
        attacker = self.units.get(unit_id)
        if attacker is None:
            raise ValueError(f"Unknown unit: {unit_id}")
        if attacker.controller != "player":
            raise ValueError("That unit is AI-controlled")
        if self.selected_unit_id != unit_id:
            raise ValueError("Unit must be selected before attacking")
        if attacker.summon_kind in {"familiar", "unseen_servant"}:
            raise ValueError("A familiar or Unseen Servant cannot attack.")
        expected = attack_action_id(attacker.attack_name) if attacker.attack_name else ""
        torch = attack_id == 'torch_strike'
        if torch and (attacker.wild_shape_backup or attacker.carried_light.get('item') != 'torch' or
                      not (attacker.action_available or attacker.extra_action or self._remaining_attack_strikes(attacker))):
            raise ValueError('A lit held torch and an Attack action are required.')
        if not is_weapon_attack(attacker):
            raise ValueError("That attack is not available")
        reckless = attack_id == 'reckless_attack'
        if reckless and (attacker.class_kit != 'barbarian' or attacker.class_level < 2
                or attacker.feature_uses.get('attack_rolls_this_turn', 0)):
            raise ValueError('Reckless Attack is only available for your first attack roll.')
        if attack_id is not None and attack_id != expected and not reckless and not torch:
            raise ValueError("That attack is not available")
        defender = self.units.get(target_id)
        if defender is None:
            raise ValueError(f"Unknown unit: {target_id}")
        if defender.controller != "ai":
            raise ValueError("Can only attack enemies")
        resolved = self._try_resolve_combat(attacker.id, defender.id, reckless=reckless, torch=torch)
        if resolved is None:
            if self.pending_decision is not None:
                return self.to_state()
            raise ValueError("Cannot attack that target")
        self.show_deployment_zone = False
        self._reachable = {}
        self._enqueue(resolved)
        return self.to_state()

    def _settle_move(self) -> GameState:
        pending = self._pending
        if pending is None:
            return self.to_state()
        if not isinstance(pending, PendingMove):
            raise ValueError("No move to settle")
        unit = self.units.get(pending.unit_id)
        if unit is None:
            raise ValueError(f"Unknown unit: {pending.unit_id}")
        if getattr(pending, 'flight_route', None) is not None:
            return self._settle_flight_move(pending, unit)
        if not self._validate_queued_walk(pending, unit):
            return self._advance_queue()
        remaining = unit.movement_remaining
        cost = self._walk_path_cost(unit, pending.path) if pending.award is not None else 0
        self._apply_walk(unit, pending.path, pending.facings, len(pending.path) - 1,
                         forced=pending.movement_kind == 'forced', ordinary=not pending.free)
        self._enforce_unseen_servant_range()
        if pending.free:
            unit.movement_remaining = remaining
        if pending.award is not None:
            pending.award.spent += cost
        return self._advance_queue()

    def _settle_combat(self) -> GameState:
        pending = self._pending
        if pending is None:
            return self.to_state()
        if not isinstance(pending, PendingCombat) or not pending.resolved:
            raise ValueError("No combat to settle")
        from game_botanical_scene_elapsed import native_fear_turn_active
        from srd.geas import punish_defiance
        if not pending.heal:
            punish_defiance(self, pending.attacker_id, [pending.defender_id, *pending.target_ids])
        return settle_combat_aftermath(
            pending.defender_id,
            pending.attacker_id,
            pending.target_ids,
            native_fear_active=native_fear_turn_active(self),
            remove_dead_fn=self._remove_dead,
            callbacks=session_damage_callbacks(self).death,
        )

    def _cancel_move(self, stop: Vec2) -> GameState:
        unit, pending, stop_index = resolve_cancel_move_stop(self, stop)
        self._apply_walk(unit, pending.path, pending.facings, stop_index)
        self._pending = None
        self._playback_queue = []
        return self._finish_player_after_action(unit)

    def _end_turn(self) -> GameState:
        self._require_player_turn()
        self._require_no_pending()
        self._attack_actions.clear()
        if self.initiative_order:
            return self._finish_individual_turn()
        # Time Stop (L9 p. 169): consecutive extra turns for the caster before enemies act.
        ts_caster = next(
            (
                u for u in self.units.values()
                if u.controller == "player" and not u.dead and u.hp > 0
                and isinstance(u.spell_modifiers.get("time_stop"), dict)
                and int(u.spell_modifiers["time_stop"].get("turns_left", 0)) > 0
            ),
            None,
        )
        if ts_caster is not None:
            ts = ts_caster.spell_modifiers["time_stop"]
            rem = int(ts.get("turns_left", 0)) - 1
            if rem <= 0:
                ts_caster.spell_modifiers.pop("time_stop", None)
                ts_caster.conditions = [c for c in ts_caster.conditions if c != "time_stop"]
            else:
                ts["turns_left"] = rem
            self._c5_l4_l6_turn_end(ts_caster)
            self._spell_slot_turn.reset()
            ts_caster.action_available = True
            ts_caster.bonus_available = True
            ts_caster.reaction_available = True
            ts_caster.movement_remaining = ts_caster.movement_max
            ts_caster.leveled_spell_this_turn = False
            self._c5_l4_l6_turn_start(ts_caster)
            self.selected_unit_id = ts_caster.id
            self._disarm()
            self._recompute_reachable(ts_caster)
            self._push_log(
                "spell", actor=ts_caster.name, attack_name="Time Stop",
                text=f"Time Stop: {ts_caster.name} begins an extra turn ({rem} remaining after this turn).",
            )
            return self.to_state()
        from srd.barbarian import end_turn, start_turn
        for unit in self.units.values():
            if unit.class_kit == 'barbarian':
                end_turn(unit) if unit.controller == 'player' else start_turn(unit)
        self._status_tick("player", end=True)
        self._raven_end_any_turn()
        self._borders_end_any_turn()
        self.selected_unit_id = None
        self._disarm()
        self._reachable = {}
        self.show_deployment_zone = False

        self._push_log("end_turn", actor="", text=format_end_turn_line())
        self._tick_guiding_bolt_player_end()
        self.active_side = "enemy"
        self._spell_slot_turn.reset()
        self._tick_concentration("ai")
        self._tick_timed_conditions("ai")
        self._status_tick("ai")
        self._sneak_used_this_turn = set()
        self._savage_used_this_turn = set()
        self._resistance_used_this_turn = set()
        for unit in list(self.units.values()):
            unit.last_weapon_hit_id = ""
            unit.last_weapon_hit_critical = False
            if unit.controller == "ai" and "displacement_suppressed" in unit.conditions:
                unit.conditions = [c for c in unit.conditions if c != "displacement_suppressed"]
            if unit.controller == "ai" and not unit.dead:
                self._raven_start_turn(unit)
                self._borders_start_turn(unit)
            if unit.controller == "ai" and unit.hp > 0:
                from srd.c1_support import reset_aim
                reset_aim(unit)
                unit.command_turn = False
                unit.movement_remaining = unit.movement_max
                unit.action_available = True
                unit.bonus_available = True
                unit.reaction_available = True
                unit.extra_action = False
                unit.light_extra_ready = False
                unit.leveled_spell_this_turn = False
                from srd.w7_equipment import reset_turn_weapon_interaction
                reset_turn_weapon_interaction(unit)
                unit.conditions = [
                    item
                    for item in unit.conditions
                    if item not in {"quickened", "quickened_used"}
                ]

        return self._plan_enemy_turn(sorted(self._living('ai'), key=lambda unit: unit.id))

    def _attack_events(self, hunter, prey, count):
        """One Attack; stat-block Multiattack queues its further attacks. A list
        names each event's stat-block action (BM20 Wight combinations)."""
        plan = count if isinstance(count, list) else [''] * max(1, count)
        return [PendingCombat(attacker_id=hunter.id, defender_id=prey.id, multiattack=index > 0,
                              block_attack=action)
                for index, action in enumerate(plan)]

    def _multiattack_target(self, attacker_id, defender_id):
        """Further Multiattack attacks go to a living adjacent hero (engine policy)."""
        attacker, defender = self.units.get(attacker_id), self.units.get(defender_id)
        if attacker is None:
            return ''
        if defender is not None and defender.hp > 0 and not defender.dead:
            return defender_id
        occupied = self._occupied(except_unit_id=attacker.id)
        options = [u for u in self._living('player')
                   if can_weapon_target(self, attacker, u, occupied=occupied)]
        return min(options, key=lambda u: u.id).id if options else ''

    def _plan_enemy_turn(self, enemies) -> GameState:
        if self.arena_encounter_id == "encounter.adit" and not self.cultist_fled:
            for unit in enemies:
                if (
                    unit.kind == "cultist"
                    and not unit.bystander
                    and unit.hp > 0
                ):
                    unit.hp = 0
                    self.cultist_fled = True
                    self._push_log(
                        "end_turn",
                        actor=unit.name,
                        text="The cultist flees into the dark and raises the alarm.",
                    )

        heroes = self._living("player")
        events: list[PendingPlayback] = []
        planned: list[tuple[Unit, PathResult, Facing, float]] = []
        tactical_mode = self.ai_policy == "tactical"
        tactical_ctx = None
        if tactical_mode:
            from ai_tactical import TacticalPlanContext, plan_tactical_enemy_turn

            tactical_ctx = TacticalPlanContext(
                events=events,
                planned_rollbacks={},
                target_pressure={},
            )

        for hunter in enemies:
            if self._obey_command(hunter):
                continue
            if hunter.hp <= 0 or hunter.surrendered:
                continue
            if set(hunter.conditions) & {'paralyzed', 'unconscious', 'incapacitated'}:
                continue
            if self._obey_suggestion(hunter):
                continue
            from srd.wave_b import is_calm_indifferent
            if is_calm_indifferent(hunter):
                self._push_log(
                    "spell",
                    actor=hunter.name,
                    text=f"{hunter.name} is Indifferent (Calm Emotions) and holds back.",
                )
                continue
            from srd.wave_d import is_levitated, levitate_adjacent_to_anchor
            if is_levitated(hunter) and not levitate_adjacent_to_anchor(hunter, self.units.values()):
                if not is_ranged(hunter):
                    self._push_log(
                        "spell",
                        actor=hunter.name,
                        text=f"{hunter.name} hangs 20 ft aloft (Levitate) out of melee reach.",
                    )
                    continue
                hunter.movement_remaining = 0.0
            if "prone" in hunter.conditions and not set(hunter.conditions) & {"restrained", "unconscious", "paralyzed"} and hunter.movement_remaining >= hunter.movement_max // 2:
                hunter.conditions.remove("prone")
                hunter.movement_remaining -= hunter.movement_max // 2
            if hunter.dropped_weapon and not set(hunter.conditions) & {"unconscious", "incapacitated"} and (hunter.dropped_weapon_at is None or (hunter.dropped_weapon_at.x, hunter.dropped_weapon_at.y) == (hunter.position.x, hunter.position.y)):
                hunter.dropped_weapon = False
                hunter.dropped_weapon_at = None

            if tactical_mode and tactical_ctx is not None:
                source = (
                    self.units.get(hunter.frightened_of) if hunter.frightened_of else None
                )
                if source is not None:
                    best = plan_frightened_ai_route(self, hunter, source)
                    if best is not None and len(best.path) >= 2:
                        tactical_ctx.planned_rollbacks.setdefault(
                            hunter.id,
                            (hunter, best.path[0], hunter.facing, hunter.movement_remaining),
                        )
                        self._apply_walk(
                            hunter, best.path, best.facings, len(best.path) - 1, planning=True
                        )
                        events.extend(
                            self._walk_events_with_oa(
                                hunter, best.path, best.facings, cancellable=False
                            )
                        )
                    continue
                if "incapacitated" in hunter.conditions:
                    continue
                plan_tactical_enemy_turn(self, hunter, heroes, tactical_ctx)
                continue

            prey = nearest_unit(hunter, [u for u in heroes if not charmed_by(hunter, u)])
            if prey is None:
                continue
            if getattr(self, '_monster_web_context', None) is not None:
                native_web = self.plan_monster_web_action(hunter, heroes)
                if native_web is not None:
                    events.append(native_web)
                    continue
            attacks = 1
            if hunter.stat_block:
                attacks = self._block_turn_plan(hunter, heroes, prey)
                if not attacks:
                    continue  # The Action went to a stat-block spell.
            blocked, no_stand, difficult = self._move_layers(hunter)
            if self.ai_policy == "stay_in_water":
                dry = {
                    (x, y)
                    for x in range(self.grid.width)
                    for y in range(self.grid.height)
                    if (x, y) not in self.water_tiles
                }
                blocked = set(blocked) | dry
            melee_block = self._occupied(except_unit_id=hunter.id)
            ranged = is_ranged(hunter)

            undertow = self._try_queue_undertow(hunter, heroes)
            if undertow is not None:
                events.append(undertow)
                continue

            in_attack = can_weapon_target(
                self, hunter, prey, occupied=melee_block
            )

            if set(hunter.conditions) & {"paralyzed", "unconscious"} or ("incapacitated" in hunter.conditions and not hunter.frightened_of):
                continue
            source = (
                self.units.get(hunter.frightened_of) if hunter.frightened_of else None
            )
            if source is not None:
                best = plan_frightened_ai_route(self, hunter, source)
                if best is not None and len(best.path) >= 2:
                    planned.append((hunter, best, hunter.facing, hunter.movement_remaining))
                    self._apply_walk(
                        hunter, best.path, best.facings, len(best.path) - 1, planning=True
                    )
                    events.extend(
                        self._walk_events_with_oa(
                            hunter, best.path, best.facings, cancellable=False
                        )
                    )
                continue
            if "incapacitated" in hunter.conditions:
                continue

            if in_attack:
                events.extend(self._attack_events(hunter, prey, attacks))
                continue

            if self.ai_policy == "hold_and_shoot":
                continue
            if "restrained" in hunter.conditions:
                continue

            walked = plan_ai_chase_route(
                self,
                hunter,
                prey,
                blocked=blocked,
                no_stand=no_stand,
                difficult=difficult,
                ranged=ranged,
            )
            if walked is None:
                continue

            start_facing = hunter.facing
            start_mp = hunter.movement_remaining
            planned.append((hunter, walked, start_facing, start_mp))
            self._apply_walk(
                hunter, walked.path, walked.facings, len(walked.path) - 1, planning=True
            )
            events.extend(
                self._walk_events_with_oa(
                    hunter, walked.path, walked.facings, cancellable=False
                )
            )
            after_blocked = self._occupied(except_unit_id=hunter.id)
            if can_weapon_target(
                self, hunter, prey, occupied=after_blocked
            ) and self._can_afford_attack(hunter):
                events.extend(self._attack_events(hunter, prey, attacks))

        for hunter, walked, start_facing, start_mp in planned:
            start = walked.path[0]
            hunter.position = Vec3(
                x=start[0], y=start[1], z=hunter.position.z
            )
            hunter.facing = start_facing
            hunter.movement_remaining = start_mp

        if tactical_ctx is not None:
            for hunter, start, start_facing, start_mp in tactical_ctx.planned_rollbacks.values():
                hunter.position = Vec3(
                    x=start[0], y=start[1], z=hunter.position.z
                )
                hunter.facing = start_facing
                hunter.movement_remaining = start_mp

        for event in events:
            if isinstance(event, PendingMove):
                event.id = self._next_playback_id()
            self._enqueue(event)

        if self._pending is None and self.pending_decision is None and self._pending_ai_bonus_hide:
            pending_hides = sorted(self._pending_ai_bonus_hide)
            self._pending_ai_bonus_hide.clear()
            for uid in pending_hides:
                self._resolve_ai_nimble_hide(uid)

        if self._pending is None and self.pending_decision is None and not self.initiative_order:
            return self._begin_player_turn()
        return self.to_state()


    def mark_arena_started(self, *, land_before_aftermath: bool = False) -> None:
        self._arena_ai_start_count = len(self._living("ai"))
        self.combat_over = False
        self.combat_surrendered = False
        self.combat_wiped = False
        self._land_before_aftermath = land_before_aftermath
        self._aftermath_landing_announced = False

    def _check_surrender(self) -> None:
        check_surrender(self, on_vasan_yield=self._vasan_holmgang_yield)

    def _check_combat_over(self) -> None:
        check_combat_over(self, push_log=self._push_log)

    def _try_queue_undertow(
        self, hunter: Unit, heroes: list[Unit]
    ) -> PendingCombat | None:
        if self.undertow_remaining <= 0:
            return None
        if self.undertow_unit_id not in {None, hunter.id}:
            return None
        if hunter.id != (self.undertow_unit_id or hunter.id):
            return None
        in_water = [
            hero
            for hero in heroes
            if (hero.position.x, hero.position.y) in self.water_tiles
        ]
        if not in_water:
            return None
        prey = nearest_unit(hunter, in_water)
        if prey is None:
            return None
        dest = self._pull_adjacent_tile(hunter, prey)
        if dest is None:
            return None
        defender_origin = Vec2(x=prey.position.x, y=prey.position.y)
        prey.position = Vec3(x=dest[0], y=dest[1], z=prey.position.z)
        if "restrained" not in prey.conditions:
            prey.conditions.append("restrained")
        if "drowning" not in prey.conditions:
            prey.conditions.append("drowning")
        prey.movement_remaining = 0
        hunter.action_available = False
        self.undertow_remaining -= 1
        origin = (hunter.position.x, hunter.position.y)
        target = (prey.position.x, prey.position.y)
        hunter.facing = facing_toward(origin, target)
        prey.facing = facing_toward(target, origin)
        self._push_log(
            "attack",
            actor=hunter.name,
            target=prey.name,
            text=format_ability_line(hunter, prey, "Undertow"),
            attack_name="Undertow",
            hit=True,
            damage=0,
        )
        return PendingCombat(
            id=self._next_playback_id(),
            attacker_id=hunter.id,
            defender_id=prey.id,
            attacker_facing=hunter.facing,
            defender_facing=prey.facing,
            outcome="hit",
            damage=0,
            resolved=True,
            delivery="melee",
            attack_name="Undertow",
            defender_origin=defender_origin,
        )

    def _pull_adjacent_tile(
        self, hunter: Unit, prey: Unit
    ) -> tuple[int, int] | None:
        occupied = self._occupied(except_unit_id=prey.id)
        hx, hy = hunter.position.x, hunter.position.y
        px, py = prey.position.x, prey.position.y
        candidates: list[tuple[int, int, int]] = []
        for dx, dy, _cost, _facing in NEIGHBOR_STEPS:
            tile = (hx + dx, hy + dy)
            if not self.grid.in_bounds(*tile):
                continue
            if tile in occupied:
                continue
            if self.water_tiles and tile not in self.water_tiles:
                continue
            dist = abs(tile[0] - px) + abs(tile[1] - py)
            candidates.append((dist, tile[0], tile[1]))
        if not candidates:
            return None
        candidates.sort()
        return (candidates[0][1], candidates[0][2])

    def _escape(self, unit_id: str) -> GameState:
        self._require_player_turn()
        self._require_no_pending()
        unit = self.units.get(unit_id)
        if unit is None:
            raise ValueError(f"Unknown unit: {unit_id}")
        if unit.controller != "player":
            raise ValueError("That unit is AI-controlled")
        if "restrained" not in unit.conditions:
            raise ValueError("That unit is not restrained")
        if not unit.action_available:
            raise ValueError("No Action remaining")
        holder = None
        if self.undertow_unit_id:
            holder = self.units.get(self.undertow_unit_id)
        if holder is None:
            holder = next(
                (
                    other
                    for other in self.units.values()
                    if other.controller == "ai" and other.hp > 0
                ),
                None,
            )
        if holder is None:
            unit.conditions = [
                item for item in unit.conditions if item not in {"restrained", "drowning"}
            ]
            return self._finish_player_after_action(unit)
        from srd.w7_equipment import unit_untrained_armor
        result = resolve_contested_check(
            Dice(self.rng), unit.strength, holder.strength,
            actor_disadvantage=unit_untrained_armor(unit),
        )
        unit.action_available = False
        if hasattr(self, "_end_merge_with_shadows"):
            self._end_merge_with_shadows(unit, "Action")
        if result.success:
            unit.conditions = [
                item for item in unit.conditions if item not in {"restrained", "drowning"}
            ]
        if self.selected_unit_id == unit.id:
            self._recompute_reachable(unit)
        return self.to_state()

    def _disarm(self) -> None:
        self._fireball_aim = None
        self.armed_action_id = None
        self.selected_target_ids = []
        self.status_aim = None
        self.cast_slot_level = None
        if self.pending_decision is None or self._decision_data.get("kind") != "hex_ability":
            for u in self.units.values():
                if "active_scroll" in u.spell_modifiers and hasattr(self, "_clear_active_scroll"):
                    self._clear_active_scroll(u)

    def _combat_actions(self, selected: Unit | None) -> list[CombatActionView]:
        quiet_actions = getattr(self, "_quiet_combat_actions", None)
        if quiet_actions is not None:
            overridden = quiet_actions(selected)
            if overridden is not None:
                return overridden
        if selected is None or selected.controller != "player":
            return []
        actions: list[CombatActionView] = []
        if 'drowning' in selected.conditions and 'restrained' in selected.conditions:
            actions.append(CombatActionView(id='escape', group='escape', label='Escape hold',
                enabled=selected.action_available,
                reason=None if selected.action_available else ACTION_SPENT_REASON,
                description="Use your Action to try to break the hold and stop drowning."))
        if is_weapon_attack(selected):
            attack_enabled = self._can_afford_attack(selected)
            if not selected.wild_shape_backup and selected.carried_light.get('item') == 'torch' and selected.attack_name != 'Torch':
                ready = bool(selected.action_available or selected.extra_action or self._remaining_attack_strikes(selected)) and attack_enabled
                actions.append(CombatActionView(id='torch_strike', group='attack', label='Torch (held)',
                    enabled=ready, reason=None if ready else ACTION_SPENT_REASON,
                    description='Attack action. Strength attack at 5 feet; 1 Fire damage on a hit. No Light-property extra attack.'))
            actions.append(
                CombatActionView(
                    id=attack_action_id(selected.attack_name),
                    group="attack",
                    label=(str(selected.offhand_profile['attack_name']) + ' (off hand)'
                           if selected.offhand_profile and self._uses_light_attack(selected)
                           else selected.attack_name),
                    enabled=attack_enabled,
                    reason=None if attack_enabled else (
                        'Retrieve your dropped weapon before attacking.'
                        if selected.dropped_weapon else ACTION_SPENT_REASON
                    ),
                    description=weapon_description(selected),
                    detail=(f'Attack action: {self._remaining_attack_strikes(selected)} attack remaining.'
                            if self._remaining_attack_strikes(selected) else None),
                )
            )
        if (is_weapon_attack(selected) and selected.class_kit == 'barbarian'
                and selected.class_level >= 2):
            ready = self._can_afford_attack(selected) and not selected.feature_uses.get('attack_rolls_this_turn', 0)
            actions.append(CombatActionView(id='reckless_attack', group='attack',
                label=f'Reckless {selected.attack_name}', enabled=ready,
                reason=None if ready else 'Choose Reckless Attack on your first attack roll.',
                description='Strength attacks have Advantage until your next turn starts. Attacks against you also have Advantage.'))
        dash_enabled = selected.action_available
        actions.append(
            CombatActionView(
                id="dash",
                group="dash",
                label="Dash",
                enabled=dash_enabled,
                reason=None if dash_enabled else ACTION_SPENT_REASON,
                description=DASH_DESCRIPTION,
            )
        )
        dodge_has_action = selected.action_available or selected.extra_action
        dodge_has_speed = not ("restrained" in selected.conditions or selected.speed_feet <= 0)
        dodge_not_incap = "incapacitated" not in selected.conditions
        dodge_not_active = "dodge" not in selected.conditions
        dodge_enabled = dodge_has_action and dodge_has_speed and dodge_not_incap and dodge_not_active
        dodge_reason = None
        if not dodge_has_action:
            dodge_reason = ACTION_SPENT_REASON
        elif not dodge_has_speed:
            dodge_reason = "Cannot Dodge when Speed is 0"
        elif not dodge_not_incap:
            dodge_reason = "Cannot Dodge while Incapacitated"
        elif not dodge_not_active:
            dodge_reason = "Already Dodging"
        actions.append(
            CombatActionView(
                id="dodge",
                group="dodge",
                label="Dodge",
                enabled=dodge_enabled,
                reason=dodge_reason,
                    description=DODGE_DESCRIPTION,
            )
        )
        disengage_enabled = (
            (selected.action_available or selected.extra_action)
            and "incapacitated" not in selected.conditions
            and "disengage" not in selected.conditions
        )
        disengage_reason = None
        if not (selected.action_available or selected.extra_action):
            disengage_reason = ACTION_SPENT_REASON
        elif "incapacitated" in selected.conditions:
            disengage_reason = "You are Incapacitated."
        elif "disengage" in selected.conditions:
            disengage_reason = "Already Disengaging"
        actions.append(
            CombatActionView(
                id="disengage",
                group="disengage",
                label="Disengage",
                enabled=disengage_enabled,
                reason=disengage_reason,
                description=DISENGAGE_DESCRIPTION,
            )
        )
        hide_has_action = selected.action_available or selected.extra_action
        hide_ok, hide_why = can_attempt_hide(selected, self.units.values(), botanical_context=self.botanical_context)
        hide_enabled = hide_has_action and hide_ok
        hide_reason = None
        if not hide_has_action:
            hide_reason = ACTION_SPENT_REASON
        elif not hide_ok:
            hide_reason = hide_why
        actions.append(
            CombatActionView(
                id="hide",
                group="hide",
                label="Hide",
                enabled=hide_enabled,
                reason=hide_reason,
                description=HIDE_DESCRIPTION,
            )
        )
        if "cunning_action" in granted_ability_ids_for(selected):
            cunning_hide_ok = selected.bonus_available and hide_ok
            cunning_reason = None
            if not selected.bonus_available:
                cunning_reason = BONUS_SPENT_REASON
            elif not hide_ok:
                cunning_reason = hide_why
            actions.append(
                CombatActionView(
                    id="cunning_hide",
                    group="hide",
                    label="Cunning Hide",
                    enabled=cunning_hide_ok,
                    reason=cunning_reason,
                    description=CUNNING_HIDE_DESCRIPTION,
                )
            )
        search_has_action = selected.action_available or selected.extra_action
        actions.append(
            CombatActionView(
                id="search",
                group="search",
                label="Search",
                enabled=search_has_action,
                reason=None if search_has_action else ACTION_SPENT_REASON,
                description=SEARCH_DESCRIPTION,
            )
        )
        from srd.barbarian import can_use_primal_knowledge
        if can_use_primal_knowledge(selected, 'stealth'):
            actions.extend([
                CombatActionView(id='hide_strength', group='hide', label='Hide (Strength)',
                    enabled=hide_enabled, reason=hide_reason,
                    description='Primal Knowledge: use Strength for this Stealth check, with Rage Advantage.'),
                CombatActionView(id='search_strength', group='search', label='Search (Strength)',
                    enabled=search_has_action, reason=None if search_has_action else ACTION_SPENT_REASON,
                    description='Primal Knowledge: use Strength for this Perception check, with Rage Advantage.'),
            ])
        for ability_id in self._available_ability_ids(selected):
            if ability_id in {"cunning_action_hide", "scholar", "expertise", "jack_of_all_trades", "deft_explorer", "arcane_recovery"}:
                continue
            from srd.metamagic import effective
            ability = self._effective_ability(selected, get_ability(ability_id))
            enabled, reason, detail = self._ability_enablement(
                selected, ability, self.units.values()
            )
            if ability_id in CONTEXT_ACTIONS and not enabled:
                continue
            actions.append(
                CombatActionView(
                    id=ability.id,
                    group="spell",
                    label=ability.label,
                    enabled=enabled,
                    reason=reason,
                    detail=detail,
                    icon=ability.icon,
                    description=ability_hud_description(selected, ability),
                    target_filter=ability.target_filter,
                    # Follow-up actions such as Flame Blade Attack have no spell-list entry.
                    category="spell" if ability.id in SPELLS else "ability",
                    spell_level=SPELLS[ability.id]['level'] if ability.id in SPELLS else None,
                    cost="Choose cost" if ability.id == "authored_interaction" else {"action": "Action", "bonus": "Bonus Action", "free": "Free", "reaction": "Reaction"}[ability.cost],
                )
            )
        from srd.spells_l4_l6.wind_walk import action_block
        if reason := action_block(selected, "attack"):
            actions = [a if a.group in {"spell", "dash"} or not a.enabled
                       else a.model_copy(update={"enabled": False, "reason": reason}) for a in actions]
        from srd.spells_l4_l6.magic_jar import FOLLOWUP_IDS as JAR_IDS, action_block as jar_block
        if reason := jar_block(selected, "attack"):
            actions = [a if a.id in JAR_IDS or not a.enabled
                       else a.model_copy(update={"enabled": False, "reason": reason}) for a in actions]
        if set(selected.conditions) & {"incapacitated", "paralyzed", "unconscious"} or selected.hp <= 0:
            return [a.model_copy(update={"enabled": False, "reason": "Incapacitated creatures cannot act."}) for a in actions]
        return actions

    def _targeting_lists(
        self, selected: Unit | None
    ) -> tuple[list[Vec2], list[AttackableUnit], list[Vec2]]:
        from game_action_dispatch import dispatch_targeting_lists
        from srd.spells_l4_l6.wind_walk import in_cloud
        from srd.spells_l4_l6.magic_jar import in_vessel
        if selected is not None and in_cloud(selected):
            return [], [], []
        if selected is not None and in_vessel(selected) and not self.armed_action_id:
            return [], [], []

        return dispatch_targeting_lists(
            self, selected, lambda: project_targeting_lists(self, selected)
        )

    def _arm(self, unit_id: str, action_id: str | None) -> GameState:
        self._require_player_turn()
        self._require_no_pending()
        unit = self.units.get(unit_id)
        if unit is None:
            raise ValueError(f"Unknown unit: {unit_id}")
        if unit.controller != "player":
            raise ValueError("That unit is AI-controlled")
        if self.selected_unit_id != unit_id:
            raise ValueError("Unit must be selected before targeting")
        if action_id is None:
            self._disarm()
            return self.to_state()
        if action_id == 'torch_strike':
            if unit.wild_shape_backup or unit.carried_light.get('item') != 'torch' or not (unit.action_available or unit.extra_action or self._remaining_attack_strikes(unit)) or not self._can_afford_attack(unit):
                raise ValueError('A lit held torch and an Attack action are required.')
            self.armed_action_id = action_id
            self.selected_target_ids = []
            return self.to_state()
        if is_weapon_attack(unit) and action_id in {attack_action_id(unit.attack_name), 'reckless_attack'}:
            if action_id == 'reckless_attack' and (unit.class_kit != 'barbarian' or unit.class_level < 2
                    or unit.feature_uses.get('attack_rolls_this_turn', 0)):
                raise ValueError('Reckless Attack is only available for your first attack roll.')
            if not self._can_afford_attack(unit):
                raise ValueError(ACTION_SPENT_REASON)
            self.armed_action_id = action_id
            self.selected_target_ids = []
            return self.to_state()
        if action_id not in self._available_ability_ids(unit):
            raise ValueError("That ability is not available")
        ability = get_ability(action_id)
        enabled, reason, _detail = self._ability_enablement(
            unit, ability, self.units.values()
        )
        if not enabled:
            raise ValueError(reason or "That ability is not available")
        self.status_aim = None
        self.armed_action_id = action_id
        from srd.c5_slots import available_ranks
        ranks = available_ranks(unit, ability.slot_level, ability_id=ability.id) if ability.slot_level and not self._class_free_spell_use(unit, ability) else []
        self.cast_slot_level = ranks[0] if ranks else ability.slot_level
        self.selected_target_ids = []
        return self.to_state()

    def _refresh_consumables(self) -> None:
        if self.consumable_stock is None:
            return
        mapping = (
            ("potion_healing", "item.potion_healing"),
            ("alchemists_fire", "item.alchemists_fire"),
            ("oil_flask", "item.oil_flask"),
        )
        for unit in self.units.values():
            if unit.controller != "player":
                continue
            for ability_id, item_id in mapping:
                count = self.consumable_stock.count(unit.id, item_id)
                if count or ability_id in unit.feature_uses:
                    unit.feature_uses[ability_id] = count
                if count and ability_id not in unit.granted_abilities:
                    unit.granted_abilities = [*unit.granted_abilities, ability_id]

    def _cast(self, action: CastAction) -> GameState:
        from game_c5_scrolls import _ScrollFizzled
        caster = self.units.get(action.unit_id)
        try:
            out = self._cast_inner(action)
            if caster is not None and hasattr(self, "_maybe_offer_blink_steps") and self._maybe_offer_blink_steps(caster):
                return self.to_state()
            return out
        except _ScrollFizzled:
            return self.to_state()
        finally:
            if caster is not None:
                meta = caster.spell_modifiers.get("active_scroll")
                if isinstance(meta, dict) and meta.get("consumed") and hasattr(self, "_clear_active_scroll"):
                    self._clear_active_scroll(caster)

    def _cast_inner(self, action: CastAction) -> GameState:
        prepared = prepare_cast_ability(self, action)
        if prepared.armed_only_state is not None:
            return prepared.armed_only_state
        caster = prepared.caster
        ability = prepared.ability
        if ability.id == 'fly':
            return self._cast_fly(caster, ability, action)
        if ability.id == 'revivify':
            return self._cast_revivify(caster, ability, action)
        if ability.id == 'cast_scroll':
            return self._resolve_cast_scroll(caster)
        if ability.id == 'breath_weapon':
            return self._resolve_breath_weapon(caster, ability, action.target, confirm=action.confirm)
        if ability.id == 'eldritch_blast' and (action.target_ids or action.target_id):
            return self._resolve_eldritch_blast(caster, ability, target_id=action.target_id, target_ids=action.target_ids)
        if ability.id == 'command':
            ability = replace(ability, max_targets=ability.slot_level)
        if ability.id.startswith("metamagic_"):
            return self._ready_metamagic(caster, ability)
        if ability.id.startswith(("font_convert_slot", "font_create_slot")) or ability.id in {"divine_sense", "end_sacred_weapon"}:
            return self._c1_feature(caster, ability)
        if ability.id == "guidance":
            return self._cast_guidance(caster, ability, action)
        if ability.id == "magic_missile" and action.target_ids:
            return self._cast_magic_missile(caster, ability, action)
        if ability.id == "scorching_ray" and action.target_ids:
            return self._cast_scorching_ray(caster, ability, action)
        if ability.multi_confirm:
            return self._cast_bless(caster, ability, action)
        validate_ability_enabled(self, caster, ability)
        if ability.id == "fireball":
            return self._cast_fireball_area(caster, ability, action)
        if ability.id in AREA_SPELLS:
            return self._cast_status_area(caster, ability, action)
        if ability.id in {"charm_person", 'animal_friendship'} and ability.slot_level >= 2:
            return self._cast_charm_multiple(caster, ability, action)
        if ability.target_filter == "empty_tile" or ability.id == "misty_step":
            if action.target is None:
                self.armed_action_id = ability.id
                self.selected_target_ids = []
                return self.to_state()
            if ability.id == "jump_leap":
                return self._resolve_jump_leap(caster, ability, action.target)
            if ability.id == "clouds_jaunt":
                return self._resolve_clouds_jaunt(caster, ability, action.target)
            if ability.id == "blink_steps":
                return self._resolve_blink_steps(caster, ability, action.target)
            if ability.id in {"wild_companion", "familiar_reappear", "unseen_servant", "command_unseen_servant"}:
                return self._resolve_wave_d2_empty_tile(caster, ability, action.target)
            return self._resolve_misty_step(caster, ability, action.target)
        if ability.id == "authored_interaction":
            return self._offer_interactions(caster)
        if ability.id == "preserve_life":
            return self._preserve_life(caster)
        if ability.target_filter == "none":
            return self._resolve_ability(caster, ability, [])
        if ability.target_filter == "self":
            return self._resolve_ability(caster, ability, [caster])
        if not action.target_id:
            self.armed_action_id = ability.id
            self.selected_target_ids = []
            return self.to_state()
        plan = validate_single_target_preconditions(self, caster, ability, action.target_id)
        target = plan.target
        if ability.id in STATUS_SPELLS:
            out = self._resolve_status_spell(caster, ability, [target], action)
        else:
            out = self._resolve_ability(caster, ability, [target])
        if spend_familiar_touch_reaction(
            plan.familiar_relay,
            caster,
            ability,
            target,
            units=self.units,
            pending_decision=self.pending_decision,
            push_log=self._push_log,
        ):
            return self.to_state()
        return out

    def _cast_guidance(
        self, caster: Unit, ability, action: CastAction
    ) -> GameState:
        enabled, reason, _detail = self._ability_enablement(
            caster, ability, self.units.values()
        )
        if not enabled:
            raise ValueError(reason or "That ability is not available")
        skill = action.skill
        if skill:
            if skill not in SKILL_ABILITY:
                raise ValueError(GUIDANCE_NEED_SKILL_REASON)
            target_id = action.target_id or (
                self.selected_target_ids[0] if self.selected_target_ids else None
            )
            if not target_id:
                raise ValueError("Choose a creature, then a skill.")
            target = self.units.get(target_id)
            if target is None:
                raise ValueError("Unknown unit")
            legal = legal_ability_target_map(self, caster, ability)
            if target.id not in legal:
                raise ValueError("Cannot target that creature")
            state = self._resolve_ability(caster, ability, [legal[target.id]])
            caster.guidance_skill = skill
            return state
        if action.target_id:
            legal_ids = legal_ability_target_map(self, caster, ability)
            if action.target_id not in legal_ids:
                raise ValueError("Cannot target that creature")
            self.armed_action_id = ability.id
            self.selected_target_ids = [action.target_id]
            return self.to_state()
        self.armed_action_id = ability.id
        self.selected_target_ids = []
        return self.to_state()

    def _cast_bless(
        self, caster: Unit, ability, action: CastAction
    ) -> GameState:
        enabled, reason, _detail = self._ability_enablement(
            caster, ability, self.units.values()
        )
        if action.confirm or ability.id == 'blindness_deafness' and action.condition is not None:
            if not enabled:
                raise ValueError(reason or "That ability is not available")
            ids = list(action.target_ids or self.selected_target_ids)
            if not ids:
                raise ValueError("Choose at least one creature, then confirm.")
            if len(ids) != len(set(ids)):
                raise ValueError("Choose each creature only once.")
            if len(ids) > ability.max_targets:
                raise ValueError(f"{ability.label} can target at most {ability.max_targets} creatures")
            legal = legal_ability_target_map(self, caster, ability)
            targets = []
            for unit_id in ids:
                if unit_id not in legal:
                    raise ValueError("Cannot target that creature")
                targets.append(legal[unit_id])
            if ability.id == 'blindness_deafness':
                if action.condition is None:
                    self.armed_action_id = ability.id
                    self.selected_target_ids = ids
                    return self.to_state()
                return self._resolve_status_spell(caster, ability, targets, action)
            return self._resolve_ability(caster, ability, targets)
        if action.target_id:
            if not enabled:
                raise ValueError(reason or "That ability is not available")
            if self.armed_action_id != ability.id:
                self.armed_action_id = ability.id
                self.selected_target_ids = []
            legal_ids = legal_ability_target_map(self, caster, ability)
            if action.target_id not in legal_ids:
                raise ValueError("Cannot target that creature")
            if action.target_id in self.selected_target_ids:
                self.selected_target_ids = [
                    item
                    for item in self.selected_target_ids
                    if item != action.target_id
                ]
            else:
                if len(self.selected_target_ids) >= ability.max_targets:
                    raise ValueError(f"{ability.label} can target at most {ability.max_targets} creatures")
                self.selected_target_ids.append(action.target_id)
            return self.to_state()
        if not enabled:
            raise ValueError(reason or "That ability is not available")
        self.armed_action_id = ability.id
        self.selected_target_ids = []
        return self.to_state()

    def _spend_cast(self, caster: Unit, ability) -> None:
        from srd.c5_tier4 import update_tier4_meta
        update_tier4_meta(caster, overchannel_cast_spell=None)
        spend_ability_cast(self, caster, ability)

    def _end_concentration(self, caster_id: str, *, full_duration_elapsed: bool = False) -> None:
        from game_botanical_scene_elapsed import source_unit, source_units, refresh_source_projections
        caster = source_unit(self, caster_id)
        if caster is None or not caster.concentrating_ability:
            return
        ability_id = caster.concentrating_ability
        self._c5_l3_rem_end_concentration(caster_id, ability_id)
        self._c5_l4_l6_on_end_concentration(caster_id, ability_id, full_duration_elapsed=full_duration_elapsed)
        caster.area_effects = [
            area for area in caster.area_effects
            if area.meta.get("non_concentration")
        ]
        refresh_source_projections(self)
        cond = BUFF_CONDITION.get(caster.concentrating_ability)
        for affected in source_units(self):
            if ability_id == "enlarge_reduce" and any(
                e.get("spell") == "enlarge_reduce" and e.get("source") == caster_id
                for e in affected.status_sources
            ):
                self._restore_enlarge_reduce(affected)
            if ability_id == "levitate" and any(
                e.get("spell") == "levitate" and e.get("source") == caster_id
                for e in affected.status_sources
            ):
                self._restore_levitate(affected)
            remove_status(affected, spell=ability_id, source=caster_id)
        for target_id in list(caster.concentration_target_ids):
            other = source_unit(self, target_id)
            if other is None:
                continue
            if cond:
                other.conditions = [item for item in other.conditions if item != cond]
            if ability_id == "heroism":
                # Spell Descriptions â†’ Heroism, rules/SRD_CC_v5.2.pdf.
                other.temp_hp = 0
            if ability_id == "hold_person":
                other.conditions = [
                    item
                    for item in other.conditions
                    if item not in {"paralyzed", "incapacitated"}
                ]
            if ability_id == "haste":
                other.conditions = [item for item in other.conditions if item != "hasted"]
                self._apply_haste_lethargy(other)
            if ability_id == "spirit_guardians":
                other.conditions = [item for item in other.conditions if item != "spirit_guardians"]
                self._sync_spirit_guardians_slow()
            if ability_id == "hypnotic_pattern":
                other.conditions = [item for item in other.conditions if item not in {"hypnotic_pattern", "charmed", "incapacitated"}]
            if ability_id == "slow":
                other.conditions = [item for item in other.conditions if item != "slowed"]
            if ability_id == "beacon_of_hope":
                other.conditions = [item for item in other.conditions if item != "beacon_of_hope"]
            if ability_id == "protection_from_energy":
                other.conditions = [item for item in other.conditions if item != "protection_from_energy"]
                other.spell_modifiers.pop("protection_from_energy", None)
            if ability_id == "bestow_curse":
                other.conditions = [item for item in other.conditions if item != "bestow_curse"]
                other.spell_modifiers.pop("bestow_curse", None)
        if ability_id == "spiritual_weapon":
            caster.spiritual_weapon_x = None
            caster.spiritual_weapon_y = None
            caster.conditions = [
                item for item in caster.conditions if item != "spiritual_weapon"
            ]
        caster.extended_concentration = False
        caster.concentrating_ability = ""
        caster.concentration_rounds_left = 0
        caster.concentration_target_ids = []
        caster.guidance_skill = ""
        if ability_id == 'fly':
            self._settle_lost_flight()
        if ability_id == 'spider_climb' and self.selected_unit_id in self.units:
            self._recompute_reachable(self.units[self.selected_unit_id])

    def _begin_concentration(
        self, caster: Unit, ability, targets: list[Unit]
    ) -> None:
        if not ability.concentration:
            return
        if caster.concentrating_ability:
            self._end_concentration(caster.id)
        caster.extended_concentration = ability.metamagic == 'extended'
        caster.concentrating_ability = ability.id
        caster.concentration_rounds_left = ability.duration_rounds
        caster.concentration_target_ids = [target.id for target in targets]
        cond = BUFF_CONDITION.get(ability.id)
        if not cond:
            return
        for target in targets:
            if cond not in target.conditions:
                target.conditions.append(cond)

    def _tick_concentration(self, controller: str, *, unit_id: str | None = None) -> None:
        from game_botanical_scene_elapsed import native_phase_consumed, source_unit, source_units
        if native_phase_consumed(self, 'concentration', unit_id):
            return
        self._tick_non_concentration_areas(controller, unit_id=unit_id)
        for unit in list(self.units.values()):
            if unit_id is not None and unit.id != unit_id:
                continue
            if unit.controller != controller or not unit.concentrating_ability:
                continue
            from srd.feature_rules import incapacitated
            if unit.hp <= 0 or unit.dead or incapacitated(unit):
                self._end_concentration(unit.id)
                continue
            unit.concentration_rounds_left -= 1
            if unit.concentrating_ability == "move_earth":
                from game_spells_l4_l6.move_earth import tick_move_earth
                tick_move_earth(self, unit)
            if unit.concentration_rounds_left <= 0:
                self._end_concentration(unit.id)

    def _tick_timed_conditions(self, controller: str, *, unit_id: str | None = None) -> None:
        from game_botanical_scene_elapsed import native_phase_consumed, source_unit, source_units
        if native_phase_consumed(self, 'timed_conditions', unit_id):
            return
        for unit in list(self.units.values()):
            if unit_id is not None and unit.id != unit_id:
                continue
            if unit.controller != controller or unit.hp <= 0:
                continue
            expired: list[str] = []
            for name, remaining in list(unit.timed_conditions.items()):
                if name == 'aid':
                    continue  # Aid source ledgers use actual shared elapsed rounds.
                if unit_id is not None and name == 'acid_arrow':
                    continue
                left = remaining - 1
                if left <= 0:
                    expired.append(name)
                else:
                    unit.timed_conditions[name] = left
            for name in expired:
                unit.timed_conditions.pop(name, None)
                unit.conditions = [item for item in unit.conditions if item != name]
            if 'turn_undead' in expired:
                self._end_turned_undead(unit)
            if "heroism" in unit.conditions:
                caster_mod = 0
                for other in source_units(self):
                    if (
                        other.concentrating_ability == "heroism"
                        and unit.id in other.concentration_target_ids
                    ):
                        caster_mod = spellcasting_modifier(other, "heroism")
                        break
                unit.temp_hp = max(unit.temp_hp, max(0, caster_mod))
            if "searing_smite" in unit.conditions:
                dice = Dice(self.rng)
                searing_dice = max(1, int(unit.feature_uses.get("searing_slot", 1)))
                faces = dice.roll_faces(searing_dice, 6)
                source = source_unit(self, unit.timed_condition_sources.get("searing_smite", ""))
                damage = self._cut_damage_roll(source, dice, sum(faces), "Searing Smite")
                self._hurt(unit, damage, dice, damage_type='fire', source=source)
                dc = int(unit.feature_uses.get("searing_dc", 10))
                save = resolve_save(dice, target=unit, score=unit.constitution, dc=dc, ability="CON"
                , botanical_context=self.botanical_context)
                if save.success:
                    unit.conditions = [
                        item for item in unit.conditions if item != "searing_smite"
                    ]
                    unit.timed_conditions.pop("searing_smite", None)
                    unit.feature_uses.pop("searing_dc", None)
                    unit.feature_uses.pop("searing_slot", None)
            if "acid_arrow" in expired:
                source = source_unit(self, unit.timed_condition_sources.pop("acid_arrow", ""))
                self._acid_arrow_tick(unit, source)
            if "wild_shape" in expired:
                self._leave_wild_shape(unit)
            if "goodberry_stock" in expired:
                unit.feature_uses.pop("goodberries", None)
            if "unseen_servant" in expired and unit.summon_kind == "unseen_servant":
                self._push_log("spell", actor=unit.name, text=f"{unit.name}'s duration expires and it dissipates.")
                self._remove_summon_unit(unit)
                continue
            if "paralyzed" in unit.conditions and unit_id is None:
                holder = next(
                    (
                        other
                        for other in source_units(self)
                        if other.concentrating_ability == "hold_person"
                        and unit.id in other.concentration_target_ids
                    ),
                    None,
                )
                if holder is not None:
                    dice = Dice(self.rng)
                    meta = next((e for e in unit.status_sources if e['spell'] == 'hold_person' and e['source'] == holder.id), {})
                    dc = meta.get('dc', unit_spell_save_dc(holder, 'hold_person'))
                    save = resolve_save(dice, target=unit, score=unit.wisdom, dc=dc, ability="WIS",
                        disadvantage=meta.get('metamagic', {}).get('modifier') == 'heightened', botanical_context=self.botanical_context)
                    if save.success:
                        remove_status(unit, spell="hold_person", source=holder.id)
                        unit.conditions = [
                            item
                            for item in unit.conditions
                            if item not in {"paralyzed", "incapacitated"}
                        ]
                        holder.concentration_target_ids = [
                            item
                            for item in holder.concentration_target_ids
                            if item != unit.id
                        ]
                        if not holder.concentration_target_ids:
                            self._end_concentration(holder.id)
            if "enfeebled" in unit.conditions and unit_id is None:
                enfeebler = next(
                    (
                        other
                        for other in self.units.values()
                        if other.concentrating_ability == "ray_of_enfeeblement"
                        and unit.id in other.concentration_target_ids
                    ),
                    None,
                )
                if enfeebler is not None:
                    dice = Dice(self.rng)
                    dc = unit_spell_save_dc(enfeebler, "ray_of_enfeeblement")
                    save = resolve_save(
                        dice,
                        target=unit,
                        score=unit.constitution,
                        dc=dc,
                        ability="CON",
                        botanical_context=self.botanical_context,
                    )
                    if save.success:
                        unit.conditions = [c for c in unit.conditions if c != "enfeebled"]
                        enfeebler.concentration_target_ids = [
                            item
                            for item in enfeebler.concentration_target_ids
                            if item != unit.id
                        ]
                        if not enfeebler.concentration_target_ids:
                            self._end_concentration(enfeebler.id)

    def _set_timed(self, unit: Unit, condition: str, rounds: int, *, source: str = "") -> None:
        if source:
            unit.timed_condition_sources[condition] = source
        if condition not in unit.conditions:
            unit.conditions.append(condition)
        unit.timed_conditions[condition] = rounds
        self._end_incapacitated_wild_shape(unit)

    def _hurt(
        self,
        unit: Unit,
        amount: int,
        dice: Dice,
        *,
        damage_type: str = "",
        source: Unit | None = None,
        critical: bool = False,
        components=None,
        maximum=None,
        spell=None,
        preserve_turn: bool = False,
        encounter_context=None,
    ) -> int:
        from game_action_dispatch import HURT_INTERCEPTOR_HOOKS
        from srd.spells_l4_l6.magic_jar import soul_only

        if soul_only(unit):
            return 0  # Magic Jar p. 146: no body is beside this soul.
        # Castle Blackmarsh Deeper Undercastle SRD 5.2 Golem Absorption & Aversion:
        # - Flesh Golem (p. 282): Lightning Absorption heals; Fire damage triggers Aversion to Fire.
        # - Clay Golem (p. 271): Acid Absorption heals instead of dealing damage.
        if unit.stat_block == "ci_flesh_golem" and amount > 0:
            if damage_type == "lightning":
                healed = min(max(0, unit.hp_max - unit.hp), amount)
                if healed > 0:
                    unit.hp += healed
                self._push_log(
                    "heal",
                    actor=unit.name,
                    target=unit.name,
                    damage=healed,
                    attack_name="Lightning Absorption",
                    text=f"{unit.name}'s Lightning Absorption converts the shock into {healed} Hit Points healed!",
                )
                return 0
            if damage_type == "fire":
                self._add_status(source or unit, unit, "flesh_golem_fire_aversion", ["fire_aversion"], rounds=10, target_turn_ends=2)
                self._push_log(
                    "buff",
                    actor=unit.name,
                    target=unit.name,
                    attack_name="Aversion to Fire",
                    text=f"{unit.name} recoils from the flames — Aversion to Fire imposes Disadvantage on its attacks until the end of its next turn!",
                )
        elif unit.stat_block == "ci_clay_golem" and amount > 0 and damage_type == "acid":
            healed = min(max(0, unit.hp_max - unit.hp), amount)
            if healed > 0:
                unit.hp += healed
            self._push_log(
                "heal",
                actor=unit.name,
                target=unit.name,
                damage=healed,
                attack_name="Acid Absorption",
                text=f"{unit.name}'s Acid Absorption drinks in the caustic surge, regaining {healed} Hit Points!",
            )
            return 0
        bound_split = getattr(self, "_dragon_mountain_bound_split", None)
        if bound_split is not None and amount > 0 and components is None:
            amount = bound_split(unit, amount, dice, damage_type=damage_type, source=source)
        for hook_name in HURT_INTERCEPTOR_HOOKS:
            interceptor = getattr(self, hook_name, None)
            if interceptor is None:
                continue
            intercepted = interceptor(
                unit,
                amount,
                dice,
                damage_type=damage_type,
                source=source,
                critical=critical,
                components=components,
                maximum=maximum,
                spell=spell,
                preserve_turn=preserve_turn,
                encounter_context=encounter_context,
            )
            if intercepted is not None:
                return intercepted
        taken = resolve_creature_hurt(
            self.units,
            unit,
            amount,
            dice,
            damage_type=damage_type,
            source=source,
            critical=critical,
            components=components,
            maximum=maximum,
            spell=spell,
            preserve_turn=preserve_turn,
            arena_underwater=self.underwater,
            botanical_context=self.botanical_context,
            callbacks=session_damage_callbacks(self),
        )
        if taken > 0:
            from srd.magic_items import unit_magic_meta
            if unit_magic_meta(unit).get("displacement") and "displacement_suppressed" not in unit.conditions:
                unit.conditions.append("displacement_suppressed")
        return taken

    def _tick_guiding_bolt_player_end(self) -> None:
        for unit in self.units.values():
            if unit.guiding_bolt_advantage_sides > 0:
                unit.guiding_bolt_advantage_sides -= 1

    def _concentration_damage(
        self, unit: Unit, damage: int, dice: Dice
    ) -> None:
        resolve_concentration_damage(
            unit,
            damage,
            dice,
            botanical_context=self.botanical_context,
            on_end_concentration=self._end_concentration,
        )

    def _stand_up(self, unit: Unit) -> None:
        from srd.dying import recover_consciousness
        recover_consciousness(unit)
        unit.conditions = [item for item in unit.conditions if item != "downed"]
        if unit.hp <= 0:
            return
        if self.initiative_order:
            # Healing never grants a new turn or refreshes spent resources.
            return
        if unit.controller == "player" and self.active_side == "player":
            unit.movement_remaining = unit.movement_max
            unit.action_available = True
            unit.bonus_available = True
            unit.reaction_available = True
            unit.extra_action = False
        elif unit.controller == "ai" and self.active_side == "enemy":
            unit.movement_remaining = unit.movement_max
            unit.action_available = True
            unit.bonus_available = True
            unit.reaction_available = True
            unit.extra_action = False

    @measured_playback
    def _resolve_ability(
        self, caster: Unit, ability, targets: list[Unit]
    ) -> GameState:
        return resolve_ability_dispatch(self, caster, ability, targets)

    def _queue_ability_playback(
        self,
        caster: Unit,
        target: Unit | None,
        *,
        ability,
        outcome: str,
        damage: int = 0,
        damage_type: str = "",
        heal: int = 0,
        projectile: ProjectileSpec | None = None,
        impact: ImpactSpec | None = None,
        d20: int | None = None,
        d20_total: int | None = None,
        target_ac: int | None = None,
        disadvantage: bool = False,
        advantage: bool = False,
        critical: bool = False,
        save_ability: str | None = None,
        save_dc: int | None = None,
        save_success: bool | None = None,
        target_ids: list[str] | None = None,
        target_results: list[CombatTargetResult] | None = None,
    ) -> None:
        self._offer_champion_move(caster, critical)
        origin = (caster.position.x, caster.position.y)
        dest = (
            (target.position.x, target.position.y)
            if target is not None
            else origin
        )
        attacker_facing = facing_toward(origin, dest)
        defender_facing = facing_toward(dest, origin)
        caster.facing = attacker_facing
        if target is not None and target.id != caster.id:
            target.facing = defender_facing
        delivery = ability.delivery
        resolved_damage_type = damage_type or getattr(ability, "damage_type", "") or {
            "fire_bolt": "fire",
            "burning_hands": "fire",
            "fireball": "fire",
            "flaming_sphere": "fire",
            "heat_metal": "fire",
            "produce_flame": "fire",
            "hurl_flame": "fire",
            "sacred_flame": "radiant",
            "guiding_bolt": "radiant",
            "spirit_guardians": "radiant",
            "moonbeam": "radiant",
            "starry_wisp": "radiant",
            "ray_of_frost": "cold",
            "ice_knife": "cold",
            "sleet_storm": "cold",
            "chill_touch": "necrotic",
            "vampiric_touch": "necrotic",
            "vampiric_touch_strike": "necrotic",
            "magic_missile": "force",
            "eldritch_blast": "force",
            "spiritual_weapon": "force",
            "acid_splash": "acid",
            "poison_spray": "poison",
            "ray_of_sickness": "poison",
            "shocking_grasp": "lightning",
            "lightning_bolt": "lightning",
            "call_lightning": "lightning",
            "call_lightning_bolt": "lightning",
            "thunderwave": "thunder",
            "shatter": "thunder",
            "vicious_mockery": "psychic",
            "mind_sliver": "psychic",
        }.get(ability.id, "")
        resolved_results = list(target_results) if target_results is not None else (
            [
                CombatTargetResult(
                    unit_id=target.id,
                    damage=damage,
                    heal=heal,
                    damage_type=resolved_damage_type,
                    outcome=outcome,  # type: ignore[arg-type]
                    critical=critical,
                    save_success=save_success,
                    downed=target.hp <= 0,
                )
            ]
            if target is not None
            else []
        )
        self._enqueue(
            PendingCombat(
                id=self._next_playback_id(),
                attacker_id=caster.id,
                defender_id=target.id if target is not None else caster.id,
                attacker_facing=attacker_facing,
                defender_facing=defender_facing,
                outcome=outcome,  # type: ignore[arg-type]
                damage=damage,
                damage_type=resolved_damage_type,
                resolved=True,
                delivery=delivery,
                projectile=projectile,
                impact=impact,
                d20=d20,
                d20_total=d20_total,
                target_ac=target_ac,
                disadvantage=disadvantage,
                advantage=advantage,
                critical=critical,
                attack_name=ability.label,
                ability_id=ability.id,
                heal=heal,
                save_ability=save_ability,
                save_dc=save_dc,
                save_success=save_success,
                target_ids=list(target_ids or ([target.id] if target else [])),
                target_results=resolved_results,
            )
        )

    def _resolve_thaumaturgy(self, caster: Unit, ability) -> GameState:
        """Spell Descriptions → Thaumaturgy (Booming Voice + Phantom Sound), rules/SRD_CC_v5.2.pdf p. 169."""
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        self._add_status(
            caster,
            caster,
            "thaumaturgy",
            ["thaumaturgy"],
            rounds=ability.duration_rounds or 10,
            slot=0,
        )
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{format_sound_line(caster, ability.label)} Booming Voice grants Advantage on Intimidation for 1 minute.",
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="sound",
                asset="thaumaturgy",
                origin=origin,
                target=origin,
            ),
        )
        return self.to_state()

    def _resolve_action_surge(self, caster: Unit, ability) -> GameState:
        # Fighter Features â†’ Level 2: Action Surge, rules/SRD_CC_v5.2.pdf.
        if caster.extra_action:
            raise ValueError(ALREADY_SURGED_REASON)
        self._spend_cast(caster, ability)
        caster.extra_action = True
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} uses {ability.label}.",
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="sound",
                asset=ability.id,
                origin=origin,
                target=origin,
            ),
        )
        return self.to_state()

    def _resolve_cunning_action(self, caster: Unit, ability) -> GameState:
        # Rogue Features â†’ Level 2: Cunning Action, rules/SRD_CC_v5.2.pdf.
        # Disengage and Hide are not live; this slice is Bonus Action Dash.
        if caster.controller == "scenery":
            raise ValueError("Scenery cannot Dash")
        extra = self._measured_dash_increase(caster) if self.botanical_context is not None else squares_from_speed(caster.speed_feet)
        if "restrained" in caster.conditions:
            extra = 0.0
        self._spend_cast(caster, ability)
        caster.movement_remaining = round(caster.movement_remaining + extra, 4)
        if self.botanical_context is not None:
            self._record_measured_dash(caster, extra)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        self._push_log(
            "spell",
            actor=caster.name,
            text=f"{caster.name} uses {ability.label} (Dash).",
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="sound",
                asset=ability.id,
                origin=origin,
                target=origin,
            ),
        )
        return self._finish_player_after_action(caster)

    def _potent_cantrip_damage(self, caster, ability, target, dice, count, die, kind, modifier=0):
        """Evoker â†’ Potent Cantrip, rules/SRD_CC_v5.2.pdf; no on-hit riders."""
        from srd.feature_rules import potent_cantrip
        if not potent_cantrip(caster, ability):
            return [], 0
        faces = dice.roll_faces(count, die)
        amount = self._cut_damage_roll(caster, dice, max(0, sum(faces) + modifier), ability.label) // 2
        dealt = self._hurt(target, amount, dice, damage_type=kind, source=caster, spell=ability.id)
        self._push_log('damage', actor=caster.name, target=target.name,
            text=f'{ability.label}: Potent Cantrip deals {dealt} {kind} damage (half of {sum(faces) + modifier}).',
            damage=dealt, damage_faces=faces, attack_name=ability.label)
        return faces, dealt

    def _resolve_spell_attack(
        self,
        caster: Unit,
        ability,
        target: Unit,
        *,
        damage_dice: int,
        damage_die: int,
        damage_type: str,
        damage_modifier: int,
        mark_guiding: bool = False,
        melee: bool = False,
        spend: bool = True,
        after=None,
        projectile_origin=None,
    ) -> GameState:
        from srd.metamagic import begin
        from srd.c5_cantrips import damage_count
        damage_dice = damage_count(ability.id, caster.class_level, damage_dice)
        if spend:
            from srd.components import component_block_reason
            if not self._source_activation(caster, ability):
                comp_reason = component_block_reason(caster, ability, self.units.values())
                if comp_reason is not None:
                    raise ValueError(comp_reason)
            self._spell_slot_turn.require(caster, ability)
            begin(self, caster, ability, targets=[target], damage_type=damage_type)
        origin = projectile_origin or (caster.position.x, caster.position.y)
        dest = (target.position.x, target.position.y)
        dice = Dice(self.rng)
        bless_d4 = dice.roll(1, 4) if "blessed" in caster.conditions else 0
        gb_adv = target.guiding_bolt_advantage_sides > 0
        from srd.metamagic import sorcerer_spell
        innate_adv = "innate_sorcery" in caster.conditions and sorcerer_spell(caster, ability.id)
        kind: AttackKind = "melee" if melee else "ranged_spell"
        # Capture the roll's context before damage or consumed effects change it.
        spell_dis_reasons: list[str] = []
        if has_ranged_disadvantage(caster, self.units.values(), attack_kind=kind, botanical_context=self.botanical_context):
            spell_dis_reasons.append("enemy within 5 ft")
        if is_dodging(target):
            spell_dis_reasons.append("target is dodging")
        if "vicious_mockery" in caster.conditions:
            spell_dis_reasons.append("vicious mockery")
        result = resolve_unit_attack(
            caster,
            target,
            dice,
            self.units.values(),
            advantage=gb_adv or innate_adv,
            extra_bonus=bless_d4,
            extra_disadvantage="vicious_mockery" in caster.conditions,
            attack_kind=kind,
            attack_bonus=unit_spell_attack_bonus(caster, ability.id),
            damage_dice=damage_dice,
            damage_die=damage_die,
            damage_modifier=damage_modifier,
         botanical_context=self.botanical_context)
        self._end_hide_if_any(caster, "attack roll")
        if "vicious_mockery" in caster.conditions:
            caster.conditions = [
                item for item in caster.conditions if item != "vicious_mockery"
            ]
        if gb_adv:
            target.guiding_bolt_advantage_sides = 0
        from srd.wave_d2 import consume_familiar_help_advantage
        consume_familiar_help_advantage(caster, target)
        if spend:
            self._spend_cast(caster, ability)
            self._disarm()
            self.show_deployment_zone = False
        return self._shield_attack(target, result, '_finish_spell_attack', {'after': after, 'ability': ability, 'bless_d4': bless_d4, 'caster': caster, 'damage_dice': damage_dice, 'damage_die': damage_die, 'damage_modifier': damage_modifier, 'damage_type': damage_type, 'dest': dest, 'dice': dice, 'kind': kind, 'mark_guiding': mark_guiding, 'melee': melee, 'origin': origin, 'result': result, 'spell_dis_reasons': spell_dis_reasons, 'target': target})

    @measured_playback
    def _finish_spell_attack(self, *, after, ability, bless_d4, caster, damage_dice, damage_die, damage_modifier, damage_type, dest, dice, kind, mark_guiding, melee, origin, result, spell_dis_reasons, target, c5_damage_ready=False, half=False):
        from srd.metamagic import ELEMENTS
        spell = 'flame_blade' if ability.id == 'flame_blade_attack' else ability.id
        if damage_type in ELEMENTS and not c5_damage_ready:
            damage_type = caster.spell_modifiers.get(spell, {}).get('damage_type', damage_type)
        hit = result.outcome == "hit"
        doused: int | None = None
        if hit and not c5_damage_ready:
            oc_faces = (
                self._tier4_apply_overchannel(
                    caster, ability, dice,
                    dice_count=len(result.damage_faces),
                    die_sides=damage_die,
                )
                if hasattr(self, "_tier4_apply_overchannel")
                else None
            )
            if oc_faces is not None:
                faces = oc_faces
            else:
                faces = self._maybe_empower(caster, list(result.damage_faces), damage_die)
                faces = self._c5_burst_damage_faces(caster, ability, faces=faces,
                    die=damage_die, dice=dice, hit=hit)
            potent_bonus = 0
            if ability.slot_level == 0:
                from srd.c5_l6_12_classes import blessed_strikes_potent_cantrip_bonus
                potent_bonus = blessed_strikes_potent_cantrip_bonus(caster, ability.id)
            io_bonus = 0
            if result.d20 == 20:
                from srd.epic_boons import irresistible_offense_nat20_bonus
                io_bonus = irresistible_offense_nat20_bonus(caster)
            result = replace(
                result,
                damage=self._cut_damage_roll(caster, dice, sum(faces) + damage_modifier + potent_bonus + io_bonus, ability.label),
                damage_faces=tuple(faces),
            )
            if io_bonus > 0:
                self._push_log(
                    "damage",
                    actor=caster.name,
                    target=target.name,
                    damage=io_bonus,
                    attack_name="Overwhelming Strike",
                    text=f"{caster.name}'s Overwhelming Strike (natural 20) adds +{io_bonus} extra {damage_type} damage!",
                )
        if hit:
            if not c5_damage_ready and self._offer_uncanny_dodge(target, attacker=caster, result=result,
                components=[(result.damage, damage_type)], continuation='_finish_spell_attack',
                context={'after': after, 'ability': ability, 'bless_d4': bless_d4, 'caster': caster, 'damage_dice': damage_dice, 'damage_die': damage_die, 'damage_modifier': damage_modifier, 'damage_type': damage_type, 'dest': dest, 'dice': dice, 'kind': kind, 'mark_guiding': mark_guiding, 'melee': melee, 'origin': origin, 'result': result, 'spell_dis_reasons': spell_dis_reasons, 'target': target, 'c5_damage_ready': True}):
                return self.to_state()
            taken = self._hurt(target, result.damage, dice, damage_type=damage_type, source=caster, spell=spell, critical=result.critical,
                components=attack_components([(result.damage, damage_type)], half=half))
            # Playing the Game -> Underwater Combat -> Fire Resistance (p. 16),
            # rules/SRD_CC_v5.2.pdf: the water itself halves this Fire, so nothing on the
            # target explains the lost damage. Report what was dealt, not what was rolled.
            if self.underwater and damage_type == 'fire' and taken < result.damage:
                doused = taken
            from game_spells_l4_l6 import run_attack_hit as _run_l4_l6_attack_hit
            from game_spells_l7_l9 import (
                notify_time_stop_affect as _notify_ts,
                run_attack_hit as _run_l7_l9_attack_hit,
            )

            _run_l4_l6_attack_hit(self, caster, target, dice=dice, critical=result.critical)
            _run_l7_l9_attack_hit(
                self, caster, target, dice=dice, critical=result.critical, melee=bool(melee),
            )
            _notify_ts(self, caster, [target])
            if half:
                self._push_log('damage', actor=target.name, target=caster.name,
                    text=f'{target.name} uses Uncanny Dodge; takes {taken} damage from this attack.', damage=taken)
            if mark_guiding:
                target.guiding_bolt_advantage_sides = GUIDING_BOLT_SIDES
                target.guiding_bolt_source_id = caster.id
            if ability.id in {'chill_touch', 'ray_of_sickness', 'ray_of_frost'}:
                condition = {'chill_touch': 'healing_blocked', 'ray_of_sickness': 'poisoned', 'ray_of_frost': 'frost_slow'}[ability.id]
                self._add_status(caster, target, ability.id, [condition], rounds=1, ends_left=2)
                if ability.id == 'ray_of_frost':
                    target.movement_remaining = max(0, target.movement_remaining - 2)
            if ability.id == 'shocking_grasp':
                # Shocking Grasp p162: only Opportunity Attacks, until this
                # target's next start; its other Reaction uses remain legal.
                self._add_status(caster, target, ability.id, ['no_opportunity'],
                    rounds=1, target_turn_starts=1)
            if ability.id == 'starry_wisp':
                # Starry Wisp p165, rules/SRD_CC_v5.2.pdf: until end of caster's
                # next turn, emits 10-ft Dim Light and cannot benefit from Invisible.
                self._add_status(caster, target, ability.id, ['starry_wisp'],
                    rounds=1, ends_left=2)
                self._refresh_area_projection()
        elif not result.intercepted:
            faces, amount = self._potent_cantrip_damage(caster, ability, target, dice,
                damage_dice, damage_die, damage_type, damage_modifier)
            result = replace(result, damage=amount, damage_faces=tuple(faces))
        miss_x, miss_y = overshoot_tile(origin, dest)
        projectile = None
        if not melee:
            projectile = ProjectileSpec(
                style="orb",
                asset=ability.projectile_asset or "mage_bolt",
                origin=Vec2(x=origin[0], y=origin[1]),
                target=Vec2(x=dest[0], y=dest[1]),
                facing=facing_toward(origin, dest),
                miss_end=Vec2(x=miss_x, y=miss_y),
            )
        kind, text = format_attack_line(
            caster.model_copy(
                update={
                    "attack_name": ability.label,
                    "attack_kind": "ranged_spell",
                    "attack_bonus": unit_spell_attack_bonus(caster, ability.id),
                }
            ),
            target,
            d20=result.d20,
            d20_other=result.d20_other,
            attack_bonus=unit_spell_attack_bonus(caster, ability.id),
            d20_total=result.d20_total,
            target_ac=result.target_ac,
            hit=hit,
            advantage=result.advantage,
            disadvantage=result.disadvantage,
            disadvantage_reason=(
                ", ".join(spell_dis_reasons)
                if (result.disadvantage and spell_dis_reasons)
                else None
            ),
            critical=result.critical,
            extra_bonus=bless_d4,
        )
        self._push_log(
            kind,
            actor=caster.name,
            target=target.name,
            text=text,
            d20=result.d20,
            d20_other=result.d20_other,
            attack_bonus=unit_spell_attack_bonus(caster, ability.id),
            d20_total=result.d20_total,
            target_ac=result.target_ac,
            advantage=result.advantage,
            disadvantage=result.disadvantage,
            hit=hit,
            critical=result.critical,
            attack_name=ability.label,
            bless_d4=bless_d4 or None,
        )
        if hit:
            self._push_log(
                "damage",
                actor=caster.name,
                target=target.name,
                text=format_damage_line(
                    caster,
                    faces=list(result.damage_faces),
                    modifier=damage_modifier,
                    total=result.damage,
                    critical=result.critical,
                    name=ability.label,
                    die=damage_die,
                    damage_type=damage_type,
                ) + (f" · underwater Resistance: {doused} dealt" if doused is not None else ""),
                damage=result.damage if doused is None else doused,
                damage_faces=list(result.damage_faces),
                attack_name=ability.label,
                critical=result.critical,
            )
            if target.hp <= 0:
                self._push_log(
                    "downed",
                    actor=target.name,
                    target=target.name,
                    text=format_downed_line(target),
                )
        elif result.damage > 0 and target.hp <= 0:
            self._push_log(
                "downed",
                actor=target.name,
                target=target.name,
                text=format_downed_line(target),
            )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome=result.outcome,
            damage=result.damage if doused is None else doused,
            damage_type=damage_type,
            projectile=projectile,
            d20=result.d20,
            d20_total=result.d20_total,
            target_ac=result.target_ac,
            disadvantage=result.disadvantage,
            advantage=result.advantage,
            critical=result.critical,
        )
        if after:
            return getattr(self, after[0])(**after[1],result=result)
        if ability.slot_level == 0 and hasattr(self, "_l6_12_apply_improved_blessed_strikes_temp_hp"):
            dealt_for_ibs = (taken if hit else result.damage) if (hit or result.damage > 0) else 0
            if dealt_for_ibs > 0:
                self._l6_12_apply_improved_blessed_strikes_temp_hp(caster, ability.id, dealt_for_ibs)
        return self.to_state()


    def _resolve_sacred_flame(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        bless_d4 = dice.roll(1, 4) if "blessed" in target.conditions else 0
        dex_adv = is_dodging(target)
        save = resolve_save(dice, target=target, score=target.dexterity,
            dc=dc,
            ability="DEX",
            extra=bless_d4,
            advantage=dex_adv,
         botanical_context=self.botanical_context)
        faces: list[int] = []
        damage = 0
        dealt = 0
        from srd.c5_l6_12_classes import blessed_strikes_potent_cantrip_bonus
        potent_bonus = blessed_strikes_potent_cantrip_bonus(caster, ability.id)
        if not save.success:
            from srd.c5_cantrips import damage_count
            faces = dice.roll_faces(damage_count(ability.id, caster.class_level, 1), 8)
            damage = self._cut_damage_roll(caster, dice, sum(faces) + potent_bonus, ability.label)
            dealt = self._hurt(target, damage, dice, damage_type='radiant', source=caster, spell=ability.id)
        else:
            from srd.c5_cantrips import damage_count
            faces, damage = self._potent_cantrip_damage(caster, ability, target, dice,
                damage_count(ability.id, caster.class_level, 1), 8, 'radiant', potent_bonus)
            dealt = damage
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        spell_text, dmg_text = format_save_line(
            caster,
            target,
            ability_name=ability.label,
            save_ability="DEX",
            d20=save.d20,
            modifier=save.modifier,
            extra=save.extra,
            total=save.total,
            dc=dc,
            success=save.success,
            damage=damage,
            damage_type="radiant",
            faces=faces,
            d20_other=save.d20_other,
            advantage=save.advantage,
            disadvantage=save.disadvantage,
            damage_modifier=potent_bonus,
        )
        self._push_log(
            "save",
            actor=caster.name,
            target=target.name,
            text=spell_text,
            d20=save.d20,
            save_ability="DEX",
            save_dc=dc,
            save_success=save.success,
            attack_name=ability.label,
        )
        if dmg_text:
            self._push_log(
                "damage",
                actor=caster.name,
                target=target.name,
                text=dmg_text,
                damage=damage,
                damage_faces=faces,
                attack_name=ability.label,
            )
        if damage > 0 and target.hp <= 0:
            self._push_log(
                "downed",
                actor=target.name,
                target=target.name,
                text=format_downed_line(target),
            )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="miss" if save.success else "hit",
            damage=damage,
            damage_type="radiant",
            impact=ImpactSpec(
                style="column",
                asset="sacred_flame",
                origin=origin,
                target=dest,
            ),
            d20=save.d20,
            d20_total=save.total,
            save_ability="DEX",
            save_dc=dc,
            save_success=save.success,
        )
        if dealt > 0 and hasattr(self, "_l6_12_apply_improved_blessed_strikes_temp_hp"):
            self._l6_12_apply_improved_blessed_strikes_temp_hp(caster, ability.id, dealt)
        return self.to_state()

    def _resolve_heal(
        self,
        caster: Unit,
        ability,
        target: Unit,
        *,
        dice_count: int,
        die: int,
        add_mod: bool,
        extra: int = 0,
    ) -> GameState:
        shift_paths = self._feature_move_paths(caster, 'tactical_shift') if ability.id == 'second_wind' else {}
        if 'healing_blocked' in target.conditions and not shift_paths:
            raise ValueError('Chill Touch prevents regaining Hit Points.')
        if target.hp >= target.hp_max and not shift_paths:
            raise ValueError(FULL_HP_REASON)
        dice = Dice(self.rng)
        # Beacon of Hope p. 112 & Life Cleric L17 Supreme Healing p. 40: maximize healing dice.
        from srd.c5_tier4 import has_supreme_healing
        supreme = has_supreme_healing(caster) and (
            ability.kind == "spell" or ability.id == "divine_spark_heal"
        )
        if "beacon_of_hope" in target.conditions or supreme:
            faces = [die] * dice_count
        else:
            faces = dice.roll_faces(dice_count, die)
        modifier = spellcasting_modifier(caster, ability.id) if add_mod else extra
        from srd.feature_rules import disciple_healing
        modifier += disciple_healing(caster, ability)
        rolled = sum(faces) + modifier
        cap = max(0, target.hp_max - max(target.hp, 0))
        healed = 0 if 'healing_blocked' in target.conditions else min(max(0, rolled), cap)
        self._spend_cast(caster, ability)
        was_down = target.hp <= 0
        target.hp = min(target.hp_max, max(0, target.hp) + healed)
        if was_down and target.hp > 0:
            self._stand_up(target)
        if healed > 0 and ability.kind == "spell" and ability.slot_level >= 1:
            if hasattr(self, "_trigger_steed_life_bond"):
                self._trigger_steed_life_bond(target, healed)
            self._l6_12_on_slotted_heal(caster, slot_level=ability.slot_level, healed_recipient_ids=[target.id])
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        spell_text, heal_text = format_heal_line(
            caster,
            target,
            ability_name=ability.label,
            die=die,
            faces=faces,
            modifier=modifier,
            total=healed,
        )
        self._push_log(
            "spell",
            actor=caster.name,
            target=target.name,
            text=spell_text,
            attack_name=ability.label,
        )
        self._push_log(
            "heal",
            actor=caster.name,
            target=target.name,
            text=heal_text,
            heal=healed,
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            heal=healed,
            impact=ImpactSpec(
                style="heal",
                asset=ability.icon,
                origin=origin,
                target=dest,
            ),
        )
        if ability.id == 'second_wind':
            self._offer_feature_move(caster, 'tactical_shift', paths=shift_paths)
        return self.to_state()

    def _resolve_cure_wounds(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        return self._resolve_heal(
            caster, ability, target, dice_count=2, die=8, add_mod=True
        )

    def _resolve_buff(
        self, caster: Unit, ability, targets: list[Unit]
    ) -> GameState:
        if not targets:
            raise ValueError("Choose at least one creature, then confirm.")
        transfer_mark = (
            ability.id == "hunters_mark"
            and caster.concentrating_ability == "hunters_mark"
            and not caster.concentration_target_ids
        )
        self._spend_cast(caster, ability)
        if transfer_mark:
            caster.concentration_target_ids = [target.id for target in targets]
            for target in targets:
                if "hunters_mark" not in target.conditions:
                    target.conditions.append("hunters_mark")
        else:
            self._begin_concentration(caster, ability, targets)
        if ability.id == "heroism":
            from srd.status import remove_status
            granted = max(0, spellcasting_modifier(caster, ability.id))
            for target in targets:
                target.temp_hp = max(target.temp_hp, granted)
                remove_status(target, condition="frightened")
                target.frightened_of = ""
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        primary = targets[0]
        dest = Vec2(x=primary.position.x, y=primary.position.y)
        self._push_log(
            "buff",
            actor=caster.name,
            text=format_buff_line(caster, targets, ability_name=ability.label),
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            primary,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset=ability.id,
                origin=origin,
                target=dest,
            ),
            target_ids=[target.id for target in targets],
        )
        return self.to_state()

    def _resolve_lay_on_hands(
        self, caster: Unit, ability, target: Unit, *, amount: int | None = None
    ) -> GameState:
        from srd.c5_tier4 import RESTORING_TOUCH_CONDITIONS, has_restoring_touch
        pool = caster.feature_uses.get("lay_on_hands", 0)
        if pool <= 0:
            raise ValueError(NO_POOL_REASON)
        curable = sorted(RESTORING_TOUCH_CONDITIONS.intersection(target.conditions)) if (has_restoring_touch(caster) and pool >= 5) else []
        if amount is None and not curable:
            if 'healing_blocked' in target.conditions:
                raise ValueError('Chill Touch prevents regaining Hit Points.')
            if target.hp >= target.hp_max:
                raise ValueError(FULL_HP_REASON)
        cap = max(0, target.hp_max - max(target.hp, 0))
        if amount is None:
            return self._offer_healing_allocation(caster, target, pool)
        if 'healing_blocked' in target.conditions:
            raise ValueError('Chill Touch prevents regaining Hit Points.')
        if target.hp >= target.hp_max:
            raise ValueError(FULL_HP_REASON)
        healed = amount
        if not 1 <= healed <= min(pool, cap):
            raise ValueError('Invalid healing allocation.')
        self._spend_cast(caster, ability)
        was_down = target.hp <= 0
        target.hp = min(target.hp_max, max(0, target.hp) + healed)
        caster.feature_uses["lay_on_hands"] = pool - healed
        if was_down and target.hp > 0:
            self._stand_up(target)
        if healed > 0 and ability.kind == "spell" and ability.slot_level >= 1:
            if hasattr(self, "_trigger_steed_life_bond"):
                self._trigger_steed_life_bond(target, healed)
            self._l6_12_on_slotted_heal(caster, slot_level=ability.slot_level, healed_recipient_ids=[target.id])
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "heal",
            actor=caster.name,
            target=target.name,
            text=f"{ability.label} restores {healed} Hit Points.",
            heal=healed,
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            heal=healed,
            impact=ImpactSpec(
                style="heal",
                asset=ability.icon,
                origin=origin,
                target=dest,
            ),
        )
        return self.to_state()

    def _resolve_mage_armor(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        if _wearing_armor(target):
            raise ValueError(MAGE_ARMOR_ARMORED_REASON)
        self._spend_cast(caster, ability)
        self._set_timed(target, "mage_armor", ability.duration_rounds)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "buff",
            actor=caster.name,
            target=target.name,
            text=format_buff_line(caster, [target], ability_name=ability.label),
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset=ability.id,
                origin=origin,
                target=dest,
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    def _resolve_self_timed(self, caster: Unit, ability) -> GameState:
        self._spend_cast(caster, ability)
        cond = BUFF_CONDITION.get(ability.id, ability.id)
        self._set_timed(caster, cond, ability.duration_rounds)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        self._push_log(
            "buff",
            actor=caster.name,
            text=format_buff_line(caster, [caster], ability_name=ability.label),
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            caster,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset=ability.id,
                origin=origin,
                target=origin,
            ),
            target_ids=[caster.id],
        )
        return self.to_state()

    def _resolve_bardic(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        if target.id == caster.id:
            raise ValueError(BARDIC_SELF_REASON)
        if "bardic_inspiration" in target.conditions:
            target.conditions = [
                item for item in target.conditions if item != "bardic_inspiration"
            ]
        self._spend_cast(caster, ability)
        from srd.c5_classes import bardic_inspiration_die
        target.spell_modifiers["bardic_meta"] = {"die": bardic_inspiration_die(caster.class_level)}
        self._set_timed(target, "bardic_inspiration", ability.duration_rounds)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "buff",
            actor=caster.name,
            target=target.name,
            text=format_buff_line(caster, [target], ability_name=ability.label),
            attack_name=ability.label,
        )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            impact=ImpactSpec(
                style="buff",
                asset=ability.id,
                origin=origin,
                target=dest,
            ),
            target_ids=[target.id],
        )
        return self.to_state()

    def _cast_scorching_ray(self, caster: Unit, ability, action: CastAction) -> GameState:
        """Spell Descriptions → Scorching Ray p159: hurl 3+ rays at one target or several."""
        enabled, reason, _detail = self._ability_enablement(
            caster, ability, self.units.values()
        )
        if not enabled:
            raise ValueError(reason or "That ability is not available")
        ids = list(action.target_ids or [])
        if not ids:
            raise ValueError("Choose at least one creature.")
        rays = 3 + max(0, ability.slot_level - 2)
        if len(ids) > rays:
            raise ValueError(f"Scorching Ray can target at most {rays} creatures.")
        legal = legal_ability_target_map(self, caster, ability)
        targets: list[Unit] = []
        for unit_id in ids:
            if unit_id not in legal:
                raise ValueError("Cannot target that creature")
            targets.append(legal[unit_id])
        return self._resolve_ability(caster, ability, targets)

    def _cast_magic_missile(self, caster: Unit, ability, action: CastAction) -> GameState:
        """Spell Descriptions â†’ Magic Missile. Up to three creatures if split is on."""
        enabled, reason, _detail = self._ability_enablement(
            caster, ability, self.units.values()
        )
        if not enabled:
            raise ValueError(reason or "That ability is not available")
        ids = list(action.target_ids or [])
        if not ids:
            raise ValueError("Choose a creature")
        unique: list[str] = []
        for unit_id in ids:
            if unit_id not in unique:
                unique.append(unit_id)
        if len(unique) > 1 and not caster.magic_missile_split:
            raise ValueError(MAGIC_MISSILE_ONE_TARGET_REASON)
        if len(unique) > ability.max_targets:
            raise ValueError(f"Magic Missile can target at most {ability.max_targets} creatures")
        legal = legal_ability_target_map(self, caster, ability)
        targets: list[Unit] = []
        for unit_id in unique:
            if unit_id not in legal:
                raise ValueError("Cannot target that creature")
            targets.append(legal[unit_id])
        return self._resolve_ability(caster, ability, targets)

    def _allocate_magic_missile_darts(
        self, targets: list[Unit], dart_count: int
    ) -> list[int]:
        """Round-robin dart counts, leftover darts on the first target."""
        counts = [0] * len(targets)
        for index in range(dart_count):
            counts[index % len(targets)] += 1
        return counts

    def _resolve_magic_missile(
        self, caster: Unit, ability, targets: list[Unit]
    ) -> GameState:
        if not targets:
            raise ValueError("Choose a creature")
        if len(targets) > 1 and not caster.magic_missile_split:
            raise ValueError(MAGIC_MISSILE_ONE_TARGET_REASON)
        dice = Dice(self.rng)
        # Magic Missile / Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf.
        dart_count = (ability.resource_cost + 2 if ability.resource == "wand_charges"
                      else 2 + ability.slot_level)
        counts = self._allocate_magic_missile_darts(targets, dart_count)
        from srd.c5_tier4 import update_tier4_meta
        update_tier4_meta(caster, overchannel_cast_spell=None)
        per_target: list[tuple[Unit, list[int], int]] = []
        for target, n in zip(targets, counts, strict=True):
            if n <= 0:
                continue
            oc_faces = (
                self._tier4_apply_overchannel(caster, ability, dice, dice_count=n, die_sides=4)
                if hasattr(self, "_tier4_apply_overchannel")
                else None
            )
            faces = oc_faces if oc_faces is not None else self._maybe_empower(caster, [dice.roll(1, 4) for _ in range(n)], 4)
            total = sum(self._cut_damage_roll(caster, dice, face + 1, ability.label + " dart") for face in faces)
            per_target.append((target, faces, total))
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        return self._magic_missile_reactions(caster=caster, ability=ability, per_target=per_target, index=0)

    def _magic_missile_reactions(self, *, caster, ability, per_target, index, result=None):
        return run_magic_missile_reactions(
            caster=caster,
            ability=ability,
            per_target=per_target,
            index=index,
            units=self.units.values(),
            paid_casts=self._spell_slot_turn.paid_casts,
            callbacks=session_reaction_callbacks(self),
            on_finish=self._finish_magic_missile,
            shield_attack_fn=self._shield_attack,
        )

    @measured_playback
    def _finish_magic_missile(self, caster, ability, per_target):
        dice = Dice(self.rng)
        origin = (caster.position.x, caster.position.y)
        primary, _, primary_total = per_target[0]
        dest = (primary.position.x, primary.position.y)
        for target, faces, total in per_target:
            if 'shield' in target.conditions:
                total = 0
            if target.id == primary.id:
                primary_total = total
            self._hurt(target, total, dice, damage_type='force', source=caster, spell=ability.id)
            self._push_log(
                "spell",
                actor=caster.name,
                target=target.name,
                text=f"{caster.name} casts {ability.label}. Automatic hit.",
                attack_name=ability.label,
                hit=True,
            )
            self._push_log(
                "damage",
                actor=caster.name,
                target=target.name,
                text=format_damage_line(
                    caster,
                    faces=faces,
                    modifier=len(faces),
                    total=total,
                    critical=False,
                    name=ability.label,
                    die=4,
                    damage_type="force",
                ),
                damage=total,
                damage_faces=faces,
                attack_name=ability.label,
            )
            if target.hp <= 0:
                self._push_log(
                    "downed",
                    actor=target.name,
                    target=target.name,
                    text=format_downed_line(target),
                )
        miss_x, miss_y = dest
        projectile = ProjectileSpec(
            style="orb",
            asset=ability.projectile_asset or "mage_bolt",
            origin=Vec2(x=origin[0], y=origin[1]),
            target=Vec2(x=dest[0], y=dest[1]),
            facing=facing_toward(origin, dest),
            miss_end=Vec2(x=miss_x, y=miss_y),
        )
        self._queue_ability_playback(
            caster,
            primary,
            ability=ability,
            outcome="hit",
            damage=primary_total,
            projectile=projectile,
            target_ids=[item.id for item, _faces, _total in per_target],
        )
        return self.to_state()

    def _resolve_sorcerous_burst(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        """Existing AI Fire policy; Sorcerous Burst, SRD_CC_v5.2.pdf p163.

        The common attack owns original scaling, Shield/Seeking context,
        Empowered faces and optional added d8s. No separate base-die recount.
        """
        return self._resolve_spell_attack(caster, ability, target,
            damage_dice=1, damage_die=8, damage_type='fire', damage_modifier=0)

    def _resolve_vicious_mockery(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        bless_d4 = dice.roll(1, 4) if "blessed" in target.conditions else 0
        save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS", extra=bless_d4
        , botanical_context=self.botanical_context)
        from srd.c5_cantrips import damage_count
        cantrip_dice = damage_count(ability.id, caster.class_level, 1)
        faces: list[int] = []
        damage = 0
        if not save.success:
            faces = dice.roll_faces(cantrip_dice, 6)
            damage = self._cut_damage_roll(caster, dice, sum(faces), ability.label)
            self._hurt(target, damage, dice, damage_type='psychic', source=caster, spell=ability.id)
            if "vicious_mockery" not in target.conditions:
                target.conditions.append("vicious_mockery")
        else:
            faces, damage = self._potent_cantrip_damage(caster, ability, target, dice, cantrip_dice, 6, 'psychic')
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        spell_text, dmg_text = format_save_line(
            caster,
            target,
            ability_name=ability.label,
            save_ability="WIS",
            d20=save.d20,
            modifier=save.modifier,
            extra=save.extra,
            total=save.total,
            dc=dc,
            success=save.success,
            damage=damage,
            damage_type="psychic",
            faces=faces,
        )
        self._push_log(
            "save",
            actor=caster.name,
            target=target.name,
            text=spell_text,
            d20=save.d20,
            save_ability="WIS",
            save_dc=dc,
            save_success=save.success,
            attack_name=ability.label,
        )
        if dmg_text:
            self._push_log(
                "damage",
                actor=caster.name,
                target=target.name,
                text=dmg_text,
                damage=damage,
                attack_name=ability.label,
            )
        if damage > 0 and target.hp <= 0:
            self._push_log(
                "downed",
                actor=target.name,
                target=target.name,
                text=format_downed_line(target),
            )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="miss" if save.success else "hit",
            damage=damage,
            damage_type="psychic",
            impact=ImpactSpec(
                style="sound",
                asset=ability.icon,
                origin=origin,
                target=dest,
            ),
            d20=save.d20,
            d20_total=save.total,
            save_ability="WIS",
            save_dc=dc,
            save_success=save.success,
        )
        return self.to_state()

    def _resolve_dissonant_whispers(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        dice = Dice(self.rng)
        dc = unit_spell_save_dc(caster, ability.id)
        bless_d4 = dice.roll(1, 4) if "blessed" in target.conditions else 0
        save = resolve_save(dice, target=target, score=target.wisdom, dc=dc, ability="WIS", extra=bless_d4
        , botanical_context=self.botanical_context)
        faces = dice.roll_faces(2 + ability.slot_level, 6)
        rolled = self._cut_damage_roll(caster, dice, sum(faces), ability.label)
        damage = rolled if not save.success else rolled // 2
        self._hurt(target, damage, dice, damage_type='psychic', source=caster, spell=ability.id)
        self._spend_cast(caster, ability)
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        spell_text, dmg_text = format_save_line(
            caster,
            target,
            ability_name=ability.label,
            save_ability="WIS",
            d20=save.d20,
            modifier=save.modifier,
            extra=save.extra,
            total=save.total,
            dc=dc,
            success=save.success,
            damage=damage,
            damage_type="psychic",
            faces=faces,
        )
        self._push_log(
            "save",
            actor=caster.name,
            target=target.name,
            text=spell_text,
            d20=save.d20,
            save_ability="WIS",
            save_dc=dc,
            save_success=save.success,
            attack_name=ability.label,
        )
        if dmg_text:
            self._push_log(
                "damage",
                actor=caster.name,
                target=target.name,
                text=dmg_text,
                damage=damage,
                attack_name=ability.label,
            )
        if target.hp <= 0:
            self._push_log(
                "downed",
                actor=target.name,
                target=target.name,
                text=format_downed_line(target),
            )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="miss" if save.success else "hit",
            damage=damage,
            damage_type="psychic",
            impact=ImpactSpec(
                style="sound",
                asset=ability.icon,
                origin=origin,
                target=dest,
            ),
            d20=save.d20,
            d20_total=save.total,
            save_ability="WIS",
            save_dc=dc,
            save_success=save.success,
        )
        # Dissonant Whispers p124, rules/SRD_CC_v5.2.pdf: on a failed save,
        # immediately use Reaction (if available) to move as far away as possible
        # using the safest route.
        try_dissonant_whispers_flee_reaction(
            target,
            caster,
            ability,
            save_success=save.success,
            plan_flee_route=lambda tgt, src: plan_dissonant_whispers_flee_route(self, tgt, src),
            push_log=self._push_log,
            queue_walk_with_oa=self._queue_walk_with_oa,
        )
        return self.to_state()

    def _resolve_searing_smite(
        self, caster: Unit, ability, target: Unit
    ) -> GameState:
        if caster.last_weapon_hit_id != target.id:
            raise ValueError(NO_WEAPON_HIT_REASON)
        dice = Dice(self.rng)
        # Searing Smite p160, rules/SRD_CC_v5.2.pdf: +1d6 initial & ongoing per
        # slot above 1; initial attack damage dice double on a critical hit.
        rank = max(1, ability.slot_level)
        initial_dice = rank * (2 if caster.last_weapon_hit_critical else 1)
        faces = dice.roll_faces(initial_dice, 6)
        damage = self._cut_damage_roll(caster, dice, sum(faces), ability.label)
        self._spend_cast(caster, ability)
        self._hurt(target, damage, dice, damage_type='fire', source=caster, spell=ability.id,
                   critical=caster.last_weapon_hit_critical)
        self._set_timed(target, "searing_smite", ability.duration_rounds, source=caster.id)
        target.feature_uses["searing_dc"] = unit_spell_save_dc(caster, ability.id)
        target.feature_uses["searing_slot"] = rank
        caster.last_weapon_hit_id = ""
        caster.last_weapon_hit_critical = False
        self._disarm()
        self.show_deployment_zone = False
        origin = Vec2(x=caster.position.x, y=caster.position.y)
        dest = Vec2(x=target.position.x, y=target.position.y)
        self._push_log(
            "damage",
            actor=caster.name,
            target=target.name,
            text=format_damage_line(
                caster,
                faces=faces,
                modifier=0,
                total=damage,
                critical=False,
                name=ability.label,
                die=6,
                damage_type="fire",
            ),
            damage=damage,
            damage_faces=faces,
            attack_name=ability.label,
        )
        if target.hp <= 0:
            self._push_log(
                "downed",
                actor=target.name,
                target=target.name,
                text=format_downed_line(target),
            )
        self._queue_ability_playback(
            caster,
            target,
            ability=ability,
            outcome="hit",
            damage=damage,
            impact=ImpactSpec(
                style="buff",
                asset=ability.icon,
                origin=origin,
                target=dest,
            ),
        )
        return self.to_state()


# Movement view projections `_format_squares` and `_move_info` are imported from `game_movement`.


from game_monster_web import MonsterWebMixin
from game_authored_object_attack import AuthoredObjectAttackMixin


from game_botanical_scene_runtime import BotanicalSceneRuntimeMixin


from game_botanical_support_actions import BotanicalSupportActionMixin
from game_wave_b import WaveBMixin
from game_wave_c import WaveCMixin
from game_wave_d import WaveDMixin
from game_wave_d2 import WaveD2Mixin
from game_w4 import W4UtilityMixin
from game_c5_l3 import C5L3Mixin
from game_c5_l3_remaining import C5L3RemainingMixin
from game_c5_l4_l6 import C5L4L6Mixin
from game_c5_l6_12_classes import C5L6To12ClassMixin
from game_c5_species import C5SpeciesMixin
from game_c5_monk import C5MonkMixin
from game_c5_warlock import C5WarlockMixin
from game_c5_scrolls import C5ScrollMixin
from game_epic_boons import EpicBoonMixin
from game_c5_tier4 import C5Tier4Mixin


from game_botanical_quiet_movement import QuietMovementGameMixin


from game_botanical_support_flight import BotanicalSupportFlightMixin
from game_smoking_bay import SmokingBayCombatMixin


class GameSession(
    QuietMovementGameMixin, BotanicalSupportFlightMixin, BotanicalSupportActionMixin,
    BotanicalSceneRuntimeMixin, BotanicalFireballVolumeMixin, AuthoredObjectAttackMixin,
    MonsterWebMixin, WaveBMixin, WaveCMixin, WaveDMixin, WaveD2Mixin, W4UtilityMixin,
    C5L3Mixin, C5L3RemainingMixin, C5L4L6Mixin, C5L6To12ClassMixin,
    C5SpeciesMixin, C5MonkMixin, C5WarlockMixin, C5ScrollMixin, EpicBoonMixin, C5Tier4Mixin, SmokingBayCombatMixin, _GameSessionBase,
):
    """Object/native owners precede the existing actual apply/HP/queue methods."""
    pass
