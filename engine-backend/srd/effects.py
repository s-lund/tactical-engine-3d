"""Player-visible unit effects. Backend-owned; the visualizer paints.

Spell Descriptions and Classes → Rogue in rules/SRD_CC_v5.2.pdf.
"""

from __future__ import annotations

from collections.abc import Iterable

from models import ImplicitEffectView, Unit, UnitEffectView
from srd.abilities import ABILITIES, BUFF_CONDITION
from srd.sneak import evaluate_sneak, has_sneak_attack
from srd.status import active_sources

_BUFF_ROWS: dict[str, tuple[str, str, str]] = {
    # condition -> (effect id, detail, icon)
    "blessed": (
        "bless",
        "+1d4 to attack rolls and saving throws",
        "bless",
    ),
    "guidance": (
        "guidance",
        "+1d4 to a chosen skill check",
        "guidance",
    ),
    "shield_of_faith": (
        "shield_of_faith",
        "+2 AC",
        "shield_of_faith",
    ),
    "mage_armor": (
        "mage_armor",
        "Base AC 13 + Dexterity modifier",
        "mage_armor",
    ),
    "innate_sorcery": (
        "innate_sorcery",
        "+1 spell save DC; Advantage on Sorcerer spell attacks",
        "innate_sorcery",
    ),
    "heroism": (
        "heroism",
        "Immune to Frightened; Temporary Hit Points each turn",
        "heroism",
    ),
    "hunters_mark": (
        "hunters_mark",
        "Hunter's Mark quarry; extra 1d6 Force on a hit",
        "hunters_mark",
    ),
    "bardic_inspiration": (
        "bardic_inspiration",
        "d6 to add on a failed d20 test",
        "bardic_inspiration",
    ),
    "produce_flame": (
        "produce_flame",
        "Flame in hand; may Hurl Flame",
        "produce_flame",
    ),
    "searing_smite": (
        "searing_smite",
        "1d6 Fire at the start of each turn (Constitution save ends)",
        "searing_smite",
    ),
    "vicious_mockery": (
        "vicious_mockery",
        "Disadvantage on the next attack roll",
        "vicious_mockery",
    ),
    "dodge": (
        "dodge",
        "Attacks against you have Disadvantage; Advantage on Dex saves",
        "dodge",
    ),
    "disengage": (
        "disengage",
        "Your movement does not provoke Opportunity Attacks",
        "cunning_action_disengage",
    ),
    "flying": (
        "flying",
        "Airborne with a Fly Speed",
        "fly",
    ),
    "flying_capable": (
        "flying_capable",
        "Capable of flight",
        "fly",
    ),
    "holy_nimbus": (
        "holy_nimbus",
        "Sunlight emanation; Advantage on saves vs Fiends/Undead; Radiant aura damage to foes",
        "holy_nimbus",
    ),
    "superior_defense": (
        "superior_defense",
        "Resistance to all damage except Force",
        "superior_defense",
    ),
    "dragon_wings": (
        "dragon_wings",
        "60-ft Fly Speed",
        "dragon_wings",
    ),
    "etherealness": (
        "etherealness",
        "Border Ethereal: Invisible and intangible to the Material Plane",
        "etherealness",
    ),
    "natures_veil": (
        "natures_veil",
        "Invisible until the end of your next turn",
        "natures_veil",
    ),
    "blur": (
        "blur",
        "Attack rolls against you have Disadvantage",
        "blur",
    ),
    "barkskin": (
        "barkskin",
        "AC is at least 17",
        "barkskin",
    ),
    "magic_weapon": (
        "magic_weapon",
        "+1 to weapon attack and damage rolls",
        "magic_weapon",
    ),
    "enfeebled": (
        "ray_of_enfeeblement",
        "Disadvantage on Strength D20 Tests; -1d8 damage rolls (CON save at turn end)",
        "ray_of_enfeeblement",
    ),
    "enfeebled_next": (
        "ray_of_enfeeblement",
        "Disadvantage on next attack roll",
        "ray_of_enfeeblement",
    ),
    "mind_spike": (
        "mind_spike",
        "Tracked by Mind Spike; cannot Hide or benefit from Invisible against the caster",
        "mind_spike",
    ),
    "starry_wisp": (
        "starry_wisp",
        "Emits 10-ft Dim Light; cannot benefit from Invisible",
        "starry_wisp",
    ),
    "thaumaturgy": (
        "thaumaturgy",
        "Booming Voice: Advantage on Charisma (Intimidation) checks",
        "thaumaturgy",
    ),
    "hasted": (
        "haste",
        "Speed doubled, +2 AC, Advantage on DEX saves, +1 Haste Action",
        "haste",
    ),
    "haste_lethargic": (
        "haste",
        "Lethargic: Incapacitated and Speed 0 until end of turn",
        "haste",
    ),
    "slowed": (
        "slow",
        "Half Speed, -2 AC and DEX saves, no Reactions, Action or Bonus Action only, 1 attack max",
        "slow",
    ),
    "hypnotic_pattern": (
        "hypnotic_pattern",
        "Charmed, Incapacitated, Speed 0 (ends on damage or Shake Awake)",
        "hypnotic_pattern",
    ),
    "spirit_guardians": (
        "spirit_guardians",
        "15-ft Emanation of protective spirits (3d8 WIS save, halves enemy Speed)",
        "spirit_guardians",
    ),
    "spirit_guardians_slow": (
        "spirit_guardians",
        "Inside enemy Spirit Guardians: Speed halved",
        "spirit_guardians",
    ),
    "beacon_of_hope": (
        "beacon_of_hope",
        "Advantage on WIS and Death saves; regain maximum HP from healing",
        "beacon_of_hope",
    ),
    "protection_from_energy": (
        "protection_from_energy",
        "Resistance to chosen elemental damage type",
        "protection_from_energy",
    ),
    "ww_acid_res": (
        "acid_ward",
        "Bolzak Acid-Ward / Viz Acid Mantle: Resistance to Acid damage",
        "protection_from_energy",
    ),
    "ww_viz_alloy_edge": (
        "viz_alloy_edge",
        "Gamli-Style Viz-Alloy Edge: +1 to weapon attack and damage rolls",
        "magic_weapon",
    ),
    "sf_fire_ward": (
        "fire_ward",
        "Norbury Fire-Ward Oil: Resistance to Fire damage (Chimera Flame Breath)",
        "protection_from_energy",
    ),
    "sf_silver_edge": (
        "silver_moon_edge",
        "Silvered Moon-Oil Coating: +1 to weapon attack and damage rolls",
        "magic_weapon",
    ),
    "sf_giant_bane": (
        "giant_bane_footing",
        "Norbury Giant-Bane Kit: +1 AC and Advantage on saves against Poisoned",
        "shield_of_faith",
    ),
    "sf_bog_waders": (
        "marsh_waders",
        "Shelleater Bog-Wader Stakes: Bog, snares & shell-pits do not slow you",
        "longstrider",
    ),
    "weretiger_curse": (
        "bestow_curse",
        "Weretiger Lycanthrope Curse (SRD 5.2 p. 336): removable by Remove Curse or temple cleansing",
        "bestow_curse",
    ),
    "gw_viz_flask": (
        "stardell_mist_ward",
        "Stardell Waterfall Mist-Flask: Fire Resistance and +1d6 Cold water splash vs Fire Elementals",
        "protection_from_energy",
    ),
    "gw_antivenom": (
        "ashdown_antivenom",
        "Ashdown Snake-Bane Antivenom: +1 AC and Advantage vs Poisoned and Beast Constrict saves",
        "protection_from_poison",
    ),
    "gw_ash_ward": (
        "grey_ash_ward",
        "Grey Ash-Seed Ward Charm: Fire Resistance and +1 to weapon attack and damage rolls",
        "magic_weapon",
    ),
    "gw_alkali_lime": (
        "alkali_ooze_ward",
        "Holbein Quicklime Ooze-Kit: +1 weapon attack vs oozes and shields gear from acid corrosion",
        "shield_of_faith",
    ),
    "nw_moon_salts": (
        "moon_ward_salts",
        "Consecrated Moon-Ward Salts: Necrotic Resistance and Advantage vs Undead Horrific Visage",
        "protection_from_evil_and_good",
    ),
    "nw_pixie_bells": (
        "pixie_honey_bells",
        "Silvered Bells & Honey-Cakes: +1 AC and Advantage vs Fey Charmed effects",
        "calm_emotions",
    ),
    "nw_ant_balm": (
        "formic_ant_balm",
        "Formic-Proof Chalk & Lye Balm: Acid Resistance and +1 to weapon attack and damage rolls",
        "protection_from_energy",
    ),
    "nw_cold_iron_pitch": (
        "pitch_flame_brand",
        "Pitch-Soaked Torch Bundle: +1d6 bonus Fire damage on weapon hits (exploits Treant Fire Vulnerability)",
        "flame_blade",
    ),
    "ci_antitoxin_tonic": (
        "thoth_antitoxin_draught",
        "Poison Resistance and Advantage on saves vs. Poisoned",
        "protection_from_poison",
    ),
    "ci_thoth_sun_lens": (
        "thoth_solar_prism",
        "Bathes the arena in focused sunlight (triggers Vampire Weakness and Sunlight Weakness)",
        "daylight",
    ),
    "ci_vault_anchor_ward": (
        "vault_anchor_charm",
        "Shields maximum Hit Points from Necrotic/Acid drain and grants +1 to weapon attack and damage rolls",
        "protection_from_evil_and_good",
    ),
    "ci_alchemist_tinder": (
        "alchemical_fire_flasks",
        "+1d6 bonus Fire damage on weapon hits (triggers Flesh Golem Aversion to Fire)",
        "flame_blade",
    ),
    "fire_aversion": (
        "fire_aversion",
        "Aversion to Fire (SRD 5.2 p. 282): Disadvantage on attack rolls and ability checks until the end of its next turn",
        "fear",
    ),
    "underwater": (
        "underwater",
        "Underwater (SRD 5.2 p. 16): Fire Resistance; non-Piercing melee without Swim Speed and ranged weapons have Disadvantage",
        "water_breathing",
    ),
    "water_breathing": (
        "water_breathing",
        "Can breathe underwater freely (SRD 5.2 p. 173)",
        "water_breathing",
    ),
    "pillar_tide_blessing": (
        "water_breathing",
        "2410 Pillar Tidal Blessing: 40-ft Swim Speed and 24-hour Water Breathing",
        "water_breathing",
    ),
    "cloak_of_the_tides": (
        "water_breathing",
        "Cloak of the Tides: 40-ft Swim Speed and underwater respiration",
        "water_breathing",
    ),
    "suffocating": (
        "suffocating",
        "Suffocating (SRD 5.2 p. 189): +1 Exhaustion at end of each turn until able to breathe",
        "ray_of_enfeeblement",
    ),
    "whelmed": (
        "entangle",
        "Whelmed inside Water Elemental (p. 334): Grappled, Restrained, suffocating, 2d8 Bludgeoning start of elemental turn",
        "entangle",
    ),
    "frozen_slow": (
        "ray_of_frost",
        "Water Elemental Freeze (p. 334): Speed reduced by 20 ft until end of next turn",
        "ray_of_frost",
    ),
    "bestow_curse": (
        "bestow_curse",
        "Cursed by Bestow Curse",
        "bestow_curse",
    ),
    "stinking_cloud_poisoned": (
        "stinking_cloud",
        "Nauseated by Stinking Cloud: Poisoned; cannot take an Action or Bonus Action this turn",
        "stinking_cloud",
    ),
    "detect_evil_and_good": (
        "detect_evil_and_good",
        "Sensing Aberrations, Celestials, Elementals, Fey, Fiends, Undead, and Hallow within 30 ft",
        "detect_evil_and_good",
    ),
    "detect_poison_and_disease": (
        "detect_poison_and_disease",
        "Sensing poisons, venomous creatures, and magical contagions within 30 ft",
        "detect_poison_and_disease",
    ),
    "comprehend_languages": (
        "comprehend_languages",
        "Understanding the literal meaning of spoken, signed, and touched written languages",
        "comprehend_languages",
    ),
    "locate_object": (
        "locate_object",
        "Sensing the direction of the chosen object within 1,000 ft (blocked by lead)",
        "locate_object",
    ),
    "continual_flame": (
        "continual_flame",
        "Eternal heatless flame: Bright Light 20 ft, Dim Light 20 ft farther (until dispelled)",
        "continual_flame",
    ),
    "continual_flame_covered": (
        "continual_flame",
        "Continual Flame covered (hidden; emits no light until uncovered)",
        "continual_flame",
    ),
    "floating_disk": (
        "floating_disk",
        "Hovering force disk following within 20 ft (+500 lb cargo capacity)",
        "floating_disk",
    ),
    "gentle_repose": (
        "gentle_repose",
        "Protected from decay and cannot become Undead; raise-dead timer paused (10 days)",
        "gentle_repose",
    ),
    "rope_trick": (
        "rope_trick",
        "Invisible extradimensional shelter overhead (1 hour; enables safe Short Rest)",
        "rope_trick",
    ),
    "arcanists_magic_aura": (
        "arcanists_magic_aura",
        "Creature type masked to spells and magical effects (24 hours)",
        "arcanists_magic_aura",
    ),
    "detect_thoughts": (
        "detect_thoughts",
        "Sensing and reading surface thoughts of thinking creatures within 30 ft (Concentration)",
        "detect_thoughts",
    ),
    "enthrall": (
        "enthrall",
        "Weaving a distracting string of words (-10 Perception to enthralled listeners; Concentration)",
        "enthrall",
    ),
    "zone_of_truth": (
        "zone_of_truth",
        "Warded zone compelling truthful speech (10 minutes)",
        "zone_of_truth",
    ),
    "disguise_self": (
        "disguise_self",
        "Illusory disguise (1 hour, Study Investigation vs Spell Save DC; Advantage on Deception & Performance)",
        "disguise_self",
    ),
    "silent_image": (
        "silent_image",
        "Projecting a 15-ft Cube Silent Image (Concentration, up to 10 minutes)",
        "silent_image",
    ),
    "familiar_help": (
        "familiar_help",
        "Distracted by familiar Help: next ally attack roll has Advantage",
        "help",
    ),
    "unseen_servant": (
        "unseen_servant",
        "Invisible Medium magical force (AC 10, 1 HP, STR 2)",
        "unseen_servant",
    ),
    "paralyzed": (
        "hold_person",
        "Paralyzed and Incapacitated",
        "hold_person",
    ),
    "frightened": (
        "turn_undead",
        "Frightened; must move away",
        "turn_undead",
    ),
    "wild_shape": (
        "wild_shape",
        "Wild Shape form. Cannot cast spells",
        "wild_shape",
    ),
    "invisible": (
        "hide",
        "Hidden. Attacks against you have Disadvantage; yours have Advantage",
        "cunning_action",
    ),
}


