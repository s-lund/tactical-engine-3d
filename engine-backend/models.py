from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StrictBool, StrictInt, field_validator, model_serializer, model_validator
from pydantic.json_schema import SkipJsonSchema

from adventure.road_memory import PartyRoadProgress
from fast_copy import FastCopyModel


Facing = Literal["S", "SW", "W", "NW", "N", "NE", "E", "SE"]
UnitKind = Literal[
    "elf_mage",
    "mage",
    "fighter",
    "human_male_fighter_two_handed_sword",
    "dwarf_paladin",
    "barbarian",
    "cleric",
    "human_female_cleric",
    "monk",
    "bard",
    "sorcerer",
    "woodland_druid",
    "elf_rogue",
    "ranger",
    "skeleton",
    "goblin_shaman",
    "goblin_spear",
    "goblin_club_shield",
    "scavenger_dog",
    "scavenger_dog_lean",
    "scavenger_dog_brindle",
    "river_bandit",
    "bandit_short_sword",
    "kessel",
    "wren",
    "miller_corpse",
    "zombie",
    "ghoul",
    "specter",
    "wight",
    "wraith",
    "darkheart_wraith",
    "coven_warlock",
    "awakened_tree_natural",
    "giant_spider_natural",
    "troll",
    "ochre_jelly",
    "black_pudding",
    "hydra",
    "autarch_elana",
    "kinkaris",
    "king_suduk",
    "orc_warrior",
    "giant_crab",
    "reef_crab_matriarch",
    "vasan_berserker",
    "vasan_huscarl",
    "water_elemental",
    "dragon_turtle",
    "giant_sea_serpent",
    "crystalline_skeleton",
    "azure_king",
    "sapphire_enchantress",
    "centaur_trooper",
    "hippogriff",
    "griffon",
    "roc",
    "red_dragon",
    "wyvern",
    "chimera",
    "manticore",
    "gargoyle",
    "wizard_of_the_isle",
    "cee_three",
    "naomi",
    "dryad",
    "black_dragon",
    "earth_elemental",
    "hobgoblin_warlord",
    "kobold_warrior",
    "nixie",
    "lake_king",
    "giant_boar",
    "hill_giant",
    "weretiger",
    "shelleater_chief",
    "fire_elemental",
    "giant_constrictor_snake",
    "salamander",
    "pixie_sprite",
    "treant",
    "cursed_ghost",
    "giant_ant",
    "stone_golem",
    "honorable_assassin",
    "flesh_golem",
    "vault_mimic",
    "vampire_spawn",
    "clay_golem",
    "monster_web",
    "authored_object",
    "burial_skeleton",
    "rat_swarm",
    "cultist",
    "cultist_fanatic",
    "npc_tam",
    "npc_sela",
    "npc_ned",
    "npc_hessian",
    "wild_shape_wolf",
    "wild_shape_rat",
    "wild_shape_black_bear",
    "familiar_owl",
    "otherworldly_steed",
    "draconic_spirit",
    "unseen_servant",
    "spiritual_weapon",
    "hanging_lantern",
    "grain_sacks",
    "round_shrub",
    "thorny_hedge",
    "dead_scrub",
    "mossy_cobble",
    "cracked_menhir",
    "huge_boulder",
    "oak_tree",
    "birch_tree",
    "pine_tree",
]

_PORTRAIT_ID_RE = re.compile(r'^[a-z][a-z0-9_]{0,63}$')


