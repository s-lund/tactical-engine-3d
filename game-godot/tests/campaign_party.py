"""Puts an expedition with a party of a chosen level into an EMPTY folder for saves, so that a test need not play up to it.

    engine-backend/.venv/Scripts/python.exe game-godot/tests/campaign_party.py <empty folder> [level, 5] [sorcerer or wizard] [folder of the rules server]

Four humans at the harbor of Castle Blackmarsh: Bram (fighter), Sera (cleric), Tamsin (sorcerer or wizard) and Corin (rogue), with 650 gp.  With a sorcerer and level 3 to 5 it is the only kind of party that the server lets into the room map of the herbarium.
"""
import random
import sys
from pathlib import Path

FOLDER = Path(sys.argv[1]).resolve()
LEVEL = int(sys.argv[2]) if len(sys.argv) > 2 else 5
CASTER = sys.argv[3] if len(sys.argv) > 3 else "sorcerer"
BACKEND = Path(sys.argv[4] if len(sys.argv) > 4 else Path(__file__).resolve().parents[2] / "engine-backend").resolve()
if FOLDER == BACKEND / "data" or FOLDER.exists() and any(FOLDER.iterdir()):
    sys.exit(f"{FOLDER} is not an empty folder of its own")
FOLDER.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(BACKEND))

import campaign_packages  # noqa: E402
from adventure import district_state as d  # noqa: E402
from adventure.campaign_store import CampaignStore  # noqa: E402
from campaign_player import PlayerCampaignSession  # noqa: E402
from models import CharacterDraft  # noqa: E402
from srd.character import finalize_character, unit_from_character  # noqa: E402
from srd.magic_initiate import owned_spell_ids  # noqa: E402
from srd.spell_access import recommended  # noqa: E402

XP = {1: 0, 2: 300, 3: 900, 4: 2700, 5: 6500, 6: 14000, 7: 23000, 8: 34000, 9: 48000, 10: 64000, 11: 85000, 12: 100000}  # "Character Advancement", rules/SRD_CC_v5.2.pdf
WANTED = {"sorcerer": ["fly"], "wizard": ["fly"], "cleric": ["mass_healing_word", "revivify"]} if LEVEL >= 5 else {}
HEROES = [("fighter", "Bram", "champion", "soldier"), ("cleric", "Sera", "life_domain", "acolyte"),
          (CASTER, "Tamsin", {"sorcerer": "draconic_sorcery", "wizard": "evoker"}[CASTER], "sage"), ("rogue", "Corin", "thief", "criminal")]

records, units = {}, {}
for class_id, name, subclass, background in HEROES:
    who = f"hero-{class_id}"
    rec = finalize_character(CharacterDraft(name=name, species_id="human", background_id=background, class_id=class_id), character_id=who)
    rec.class_level, rec.xp = LEVEL, XP[LEVEL]
    rec.subclass = subclass if LEVEL >= 3 else None
    rec.hp = rec.hp_max = 10 * LEVEL + 10 if class_id == "fighter" else 8 * LEVEL + 8
    rec.gold_gp = 650 if class_id == "fighter" else 0
    if class_id in ("cleric", CASTER):
        probe = unit_from_character(rec, (0, 0), "N", unit_id=who)
        picked = recommended(class_id, level=LEVEL, divine_order=rec.divine_order, primal_order=rec.primal_order, excluded_spells=owned_spell_ids(probe))
        for spell in WANTED.get(class_id, []):
            if spell not in picked.prepared:
                picked.prepared[-1 - WANTED[class_id].index(spell)] = spell
            if class_id == "wizard" and spell not in picked.spellbook:
                picked.spellbook[-1] = spell
        rec.spell_selection, rec.spell_selection_level = picked, LEVEL
    records[who] = rec
    units[who] = unit_from_character(rec, (0, 0), "N", unit_id=who)
    units[who].hp = units[who].hp_max = rec.hp_max

ir, catalog, bindings, _ = campaign_packages.package()
session = PlayerCampaignSession.create(CampaignStore(FOLDER), ir, d.Party(records=records, units=units, currency_gp=650, xp_remainder=0), catalog=catalog, bindings=bindings,
                                       party_name=f"Level {LEVEL}", districts=campaign_packages.registered_districts(), rng=random.Random(616))
print(session.instance_id)
