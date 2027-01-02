# Gear, Magic Items & 3D Asset Parity Report

Generated from `content/items/registry.json` (`rules/SRD_CC_v5.2.1.pdf`) by `scripts/gear_parity.py`.

## Summary

- **Total registered items:** `300` (plus dynamic L0–L9 `spell_scroll:<spell_id>` entries)
- **Active declarative waves:** `wave_02_workshop_gear`
- **3D model status:** dedicated `146` · tinted stand-in `93` · plain stand-in `4` · 2D icon-only `57`
- **Categories:** apparel `46`, armor `76`, consumable `6`, gear `9`, potion `20`, rod `1`, shield `19`, staff `3`, wand `7`, weapon `110`, wondrous `3`
- **Playable workshop 3D outfits wired / total:** `61` / `61` (`0` unwired · `14` non-equipment excluded)
- **Playable workshop 3D held meshes wired / total:** `85` / `85` (`0` unwired · `5` non-equipment excluded)
- **Workshop 3D standalone head/cloak pieces wired:** `19`

## Items Using Stand-In or Shader-Tinted 3D Models (Dedicated 3D Backlog)

| Item ID | Name | Rarity | Status | Base 3D Mesh | Shader FX |
| --- | --- | --- | --- | --- | --- |
| `cloak_of_invisibility` | Cloak of Invisibility | legendary | `tinted_standin` | `cloak:cloak_tattered_dark_over_legs_gothic_over_cuirass_gothic_over_spaulders_gothic_over_surcoat_tattered_crimson` | `arcane` |
| `bolzak_acid_mantle` | Bolzak Viz-Treated Acid Mantle | rare | `tinted_standin` | `cloak:cloak_kinkaris_over_mail_riveted_over_belt_plain` | `acid` |
| `cloak_of_displacement` | Cloak of Displacement | rare | `tinted_standin` | `cloak:cloak_naomi_over_gown_naomi_over_belt_naomi` | `arcane` |
| `circlet_of_blasting` | Circlet of Blasting | uncommon | `tinted_standin` | `head:circlet_naomi_in_naomi` | `fire` |
| `cloak_of_elvenkind` | Cloak of Elvenkind | uncommon | `tinted_standin` | `cloak:cloak_green_hood_down_in_woodland_druid` | `stealth` |
| `cloak_of_protection` | Cloak of Protection | uncommon | `tinted_standin` | `cloak:cloak_marcher_half` | `plus1` |
| `cloak_of_the_manta_ray` | Cloak of the Manta Ray | uncommon | `tinted_standin` | `cloak:cloak_tattered_sea_over_skirt_tattered_sea_over_shirt_scale_over_belt_scale` | `water` |
| `hat_of_disguise` | Hat of Disguise | uncommon | `tinted_standin` | `head:beret_feathered_in_bard` | `arcane` |
| `headband_of_intellect` | Headband of Intellect | uncommon | `tinted_standin` | `head:circlet_shore_shell` | `arcane` |
| `helm_of_comprehending_languages` | Helm of Comprehending Languages | uncommon | `tinted_standin` | `head:helm_barbute_in_half_plate` | `plus1` |
| `helm_of_telepathy` | Helm of Telepathy | uncommon | `tinted_standin` | `head:helm_sun_guard` | `arcane` |
| `hat_of_many_spells` | Hat of Many Spells | very_rare | `tinted_standin` | `head:hood_raised` | `arcane` |
| `plate_plus3` | +3 Plate Armor | legendary | `tinted_standin` | `outfit:harness` | `plus3` |
| `studded_leather_plus3` | +3 Studded Leather Armor | legendary | `tinted_standin` | `outfit:studded` | `plus3` |
| `breastplate` | Breastplate | mundane | `standin` | `outfit:as_fighter` | `none` |
| `ring_mail` | Ring Mail | mundane | `standin` | `outfit:mail` | `none` |
| `breastplate_plus1` | +1 Breastplate | rare | `tinted_standin` | `outfit:as_fighter` | `plus1` |
| `chain_mail_plus1` | +1 Chain Mail | rare | `tinted_standin` | `outfit:mail_gambeson` | `plus1` |
| `chain_shirt_plus1` | +1 Chain Shirt | rare | `tinted_standin` | `outfit:tunic_mail` | `plus1` |
| `half_plate_plus1` | +1 Half Plate Armor | rare | `tinted_standin` | `outfit:half_plate` | `plus1` |
| `plate_plus1` | +1 Plate Armor | rare | `tinted_standin` | `outfit:harness` | `plus1` |
| `studded_leather_plus1` | +1 Studded Leather Armor | rare | `tinted_standin` | `outfit:studded` | `plus1` |
| `adamantine_half_plate` | Adamantine Half Plate Armor | uncommon | `tinted_standin` | `outfit:half_plate` | `adamantine` |
| `adamantine_plate` | Adamantine Plate Armor | uncommon | `tinted_standin` | `outfit:harness` | `adamantine` |
| `mithral_half_plate` | Mithral Half Plate Armor | uncommon | `tinted_standin` | `outfit:half_plate` | `mithral` |
| `mithral_plate` | Mithral Plate Armor | uncommon | `tinted_standin` | `outfit:harness` | `mithral` |
| `half_plate_plus2` | +2 Half Plate Armor | very_rare | `tinted_standin` | `outfit:half_plate` | `plus2` |
| `plate_plus2` | +2 Plate Armor | very_rare | `tinted_standin` | `outfit:harness` | `plus2` |
| `studded_leather_plus2` | +2 Studded Leather Armor | very_rare | `tinted_standin` | `outfit:studded` | `plus2` |
| `rod_of_resurrection` | Rod of Resurrection | legendary | `tinted_standin` | `held:staff_owl` | `radiant` |
| `shield_plus2` | +2 Shield | rare | `tinted_standin` | `held:shield_kite_cross` | `plus2` |
| `sentinel_shield` | Sentinel Shield | uncommon | `tinted_standin` | `held:shield_heater_sun` | `plus1` |
| `shield_plus1` | +1 Shield | uncommon | `tinted_standin` | `held:shield_heater` | `plus1` |
| `shield_of_the_cavalier` | Shield of the Cavalier | very_rare | `tinted_standin` | `held:shield_sun_heater` | `plus2` |
| `shield_plus3` | +3 Shield | very_rare | `tinted_standin` | `held:shield_sun_heater` | `plus3` |
| `spellguard_shield` | Spellguard Shield | very_rare | `tinted_standin` | `held:shield_sea_wheel` | `arcane` |
| `staff_of_healing` | Staff of Healing | rare | `tinted_standin` | `held:staff_blossom` | `radiant` |
| `staff_of_power` | Staff of Power | very_rare | `tinted_standin` | `held:staff_sapphire` | `arcane` |
| `staff_of_striking` | Staff of Striking | very_rare | `tinted_standin` | `held:staff_antler` | `force` |
| `wand_of_fireballs` | Wand of Fireballs | rare | `tinted_standin` | `held:crystal_focus` | `fire` |
| `wand_of_lightning_bolts` | Wand of Lightning Bolts | rare | `tinted_standin` | `held:crystal_focus` | `lightning` |
| `wand_of_the_war_mage_plus2` | Wand of the War Mage, +2 | rare | `tinted_standin` | `held:crystal_focus` | `plus2` |
| `wand_of_magic_missiles` | Wand of Magic Missiles | uncommon | `standin` | `held:crystal_focus` | `force` |
| `wand_of_the_war_mage_plus1` | Wand of the War Mage, +1 | uncommon | `tinted_standin` | `held:crystal_focus` | `plus1` |
| `wand_of_web` | Wand of Web | uncommon | `standin` | `held:crystal_focus` | `stealth` |
| `wand_of_the_war_mage_plus3` | Wand of the War Mage, +3 | very_rare | `tinted_standin` | `held:crystal_focus` | `plus3` |
| `dagger_plus2` | +2 Dagger | rare | `tinted_standin` | `held:dagger_long` | `plus2` |
| `dragon_slayer_longsword` | Dragon Slayer Longsword | rare | `tinted_standin` | `held:sword_arming` | `plus2` |
| `flame_tongue_greatsword` | Flame Tongue Greatsword | rare | `tinted_standin` | `held:sword_great` | `fire` |
| `flame_tongue_longsword` | Flame Tongue Longsword | rare | `tinted_standin` | `held:sword_arming` | `fire` |
| `giant_slayer_greataxe` | Giant Slayer Greataxe | rare | `tinted_standin` | `held:axe_two_handed` | `plus2` |
| `greataxe_plus2` | +2 Greataxe | rare | `tinted_standin` | `held:axe_two_handed` | `plus2` |
| `greatsword_plus2` | +2 Greatsword | rare | `tinted_standin` | `held:sword_great` | `plus2` |
| `halberd_plus2` | +2 Halberd | rare | `tinted_standin` | `held:halberd` | `plus2` |
| `light_crossbow_plus2` | +2 Light Crossbow | rare | `tinted_standin` | `held:crossbow_light` | `plus2` |
| `longbow_plus2` | +2 Longbow | rare | `tinted_standin` | `held:bow_long` | `plus2` |
| `longsword_plus2` | +2 Longsword | rare | `tinted_standin` | `held:sword_arming` | `plus2` |
| `maul_plus2` | +2 Maul | rare | `tinted_standin` | `held:maul` | `plus2` |
| `quarterstaff_plus2` | +2 Quarterstaff | rare | `tinted_standin` | `held:staff_quarter` | `plus2` |
| `rapier_plus2` | +2 Rapier | rare | `tinted_standin` | `held:rapier` | `plus2` |
| `shortbow_plus2` | +2 Shortbow | rare | `tinted_standin` | `held:bow_short` | `plus2` |
| `vicious_greataxe` | Vicious Greataxe | rare | `tinted_standin` | `held:axe_two_handed` | `necrotic` |
| `vicious_rapier` | Vicious Rapier | rare | `tinted_standin` | `held:rapier` | `necrotic` |
| `warhammer_plus2` | +2 Warhammer | rare | `tinted_standin` | `held:hammer_war` | `plus2` |
| `battleaxe_plus1` | +1 Battleaxe | uncommon | `tinted_standin` | `held:axe_broad` | `plus1` |
| `dagger_plus1` | +1 Dagger | uncommon | `tinted_standin` | `held:dagger_long` | `plus1` |
| `greataxe_plus1` | +1 Greataxe | uncommon | `tinted_standin` | `held:axe_two_handed` | `plus1` |
| `greatsword_plus1` | +1 Greatsword | uncommon | `tinted_standin` | `held:sword_great` | `plus1` |
| `halberd_plus1` | +1 Halberd | uncommon | `tinted_standin` | `held:halberd` | `plus1` |
| `javelin_of_lightning` | Javelin of Lightning | uncommon | `tinted_standin` | `held:javelin` | `lightning` |
| `light_crossbow_plus1` | +1 Light Crossbow | uncommon | `tinted_standin` | `held:crossbow_light` | `plus1` |
| `longbow_plus1` | +1 Longbow | uncommon | `tinted_standin` | `held:bow_long` | `plus1` |
| `longsword_plus1` | +1 Longsword | uncommon | `tinted_standin` | `held:sword_arming` | `plus1` |
| `mace_plus1` | +1 Mace | uncommon | `tinted_standin` | `held:mace_flanged` | `plus1` |
| `maul_plus1` | +1 Maul | uncommon | `tinted_standin` | `held:maul` | `plus1` |
| `quarterstaff_plus1` | +1 Quarterstaff | uncommon | `tinted_standin` | `held:staff_quarter` | `plus1` |
| `rapier_plus1` | +1 Rapier | uncommon | `tinted_standin` | `held:rapier` | `plus1` |
| `scimitar_plus1` | +1 Scimitar | uncommon | `tinted_standin` | `held:scimitar` | `plus1` |
| `shortbow_plus1` | +1 Shortbow | uncommon | `tinted_standin` | `held:bow_short` | `plus1` |
| `shortsword_plus1` | +1 Shortsword | uncommon | `tinted_standin` | `held:sword_short` | `plus1` |
| `spear_plus1` | +1 Spear | uncommon | `tinted_standin` | `held:spear_winged` | `plus1` |
| `trident_plus1` | +1 Trident | uncommon | `tinted_standin` | `held:trident` | `plus1` |
| `warhammer_plus1` | +1 Warhammer | uncommon | `tinted_standin` | `held:hammer_war` | `plus1` |
| `weapon_of_warning_dagger` | Dagger of Warning | uncommon | `tinted_standin` | `held:dagger_long` | `plus1` |
| `weapon_of_warning_longsword` | Longsword of Warning | uncommon | `tinted_standin` | `held:sword_arming` | `plus1` |
| `energy_bow` | Energy Bow | very_rare | `tinted_standin` | `held:bow_recurve` | `force` |
| `frost_brand_greatsword` | Frost Brand Greatsword | very_rare | `tinted_standin` | `held:sword_great` | `cold` |
| `frost_brand_longsword` | Frost Brand Longsword | very_rare | `tinted_standin` | `held:sword_arming` | `cold` |
| `greataxe_plus3` | +3 Greataxe | very_rare | `tinted_standin` | `held:axe_two_handed` | `plus3` |
| `greatsword_plus3` | +3 Greatsword | very_rare | `tinted_standin` | `held:sword_great` | `plus3` |
| `longbow_plus3` | +3 Longbow | very_rare | `tinted_standin` | `held:bow_long` | `plus3` |
| `longsword_plus3` | +3 Longsword | very_rare | `tinted_standin` | `held:sword_arming` | `plus3` |
| `quarterstaff_of_the_acrobat` | Quarterstaff of the Acrobat | very_rare | `tinted_standin` | `held:staff_birch_orb` | `acid` |
| `quarterstaff_plus3` | +3 Quarterstaff | very_rare | `tinted_standin` | `held:staff_quarter` | `plus3` |
| `rapier_plus3` | +3 Rapier | very_rare | `tinted_standin` | `held:rapier` | `plus3` |
| `thunderous_greatclub` | Thunderous Greatclub | very_rare | `tinted_standin` | `held:hammer_stone_oak` | `thunder` |
| `warhammer_plus3` | +3 Warhammer | very_rare | `tinted_standin` | `held:hammer_war` | `plus3` |

