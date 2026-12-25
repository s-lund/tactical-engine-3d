"""W4 Batch C — Wards, Locks & Arcane Security (4 SRD 5.2 spells).

Canonical rules: Spell Descriptions (Alarm p. 107, Arcane Lock p. 110,
Arcanist's Magic Aura pp. 110–111, Magic Mouth p. 146), Knock (p. 143),
Spellcasting → Rituals (p. 104), and Wizard → Ritual Adept (p. 78),
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from models import Unit

W4_BATCH_C_SPELLS: frozenset[str] = frozenset({
    "alarm",
    "arcane_lock",
    "arcanists_magic_aura",
    "magic_mouth",
})

# SRD 5.2 Ritual tags for Batch C:
# - Alarm (p. 107): 1 minute or Ritual
# - Magic Mouth (p. 146): 1 minute or Ritual
# (Arcane Lock and Arcanist's Magic Aura are NOT Rituals.)
W4_BATCH_C_RITUALS: frozenset[str] = frozenset({
    "alarm",
    "magic_mouth",
})

# Durations in 6-second rounds.
EIGHT_HOURS_ROUNDS = 4_800       # Alarm (8 hours)
TWENTY_FOUR_HOURS_ROUNDS = 14_400  # Arcanist's Magic Aura (24 hours)
KNOCK_SUPPRESS_ROUNDS = 100      # Knock suppresses Arcane Lock for 10 minutes (p. 143)

# Consumed material costs (SRD 5.2 p. 110, p. 146).
ARCANE_LOCK_COST_GP = 25
MAGIC_MOUTH_COST_GP = 10

# Truthful combat disabled reasons (accepted C2/C3 contract).
ALARM_COMBAT_REASON = "1-minute casting time; cast outside combat."
ARCANE_LOCK_COMBAT_REASON = "No doors or containers to lock in this fight."
MAGIC_MOUTH_COMBAT_REASON = "1-minute casting time; cast outside combat."

# Curated Mask (Creature) types for Arcanist's Magic Aura (SRD 5.2 p. 111).
MASK_CREATURE_TYPES: tuple[tuple[str, str], ...] = (
    ("fey", "Fey (wards vs Humanoid-only spells)"),
    ("celestial", "Celestial (wards vs Humanoid-only spells)"),
    ("construct", "Construct (wards vs Humanoid-only spells)"),
    ("beast", "Beast (natural creature mask)"),
    ("undead", "Undead (registers as Undead to magic)"),
    ("fiend", "Fiend (registers as Fiend to magic)"),
    ("humanoid", "Humanoid (humanoid creature mask)"),
)

# False Aura (Object) modes for Arcanist's Magic Aura (SRD 5.2 p. 111).
FALSE_AURA_CHOICES: tuple[tuple[str, str], ...] = (
    ("nonmagical", "Appear nonmagical (hide aura from Detect Magic)"),
    ("abjuration", "False aura: Abjuration"),
    ("conjuration", "False aura: Conjuration"),
    ("divination", "False aura: Divination"),
    ("enchantment", "False aura: Enchantment"),
    ("evocation", "False aura: Evocation"),
    ("illusion", "False aura: Illusion"),
    ("necromancy", "False aura: Necromancy"),
    ("transmutation", "False aura: Transmutation"),
)

# Curated Magic Mouth trigger/message templates (<=25 words per SRD 5.2 p. 146).
MAGIC_MOUTH_TEMPLATES: tuple[tuple[str, str, str, str], ...] = (
    (
        "intruder_alert",
        "Intruder Warning",
        "when any creature approaches within 30 ft",
        "Halt! Intruders at the threshold — turn back at once or face the watch!",
    ),
    (
        "rendezvous_note",
        "Rendezvous Note",
        "when the party returns within 30 ft",
        "We swept ahead through this passage — watch the footing and follow our marks.",
    ),
    (
        "decoy_voice",
        "Decoy Guard Call",
        "when footsteps enter within 30 ft",
        "Stay sharp, lads — relief is coming down the stair right behind us!",
    ),
    (
        "seal_prompt",
        "Warded Seal Prompt",
        "when anyone approaches the warded threshold",
        "Speak the appointed pass-phrase within five paces, or leave this passage undisturbed.",
    ),
)


def masked_creature_type(unit: Unit) -> str | None:
    """Return the active Arcanist's Magic Aura Mask creature type if set on unit, else None."""
    for eff in unit.status_sources:
        if eff.get("spell") == "arcanists_magic_aura" and eff.get("mode") == "mask":
            mt = str(eff.get("masked_type") or "").strip().lower()
            if mt:
                return mt
    return None


def effective_creature_type(unit: Unit) -> str:
    """Arcanist's Magic Aura (p. 111): spells & magical effects treat target as masked type."""
    masked = masked_creature_type(unit)
    if masked:
        return masked
    return (getattr(unit, "creature_type", None) or "humanoid").strip().lower()


def is_magic_aura_active(unit: Unit) -> bool:
    return (
        "arcanists_magic_aura" in unit.conditions
        or any(e.get("spell") == "arcanists_magic_aura" for e in unit.status_sources)
    )


def mask_choices_for(target: Unit) -> list[tuple[str, str]]:
    """SRD 5.2 p. 111: Choose a creature type OTHER than the target's actual type."""
    actual = (target.creature_type or "humanoid").strip().lower()
    return [(key, label) for key, label in MASK_CREATURE_TYPES if key != actual]


def install(catalog: dict, cls) -> None:
    """Register all 4 W4 Batch C wards/locks/arcane-security spells."""
    catalog["alarm"] = cls(
        id="alarm",
        label="Alarm",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=EIGHT_HOURS_ROUNDS,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="alarm",
        delivery="buff",
        description=(
            "1 minute or Ritual. Ward a door, window, or 20-ft Cube for 8 hours "
            "(Mental ping within 1 mile or Audible handbell within 60 ft); alerts "
            "the party and prevents Surprise in the warded room."
        ),
        requires_los=False,
    )
    catalog["arcane_lock"] = cls(
        id="arcane_lock",
        label="Arcane Lock",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=0,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="arcane_lock",
        delivery="buff",
        description=(
            "Action. Touch a closed door, gate, or container (consumes 25 gp gold dust) "
            "to magically lock it Until dispelled; nonmagical unlocking fails, designated "
            "allies pass freely, and Knock suppresses the ward for 10 minutes."
        ),
        requires_los=False,
    )
    catalog["arcanists_magic_aura"] = cls(
        id="arcanists_magic_aura",
        label="Arcanist’s Magic Aura",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=TWENTY_FOUR_HOURS_ROUNDS,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="ally_or_self",
        multi_confirm=False,
        icon="arcanists_magic_aura",
        delivery="buff",
        description=(
            "Action. Touch a willing creature (Mask: spells & magical effects treat it as "
            "another creature type for 24 hours) or an object in exploration (False Aura: "
            "hide or forge its magical school for Detect Magic)."
        ),
        requires_los=False,
    )
    catalog["magic_mouth"] = cls(
        id="magic_mouth",
        label="Magic Mouth",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=0,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="magic_mouth",
        delivery="buff",
        description=(
            "1 minute or Ritual. Implant a spoken message (≤25 words) into an object "
            "(consumes 10 gp jade dust) with a 30-ft visual/audible trigger, either "
            "one-time or repeating Until dispelled."
        ),
        requires_los=False,
    )
