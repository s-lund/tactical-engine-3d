"""SRD 5.2 Playable Spell Scrolls, Wizard Scroll Transcription & Scroll Scribing (L0–L6).

Canonical sources (rules/SRD_CC_v5.2.pdf; attribution in repo-root NOTICE):
- Magic Items → Spell Scroll (pp. 241–242): class-list check, no Material components,
  higher-level spellcasting ability check DC 10 + spell level, fixed Save DC / Attack Bonus
  table, and Wizard copying Arcana check DC 10 + spell level (scroll destroyed either way).
- Classes → Wizard → Expanding and Replacing a Spellbook (p. 78): 2 hours & 50 gp per spell
  level for a level 1+ Wizard spell of a level the Wizard can prepare.
- Equipment → Scribing Spell Scrolls (p. 103): Arcana or Calligrapher's Supplies proficiency,
  prepared spell, exact time & GP cost table.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from models import ItemStack, Unit
from srd.classes import kit_of_kind
from srd.dice import Dice, ability_modifier
from srd.spell_access import SPELLS

SCROLL_PREFIX = "spell_scroll:"

# Magic Items → Spell Scroll table, rules/SRD_CC_v5.2.pdf p. 242.
# spell_level -> (rarity, save_dc, attack_bonus)
SCROLL_TABLE: dict[int, tuple[str, int, int]] = {
    0: ("Common", 13, 5),
    1: ("Common", 13, 5),
    2: ("Uncommon", 13, 5),
    3: ("Uncommon", 15, 7),
    4: ("Rare", 15, 7),
    5: ("Rare", 17, 9),
    6: ("Very Rare", 17, 9),
    7: ("Very Rare", 18, 10),
    8: ("Very Rare", 18, 10),
    9: ("Legendary", 19, 11),
}

# Equipment → Scribing Spell Scrolls table, rules/SRD_CC_v5.2.pdf p. 103.
# spell_level -> (days, cost_gp)
SCRIBE_COSTS: dict[int, tuple[int, int]] = {
    0: (1, 15),
    1: (1, 25),
    2: (3, 100),
    3: (5, 150),
    4: (10, 1000),
    5: (25, 1500),
    6: (40, 10000),
    7: (50, 12500),
    8: (60, 15000),
    9: (120, 50000),
}

ROUNDS_PER_HOUR = 600
ROUNDS_PER_DAY = 4800  # 8 hours of work per scribing day (p. 103)


def make_scroll_id(spell_id: str) -> str:
    return f"{SCROLL_PREFIX}{spell_id}"


def is_spell_scroll(item_id: str) -> bool:
    return isinstance(item_id, str) and item_id.startswith(SCROLL_PREFIX)


def scroll_spell_id(item_id: str) -> str | None:
    if not is_spell_scroll(item_id):
        return None
    sid = item_id[len(SCROLL_PREFIX):].strip()
    return sid if sid in SPELLS else None


def scroll_display_name(item_id: str) -> str:
    sid = scroll_spell_id(item_id)
    if sid is None:
        raw = item_id[len(SCROLL_PREFIX):] if is_spell_scroll(item_id) else item_id
        return f"Spell Scroll ({raw.replace('_', ' ').title()})"
    return f"Spell Scroll ({SPELLS[sid]['name']})"


def make_scroll_stack(spell_id: str, qty: int = 1) -> ItemStack:
    if spell_id not in SPELLS:
        raise ValueError(f"Unknown SRD spell for scroll: {spell_id}")
    return ItemStack(id=make_scroll_id(spell_id), name=scroll_display_name(make_scroll_id(spell_id)), qty=qty)


def scroll_stats(spell_id: str) -> tuple[int, str, int, int]:
    """Return (spell_level, rarity, save_dc, attack_bonus) from SRD p. 242."""
    info = SPELLS.get(spell_id)
    if info is None:
        raise ValueError(f"Unknown spell for scroll: {spell_id}")
    lvl = int(info["level"])
    rarity, dc, atk = SCROLL_TABLE.get(lvl, ("Rare", 15, 7))
    return lvl, rarity, dc, atk


def max_attunement_slots(unit: Unit) -> int:
    """Magic Items → Attunement (p. 215): 3 items; Thief Rogue L13 Use Magic Device (p. 64): 4."""
    from srd.c5_tier4 import has_use_magic_device
    return 4 if has_use_magic_device(unit) else 3


def max_castable_spell_level(unit: Unit) -> int:
    """Highest spell level `unit` can normally cast (0 if cantrip-only or non-caster)."""
    best = 0
    for rank in (1, 2, 3, 4, 5, 6, 7, 8, 9):
        if getattr(unit, f"spell_slots_{rank}_max", 0) > 0:
            best = rank
    # Warlock Mystic Arcanum: L11→6, L13→7, L15→8, L17→9 (SRD p. 72).
    kit = kit_of_kind(unit.kind, unit.class_kit)
    if kit == "warlock":
        if unit.class_level >= 17:
            best = max(best, 9)
        elif unit.class_level >= 15:
            best = max(best, 8)
        elif unit.class_level >= 13:
            best = max(best, 7)
        elif unit.class_level >= 11:
            best = max(best, 6)
    return best


def is_on_class_spell_list(unit: Unit, spell_id: str) -> bool:
    """True when `spell_id` is on `unit`'s class spell list (SRD p. 241)."""
    info = SPELLS.get(spell_id)
    if info is None:
        return False
    kit = kit_of_kind(unit.kind, unit.class_kit)
    if kit in info.get("classes", []):
        return True
    # Bard L10 Magical Secrets permits Bard/Cleric/Druid/Wizard spells.
    if kit == "bard" and unit.class_level >= 10 and any(c in info.get("classes", []) for c in ("cleric", "druid", "wizard")):
        return True
    return False


