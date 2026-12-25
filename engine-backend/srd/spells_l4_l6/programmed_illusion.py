"""Spell Descriptions -> Programmed Illusion, rules/SRD_CC_v5.2.pdf, p. 156. See NOTICE."""
from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID = "programmed_illusion"
STUDY = "programmed_illusion_study"
DISPEL = "programmed_illusion_dispel"
FOLLOWUP_IDS = (STUDY, DISPEL)
DISPEL_DC = 16  # Dispel Magic: DC 10 plus this spell's level.
SPELL_SPEC = SpellSpec(
    SPELL_ID, "Programmed Illusion", 6, "illusion", 156, "Action", 120, "V, S, M (jade dust worth 25+ GP)",
    25, False, False, 0, None, "", "", "", True, "self",
)
CLASS_LIST_ENTRIES = {SPELL_ID: {'name': 'Programmed Illusion', 'level': 6, 'school': 'illusion', 'classes': ['bard', 'wizard']}}
EXPLORATION_IDS = ICON_IDS = (SPELL_ID,)


def install_abilities(abilities, definition):
    abilities[SPELL_ID] = definition(
        id=SPELL_ID, label="Programmed Illusion", kind="spell", cost="action", slot_level=6,
        concentration=False, duration_rounds=0, range_feet=120, touch=False,
        max_targets=0, target_filter="self", multi_confirm=False, icon=SPELL_ID,
        delivery="buff", requires_los=False,
        description="Set a sentinel here that sounds its horn at nearby footsteps. Obtain reusable jade dust during exploration.",
    )
    for key, label, kind, icon, description in (
        (STUDY, "Study the image", "class_feature", SPELL_ID,
         "Study action. Make an Investigation check to see through the performance."),
        (DISPEL, "Dispel the image", "spell", "dispel_magic",
         "Cast Dispel Magic on the programmed image within 120 feet. A slot below level 6 needs a "
         "DC 16 spellcasting ability check."),
    ):
        # The slot and components belong to Dispel Magic, so the control itself costs no slot.
        abilities[key] = definition(
            id=key, label=label, kind=kind, cost="action", slot_level=0, concentration=False,
            duration_rounds=0, range_feet=120 if key == DISPEL else 0, touch=False, max_targets=0,
            target_filter="self", multi_confirm=False, icon=icon, delivery="buff",
            requires_los=False, description=description,
        )

SCRIPTS = {
    "sentinel": "A bronze sentinel raises a horn and sounds three short blasts.",
    "bell": "A silver bell swings overhead. Its low toll shakes the air.",
}


def program(caster, here, script, trigger, *, dc):
    caster.spell_modifiers.setdefault(SPELL_ID, {})[here] = dict(
        script=script, trigger=trigger, dc=dc, start=None, seen=[],
        x=caster.position.x, y=caster.position.y)


def phase(image, now):
    start = image["start"]
    if start is None or now >= start + 110:
        return "ready"
    return "playing" if now < start + 10 else "dormant"


def activate(image, now):
    if phase(image, now) != "ready":
        return False
    image["start"] = now
    return True


def dispel_succeeds(rng, modifier, rank):
    """Spell Descriptions -> Dispel Magic. A level 6 slot ends this spell without a check."""
    return rank >= 6 or rng.randint(1, 20) + modifier >= DISPEL_DC