def _checked_portrait(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not _PORTRAIT_ID_RE.match(value):
        raise ValueError('Portrait id must be lowercase letters, digits, or underscores.')
    return value


# Kept out of the published schema: the browser client maps kind -> portrait,
# and its generated types stay as they are.
StoredPortrait = SkipJsonSchema[Annotated[str | None, AfterValidator(_checked_portrait)]]
SessionMode = Literal["sandbox", "explore", "combat"]
Controller = Literal["player", "ai", "scenery"]
Side = Literal["player", "enemy"]
# defended = ambushed, zone in map center. attacking/stumble = zone on an edge.
# approach is the strategic-map side the party enters from (ignored when defended).
EncounterKind = Literal["defended", "attacking", "stumble"]
Cardinal = Literal["N", "S", "E", "W"]
CombatOutcome = Literal["hit", "miss"]
AttackKind = Literal["melee", "ranged_spell", "ranged_weapon"]
CreatureSize = Literal["tiny", "small", "medium", "large", "huge", "gargantuan"]
ProjectileStyle = Literal["orb", "missile"]
CombatDelivery = Literal["melee", "projectile", "column", "heal", "buff", "sound"]
ImpactStyle = Literal["column", "heal", "buff", "sound"]
CombatLogKind = Literal[
    "attack",
    "spell",
    "damage",
    "heal",
    "save",
    "buff",
    "sneak",
    "downed",
    "end_turn",
    "check",
]
SpellcastingAbility = Literal["", "intelligence", "wisdom", "charisma"]


class Vec2(BaseModel):
    x: int
    y: int


class Vec3(BaseModel):
    x: int
    y: int
    z: int = 0


class FlightMoveTarget(BaseModel):
    """A desired physical foot height; the server determines the legal mode."""
    model_config = ConfigDict(extra='forbid', strict=True)
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    height_feet: int = Field(ge=0)

    @field_validator('height_feet')
    @classmethod
    def measured_height(cls, value):
        if value % 5:
            raise ValueError('Choose a measured five-foot height.')
        return value


class FlightMoveView(FlightMoveTarget):
    movement_mode: Literal['ground', 'flight']
    cost: float = Field(ge=0, allow_inf_nan=False)


class UnitEffectView(BaseModel):
    """Live buff or mark the HUD can list without reading the combat log."""

    id: str
    label: str
    detail: str = ""
    remaining_rounds: int | None = None
    icon: str | None = None
    color: str | None = None


class ImplicitEffectView(BaseModel):
    """On-hit extra that currently applies if this attack connects.

    First wire: Sneak Attack. Mace Sap is not live.
    """

    id: str
    label: str
    detail: str | None = None


class SpellSelection(BaseModel):
    """Persisted choices, separate from demo grants. SRD class Spellcasting; NOTICE."""

    cantrips: list[str] = Field(default_factory=list)
    prepared: list[str] = Field(default_factory=list)
    spellbook: list[str] = Field(default_factory=list)
    savant: list[str] = Field(default_factory=list)
    land: list[str] = Field(default_factory=list)
    warrior_cantrips: list[str] = Field(default_factory=list)


MagicInitiateList = Literal["cleric", "druid", "wizard"]
MagicInitiateAbility = Literal["intelligence", "wisdom", "charisma"]


class MagicInitiateGrant(BaseModel):
    """Feats → Origin Feats → Magic Initiate, rules/SRD_CC_v5.2.pdf; see NOTICE."""

    model_config = ConfigDict(extra="forbid")

    spell_list: MagicInitiateList
    ability: MagicInitiateAbility
    cantrips: list[str] = Field(min_length=2, max_length=2)
    level_1_spell: str


class SpellOptionView(BaseModel):
    id: str
    label: str
    level: int
    description: str
    limitation: str | None = None


class MagicInitiateListCatalog(BaseModel):
    spell_list: MagicInitiateList
    label: str
    default_ability: MagicInitiateAbility
    abilities: list[MagicInitiateAbility] = Field(
        default_factory=lambda: ["intelligence", "wisdom", "charisma"]
    )
    cantrips: list[SpellOptionView] = Field(default_factory=list)
    level_1_spells: list[SpellOptionView] = Field(default_factory=list)
    recommended: MagicInitiateGrant


class SpellChoiceView(BaseModel):
    unit_id: str = ""
    name: str = ""
    class_id: str
    level: int = 1
    revision: int = 0
    context: str = "creation"
    cantrip_count: int = 0
    prepare_count: int = 0
    spellbook_count: int = 0
    savant_count: int = 0
    savant_options: list[str] = Field(default_factory=list)
    land_options: list[str] = Field(default_factory=list)
    warrior_options: list[str] = Field(default_factory=list)
    always_prepared: list[str] = Field(default_factory=list)
    always_prepared_options: list[SpellOptionView] = Field(default_factory=list)
    land_spells: dict[str, list[SpellOptionView]] = Field(default_factory=dict)
    options: list[SpellOptionView] = Field(default_factory=list)
    recommended: SpellSelection = Field(default_factory=SpellSelection)
    current: SpellSelection | None = None
    rules: str = ""
    editable_fields: list[str] = Field(default_factory=lambda: ['cantrips', 'prepared', 'spellbook'])


class MeasuredAreaOrigin(BaseModel):
    """Actual measured cast source; no default room or detached permission."""
    model_config = {'extra': 'forbid', 'strict': True, 'frozen': True,
                    'revalidate_instances': 'always', 'allow_inf_nan': False}
    location: str = Field(min_length=1)
    encounter_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')


class AreaEffect(BaseModel):
    id: str
    ability_id: str
    source_id: str
    origin: Vec2
    tiles: list[Vec2]
    slot_level: int
    triggered: dict[str, int] = Field(default_factory=dict)
    burning_tiles: dict[str, dict] = Field(default_factory=dict)
    meta: dict = Field(default_factory=dict)
    measured_source_origin: MeasuredAreaOrigin | None = None


class DroppedHeldItem(BaseModel):
    """Fear / Attack equipment, rules/SRD_CC_v5.2.pdf; actual owned item ID.

    This records a retrieval obligation, never another inventory quantity.
    The shared equipment consumer validates ownership and represented holding.
    """
    model_config = {'extra': 'forbid'}
    item_id: str = Field(min_length=1)
    held_slot: Literal['main_hand', 'off_hand', 'shield', 'light']
    position: Vec2 | None = None


# BM26a: the complete schema-five Unit additions. Later durable additions need
# a distinct explicit migration; complete snapshots must not default them away.
SCHEMA5_UNIT_DEFAULTS = {
    'spell_slots_3': 0, 'spell_slots_3_max': 0,
    'sorcerous_restoration_used': False, 'death_round': None,
    'death_cause': 'unknown', 'dropped_held_items': [],
    'flight_altitude_feet': 0, 'movement_mode': 'ground',
}

# C5 L6–L12: explicit schema-twelve Unit and CharacterRecord additions.
SCHEMA12_UNIT_DEFAULTS = {
    'spell_slots_4': 0, 'spell_slots_4_max': 0,
    'spell_slots_5': 0, 'spell_slots_5_max': 0,
    'spell_slots_6': 0, 'spell_slots_6_max': 0,
    'advancement_feats': {},
    'level_choices': {},
    'magical_discoveries': [],
}
SCHEMA12_RECORD_DEFAULTS = {
    'advancement_feats': {},
    'level_choices': {},
    'magical_discoveries': [],
}

# C5 L13–L20 (Tier 4): explicit schema-fourteen Unit spell slots (ranks 7–9).
SCHEMA14_UNIT_DEFAULTS = {
    'spell_slots_7': 0, 'spell_slots_7_max': 0,
    'spell_slots_8': 0, 'spell_slots_8_max': 0,
    'spell_slots_9': 0, 'spell_slots_9_max': 0,
}

# Schema 15: magic-item ItemStack instance custody, identification, attunement, charges & date found.
SCHEMA15_ITEM_STACK_DEFAULTS = {
    'instance_id': None,
    'identified': True,
    'attuned': False,
    'charges': None,
    'acquired_round': 0,
    'acquired_seq': 0,
}


class Unit(FastCopyModel):
    # Keep untouched legacy saves byte-compatible with their complete Unit shape.
    wild_shape_forms: list[str] | None = Field(default=None, exclude_if=lambda value: value is None)
    unlit_cells: set[tuple[int, int]] = Field(default_factory=set, exclude=True)
    carried_light: dict = Field(default_factory=dict)
    darkvision_feet: int = 0
    pending_command: dict = Field(default_factory=dict)
    command_turn: bool = False
    timed_condition_sources: dict[str, str] = Field(default_factory=dict)
    interaction_tools: bool = False
    moved_this_turn: bool = False
    steady_aim: bool = False
    aim_speed_locked: bool = False
    mastery_weapons: list[str] = Field(default_factory=list)
    mastery_rest_pending: bool = False
    free_hands: int = 1
    dragging: bool = False
    mastery_marks: list[dict] = Field(default_factory=list)
    mastery_used: list[str] = Field(default_factory=list)
    area_effects: list[AreaEffect] = Field(default_factory=list)
    obscured_cells: set[tuple[int, int]] = Field(default_factory=set, exclude=True)
    lightly_obscured_cells: set[tuple[int, int]] = Field(default_factory=set, exclude=True)
    terrain_cover: dict[str, str] = Field(default_factory=dict, exclude=True)
    id: str
    name: str
    kind: UnitKind
    portrait: StoredPortrait = Field(default=None, exclude_if=lambda value: value is None)
    controller: Controller
    # Authored object properties; no material/weight inference from sprite art.
    object_flammable: bool = False
    object_unsecured: bool = False
    object_magical: bool = False
    object_damageable: bool = False
    object_burning: bool = False
    position: Vec3
    facing: Facing = "S"
    movement_max: float = 6.0
    movement_remaining: float = 6.0
    hp_max: int = 10
    hp: int = 10
    # BM20: how far hp_max (the current maximum) is below normal after a drain
    # such as Life Drain; a Long Rest restores it (srd/drain.py).
    hp_max_reduction: int = Field(default=0, ge=0)
    # Legacy hitchance fields. Filled from the SRD sheet for old callers.
    melee_attack: int = 0
    melee_defense: int = 10
    melee_damage: int = 0
    strength: int = 10
    dexterity: int = 10
    constitution: int = 10
    intelligence: int = 10
    wisdom: int = 10
    charisma: int = 10
    proficiency_bonus: int = 2
    armor_class: int = 10
    armor_category: Literal['none', 'light', 'medium', 'heavy', 'unknown'] = 'unknown'
    speed_feet: int = 30
    size: CreatureSize = "medium"
    cover_degree: Literal['none', 'half', 'three_quarters', 'total'] | None = None
    action_available: bool = True
    recoverable_gear: list[str] = Field(default_factory=list)
    equipment_managed: bool = False
    offhand_profile: dict[str, object] = Field(default_factory=dict)
    bonus_available: bool = True
    reaction_available: bool = True
    attack_name: str = ""
    attack_kind: AttackKind = "melee"
    attack_bonus: int = 0
    damage_dice: int = 1
    damage_die: int = 6
    damage_modifier: int = 0
    damage_type: str = ""
    range_feet: int = 5
    projectile_asset: str | None = None
    projectile_style: ProjectileStyle | None = None
    class_level: int = 1
    level_four_feat: str = ''
    advancement_feats: dict[str, str] = Field(default_factory=dict)
    level_choices: dict[str, str] = Field(default_factory=dict)
    magical_discoveries: list[str] = Field(default_factory=list)
    lore_skills: list[str] = Field(default_factory=list)
    rogue_language: str = ""
    metamagic_choices: list[str] = Field(default_factory=list)
    hunters_prey: str = ''
    hunter_rest_pending: bool = False
    style_choice_level: int = 0
    draconic_hp_levels: int = 0
    hit_dice_spent: int = Field(default=0, ge=0)
    spell_selection: SpellSelection | None = None
    spell_selection_level: int = 1
    spell_rest_pending: bool = False
    spell_choice_revision: int = 0
    weapon_properties: list[str] = Field(default_factory=list)
    spellcasting_ability: SpellcastingAbility = ""
    spell_slots_1: int = 0
    spell_slots_1_max: int = 0
    spell_slots_2: int = 0
    spell_slots_2_max: int = 0
    # Cleric/Sorcerer Features L5, rules/SRD_CC_v5.2.pdf; see NOTICE.
    spell_slots_3: int = Field(default=0, strict=True, ge=0)
    spell_slots_3_max: int = Field(default=0, strict=True, ge=0)
    # Full/half caster spell slots L6–L12, rules/SRD_CC_v5.2.pdf; see NOTICE.
    spell_slots_4: int = Field(default=0, strict=True, ge=0)
    spell_slots_4_max: int = Field(default=0, strict=True, ge=0)
    spell_slots_5: int = Field(default=0, strict=True, ge=0)
    spell_slots_5_max: int = Field(default=0, strict=True, ge=0)
    spell_slots_6: int = Field(default=0, strict=True, ge=0)
    spell_slots_6_max: int = Field(default=0, strict=True, ge=0)
    # Full caster spell slots L13–L20 (ranks 7–9), rules/SRD_CC_v5.2.pdf; see NOTICE.
    spell_slots_7: int = Field(default=0, strict=True, ge=0)
    spell_slots_7_max: int = Field(default=0, strict=True, ge=0)
    spell_slots_8: int = Field(default=0, strict=True, ge=0)
    spell_slots_8_max: int = Field(default=0, strict=True, ge=0)
    spell_slots_9: int = Field(default=0, strict=True, ge=0)
    spell_slots_9_max: int = Field(default=0, strict=True, ge=0)
    sorcerous_restoration_used: StrictBool = False
    creature_type: str = "humanoid"
    metamagic_readied: str = ''
    metamagic_cast: dict = Field(default_factory=dict)
    spell_modifiers: dict[str, dict] = Field(default_factory=dict)
    timed_spell_modifiers: dict[str, dict] = Field(default_factory=dict)
    extended_concentration: bool = False
    sacred_weapon: dict = Field(default_factory=dict)
    equipped_weapon_id: str = ''
    carried_weapon_ids: list[str] = Field(default_factory=list)
    attacked_this_turn: list[str] = Field(default_factory=list)
    light_extra_ready: bool = False
    leveled_spell_this_turn: bool = False
    wild_shape_backup: dict[str, object] = Field(default_factory=dict)
    spiritual_weapon_x: int | None = None
    spiritual_weapon_y: int | None = None
    frightened_of: str = ""
    divine_order: str = ""
    concentrating_ability: str = ""
    concentration_rounds_left: int = 0
    concentration_target_ids: list[str] = Field(default_factory=list)
    guiding_bolt_advantage_sides: int = 0
    guiding_bolt_source_id: str = ""
    # Wizard / Fighter / Paladin / … class id. Empty → inferred from kind.
    class_kit: str = ""
    # Named loadout (sandbox_wizard, …). Empty → that class's sandbox default.
    loadout_id: str = ""
    # HUD ability ids. Empty until apply_sheet fills the loadout bar.
    granted_abilities: list[str] = Field(default_factory=list)
    fighting_style: str = ""
    subclass: str = ""
    # False: all Magic Missile darts hit one creature (sandbox). True: split.
    magic_missile_split: bool = False
    # Second Wind, Lay on Hands pool, Bardic uses, Innate Sorcery, Hunter's Mark free casts.
    feature_uses: dict[str, int] = Field(default_factory=dict)
    # Non-Concentration durations (Mage Armor, Innate Sorcery, Produce Flame, …).
    timed_conditions: dict[str, int] = Field(default_factory=dict)
    # Spell Descriptions / Conditions, rules/SRD_CC_v5.2.pdf. Independent sources.
    status_sources: list[dict] = Field(default_factory=list)
    managed_conditions: list[str] = Field(default_factory=list)
    condition_immunities: list[str] = Field(default_factory=list)
    save_advantages: list[str] = Field(default_factory=list)
    damage_resistances: list[str] = Field(default_factory=list)
    damage_immunities: list[str] = Field(default_factory=list)
    damage_vulnerabilities: list[str] = Field(default_factory=list)
    # Dropping to 0 Hit Points, rules/SRD_CC_v5.2.pdf; see NOTICE.
    death_successes: int = 0
    death_failures: int = 0
    stable: bool = False
    dead: bool = False
    death_round: int | None = Field(default=None, strict=True, ge=0)
    death_cause: Literal['unknown', 'combat', 'hp_max_zero', 'old_age'] = 'unknown'
    recovery_rounds: int = 0
    senses: list[str] = Field(default_factory=list)
    sleeps: bool = True
    dropped_weapon: bool = False
    dropped_weapon_at: Vec2 | None = None
    dropped_held_items: list[DroppedHeldItem] = Field(default_factory=list)
    # Structural defaults only. Live measured flight/hover remains a separately
    # reviewed consumer; this does not infer altitude from presentation hover_z.
    flight_altitude_feet: int = Field(default=0, strict=True, ge=0)
    movement_mode: Literal['ground', 'flight'] = 'ground'
    temp_hp: int = 0
    last_weapon_hit_id: str = ""
    primal_order: str = ""
    # Snapshot-only. Filled in GameSession.to_state from live buffs.
    effects: list[UnitEffectView] = Field(default_factory=list)
    # Origin is min-x/min-y. huge_boulder and oak_tree are 2×2; birch/pine are 1×1.
    footprint_w: int = Field(default=1, ge=1, le=8)
    footprint_h: int = Field(default=1, ge=1, le=8)
    surrendered: bool = False
    submerged: bool = False  # Backend-owned water presentation; not a new condition.
    extra_action: bool = False
    conditions: list[str] = Field(default_factory=list)
    bystander: bool = False
    hover_z: int = 0
    skills: list[str] = Field(default_factory=list)
    expertise_skills: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    origin_feat: str = ""
    stealth_dc: int | None = None
    revealed_to: list[str] = Field(default_factory=list)
    concealed: bool = False
    guidance_skill: str = ""
    # Arena-only identities, rebuilt with every arena and never persisted: the
    # exact SRD stat block of a v2 district creature (srd/monsters.py), and a
    # hero's species for rules that name one (Ghoul Claw spares elves).
    stat_block: str = Field(default="", exclude=True)
    species_id: str = Field(default="", exclude=True)

    @field_validator("status_sources", mode="before")
    @classmethod
    def validate_fear_sources(cls, rows):
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict) and row.get("spell") == "fear":
                    from game_c5_fear import FearSource
                    FearSource.model_validate(row)
        return rows

    def occupied_cells(self) -> list[tuple[int, int]]:
        ox, oy = self.position.x, self.position.y
        return [
            (ox + dx, oy + dy)
            for dy in range(self.footprint_h)
            for dx in range(self.footprint_w)
        ]

    @property
    def last_weapon_hit_critical(self) -> bool:
        """Combat-only flag stored in feature_uses so Unit schema matches SCHEMA5_UNIT_DEFAULTS."""
        return bool(self.feature_uses.get("last_weapon_hit_critical", 0))

    @last_weapon_hit_critical.setter
    def last_weapon_hit_critical(self, value: bool) -> None:
        if value:
            self.feature_uses["last_weapon_hit_critical"] = 1
        else:
            self.feature_uses.pop("last_weapon_hit_critical", None)

    @property
    def familiar_state(self) -> dict[str, object]:
        """Durable familiar metadata stored in spell_modifiers so Unit.model_fields stays closed."""
        raw = self.spell_modifiers.get("familiar_state")
        return dict(raw) if isinstance(raw, dict) else {}

    @familiar_state.setter
    def familiar_state(self, value: dict[str, object]) -> None:
        if value:
            self.spell_modifiers["familiar_state"] = dict(value)
        else:
            self.spell_modifiers.pop("familiar_state", None)

    @property
    def summon_owner_id(self) -> str:
        """Summon owner id stored in spell_modifiers so Unit.model_fields stays closed."""
        meta = self.spell_modifiers.get("summon_meta")
        return str(meta.get("owner_id", "")) if isinstance(meta, dict) else ""

    @summon_owner_id.setter
    def summon_owner_id(self, value: str) -> None:
        meta = dict(self.spell_modifiers.get("summon_meta", {}))
        if value:
            meta["owner_id"] = str(value)
        else:
            meta.pop("owner_id", None)
        if meta:
            self.spell_modifiers["summon_meta"] = meta
        else:
            self.spell_modifiers.pop("summon_meta", None)

    @property
    def summon_kind(self) -> str:
        """Summon kind ('familiar' | 'unseen_servant') stored in spell_modifiers."""
        meta = self.spell_modifiers.get("summon_meta")
        return str(meta.get("kind", "")) if isinstance(meta, dict) else ""

    @summon_kind.setter
    def summon_kind(self, value: str) -> None:
        meta = dict(self.spell_modifiers.get("summon_meta", {}))
        if value:
            meta["kind"] = str(value)
        else:
            meta.pop("kind", None)
        if meta:
            self.spell_modifiers["summon_meta"] = meta
        else:
            self.spell_modifiers.pop("summon_meta", None)


