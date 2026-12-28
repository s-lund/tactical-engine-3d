"""What the server does not say about the kinds of figures and scenery: how tall they are, and how their drawing stands on the map.

kind: title, height of the standing drawing in metres (weapon included), tiles it covers.  Heights are estimates, the first 23 as in workshop-3d/battle-map/tools/sprites.py.
Every drawing of the game is made equally high, a crouching one too.  `poses` undoes that: size of the other poses against the standing one.  Where none is given, import_models.py estimates it from the area the drawing covers."""
KINDS = {
    "fighter": ("Fighter", 1.82, 1), "barbarian": ("Barbarian", 1.98, 1), "cleric": ("Cleric", 1.46, 1), "ranger": ("Ranger", 1.80, 1), "mage": ("Mage", 1.72, 1), "elf_rogue": ("Elf Rogue", 1.70, 1),
    "goblin_spear": ("Goblin Spear", 1.55, 1), "goblin_club_shield": ("Goblin Raider", 1.18, 1), "goblin_shaman": ("Goblin Shaman", 1.45, 1), "orc_warrior": ("Orc Warrior", 1.98, 1), "troll": ("Troll", 2.75, 2), "wild_shape_wolf": ("Wolf", 1.02, 1),
    "oak_tree": ("Oak tree", 5.6, 2), "pine_tree": ("Pine tree", 6.4, 1), "birch_tree": ("Birch", 5.6, 1), "dead_scrub": ("Dead scrub", 1.0, 1), "round_shrub": ("Round shrub", 1.15, 1), "thorny_hedge": ("Thorny hedge", 1.2, 1),
    "cracked_menhir": ("Cracked menhir", 2.5, 1), "huge_boulder": ("Huge boulder", 2.1, 2), "mossy_cobble": ("Mossy cobble", .75, 1), "grain_sacks": ("Grain sacks", .95, 1), "hanging_lantern": ("Hanging lantern", .62, 1),

    "elf_mage": ("Elven Mage", 1.92, 1), "human_male_fighter_two_handed_sword": ("Greatsword Fighter", 1.84, 1), "dwarf_paladin": ("Dwarf Paladin", 1.42, 1), "human_female_cleric": ("Human Cleric", 1.68, 1), "monk": ("Monk", 1.72, 1),
    "bard": ("Bard", 1.74, 1), "sorcerer": ("Sorcerer", 1.78, 1), "woodland_druid": ("Woodland Druid", 1.30, 1),
    "skeleton": ("Skeleton", 1.75, 1), "burial_skeleton": ("Burial Skeleton", 1.70, 1), "zombie": ("Zombie", 1.75, 1), "ghoul": ("Ghoul", 1.68, 1), "specter": ("Specter", 1.85, 1), "wight": ("Wight", 1.85, 1), "wraith": ("Wraith", 1.95, 1), "darkheart_wraith": ("Sir Autse Darkheart", 2.25, 1),
    "scavenger_dog": ("Scavenger dog", .78, 1), "scavenger_dog_lean": ("Lean scavenger dog", .74, 1), "scavenger_dog_brindle": ("Brindle scavenger dog", .80, 1),
    "river_bandit": ("River bandit", 1.78, 1), "bandit_short_sword": ("Bandit", 1.78, 1), "kessel": ("Kessel Vane", 1.80, 1), "wren": ("Wren Halloway", 1.66, 1), "miller_corpse": ("Miller", .64, 1),
    "cultist": ("Cultist", 1.76, 1), "cultist_fanatic": ("Cultist Fanatic", 1.80, 1), "npc_tam": ("Tam Vetch", 1.78, 1), "npc_sela": ("Sela Corry", 1.48, 1), "npc_ned": ("Ned", 1.74, 1), "npc_hessian": ("The Hessian", 1.78, 1),
    "coven_warlock": ("Elder Maren Vael", 1.68, 1), "autarch_elana": ("Autarch Elana", 1.78, 1), "kinkaris": ("Commander Kinkaris", 1.90, 1), "king_suduk": ("King Suduk", 2.0, 1), "azure_king": ("The Azure King", 2.05, 1), "sapphire_enchantress": ("Sapphire Enchantress", 1.90, 1),
    "vasan_berserker": ("Vasan Berserker", 1.88, 1), "vasan_huscarl": ("Vasan Huscarl", 1.90, 1),
    "awakened_tree_natural": ("Awakened Tree", 4.6, 3), "giant_spider_natural": ("Giant Spider", 1.75, 2), "ochre_jelly": ("Ochre Jelly", 1.75, 2), "black_pudding": ("Black Pudding", 1.95, 2), "hydra": ("Hydra", 4.2, 3),
    "giant_crab": ("Giant Crab", .85, 1), "reef_crab_matriarch": ("Reef Crab Matriarch", 2.1, 2), "water_elemental": ("Water Elemental", 2.9, 2), "dragon_turtle": ("Dragon Turtle", 4.2, 4), "giant_sea_serpent": ("Giant Sea Serpent", 4.8, 3), "crystalline_skeleton": ("Crystalline Skeleton", 4.6, 3),
    "rat_swarm": ("Rat swarm", .46, 1), "wild_shape_rat": ("Rat", .26, 1), "wild_shape_black_bear": ("Black bear", 1.15, 1), "familiar_owl": ("Owl", .50, 1), "otherworldly_steed": ("Celestial Steed", 2.05, 2), "draconic_spirit": ("Draconic Spirit", 2.4, 2),
    "unseen_servant": ("Unseen Servant", 1.70, 1), "spiritual_weapon": ("Spiritual Weapon", 1.15, 1),
    "centaur_trooper": ("Centaur Trooper", 2.35, 2), "hippogriff": ("Hippogriff", 2.20, 2), "griffon": ("Griffon", 2.15, 2), "roc": ("Roc", 4.60, 4),
    "red_dragon": ("Red Dragon", 2.60, 2), "wyvern": ("Wyvern", 2.40, 2), "chimera": ("Chimera", 2.15, 2), "manticore": ("Manticore", 2.15, 2),
    "gargoyle": ("Gargoyle", 1.85, 1), "wizard_of_the_isle": ("Wizard of the Isle", 1.84, 1), "cee_three": ("Cee-Three", 2.65, 2), "naomi": ("Sorceress Naomi", 1.76, 1), "dryad": ("Grove Dryad", 1.72, 1),
    "black_dragon": ("Black Dragon", 2.60, 2), "earth_elemental": ("Earth Elemental", 2.90, 2), "giant_boar": ("Giant Boar", 1.60, 2), "hobgoblin_warlord": ("Hobgoblin Warlord", 1.92, 1), "kobold_warrior": ("Kobold Warrior", 1.18, 1), "lake_king": ("The Lake King", 2.00, 1), "nixie": ("Nixie", 1.68, 1),
    "hill_giant": ("Hill Giant", 3.70, 3), "weretiger": ("Weretiger", 2.30, 2), "shelleater_chief": ("Shelleater Chief", 1.25, 1),
    "fire_elemental": ("Fire Elemental", 2.45, 2), "salamander": ("Salamander", 2.35, 2), "giant_constrictor_snake": ("Giant Constrictor Snake", 2.40, 3),
    "pixie_sprite": ("Canopy Pixie Archer", .90, 1), "treant": ("Treant", 3.65, 3), "cursed_ghost": ("Black-Stone Curse Ghost", 1.88, 1), "giant_ant": ("Giant Ant", 1.75, 2), "stone_golem": ("Stone Golem", 2.65, 2),
}
POSES = {"orc_warrior": dict(attack=.95, defend=.93, hit=.95), "troll": dict(attack=.95, defend=.93, hit=.95)}      # the 23 finished kinds have theirs in the cut sheets
# how a drawing stands: front = how far the drawn feet stand before the middle, round = how much more of its top shows from above than of a flat plane, shade = how far it looks past its own shadow, sway = how far the wind moves its top
STAND = {
    "oak_tree": dict(front=.5, round=.3, sway=.05, shade=2.6), "pine_tree": dict(front=.3, round=.22, sway=.05, shade=1.6), "birch_tree": dict(front=.25, round=.25, sway=.07, shade=1.8),
    "huge_boulder": dict(front=.95, round=.4, shade=1.6), "cracked_menhir": dict(front=.3, round=.25, shade=.7), "mossy_cobble": dict(front=.35, round=.5, shade=.7), "grain_sacks": dict(front=.35, round=.4, shade=.7), "hanging_lantern": dict(front=.05, round=.2, shade=.3),
    "thorny_hedge": dict(front=.4, round=.4, sway=.015, shade=.9), "round_shrub": dict(front=.4, round=.4, sway=.02, shade=.9), "dead_scrub": dict(front=.25, round=.3, sway=.03, shade=.5), "troll": dict(front=.2, round=.17, shade=1.1), "wild_shape_wolf": dict(front=.12, round=.4, shade=.7),
}
LOW = dict(front=.25, round=.4)      # wide, low creatures: their backs show from above
STAND |= {k: dict(LOW, shade=.7) for k in ("scavenger_dog", "scavenger_dog_lean", "scavenger_dog_brindle", "wild_shape_rat", "wild_shape_black_bear", "familiar_owl", "miller_corpse", "rat_swarm", "giant_crab")}
STAND |= {k: dict(front=.6, round=.4, shade=1.4) for k in ("giant_spider_natural", "ochre_jelly", "black_pudding", "reef_crab_matriarch", "otherworldly_steed", "draconic_spirit", "centaur_trooper", "hippogriff", "griffon", "red_dragon", "black_dragon", "wyvern", "chimera", "manticore")} | {"giant_boar": dict(front=.5, round=.45, shade=1.3), "giant_ant": dict(front=.55, round=.42, shade=1.4), "water_elemental": dict(front=.3, round=.2, shade=1.1), "earth_elemental": dict(front=.3, round=.2, shade=1.2), "cee_three": dict(front=.3, round=.2, shade=1.2), "stone_golem": dict(front=.3, round=.2, shade=1.2), "weretiger": dict(front=.25, round=.2, shade=1.1), "hill_giant": dict(front=.4, round=.2, shade=1.6), "treant": dict(front=.4, round=.22, shade=1.8), "fire_elemental": dict(front=.3, round=.2, shade=1.1), "salamander": dict(front=.35, round=.25, shade=1.2), "giant_constrictor_snake": dict(front=.9, round=.42, shade=1.8), "awakened_tree_natural": dict(front=.4, round=.2, shade=1.8), "hydra": dict(front=1.1, round=.35, shade=2.2), "giant_sea_serpent": dict(front=1., round=.3, shade=2.), "crystalline_skeleton": dict(front=.5, round=.2, shade=1.8), "dragon_turtle": dict(front=1.6, round=.45, shade=2.6), "roc": dict(front=1.2, round=.4, shade=2.4)}
SCENERY = "oak_tree birch_tree pine_tree round_shrub thorny_hedge dead_scrub huge_boulder mossy_cobble cracked_menhir grain_sacks hanging_lantern".split()
CUT = dict(draconic_spirit="light", specter="wispy", wraith="dark", black_pudding="dark", darkheart_wraith="light", black_dragon="light", fire_elemental="flame", salamander="flame")      # how the drawing is cut from its black ground, where the brightness of the figure alone would choose wrongly
GREEN = ("skeleton",)      # cut out of a green ground once, with green left at the thin bones: it is taken out
