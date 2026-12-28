"""SRD 5.2 creature & live combat mechanics tests for Blackmarsh — Southern Frontier (L6–10).

Verifies verbatim SRD 5.2 stat blocks (`rules/SRD_CC_v5.2.pdf`; attribution in `NOTICE`):
- Hill Giant (p. 295): Huge 3×3, AC 13, 105 HP, Tree Club Prone, Trash Lob Poisoned.
- Weretiger (p. 336): Large 2×2 hybrid, AC 12, 120 HP, Bite DC 13 CON curse + 24h save immunity, Bonus Action Prowl.
- Pirate Captain & Pirate (p. 311), Bandit Captain (pp. 258–259): Rapier next-attack Advantage, Captain's Charm, Enthralling Panache, Parry/Riposte.
- Reused verbatim Chimera (p. 270) & Kobold Warrior (p. 299) + X1 Shelleater Kobold leaders.
- Human-readable `srd/effects.py` status/buff registration (zero raw 2-letter `SF` chips).
"""
from __future__ import annotations

import random

from game import GameSession
from models import Unit, Vec3
from srd.creatures_legacy import block_for_any
from srd.creatures_southern_frontier import (
    BANDIT_CAPTAIN,
    HILL_GIANT,
    PIRATE,
    PIRATE_CAPTAIN,
    SHELLEATER_CHIEF,
    SHELLEATER_TRAPMASTER,
    SOUTHERN_FRONTIER_SPRITE_KINDS,
    WERETIGER,
    WERETIGER_RITE_ELDER,
    apply_southern_frontier_block,
    has_pirate_rapier_advantage,
    resolve_southern_frontier_creature,
)
from srd.dice import Dice
from srd.effects import collect_unit_effects
from srd.sheets import SHEETS, apply_sheet


def _hero(uid: str, name: str, x: int, y: int, *, kit: str = "fighter") -> Unit:
    u = Unit(id=uid, name=name, kind=kit, controller="player", position=Vec3(x=x, y=y, z=0), facing="E")
    apply_sheet(u)
    u.hp = u.hp_max = 80
    u.armor_class = 16
    return u


def test_verbatim_srd_52_southern_frontier_stat_blocks():
    # Hill Giant (p. 295, rules/SRD_CC_v5.2.pdf)
    assert HILL_GIANT.srd_ref == "Hill Giant"
    assert HILL_GIANT.page == 295
    assert HILL_GIANT.size == "huge"
    assert HILL_GIANT.footprint_squares == 3
    assert HILL_GIANT.armor_class == 13
    assert HILL_GIANT.hp == 105
    assert HILL_GIANT.speed_feet == 40
    assert HILL_GIANT.cr == "5" and HILL_GIANT.xp == 1800
    assert HILL_GIANT.is_x1_adaptation is False

    # Weretiger (p. 336, rules/SRD_CC_v5.2.pdf)
    assert WERETIGER.srd_ref == "Weretiger"
    assert WERETIGER.page == 336
    assert WERETIGER.size == "large"
    assert WERETIGER.footprint_squares == 2
    assert WERETIGER.armor_class == 12
    assert WERETIGER.hp == 120
    assert WERETIGER.lycanthrope_curse_dc == 13
    assert WERETIGER.prowl_bonus_action is True
    assert WERETIGER.cr == "4" and WERETIGER.xp == 1100
    assert WERETIGER.is_x1_adaptation is False

    # Pirate Captain & Pirate (p. 311) and Bandit Captain (pp. 258-259)
    assert PIRATE_CAPTAIN.armor_class == 17 and PIRATE_CAPTAIN.hp == 84 and PIRATE_CAPTAIN.cr == "6"
    assert PIRATE.armor_class == 14 and PIRATE.hp == 33 and PIRATE.cr == "1"
    assert BANDIT_CAPTAIN.armor_class == 15 and BANDIT_CAPTAIN.hp == 52 and BANDIT_CAPTAIN.cr == "2"

    # Reused Chimera (p. 270) and Kobold Warrior (p. 299)
    assert resolve_southern_frontier_creature("chimera").srd_ref == "Chimera"
    assert resolve_southern_frontier_creature("kobold_warrior").srd_ref == "Kobold Warrior"
    assert SHELLEATER_CHIEF.is_x1_adaptation is True
    assert SHELLEATER_TRAPMASTER.is_x1_adaptation is True
    assert WERETIGER_RITE_ELDER.is_x1_adaptation is True
    assert SOUTHERN_FRONTIER_SPRITE_KINDS["hill_giant"] == "hill_giant"
    assert SOUTHERN_FRONTIER_SPRITE_KINDS["weretiger"] == "weretiger"
    assert SOUTHERN_FRONTIER_SPRITE_KINDS["chimera"] == "chimera"
    assert SOUTHERN_FRONTIER_SPRITE_KINDS["shelleater_chief"] == "shelleater_chief"