class MovePlayback(BaseModel):
    """Backend-owned walk the visualizer must play. Path includes the start tile."""

    kind: Literal["move"] = "move"
    id: int
    unit_id: str
    path: list[Vec2]
    facings: list[Facing]
    cancellable: bool = False
    companions: dict[str, list[Vec2]] = Field(default_factory=dict)
    altitudes_feet: list[StrictInt] | None = None
    height_cancel_required: bool = False

    @model_validator(mode='after')
    def aligned_heights(self):
        if self.altitudes_feet is not None and (len(self.altitudes_feet) != len(self.path)
                or any(n < 0 or n % 5 for n in self.altitudes_feet)):
            raise ValueError('Measured playback heights must match every path point.')
        return self


class MeasuredEffectPoint(Vec2):
    height_feet: StrictInt = Field(ge=0)


class ProjectileSpec(BaseModel):
    """Backend-owned flight the visualizer interpolates. Not game state."""

    style: ProjectileStyle = "orb"
    asset: str = "mage_bolt"
    origin: Vec2
    target: Vec2
    facing: Facing
    miss_end: Vec2
    origin_height_feet: StrictInt = Field(default=0, ge=0)
    target_height_feet: StrictInt = Field(default=0, ge=0)
    miss_end_height_feet: StrictInt = Field(default=0, ge=0)