## Unwired Playable Workshop 3D Assets Available for Future Waves

- **Unwired playable 3D outfit sets (0):** _none_
- **Unwired playable 3D held meshes (0):** _none_

## Intentionally Excluded Non-Equipment / Monster / NPC Workshop Assets

| Asset Kind | Workshop ID | Reason |
| --- | --- | --- |
| `outfit` | `arcane_cuffs` | Partial overlay (forearm cuffs only; no torso or leg garment) |
| `outfit` | `barrel_iron` | Monster-only partial overlay (living-barrel rusty pauldrons & vambraces only) |
| `outfit` | `basalt_guard` | Monster-only partial overlay (bare-body fire-elemental pieces; helm_basalt_horned wired standalone) |
| `outfit` | `brute_bonds` | Monster-only prisoner restraints (chained wrist shackles & tattered breeches) |
| `outfit` | `ember_guard` | Monster-only partial overlay (girdle & vambraces only; dressed version wired as salamander) |
| `outfit` | `golem_bonds` | Monster-only stitched flesh-golem restraints & wrist chains |
| `outfit` | `npc_hessian` | Captive NPC outfit (iron slave collar & wrist shackles) |
| `outfit` | `npc_ned` | Captive NPC outfit (iron slave collar & rope wrist binds) |
| `outfit` | `npc_sela` | Captive NPC dress (iron slave collar & rope wrist binds) |
| `outfit` | `npc_tam` | Captive NPC tunic (iron slave collar & rope wrist binds) |
| `outfit` | `tide_raider` | Monster-only sparse aquatic overlay (single strapped pauldron & kelp loincloth; bare chest/legs) |
| `outfit` | `wight` | Undead monster-only armor set with stowed bow |
| `outfit` | `wren` | Specific NPC barefoot ragged peasant dress |
| `outfit` | `zombie` | Undead monster-only bloodstained burial shift |
| `held` | `arrow` | Bow animation / ammunition projectile sub-part |
| `held` | `bolt` | Crossbow animation / ammunition projectile sub-part |
| `held` | `flail_ball` | Flail animated head sub-part |
| `held` | `goat_claw` | Crossbow goat's-foot reloading claw sub-part |
| `held` | `goat_lever` | Crossbow goat's-foot reloading lever sub-part |
