"""Generate/check the current catalog inventory; no claim of complete SRD support."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine-backend"))
from srd.abilities import ABILITIES
from srd.spell_access import SPELLS
from models import GameAction
from pydantic import TypeAdapter

COSMETIC = {"thaumaturgy", "prestidigitation", "druidcraft"}
PASSIVE_CONTEXT = {
    'tactical_mind': 'Optional failed ability-check bonus in combat and exploration; shares Second Wind and spends only on success.',
    'expertise': 'Skill-check bonus and creator/advancement choices are implemented; no combat activation.',
    'scholar': 'Wizard advancement expertise choice is implemented; no combat activation.',
    'deft_explorer': 'Ranger advancement expertise/language choices are implemented; no combat activation.',
    'jack_of_all_trades': 'Bard skill-check passive is implemented; no combat activation.',
}


def render():
    listed = {level: sum(row["level"] == level for row in SPELLS.values()) for level in range(4, 7)}
    lines = ["# Capability inventory", "",
             "Generated from the backend action schema and ability catalog by `scripts/capabilities.py`.",
             "Run with `--write` to refresh; root verification rejects stale output.", "",
             "Implemented means the catalog enables a bounded resolver; it does not certify every",
             "class, level, target, persistence path, or player journey. Disabled means the catalog",
             "provides an explicit combat-activation limitation. Passive/context rows describe",
             "implemented character features separately; runtime resource/target restrictions still apply.", "",
             "## Backend player intents", ""]
    schema = TypeAdapter(GameAction).json_schema()
    intents = sorted(schema["discriminator"]["mapping"])
    lines += [", ".join(f"`{name}`" for name in intents), "", "## Catalog", "",
              "| ID | Status | Current limitation |", "| --- | --- | --- |"]
    for key, ability in sorted(ABILITIES.items()):
        status = "disabled" if ability.disabled_reason else "presentation-only" if key in COSMETIC else "implemented"
        note = ability.disabled_reason or ("Sound/visual feedback only; spends its configured action." if key in COSMETIC else "Bounded catalog resolver; see tests and PLAN.md.")
        if key in PASSIVE_CONTEXT:
            status, note = 'passive/context', PASSIVE_CONTEXT[key]
        lines.append(f"| `{key}` | {status} | {note.replace('|', '/')} |")
    lines += ["", "## Engine boundaries", "",
              "- Implemented slices: Action/Bonus Action/Reaction resources, automatic opportunity attacks,",
              "  Dash/Dodge/Disengage, Hide/Search and concealment, selected saves/conditions,",
              "  L1–L6 slot resources and Pact Magic, Concentration, Wild Shape, and persistent adventure resources.",
              "- Progression slices (L1–L12 across all 12 SRD 5.2 classes): sequential L1–L12 advancement, ASI/feats,",
              "  Short Rest Hit Point Dice, and feature-specific class recovery across Barbarian, Bard, Cleric, Druid,",
              "  Fighter, Monk, Paladin, Ranger, Rogue, Sorcerer, Warlock, and Wizard (including Arcane Recovery,",
              "  Natural Recovery, Sorcerous Restoration, Second Wind, Action Surge, Rage, Channel Divinity, Wild Shape,",
              "  Focus Points, and Pact Magic; see `docs/c5-progression.md`, `tests/test_c5_l6_l12_progression.py`,",
              "  `tests/test_c5_l6_12_classes.py`, and `tests/test_c5_non_quartet_journeys.py`).",
              "- Status spell slice: source-owned effects, Sleep sphere/Color Spray cone previews,",
              "  contextual wake/escape/stand/grapple/stabilize actions, Fog Cloud and Entangle areas with independent lifetimes.",
              "- Combat primitives: death saves/stabilization/instant death, typed defenses and vulnerability, common Weapon Mastery,",
              "  implemented Use/Skip decisions and healing allocation, cover AC/save modifiers, shared tactical sight and discovery stops.",
              "- C1/C4/C5 twelve-class L1–L12 coverage (bounded): Champion critical/Athletics/Initiative/post-critical movement;",
              "  creator, advancement, and Long Rest Weapon Mastery choices; Alert, Magic Initiate (Cleric/Druid/Wizard),",
              "  Savage Attacker, Skilled, and Grappler; Fighting Styles (including Blessed/Druidic Warrior); Rogue/Thief,",
              "  Bard/Lore, Life Cleric, Devotion Paladin, Hunter Ranger, Evoker Wizard, Berserker Barbarian, Draconic Sorcerer",
              "  (all ten Metamagic options including Subtle Spell), Circle of the Land Druid (Land's Aid, Wild Companion Owl",
              "  familiar, Primal Order, Druidic, Herbalism Kit), Monk/Warrior of the Open Hand (`srd/c5_monk.py`,",
              "  `game_c5_monk.py`), and Warlock/Fiend Patron (`srd/c5_warlock.py`, `game_c5_warlock.py`;",
              "  `tests/test_c5_monk_warlock.py`).",
              "- Species traits & innate spells (all 9 SRD 5.2 species, bounded): Dragonborn, Dwarf, Elf (Drow/High/Wood),",
              "  Gnome (Forest/Rock), Goliath, Halfling, Human, Orc, and Tiefling (Abyssal/Chthonic/Infernal) traits and",
              "  L1/L3/L5 innate spells with free 1/LR casts and slot compatibility (`srd/c5_species.py`,",
              "  `game_c5_species.py`, `tests/test_c5_species_traits.py`, `docs/c5-progression.md`).",
              "- C2/W4/C5 spells & W7 equipment (bounded): all 135/135 ten-class L0–L2 C2 spells are verified (replacing the",
              "  historical 107 + 28 split; 0 combat or W4 utility/ritual spells pending; `docs/c2-spell-audit.md`), and",
              "  expanded C5 adds the 4 remaining Warlock/off-list L0–L2 spells (`Eldritch Blast`, `Hex`, `Hellish Rebuke`,",
              "  `Phantasmal Force`) for 139/139 eligible L0–L2 spells (`docs/c2-spell-inventory.md`), plus 42/42 L3 spells",
              "  (`tests/test_c5_level_five.py`, `tests/test_c5_l3_remaining.py`), and all",
              f"  {sum(listed.values())} L4–L6 spells printed in the PDF ({listed[4]} + {listed[5]} + {listed[6]}; `srd/spell_matrix/`,",
              "  `tests/test_spell_matrix_l4_l6.py`, `tests/test_milestone_coverage.py`), 36 of 53 Level 7–9 SRD 5.2 spells",
              "  (35 in `srd/spells_l7_l9/` incl. primary SRD `Wish` L0–L8 duplication + `Etherealness` in `srd/c5_tier4.py`,",
              "  reconciled with 17 explicit deferred `gap` rows `TKT-210`..`TKT-226` in `srd/spell_matrix/` & `docs/c5-l7-l9-spell-matrix.md`;",
              "  `tests/test_c5_l7_l9_spells.py`, `tests/test_spell_matrix_l7_l9.py`), playable Spell Scrolls (`tests/test_c5_scrolls_and_previews.py`),",
              "  SRD armor training/consequences, single-weapon free draw/stow, and seven typed SRD traps.",
              "- Open L4–L6 spell limits (`docs/c5-l4-l6-spell-matrix.md`): Magic Jar and Wind Walk borrow icons (`TKT-146`);",
              "  `TKT-145` (Blackmarsh district exploration) and `TKT-147` (combat `Divination`/`Secret Chest`) are closed.",
              "- All seventeen SRD 5.2 feats (4 Origin, 2 General, 4 Fighting Style, and all 7 Level 19+ Epic Boons",
              "  with ability score cap 30: Combat Prowess, Dimensional Travel, Fate, Irresistible Offense, Spell Recall,",
              "  the Night Spirit, and Truesight) are offered and resolved (`srd/epic_boons.py`, `game_epic_boons.py`,",
              "  `tests/test_epic_boon_feats.py`, `tests/test_tkt117_origin_feats.py`, `tests/test_c1_grappler.py`,",
              "  `tests/test_tkt119_fighting_styles.py`, `tests/test_milestone_coverage.py`).",
              "- Blackmarsh exploration healing from any owned slot level, keyboard-only arena play, and opt-in combat",
              "  autosaves that resume or rewind a fight after a restart (`docs/live-combat-checkpoints.md`).",
              "- W4 authored NPC/guard reactions & district utility (bounded): declared IR reaction rules",
              "  (`disguise_present`, `suspicious_sound`, `visible_casting`, `bright_light`, `theft`, `hostile_act`),",
              "  witnesses, cached recognition checks (`Disguise Self` / `Alter Self`), exploration `Subtle Spell`, and",
              "  `WorldSnapshot` persistence in Drowned Mill and Hollowbeck (`adventure/w4_reactions.py`,",
              "  `tests/test_w4_reactions_and_metadata.py`, `docs/writing/w4-reactions-review.md`), alongside Blackmarsh",
              "  district W4 utility extensions (`adventure/district_w4.py`, `tests/test_district_w4_utility.py`).",
              "- Presentation: camera yaw, billboards and playback timing. Water uses authored difficult terrain; elevation tints do not author heights.",
              "- Individual Initiative and source/target turn timing run after normal formation confirmation; diagnostic fixtures can retain side turns.",
              "- C3 Wild Shape: Wolf and Rat from Druid level 2, plus Black Bear from level 4, with persistent known forms.",
              "- Still pending / retained boundaries: non-core subclasses, full L13–L20 adventure campaign play,",
              "  future district-specific authored NPC reactions outside declared Drowned Mill and Hollowbeck rules;",
              "  unverified end-to-end player journeys (bounded catalog, unit, and fixture coverage does not certify full",
              "  SRD rules or every class/level/adventure journey); general flight/falling, WebSockets, and",
              "  strategic/campaign maps.",
              "- Normal combat starts with backend-owned placement/swapping in a 3×3 deployment zone;",
              "  confirmation starts Initiative. Diagnostic fixtures can skip deployment.",
              "- Portable individual character XP, named-party continuity, stored spell choices and",
              "  sequential L1–L12 advancement persist through the implemented selection flow.",
              "  Class level/HP does not imply all features of that level are implemented.", "",
              "Detailed slice limits and acceptance work remain in [PLAN.md](PLAN.md).", "",
              ROOT.joinpath("NOTICE").read_text(encoding="utf-8").strip(), ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    output = ROOT / "CAPABILITIES.md"
    expected = render()
    if args.write:
        output.write_text(expected, encoding="utf-8")
    if not output.exists() or output.read_text(encoding="utf-8") != expected:
        print("FAIL: stale CAPABILITIES.md; run scripts/capabilities.py --write")
        return 1
    print(f"PASS: capability inventory matches {len(ABILITIES)} catalog entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