def weapon_projectile_asset(unit: Unit) -> str:
    """Resolve bow/crossbow missile sheets without altering frozen sheet/equipment defaults."""
    asset = unit.projectile_asset or "mage_bolt"
    if (unit.projectile_style or "orb") == "missile" and asset == "mage_bolt":
        label = f"{unit.attack_name or ''} {unit.equipped_weapon_id or ''}".lower()
        if "crossbow" in label:
            return "crossbow_bolt"
        if "bow" in label:
            return "arrow"
    return asset


class ImpactSpec(BaseModel):
    """Backend-owned impact beat. Visualizer must not invent a second lerp."""

    style: ImpactStyle = "column"
    asset: str = ""
    origin: Vec2
    target: Vec2
    tiles: list[Vec2] = Field(default_factory=list)
    origin_height_feet: StrictInt = Field(default=0, ge=0)
    target_height_feet: StrictInt = Field(default=0, ge=0)
    points: list[MeasuredEffectPoint] | None = None


class CombatTargetResult(BaseModel):
    """Presentation-only per-target combat outcome for AoE and single-target VFX/numbers."""

    unit_id: str
    damage: int = 0
    heal: int = 0
    damage_type: str = ""
    outcome: CombatOutcome = "hit"
    critical: bool = False
    save_success: bool | None = None
    downed: bool = False


class CombatPlayback(BaseModel):
    """Resolved combat the visualizer must play. HP is already applied."""

    kind: Literal["combat"] = "combat"
    id: int
    attacker_id: str
    defender_id: str
    attacker_facing: Facing
    defender_facing: Facing
    outcome: CombatOutcome
    damage: int
    damage_type: str = ""
    cancellable: bool = False
    delivery: CombatDelivery = "melee"
    projectile: ProjectileSpec | None = None
    impact: ImpactSpec | None = None
    d20: int | None = None
    d20_total: int | None = None
    target_ac: int | None = None
    disadvantage: bool = False
    advantage: bool = False
    critical: bool = False
    attack_name: str = ""
    ability_id: str = ""
    heal: int = 0
    save_ability: str | None = None
    save_dc: int | None = None
    save_success: bool | None = None
    target_ids: list[str] = Field(default_factory=list)
    target_results: list[CombatTargetResult] = Field(default_factory=list)
    defender_origin: Vec2 | None = None  # Already-resolved forced displacement.
    defender_origin_height_feet: StrictInt | None = Field(default=None, ge=0)


class CombatLogEntry(BaseModel):
    """Backend-owned combat line. HUD paints `text`; never raw unit ids."""

    seq: int
    kind: CombatLogKind
    actor: str
    text: str
    target: str | None = None
    d20: int | None = None
    d20_other: int | None = None
    attack_bonus: int | None = None
    d20_total: int | None = None
    target_ac: int | None = None
    advantage: bool = False
    disadvantage: bool = False
    disadvantage_reason: str | None = None
    hit: bool | None = None
    critical: bool | None = None
    damage: int | None = None
    damage_faces: list[int] = Field(default_factory=list)
    sneak_applied: bool | None = None
    sneak_dice: int | None = None
    sneak_faces: list[int] = Field(default_factory=list)
    sneak_reason: str | None = None
    attack_name: str | None = None
    heal: int | None = None
    save_ability: str | None = None
    save_dc: int | None = None
    save_success: bool | None = None
    bless_d4: int | None = None


Playback = Annotated[
    MovePlayback | CombatPlayback,
    Field(discriminator="kind"),
]


class AttackableUnit(BaseModel):
    unit_id: str
    hit_chance: int
    attack_bonus: int = 0
    target_ac: int = 10
    attack_name: str = ""
    advantage: bool = False
    disadvantage: bool = False
    selected: bool = False
    save_dc: int | None = None
    save_ability: str | None = None
    save_fail_chance: int | None = None
    save_half_on_success: bool = False
    cover_degree: Literal["none", "half", "three_quarters", "total"] = "none"
    cover_bonus: int = 0
    damage_formula: str = ""
    damage_type: str = ""
    damage_min: int | None = None
    damage_max: int | None = None
    heal_formula: str = ""
    heal_min: int | None = None
    heal_max: int | None = None
    damage_trait: Literal["none", "resistant", "vulnerable", "immune"] = "none"
    sneak_applied: bool = False
    sneak_formula: str = ""
    implicit_effects: list[ImplicitEffectView] = Field(default_factory=list)


class CombatActionView(BaseModel):
    """One thing the selected hero can spend on the action bar. Ids are machine keys."""

    id: str
    group: Literal["attack", "dash", "dodge", "disengage", "hide", "search", "spell", "escape"]
    label: str
    enabled: bool = True
    reason: str | None = None
    detail: str | None = None
    icon: str | None = None
    description: str | None = None
    target_filter: str | None = None
    # Presentation metadata from the existing ability catalog, independent of dispatch group.
    category: Literal["spell", "ability"] | None = None
    spell_level: int | None = None
    cost: str | None = None


class MoveInfoView(BaseModel):
    """Informational Move group. Walking is still click-a-tile; this is not a mode."""

    remaining: float
    maximum: float
    label: str


class WorldExitView(BaseModel):
    to: str
    name: str
    via: str
    blocked: bool
    blocked_by: str | None = None


class WorldActionView(BaseModel):
    id: str
    label: str
    verb: str
    enabled: bool = True
    reason: str | None = None


class DialogueOptionView(BaseModel):
    id: str
    label: str
    enabled: bool = True
    reason: str | None = None


class WandView(BaseModel):
    charges: int
    bearer_id: str | None = None
    bearer_name: str | None = None
    actions: list[WorldActionView] = Field(default_factory=list)


class DialogueView(BaseModel):
    node_id: str
    speaker: str
    speaker_name: str
    intent: str
    text: str
    options: list[DialogueOptionView] = Field(default_factory=list)


class InventoryItemView(BaseModel):
    id: str
    name: str
    type: str
    qty: int = 1


class StashItem(BaseModel):
    """One portable consumable, never a stack. Ownership is an engine policy."""

    id: str
    name: str
    type: Literal["consumable", "potion", "scroll"] = "consumable"


class StashView(BaseModel):
    character_id: str
    name: str
    items: list[StashItem] = Field(default_factory=list)
    capacity: int = 4
    actions: list[WorldActionView] = Field(default_factory=list)


class QuestObjectiveView(BaseModel):
    id: str
    summary: str
    done: bool
    optional: bool = False


class QuestView(BaseModel):
    id: str
    hook: str
    title: str = ""
    objectives: list[QuestObjectiveView]
    complete: bool = False
    failed: bool = False


class SiteMapNodeView(BaseModel):
    id: str
    name: str
    col: int
    row: int
    water: str
    current: bool = False
    visited: bool = False
    cleared: bool = False
    art: str = ""
    x: float = 50
    y: float = 50
    level: str = "Ground"
    travel_action: str | None = None
    travel_reason: str | None = None
    mapped: bool = False
    art_source: Literal["exterior", "interior", "unknown"] = "exterior"
    art_x: float = 50
    art_y: float = 50
    art_width: float = 28
    art_height: float = 28