def _rounds_from_caster(target_id: str, condition: str, roster: Iterable[Unit]) -> int | None:
    for caster in roster:
        if not caster.concentrating_ability:
            continue
        if BUFF_CONDITION.get(caster.concentrating_ability) != condition:
            continue
        if target_id in caster.concentration_target_ids:
            return caster.concentration_rounds_left
    return None


def collect_unit_effects(unit: Unit, roster: Iterable[Unit], *, session=None) -> list[UnitEffectView]:
    """English effects from live Concentration, buffs, and Guiding Bolt marks."""
    effects: list[UnitEffectView] = []
    from srd.hunter_devotion import sense, lore, sacred_active
    for actor in roster:
        detail = lore(actor, unit)
        if detail:
            effects.append(UnitEffectView(id='hunters_lore:' + actor.id, label="Hunter's Lore", detail=detail))
    detected = sense(unit, roster)
    if unit.timed_conditions.get('divine_sense'):
        from srd.w4_wards import effective_creature_type
        detail = '; '.join(f'{effective_creature_type(u).title()} at ({u.position.x}, {u.position.y})' for u in detected) or 'No Celestials, Fiends or Undead within 60 feet.'
        effects.append(UnitEffectView(id='divine_sense', label='Divine Sense', detail=detail, icon='divine_sense', remaining_rounds=unit.timed_conditions['divine_sense']))
    if sacred_active(unit):
        effects.append(UnitEffectView(id='sacred_weapon', label='Sacred Weapon', detail='Imbued ' + unit.sacred_weapon['weapon'] + '; Bright Light 20 ft, Dim Light 20 ft farther.', icon='sacred_weapon', remaining_rounds=unit.timed_conditions['sacred_weapon']))
    if unit.metamagic_readied:
        mm_ability = ABILITIES.get('metamagic_' + unit.metamagic_readied)
        mm_icon = mm_ability.icon if mm_ability else ('metamagic_' + unit.metamagic_readied)
        effects.append(UnitEffectView(id='metamagic_readied', label=unit.metamagic_readied.title() + ' Spell ready', detail='Points are spent on casting. Click the option again to clear.', icon=mm_icon))
    if unit.object_burning:
        effects.append(UnitEffectView(id='object_burning', label='Burning',
            detail='Ignited by fire.', icon='burning_hands'))
    if "burning" in unit.conditions:
        effects.append(UnitEffectView(
            id="burning",
            label="Burning",
            detail="Takes 1d4 Fire damage at the start of its turn until extinguished (Action).",
            icon="burning_hands",
        ))
    if "oil_coated" in unit.conditions:
        effects.append(UnitEffectView(
            id="oil_coated",
            label="Oil-Coated",
            detail="Takes an extra 5 Fire damage on the next Fire damage before drying.",
            icon="produce_flame",
        ))
    if "hydra_living_heads" in unit.feature_uses:
        heads = unit.feature_uses["hydra_living_heads"]
        effects.append(UnitEffectView(
            id="hydra_heads",
            label=f"Heads: {heads}",
            detail=f"{heads} living heads ({heads} Bite attacks; 25+ turn dmg severs 1; Fire stops 2-for-1 regrowth).",
            icon="rage",
        ))
    if unit.pending_command:
        effects.append(UnitEffectView(id='command', label='Command: ' + unit.pending_command['command'].title(),
            detail='Must obey on the next turn.', icon='command'))
    seen: set[str] = set()
    for effect in active_sources(unit):
        spell = effect["spell"]
        if spell == 'cunning_strike_poison':
            effects.append(UnitEffectView(id=spell + ':' + effect['source'], label='Poisoned',
                detail=f"Cunning Strike: CON save DC {effect['dc']} at the end of each turn.",
                remaining_rounds=effect['rounds'], icon='cunning_strike_poison'))
            continue
        if spell == 'grapple':
            source = next((u for u in roster if u.id == effect['source']), None)
            effects.append(UnitEffectView(id=f"grapple:{effect['source']}", label='Grappled',
                detail=f"Held by {source.name if source else effect['source']}; escape DC {effect['dc']}. Speed 0; Disadvantage against other targets.", icon=''))
            continue
        if spell == 'monster_web':
            # Native Giant Spider p351: object destruction, no escape/expiry.
            effects.append(UnitEffectView(id=f"monster_web:{effect['source']}", label='Restrained',
                detail='Held by Web until that object is destroyed.', icon=''))
            continue
        if spell == 'zero_hp':
            label = 'Dead' if unit.dead else 'Stable' if unit.stable else 'Dying'
            detail = 'Healing cannot revive the dead.' if unit.dead else 'Unconscious at 0 HP. ' + (
                'Stable; no death saves unless damaged.' if unit.stable else
                f'Death saves: {unit.death_successes} successes, {unit.death_failures} failures.')
            effects.append(UnitEffectView(id='zero_hp', label=label, detail=detail, icon=''))
            continue
        if spell == 'heat_metal_disadv':
            effects.append(UnitEffectView(
                id='heat_metal_disadv',
                label='Heat Metal (Disadvantage)',
                detail='Disadvantage on attack rolls and ability checks until the caster’s next turn.',
                remaining_rounds=effect.get('rounds'),
                icon='heat_metal',
            ))
            seen.add(spell)
            continue
        if spell in seen:
            continue
        if spell.startswith('block_'):
            # Exact stat-block rider (BM12 Ghoul Claw): not a spell, so it has no
            # catalog entry. Monsters → Ghoul, rules/SRD_CC_v5.2.pdf.
            named = [c.title() for c in effect.get('conditions', ()) if c != 'incapacitated']
            attack = spell.removeprefix('block_').replace('_', ' ').title()
            effects.append(UnitEffectView(id=spell, label=', '.join(named) or attack,
                detail=f"{attack}: until the end of this creature's next turn.", icon=''))
            seen.add(spell)
            continue
        _custom_status_effects = {
            "stunning_strike": (
                "Stunned (Stunning Strike)",
                "Stunned until the start of the Monk's next turn (Incapacitated, auto-fail STR/DEX saves, attacks against have Advantage).",
                "stunning_strike",
            ),
            "stunning_strike_grazed": (
                "Staggered (Stunning Strike)",
                "Speed halved and the next attack roll against this creature has Advantage until the start of the Monk's next turn.",
                "stunning_strike",
            ),
            "open_hand_addle": (
                "Addled (Open Hand)",
                "Cannot make Opportunity Attacks until the start of its next turn.",
                "flurry_of_blows",
            ),
            # Monsters → Hill Giant and Pirate Captain; Rules Glossary → Poisoned and
            # Charmed, rules/SRD_CC_v5.2.pdf.
            "hill_giant_trash_lob": (
                "Poisoned (Trash Lob)",
                "Disadvantage on attack rolls and ability checks until the end of its next turn.",
                "poison_spray",
            ),
            "pirate_charm": (
                "Charmed (Captain's Charm)",
                "Cannot attack the charmer or target it with harmful abilities until the start of the charmer's next turn.",
                "charm_person",
            ),
            # Monsters → Adult Black Dragon (p. 261), Ghost (p. 285), Sprite (p. 326) and
            # Stone Golem (p. 327), rules/SRD_CC_v5.2.pdf.
            "frightful_presence": (
                "Frightened (Frightful Presence)",
                "Disadvantage on attack rolls and ability checks while the dragon is in sight; cannot move closer to it. Until the end of this creature's next turn.",
                "fear",
            ),
            "horrific_visage": (
                "Frightened (Horrific Visage)",
                "Disadvantage on attack rolls and ability checks while the ghost is in sight; cannot move closer to it. Until the end of this creature's next turn.",
                "fear",
            ),
            "sprite_charm": (
                "Charmed (Enchanting Bow)",
                "Cannot attack the sprite or target it with harmful abilities until the end of this creature's next turn.",
                "charm_person",
            ),
            "stone_golem_slow": (
                "Slowed (Stone Golem)",
                "Half Speed, -2 AC and DEX saves, no Reactions, Action or Bonus Action only, 1 attack max.",
                "slow",
            ),
            "frosts_chill": (
                "Frost's Chill",
                "Speed reduced by 10 feet until the start of the Goliath's next turn.",
                "large_form",
            ),
        }
        if spell in _custom_status_effects:
            lbl, det, ic = _custom_status_effects[spell]
            effects.append(UnitEffectView(
                id=spell,
                label=lbl,
                detail=det,
                # What ends with the creature's own turns does not wait for `rounds`.
                remaining_rounds=effect.get("target_turn_ends", effect.get("rounds")),
                icon=ic,
            ))
            seen.add(spell)
            continue
        ability = ABILITIES.get(spell)
        if ability is None:
            effects.append(UnitEffectView(
                id=spell,
                label=spell.replace("_", " ").title(),
                detail="",
                remaining_rounds=effect.get("rounds"),
                icon="",
            ))
            seen.add(spell)
            continue
        label = ability.label
        if spell == 'alter_self':
            effects.append(UnitEffectView(id=spell, label='Alter Self', detail=effect['description'],
                icon='alter_self', remaining_rounds=unit.concentration_rounds_left))
            seen.add(spell)
            continue
        if spell == "blindness_deafness":
            label = effect["conditions"][0].title()
        if spell == "sleep":
            label = "Unconscious (Sleep)" if effect.get("stage") == "asleep" else "Incapacitated (Sleep)"
        detail = ability.description
        if spell == "mirror_image":
            detail = f"{effect['duplicates']} duplicates remaining. " + detail
        elif spell == "enhance_ability" and effect.get("ability"):
            ab = str(effect["ability"]).title()
            label = f"Enhance Ability ({ab})"
            detail = f"Advantage on {ab} ability checks."
        elif spell == "enlarge_reduce" and effect.get("mode"):
            mode = str(effect["mode"])
            label = "Enlarged" if mode == "enlarge" else "Reduced"
            detail = (
                "Size increased; Advantage on Strength checks & saves; +1d4 weapon damage."
                if mode == "enlarge"
                else "Size decreased; Disadvantage on Strength checks & saves; -1d4 weapon damage (min 1)."
            )
        elif spell == "calm_emotions" and effect.get("mode"):
            mode = str(effect["mode"])
            label = "Calm Emotions (Indifferent)" if mode == "indifferent" else "Calm Emotions"
            detail = (
                "Indifferent to hostile foes until it or an ally takes damage."
                if mode == "indifferent"
                else "Charmed and Frightened suppressed; immune to both."
            )
        elif spell == "silence":
            label = "Silenced"
            detail = "Deafened, immune to Thunder damage, and cannot cast Verbal spells."
        elif spell == "resistance" and effect.get("damage_type"):
            dtype = str(effect["damage_type"]).title()
            label = f"Resistance ({dtype})"
            detail = f"Reduce {dtype} damage taken by 1d4 once per turn."
        elif spell == "shillelagh":
            weapon = effect.get("weapon") or "Club/Staff"
            detail = f"Imbued {weapon}: uses spellcasting ability, upgraded die, Force or normal damage."
        elif spell == "bane":
            detail = "Subtract 1d4 from attack rolls and saving throws."
        elif spell == "divine_favor":
            detail = "Weapon attacks deal an extra 1d4 Radiant damage on a hit."
        elif spell == "expeditious_retreat":
            detail = "Can take the Dash action as a Bonus Action."
        elif spell == "hideous_laughter":
            label = "Hideous Laughter"
            detail = f"Prone & Incapacitated; cannot stand. WIS save DC {effect['dc']} at turn end and on damage (Advantage)."
        elif spell == "longstrider":
            detail = "+10 ft Speed."
        elif spell == "sanctuary":
            detail = f"Warded: attackers and damaging spells must pass WIS save DC {effect['dc']} or lose the attack/spell."
        elif spell == "darkvision":
            detail = "Darkvision out to 150 feet."
        elif spell == "heat_metal":
            item_lbl = effect.get("item_label") or "metal"
            detail = f"Red-hot {item_lbl}: caster can burn again as a Bonus Action within 60 ft."
        elif spell == "suggestion":
            mode = str(effect.get("mode") or "stand_down")
            mode_label = {
                "retreat": "Retreat",
                "stand_down": "Stand Down",
                "drop_withdraw": "Drop & Withdraw",
            }.get(mode, mode.replace("_", " ").title())
            label = f"Suggestion ({mode_label})"
            detail = f"Charmed and compelled to obey ({mode_label}). Ends if the caster or allies damage it."
        elif spell == "jump":
            detail = "Once per turn, spend 10 ft of movement to leap up to 30 ft."
        elif spell == "levitate":
            alt = unit.flight_altitude_feet
            label = f"Levitate ({alt} ft)"
            detail = (
                "Suspended 20 ft aloft: out of 5-ft melee reach; cannot walk horizontally unless pushing off scenery. Floats gently down when Concentration ends."
                if alt > 0
                else "Levitated at ground level (0 ft). Caster can raise you 20 ft."
            )
        elif spell == "spider_climb":
            detail = "Climb Speed equal to Speed across authored elevations and climb links; hands stay free."
        elif spell == "light":
            detail = "Shedding 20-ft Bright Light and 20-ft Dim Light (hands free)."
        elif spell == "dancing_lights":
            detail = "Hovering lights shedding 10-ft Dim Light (Concentration)."
        elif spell == "detect_magic":
            detail = "Sensing magical effects and spell schools within 30 ft (Concentration)."
        elif spell == "detect_thoughts":
            detail = "Sensing and reading surface thoughts within 30 ft (Concentration)."
        elif spell == "enthrall":
            detail = "Weaving distracting words (-10 Perception to failed listeners; Concentration)."
        elif spell == "disguise_self":
            persona = effect.get("persona")
            detail = (
                f"Disguised as {persona} (1 hour, no Concentration; Study Investigation vs Spell Save DC)."
                if persona
                else "Illusory disguise (1 hour, no Concentration; Study Investigation vs Spell Save DC)."
            )
        elif spell == "silent_image":
            detail = "Projecting a 15-ft Cube purely visual illusion (Concentration, up to 10 minutes)."
        elif spell == "speak_with_animals":
            detail = "Comprehending and speaking with Beasts (unlocks Parley with Beasts)."
        elif spell == "merge_with_shadows":
            label = "Merge with Shadows"
            detail = "Invisible until you take an action, Bonus Action, or Reaction."
        rounds = effect.get("rounds")
        if spell == "wind_walk":
            from srd.spells_l4_l6.wind_walk import status_detail
            detail, rounds = status_detail(unit, rounds or 0), None
        elif spell == "merge_with_shadows" or effect.get("permanent"):
            rounds = None
        if spell == "magic_jar":
            from srd.spells_l4_l6.magic_jar import status_detail as jar_detail
            detail, rounds = jar_detail(unit), None
        if effect.get("concentration"):
            source = next((u for u in roster if u.id == effect["source"]), None)
            rounds = source.concentration_rounds_left if source else rounds
        if spell == "color_spray":
            detail = "Blinded until the end of the caster's next turn."
            rounds = None
        effects.append(UnitEffectView(id=spell, label=label, detail=detail, remaining_rounds=rounds, icon=ability.icon,
            color=effect.get('color') if spell == 'faerie_fire' else None))
        seen.add(spell)
    for condition, (effect_id, detail, icon) in _BUFF_ROWS.items():
        if condition not in unit.conditions:
            continue
        if condition == "invisible" and unit.kind == "unseen_servant":
            continue
        if effect_id in seen or condition in unit.managed_conditions:
            continue
        ability = ABILITIES.get(effect_id)
        label = ability.label if ability else effect_id.replace("_", " ").title()
        remaining = _rounds_from_caster(unit.id, condition, roster)
        if remaining is None:
            remaining = unit.timed_conditions.get(condition)
        effects.append(
            UnitEffectView(
                id=effect_id,
                label=label,
                detail=detail,
                remaining_rounds=remaining,
                icon=icon,
            )
        )
        seen.add(effect_id)
    if unit.guiding_bolt_advantage_sides > 0:
        effects.append(
            UnitEffectView(
                id="guiding_bolt",
                label="Guiding Bolt",
                detail="Advantage on the next attack against this creature",
                remaining_rounds=unit.guiding_bolt_advantage_sides,
                icon="guiding_bolt",
            )
        )
        seen.add("guiding_bolt")
    concentrating = unit.concentrating_ability
    if concentrating and concentrating not in seen:
        ability = ABILITIES.get(concentrating)
        if ability is not None:
            effects.insert(
                0,
                UnitEffectView(
                    id=ability.id,
                    label=f"Concentrating: {ability.label}",
                    detail="Concentration",
                    remaining_rounds=unit.concentration_rounds_left,
                    icon=ability.icon,
                ),
            )
            seen.add(ability.id)
    for mark in unit.mastery_marks:
        effects.append(UnitEffectView(id=f'mastery:{mark["kind"]}:{mark["source"]}:{mark.get("target", "")}',
            label=mark['kind'].title(), detail={'sap':'Disadvantage on next attack before source turn.',
                'slow':'Speed reduced by 10 feet until source turn.',
                'vex':'Advantage on next attack against marked target.'}[mark['kind']]))
    if unit.dragging:
        effects.append(UnitEffectView(id='dragging',label='Dragging',detail='Held creatures move with you; extra movement may apply.'))
    from srd.epic_boons import unit_in_dim_or_dark
    from srd.feature_rules import has_feat as _eff_has_feat
    if _eff_has_feat(unit, "boon_of_the_night_spirit") and unit_in_dim_or_dark(unit, session=session):
        effects.append(
            UnitEffectView(
                id="shadowy_form",
                label="Shadowy Form",
                detail="In Dim Light or Darkness: Resistance to all damage except Psychic and Radiant.",
                remaining_rounds=None,
                icon="merge_with_shadows",
            )
        )
        seen.add("shadowy_form")
    covered = set(_BUFF_ROWS) | set(unit.managed_conditions) | {"hidden"}
    for condition in unit.conditions:
        if condition in covered or condition in seen:
            continue
        seen.add(condition)
        effects.append(UnitEffectView(id=condition, label=condition.replace("_", " ").title(),
            detail="Active condition", remaining_rounds=unit.timed_conditions.get(condition), icon=""))
    # Guarantee unique UnitEffectView.id values so React lists never collide on keys.
    deduped: list[UnitEffectView] = []
    emitted_ids: set[str] = set()
    for item in effects:
        if item.id in emitted_ids:
            continue
        emitted_ids.add(item.id)
        deduped.append(item)
    return deduped


def sneak_implicit_effects(
    attacker: Unit,
    defender: Unit,
    *,
    already_used: bool,
    advantage: bool,
) -> tuple[bool, list[ImplicitEffectView]]:
    """Sneak Attack if this weapon hit would add dice (flank/behind or Advantage).

    Classes → Rogue → Sneak Attack, rules/SRD_CC_v5.2.pdf. Advantage is the
    effective preview after the attack's modifiers cancel.
    """
    if not has_sneak_attack(attacker):
        return False, []
    check = evaluate_sneak(
        attacker,
        defender,
        defender_facing=defender.facing,
        already_used=already_used,
        advantage=advantage,
    )
    if not check.applied:
        return False, []
    return True, [ImplicitEffectView(id="sneak_attack", label="Sneak Attack")]
