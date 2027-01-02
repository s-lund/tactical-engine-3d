"""Named L1 class loadouts. Sandbox keeps one default per class.

Canonical PDF: rules/SRD_CC_v5.2.pdf.

How later character creation picks a variant (backend-owned, not React):

1. Set `Unit.class_kit` (wizard, druid, …).
2. Either set `loadout_id` to a registered `ClassLoadout`, or leave it empty
   for that class's sandbox default, then overlay fields.
3. Overlay any of: `granted_abilities` (HUD order; use `compose_bar`),
   `divine_order` / `primal_order`, `fighting_style`, `subclass`,
   `magic_missile_split`. Non-empty overlays survive `apply_sheet`.
4. Grant only ids that exist in `srd.abilities.ABILITIES`. `CLASS_SPECS`
   lists live vs unwired keys. Do not invent frontend-only kit state.

Sandbox / `?check=` heroes keep the `sandbox_*` loadouts. Unwired ids are
catalogued, not granted. This PDF ships one subclass per class (all L3).

This work includes material from the System Reference Document 5.2.1
(“SRD 5.2.1”) by Wizards of the Coast LLC. See repo-root NOTICE.
"""

from __future__ import annotations

from dataclasses import dataclass

from models import Unit


@dataclass(frozen=True, slots=True)
class ClassLoadout:
    """One valid L1 build. `bar` is HUD order for this named loadout."""

    id: str
    class_id: str
    bar: tuple[str, ...]
    cantrips: tuple[str, ...] = ()
    prepared: tuple[str, ...] = ()
    features: tuple[str, ...] = ()
    always_prepared: tuple[str, ...] = ()
    divine_order: str = ""
    primal_order: str = ""
    fighting_style: str = ""
    subclass: str = ""
    magic_missile_split: bool = False


@dataclass(frozen=True, slots=True)
class ClassChoiceSpec:
    """What character creation may pick. Live vs unwired is explicit."""

    class_id: str
    subclass_level: int
    l1_slots: int
    cantrip_count: int = 0
    prepare_count: int = 0
    divine_orders: tuple[str, ...] = ()
    primal_orders: tuple[str, ...] = ()
    fighting_style_level: int | None = None
    fighting_styles_live: tuple[str, ...] = ()
    fighting_styles_unwired: tuple[str, ...] = ()
    # Class options instead of a Fighting Style feat (Paladin Blessed Warrior,
    # Ranger Druidic Warrior). Unwired until those cantrips are granted.
    fighting_style_extras: tuple[str, ...] = ()
    subclasses_unwired: tuple[str, ...] = ()
    # Ability ids in ABILITIES but not on the sandbox bar.
    registered_not_on_sandbox_bar: tuple[str, ...] = ()
    # PDF L1 names with no AbilityDef yet. Do not grant.
    unwired_l1: tuple[str, ...] = ()


# Sandbox / ?check= defaults. Do not change these for tests.
SANDBOX_CLERIC = ClassLoadout(
    id="sandbox_cleric_protector",
    class_id="cleric",
    cantrips=("sacred_flame", "guidance", "thaumaturgy"),
    prepared=("bless", "cure_wounds", "guiding_bolt", "shield_of_faith"),
    features=(),
    divine_order="protector",
    bar=(
        "sacred_flame",
        "guidance",
        "thaumaturgy",
        "bless",
        "cure_wounds",
        "guiding_bolt",
        "shield_of_faith",
    ),
)

SANDBOX_WIZARD = ClassLoadout(
    id="sandbox_wizard",
    class_id="wizard",
    cantrips=("fire_bolt", "light", "mage_hand"),
    prepared=("mage_armor", "magic_missile", "sleep", "thunderwave"),
    features=("arcane_recovery",),
    magic_missile_split=False,
    bar=(
        "fire_bolt",
        "light",
        "mage_hand",
        "mage_armor",
        "magic_missile",
        "sleep",
        "thunderwave",
        "arcane_recovery",
    ),
)