class SiteMapEdgeView(BaseModel):
    a: str
    b: str
    blocked: bool = False
    via: list[tuple[float, float]] = Field(default_factory=list)


class SiteMapRevealView(BaseModel):
    x: float
    y: float
    width: float
    height: float


class SiteMapView(BaseModel):
    """Backend graph, travel permissions and illustrated-site presentation."""

    art: str = ""
    title: str = "Site"
    perspective: str = "Bird’s-eye view"
    reveals: list[SiteMapRevealView] = Field(default_factory=list)

    nodes: list[SiteMapNodeView]
    edges: list[SiteMapEdgeView]
    cols: int
    rows: int


class WorldPromptView(BaseModel):
    """Backend-owned two-step exploration choice prompt (Cancel spends nothing)."""
    id: str
    title: str
    description: str
    options: list[WorldActionView] = Field(default_factory=list)
    cancel_action_id: str = "spell-prompt:cancel"


class NpcReactionView(BaseModel):
    witness_id: str
    witness_name: str
    alert_level: Literal["unaware", "wary", "alerted", "hostile"] = "unaware"
    refused_dialogue: bool = False
    note: str | None = None


class WorldView(BaseModel):
    dark_without_light: bool = False
    equipment: list[dict[str, object]] = Field(default_factory=list)
    loot_sources: list[dict[str, object]] = Field(default_factory=list)
    adventure_id: str
    title: str
    location_id: str
    location_name: str
    description: str
    water_depth: str
    # Backend-owned illustration id (e.g. mill_floor). Visualizer paints it in
    # explore only. Ready for a later mill_floor_aftermath swap.
    location_art: str
    # Derived from the IR exit graph. Visualizer paints a schematic.
    site_map: SiteMapView | None = None
    # Older history only. The latest batch is log_new, not a second copy here.
    log: list[str] = Field(default_factory=list)
    # Lines added by the last action that wrote to the log. Empty on init
    # (the quest hook is already history). Visualizer paints this prominently.
    log_new: list[str] = Field(default_factory=list)
    # Backend-owned heading for the current log_new batch. Null/empty: hide
    # the badge. Never invent "Just now" in a client.
    log_new_heading: str | None = None
    exits: list[WorldExitView] = Field(default_factory=list)
    actions: list[WorldActionView] = Field(default_factory=list)
    inventory: list[InventoryItemView] = Field(default_factory=list)
    wand: WandView | None = None
    stashes: list[StashView] = Field(default_factory=list)
    currency: int = 0
    currency_label: str = "Silver"
    currency_display: str | None = None
    flags: list[str] = Field(default_factory=list)
    quests: list[QuestView] = Field(default_factory=list)
    dialogue: DialogueView | None = None
    utility_prompt: WorldPromptView | None = None
    reactions: list[NpcReactionView] = Field(default_factory=list)
    # Backend-owned readable still key (mill_ledger / burial_ledger). Visualizer
    # paints the page; copy stays in document_text.
    document_page: str | None = None
    document_text: str | None = None
    party_conditions: list[str] = Field(default_factory=list)
    encounter_id: str | None = None
    site_id: str | None = None
    clock_day: int | None = None
    party_xp: int = 0
    party_level: int = 1


class AdvancementChoice(BaseModel):
    id: str
    label: str
    count: int
    options: list[str]
    recommended: list[str]
    optional: bool = False
    requires_option: str | None = None


class LevelUpView(BaseModel):
    unit_id: str
    name: str
    class_id: str
    current_level: int
    target_level: int
    revision: int
    xp: int
    next_level_xp: int | None = None
    ready: bool = False
    can_confirm: bool = False
    reason: str | None = None
    gains: list[str] = Field(default_factory=list)
    spells: SpellChoiceView | None = None
    choices: list[AdvancementChoice] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class PartyMemberView(BaseModel):
    """HUD party-bar row. Backend owns roster and HP; visualizer maps kind → portrait."""

    id: str
    name: str
    kind: UnitKind
    portrait: StoredPortrait = Field(default=None, exclude_if=lambda value: value is None)
    hp: int
    hp_max: int
    hp_max_reduction: int = 0
    downed: bool = False
    action_available: bool | None = None
    bonus_available: bool | None = None


class InitiativeEntry(BaseModel):
    unit_id: str
    name: str
    controller: Controller
    count: int
    rolls: list[int]
    surprised: bool
    downed: bool
    inactive: bool


class DecisionOption(BaseModel):
    id: str
    label: str
    target_id: str | None = None
    target: Vec2 | None = None


class HealingAllocation(BaseModel):
    unit_id: str
    name: str
    maximum: int
    recommended: int


class PendingDecisionView(BaseModel):
    icon: str | None = None
    id: int
    unit_id: str
    trigger_unit_id: str | None = None
    label: str
    detail: str
    options: list[DecisionOption] = Field(default_factory=list)
    allocations: list[HealingAllocation] = Field(default_factory=list)
    pool: int = 0


class ReachableRouteView(BaseModel):
    """Backend-owned exact shortest route to a reachable tile. Presentation only."""

    cost: float
    path: list[Vec2] = Field(default_factory=list)


class DeathSaveCallout(BaseModel):
    """Presentation-only summary of a turn-start Death Saving Throw."""

    seq: int
    unit_id: str
    unit_name: str
    outcome: Literal[
        "success",
        "failure",
        "critical_failure",
        "stable",
        "died",
        "revived",
        "stable_tick",
        "blocked",
    ]
    roll: int | None = None
    successes: int = 0
    failures: int = 0
    text: str = ""


class AcceptDefeatOffer(BaseModel):
    """Backend-owned concession prompt offered in adventure combat while all heroes are at 0 HP."""

    label: str
    confirmation: str


class SceneryPlacement(BaseModel):
    """Optional art anchor. Never a source of occupancy, cover or interactions."""

    feature_id: str
    family: Literal[
        "grain_sacks", "headstone", "crate", "workbench", "spoil", "ramp", "rock_face",
        "iron_door", "chain_wall", "barrel", "bedding", "shelf",
    ]
    tile: Vec2
    facing: Cardinal
    anchor: Literal["unit", "edge", "rim", "deck"]
    cover_tile: Vec2 | None = None
    support: Literal["floor"] = "floor"
    unit_id: str | None = None


class GameState(BaseModel):
    scenery_placements: list[SceneryPlacement] = Field(default_factory=list)
    bright_light_tiles: list[Vec2] = Field(default_factory=list)
    dim_light_tiles: list[Vec2] = Field(default_factory=list)
    void_tiles: list[Vec2] = Field(default_factory=list)
    visible_tiles: list[Vec2] | None = None
    discovered_tiles: list[Vec2] = Field(default_factory=list)
    areas: list[AreaEffect] = Field(default_factory=list)
    pending_decision: PendingDecisionView | None = None
    state_revision: int = 0
    session_instance: str | None = None
    playback_epoch: str | None = None
    width: int
    height: int
    units: list[Unit]
    party: list[PartyMemberView] = Field(default_factory=list)
    selected_unit_id: str | None = None
    reachable_tiles: list[Vec2] = Field(default_factory=list)
    reachable_routes: dict[str, ReachableRouteView] = Field(default_factory=dict)
    difficult_tiles: list[Vec2] = Field(default_factory=list)
    arena_biome: str = ""
    underwater: bool = False
    underwater_depth_feet: int = 0
    flight_moves: list[FlightMoveView] = Field(default_factory=list)
    foot_heights_feet: dict[str, StrictInt] = Field(default_factory=dict)
    support_heights_feet: dict[str, StrictInt] = Field(default_factory=dict)
    strike_tiles: list[Vec2] = Field(default_factory=list)
    attackable_unit_ids: list[AttackableUnit] = Field(default_factory=list)
    attack_cost: float | None = None
    active_side: Side = "player"
    active_unit_id: str | None = None
    round_number: int = 0
    initiative_order: list[InitiativeEntry] = Field(default_factory=list)
    initiative_ties: list[list[str]] = Field(default_factory=list)
    encounter: EncounterKind = "attacking"
    approach: Cardinal = "S"
    deployment_tiles: list[Vec2] = Field(default_factory=list)
    show_deployment_zone: bool = True
    deployment_pending: bool = False
    deployment_targets: list[Vec2] = Field(default_factory=list)
    playback: Playback | None = None
    move_playback: MovePlayback | None = None
    mode: SessionMode = "sandbox"
    world: WorldView | None = None
    water_tiles: list[Vec2] = Field(default_factory=list)
    elevation_tiles: list[Vec2] = Field(default_factory=list)
    cover_tiles: list[Vec2] = Field(default_factory=list)
    move_info: MoveInfoView | None = None
    combat_actions: list[CombatActionView] = Field(default_factory=list)
    combat_log: list[CombatLogEntry] = Field(default_factory=list)
    ability_tiles: list[Vec2] = Field(default_factory=list)
    ability_points: list[MeasuredEffectPoint] = Field(default_factory=list)
    status_aim_height_feet: StrictInt | None = Field(default=None, ge=0)
    area_aim_tiles: list[Vec2] = Field(default_factory=list)
    area_target: Vec2 | None = None
    condition_choices: list[str] = Field(default_factory=list)
    cast_slot_choices: list[int] = Field(default_factory=list)
    cast_slot_level: int | None = None
    cast_target_limit: int = 1
    cast_requires_confirmation: bool = False
    armed_action_id: str | None = None
    selected_target_ids: list[str] = Field(default_factory=list)
    save_id: str | None = None
    can_save: bool = False
    scenario_id: str | None = None
    saved_party_id: str | None = None
    saved_party_name: str | None = None
    party_notice: str | None = None
    skill_choices: list[str] = Field(default_factory=list)
    spell_choices: list[SpellChoiceView] = Field(default_factory=list)
    advancement: list[LevelUpView] = Field(default_factory=list)
    accept_defeat: AcceptDefeatOffer | None = None
    auto_end_turn: bool = False
    death_save_callout: DeathSaveCallout | None = None