def scroll_cast_eligibility(unit: Unit, spell_id: str) -> tuple[bool, str | None, bool]:
    """Return (eligible, reason, needs_ability_check) for reading a Spell Scroll (p. 241).

    Honors Rogue → Thief → Level 13: Use Magic Device (p. 64): any Spell Scroll can be
    used via Intelligence — cantrips & level 1 succeed automatically; level 2+ require an
    Intelligence (Arcana) check (DC 10 + spell level).
    """
    if spell_id not in SPELLS:
        return False, "Unknown spell on scroll.", False
    lvl = int(SPELLS[spell_id]["level"])
    if is_on_class_spell_list(unit, spell_id):
        needs_check = lvl > 0 and lvl > max_castable_spell_level(unit)
        return True, None, needs_check
    from srd.c5_tier4 import has_use_magic_device
    if has_use_magic_device(unit):
        return True, None, lvl >= 2
    kit = kit_of_kind(unit.kind, unit.class_kit)
    return False, f"Unintelligible: {SPELLS[spell_id]['name']} is not on the {kit.title() or 'character'} spell list.", False


def resolve_scroll_cast_check(unit: Unit, spell_id: str, dice: Dice) -> tuple[bool, int, int]:
    """Resolve higher-level Spell Scroll casting check DC = 10 + spell_level (p. 241–242).

    Returns (success, total, dc). Uses spellcasting ability modifier (plus Jack of All
    Trades for L2+ Bards and Halfling Luck reroll on natural 1), or Intelligence (Arcana)
    for Thief L13 Use Magic Device off-list scrolls (p. 64).
    """
    lvl = int(SPELLS[spell_id]["level"])
    dc = 10 + lvl
    from srd.c5_tier4 import has_use_magic_device
    if has_use_magic_device(unit) and not is_on_class_spell_list(unit, spell_id):
        from srd.checks import resolve_skill_check
        chk = resolve_skill_check(dice, unit, "arcana", dc=dc)
        return chk.success, chk.total, dc
    cast_ab = unit.spellcasting_ability or "intelligence"
    mod = ability_modifier(int(getattr(unit, cast_ab, 10) or 10))
    kit = kit_of_kind(unit.kind, unit.class_kit)
    if kit == "bard" and unit.class_level >= 2:
        mod += unit.proficiency_bonus // 2
    face = dice.d20()
    from srd.c5_species import halfling_luck_reroll
    face, _ = halfling_luck_reroll(unit, face, dice)
    total = face + mod
    return total >= dc, total, dc


# ---------------------------------------------------------------------------
# Combat scroll bag projection (stored in Unit.spell_modifiers["scrolls"])
# ---------------------------------------------------------------------------


