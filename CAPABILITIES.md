# Capability inventory

Generated from the backend action schema and ability catalog by `scripts/capabilities.py`.
Run with `--write` to refresh; root verification rejects stale output.

Implemented means the catalog enables a bounded resolver; it does not certify every
class, level, target, persistence path, or player journey. Disabled means the catalog
provides an explicit combat-activation limitation. Passive/context rows describe
implemented character features separately; runtime resource/target restrictions still apply.

## Backend player intents

`accept_defeat`, `arm`, `attack`, `cancel_move`, `cast`, `confirm_deployment`, `cunning_hide`, `dash`, `decide`, `deploy`, `deselect`, `disengage`, `dodge`, `end_turn`, `escape`, `flight_cancel`, `flight_move`, `hide`, `initiative_order`, `level_up`, `move`, `search`, `select`, `settle_combat`, `settle_move`, `spell_choices`, `world`

## Catalog

| ID | Status | Current limitation |
| --- | --- | --- |
| `abjure_foes` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `acid_arrow` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `acid_splash` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `action_surge` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `adrenaline_rush` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `aid` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `alarm` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `alchemists_fire` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `alter_self` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `alter_self_change` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `alter_self_strike` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `animal_friendship` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `animal_messenger` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `animate_dead` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `animate_objects` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `animated_object_slam` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `antilife_shell` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `antimagic_field` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `antipathy_sympathy` | disabled | Antipathy/Sympathy requires a 1-hour casting time outside combat (or cast via Wish). |
| `arcane_eye` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `arcane_hand` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `arcane_hand_command` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `arcane_lock` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `arcane_recovery` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `arcane_sword` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `arcane_sword_strike` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `arcanists_magic_aura` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `attack_ice` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `augury` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `aura_of_life` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `authored_interaction` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `awaken` | disabled | 8-hour casting time — cast outside combat during exploration. |
| `bane` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `banishment` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `bardic_inspiration` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `barkskin` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `beacon_of_hope` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `befuddlement` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `bestow_curse` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `black_tentacles` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `black_tentacles_escape` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `blade_barrier` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `bless` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `blight` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `blindness_deafness` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `blink` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `blink_steps` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `blur` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `boots_of_speed_click` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `breath_weapon` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `brutal_strike` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `burning_hands` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `call_lightning` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `call_lightning_bolt` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `calm_emotions` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `cast_scroll` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `chain_lightning` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `charm_monster` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `charm_person` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `chill_touch` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `chromatic_orb` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `circle_of_death` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `circlet_scorching_ray` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `clairvoyance` | disabled | Cast outside combat (10-minute casting time). |
| `cloak_invisibility_activate` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `cloudkill` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `clouds_jaunt` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `color_spray` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `command` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `command_animated_object` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `command_undead` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `command_unseen_servant` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `commune` | disabled | Commune requires a 1-minute (or 11-minute Ritual) casting time during exploration. |
| `commune_with_nature` | disabled | Casting Time is 1 minute or Ritual — cast in exploration (Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105). |
| `comprehend_languages` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `compulsion` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `compulsion_direct` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `cone_of_cold` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `confusion` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `conjure_animals` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `conjure_celestial` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `conjure_celestial_move` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `conjure_elemental` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `conjure_fey` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `conjure_fey_command` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `conjure_minor_elementals` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `conjure_woodland_beings` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `conjure_woodland_beings_disengage` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `contact_other_plane` | disabled | Cast outside combat (1-minute or Ritual casting time; Contact Patron auto-succeeds). |
| `contagion` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `contingency` | disabled | Contingency has a 10-minute casting time and cannot be cast during combat (Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105). |
| `continual_flame` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `control_water` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `control_water_escape` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `control_water_repeat` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `countercharm` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `counterspell` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `create_food_and_water` | disabled | Cast outside combat to conjure 45 lb of food and 30 gallons of water. |
| `create_or_destroy_water` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `create_undead` | disabled | Casting Time is 1 minute (nighttime only) — cast in exploration (Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105). |
| `create_undead_command` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `creation` | disabled | 1-minute casting time — cast outside combat during exploration. |
| `cunning_action` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `cunning_action_disengage` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `cunning_action_hide` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `cure_wounds` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dancing_lights` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `darkness` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `darkvision` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `daylight` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `death_ward` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `deft_explorer` | passive/context | Ranger advancement expertise/language choices are implemented; no combat activation. |
| `delayed_blast_fireball` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `delayed_blast_fireball_detonate` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `delayed_blast_fireball_throw` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `detect_evil_and_good` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `detect_magic` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `detect_poison_and_disease` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `detect_thoughts` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dimension_door` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `disguise_self` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `disintegrate` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dispel_break_enchantment` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dispel_dismissal` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dispel_evil_and_good` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dispel_magic` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dissonant_whispers` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `divination` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `divine_favor` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `divine_intervention` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `divine_sense` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `divine_smite` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `divine_spark_harm` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `divine_spark_heal` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `divine_spark_necrotic` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `divine_word` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dominate_beast` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dominate_beast_command` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dominate_beast_reaction` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dominate_monster` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dominate_monster_command` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dominate_person` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `draconic_flight` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dragon_breath` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dragon_rend` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dragon_wings` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dragons_breath` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `dream` | disabled | Dream requires a 1-minute casting time during exploration. |
| `drink_antitoxin` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `druidcraft` | presentation-only | Sound/visual feedback only; spends its configured action. |
| `earthquake` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `earthquake_escape` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `eat_goodberry` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `eldritch_blast` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `elementalism` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `elixir_of_health` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `end_dragon_wings` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `end_etherealness` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `end_gaseous_form` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `end_holy_nimbus` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `end_sacred_weapon` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `enhance_ability` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `enlarge_reduce` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `ensnaring_strike` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `entangle` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `enthrall` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `escape_entangle` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `escape_grapple_acrobatics` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `escape_grapple_athletics` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `escape_web` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `etherealness` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `exhale_dragon_breath` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `exit_meld_into_stone` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `expeditious_dash` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `expeditious_retreat` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `expertise` | passive/context | Skill-check bonus and creator/advancement choices are implemented; no combat activation. |
| `extend_rage` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `extinguish_burning` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `eyebite` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `eyebite_gaze` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fabricate` | disabled | Casting time is 10 minutes; cast outside combat. |
| `faerie_fire` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `faithful_hound` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `faithful_hound_move` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `false_life` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `familiar_dismiss` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `familiar_help` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `familiar_reappear` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fast_hands_alchemists_fire` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fast_hands_oil_flask` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fast_hands_wand_magic_missiles` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fast_hands_wand_magic_missiles_2` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fast_hands_wand_magic_missiles_3` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fear` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `feather_fall` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fiendish_resilience` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `find_familiar` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `find_steed` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `find_the_path` | disabled | Find the Path takes 1 minute to cast and can only be cast during exploration. |
| `find_traps` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `finger_of_death` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fire_bolt` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fire_shield` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fire_storm` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fireball` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `flame_blade` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `flame_blade_attack` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `flame_strike` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `flame_tongue_toggle` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `flaming_sphere` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `flesh_to_stone` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `floating_disk` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `flurry_of_blows` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fly` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `fog_cloud` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_convert_slot` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_convert_slot_2` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_convert_slot_3` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_convert_slot_4` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_convert_slot_5` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_convert_slot_6` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_convert_slot_7` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_convert_slot_8` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_convert_slot_9` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_create_slot` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_create_slot_2` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_create_slot_3` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_create_slot_4` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_create_slot_5` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `font_of_inspiration` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `forbiddance` | disabled | Casting Time is 10 minutes or Ritual — cast in exploration (Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105). |
| `forcecage` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `foresight` | disabled | Foresight requires a 1-minute casting time outside combat. |
| `free_restraint` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `freedom_of_movement` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `freezing_sphere` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `freezing_sphere_hurl` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `gaseous_form` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `geas` | disabled | Geas takes 1 minute to cast, so it cannot be cast in combat. |
| `gentle_repose` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `giant_insect` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `giant_insect_command` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `giant_insect_poison_jab` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `giant_insect_venomous_spew` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `giant_insect_web_bolt` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `glibness` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `globe_of_invulnerability` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `glyph_of_warding` | disabled | Inscribe outside combat (1-hour casting time); armed glyphs trigger automatically. |
| `goodberry` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `grapple` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `grease` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `greater_invisibility` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `greater_restoration` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `guardian_of_faith` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `guards_and_wards` | disabled | 1-hour casting time (exploration cast only) |
| `guidance` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `guiding_bolt` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `gust_of_wind` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `hallow` | disabled | Hallow requires a 24-hour casting time during exploration (Longer Casting Times, rules/SRD_CC_v5.2.1.pdf p. 105). |
| `hallucinatory_terrain` | disabled | Casting Time is 10 minutes — cast in exploration (Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105). |
| `hallucinatory_terrain_study` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `harm` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `haste` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `hat_disguise_self` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `heal` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `healing_word` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `heat_metal` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `heat_metal_burn` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `hellish_rebuke` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `helm_comprehend_languages` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `helm_detect_thoughts` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `helm_suggestion` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `heroes_feast` | disabled | Heroes' Feast requires a 10-minute casting time and 1 hour to dine during exploration. |
| `heroism` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `hex` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `hideous_laughter` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `hold_monster` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `hold_person` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `holy_aura` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `holy_nimbus` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `hunters_mark` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `hurl_flame` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `hypnotic_pattern` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `ice_knife` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `ice_storm` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `identify` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `illusory_script` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `incendiary_cloud` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `incendiary_cloud_steer` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `indomitable` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `inflict_wounds` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `innate_sorcery` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `insect_plague` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `instant_summons` | disabled | Instant Summons takes 1 minute (or 11 minutes as a Ritual) to cast and can only be cast during exploration. |
| `intimidating_presence` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `invisibility` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `irresistible_dance` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `irresistible_dance_collect` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `jack_of_all_trades` | passive/context | Bard skill-check passive is implemented; no combat activation. |
| `javelin_of_lightning_bolt` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `jump` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `jump_leap` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `knock` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `lands_aid` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `large_form` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `lay_on_hands` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `legend_lore` | disabled | Legend Lore requires a 10-minute casting time during exploration. |
| `lesser_restoration` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `levitate` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `levitate_altitude` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `light` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `lightning_bolt` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `locate_animals_or_plants` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `locate_creature` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `locate_object` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `longstrider` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mage_armor` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mage_hand` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `magic_circle` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `magic_jar` | disabled | Magic Jar takes 1 minute to cast and can only be cast during exploration. |
| `magic_jar_body` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `magic_jar_possess` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `magic_jar_return` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `magic_missile` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `magic_mouth` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `magic_weapon` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `magical_cunning` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `major_image` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `martial_arts_strike` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mass_cure_wounds` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mass_heal` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mass_healing_word` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mass_suggestion` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `maze` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `maze_escape` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `meld_into_stone` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mending` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `merge_with_shadows` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `message` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `metamagic_careful` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `metamagic_distant` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `metamagic_empowered` | disabled | Offered automatically on its rolled trigger. |
| `metamagic_extended` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `metamagic_heightened` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `metamagic_quickened` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `metamagic_seeking` | disabled | Offered automatically on its rolled trigger. |
| `metamagic_subtle` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `metamagic_transmuted` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `metamagic_twinned` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `meteor_swarm` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mind_blank` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mind_spike` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `minor_illusion` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mirror_image` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mislead` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `mislead_move` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `misty_step` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `modify_memory` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `modify_memory_narrate` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `moonbeam` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `move_conjure_animals` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `move_dancing_lights` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `move_earth` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `move_earth_next` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `move_flaming_sphere` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `move_major_image` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `move_moonbeam` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `move_natures_sanctuary` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `move_silent_image` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `natural_recovery_cast` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `nature_magician` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `natures_sanctuary` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `natures_veil` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `nondetection` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `oil_flask` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `overchannel` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `pact_of_the_blade` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `parley_beasts` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `pass_without_trace` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `passwall` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `patient_defense` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `pearl_of_power_recover` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `phantasmal_force` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `phantasmal_killer` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `phantom_steed` | disabled | Cast outside combat (1-minute or Ritual casting time). |
| `planar_ally` | disabled | Casting takes 10 minutes. Cast during exploration. |
| `planar_binding` | disabled | 1-hour casting time - cast outside combat to bind a Celestial, Elemental, Fey, or Fiend. |
| `plant_crossing` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `plant_growth` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `poison_spray` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `polymorph` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_greater_healing` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_healing` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_fire_giant_strength` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_flying` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_frost_giant_strength` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_heroism` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_hill_giant_strength` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_invisibility` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_invulnerability` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_resistance_acid` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_resistance_cold` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_resistance_fire` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_resistance_lightning` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_resistance_poison` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_speed` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_vitality` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_of_water_breathing` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_superior_healing` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `potion_supreme_healing` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `power_word_heal` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `power_word_kill` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `power_word_stun` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `prayer_of_healing` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `preserve_life` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `prestidigitation` | presentation-only | Sound/visual feedback only; spends its configured action. |
| `prismatic_spray` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `prismatic_wall` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `prismatic_wall_strike` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `private_sanctum` | disabled | Casting time is 10 minutes; cast outside combat. |
| `produce_flame` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `programmed_illusion` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `programmed_illusion_dispel` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `programmed_illusion_study` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `protection_from_energy` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `protection_from_evil_and_good` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `protection_from_poison` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `purify_food_and_drink` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `quivering_palm_end` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `rage` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `raise_dead` | disabled | Raise Dead requires a 1-hour casting time outside combat. |
| `ray_of_enfeeblement` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `ray_of_frost` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `ray_of_sickness` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `redirect_gust_of_wind` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `regenerate` | disabled | Regenerate requires a 1-minute casting time outside combat (or cast via Wish). |
| `reincarnate` | disabled | Reincarnate requires a 1-hour casting time outside combat. |
| `release_grapple` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `remove_curse` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `resilient_sphere` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `resistance` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `resurrection` | disabled | Resurrection requires a 1-hour casting time outside combat (or cast via Wish). |
| `retaliation` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `retrieve_weapon` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `reverse_gravity` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `revivify` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `rod_resurrection_heal` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `rope_trick` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `sacred_flame` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `sanctuary` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `scholar` | passive/context | Wizard advancement expertise choice is implemented; no combat activation. |
| `scorching_ray` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `scrying` | disabled | Casting Time is 10 minutes — cast in exploration (Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105). |
| `searing_smite` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `second_wind` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `secret_chest` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `secret_chest_dismiss` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `secret_chest_recall` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `see_invisibility` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `seeming` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `seeming_study` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `sending` | disabled | Cast outside combat to send a 25-word telepathic message to a distant creature. |
| `shake_awake` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `shatter` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `shield` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `shield_of_faith` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `shillelagh` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `shining_smite` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `shocking_grasp` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `silence` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `silent_image` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `sleep` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `sleet_storm` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `slow` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `sorcerous_burst` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `sorcery_incarnate` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `spare_the_dying` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `speak_with_animals` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `speak_with_dead` | disabled | Cast outside combat on an intact non-Undead corpse. |
| `speak_with_plants` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `spider_climb` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `spike_growth` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `spirit_guardians` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `spiritual_weapon` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `stabilize` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `staff_healing_cure` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `staff_healing_mass` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `staff_healing_restoration` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `staff_power_cone_of_cold` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `staff_power_fireball` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `staff_power_magic_missile` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `stand` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `starry_wisp` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `steady_aim` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `steed_fell_glare` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `steed_fey_step` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `steed_healing_touch` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `step_of_the_wind` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `stinking_cloud` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `stone_shape` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `stonecunning` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `stoneskin` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `storm_of_vengeance` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `suggestion` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `summon_dragon` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `sunbeam` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `sunbeam_bolt` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `sunburst` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `superior_defense` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `tactical_master` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `tactical_mind` | passive/context | Optional failed ability-check bonus in combat and exploration; shares Second Wind and spends only on success. |
| `telekinesis` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `telekinesis_exert` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `telepathic_bond` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `telepathic_bond_signal` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `teleportation_circle` | disabled | Teleportation Circle has a 1-minute casting time and cannot be cast during combat (Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105). |
| `thaumaturgy` | presentation-only | Sound/visual feedback only; spends its configured action. |
| `throw_holy_water` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `thunderwave` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `time_stop` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `tiny_hut` | disabled | Cast outside combat (1-minute or Ritual casting time). |
| `tireless` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `toggle_drag` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `tongues` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `transfer_hex` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `transport_via_plants` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `tree_stride` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `tree_stride_step` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `true_resurrection` | disabled | True Resurrection requires a 1-hour casting time outside combat. |
| `true_seeing` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `true_strike` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `tsunami` | disabled | Tsunami requires a 1-minute casting time outside combat (or cast via Wish). |
| `tsunami_swim` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `turn_undead` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `uncanny_metabolism` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `unseen_servant` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `unseen_servant_dismiss` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `vampiric_touch` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `vampiric_touch_strike` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `vicious_mockery` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `vitriolic_sphere` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wake` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wall_of_fire` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wall_of_force` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wall_of_ice` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wall_of_stone` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wall_of_thorns` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wand_fireballs` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wand_lightning_bolts` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wand_magic_missiles` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wand_magic_missiles_2` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wand_magic_missiles_3` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wand_web` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `warding_bond` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `water_breathing` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `water_walk` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `web` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `weird` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wholeness_of_body` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wild_companion` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wild_resurgence_shape` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wild_resurgence_slot` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wild_shape` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wild_shape_end` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wind_walk` | disabled | Wind Walk takes 1 minute to cast and can only be cast during exploration. |
| `wind_walk_cloud` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wind_walk_height` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wind_walk_revert` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wind_wall` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `winged_boots_fly` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `wish` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `word_of_recall` | implemented | Bounded catalog resolver; see tests and PLAN.md. |
| `zone_of_truth` | implemented | Bounded catalog resolver; see tests and PLAN.md. |

## Engine boundaries

- Implemented slices: Action/Bonus Action/Reaction resources, automatic opportunity attacks,
  Dash/Dodge/Disengage, Hide/Search and concealment, selected saves/conditions,
  L1–L6 slot resources and Pact Magic, Concentration, Wild Shape, and persistent adventure resources.
- Progression slices (L1–L12 across all 12 SRD 5.2 classes): sequential L1–L12 advancement, ASI/feats,
  Short Rest Hit Point Dice, and feature-specific class recovery across Barbarian, Bard, Cleric, Druid,
  Fighter, Monk, Paladin, Ranger, Rogue, Sorcerer, Warlock, and Wizard (including Arcane Recovery,
  Natural Recovery, Sorcerous Restoration, Second Wind, Action Surge, Rage, Channel Divinity, Wild Shape,
  Focus Points, and Pact Magic; see `docs/c5-progression.md`, `tests/test_c5_l6_l12_progression.py`,
  `tests/test_c5_l6_12_classes.py`, and `tests/test_c5_non_quartet_journeys.py`).
- Status spell slice: source-owned effects, Sleep sphere/Color Spray cone previews,
  contextual wake/escape/stand/grapple/stabilize actions, Fog Cloud and Entangle areas with independent lifetimes.
- Combat primitives: death saves/stabilization/instant death, typed defenses and vulnerability, common Weapon Mastery,
  implemented Use/Skip decisions and healing allocation, cover AC/save modifiers, shared tactical sight and discovery stops.
- C1/C4/C5 twelve-class L1–L12 coverage (bounded): Champion critical/Athletics/Initiative/post-critical movement;
  creator, advancement, and Long Rest Weapon Mastery choices; Alert, Magic Initiate (Cleric/Druid/Wizard),
  Savage Attacker, Skilled, and Grappler; Fighting Styles (including Blessed/Druidic Warrior); Rogue/Thief,
  Bard/Lore, Life Cleric, Devotion Paladin, Hunter Ranger, Evoker Wizard, Berserker Barbarian, Draconic Sorcerer
  (all ten Metamagic options including Subtle Spell), Circle of the Land Druid (Land's Aid, Wild Companion Owl
  familiar, Primal Order, Druidic, Herbalism Kit), Monk/Warrior of the Open Hand (`srd/c5_monk.py`,
  `game_c5_monk.py`), and Warlock/Fiend Patron (`srd/c5_warlock.py`, `game_c5_warlock.py`;
  `tests/test_c5_monk_warlock.py`).
- Species traits & innate spells (all 9 SRD 5.2 species, bounded): Dragonborn, Dwarf, Elf (Drow/High/Wood),
  Gnome (Forest/Rock), Goliath, Halfling, Human, Orc, and Tiefling (Abyssal/Chthonic/Infernal) traits and
  L1/L3/L5 innate spells with free 1/LR casts and slot compatibility (`srd/c5_species.py`,
  `game_c5_species.py`, `tests/test_c5_species_traits.py`, `docs/c5-progression.md`).
- C2/W4/C5 spells & W7 equipment (bounded): all 135/135 ten-class L0–L2 C2 spells are verified (replacing the
  historical 107 + 28 split; 0 combat or W4 utility/ritual spells pending; `docs/c2-spell-audit.md`), and
  expanded C5 adds the 4 remaining Warlock/off-list L0–L2 spells (`Eldritch Blast`, `Hex`, `Hellish Rebuke`,
  `Phantasmal Force`) for 139/139 eligible L0–L2 spells (`docs/c2-spell-inventory.md`), plus 42/42 L3 spells
  (`tests/test_c5_level_five.py`, `tests/test_c5_l3_remaining.py`), and all
  103 L4–L6 spells printed in the PDF (34 + 38 + 31; `srd/spell_matrix/`,
  `tests/test_spell_matrix_l4_l6.py`, `tests/test_milestone_coverage.py`), 36 of 53 Level 7–9 SRD 5.2 spells
  (35 in `srd/spells_l7_l9/` incl. primary SRD `Wish` L0–L8 duplication + `Etherealness` in `srd/c5_tier4.py`,
  reconciled with 17 explicit deferred `gap` rows `TKT-210`..`TKT-226` in `srd/spell_matrix/` & `docs/c5-l7-l9-spell-matrix.md`;
  `tests/test_c5_l7_l9_spells.py`, `tests/test_spell_matrix_l7_l9.py`), playable Spell Scrolls (`tests/test_c5_scrolls_and_previews.py`),
  SRD armor training/consequences, single-weapon free draw/stow, and seven typed SRD traps.
- Open L4–L6 spell limits (`docs/c5-l4-l6-spell-matrix.md`): Magic Jar and Wind Walk borrow icons (`TKT-146`);
  `TKT-145` (Blackmarsh district exploration) and `TKT-147` (combat `Divination`/`Secret Chest`) are closed.
- All seventeen SRD 5.2 feats (4 Origin, 2 General, 4 Fighting Style, and all 7 Level 19+ Epic Boons
  with ability score cap 30: Combat Prowess, Dimensional Travel, Fate, Irresistible Offense, Spell Recall,
  the Night Spirit, and Truesight) are offered and resolved (`srd/epic_boons.py`, `game_epic_boons.py`,
  `tests/test_epic_boon_feats.py`, `tests/test_tkt117_origin_feats.py`, `tests/test_c1_grappler.py`,
  `tests/test_tkt119_fighting_styles.py`, `tests/test_milestone_coverage.py`).
- Blackmarsh exploration healing from any owned slot level, keyboard-only arena play, and opt-in combat
  autosaves that resume or rewind a fight after a restart (`docs/live-combat-checkpoints.md`).
- W4 authored NPC/guard reactions & district utility (bounded): declared IR reaction rules
  (`disguise_present`, `suspicious_sound`, `visible_casting`, `bright_light`, `theft`, `hostile_act`),
  witnesses, cached recognition checks (`Disguise Self` / `Alter Self`), exploration `Subtle Spell`, and
  `WorldSnapshot` persistence in Drowned Mill and Hollowbeck (`adventure/w4_reactions.py`,
  `tests/test_w4_reactions_and_metadata.py`, `docs/writing/w4-reactions-review.md`), alongside Blackmarsh
  district W4 utility extensions (`adventure/district_w4.py`, `tests/test_district_w4_utility.py`).
- Presentation: camera yaw, billboards and playback timing. Water uses authored difficult terrain; elevation tints do not author heights.
- Individual Initiative and source/target turn timing run after normal formation confirmation; diagnostic fixtures can retain side turns.
- C3 Wild Shape: Wolf and Rat from Druid level 2, plus Black Bear from level 4, with persistent known forms.
- Still pending / retained boundaries: non-core subclasses, full L13–L20 adventure campaign play,
  future district-specific authored NPC reactions outside declared Drowned Mill and Hollowbeck rules;
  unverified end-to-end player journeys (bounded catalog, unit, and fixture coverage does not certify full
  SRD rules or every class/level/adventure journey); general flight/falling, WebSockets, and
  strategic/campaign maps.
- Normal combat starts with backend-owned placement/swapping in a 3×3 deployment zone;
  confirmation starts Initiative. Diagnostic fixtures can skip deployment.
- Portable individual character XP, named-party continuity, stored spell choices and
  sequential L1–L12 advancement persist through the implemented selection flow.
  Class level/HP does not imply all features of that level are implemented.

Detailed slice limits and acceptance work remain in [PLAN.md](PLAN.md).

This work includes material from the System Reference Document 5.2.1 (“SRD 5.2.1”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

A local copy of that document is `rules/SRD_CC_v5.2.1.pdf`.

This engine adapts SRD 5.2.1 rules for a grid-based isometric tactical battle module (REST backend, isometric visualizer, 8-direction billboard facing, and playback timing). Those presentation and software pieces are original. Mechanical resolution is intended to follow SRD 5.2.1; remaining Battle-Brothers-lite stand-ins are listed in `PLAN.md` and must be replaced, not treated as house rules by default.

Do not add any other attribution to Wizards of the Coast LLC or its parent or affiliates. This project may be described as “compatible with fifth edition” or “5E compatible.” It is not an official Wizards product. CC-BY-4.0 does not license trademarks; do not use Dungeons & Dragons, D&D, or Wizards logos or trade dress.

CC-BY-4.0 section 5 includes a Disclaimer of Warranties and Limitation of Liability.

This work includes material adapted from “Blackmarsh” (Version 11), © 2011 Robert S. Conley, Bat in the Attic Games, available at https://www.batintheattic.com/blackmarsh.php. Blackmarsh is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode. Changes were made: the text was rewritten and expanded, the maps were redrawn, and the rules content was replaced. This work is not affiliated with or endorsed by Robert S. Conley or Bat in the Attic Games.

The Blackmarsh source files are in `story/Blackmarsh/`; `assets/blackmarsh/ATTRIBUTION.md` records which pictures adapt its maps. The disclaimer in CC-BY-4.0 section 5 applies to this material too.