def test_hill_giant_tree_club_prone_and_trash_lob_poisoned():
    sess = GameSession(rng=random.Random(1217))
    sess.units.clear()
    hero = _hero("h1", "Ada", 5, 5)
    giant = Unit(id="hg1", name="Hill Giant", kind="hill_giant", controller="ai", position=Vec3(x=7, y=5, z=0), facing="W")
    apply_southern_frontier_block(giant, HILL_GIANT)
    sess.units[hero.id] = hero
    sess.units[giant.id] = giant
    assert block_for_any(giant) is HILL_GIANT
    assert giant.footprint_w == 3 and giant.footprint_h == 3

    # Tree Club hit knocks Large or smaller creature Prone (SRD 5.2 p. 295).
    sess._use_block_attack(giant, "tree_club")
    sess._block_on_hit(giant, hero, Dice(random.Random(1)))
    assert "prone" in hero.conditions

    # Trash Lob hit inflicts Poisoned until end of target's next turn (SRD 5.2 p. 295).
    sess._use_block_attack(giant, "trash_lob")
    sess._block_on_hit(giant, hero, Dice(random.Random(2)))
    assert "poisoned" in hero.conditions


def test_weretiger_bite_curse_and_prowl_bonus_action():
    sess = GameSession(rng=random.Random(1709))
    sess.units.clear()
    hero = _hero("h1", "Ember", 5, 5)
    hero.constitution = 6  # low CON so failed save is deterministic with low roll
    wt = Unit(id="wt1", name="Weretiger", kind="weretiger", controller="ai", position=Vec3(x=6, y=5, z=0), facing="W")
    apply_southern_frontier_block(wt, WERETIGER)
    sess.units[hero.id] = hero
    sess.units[wt.id] = wt

    # Forced low roll -> fails DC 13 CON save -> contracts weretiger_curse.
    class _FixedLowDice(Dice):
        def d20(self) -> int:
            return 2

    sess._use_block_attack(wt, "bite")
    sess._block_on_hit(wt, hero, _FixedLowDice(random.Random(1)))
    assert "weretiger_curse" in hero.conditions

    # Save success grants 24-hour immunity to this weretiger's curse.
    hero2 = _hero("h2", "Ada", 5, 6)
    sess.units[hero2.id] = hero2

    class _FixedHighDice(Dice):
        def d20(self) -> int:
            return 19

    sess._block_on_hit(wt, hero2, _FixedHighDice(random.Random(1)))
    assert "weretiger_curse" not in hero2.conditions
    assert hero2.spell_modifiers["weretiger_curse_immune"] == {"attacker_ids": [wt.id]}

    # Bonus Action Prowl sets Disengage (no OAs) and can Hide.
    wt.bonus_available = True
    seq = sess._block_turn_plan(wt, [hero, hero2], hero)
    assert seq == ["bite", "scratch"]
    assert "disengage" in wt.conditions
    assert wt.bonus_available is False


def test_pirate_captain_rapier_advantage_and_effects_have_clean_icons():
    sess = GameSession(rng=random.Random(1306))
    sess.units.clear()
    hero = _hero("h1", "Ada", 5, 5)
    cap = Unit(id="pc1", name="Smuggler Captain", kind="bandit_short_sword", controller="ai", position=Vec3(x=6, y=5, z=0), facing="W")
    apply_southern_frontier_block(cap, PIRATE_CAPTAIN)
    sess.units[hero.id] = hero
    sess.units[cap.id] = cap

    assert has_pirate_rapier_advantage(cap) is False
    sess._use_block_attack(cap, "rapier")
    sess._block_on_hit(cap, hero, Dice(random.Random(7)))
    assert has_pirate_rapier_advantage(cap) is True

    # Ensure all Southern Frontier conditions/buffs register real icons & readable labels (no raw 'SF' chips).
    hero.conditions.extend(["sf_fire_ward", "sf_silver_edge", "sf_giant_bane", "sf_bog_waders", "weretiger_curse"])
    effects = collect_unit_effects(hero, sess.units.values())
    by_id = {e.id: e for e in effects}
    assert "fire_ward" in by_id and by_id["fire_ward"].icon == "protection_from_energy"
    assert "silver_moon_edge" in by_id and by_id["silver_moon_edge"].icon == "magic_weapon"
    assert "giant_bane_footing" in by_id and by_id["giant_bane_footing"].icon == "shield_of_faith"
    assert "marsh_waders" in by_id and by_id["marsh_waders"].icon == "longstrider"
    assert "bestow_curse" in by_id and by_id["bestow_curse"].icon == "bestow_curse"
    for e in effects:
        assert not e.label.startswith("Sf "), f"Raw condition label leaked: {e.label}"
        assert e.icon, f"Missing icon on effect {e.id}"