def unit_scrolls(unit: Unit) -> dict[str, int]:
    raw = unit.spell_modifiers.get("scrolls")
    if not isinstance(raw, dict):
        return {}
    return {str(k): int(v) for k, v in raw.items() if int(v) > 0 and str(k) in SPELLS}


def set_unit_scrolls(unit: Unit, scrolls: dict[str, int]) -> None:
    cleaned = {str(k): int(v) for k, v in scrolls.items() if int(v) > 0 and str(k) in SPELLS}
    if cleaned:
        unit.spell_modifiers["scrolls"] = cleaned
        if "cast_scroll" not in unit.granted_abilities:
            unit.granted_abilities = [*unit.granted_abilities, "cast_scroll"]
    else:
        unit.spell_modifiers.pop("scrolls", None)
        unit.granted_abilities = [a for a in unit.granted_abilities if a != "cast_scroll"]


def project_record_scrolls_to_unit(record, unit: Unit) -> None:
    """Copy carried `spell_scroll:*` stacks from `CharacterRecord.carried` onto combat `Unit`."""
    counts: dict[str, int] = {}
    for stack in getattr(record, "carried", ()) or ():
        sid = scroll_spell_id(stack.id)
        if sid and stack.qty > 0:
            counts[sid] = counts.get(sid, 0) + int(stack.qty)
    set_unit_scrolls(unit, counts)


def sync_unit_scrolls_to_record(unit: Unit, record) -> None:
    """Write remaining scroll counts from combat `Unit` back to `CharacterRecord.carried`."""
    remaining = unit_scrolls(unit)
    new_carried = [s for s in record.carried if not is_spell_scroll(s.id)]
    for sid, qty in sorted(remaining.items()):
        if qty > 0:
            new_carried.append(make_scroll_stack(sid, qty))
    record.carried = new_carried


def consume_unit_scroll(unit: Unit, spell_id: str) -> bool:
    scrolls = unit_scrolls(unit)
    if scrolls.get(spell_id, 0) <= 0:
        return False
    scrolls[spell_id] -= 1
    if scrolls[spell_id] <= 0:
        del scrolls[spell_id]
    set_unit_scrolls(unit, scrolls)
    return True


def active_scroll_override(unit: Unit, ability_id: str) -> dict[str, Any] | None:
    """Return active scroll DC/attack override if `unit` is casting `ability_id` from a scroll."""
    meta = unit.spell_modifiers.get("active_scroll")
    if isinstance(meta, dict) and meta.get("spell_id") == ability_id:
        return meta
    return None


# ---------------------------------------------------------------------------
# Wizard Scroll Transcription (SRD 5.2 pp. 78, 242)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class TranscriptionResult:
    spell_id: str
    spell_name: str
    spell_level: int
    gold_spent: int
    rounds_spent: int
    arcana_total: int
    dc: int
    copied: bool


def wizard_transcription_eligibility(unit: Unit, spell_id: str, party_gold_gp: int) -> tuple[bool, str | None, int, int, int]:
    """Validate Wizard Scroll Transcription (pp. 78, 242).

    Returns (eligible, reason, gold_cost, rounds_cost, arcana_dc).
    """
    kit = kit_of_kind(unit.kind, unit.class_kit)
    if kit != "wizard":
        return False, "Only a Wizard can copy a Spell Scroll into a spellbook.", 0, 0, 0
    info = SPELLS.get(spell_id)
    if info is None:
        return False, "Unknown spell on scroll.", 0, 0, 0
    lvl = int(info["level"])
    if lvl < 1:
        return False, "Cantrips cannot be transcribed into a spellbook.", 0, 0, 0
    if "wizard" not in info.get("classes", []):
        return False, f"{info['name']} is not a Wizard spell.", 0, 0, 0
    if lvl > max_castable_spell_level(unit):
        return False, f"Requires Wizard spell slots of level {lvl} to transcribe {info['name']}.", 0, 0, 0
    sel = unit.spell_selection
    if sel is not None and (spell_id in sel.spellbook or spell_id in sel.savant):
        return False, f"{info['name']} is already in {unit.name}'s spellbook.", 0, 0, 0
    gold_cost = 50 * lvl
    rounds_cost = 2 * ROUNDS_PER_HOUR * lvl
    dc = 10 + lvl
    if party_gold_gp < gold_cost:
        return False, f"Copying a level-{lvl} spell costs {gold_cost} gp (have {party_gold_gp} gp).", gold_cost, rounds_cost, dc
    return True, None, gold_cost, rounds_cost, dc