SANDBOX_FIGHTER = ClassLoadout(
    id="sandbox_fighter_defense",
    class_id="fighter",
    features=("second_wind",),
    fighting_style="defense",
    bar=("second_wind",),
)

SANDBOX_ROGUE = ClassLoadout(
    id="sandbox_rogue",
    class_id="rogue",
    bar=(),
)

SANDBOX_SORCERER = ClassLoadout(
    id="sandbox_sorcerer",
    class_id="sorcerer",
    cantrips=("light", "prestidigitation", "shocking_grasp", "sorcerous_burst"),
    prepared=("burning_hands", "detect_magic"),
    features=("innate_sorcery",),
    bar=(
        "light",
        "prestidigitation",
        "shocking_grasp",
        "sorcerous_burst",
        "burning_hands",
        "detect_magic",
        "innate_sorcery",
    ),
)

SANDBOX_BARD = ClassLoadout(
    id="sandbox_bard",
    class_id="bard",
    cantrips=("dancing_lights", "vicious_mockery"),
    prepared=(
        "charm_person",
        "color_spray",
        "dissonant_whispers",
        "healing_word",
    ),
    features=("bardic_inspiration",),
    bar=(
        "dancing_lights",
        "vicious_mockery",
        "charm_person",
        "color_spray",
        "dissonant_whispers",
        "healing_word",
        "bardic_inspiration",
    ),
)

SANDBOX_PALADIN = ClassLoadout(
    id="sandbox_paladin",
    class_id="paladin",
    prepared=("heroism", "searing_smite"),
    features=("lay_on_hands",),
    bar=("lay_on_hands", "heroism", "searing_smite"),
)

SANDBOX_DRUID = ClassLoadout(
    id="sandbox_druid_warden",
    class_id="druid",
    cantrips=("druidcraft", "produce_flame"),
    prepared=(
        "animal_friendship",
        "cure_wounds",
        "faerie_fire",
        "thunderwave",
    ),
    always_prepared=("speak_with_animals",),
    features=(),
    primal_order="warden",
    bar=(
        "druidcraft",
        "produce_flame",
        "hurl_flame",
        "animal_friendship",
        "cure_wounds",
        "faerie_fire",
        "thunderwave",
        "speak_with_animals",
    ),
)

SANDBOX_RANGER = ClassLoadout(
    id="sandbox_ranger",
    class_id="ranger",
    prepared=("cure_wounds", "ensnaring_strike"),
    always_prepared=("hunters_mark",),
    bar=("hunters_mark", "cure_wounds", "ensnaring_strike"),
)

SANDBOX_BARBARIAN = ClassLoadout(
    id='sandbox_barbarian', class_id='barbarian',
    features=('rage', 'extend_rage'), bar=('rage', 'extend_rage'),
)

SANDBOX_MONK = ClassLoadout(
    id='sandbox_monk', class_id='monk',
    features=('martial_arts_strike',), bar=('martial_arts_strike',),
)

SANDBOX_WARLOCK = ClassLoadout(
    id='sandbox_warlock', class_id='warlock',
    cantrips=('eldritch_blast', 'prestidigitation'),
    prepared=('charm_person', 'hex'),
    features=(),
    bar=('eldritch_blast', 'prestidigitation', 'charm_person', 'hex'),
)

LOADOUTS: dict[str, ClassLoadout] = {
    item.id: item
    for item in (
        SANDBOX_CLERIC,
        SANDBOX_WIZARD,
        SANDBOX_FIGHTER,
        SANDBOX_ROGUE,
        SANDBOX_SORCERER,
        SANDBOX_BARD,
        SANDBOX_PALADIN,
        SANDBOX_DRUID,
        SANDBOX_RANGER,
        SANDBOX_BARBARIAN,
        SANDBOX_MONK,
        SANDBOX_WARLOCK,
    )
}