class SelectAction(BaseModel):
    type: Literal["select"] = "select"
    unit_id: str


class DeselectAction(BaseModel):
    type: Literal["deselect"] = "deselect"


class MoveAction(BaseModel):
    type: Literal["move"] = "move"
    unit_id: str
    target: Vec2


class AttackAction(BaseModel):
    type: Literal["attack"] = "attack"
    unit_id: str
    target_id: str
    attack_id: str | None = None


class FlightMoveAction(BaseModel):
    model_config = ConfigDict(extra='forbid')
    type: Literal['flight_move'] = 'flight_move'
    unit_id: str
    target: FlightMoveTarget


class FlightCancelAction(BaseModel):
    model_config = ConfigDict(extra='forbid')
    type: Literal['flight_cancel'] = 'flight_cancel'
    stop: FlightMoveTarget


class ArmAction(BaseModel):
    """Backend-owned targeting arm. action_id None disarms. Cancel = no spend."""

    type: Literal["arm"] = "arm"
    unit_id: str
    action_id: str | None = None


class CastAction(BaseModel):
    type: Literal["cast"] = "cast"
    unit_id: str
    ability_id: str
    target_id: str | None = None
    target: Vec2 | None = None
    target_height_feet: StrictInt | None = Field(default=None, ge=0)
    target_ids: list[str] | None = None
    confirm: bool = False
    skill: str | None = None
    condition: Literal["blinded", "deafened"] | None = None
    slot_level: Literal[1, 2, 3, 4, 5, 6, 7, 8, 9] | None = None

    @field_validator('slot_level', mode='before')
    @classmethod
    def paid_slot_is_integer(cls, value):
        if value is not None and type(value) is not int:
            raise ValueError('Spell slot level must be an integer.')
        return value
    effect_color: Literal['blue', 'green', 'violet'] | None = None

    @model_validator(mode='after')
    def measured_fireball_point(self):
        if self.target_height_feet is not None and (
                self.ability_id != 'fireball' or self.target is None):
            raise ValueError('Measured aim height requires an explicit Fireball point.')
        return self


class LevelUpAction(BaseModel):
    type: Literal["level_up"] = "level_up"
    unit_id: str
    target_level: int
    revision: int
    selection: SpellSelection | None = None
    choices: dict[str, list[str]] = Field(default_factory=dict)


class SpellChoicesAction(BaseModel):
    type: Literal["spell_choices"] = "spell_choices"
    unit_id: str
    revision: int
    selection: SpellSelection


class DashAction(BaseModel):
    type: Literal["dash"] = "dash"
    unit_id: str


class DodgeAction(BaseModel):
    type: Literal["dodge"] = "dodge"
    unit_id: str


class DisengageAction(BaseModel):
    type: Literal["disengage"] = "disengage"
    unit_id: str


class HideAction(BaseModel):
    type: Literal["hide"] = "hide"
    unit_id: str
    primal_knowledge: bool = False


class CunningHideAction(BaseModel):
    type: Literal["cunning_hide"] = "cunning_hide"
    unit_id: str


class SearchAction(BaseModel):
    type: Literal["search"] = "search"
    unit_id: str
    primal_knowledge: bool = False


class EndTurnAction(BaseModel):
    type: Literal["end_turn"] = "end_turn"


class SettleMoveAction(BaseModel):
    type: Literal["settle_move"] = "settle_move"


class SettleCombatAction(BaseModel):
    type: Literal["settle_combat"] = "settle_combat"


class CancelMoveAction(BaseModel):
    type: Literal["cancel_move"] = "cancel_move"
    stop: Vec2


class WorldDoAction(BaseModel):
    """Run a world-runtime verb the backend listed in `world.actions`."""

    type: Literal["world"] = "world"
    action_id: str


class EscapeAction(BaseModel):
    """Spend the Action on a contested check to break Restrained / drowning."""

    type: Literal["escape"] = "escape"
    unit_id: str


class DeployAction(BaseModel):
    type: Literal['deploy'] = 'deploy'
    unit_id: str
    target: Vec2


class ConfirmDeploymentAction(BaseModel):
    type: Literal['confirm_deployment'] = 'confirm_deployment'


class InitiativeOrderAction(BaseModel):
    type: Literal['initiative_order'] = 'initiative_order'
    unit_ids: list[str]


class DecideAction(BaseModel):
    type: Literal['decide'] = 'decide'
    decision_id: int
    option_id: str
    allocations: dict[str, StrictInt] = Field(default_factory=dict)


class AcceptDefeatAction(BaseModel):
    """Concede an all-down adventure fight and rewind to its precombat checkpoint."""

    type: Literal["accept_defeat"] = "accept_defeat"
    confirmed: bool = False


GameAction = Annotated[
    SelectAction
    | DeployAction
    | ConfirmDeploymentAction
    | InitiativeOrderAction
    | DecideAction
    | AcceptDefeatAction
    | DeselectAction
    | MoveAction
    | FlightMoveAction
    | FlightCancelAction
    | AttackAction
    | ArmAction
    | CastAction
    | SpellChoicesAction
    | LevelUpAction
    | DashAction
    | DodgeAction
    | DisengageAction
    | HideAction
    | CunningHideAction
    | SearchAction
    | EndTurnAction
    | SettleMoveAction
    | SettleCombatAction
    | CancelMoveAction
    | WorldDoAction
    | EscapeAction,
    Field(discriminator="type"),
]


class ActionRequest(BaseModel):
    action: GameAction


class ErrorResponse(BaseModel):
    detail: str


AbilityName = Literal[
    "strength",
    "dexterity",
    "constitution",
    "intelligence",
    "wisdom",
    "charisma",
]
ScoreMethod = Literal["class_array", "standard", "point_buy"]
BackgroundAsiMode = Literal["plus2_plus1", "plus1_all"]
EquipmentPackageId = Literal["A", "B", "C"]


class BackgroundAsi(BaseModel):
    """Character Creation → Adjust Ability Scores. rules/SRD_CC_v5.2.pdf."""

    mode: BackgroundAsiMode = "plus2_plus1"
    plus2: AbilityName | None = None
    plus1: AbilityName | None = None


class WeaponSet(BaseModel):
    main_hand: str | None = None
    off_hand: str | None = None


class EquippedGear(BaseModel):
    armor: str | None = None
    shield: bool = False
    weapon: str | None = None
    head: str | None = None
    neck: str | None = None
    cloak: str | None = None
    hands: str | None = None
    belt: str | None = None
    boots: str | None = None
    ring_left: str | None = None
    ring_right: str | None = None
    weapon_sets: list[WeaponSet] = Field(default_factory=list, max_length=2)
    active_set: Literal[0, 1] = 0