def transcribe_wizard_scroll(unit: Unit, spell_id: str, dice: Dice) -> TranscriptionResult:
    """Perform the Arcana DC 10+level check and copy into `unit.spell_selection.spellbook` on success.

    Caller handles gold deduction, clock advancement, and destroying the scroll (destroyed
    whether the check succeeds or fails per SRD p. 242).
    """
    from srd.checks import resolve_skill_check
    info = SPELLS[spell_id]
    lvl = int(info["level"])
    gold_cost = 50 * lvl
    rounds_cost = 2 * ROUNDS_PER_HOUR * lvl
    dc = 10 + lvl
    chk = resolve_skill_check(dice, unit, "arcana", dc=dc)
    copied = chk.success
    if copied:
        from models import SpellSelection
        if unit.spell_selection is None:
            unit.spell_selection = SpellSelection(spellbook=[spell_id])
        elif spell_id not in unit.spell_selection.spellbook:
            unit.spell_selection.spellbook = [*unit.spell_selection.spellbook, spell_id]
        unit.spell_choice_revision += 1
    return TranscriptionResult(
        spell_id=spell_id,
        spell_name=info["name"],
        spell_level=lvl,
        gold_spent=gold_cost,
        rounds_spent=rounds_cost,
        arcana_total=chk.total,
        dc=dc,
        copied=copied,
    )


def can_scribe_scroll(unit: Unit, spell_id: str, party_gold_gp: int) -> tuple[bool, str | None, int, int]:
    """Equipment → Scribing Spell Scrolls (SRD 5.2 p. 103).

    Returns (eligible, reason, gold_cost, days).
    """
    if spell_id not in SPELLS:
        return False, "Unknown spell.", 0, 0
    lvl = int(SPELLS[spell_id]["level"])
    if lvl not in SCRIBE_COSTS:
        return False, f"Level {lvl} scrolls cannot be scribed yet.", 0, 0
    if "arcana" not in unit.skills and "calligraphers_supplies" not in unit.tools:
        return False, "Scribing a Spell Scroll requires proficiency in Arcana or Calligrapher's Supplies.", 0, 0
    sel = unit.spell_selection
    has_prepared = (
        spell_id in unit.granted_abilities
        or (sel is not None and (spell_id in sel.cantrips or spell_id in sel.prepared))
    )
    if not has_prepared:
        return False, f"{SPELLS[spell_id]['name']} must be prepared to scribe a scroll.", 0, 0
    days, gold = SCRIBE_COSTS[lvl]
    if party_gold_gp < gold:
        return False, f"Scribing a level-{lvl} scroll costs {gold} gp (have {party_gold_gp} gp).", gold, days
    return True, None, gold, days


def install_c5_scroll_abilities(abilities_map: dict, ability_cls) -> None:
    """Register the combat `cast_scroll` HUD entry into `srd.abilities.ABILITIES`."""
    abilities_map["cast_scroll"] = ability_cls(
        id="cast_scroll",
        label="Cast Spell Scroll",
        kind="item",
        cost="free",
        slot_level=0,
        concentration=False,
        duration_rounds=0,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="spell_scroll",
        delivery="buff",
        description=(
            "Magic Items → Spell Scroll (SRD 5.2 pp. 241–242). Read a carried Spell Scroll "
            "from your class spell list without expending a spell slot or Material components. "
            "Uses the scroll's fixed Save DC and Attack Bonus; higher-level scrolls require "
            "a spellcasting ability check (DC 10 + spell level)."
        ),
    )


def scroll_disabled_reason(caster: Unit, ability) -> str | None:
    if ability.id != "cast_scroll":
        return None
    scrolls = unit_scrolls(caster)
    if not scrolls:
        return "No Spell Scrolls carried."
    from srd.abilities import ABILITIES
    eligible_any = False
    for sid in scrolls:
        ok, _reason, _check = scroll_cast_eligibility(caster, sid)
        ab = ABILITIES.get(sid)
        if ok and ab is not None and not ab.disabled_reason and ab.cost != "reaction":
            eligible_any = True
            break
    if not eligible_any:
        return "No carried Spell Scrolls are castable in combat on your spell list."
    return None