SANDBOX_BY_CLASS: dict[str, ClassLoadout] = {
    item.class_id: item for item in LOADOUTS.values()
}

# Classes → Features tables, rules/SRD_CC_v5.2.pdf.
# Subclass machine ids are placeholders for the creator; none are L1 here.
CLASS_SPECS: dict[str, ClassChoiceSpec] = {
    'barbarian': ClassChoiceSpec(class_id='barbarian', subclass_level=3,
        l1_slots=0, subclasses_unwired=(), unwired_l1=()),
    "cleric": ClassChoiceSpec(
        class_id="cleric",
        subclass_level=3,
        l1_slots=2,
        cantrip_count=3,
        prepare_count=4,
        divine_orders=("protector", "thaumaturge"),
        subclasses_unwired=(),
        registered_not_on_sandbox_bar=(),
        unwired_l1=(),
    ),
    "wizard": ClassChoiceSpec(
        class_id="wizard",
        subclass_level=3,
        l1_slots=2,
        cantrip_count=3,
        prepare_count=4,
        subclasses_unwired=(),
        registered_not_on_sandbox_bar=("detect_magic",),
        unwired_l1=(),
    ),
    "fighter": ClassChoiceSpec(
        class_id="fighter",
        subclass_level=3,
        l1_slots=0,
        fighting_style_level=1,
        fighting_styles_live=(
            "archery",
            "defense",
            "great_weapon_fighting",
            "two_weapon_fighting",
        ),
        fighting_styles_unwired=(),
        subclasses_unwired=(),
        unwired_l1=(),
    ),
    "rogue": ClassChoiceSpec(
        class_id="rogue",
        subclass_level=3,
        l1_slots=0,
        subclasses_unwired=(),
        unwired_l1=(),
    ),
    "sorcerer": ClassChoiceSpec(
        class_id="sorcerer",
        subclass_level=3,
        l1_slots=2,
        cantrip_count=4,
        prepare_count=2,
        subclasses_unwired=(),
        registered_not_on_sandbox_bar=("mage_armor", "magic_missile", "charm_person"),
        unwired_l1=(),
    ),
    "bard": ClassChoiceSpec(
        class_id="bard",
        subclass_level=3,
        l1_slots=2,
        cantrip_count=2,
        prepare_count=4,
        subclasses_unwired=(),
        registered_not_on_sandbox_bar=("cure_wounds", "detect_magic", "faerie_fire"),
        unwired_l1=(),
    ),
    "paladin": ClassChoiceSpec(
        class_id="paladin",
        subclass_level=3,
        l1_slots=2,
        prepare_count=2,
        fighting_style_level=2,
        fighting_styles_live=(
            "archery",
            "defense",
            "great_weapon_fighting",
            "two_weapon_fighting",
        ),
        fighting_styles_unwired=(),
        fighting_style_extras=("blessed_warrior",),
        subclasses_unwired=(),
        registered_not_on_sandbox_bar=("cure_wounds", "bless", "detect_magic"),
        unwired_l1=(),
    ),
    "druid": ClassChoiceSpec(
        class_id="druid",
        subclass_level=3,
        l1_slots=2,
        cantrip_count=2,
        prepare_count=4,
        primal_orders=("warden", "magician"),
        subclasses_unwired=(),
        registered_not_on_sandbox_bar=("healing_word", "detect_magic"),
        unwired_l1=(),
    ),
    "ranger": ClassChoiceSpec(
        class_id="ranger",
        subclass_level=3,
        l1_slots=2,
        prepare_count=2,
        fighting_style_level=2,
        fighting_styles_live=(
            "archery",
            "defense",
            "great_weapon_fighting",
            "two_weapon_fighting",
        ),
        fighting_styles_unwired=(),
        fighting_style_extras=("druidic_warrior",),
        subclasses_unwired=(),
        registered_not_on_sandbox_bar=("detect_magic",),
        unwired_l1=(),
    ),
    "monk": ClassChoiceSpec(
        class_id="monk",
        subclass_level=3,
        l1_slots=0,
        subclasses_unwired=(),
        unwired_l1=(),
    ),
    "warlock": ClassChoiceSpec(
        class_id="warlock",
        subclass_level=3,
        l1_slots=1,
        cantrip_count=2,
        prepare_count=2,
        subclasses_unwired=(),
        registered_not_on_sandbox_bar=("hellish_rebuke", "detect_magic"),
        unwired_l1=(),
    ),
}