class ItemStack(BaseModel):
    id: str
    name: str
    qty: int = 1
    # Non-magical workmanship property (BM12 Dax quality: +1 to weapon attack
    # rolls or tool checks with that copy). Copies of different quality never merge.
    quality: Literal["dax"] | None = None
    # Schema 15: magic-item instance custody, identification, attunement, charges & date found.
    instance_id: str | None = None
    identified: bool = True
    attuned: bool = False
    charges: int | None = None
    acquired_round: int = 0
    acquired_seq: int = 0

    @model_validator(mode="after")
    def _validate_charges(self) -> "ItemStack":
        if self.id == "wand_magic_missiles":
            if self.charges is None:
                raise ValueError("wand_magic_missiles_requires_charges")
            if self.charges < 0 or self.charges > 7:
                raise ValueError("wand_magic_missiles_charges_out_of_range")
        elif self.charges is not None and self.charges < 0:
            raise ValueError("item_charges_must_be_non_negative")
        return self


class CharacterAppearanceUpdate(BaseModel):
    kind: UnitKind
    portrait: StoredPortrait = Field(default=None, exclude_if=lambda value: value is None)
    art_prompt: str | None = Field(default=None, max_length=4000)


LookName = Annotated[str, Field(pattern=r'^[a-z][a-z0-9_]{0,31}$')]
LookColour = Annotated[str, Field(pattern=r'^#[0-9a-f]{6}$')]
LookDial = Annotated[float, Field(ge=-1, le=1, allow_inf_nan=False)]


class HeroLook(BaseModel):
    """Body, face, hair and colours a player gave a hero (game-godot/scripts/hero_look.gd).

    Appearance only: no rule reads it. Which bodies, hair styles and sliders exist
    is the client's business, so names are checked for form and not against a list.
    `kind` stays the portrait, and the figure for clients that know no looks.
    """

    model_config = ConfigDict(extra='forbid')

    body: LookName
    face: LookName
    height: LookDial = 0
    build: LookDial = 0
    sliders: dict[LookName, LookDial] = Field(default_factory=dict, max_length=64)
    hair: LookName | None = None
    beard: LookName | None = None
    hair_colour: LookColour
    skin: LookColour
    eyes: LookColour
    # Species-specific optional appearance fields (omitted when None for legacy parity).
    markings: LookName | None = Field(default=None, exclude_if=lambda v: v is None)
    marking_colour: LookColour | None = Field(default=None, exclude_if=lambda v: v is None)
    tusks: LookName | None = Field(default=None, exclude_if=lambda v: v is None)
    horns: LookName | None = Field(default=None, exclude_if=lambda v: v is None)
    horn_colour: LookColour | None = Field(default=None, exclude_if=lambda v: v is None)
    eye_style: LookName | None = Field(default=None, exclude_if=lambda v: v is None)


def _checked_look(value: dict[str, object] | None) -> dict[str, object] | None:
    return None if value is None else HeroLook.model_validate(value).model_dump()


# Kept as plain data and left out of the published schema: the browser client does
# not know looks, and its generated types stay as they are.
StoredLook = SkipJsonSchema[Annotated[dict[str, object] | None, AfterValidator(_checked_look)]]


class CharacterDraft(BaseModel):
    rogue_language: str = ""
    mastery_weapons: list[str] | None = None
    appearance_kind: UnitKind | None = None
    art_prompt: str = Field(default='', max_length=4000)
    """POST body. Server fills id, kind, scores (class_array), HP."""

    name: str
    species_id: str
    lineage: str | None = None
    size: CreatureSize = "medium"
    background_id: str
    background_asi: BackgroundAsi = Field(default_factory=BackgroundAsi)
    origin_feat: str | None = None
    class_id: str
    score_method: ScoreMethod = "class_array"
    scores: dict[str, int] | None = None
    # UI class picks; None preserves the legacy complete-proficiency payload.
    class_skills: list[str] | None = None
    skills: list[str] = Field(default_factory=list)
    expertise_skills: list[str] = Field(default_factory=list)
    keen_senses_skill: str | None = None
    languages: list[str] = Field(default_factory=list)
    class_equipment: EquipmentPackageId = "A"
    background_equipment: EquipmentPackageId = "A"
    cantrips: list[str] = Field(default_factory=list)
    prepared: list[str] = Field(default_factory=list)
    spellbook: list[str] = Field(default_factory=list)
    granted_abilities: list[str] = Field(default_factory=list)
    loadout_id: str = ""
    divine_order: str = ""
    primal_order: str = ""
    fighting_style: str = ""
    subclass: str = ""
    magic_missile_split: bool = False
    magic_initiate: MagicInitiateGrant | None = None
    look: StoredLook = None
    portrait: StoredPortrait = Field(default=None, exclude_if=lambda value: value is None)


class CharacterRecord(FastCopyModel):
    wild_shape_forms: list[str] | None = Field(default=None, exclude_if=lambda value: value is None)
    light_state: dict = Field(default_factory=dict)
    mastery_weapons: list[str] = Field(default_factory=list)
    lore_skills: list[str] = Field(default_factory=list)
    rogue_language: str = ""
    metamagic_choices: list[str] = Field(default_factory=list)
    hunters_prey: str = ''
    hunter_rest_pending: bool = False
    style_choice_level: int = 0
    draconic_hp_levels: int = 0
    """Persistent hero. Backend owns stats; visualizer is a form."""

    schema_version: Literal[1] = 1
    art_prompt: str = Field(default='', max_length=4000)
    # Left out while there is none, so records without a look stay as they were.
    look: StoredLook = Field(default=None, exclude_if=lambda value: value is None)
    portrait: StoredPortrait = Field(default=None, exclude_if=lambda value: value is None)

    id: str
    name: str
    species_id: str
    lineage: str | None = None
    size: CreatureSize = "medium"
    background_id: str
    background_asi: BackgroundAsi = Field(default_factory=BackgroundAsi)
    origin_feat: str = ""
    class_id: str
    class_level: int = 1
    level_four_feat: str = ''
    advancement_feats: dict[str, str] = Field(default_factory=dict)
    level_choices: dict[str, str] = Field(default_factory=dict)
    magical_discoveries: list[str] = Field(default_factory=list)
    xp: int = Field(default=0, ge=0)
    spell_selection: SpellSelection | None = None
    spell_selection_level: int = 1
    score_method: ScoreMethod = "class_array"
    strength: int = 10
    dexterity: int = 10
    constitution: int = 10
    intelligence: int = 10
    wisdom: int = 10
    charisma: int = 10
    skills: list[str] = Field(default_factory=list)
    expertise_skills: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    keen_senses_skill: str | None = None
    languages: list[str] = Field(default_factory=list)
    kind: UnitKind = "fighter"
    loadout_id: str = ""
    granted_abilities: list[str] = Field(default_factory=list)
    divine_order: str = ""
    primal_order: str = ""
    fighting_style: str = ""
    subclass: str = ""
    magic_missile_split: bool = False
    familiar_state: dict[str, object] = Field(default_factory=dict)
    equipped: EquippedGear = Field(default_factory=EquippedGear)
    carried: list[ItemStack] = Field(default_factory=list)
    stash: list[StashItem] = Field(default_factory=list, max_length=4)
    gold_gp: int = 0
    hp_max: int = 1
    hp: int = 1
    # BM20: current maximum = hp_max; normal maximum = hp_max + hp_max_reduction
    # until a Long Rest (srd/drain.py).
    hp_max_reduction: int = Field(default=0, ge=0)
    magic_initiate: list[MagicInitiateGrant] = Field(default_factory=list)

    @model_serializer(mode="wrap")
    def _serialize_record(self, handler):
        data = handler(self)
        if isinstance(data, dict) and not self.magic_initiate:
            data.pop("magic_initiate", None)
        if isinstance(data, dict) and not self.familiar_state:
            data.pop("familiar_state", None)
        return data


class PartySlot(BaseModel):
    """Runtime party row. record is None for the hardcoded sandbox quartet."""

    id: str
    name: str
    kind: UnitKind
    class_id: str = ""
    record: CharacterRecord | None = None


