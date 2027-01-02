"""W4 Batch D — Social, Mind & Messaging (6 SRD 5.2 spells).

Canonical rules: Spell Descriptions (Animal Messenger p. 108, Detect Thoughts
p. 123, Enthrall p. 128, Illusory Script p. 142, Message pp. 148–149, Zone of
Truth p. 175), Spellcasting → Rituals (p. 104), and Wizard → Ritual Adept
(p. 78), rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

from los import has_los, occluder_cells
from models import Unit
from srd.w4_divination import compass_direction

W4_BATCH_D_SPELLS: frozenset[str] = frozenset({
    "message",
    "illusory_script",
    "detect_thoughts",
    "enthrall",
    "zone_of_truth",
    "animal_messenger",
})

# SRD 5.2 Ritual tags for Batch D:
# - Illusory Script (p. 142): 1 minute or Ritual
# - Animal Messenger (p. 108): Action or Ritual
# (Message is a cantrip; Detect Thoughts, Enthrall, and Zone of Truth are NOT Rituals.)
W4_BATCH_D_RITUALS: frozenset[str] = frozenset({
    "illusory_script",
    "animal_messenger",
})

# Durations in 6-second rounds.
ONE_MINUTE_ROUNDS = 10            # Detect Thoughts / Enthrall (1 min Conc)
TEN_MINUTES_ROUNDS = 100          # Zone of Truth (10 min, no Conc)
TWENTY_FOUR_HOURS_ROUNDS = 14_400 # Animal Messenger base (24 hr; +48 hr/slot >2)
FORTY_EIGHT_HOURS_ROUNDS = 28_800 # Animal Messenger upcast increment
TEN_DAYS_ROUNDS = 144_000         # Illusory Script (10 days)

# Consumed material cost (SRD 5.2 p. 142: ink worth 10+ GP, consumed).
ILLUSORY_SCRIPT_COST_GP = 10

# Truthful combat disabled reasons (accepted D2 contract).
MESSAGE_COMBAT_REASON = "Cast outside combat to whisper quiet messages."
ILLUSORY_SCRIPT_COMBAT_REASON = "1-minute casting time; cast outside combat."
DETECT_THOUGHTS_EMPTY_REASON = "No thinking creatures knowing a language within 30 ft."
ENTHRALL_COMBAT_REASON = "Creatures you are fighting automatically succeed on Enthrall."
ZONE_OF_TRUTH_COMBAT_REASON = "Cast outside combat to compel truthful answers."
ANIMAL_MESSENGER_COMBAT_REASON = "Cast outside combat to dispatch a Tiny Beast courier."

# Creature types that lack language/telepathy by default in Detect Thoughts (p. 123).
NON_THINKING_CREATURE_TYPES: frozenset[str] = frozenset({
    "beast",
    "construct",
    "ooze",
    "plant",
})

# Curated Message whisper templates (SRD 5.2 pp. 148–149).
MESSAGE_TEMPLATES: tuple[tuple[str, str, str], ...] = (
    (
        "quiet_signal",
        "Quiet Ready Signal",
        "Hold position and stay quiet — move on my mark.",
    ),
    (
        "scout_report",
        "Whispered Scout Report",
        "Path ahead looks tense; watch the shadows and keep steel ready.",
    ),
    (
        "reassure",
        "Quiet Reassurance",
        "Keep your nerve and stay low — we are here to help.",
    ),
    (
        "warning",
        "Hushed Warning",
        "Do not look over — someone nearby may be listening.",
    ),
)

# Curated Illusory Script styles (SRD 5.2 p. 142 — 10 days, consumes 10 gp ink).
ILLUSORY_SCRIPT_STYLES: tuple[tuple[str, str, str], ...] = (
    (
        "cipher_note",
        "Unintelligible Arcane Script (conceals party notes)",
        "To outsiders the parchment looks like an unintelligible magical script; to the party it reads clearly.",
    ),
    (
        "cover_ledger",
        "Innocent Ledger Cover (disguises sensitive orders)",
        "To outsiders the page reads as a routine grain-and-timber tally; to the party it carries your real notes.",
    ),
    (
        "safe_conduct",
        "Sealed Safe-Conduct Cover (disguises a rendezvous map)",
        "To outsiders the sheet reads as a dull merchant receipt; to the party it shows your true instructions.",
    ),
)

# Curated Animal Messenger ≤25-word dispatches (SRD 5.2 p. 108).
ANIMAL_MESSENGER_DISPATCHES: tuple[tuple[str, str, str], ...] = (
    (
        "send_aid",
        "Request Aid / Watchful Eye",
        "Friends need help — hold steady and keep the road watched until we return.",
    ),
    (
        "all_clear",
        "Report Progress",
        "We are still standing and pressing deeper — expect word again before dusk.",
    ),
    (
        "warn_danger",
        "Warn of Trouble Ahead",
        "Stay clear of the dark work nearby; armed trouble is moving along this path.",
    ),
    (
        "rendezvous",
        "Set Meeting Point",
        "Wait by the main threshold — we will meet you there as soon as we finish here.",
    ),
)

# Grounded surface & deep thought impressions for authored Mill & Hollowbeck NPCs.
# Strictly reflects existing adventure facts — adds no new clues, rules, or rewards.
NPC_THOUGHT_PROFILES: dict[str, dict[str, str | int]] = {
    "actor.wren": {
        "wis": 11,
        "cha": 10,
        "surface": (
            "Wren's surface thoughts cling to the cold mill stones and worry over what "
            "happened below in the flooded dark."
        ),
        "deep": (
            "Beneath the tremor, Wren is torn between relief at seeing armed strangers "
            "and dread of whatever still waits in the wheel pit."
        ),
    },
    "actor.bettan": {
        "wis": 11,
        "cha": 11,
        "surface": (
            "Bettan's mind is fixed on the empty mugs, quiet hearth, and the folk who "
            "have gone missing from Hollowbeck."
        ),
        "deep": (
            "She keeps a steady face behind the taproom counter, weighing whether outsiders "
            "can truly bring the missing villagers home."
        ),
    },
    "actor.kellow": {
        "wis": 10,
        "cha": 9,
        "surface": (
            "Odd Kellow's thoughts dart restlessly over old hillside paths and whispers "
            "about the mine works."
        ),
        "deep": (
            "Beneath his rambling manner sits genuine unease — he hates the dark hills "
            "after sundown and hopes someone braver deals with it."
        ),
    },
    "actor.wat": {
        "wis": 10,
        "cha": 10,
        "surface": (
            "Wat Gorney broods over his mug, muttering inwardly about lost work and "
            "trouble creeping down from the ridge."
        ),
        "deep": (
            "He is angry and frightened in equal measure, eager to see the village quiet "
            "again without sticking his own neck out."
        ),
    },
    "actor.ilve": {
        "wis": 13,
        "cha": 12,
        "surface": (
            "Sister Ilve's thoughts turn in quiet prayer for the village dead and the "
            "living souls still unaccounted for."
        ),
        "deep": (
            "She bears a heavy sense of duty over the disturbed graves and worries how "
            "far the shadow over Hollowbeck reaches."
        ),
    },
    "actor.hallam": {
        "wis": 11,
        "cha": 10,
        "surface": (
            "Hallam Vetch's thoughts hammer on one single dread — getting his kin Tam "
            "back safely."
        ),
        "deep": (
            "Beneath his smith's grit, grief and impatience eat at him; he would march "
            "up the hill alone if he thought it would save Tam."
        ),
    },
    "actor.tam": {
        "wis": 10,
        "cha": 10,
        "surface": (
            "Tam Vetch is shivering in the pen, counting footsteps and hoping someone "
            "from Hollowbeck finds the mine."
        ),
        "deep": (
            "Fear of the guards competes with stubborn hope that Hallam has not given up "
            "searching."
        ),
    },
    "actor.sela": {
        "wis": 10,
        "cha": 10,
        "surface": (
            "Sela Corry's mind races between the barred pen door and keeping the other "
            "captives calm."
        ),
        "deep": (
            "Exhausted but alert, Sela watches the passage for any chance to bolt if the "
            "guard is distracted."
        ),
    },
    "actor.ned": {
        "wis": 10,
        "cha": 9,
        "surface": (
            "Ned is hunched against the damp stone, wishing only to be out of the dark "
            "mine."
        ),
        "deep": (
            "He is worn down and terrified of drawing the guard's attention."
        ),
    },
    "actor.hessian": {
        "wis": 10,
        "cha": 10,
        "surface": (
            "The Southlander sits in bruised silence, nursing sore ribs and eyeing the lock."
        ),
        "deep": (
            "Quiet resentment simmers beneath fatigue — they want out the moment the way "
            "is clear."
        ),
    },
    "actor.pen_guard": {
        "wis": 10,
        "cha": 10,
        "surface": (
            "The pen guard is bored, irritated by the damp cold, and wondering whether "
            "coin or trouble is coming down the drift."
        ),
        "deep": (
            "Loyalty to Vale is thin compared to self-preservation — a fat purse or a "
            "badly stacked fight would quickly test their nerve."
        ),
    },
    "actor.vale": {
        "wis": 12,
        "cha": 12,
        "surface": (
            "Corrin Vale's thoughts circle tightly around the Grey Sphere, the dig floor, "
            "and keeping control of the chamber."
        ),
        "deep": (
            "Cold ambition outweighs any concern for the villagers; Vale weighs whether "
            "parley or sudden force serves the work better."
        ),
    },
}


def is_detect_thoughts_active(unit: Unit) -> bool:
    return (
        "detect_thoughts" in unit.conditions
        or unit.concentrating_ability == "detect_thoughts"
        or any(e.get("spell") == "detect_thoughts" for e in unit.status_sources)
    )


def is_enthrall_active(unit: Unit) -> bool:
    return (
        "enthrall" in unit.conditions
        or unit.concentrating_ability == "enthrall"
        or any(e.get("spell") == "enthrall" for e in unit.status_sources)
    )


def unit_knows_language_for_thoughts(unit: Unit) -> bool:
    """Detect Thoughts (p. 123): senses creatures that know languages or are telepathic."""
    from srd.w4_wards import effective_creature_type

    if unit.controller == "scenery" or unit.dead or unit.hp <= 0:
        return False
    ctype = effective_creature_type(unit)
    if ctype in NON_THINKING_CREATURE_TYPES:
        return False
    return getattr(unit, "intelligence", 10) >= 4


def _combat_surface_thought(unit: Unit) -> str:
    """Grounded tactical surface thought reflecting existing live unit state."""
    if "frightened" in unit.conditions:
        return "panicked and looking for a way back"
    if "charmed" in unit.conditions:
        return "unsettled and hesitant to strike"
    if unit.hp <= max(1, unit.hp_max // 2):
        return "wounded and looking for an opening or cover"
    if unit.concentrating_ability:
        sp = unit.concentrating_ability.replace("_", " ").title()
        return f"focused on holding {sp}"
    return "sizing up the nearest target to press the attack"


def combat_thinking_findings(game, caster: Unit) -> list[str]:
    """Detect Thoughts (p. 123): Sense Thoughts & surface thoughts within 30 ft (6 sq)."""
    origin = (caster.position.x, caster.position.y)
    blockers = occluder_cells(
        (u for u in game.units.values() if u.controller == "scenery"),
        caster.id,
        "",
    )
    findings: list[str] = []
    for unit in sorted(game.units.values(), key=lambda u: u.id):
        if unit.id == caster.id or not unit_knows_language_for_thoughts(unit):
            continue
        pos = (unit.position.x, unit.position.y)
        dist_sq = max(abs(pos[0] - origin[0]), abs(pos[1] - origin[1]))
        if dist_sq > 6:
            continue
        if pos != origin and not has_los(origin, pos, blockers):
            continue
        dist_ft = dist_sq * 5
        direction = compass_direction(pos[0] - origin[0], pos[1] - origin[1])
        from srd.epic_boons import blindsight_range_squares, has_truesight_to
        unseen = (
            unit.controller != caster.controller
            and ("invisible" in unit.conditions or "hidden" in unit.conditions)
            and "see_invisibility" not in caster.conditions
            and not has_truesight_to(caster, unit)
            and dist_sq > blindsight_range_squares(caster)
        )
        if unseen:
            findings.append(
                f"Unseen thinking creature {dist_ft} ft {direction} at ({pos[0]}, {pos[1]})"
            )
        elif unit.controller != caster.controller:
            findings.append(
                f"{unit.name} ({dist_ft} ft {direction}): {_combat_surface_thought(unit)}"
            )
        else:
            findings.append(f"Ally {unit.name} ({dist_ft} ft {direction}): alert and ready")
    return findings


def install(catalog: dict, cls) -> None:
    """Register all 6 W4 Batch D social, mind & messaging spells."""
    catalog["message"] = cls(
        id="message",
        label="Message",
        kind="cantrip",
        cost="action",
        slot_level=0,
        concentration=False,
        duration_rounds=1,
        range_feet=120,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="message",
        delivery="sound",
        description=(
            "Action. 120 ft (S, M — non-Verbal). Whisper a quiet message that only the "
            "target hears, allowing a whispered reply; blocked by Silence, stone, metal, "
            "lead, or 3 ft of wood."
        ),
        requires_los=False,
    )
    catalog["illusory_script"] = cls(
        id="illusory_script",
        label="Illusory Script",
        kind="spell",
        cost="action",
        slot_level=1,
        concentration=False,
        duration_rounds=TEN_DAYS_ROUNDS,
        range_feet=5,
        touch=True,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="illusory_script",
        delivery="buff",
        description=(
            "1 minute or Ritual (S, M — non-Verbal; consumes 10 gp ink). Imbue writing "
            "for 10 days so only designated readers see the true text while outsiders see "
            "an unintelligible script or cover text (radiates Illusion to Detect Magic)."
        ),
        requires_los=False,
    )
    catalog["detect_thoughts"] = cls(
        id="detect_thoughts",
        label="Detect Thoughts",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=ONE_MINUTE_ROUNDS,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="detect_thoughts",
        delivery="buff",
        save_ability="WIS",
        description=(
            "Action. Concentration, up to 1 minute. Sense thinking creatures knowing a "
            "language within 30 ft (including Invisible or Hidden foes), read surface "
            "thoughts, or Probe Deeper in exploration (Wisdom save; ends on success)."
        ),
        requires_los=False,
    )
    catalog["enthrall"] = cls(
        id="enthrall",
        label="Enthrall",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=True,
        duration_rounds=ONE_MINUTE_ROUNDS,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="enthrall",
        delivery="sound",
        save_ability="WIS",
        description=(
            "Action. 60 ft. Concentration, up to 1 minute. Distract non-hostile listeners "
            "(Wisdom save; fighting creatures auto-succeed): failed targets take -10 to "
            "Perception and Passive Perception, aiding Stealth and Sleight of Hand."
        ),
        requires_los=False,
    )
    catalog["zone_of_truth"] = cls(
        id="zone_of_truth",
        label="Zone of Truth",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=TEN_MINUTES_ROUNDS,
        range_feet=60,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="zone_of_truth",
        delivery="buff",
        save_ability="CHA",
        description=(
            "Action. 60 ft (15-ft-radius Sphere, 10 minutes, no Concentration). Creatures "
            "make a Charisma save; you know who passes or fails. Failed targets cannot "
            "speak a deliberate lie, granting Advantage on Insight checks."
        ),
        requires_los=False,
    )
    catalog["animal_messenger"] = cls(
        id="animal_messenger",
        label="Animal Messenger",
        kind="spell",
        cost="action",
        slot_level=2,
        concentration=False,
        duration_rounds=TWENTY_FOUR_HOURS_ROUNDS,
        range_feet=30,
        touch=False,
        max_targets=1,
        target_filter="self",
        multi_confirm=False,
        icon="animal_messenger",
        delivery="sound",
        save_ability="CHA",
        description=(
            "Action or Ritual. 30 ft. A Tiny CR 0 Beast makes a Charisma save or carries "
            "a message (≤25 words) to a visited location for 24 hours (+48 hours per slot "
            "above 2nd)."
        ),
        requires_los=False,
    )