def sandbox_loadout(class_id: str) -> ClassLoadout | None:
    return SANDBOX_BY_CLASS.get(class_id)


def register_loadout(loadout: ClassLoadout) -> None:
    """Add a named loadout for character creation. Does not replace sandbox defaults."""
    LOADOUTS[loadout.id] = loadout


def resolve_loadout(unit: Unit) -> ClassLoadout | None:
    if unit.loadout_id.strip() and unit.loadout_id in LOADOUTS:
        return LOADOUTS[unit.loadout_id]
    return SANDBOX_BY_CLASS.get(unit.class_kit)


def apply_loadout_choices(unit: Unit) -> None:
    """Fill empty choice fields from the named or sandbox loadout.

    Non-empty `granted_abilities`, orders, fighting style, subclass, and a
    True Magic Missile split flag are preserved so character creation can
    overlay a valid L1 option without rewriting combat.
    """
    loadout = resolve_loadout(unit)
    if loadout is None:
        return
    if not unit.granted_abilities:
        unit.granted_abilities = list(loadout.bar)
    if not unit.divine_order:
        unit.divine_order = loadout.divine_order
    if not unit.primal_order:
        unit.primal_order = loadout.primal_order
    if not unit.fighting_style:
        unit.fighting_style = loadout.fighting_style
    if not unit.subclass:
        unit.subclass = loadout.subclass
    if unit.magic_missile_split:
        pass
    else:
        unit.magic_missile_split = loadout.magic_missile_split
    if not unit.loadout_id.strip():
        unit.loadout_id = loadout.id
    apply_fighting_style_bonuses(unit)


def apply_fighting_style_bonuses(unit: Unit) -> None:
    """Feats → Fighting Style Feats, rules/SRD_CC_v5.2.pdf.

    Sheet AC is armor without a style. Defense adds +1. Archery, Great Weapon
    Fighting, and Two-Weapon Fighting are applied at attack resolve. Blessed
    Warrior / Druidic Warrior grant the recommended cantrips.
    """
    from srd.classes import kit_of_kind

    kit = kit_of_kind(unit.kind, unit.class_kit)
    spec = CLASS_SPECS.get(kit)
    if (
        spec is not None
        and spec.fighting_style_level is not None
        and unit.class_level < spec.fighting_style_level
    ):
        return
    style = unit.fighting_style
    if style == "defense":
        unit.armor_class += 1
        if unit.melee_defense:
            unit.melee_defense = unit.armor_class
        return
    if style == "blessed_warrior":
        for cantrip in ("guidance", "sacred_flame"):
            if cantrip not in unit.granted_abilities:
                unit.granted_abilities = [*unit.granted_abilities, cantrip]
        return
    if style == "druidic_warrior":
        for cantrip in ("guidance", "starry_wisp"):
            if cantrip not in unit.granted_abilities:
                unit.granted_abilities = [*unit.granted_abilities, cantrip]


def compose_bar(
    *,
    cantrips: tuple[str, ...] = (),
    extras: tuple[str, ...] = (),
    prepared: tuple[str, ...] = (),
    always_prepared: tuple[str, ...] = (),
    features: tuple[str, ...] = (),
) -> tuple[str, ...]:
    """HUD order for a future creator-built loadout. Dedupes, keeps first."""
    seen: list[str] = []
    for group in (cantrips, extras, prepared, always_prepared, features):
        for ability_id in group:
            if ability_id not in seen:
                seen.append(ability_id)
    return tuple(seen)