class WorldSnapshot(BaseModel):
    equipment_state: dict[str, object] = Field(default_factory=dict)
    """Explore-only mill (or later adventure) checkpoint. No combat grid."""

    mode: SessionMode = "explore"
    location_id: str
    visited_locations: list[str] = Field(default_factory=list)
    map_known: dict[str, str] = Field(default_factory=dict)
    map_mapped: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)
    inventory: dict[str, int] = Field(default_factory=dict)
    stash_transfers: dict[str, int] = Field(default_factory=dict)
    item_types: dict[str, str] = Field(default_factory=dict)
    item_names: dict[str, str] = Field(default_factory=dict)
    currency: int = 0
    knowledge: list[str] = Field(default_factory=list)
    log: list[str] = Field(default_factory=list)
    log_new_start: int = 0
    log_new_heading: str | None = None
    dialogue_actor: str | None = None
    dialogue_node: str | None = None
    wren_shut: bool = False
    party_conditions: list[str] = Field(default_factory=list)
    party_hp: dict[str, tuple[int, int]] = Field(default_factory=dict)
    # Durable character state; arena placement/action economy is reset on entry.
    party_combatants: dict[str, Unit] = Field(default_factory=dict)
    # Encounter-qualified persistent effects on authored nonparty creatures.
    creature_spell_effects: dict[str, list[dict]] = Field(default_factory=dict)
    elapsed_rounds: int = 0
    last_rest_round: int | None = None
    short_rest_unit_ids: list[str] = Field(default_factory=list)
    clock_remainder_rounds: int = 0
    ground: dict[str, list[str]] = Field(default_factory=dict)
    opened: list[str] = Field(default_factory=list)
    revealed_containers: list[str] = Field(default_factory=list)
    searched: list[str] = Field(default_factory=list)
    open_obstacles: list[str] = Field(default_factory=list)
    cleared_encounters: list[str] = Field(default_factory=list)
    kessel_arena_entered: bool = False
    quest_rewarded: bool = False
    quest_failed: bool = False
    arena_water_depth: str | None = None
    clock_elapsed: int = 0
    clock_started: bool = False
    clues: list[str] = Field(default_factory=list)
    quest_accepted: bool = True
    party_xp: int = 0
    hero_xp: dict[str, int] | None = None
    xp_remainder: int = 0
    entry_earned_levels: dict[str, int] = Field(default_factory=dict)
    currency_remainder_cp: int = 0
    party_level: int = 1
    xp_awarded: list[str] = Field(default_factory=list)
    prisoners: dict[str, str] = Field(default_factory=dict)
    open_gates: list[str] = Field(default_factory=list)
    escort: list[str] = Field(default_factory=list)
    wand_charges: int = 0
    wand_bearer_id: str | None = None
    quest_states: dict[str, str] = Field(default_factory=dict)
    triggered_outcomes: list[str] = Field(default_factory=list)
    used_interactables: list[str] = Field(default_factory=list)
    reaction_state: dict[str, object] = Field(default_factory=dict)


class SavedParty(BaseModel):
    schema_version: Literal[2] = 2
    """Independent heroes and expedition supplies; never aliases the hero library."""
    id: str
    name: str
    members: list[CharacterRecord]
    combatants: dict[str, Unit] = Field(default_factory=dict)
    money_cp: int = Field(default=0, ge=0)
    inventory: dict[str, int] = Field(default_factory=dict)
    item_types: dict[str, str] = Field(default_factory=dict)
    item_names: dict[str, str] = Field(default_factory=dict)
    wand_charges: int = 0
    wand_bearer_id: str | None = None
    xp_remainder: int = 0
    elapsed_rounds: int = 0
    last_rest_round: int | None = None
    revision: int = 0
    active_save_id: str | None = None
    adventure_history: list[str] = Field(default_factory=list)
    road_progress: PartyRoadProgress | None = Field(default=None, exclude_if=lambda value: value is None)
    updated_at: str

    @model_validator(mode='before')
    @classmethod
    def upgrade_unit_bags(cls, value):
        from storage_records import migrate_json_unit_bags
        return migrate_json_unit_bags(value, kind='party')


class PartyCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    character_ids: list[str] = Field(min_length=1, max_length=4)


class PartyAdventureRequest(BaseModel):
    scenario_id: str
    revision: int


class PartyRenameRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    revision: int


class SaveRecord(BaseModel):
    schema_version: Literal[2] = 2
    id: str
    title: str
    scenario_id: str
    party_ids: list[str]
    party_names: list[str] = Field(default_factory=list)
    updated_at: str
    world: WorldSnapshot | None = None
    # Cumulative exports to personal stashes, independent of checkpoint rewind.
    stash_transfers: dict[str, int] = Field(default_factory=dict)
    party_id: str | None = None
    party_snapshot: SavedParty | None = None

    @model_validator(mode='before')
    @classmethod
    def upgrade_unit_bags(cls, value):
        from storage_records import migrate_json_unit_bags
        return migrate_json_unit_bags(value, kind='save')


class SaveSummary(BaseModel):
    id: str
    title: str
    scenario_id: str
    scenario_title: str
    party_names: list[str] = Field(default_factory=list)
    updated_at: str
    party_id: str | None = None
    party_name: str | None = None
    unavailable_reason: str | None = None


class ScenarioView(BaseModel):
    id: str
    title: str
    kind: Literal["adventure", "sandbox"]
    summary: str
    playable: bool = True


class GameStartRequest(BaseModel):
    scenario_id: str
    party_ids: list[str]


class CatalogChoice(BaseModel):
    id: str
    name: str
    selectable: bool = True
    reason: str | None = None


class SpeciesCatalog(BaseModel):
    id: str
    name: str
    speed_feet: int
    sizes: list[CreatureSize]
    darkvision_feet: int
    lineages: list[CatalogChoice] = Field(default_factory=list)
    ancestries: list[CatalogChoice] = Field(default_factory=list)
    ancestry_label: str = ""


class BackgroundCatalog(BaseModel):
    id: str
    name: str
    abilities: list[AbilityName]
    feat: str
    feat_name: str
    feat_wired: bool
    skills: list[str]
    tool: str
    tool_name: str
    equipment_a: list[str]
    equipment_a_names: list[str]
    equipment_b_gp: int = 50


class ClassCatalog(BaseModel):
    mastery_count: int = 0
    mastery_options: list[str] = Field(default_factory=list)
    mastery_recommended: list[str] = Field(default_factory=list)
    id: str
    name: str
    selectable: bool
    reason: str | None = None
    hit_die: int
    standard_array: list[int]
    suggested_scores: dict[str, int] = Field(default_factory=dict)
    skill_count: int
    skill_list: list[str]
    equipment_packages: list[EquipmentPackageId]
    equipment_details: list[dict[str, object]] = Field(default_factory=list)
    cantrip_count: int = 0
    prepare_count: int = 0
    live_cantrips: list[str] = Field(default_factory=list)
    live_prepared: list[str] = Field(default_factory=list)
    default_cantrips: list[str] = Field(default_factory=list)
    default_prepared: list[str] = Field(default_factory=list)
    default_spellbook: list[str] = Field(default_factory=list)
    spellbook_count: int = 0
    divine_orders: list[CatalogChoice] = Field(default_factory=list)
    primal_orders: list[CatalogChoice] = Field(default_factory=list)
    fighting_styles: list[CatalogChoice] = Field(default_factory=list)
    magic_missile_split: bool = False
    default_loadout_id: str = ""
    suggested_kind: UnitKind = "fighter"
    expertise_count: int = 0


class CharacterOptions(BaseModel):
    rogue_languages: list[str] = Field(default_factory=list)
    abilities: list[AbilityName]
    skills: list[str]
    keen_senses_skills: list[str] = Field(default_factory=list)
    score_methods: list[CatalogChoice]
    point_buy_points: int = 27
    point_buy_costs: dict[int, int]
    standard_array: list[int]
    languages: list[str]
    species: list[SpeciesCatalog]
    backgrounds: list[BackgroundCatalog]
    classes: list[ClassCatalog]
    magic_initiate_options: dict[str, MagicInitiateListCatalog] = Field(default_factory=dict)


class PartySlotView(BaseModel):
    id: str
    name: str
    kind: UnitKind
    class_id: str
    hp: int
    hp_max: int
