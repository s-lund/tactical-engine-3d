class_name Regionplay extends Districtplay
## Plays a region of the Blackmarsh campaign for Autoplay: both parts, every fight, out to the castle to rest and back in.  It needs an expedition of the right level (tests/campaign_party.py), which it loads from the menu.
##   --play --menus --adventure blackmarsh_opening --region borders --resume first --data folder
##   ... --goal combat_jellies      begins with that goal, if the party is there already
##   ... --stop-at 9      saves after so many choices, notes the state and closes the game;  --resume loads it, compares and plays on
##   ... --part 2 --goal accept_sigrun      enters the second part from the castle, without the first one
##   ... --part 1      ends before the second part
##   ... --route quick      settles by itself what the server offers to settle without a fight
##   ... --route coven      Legacy: fights the coven instead of making a pact with it;  --route report  only tells Mara Venn what the conclave looks like
##   ... --lose      loses the first fight, accepts the defeat and stops there
## Where, and which buttons do: as in Districtplay.  NEXT: on to the second part.  HOME: to the castle and back.  "*" at the end: the first button that begins so.  A route of another name stands under the region and that name.
const ROUTES := {borders = [["loc.bmb1.fishing_dock", "Arc_b1:accept_signal"], ["loc.bmb1.signal_tower", "Arc_b1:light_signal"], ["loc.bmb1.signal_tower", "+Arc_b1:combat_shore"], ["loc.bmb1.fishing_dock", "Arc_b1:settle_signal"],
	["loc.bmb1.inuacus_gate", "Arc_b1:hear_r10"], ["loc.bmb1.inuacus_gate", "Arc_b1:muster"], ["loc.bmb1.inuacus_hall", "Arc_b1:question_causari"], ["loc.bmb1.inuacus_hall", "Arc_b1:report_truth"],
	["loc.bmb1.blackoak_hall", "Arc_b1:accept_caravan"], ["loc.bmb1.blackoak_stores", "Arc_b1:buy:offer.alchemists_fire"], ["loc.bmb1.blackoak_gate", "HOME"],
	["loc.bmb1.caravan_wagons", "+Arc_b1:combat_troll_wagons", "Arc_b1:quick_troll_wagons"], ["loc.bmb1.caravan_wagons", "Arc_b1:ledger"], ["loc.bmb1.caravan_wagons", "Arc_b1:strongbox"],
	["loc.bmb1.caravan_hollow", "+Arc_b1:combat_prowlers", "Arc_b1:quick_prowlers"], ["loc.bmb1.caravan_hollow", "+Arc_b1:combat_carrion", "Arc_b1:drive_carrion"], ["loc.bmb1.blackoak_hall", "Arc_b1:settle_caravan"], ["", "NEXT"],
	["loc.bmb1.blackoak_hall", "Arc_b2:accept_sigrun"], ["loc.bmb2.march_ridge", "+Arc_b2:combat_s1", "Arc_b2:quick_s1"], ["loc.bmb2.march_baggage", "+Arc_b2:combat_s2", "Arc_b2:sabotage_s2"], ["loc.bmb2.march_command", "+Arc_b2:combat_s3", "Arc_b2:parley_s3"],
	["loc.bmb1.blackoak_gate", "Arc_b2:palisade"], ["loc.bmb1.blackoak_hall", "Arc_b2:settle_sigrun"], ["loc.bmb2.keep_portico", "Arc_b2:plaque"], ["loc.bmb2.keep_alembic_wing", "+Arc_b2:combat_jellies", "Arc_b2:quick_jellies"],
	["loc.bmb2.keep_great_hall", "+Arc_b2:combat_pudding", "Arc_b2:quick_pudding"], ["loc.bmb2.keep_great_hall", "+MEND"], ["loc.bmb1.blackoak_hall", "Arc_b2:settle_ooze"],
	["loc.bmb2.jorvik_market", "Arc_b2:inspect_market"], ["loc.bmb2.jorvik_market", "Arc_b2:buy:offer.jorvik.oil_flask"], ["loc.bmb2.jorvik_manor", "+Arc_b2:combat_maracan", "+Arc_b2:accord"], ["loc.bmb2.jorvik_market", "Arc_b2:envoy"]],
	legacy = [["loc.bm.temple", "Arc_l1:offer"], ["loc.bm.temple", "Arc_l1:accept"], ["loc.bm.temple", "Arc_l1:scroll:daylight"], ["loc.bml.coven_shrine", "Arc_l1:parley"], ["loc.bml.coven_landing", "HOME"], ["loc.bml.bluff_overlook", "Arc_l1:observe"],
		["loc.bml.gatehouse", "+Arc_l1:shutter:*"], ["loc.bml.gatehouse", "+Arc_l1:combat:*", "Arc_l1:quick:*"], ["loc.bml.gatehouse", "Arc_l1:retreat_bluff"], ["loc.bml.bluff_overlook", "Arc_l1:bluff_short_rest"],
		["loc.bml.scriptorium", "+Arc_l1:shutter:*"], ["loc.bml.scriptorium", "+Arc_l1:combat:*", "Arc_l1:quick:*"], ["loc.bml.scriptorium", "Arc_l1:doc_ledger"], ["loc.bml.barracks", "HOME"],
		["loc.bml.barracks", "Arc_l1:ward:*"], ["loc.bml.barracks", "+Arc_l1:combat:*", "Arc_l1:quick:*"], ["loc.bml.coven_shrine", "+Arc_l1:coven_restore:*"], ["loc.bml.sanctum", "+Arc_l1:shutter:*"], ["loc.bml.sanctum", "+Arc_l1:combat:*", "Arc_l1:quick:*"], ["loc.bml.sanctum", "Arc_l1:doc_orders"],
		["loc.bm.temple", "Arc_l1:settle_full"], ["loc.bm.temple", "+Arc_l1:temple_restore:*"], ["loc.bmu.gate", "Arc_l1:deliver_ledger"], ["loc.bmu.gate", "Arc_l1:deliver_orders"], ["loc.bm.inn", "Arc_l1:inn_long_rest"]],
	"legacy coven" = [["loc.bm.temple", "Arc_l1:offer"], ["loc.bm.temple", "Arc_l1:accept"], ["loc.bml.coven_shrine", "+Arc_l1:combat_coven"], ["loc.bml.bluff_overlook", "Arc_l1:observe"], ["loc.bml.gatehouse", "Arc_l1:quick:*"], ["loc.bm.temple", "Arc_l1:settle_partial"]],
	"legacy report" = [["loc.bm.temple", "Arc_l1:offer"], ["loc.bm.temple", "Arc_l1:accept"], ["loc.bml.coven_shrine", "Arc_l1:parley"], ["loc.bml.bluff_overlook", "Arc_l1:observe"], ["loc.bml.gatehouse", "Arc_l1:quick:*"], ["loc.bm.temple", "Arc_l1:settle_partial"]],
	ostrobard = [["loc.bmo.muncaester_1305", "Arc_bmo:1305:banquet_heroic"], ["loc.bmo.muncaester_1305", "Arc_bmo:1305:refute_r20"], ["loc.bmo.muncaester_1305", "Arc_bmo:buy:rednut_lure_basket"], ["loc.bmo.muncaester_1305", "Arc_bmo:buy:pyrocantha_salve"], ["loc.bmo.muncaester_1305", "Arc_bmo:prep:pyrocantha"],
		["loc.bmo.wedmor_1002", "Arc_bmo:1002:herders"], ["loc.bmo.wedmor_1002", "Arc_bmo:1002:roundup"], ["loc.bmo.centaur_range_1103", "+Arc_bmo:1103:combat", "Arc_bmo:1103:parley"], ["loc.bmo.wedmor_1002", "Arc_bmo:1002:settle_herd"], ["loc.bmo.wedmor_1002", "HOME"],
		["loc.bmo.egberts_farm_1503", "Arc_bmo:1503:survey"], ["loc.bmo.egberts_farm_1503", "+Arc_bmo:1503:combat", "Arc_bmo:1503:lure"], ["loc.bmo.muncaester_1305", "NEXT"],
		["loc.bmo.camden_1302", "Arc_bmo:1302:brief"], ["loc.bmo.camden_1302", "+Arc_bmo:1302:combat", "Arc_bmo:1302:patrol"], ["loc.bmo.camden_1302", "Arc_bmo:1302:cold_iron"],
		["loc.bmo.ethanfeld_1506", "Arc_bmo:1506:brief"], ["loc.bmo.ethanfeld_1506", "Arc_bmo:1506:volley"], ["loc.bmo.ethanfeld_1506", "Arc_bmo:buy:dragonbane_signal_flares"], ["loc.bmo.ethanfeld_1506", "Arc_bmo:buy:feather_fall_token"], ["loc.bmo.ethanfeld_1506", "Arc_bmo:prep:feather"], ["loc.bmo.ethanfeld_1506", "HOME"],
		["loc.bmo.roc_kill_1706", "Arc_bmo:1706:recon"], ["loc.bmo.roc_kill_1706", "Arc_bmo:1706:flare"], ["loc.bmo.roc_kill_1706", "+Arc_bmo:1706:fight_isolated", "Arc_bmo:1706:stealth"],
		["loc.bmo.muncaester_1305", "Arc_bmo:1305:debrief"], ["loc.bmo.muncaester_1305", "Arc_bmo:rest:short"]],
	"ostrobard unprepared" = [["loc.bmo.roc_kill_1706", "+Arc_bmo:1706:fight_unprepared"]],
	raven = [["loc.bmr.wessex_keep", "Arc_rv:s1_offer"], ["loc.bmr.wessex_keep", "Arc_rv:s1_accept"],
		["loc.bmr.wessex_keep", "Arc_rv:shop:oil_bundle_10"], ["loc.bmr.wessex_keep", "Arc_rv:shop:alchemists_fire"], ["loc.bmr.wessex_keep", "Arc_rv:shop:torch_bundle_10"], ["loc.bmr.wessex_keep", "Arc_rv:shop:potion_of_healing"],
		["loc.bmr.rinisar_ridge", "Arc_rv:obs_1905"], ["loc.bmr.rinisar_camp", "Arc_rv:sabotage_split"], ["loc.bmr.rinisar_camp", "+Arc_rv:combat_1905", "+Arc_rv:sabotage_rout"],
		["loc.bmr.rinisar_camp", "Arc_rv:doc_rinisar"], ["loc.bmr.rinisar_camp", "Arc_rv:cache:cache.bmr.rinisar_quarter_chest"],
		["loc.bmr.hydra_approach", "Arc_rv:obs_1701"], ["loc.bmr.hydra_cave", "Arc_rv:retreat_hydra"], ["loc.bmr.hydra_cave", "+Arc_rv:combat_hydra", "+Arc_rv:seal_hydra"],
		["loc.bmr.hydra_cave", "Arc_rv:cache:cache.bmr.hydra_bank_salvage"], ["loc.bmr.wessex_keep", "Arc_rv:deliver_rinisar"], ["loc.bmr.wessex_keep", "Arc_rv:s1_settle_full", "Arc_rv:s1_settle_partial"],
		["loc.bmr.wessex_keep", "HOME"], ["loc.bmr.wessex_keep", "NEXT"],
		["loc.bmr.wessex_keep", "Arc_rv:s2_offer"], ["loc.bmr.wessex_keep", "Arc_rv:s2_accept"],
		["loc.bmr.bateater_hollow", "+Arc_rv:combat_1911", "+Arc_rv:parley_1911"],
		["loc.bmr.tribute_hall", "+Arc_rv:steal_ledger"], ["loc.bmr.tribute_hall", "+Arc_rv:combat_2109", "Arc_rv:blackmail_kinkaris"], ["loc.bmr.tribute_hall", "Arc_rv:claim_ledger"], ["loc.bmr.tribute_hall", "Arc_rv:cache:cache.bmr.tribute_strongbox"],
		["loc.bmr.bloodcrusher_ledge", "+Arc_rv:combat_2207", "Arc_rv:ally_suduk"], ["loc.bmr.taldane_ridge", "Arc_rv:obs_2306"], ["loc.bmr.taldane_ridge", "HOME"],
		["loc.bmr.raven_ravines", "+Arc_rv:split_council"],
		["loc.bmr.raven_stockade", "+Arc_rv:revolt:smuggle_iron"], ["loc.bmr.raven_stockade", "+Arc_rv:revolt:cut_overseer_chains"], ["loc.bmr.raven_stockade", "+Arc_rv:revolt:rig_watch_bell"],
		["loc.bmr.elana_sanctum", "+Arc_rv:combat_1807", "Arc_rv:truce_1807"], ["loc.bmr.elana_sanctum", "Arc_rv:doc_scytheback"], ["loc.bmr.elana_sanctum", "Arc_rv:cache:cache.bmr.elana_armory_coffer"],
		["loc.bmr.wessex_keep", "Arc_rv:deliver_scytheback"], ["loc.bmr.wessex_keep", "Arc_rv:s2_settle_full", "Arc_rv:s2_settle_partial"], ["loc.bmr.wessex_keep", "Arc_rv:short_rest"]],
	vasan = [["loc.bmv.ysby_harbor", "Arc_vs:bjarni"], ["loc.bmv.ysby_harbor", "Arc_vs:provisions"],
		["loc.bmv.crab_shoals", "+Arc_vs:combat:encounter.bmv.crab_shoals", "Arc_vs:crab_sport"], ["loc.bmv.crab_shoals", "Arc_vs:cache:cache.bmv.crab_wreck"],
		["loc.bmv.ysby_harbor", "HOME"],
		["loc.bmv.kostbera_hut", "Arc_vs:omen:severed_seal_2505"], ["loc.bmv.kostbera_hut", "Arc_vs:omen:red_tide_1406"],
		["loc.bmv.tavis_shrine", "Arc_vs:tavis"], ["loc.bmv.tavis_shrine", "Arc_vs:tavis_restore"], ["loc.bmv.tavis_shrine", "Arc_vs:tavis_scroll:lesser_restoration"], ["loc.bmv.tavis_shrine", "Arc_vs:tavis_scroll:daylight"],
		["loc.bmv.supply_cove", "+Arc_vs:combat:encounter.bmv.supply_guards", "Arc_vs:cove_sabotage", "Arc_vs:cove_bluff"],
		["loc.bmv.egil_anchorage", "+Arc_vs:combat:encounter.bmv.egil_vanguard", "Arc_vs:egil_evade"],
		["loc.bmv.egil_anchorage", "+Arc_vs:holmgang:encounter.bmv.egil_command", "+Arc_vs:combat:encounter.bmv.egil_command", "Arc_vs:egil_truce"],
		["loc.bmv.kostbera_hut", "Arc_vs:omen:failing_heart_2704"],
		["loc.bmv.ysby_harbor", "NEXT"],
		["loc.bmv.taldane_hall", "Arc_vs:ragnar_parley"], ["loc.bmv.taldane_hall", "SIGNET"], ["loc.bmv.taldane_hall", "Arc_vs:deliver_signet"],
		["loc.bmv.taldane_hall", "Arc_vs:cache:cache.bmv.taldane_armory"],
		["loc.bmv.taldane_hall", "+Arc_vs:holmgang:encounter.bmv.taldane_ragnar", "Arc_vs:short_rest"],
		["loc.bmv.daretop_hall", "+Arc_vs:holmgang:encounter.bmv.daretop_hamdir", "Arc_vs:broker", "Arc_vs:stabilize"],
		["loc.bmv.daretop_hall", "HOME"],
		["loc.bmv.gamla_thingstead", "+Arc_vs:holmgang:encounter.bmv.gamla_yngvar", "Arc_vs:gamla_parley"],
		["loc.bmv.thingstead_council", "Arc_vs:settle:daretop_accord", "Arc_vs:settle:ragnar_retained", "Arc_vs:settle:yngvar_ascendant", "Arc_vs:settle:contested_standoff"],
		["loc.bmv.thingstead_council", "Arc_vs:short_rest"]],
	"vasan force" = [["loc.bmv.ysby_harbor", "Arc_vs:bjarni"], ["loc.bmv.tavis_shrine", "Arc_vs:tavis"],
		["loc.bmv.supply_cove", "+Arc_vs:cove_sabotage", "+Arc_vs:combat:encounter.bmv.supply_guards"],
		["loc.bmv.egil_anchorage", "+Arc_vs:egil_evade", "+Arc_vs:combat:encounter.bmv.egil_vanguard"],
		["loc.bmv.egil_anchorage", "+Arc_vs:combat:encounter.bmv.egil_command", "Arc_vs:egil_truce"],
		["loc.bmv.egil_anchorage", "NEXT"],
		["loc.bmv.taldane_hall", "Arc_vs:ragnar_parley"], ["loc.bmv.taldane_hall", "+Arc_vs:combat:encounter.bmv.taldane_ragnar", "Arc_vs:short_rest"],
		["loc.bmv.daretop_hall", "+Arc_vs:combat:encounter.bmv.daretop_hamdir", "+Arc_vs:broker"],
		["loc.bmv.gamla_thingstead", "+Arc_vs:combat:encounter.bmv.gamla_yngvar", "+Arc_vs:gamla_parley"],
		["loc.bmv.thingstead_council", "Arc_vs:settle:contested_standoff"]],
	smoking_bay = [["loc.bmsb.harbor_viz_club", "Arc_sb:craft:potion_water_breathing"],
		["loc.bmsb.neptar_grotto", "Arc_sb:prep:wb_potion"], ["loc.bmsb.neptar_grotto", "Arc_sb:1107:pledge"], ["loc.bmsb.neptar_grotto", "HOME"],
		["loc.bmsb.maelstrom_0909", "Arc_sb:prep:wb_ritual"], ["loc.bmsb.maelstrom_0909", "+Arc_sb:0909:fight", "Arc_sb:0909:stealth"],
		["loc.bmsb.imperial_fleet_1112", "Arc_sb:prep:wb_ritual"], ["loc.bmsb.imperial_fleet_1112", "+Arc_sb:1112:fight", "Arc_sb:1112:stealth"],
		["loc.bmsb.harbor_viz_club", "Arc_sb:viz:join_club_invite"], ["loc.bmsb.harbor_viz_club", "Arc_sb:viz:sell_mazardan"],
		["loc.bmsb.harbor_viz_club", "Arc_sb:craft:trident_of_the_reef_plus1"], ["loc.bmsb.harbor_viz_club", "Arc_sb:craft:cloak_of_the_tides"],
		["loc.bmsb.ochre_lagoon_1816", "Arc_sb:prep:wb_ritual"], ["loc.bmsb.ochre_lagoon_1816", "+Arc_sb:1816:fight", "Arc_sb:1816:salvage"],
		["loc.bmsb.ochre_ship_2618", "+Arc_sb:2618:fight", "Arc_sb:2618:accord", "Arc_sb:2618:misdirect"],
		["loc.bmsb.harbor_viz_club", "NEXT"],
		["loc.bmsb.mermaid_isle_2114", "Arc_sb:2114:wait_moon"], ["loc.bmsb.mermaid_isle_2114", "Arc_sb:2114:escort"],
		["loc.bmsb.viz_pillars_2410", "Arc_sb:prep:wb_ritual"], ["loc.bmsb.viz_pillars_2410", "Arc_sb:2410:infuse2"],
		["loc.bmsb.azure_grottos_2416", "Arc_sb:prep:wb_viz", "Arc_sb:prep:wb_ritual"], ["loc.bmsb.azure_grottos_2416", "+Arc_sb:2416:trial", "Arc_sb:2416:treaty"],
		["loc.bmsb.viz_pillars_2410", "Arc_sb:2410:infuse2"], ["loc.bmsb.viz_pillars_2410", "Arc_sb:2410:infuse2"], ["loc.bmsb.viz_pillars_2410", "HOME"],
		["loc.bmsb.crystalline_2714", "Arc_sb:prep:wb_viz", "Arc_sb:prep:wb_ritual"], ["loc.bmsb.crystalline_2714", "Arc_sb:2714:survey"],
		["loc.bmsb.crystalline_2714", "+Arc_sb:2714:fight", "Arc_sb:2714:seal_pillars"],
		["loc.bmsb.dragon_turtle_1914", "Arc_sb:prep:wb_ritual"], ["loc.bmsb.dragon_turtle_1914", "Arc_sb:1914:withdraw"],
		["loc.bmsb.dragon_turtle_1914", "+Arc_sb:1914:fight", "Arc_sb:1914:tribute", "Arc_sb:1914:stealth"],
		["loc.bmsb.dragon_turtle_1914", "Arc_sb:rest:short"]],
	"smoking_bay ship" = [["loc.bmsb.ochre_ship_2618", "+Arc_sb:2618:fight", "Arc_sb:2618:accord"]],
	"smoking_bay stealth" = [["loc.bmsb.harbor_viz_club", "Arc_sb:unlock_slice2"], ["loc.bmsb.mermaid_isle_2114", "Arc_sb:2114:wait_moon"], ["loc.bmsb.mermaid_isle_2114", "Arc_sb:2114:escort"],
		["loc.bmsb.viz_pillars_2410", "Arc_sb:prep:wb_viz", "Arc_sb:prep:wb_ritual"],
		["loc.bmsb.dragon_turtle_1914", "Arc_sb:1914:stealth"]],
	"smoking_bay colossus" = [["loc.bmsb.mermaid_isle_2114", "Arc_sb:2114:wait_moon"],
		["loc.bmsb.mermaid_isle_2114", "Arc_sb:rest:long"], ["loc.bmsb.mermaid_isle_2114", "Arc_sb:rest:long"], ["loc.bmsb.mermaid_isle_2114", "Arc_sb:rest:long"],
		["loc.bmsb.mermaid_isle_2114", "Arc_sb:rest:long"], ["loc.bmsb.mermaid_isle_2114", "Arc_sb:rest:long"], ["loc.bmsb.mermaid_isle_2114", "Arc_sb:rest:long"],
		["loc.bmsb.crystalline_2714", "Arc_sb:prep:wb_ritual"], ["loc.bmsb.crystalline_2714", "Arc_sb:2714:survey"],
		["loc.bmsb.mermaid_isle_2114", "Arc_sb:2114:wait_moon"],
		["loc.bmsb.crystalline_2714", "Arc_sb:prep:wb_ritual"], ["loc.bmsb.crystalline_2714", "+Arc_sb:2714:fight"]],
	dragon_mountain = [["loc.bmdm.ethanfeld_1506", "Arc_bmdm:1506:brief"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:fire_resistance_draught"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:silvered_anchor_bolts"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:cliff_piton_kit"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:smoke_ward_incense"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:dragonbane_rations"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:prep:fire_res"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:prep:anchor_bolts"],
		["loc.bmdm.ruined_settlement_1902", "Arc_bmdm:1902:survey"], ["loc.bmdm.ruined_settlement_1902", "+Arc_bmdm:1902:combat_mines", "Arc_bmdm:1902:stealth_mines"],
		["loc.bmdm.ruined_settlement_1902", "HOME"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:fire_resistance_draught"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:silvered_anchor_bolts"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:prep:fire_res"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:prep:anchor_bolts"],
		["loc.bmdm.scytheback_caverns_2105", "Arc_bmdm:2105:scout"], ["loc.bmdm.scytheback_caverns_2105", "+Arc_bmdm:2105:combat_young", "Arc_bmdm:2105:disrupt_pact", "Arc_bmdm:2105:tribute_parley"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:1506:debrief_slice1"], ["loc.bmdm.ethanfeld_1506", "NEXT"],
		["loc.bmdm.naomis_island_1307", "+Arc_bmdm:1307:combat", "Arc_bmdm:1307:parley"], ["loc.bmdm.naomis_island_1307", "HOME"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:fire_resistance_draught"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:silvered_anchor_bolts"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:prep:fire_res"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:prep:anchor_bolts"],
		["loc.bmdm.mountain_slopes_1309", "Arc_bmdm:1309:ascend"], ["loc.bmdm.mountain_slopes_1309", "+Arc_bmdm:1309:combat_flyers", "Arc_bmdm:1309:stealth_viz"],
		["loc.bmdm.wizards_isle_1309", "Arc_bmdm:1309:test_riddle"], ["loc.bmdm.wizards_isle_1309", "Arc_bmdm:1309:escort_accord"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:1506:debrief_arc"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:rest:short"]],
	"dragon_mountain dakack" = [["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:fire_resistance_draught"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:silvered_anchor_bolts"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:prep:fire_res"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:prep:anchor_bolts"],
		["loc.bmdm.scytheback_caverns_2105", "Arc_bmdm:2105:scout"], ["loc.bmdm.scytheback_caverns_2105", "+Arc_bmdm:2105:combat_dakack", "Arc_bmdm:2105:disrupt_pact"]],
	"dragon_mountain scytheback" = [["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:fire_resistance_draught"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:buy:silvered_anchor_bolts"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:prep:fire_res"], ["loc.bmdm.ethanfeld_1506", "Arc_bmdm:prep:anchor_bolts"],
		["loc.bmdm.scytheback_caverns_2105", "Arc_bmdm:2105:scout"], ["loc.bmdm.scytheback_caverns_2105", "+Arc_bmdm:2105:combat_scytheback", "Arc_bmdm:2105:tribute_parley"]],
	"dragon_mountain defiance" = [["loc.bmdm.naomis_island_1307", "Arc_bmdm:1307:parley"],
		["loc.bmdm.mountain_slopes_1309", "Arc_bmdm:1309:ascend"],
		["loc.bmdm.wizards_isle_1309", "Arc_bmdm:1309:test_riddle"], ["loc.bmdm.wizards_isle_1309", "+Arc_bmdm:1309:combat_defiance", "Arc_bmdm:1309:escort_accord"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:1506:debrief_arc"]],
	"dragon_mountain tribute" = [["loc.bmdm.ethanfeld_1506", "Arc_bmdm:1506:brief"],
		["loc.bmdm.ruined_settlement_1902", "Arc_bmdm:1902:survey"], ["loc.bmdm.ruined_settlement_1902", "Arc_bmdm:1902:stealth_mines"],
		["loc.bmdm.scytheback_caverns_2105", "Arc_bmdm:2105:scout"], ["loc.bmdm.scytheback_caverns_2105", "Arc_bmdm:2105:tribute_parley"],
		["loc.bmdm.ethanfeld_1506", "Arc_bmdm:1506:debrief_slice1"]],
	western_wilds = [["loc.bmww.oldan_hold_0217", "Arc_bmww:0217:brief"], ["loc.bmww.oldan_hold_0217", "Arc_bmww:buy:fey_iron_bell"], ["loc.bmww.oldan_hold_0217", "Arc_bmww:buy:bolzak_trail_rations"],
		["loc.bmww.boar_valley_0318", "+Arc_bmww:0318:combat", "Arc_bmww:0318:bypass"],
		["loc.bmww.pendar_crags_0211", "Arc_bmww:0211:scout"], ["loc.bmww.pendar_crags_0211", "+Arc_bmww:0211:combat", "Arc_bmww:0211:usurper"],
		["loc.bmww.pendar_crags_0211", "HOME"],
		["loc.bmww.kobold_grove_0413", "Arc_bmww:0413:observe"], ["loc.bmww.kobold_grove_0413", "+Arc_bmww:0413:combat", "Arc_bmww:0413:truce"],
		["loc.bmww.nixie_islands_0415", "Arc_bmww:0415:survey"], ["loc.bmww.nixie_islands_0415", "+Arc_bmww:0415:combat", "Arc_bmww:0415:escort"],
		["loc.bmww.lake_king_court_0515", "Arc_bmww:0515:audience"], ["loc.bmww.lake_king_court_0515", "+Arc_bmww:0515:combat", "Arc_bmww:0515:reunite"],
		["loc.bmww.oldan_hold_0217", "Arc_bmww:0217:sell_viz"], ["loc.bmww.oldan_hold_0217", "Arc_bmww:0217:banquet"], ["loc.bmww.oldan_hold_0217", "NEXT"],
		["loc.bmww.oldan_hold_0217", "Arc_bmww:buy:thunder_chime_bomb"], ["loc.bmww.oldan_hold_0217", "Arc_bmww:buy:silvered_rope_pitons"],
		["loc.bmww.oldan_hold_0217", "Arc_bmww:buy:acid_ward_elixir"], ["loc.bmww.oldan_hold_0217", "Arc_bmww:prep:thunder_bomb"],
		["loc.bmww.daur_anthar_0105", "Arc_bmww:0105:study"], ["loc.bmww.daur_anthar_0105", "+Arc_bmww:0105:combat", "Arc_bmww:0105:accord"],
		["loc.bmww.oldan_hold_0217", "Arc_bmww:commission:gamli_viz_alloy_edge"], ["loc.bmww.oldan_hold_0217", "HOME"],
		["loc.bmww.ruchill_burn_0616", "Arc_bmww:0616:survey"], ["loc.bmww.ruchill_burn_0616", "Arc_bmww:viz:cast_ff"],
		["loc.bmww.ruchill_burn_0616", "Arc_bmww:0616:cross"], ["loc.bmww.ruchill_burn_0616", "+Arc_bmww:0616:combat", "Arc_bmww:0616:stealth"],
		["loc.bmww.oldan_hold_0217", "Arc_bmww:0217:sell_viz"], ["loc.bmww.oldan_hold_0217", "Arc_bmww:commission:bolzak_acid_mantle"],
		["loc.bmww.black_dragon_fen_0214", "Arc_bmww:prep:acid_res"], ["loc.bmww.black_dragon_fen_0214", "Arc_bmww:0214:recon"],
		["loc.bmww.black_dragon_fen_0214", "+Arc_bmww:0214:combat_young", "Arc_bmww:0214:tribute"],
		["loc.bmww.oldan_hold_0217", "Arc_bmww:0217:debrief_arc"], ["loc.bmww.oldan_hold_0217", "Arc_bmww:rest:short"]],
	"western_wilds nixies" = [["loc.bmww.nixie_islands_0415", "Arc_bmww:0415:survey"], ["loc.bmww.nixie_islands_0415", "+Arc_bmww:0415:combat", "Arc_bmww:0415:escort"],
		["loc.bmww.lake_king_court_0515", "Arc_bmww:0515:audience"], ["loc.bmww.lake_king_court_0515", "+Arc_bmww:0515:combat", "Arc_bmww:0515:reunite"]],
	"western_wilds adult" = [["loc.bmww.oldan_hold_0217", "Arc_bmww:buy:acid_ward_elixir"], ["loc.bmww.oldan_hold_0217", "Arc_bmww:prep:acid_res"],
		["loc.bmww.black_dragon_fen_0214", "Arc_bmww:0214:recon"], ["loc.bmww.black_dragon_fen_0214", "+Arc_bmww:0214:combat_adult", "Arc_bmww:0214:tribute"]],
	"western_wilds pair" = [["loc.bmww.oldan_hold_0217", "Arc_bmww:buy:acid_ward_elixir"], ["loc.bmww.oldan_hold_0217", "Arc_bmww:prep:acid_res"],
		["loc.bmww.black_dragon_fen_0214", "Arc_bmww:0214:recon"], ["loc.bmww.black_dragon_fen_0214", "+Arc_bmww:0214:combat_both", "Arc_bmww:0214:tribute"]],
	southern_frontier = [["loc.bmsf.norbury_castle_1518", "Arc_sf:1518:brief"], ["loc.bmsf.norbury_castle_1518", "Arc_sf:1518:audit_maracan"],
		["loc.bmsf.norbury_castle_1518", "Arc_sf:buy:giant_bane_caltrops"], ["loc.bmsf.norbury_castle_1518", "Arc_sf:buy:frontier_rations"], ["loc.bmsf.norbury_castle_1518", "Arc_sf:prep:giant_bane_caltrops"],
		["loc.bmsf.hill_giant_steading_1217", "Arc_sf:1217:scout"], ["loc.bmsf.hill_giant_steading_1217", "+Arc_sf:1217:fight", "Arc_sf:1217:stampede"],
		["loc.bmsf.hill_giant_steading_1217", "HOME"],
		["loc.bmsf.smuggler_isles_1306", "Arc_sf:1306:survey"], ["loc.bmsf.smuggler_isles_1306", "+Arc_sf:1306:raid", "Arc_sf:1306:truce"],
		["loc.bmsf.norbury_castle_1518", "Arc_sf:1518:seal_charter"], ["loc.bmsf.norbury_castle_1518", "NEXT"],
		["loc.bmsf.norbury_castle_1518", "Arc_sf:buy:fire_ward_oil"], ["loc.bmsf.norbury_castle_1518", "Arc_sf:buy:marsh_wader_stakes"],
		["loc.bmsf.norbury_castle_1518", "Arc_sf:buy:silvered_moon_oil"], ["loc.bmsf.norbury_castle_1518", "Arc_sf:prep:fire_ward_oil"],
		["loc.bmsf.chimera_island_1014", "Arc_sf:1014:observe"], ["loc.bmsf.chimera_island_1014", "+Arc_sf:1014:fight", "Arc_sf:1014:smoke"],
		["loc.bmsf.chimera_island_1014", "HOME"],
		["loc.bmsf.shelleater_clans_1609", "Arc_sf:prep:marsh_wader_stakes"], ["loc.bmsf.shelleater_clans_1609", "Arc_sf:1609:scout"],
		["loc.bmsf.shelleater_clans_1609", "+Arc_sf:1609:fight", "Arc_sf:1609:arbitrate"],
		["loc.bmsf.weretiger_monolith_1709", "Arc_sf:1709:study_stone"], ["loc.bmsf.weretiger_monolith_1709", "Arc_sf:1709:wait_moon"],
		["loc.bmsf.weretiger_monolith_1709", "Arc_sf:1709:watch_rites"], ["loc.bmsf.weretiger_monolith_1709", "Arc_sf:prep:silvered_moon_oil"],
		["loc.bmsf.weretiger_monolith_1709", "+Arc_sf:1709:fight", "Arc_sf:1709:accord"],
		["loc.bmsf.norbury_castle_1518", "Arc_sf:1518:debrief"], ["loc.bmsf.norbury_castle_1518", "Arc_sf:rest:short"]],
	"southern_frontier monolith" = [["loc.bmsf.norbury_castle_1518", "Arc_sf:buy:silvered_moon_oil"], ["loc.bmsf.norbury_castle_1518", "Arc_sf:prep:silvered_moon_oil"],
		["loc.bmsf.weretiger_monolith_1709", "Arc_sf:1709:study_stone"], ["loc.bmsf.weretiger_monolith_1709", "Arc_sf:1709:wait_moon"],
		["loc.bmsf.weretiger_monolith_1709", "Arc_sf:1709:watch_rites"], ["loc.bmsf.weretiger_monolith_1709", "+Arc_sf:1709:fight", "Arc_sf:1709:accord"]],
	"southern_frontier excise" = [["loc.bmsf.norbury_castle_1518", "Arc_sf:1518:brief"], ["loc.bmsf.norbury_castle_1518", "Arc_sf:1518:audit_maracan"],
		["loc.bmsf.hill_giant_steading_1217", "Arc_sf:1217:scout"], ["loc.bmsf.hill_giant_steading_1217", "Arc_sf:1217:stampede"],
		["loc.bmsf.smuggler_isles_1306", "Arc_sf:1306:survey"], ["loc.bmsf.smuggler_isles_1306", "Arc_sf:1306:excise"],
		["loc.bmsf.norbury_castle_1518", "Arc_sf:1518:seal_charter"]],
	greywoods_shire = [["loc.bmgw.greenton_sack_0610", "Arc_gw:0610:brief"],
		["loc.bmgw.greenton_sack_0610", "Arc_gw:buy:holbein_alkali_lime"], ["loc.bmgw.greenton_sack_0610", "Arc_gw:buy:ashdown_antivenom"], ["loc.bmgw.greenton_sack_0610", "Arc_gw:buy:shire_provisions"],
		["loc.bmgw.greenton_sack_0610", "+Arc_gw:0610:fight", "Arc_gw:0610:mediate"],
		["loc.bmgw.strangeholms_0409", "Arc_gw:0409:consult"], ["loc.bmgw.strangeholms_0409", "Arc_gw:prep:holbein_alkali_lime"],
		["loc.bmgw.strangeholms_0409", "+Arc_gw:0409:fight", "Arc_gw:0409:seal_seepage"], ["loc.bmgw.strangeholms_0409", "HOME"],
		["loc.bmgw.ashdown_0608", "Arc_gw:0608:brief"], ["loc.bmgw.ashdown_0608", "Arc_gw:prep:ashdown_antivenom"],
		["loc.bmgw.ashdown_0608", "+Arc_gw:0608:fight", "Arc_gw:0608:muster"],
		["loc.bmgw.greenton_sack_0610", "Arc_gw:0610:seal_warrant"], ["loc.bmgw.greenton_sack_0610", "NEXT"],
		["loc.bmgw.stardell_falls_0804", "Arc_gw:0804:audience"], ["loc.bmgw.stardell_falls_0804", "Arc_gw:0804:enter_temple"],
		["loc.bmgw.stardell_falls_0804", "Arc_gw:0804:zenith_blessing"], ["loc.bmgw.stardell_falls_0804", "Arc_gw:0804:return_towers"],
		["loc.bmgw.stardell_falls_0804", "Arc_gw:0804:viz_pact"], ["loc.bmgw.stardell_falls_0804", "HOME"],
		["loc.bmgw.greenton_sack_0610", "Arc_gw:buy:stardell_viz_flask"], ["loc.bmgw.greenton_sack_0610", "Arc_gw:buy:grey_ash_ward"], ["loc.bmgw.greenton_sack_0610", "Arc_gw:buy:ashdown_antivenom"],
		["loc.bmgw.planar_fire_breach_0605", "Arc_gw:0605:scout"], ["loc.bmgw.planar_fire_breach_0605", "Arc_gw:prep:stardell_viz_flask"],
		["loc.bmgw.planar_fire_breach_0605", "Arc_gw:prep:grey_ash_ward"], ["loc.bmgw.planar_fire_breach_0605", "Arc_gw:0605:fight", "Arc_gw:0605:sluice"],
		["loc.bmgw.planar_fire_breach_0605", "Arc_gw:prep:stardell_viz_flask"], ["loc.bmgw.planar_fire_breach_0605", "+Arc_gw:0605:fight", "Arc_gw:0605:sluice"],
		["loc.bmgw.rednut_snake_dens_0302", "Arc_gw:0302:survey"], ["loc.bmgw.rednut_snake_dens_0302", "Arc_gw:prep:ashdown_antivenom"],
		["loc.bmgw.rednut_snake_dens_0302", "+Arc_gw:0302:fight", "Arc_gw:0302:convoy"],
		["loc.bmgw.strangeholms_0409", "Arc_gw:0409:deliver_sketches"],
		["loc.bmgw.stardell_falls_0804", "Arc_gw:0804:debrief"], ["loc.bmgw.stardell_falls_0804", "Arc_gw:rest:short"]],
	"greywoods_shire rednut" = [["loc.bmgw.greenton_sack_0610", "Arc_gw:buy:ashdown_antivenom"],
		["loc.bmgw.rednut_snake_dens_0302", "Arc_gw:0302:survey"], ["loc.bmgw.rednut_snake_dens_0302", "Arc_gw:prep:ashdown_antivenom"],
		["loc.bmgw.rednut_snake_dens_0302", "+Arc_gw:0302:fight", "Arc_gw:0302:convoy"]],
	northeast_wilds = [["loc.bmnw.crimson_hills_2306", "Arc_nw:2306:scout"],
		["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:pixie_honey_bells"], ["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:cold_iron_pitch"], ["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:wild_north_rations"],
		["loc.bmnw.crimson_hills_2306", "+Arc_nw:2306:fight", "Arc_nw:2306:parley"],
		["loc.bmnw.pixie_village_2203", "Arc_nw:2203:observe"], ["loc.bmnw.pixie_village_2203", "Arc_nw:prep:pixie_honey_bells"], ["loc.bmnw.pixie_village_2203", "Arc_nw:prep:cold_iron_pitch"],
		["loc.bmnw.pixie_village_2203", "+Arc_nw:2203:fight", "Arc_nw:2203:riddles"], ["loc.bmnw.pixie_village_2203", "HOME"],
		["loc.bmnw.crimson_hills_2306", "Arc_nw:2306:seal_warrant"], ["loc.bmnw.crimson_hills_2306", "NEXT"],
		["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:silvered_moon_salts"], ["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:silvered_moon_salts"], ["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:pixie_honey_bells"],
		["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:alkali_ant_balm"], ["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:alkali_ant_balm"],
		["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:alkali_ant_balm"], ["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:cold_iron_pitch"],
		["loc.bmnw.black_stone_castle_2201", "Arc_nw:2201:inspect"], ["loc.bmnw.black_stone_castle_2201", "Arc_nw:2201:wait_full_moon"],
		["loc.bmnw.black_stone_castle_2201", "Arc_nw:prep:silvered_moon_salts"],
		["loc.bmnw.black_stone_castle_2201", "+Arc_nw:2201:fight", "Arc_nw:2201:consecrate"],
		["loc.bmnw.ant_warrens_2401", "Arc_nw:2401:survey"], ["loc.bmnw.ant_warrens_2401", "Arc_nw:2401:enter_chamber"],
		["loc.bmnw.ant_warrens_2401", "Arc_nw:prep:silvered_moon_salts"], ["loc.bmnw.ant_warrens_2401", "Arc_nw:prep:pixie_honey_bells"],
		["loc.bmnw.ant_warrens_2401", "Arc_nw:prep:alkali_ant_balm"], ["loc.bmnw.ant_warrens_2401", "Arc_nw:prep:cold_iron_pitch"],
		["loc.bmnw.ant_warrens_2401", "Arc_nw:2401:return_valley"], ["loc.bmnw.ant_warrens_2401", "Arc_nw:2401:enter_chamber"],
		["loc.bmnw.ant_warrens_2401", "Arc_nw:2401:fight_queen", "Arc_nw:2401:cull_pollen"],
		["loc.bmnw.ant_warrens_2401", "Arc_nw:prep:alkali_ant_balm"],
		["loc.bmnw.ant_warrens_2401", "+Arc_nw:2401:fight_queen", "Arc_nw:2401:cull_pollen"],
		["loc.bmnw.ant_warrens_2401", "Arc_nw:prep:alkali_ant_balm"],
		["loc.bmnw.ant_warrens_2401", "+Arc_nw:2401:fight_sentinel", "Arc_nw:2401:assay_cube"],
		["loc.bmnw.ant_warrens_2401", "HOME"],
		["loc.bmnw.crimson_hills_2306", "Arc_nw:2306:debrief"], ["loc.bmnw.crimson_hills_2306", "Arc_nw:rest:short"]],
	"northeast_wilds castle" = [["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:silvered_moon_salts"], ["loc.bmnw.crimson_hills_2306", "Arc_nw:prep:silvered_moon_salts"],
		["loc.bmnw.black_stone_castle_2201", "Arc_nw:2201:inspect"], ["loc.bmnw.black_stone_castle_2201", "Arc_nw:2201:wait_full_moon"],
		["loc.bmnw.black_stone_castle_2201", "+Arc_nw:2201:fight", "Arc_nw:2201:consecrate"]],
	"northeast_wilds sentinel" = [["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:alkali_ant_balm"], ["loc.bmnw.crimson_hills_2306", "Arc_nw:buy:alkali_ant_balm"],
		["loc.bmnw.ant_warrens_2401", "Arc_nw:2401:survey"], ["loc.bmnw.ant_warrens_2401", "Arc_nw:2401:cull_pollen"],
		["loc.bmnw.ant_warrens_2401", "Arc_nw:prep:alkali_ant_balm"], ["loc.bmnw.ant_warrens_2401", "Arc_nw:2401:fight_sentinel"],
		["loc.bmnw.ant_warrens_2401", "Arc_nw:prep:alkali_ant_balm"], ["loc.bmnw.ant_warrens_2401", "+Arc_nw:2401:fight_sentinel", "Arc_nw:2401:assay_cube"]],
	castle_intrigue = [["loc.bmci.merry_legs_hall", "Arc_ci:merry_legs:brief"], ["loc.bmci.merry_legs_hall", "Arc_ci:merry_legs:eavesdrop"],
		["loc.bmci.abrams_caravan_quarter", "Arc_ci:abrams:audit"], ["loc.bmci.abrams_caravan_quarter", "Arc_ci:abrams:charter"],
		["loc.bmci.driftwood_isle", "Arc_ci:driftwood:search"],
		["loc.bmci.thornbrush_island", "+Arc_ci:thornbrush:fight", "Arc_ci:thornbrush:calm"],
		["loc.bmci.temple_of_thoth", "Arc_ci:thoth:seal"], ["loc.bmci.temple_of_thoth", "Arc_ci:buy:antitoxin_tonic"], ["loc.bmci.temple_of_thoth", "Arc_ci:buy:antitoxin_tonic"],
		["loc.bmci.temple_of_thoth", "HOME"],
		["loc.bmci.emporium_arcane", "Arc_ci:emporium:thil"],
		["loc.bmci.sandstone_island", "+Arc_ci:sandstone:fight", "Arc_ci:sandstone:infiltrate"],
		["loc.bmci.honorable_men_cellar", "Arc_ci:prep:antitoxin_tonic"], ["loc.bmci.honorable_men_cellar", "Arc_ci:cellar:fight", "Arc_ci:cellar:parley"],
		["loc.bmci.honorable_men_cellar", "Arc_ci:prep:antitoxin_tonic"], ["loc.bmci.honorable_men_cellar", "+Arc_ci:cellar:fight", "Arc_ci:cellar:parley"],
		["loc.bmci.emporium_arcane", "Arc_ci:emporium:sell_viz"],
		["loc.bmci.temple_of_thoth", "Arc_ci:thoth:decipher"], ["loc.bmci.merry_legs_hall", "NEXT"],
		["loc.bmci.deep_vault_gallery", "Arc_ci:vault:unseal"],
		["loc.bmci.emporium_arcane", "Arc_ci:emporium:thil"], ["loc.bmci.emporium_arcane", "Arc_ci:buy:alchemist_tinder"], ["loc.bmci.emporium_arcane", "Arc_ci:buy:alchemist_tinder"],
		["loc.bmci.deep_vault_gallery", "Arc_ci:prep:alchemist_tinder"], ["loc.bmci.deep_vault_gallery", "Arc_ci:gallery:fight", "Arc_ci:gallery:passphrase"],
		["loc.bmci.deep_vault_gallery", "Arc_ci:prep:alchemist_tinder"], ["loc.bmci.deep_vault_gallery", "+Arc_ci:gallery:fight", "Arc_ci:gallery:passphrase"],
		["loc.bmci.deep_vault_gallery", "HOME"],
		["loc.bmci.temple_of_thoth", "Arc_ci:buy:thoth_sun_lens"], ["loc.bmci.temple_of_thoth", "Arc_ci:buy:thoth_sun_lens"],
		["loc.bmci.emporium_arcane", "Arc_ci:buy:vault_anchor_ward"], ["loc.bmci.emporium_arcane", "Arc_ci:buy:vault_anchor_ward"],
		["loc.bmci.deep_vault_scriptorium", "Arc_ci:scriptorium:survey"], ["loc.bmci.deep_vault_scriptorium", "Arc_ci:prep:thoth_sun_lens"], ["loc.bmci.deep_vault_scriptorium", "Arc_ci:prep:vault_anchor_ward"],
		["loc.bmci.deep_vault_scriptorium", "+Arc_ci:scriptorium:fight", "Arc_ci:scriptorium:mirrors"],
		["loc.bmci.deep_vault_crucible", "Arc_ci:crucible:inspect"], ["loc.bmci.deep_vault_crucible", "Arc_ci:prep:thoth_sun_lens"], ["loc.bmci.deep_vault_crucible", "Arc_ci:prep:vault_anchor_ward"],
		["loc.bmci.deep_vault_crucible", "+Arc_ci:crucible:fight", "Arc_ci:crucible:stabilize"],
		["loc.bmci.deep_vault_crucible", "Arc_ci:accord:council_and_thoth"],
		["loc.bmci.merry_legs_hall", "Arc_ci:rest:short"]],
	"castle_intrigue pills" = [["loc.bmci.merry_legs_hall", "Arc_ci:merry_legs:brief"], ["loc.bmci.merry_legs_hall", "Arc_ci:merry_legs:eavesdrop"],
		["loc.bmci.abrams_caravan_quarter", "Arc_ci:abrams:audit"], ["loc.bmci.abrams_caravan_quarter", "Arc_ci:abrams:charter"],
		["loc.bmci.driftwood_isle", "Arc_ci:driftwood:search"],
		["loc.bmci.thornbrush_island", "Arc_ci:thornbrush:calm"],
		["loc.bmci.temple_of_thoth", "Arc_ci:thoth:seal"], ["loc.bmci.temple_of_thoth", "Arc_ci:buy:antitoxin_tonic"], ["loc.bmci.temple_of_thoth", "Arc_ci:buy:thoth_sun_lens"],
		["loc.bmci.temple_of_thoth", "HOME"],
		["loc.bmci.emporium_arcane", "Arc_ci:emporium:thil"], ["loc.bmci.emporium_arcane", "Arc_ci:buy:alchemist_tinder"], ["loc.bmci.emporium_arcane", "Arc_ci:buy:vault_anchor_ward"],
		["loc.bmci.sandstone_island", "Arc_ci:sandstone:infiltrate"],
		["loc.bmci.honorable_men_cellar", "Arc_ci:cellar:parley"],
		["loc.bmci.emporium_arcane", "Arc_ci:emporium:sell_viz"], ["loc.bmci.emporium_arcane", "Arc_ci:emporium:viz_club"],
		["loc.bmci.temple_of_thoth", "Arc_ci:thoth:decipher"],
		["loc.bmci.deep_vault_gallery", "Arc_ci:vault:unseal"],
		["loc.bmci.deep_vault_gallery", "Arc_ci:prep:antitoxin_tonic"], ["loc.bmci.deep_vault_gallery", "Arc_ci:prep:thoth_sun_lens"],
		["loc.bmci.deep_vault_gallery", "Arc_ci:prep:vault_anchor_ward"], ["loc.bmci.deep_vault_gallery", "Arc_ci:prep:alchemist_tinder"],
		["loc.bmci.deep_vault_gallery", "HOME"],
		["loc.bmci.deep_vault_gallery", "Arc_ci:gallery:passphrase"],
		["loc.bmci.deep_vault_scriptorium", "Arc_ci:scriptorium:survey"], ["loc.bmci.deep_vault_scriptorium", "Arc_ci:scriptorium:mirrors"],
		["loc.bmci.deep_vault_crucible", "Arc_ci:crucible:inspect"], ["loc.bmci.deep_vault_crucible", "Arc_ci:crucible:stabilize"],
		["loc.bmci.deep_vault_crucible", "Arc_ci:accord:grand_kingdom_and_guilds"],
		["loc.bmci.emporium_arcane", "Arc_ci:emporium:sell_viz"], ["loc.bmci.emporium_arcane", "Arc_ci:emporium:sell_viz"], ["loc.bmci.emporium_arcane", "Arc_ci:buy:emporium_rare_signet"],
		["loc.bmci.merry_legs_hall", "Arc_ci:rest:short"]],
	"castle_intrigue uncharmed" = [["loc.bmci.deep_vault_gallery", "Arc_ci:vault:unseal"],
		["loc.bmci.deep_vault_gallery", "Arc_ci:gallery:passphrase"],
		["loc.bmci.temple_of_thoth", "Arc_ci:buy:thoth_sun_lens"], ["loc.bmci.temple_of_thoth", "Arc_ci:buy:thoth_sun_lens"],
		["loc.bmci.deep_vault_scriptorium", "Arc_ci:scriptorium:survey"], ["loc.bmci.deep_vault_scriptorium", "Arc_ci:prep:thoth_sun_lens"],
		["loc.bmci.deep_vault_scriptorium", "+Arc_ci:scriptorium:fight", "Arc_ci:scriptorium:mirrors"],
		["loc.bmci.deep_vault_crucible", "Arc_ci:crucible:inspect"], ["loc.bmci.deep_vault_crucible", "Arc_ci:prep:thoth_sun_lens"],
		["loc.bmci.deep_vault_crucible", "+Arc_ci:crucible:fight", "Arc_ci:crucible:stabilize"],
		["loc.bmci.deep_vault_crucible", "Arc_ci:accord:council_and_thoth"]]}
## Ways of a region: two places, and the journey between them; without one it is a few steps.
const WAYS_OF := {borders = [["loc.bm.harbor", "loc.bmb1.fishing_dock", "leg.bm.0913_to_0912"], ["loc.bm.harbor", "loc.bmb1.inuacus_gate", "leg.bm.0913_to_1113"], ["loc.bm.harbor", "loc.bmb1.blackoak_gate", "leg.bm.0913_to_0407"], ["loc.bmb1.blackoak_gate", "loc.bmb1.caravan_ridge", "leg.bm.0407_to_0702"],
	["loc.bmb1.fishing_dock", "loc.bmb1.signal_tower"], ["loc.bmb1.inuacus_gate", "loc.bmb1.inuacus_hall"], ["loc.bmb1.blackoak_gate", "loc.bmb1.blackoak_hall"], ["loc.bmb1.blackoak_gate", "loc.bmb1.blackoak_stores"], ["loc.bmb1.caravan_ridge", "loc.bmb1.caravan_wagons"], ["loc.bmb1.caravan_wagons", "loc.bmb1.caravan_hollow"],
	["loc.bmb1.blackoak_gate", "loc.bmb2.keep_portico", "leg.bm.0407_to_0309"], ["loc.bmb1.blackoak_gate", "loc.bmb2.march_ridge", "leg.bm.0407_to_0107"], ["loc.bm.harbor", "loc.bmb2.jorvik_gate", "leg.bm.0913_to_1316"],
	["loc.bmb2.keep_portico", "loc.bmb2.keep_alembic_wing"], ["loc.bmb2.keep_alembic_wing", "loc.bmb2.keep_great_hall"], ["loc.bmb2.march_ridge", "loc.bmb2.march_baggage"], ["loc.bmb2.march_baggage", "loc.bmb2.march_command"], ["loc.bmb2.jorvik_gate", "loc.bmb2.jorvik_market"], ["loc.bmb2.jorvik_market", "loc.bmb2.jorvik_manor"]],
	legacy = [["loc.bm.temple", "loc.bmu.gate"], ["loc.bm.temple", "loc.bm.inn"], ["loc.bmu.gate", "loc.bm.inn"], ["loc.bmu.gate", "loc.bml.bluff_overlook"], ["loc.bml.bluff_overlook", "loc.bml.gatehouse"], ["loc.bml.gatehouse", "loc.bml.scriptorium"], ["loc.bml.gatehouse", "loc.bml.barracks"], ["loc.bml.barracks", "loc.bml.sanctum"], ["loc.bm.temple", "loc.bml.coven_landing"], ["loc.bml.coven_landing", "loc.bml.coven_shrine"]],
	ostrobard = [["loc.bmo.muncaester_1305", "loc.bmo.wedmor_1002"], ["loc.bmo.muncaester_1305", "loc.bmo.centaur_range_1103"], ["loc.bmo.muncaester_1305", "loc.bmo.egberts_farm_1503"], ["loc.bmo.wedmor_1002", "loc.bmo.centaur_range_1103"], ["loc.bmo.centaur_range_1103", "loc.bmo.egberts_farm_1503"],
		["loc.bmo.muncaester_1305", "loc.bmo.camden_1302"], ["loc.bmo.wedmor_1002", "loc.bmo.camden_1302"], ["loc.bmo.egberts_farm_1503", "loc.bmo.camden_1302"], ["loc.bmo.muncaester_1305", "loc.bmo.ethanfeld_1506"], ["loc.bmo.egberts_farm_1503", "loc.bmo.ethanfeld_1506"], ["loc.bmo.camden_1302", "loc.bmo.ethanfeld_1506"], ["loc.bmo.ethanfeld_1506", "loc.bmo.roc_kill_1706"]],
	raven = [["loc.bm.harbor", "loc.bmr.wessex_keep"], ["loc.bmr.wessex_keep", "loc.bmr.rinisar_ridge"], ["loc.bmr.rinisar_ridge", "loc.bmr.rinisar_camp"], ["loc.bmr.wessex_keep", "loc.bmr.hydra_approach"], ["loc.bmr.rinisar_ridge", "loc.bmr.hydra_approach"], ["loc.bmr.hydra_approach", "loc.bmr.hydra_cave"],
		["loc.bmr.wessex_keep", "loc.bmr.bateater_hollow"], ["loc.bmr.bateater_hollow", "loc.bmr.tribute_gate"], ["loc.bmr.tribute_gate", "loc.bmr.tribute_hall"], ["loc.bmr.tribute_gate", "loc.bmr.bloodcrusher_ledge"], ["loc.bmr.bloodcrusher_ledge", "loc.bmr.taldane_ridge"],
		["loc.bmr.tribute_gate", "loc.bmr.raven_ravines"], ["loc.bmr.raven_ravines", "loc.bmr.raven_stockade"], ["loc.bmr.raven_ravines", "loc.bmr.elana_sanctum"]],
	vasan = [["loc.bmv.ysby_harbor", "loc.bmv.tavis_shrine", "leg.bmv.2411_to_1515", true], ["loc.bmv.tavis_shrine", "loc.bmv.ysby_harbor", "leg.bmv.1515_to_2411", true],
		["loc.bmv.ysby_harbor", "loc.bmv.kostbera_hut", "leg.bmv.2411_to_2707", true], ["loc.bmv.kostbera_hut", "loc.bmv.ysby_harbor", "leg.bmv.2707_to_2411", true],
		["loc.bmv.ysby_harbor", "loc.bmv.crab_shoals", "leg.bmv.2411_to_2706", true], ["loc.bmv.crab_shoals", "loc.bmv.ysby_harbor", "leg.bmv.2706_to_2411", true],
		["loc.bmv.tavis_shrine", "loc.bmv.supply_cove", "leg.bmv.1515_to_2015", true], ["loc.bmv.supply_cove", "loc.bmv.egil_anchorage", "leg.bmv.2015_to_1406", true],
		["loc.bmv.egil_anchorage", "loc.bmv.ysby_harbor", "leg.bmv.1406_to_2411", true],
		["loc.bmv.gamla_thingstead", "loc.bmv.taldane_hall", "leg.bmv.2509_to_2505", true], ["loc.bmv.taldane_hall", "loc.bmv.daretop_hall", "leg.bmv.2505_to_2704", true],
		["loc.bmv.daretop_hall", "loc.bmv.gamla_thingstead", "leg.bmv.2704_to_2509", true],
		["loc.bmv.taldane_hall", "loc.bmv.thingstead_council", "leg.bmv.taldane_to_moot", true], ["loc.bmv.daretop_hall", "loc.bmv.thingstead_council", "leg.bmv.2704_to_moot", true],
		["loc.bmv.gamla_thingstead", "loc.bmv.thingstead_council", "leg.bmv.2509_to_moot", true]],
	smoking_bay = [["loc.bmsb.harbor_viz_club", "loc.bmsb.neptar_grotto"], ["loc.bmsb.harbor_viz_club", "loc.bmsb.imperial_fleet_1112"], ["loc.bmsb.harbor_viz_club", "loc.bmsb.mermaid_isle_2114"],
		["loc.bmsb.neptar_grotto", "loc.bmsb.maelstrom_0909"], ["loc.bmsb.neptar_grotto", "loc.bmsb.imperial_fleet_1112"], ["loc.bmsb.maelstrom_0909", "loc.bmsb.imperial_fleet_1112"],
		["loc.bmsb.imperial_fleet_1112", "loc.bmsb.ochre_lagoon_1816"], ["loc.bmsb.ochre_lagoon_1816", "loc.bmsb.ochre_ship_2618"], ["loc.bmsb.ochre_lagoon_1816", "loc.bmsb.dragon_turtle_1914"],
		["loc.bmsb.ochre_ship_2618", "loc.bmsb.azure_grottos_2416"], ["loc.bmsb.mermaid_isle_2114", "loc.bmsb.viz_pillars_2410"], ["loc.bmsb.mermaid_isle_2114", "loc.bmsb.azure_grottos_2416"],
		["loc.bmsb.mermaid_isle_2114", "loc.bmsb.dragon_turtle_1914"], ["loc.bmsb.viz_pillars_2410", "loc.bmsb.azure_grottos_2416"], ["loc.bmsb.azure_grottos_2416", "loc.bmsb.crystalline_2714"],
		["loc.bmsb.azure_grottos_2416", "loc.bmsb.dragon_turtle_1914"]],
	dragon_mountain = [["loc.bmdm.ethanfeld_1506", "loc.bmdm.ruined_settlement_1902"], ["loc.bmdm.ruined_settlement_1902", "loc.bmdm.scytheback_caverns_2105"], ["loc.bmdm.ethanfeld_1506", "loc.bmdm.scytheback_caverns_2105"],
		["loc.bmdm.ethanfeld_1506", "loc.bmdm.naomis_island_1307"], ["loc.bmdm.naomis_island_1307", "loc.bmdm.mountain_slopes_1309"], ["loc.bmdm.ethanfeld_1506", "loc.bmdm.mountain_slopes_1309"],
		["loc.bmdm.mountain_slopes_1309", "loc.bmdm.wizards_isle_1309"],
		["loc.bmdm.wizards_isle_1309", "loc.bmdm.ethanfeld_1506", "loc.bmdm.ethanfeld_1506", true],
		["loc.bmdm.wizards_isle_1309", "loc.bmdm.naomis_island_1307", "loc.bmdm.naomis_island_1307", true]],
	western_wilds = [["loc.bmww.oldan_hold_0217", "loc.bmww.boar_valley_0318"], ["loc.bmww.oldan_hold_0217", "loc.bmww.nixie_islands_0415"],
		["loc.bmww.nixie_islands_0415", "loc.bmww.lake_king_court_0515"], ["loc.bmww.lake_king_court_0515", "loc.bmww.oldan_hold_0217", "loc.bmww.oldan_hold_0217", true],
		["loc.bmww.oldan_hold_0217", "loc.bmww.kobold_grove_0413"], ["loc.bmww.nixie_islands_0415", "loc.bmww.kobold_grove_0413"],
		["loc.bmww.kobold_grove_0413", "loc.bmww.pendar_crags_0211"], ["loc.bmww.oldan_hold_0217", "loc.bmww.pendar_crags_0211"],
		["loc.bmww.oldan_hold_0217", "loc.bmww.ruchill_burn_0616"], ["loc.bmww.lake_king_court_0515", "loc.bmww.ruchill_burn_0616"],
		["loc.bmww.oldan_hold_0217", "loc.bmww.black_dragon_fen_0214"], ["loc.bmww.kobold_grove_0413", "loc.bmww.black_dragon_fen_0214"],
		["loc.bmww.pendar_crags_0211", "loc.bmww.daur_anthar_0105"], ["loc.bmww.oldan_hold_0217", "loc.bmww.daur_anthar_0105"],
		["loc.bmww.black_dragon_fen_0214", "loc.bmww.daur_anthar_0105"]],
	southern_frontier = [["loc.bmsf.norbury_castle_1518", "loc.bmsf.hill_giant_steading_1217"], ["loc.bmsf.norbury_castle_1518", "loc.bmsf.smuggler_isles_1306"],
		["loc.bmsf.hill_giant_steading_1217", "loc.bmsf.smuggler_isles_1306"], ["loc.bmsf.norbury_castle_1518", "loc.bmsf.chimera_island_1014"],
		["loc.bmsf.hill_giant_steading_1217", "loc.bmsf.chimera_island_1014"], ["loc.bmsf.smuggler_isles_1306", "loc.bmsf.shelleater_clans_1609"],
		["loc.bmsf.norbury_castle_1518", "loc.bmsf.shelleater_clans_1609"], ["loc.bmsf.chimera_island_1014", "loc.bmsf.shelleater_clans_1609"],
		["loc.bmsf.shelleater_clans_1609", "loc.bmsf.weretiger_monolith_1709"], ["loc.bmsf.norbury_castle_1518", "loc.bmsf.weretiger_monolith_1709"]],
	greywoods_shire = [["loc.bmgw.greenton_sack_0610", "loc.bmgw.strangeholms_0409"], ["loc.bmgw.greenton_sack_0610", "loc.bmgw.ashdown_0608"],
		["loc.bmgw.strangeholms_0409", "loc.bmgw.ashdown_0608"], ["loc.bmgw.ashdown_0608", "loc.bmgw.stardell_falls_0804"],
		["loc.bmgw.greenton_sack_0610", "loc.bmgw.stardell_falls_0804"], ["loc.bmgw.stardell_falls_0804", "loc.bmgw.planar_fire_breach_0605"],
		["loc.bmgw.ashdown_0608", "loc.bmgw.planar_fire_breach_0605"], ["loc.bmgw.stardell_falls_0804", "loc.bmgw.rednut_snake_dens_0302"],
		["loc.bmgw.planar_fire_breach_0605", "loc.bmgw.rednut_snake_dens_0302"], ["loc.bmgw.ashdown_0608", "loc.bmgw.rednut_snake_dens_0302"]],
	northeast_wilds = [["loc.bmnw.crimson_hills_2306", "loc.bmnw.pixie_village_2203"], ["loc.bmnw.pixie_village_2203", "loc.bmnw.black_stone_castle_2201"],
		["loc.bmnw.crimson_hills_2306", "loc.bmnw.black_stone_castle_2201"], ["loc.bmnw.black_stone_castle_2201", "loc.bmnw.ant_warrens_2401"],
		["loc.bmnw.pixie_village_2203", "loc.bmnw.ant_warrens_2401"], ["loc.bmnw.crimson_hills_2306", "loc.bmnw.ant_warrens_2401"]],
	castle_intrigue = [["loc.bmci.merry_legs_hall", "loc.bmci.temple_of_thoth"], ["loc.bmci.merry_legs_hall", "loc.bmci.emporium_arcane"], ["loc.bmci.merry_legs_hall", "loc.bmci.abrams_caravan_quarter"], ["loc.bmci.merry_legs_hall", "loc.bmci.honorable_men_cellar"],
		["loc.bmci.temple_of_thoth", "loc.bmci.emporium_arcane"], ["loc.bmci.temple_of_thoth", "loc.bmci.abrams_caravan_quarter"], ["loc.bmci.temple_of_thoth", "loc.bmci.honorable_men_cellar"],
		["loc.bmci.emporium_arcane", "loc.bmci.abrams_caravan_quarter"], ["loc.bmci.emporium_arcane", "loc.bmci.honorable_men_cellar"], ["loc.bmci.abrams_caravan_quarter", "loc.bmci.honorable_men_cellar"],
		["loc.bmci.abrams_caravan_quarter", "loc.bmci.driftwood_isle"], ["loc.bmci.abrams_caravan_quarter", "loc.bmci.thornbrush_island"], ["loc.bmci.abrams_caravan_quarter", "loc.bmci.sandstone_island"],
		["loc.bmci.driftwood_isle", "loc.bmci.thornbrush_island"], ["loc.bmci.thornbrush_island", "loc.bmci.sandstone_island"], ["loc.bmci.driftwood_isle", "loc.bmci.sandstone_island"],
		["loc.bmci.merry_legs_hall", "loc.bmci.deep_vault_gallery"], ["loc.bmci.temple_of_thoth", "loc.bmci.deep_vault_gallery"], ["loc.bmci.emporium_arcane", "loc.bmci.deep_vault_gallery"],
		["loc.bmci.deep_vault_gallery", "loc.bmci.deep_vault_scriptorium"], ["loc.bmci.deep_vault_scriptorium", "loc.bmci.deep_vault_crucible"]]}
## What the button of a way is called, before the place it leads to.
const STEP := {borders = "local:", legacy = "leg_travel:", ostrobard = "bmo:travel:", raven = "rv_travel:", vasan = "vs_travel:", smoking_bay = "sb:travel:", dragon_mountain = "bmdm:travel:", western_wilds = "bmww:travel:", southern_frontier = "sf:travel:", greywoods_shire = "gw:travel:", northeast_wilds = "nw:travel:", castle_intrigue = "ci:travel:"}
const NIGHT := {borders = "Arc_b1:rest_long", legacy = "Arc_l1:inn_long_rest", ostrobard = "Arc_bmo:rest:long", raven = "Arc_rv:long_rest", vasan = "Arc_vs:long_rest", smoking_bay = "Arc_sb:rest:long", dragon_mountain = "Arc_bmdm:rest:long", western_wilds = "Arc_bmww:rest:long", southern_frontier = "Arc_sf:rest:long", greywoods_shire = "Arc_gw:rest:long", northeast_wilds = "Arc_nw:rest:long", castle_intrigue = "Arc_ci:rest:long"}
## Action that opens part 2 where there is no NextPart button.
const UNLOCK := {ostrobard = "bmo:unlock_slice2", vasan = "vs:enter_s2", smoking_bay = "sb:unlock_slice2", dragon_mountain = "bmdm:unlock_slice2", western_wilds = "bmww:unlock_slice2", southern_frontier = "sf:1518:seal_charter", greywoods_shire = "gw:0610:seal_warrant", northeast_wilds = "nw:2306:seal_warrant"}
## Every fight of a region.
const FIGHTS := {borders = ["bmb1.shore_scouts", "bmb1.troll_wagon_pack", "bmb1.troll_prowlers", "bmb1.troll_carrion_pair", "bmb2.ochre_jellies", "bmb2.black_pudding", "bm.0107.vanguard", "bm.0107.supply_train", "bm.0107.sigrun_command", "bmb2.maracan_court"],
	legacy = ["bml.gatehouse", "bml.scriptorium", "bml.barracks", "bml.darkheart"], "legacy coven" = ["bml.coven_shrine"], "legacy report" = [],
	ostrobard = ["bmo.1103_centaurs", "bmo.1503_hippogriffs", "bmo.1302_camden_mines", "bmo.1706_roc_isolated"], "ostrobard unprepared" = ["bmo.1706_roc_unprepared"],
	raven = ["bmr.rinisar_camp", "bmr.hydra_cave", "bmr.bateaters", "bmr.tribute_place", "bmr.bloodcrushers", "bmr.elana_sanctum"],
	vasan = ["bmv.crab_shoals", "bmv.supply_guards", "bmv.egil_vanguard", "bmv.egil_command", "bmv.taldane_ragnar", "bmv.daretop_hamdir", "bmv.gamla_yngvar"],
	"vasan force" = ["bmv.egil_command", "bmv.taldane_ragnar", "bmv.daretop_hamdir", "bmv.gamla_yngvar"],
	smoking_bay = ["bmsb.0909_maelstrom", "bmsb.1112_wreck", "bmsb.1816_lagoon", "bmsb.2618_ochre_ship", "bmsb.2416_azure_trial", "bmsb.2714_skeleton", "bmsb.1914_dragon_turtle"],
	"smoking_bay ship" = ["bmsb.2618_ochre_ship"], "smoking_bay stealth" = [], "smoking_bay colossus" = ["bmsb.2714_skeleton"],
	dragon_mountain = ["bmdm.1902_silver_mines", "bmdm.2105_young_red_dragon", "bmdm.1307_naomi_glade", "bmdm.1309_slopes_flyers"],
	"dragon_mountain dakack" = ["bmdm.2105_dakack_lethal"], "dragon_mountain scytheback" = ["bmdm.2105_scytheback_lethal"],
	"dragon_mountain defiance" = ["bmdm.1309_wizard_defiance_lethal"], "dragon_mountain tribute" = [],
	western_wilds = ["bmww.0318_giant_boars", "bmww.0211_graptar_guard", "bmww.0413_cruk_kobolds", "bmww.0415_nixie_sisters", "bmww.0515_lake_king_court", "bmww.0105_daur_anthar_guardian", "bmww.0616_ruchill_gorge_bridge", "bmww.0214_young_black_dragon"],
	"western_wilds nixies" = ["bmww.0415_nixie_sisters", "bmww.0515_lake_king_court"],
	"western_wilds adult" = ["bmww.0214_adult_black_dragon_lethal"], "western_wilds pair" = ["bmww.0214_black_dragon_pair_lethal"],
	southern_frontier = ["bmsf.1217_hill_giants", "bmsf.1306_smuggler_cove", "bmsf.1014_chimera_pair", "bmsf.1609_shelleater_ambush", "bmsf.1709_weretiger_monolith"],
	"southern_frontier monolith" = ["bmsf.1709_weretiger_monolith"],
	"southern_frontier excise" = [],
	greywoods_shire = ["bmgw.0610_sack_extortion", "bmgw.0409_strangeholms_oozes", "bmgw.0608_ashdown_creek", "bmgw.0605_planar_fire_breach", "bmgw.0302_rednut_snakes"],
	"greywoods_shire rednut" = ["bmgw.0302_rednut_snakes"],
	northeast_wilds = ["bmnw.2306_crimson_ravine", "bmnw.2203_pixie_canopy", "bmnw.2201_cursed_castle_fullmoon", "bmnw.2401_ant_queen_chamber", "bmnw.2401_cube_sentinel"],
	"northeast_wilds castle" = ["bmnw.2201_cursed_castle_fullmoon"],
	"northeast_wilds sentinel" = ["bmnw.2401_cube_sentinel"],
	castle_intrigue = ["bmci.thornbrush_boars", "bmci.sandstone_smugglers", "bmci.honorable_men_cellar", "bmci.deep_vault_constructs", "bmci.deep_vault_scriptorium", "bmci.deep_vault_crucible"],
	"castle_intrigue pills" = [],
	"castle_intrigue uncharmed" = ["bmci.deep_vault_scriptorium", "bmci.deep_vault_crucible"]}
const FIRST_PART := {borders = ["bmb1"], ostrobard = ["bmo.1103", "bmo.1503"], raven = ["bmr.rinisar_camp", "bmr.hydra_cave"], vasan = ["bmv.crab_shoals", "bmv.supply_guards", "bmv.egil_vanguard", "bmv.egil_command"], smoking_bay = ["bmsb.0909", "bmsb.1112", "bmsb.1816", "bmsb.2618"], dragon_mountain = ["bmdm.1902", "bmdm.2105"], western_wilds = ["bmww.0318", "bmww.0211", "bmww.0413", "bmww.0415", "bmww.0515"], southern_frontier = ["bmsf.1217", "bmsf.1306"], greywoods_shire = ["bmgw.0610", "bmgw.0409", "bmgw.0608"], northeast_wilds = ["bmnw.2306", "bmnw.2203"], castle_intrigue = ["bmci.thornbrush_boars", "bmci.sandstone_smugglers", "bmci.honorable_men_cellar"]}      ## how the fights of a first part begin
## A choice that begins a fight; the names differ from region to region.
static var _fights := RegEx.create_from_string(":(combat|fight|holmgang|trial|raid)|combat_")
const TRIES := 2      ## how often a fight is tried before the party settles it in another way, if there is one
var land := ""
var land_part := ""
var _fight := ""      ## the goal whose fight it is
var _hurt := false      ## since the last rest
var _rested := 0      ## nights in the open since the last fight
var _loads := false      ## back to the save from before the fight, in the menu

func _init(p_: Autoplay, args: Dictionary) -> void:
	super(p_, args)
	land = args.region
	land_part = args.get("part", "")
	goals = ROUTES.get(land + " " + route, ROUTES[land])
	at = 0
	for i in goals.size(): if args.get("goal", "-") in str(goals[i]) and at == 0: at = i

## In a region the server lists spells, light and supplies as possible and refuses them all.
func known(text: String) -> bool: return text.begins_with("Return to Castle Blackmarsh from the active") or text in [Link.CODES.finish_active_arc_combat_first, Link.CODES.retreat_only_from_0918_conclave, Link.CODES.ward_boon_invalid_encounter, Link.CODES.partial_recon_requires_bluff_and_interior_or_coven_intel]

func _place(s: Dictionary) -> String:
	var r := Region.of(s.campaign)
	return r.location_id if r else super(s)

func next(s: Dictionary) -> void:
	_loads = false
	var c: Dictionary = s.campaign
	if p.game.args.has("record"):
		var f := FileAccess.open(p.game.args.record, FileAccess.READ_WRITE if FileAccess.file_exists(p.game.args.record) else FileAccess.WRITE)
		f.seek_end()
		f.store_line(JSON.stringify({campaign = Link.whole(c), room = {}}))
	if resumes:
		resumes = false
		if not bare: _compare(s)
	if battle.hud.camp.sure.visible:
		p._fault("a question is left open: " + battle.hud.camp.sure.text)
		await p.press("SureNo")
		return
	if _place(s) != here:
		here = _place(s)
		print("== %s, day %d, %s gp, %s" % [here, District._day(c.view), c.view.currency_gp, ", ".join(c.party.map(func(x: Dictionary) -> String: return "%s %d/%d" % [x.record.name, x.unit.hp, x.unit.hp_max]))])
	await p.shot("place_" + here.trim_prefix("loc."), .7)
	if await _risen(s): return
	if Region.active(c) == "": await _in_castle(s)
	else: await _in_region(s)

## Between two journeys: healing and a bed, then back.
func _in_castle(s: Dictionary) -> void:
	var c: Dictionary = s.campaign
	if c.view.get("document") is Dictionary:
		await _press("CloseDocument")
		return
	if await _care(s): return
	_hurt = false
	await _clears()
	if not here in ["loc.bm.harbor", "loc.bmu.gate", "loc.bm.temple", "loc.bm.inn"] and await _go(c, "loc.bm.harbor"): return
	if c.view.get("dialogue_actor") != null:      # first out of a talk
		for a: Dictionary in c.view.actions: if "leave" in a.id:
			await _press("Do_" + a.id)
			return
	if _seen.get("signet_trip", false):
		if here != "loc.bm.harbor" and await _go(c, "loc.bm.harbor"): return
		var hooks: Array = Clicks.list(c.regional_arcs, "hub_hooks")
		var signet: Array = hooks.filter(func(h: Dictionary) -> bool: return (h.id as String).begins_with("hub:vasan:signet_") and h.enabled)
		if signet:
			if not battle.hud.district._open.has("Hooks"):
				if not await p.press("FoldHooks"): p._fault("L5+ Regional Arcs hooks do not unfold")
				await p.shot("harbor_signet_hooks", .2)
				return
			var pick: String = "Hook_" + str(signet[0].id)
			for h: Dictionary in signet: if h.id == "hub:vasan:signet_haggle": pick = "Hook_" + str(h.id)
			await p.shot("harbor_signet_hook", .2)
			await _press(pick)
			return
	var way := ""
	for a: Dictionary in c.regional_arcs.available_arcs: if (a.launch_intent.method as String).trim_prefix("enter_") == land and (way == "" or a.started or land_part) and (land_part == "" or a.started or a.id.ends_with("slice" + land_part)): way = a.id
	if not battle.hud.camp.regions.visible:
		if not await p.press("Open_Regional arcs"): p._fault("the list of regions does not open")
		await p.shot("regions", .2)
		return
	for a: Dictionary in c.regional_arcs.available_arcs: if Region.can_go(a.launch_intent) != (_button("Enter_" + a.id) != null): p._fault("%s: can be entered is %s" % [a.title, _button("Enter_" + a.id) != null])
	await _press("Enter_" + way)

func _in_region(s: Dictionary) -> void:
	var c: Dictionary = s.campaign
	var r := Region.of(c)
	if _seen.has("left"):
		var other: Array[String] = []
		if _seen.get("signet_trip", false):
			_seen.erase("signet_trip")
			for k: String in ["place", "slice", "reputation", "npc_status", "grain_pledge", "omens_read"]: _differ(k, _seen.left.get(k), _stays(r).get(k), other)
			if r.get("signet_status") != "recovered": other.append("signet_status is %s instead of recovered" % str(r.get("signet_status")))
			if not Clicks.list(r, "actions").any(func(a: Dictionary) -> bool: return a.id == "vs:deliver_signet"): other.append("vs:deliver_signet is not offered after signet recovery")
			print("region: back in %s with signet, %s" % [land, "state intact" if other.is_empty() else "; ".join(other)])
		else:
			_differ("", _seen.left, _stays(r), other)
			print("region: back in %s, %s" % [land, "as it was left" if other.is_empty() else "; ".join(other)])
		_seen.erase("left")
		for o in other: p._fault("the region is not as it was left: " + o)
	if _seen.get("fighting", ""):      # the fight is over: the party is in the region again
		var enc_status: Variant = r.encounters.get("encounter." + _seen.fighting) if r.get("encounters") is Dictionary else null
		var won: bool = "Victory" in "".join(r.messages) or enc_status is String and enc_status != "" and enc_status != "unresolved"
		print("  fight %s %s: %s" % [_seen.fighting, "won" if won else "not won", " / ".join(r.messages).left(180)])
		if won: _seen["won " + _seen.fighting] = true
		_seen.erase("fighting")
		await p.shot("after_" + here.trim_prefix("loc."), .3)
		var down := fallen(c)
		if loses:
			at = goals.size()
			await _end(s)
			return
		if down and (not won or goals[_at_before].size() > 2):
			print("  down after the fight: ", ", ".join(down))
			if won: rounds[_fight] = TRIES + 1      # won once is enough
			await _takes_back("StoryMenu")
			return
	if stop_at and choices >= stop_at:
		await _leave()
		return
	if await _reads(): return
	if await _aside(s): return
	if await _rests(s): return
	if at >= goals.size() or until and at > 0 and goals[at - 1][1] == until:
		await _end(s)
		return
	var g: Array = goals[at]
	if g[0] and here != g[0]:
		if not await _goes(g[0]):
			p._fault("no way from %s to %s" % [here, g[0]])
			p._finish(2)
		return
	for id: String in g.slice(1):
		var again := id.begins_with("+")
		id = id.trim_prefix("+")
		if id in ["NEXT", "HOME", "SIGNET", "MEND"]:
			if await _special_way(id, r): return
			continue
		if id.ends_with("*"): id = _begins(id.trim_suffix("*"))
		if not id or not _button(id): continue
		var is_fight := _fights.search(id) != null
		if is_fight and route == "quick" and g.size() > 2: continue
		var k := "%d %s" % [at, id]
		if is_fight and not rounds.has(k) and _first("saves " + k):
			await _menu_save()
			return
		if is_fight: _fight = k
		rounds[k] = rounds.get(k, 0) + 1
		if rounds[k] > (TRIES if again else 1): continue
		_dead_before = dead.duplicate()
		_at_before = at
		if is_fight: fights += 1
		if not again: at += 1
		await _press(id)
		return
	at += 1

## The first button that begins so and can be pressed: which hero opens a shutter, for instance, is the server's list.
func _begins(name_: String) -> String:
	for b: Button in battle.hud.district.blocks.Deeds.find_children(name_.validate_node_name() + "*", "Button", true, false): if b.is_visible_in_tree() and not b.disabled: return b.name
	return ""

## The pages of the ledger and the large map, each once.
func _reads() -> bool:
	var d := battle.hud.district
	for t: Array in d.region.tabs(): if _first("page " + t[0]):
		if not await p.press("Tab_" + t[0]) or d.region.tab != t[0]: p._fault("the page %s does not open" % t[1])
		await p.shot("page_" + t[0], .3)
		if t[0] == d.region.tabs()[-1][0]:
			if not await p.press("ExpandMap") or not battle.hud.large_map.visible: p._fault("the large map does not open")
			await p.shot("large_map", .3)
			await _closes(battle.hud.large_map)
		return true
	return false

func _rests(s: Dictionary) -> bool:
	var alive: Array = s.campaign.party.filter(func(y: Dictionary) -> bool: return not y.unit.get("dead", false))
	if not _hurt and not alive.any(func(y: Dictionary) -> bool: return y.unit.hp < y.unit.hp_max * .6): return false
	if _rested < 2 and _button(NIGHT.get(land, "")):
		_rested += 1
		rests += 1
		if _rested == 1: _hurt = false
		await _press(NIGHT[land])
		return true
	if rests > 30:
		_hurt = false
		return false
	await _home(Region.of(s.campaign))
	return true

## What has to be the same when the party comes back.
static func _stays(r: Dictionary) -> Dictionary:
	var kept := {place = r.location_id, reputation = Clicks.list(r, "factions").map(func(f: Dictionary) -> Array: return [f.faction_id, f.reputation]), known = Clicks.list(r, "knowledge").size(),
		actions = r.actions.filter(func(a: Dictionary) -> bool: return a.category != "restoration").map(func(a: Dictionary) -> String: return a.id)}      # a night in the castle heals as well
	for k: String in ["slice", "quests", "encounters", "site_status", "shutters", "scroll_shop", "coven_ward_boon", "active_ward_encounter", "supply_stock", "pyrocantha_armed", "feather_charm_armed", "camden_cold_iron_forged", "dragonbane_volley_enlisted", "roc_distraction_active", "rumor12_status", "hydra_drive_status", "fact_hydra_drive_broken", "fact_rinisar_split", "fact_hydra_sealed", "active_hq_levers", "slave_revolt_tier", "kinkaris_resolution", "kinkaris_skimming_known", "bateaters_halted", "bloodcrushers_halted", "suduk_allied", "raven_council_split", "documents_collected", "documents_delivered", "shared_consumables", "succession_outcome", "grain_pledge", "npc_status", "signet_status", "omens_read", "viz_total", "viz_by_form", "viz_club_member", "viz_club_invited", "pillars_infused", "pillar_tier_title", "fire_resistance_armed", "anchor_bolts_armed", "dragon_scale_ward_owned", "naomi_tide_chart_owned", "slopes_1309_ascended", "slopes_1309_ascent_method", "riddle_06_refuted", "viz_collected", "raven_cipher_known", "fallen_dragon_known", "sapphire_bond_known", "viz_sold", "bolzak_commissions_owned", "acid_resistance_armed", "thunder_bomb_armed", "viz_alloy_edge_armed", "banquet_attended", "graptar_warhammer_owned", "sword_of_law_blessing", "gamli_ingot_recovered", "ruchill_0616_crossed", "ruchill_0616_cross_method", "fire_ward_armed", "silver_edge_armed", "giant_bane_armed", "bog_waders_armed", "smuggler_tide_chart_owned", "maracan_dispatches_audited", "mountain_1309_stone_linked", "all_races_weretigers_witnessed", "stardell_view", "viz_flask_armed", "antivenom_armed", "ash_ward_armed", "alkali_lime_armed", "holbein_painting_status", "rumor03_closed", "rumor04_refuted", "silvanus_temple_visited", "warren_view", "ant_eggs_sorted", "ant_egg_viz_yielded", "rumor18_refuted", "pixie_pollen_musk_owned", "castle_raven_log_recovered", "castle_stone_linked", "moon_salts_armed", "pixie_bells_armed", "ant_balm_armed", "cold_iron_pitch_armed", "abrams_charter_active", "royal_seal_recovered", "royal_seal_verified", "deep_vault_wax_key_owned", "deep_vault_unsealed", "civic_accord_choice", "antitoxin_armed", "sun_lens_armed", "vault_anchor_armed", "alchemist_tinder_armed"]: kept[k] = r.get(k)
	return JSON.parse_string(JSON.stringify(kept))

func _home(r: Dictionary) -> void:
	_seen.left = _stays(r)
	_tired = true      # sees to a bed there
	_rested = 0
	print("  goes to the castle to rest")
	await _press("Return")

func _special_way(id: String, r: Dictionary) -> bool:
	match id:
		"HOME":
			at += 1
			await _home(r)
			return true
		"SIGNET":
			at += 1
			if r.get("signet_status") in ["recovered", "delivered"]: return false
			_seen.signet_trip = true
			await _home(r)
			return true
		"NEXT":
			if land_part == "1":
				at = goals.size()
				return true
			var next_btn: String = "NextPart" if _button("NextPart") else ("Arc_" + str(UNLOCK[land]) if UNLOCK.has(land) else "")
			if not next_btn or not _button(next_btn): return false
			at += 1
			if not land in Region.ONE_WAY:
				await _press(next_btn)
				return true
			if not _seen.has("asked"):
				_seen.asked = true
				if not await p.press("NextPart"): p._fault("no way to the second part")
				await p.shot("next_part", .3)
				if not battle.hud.camp.sure.visible: p._fault("nothing is asked before the first part is left for good")
				await _closes_sure()
			if not await p.press("NextPart"): p._fault("the question cannot be asked again")
			p._expect("NextPart")
			if not await p.press("SureYes"): p._fault("cannot go on to the second part")
			return true
		"MEND":
			for a: Dictionary in r.actions: if a.enabled and "mend" in a.id and rounds.get(a.id, 0) < 3:
				rounds[a.id] = rounds.get(a.id, 0) + 1
				await _press("Arc_" + a.id)
				return true
	return false

func _closes_sure() -> void:
	var was: int = battle.state.state_revision
	if p.keys: await p.key(KEY_ESCAPE)
	else: await p.press("SureNo")
	if battle.hud.camp.sure.visible or battle.state.state_revision != was: p._fault("the question cannot be taken back")

## The next step of the way to a place.
func _goes(to: String) -> bool:
	var from := {here: []}
	var line: Array = [here]
	while line:
		var l: String = line.pop_front()
		for w: Array in WAYS_OF[land]:
			var directed := w.size() > 3 and bool(w[3])
			for i in (1 if directed else 2): if w[i] == l and not from.has(w[1 - i]):
				var btn: String = "Arc_" + STEP[land] + w[2] if directed else ("Arc_leg:" + w[2] + (":fwd" if i == 0 else ":rev") if w.size() > 2 else "Arc_" + STEP[land] + w[1 - i])
				if l == here and not _button(btn): continue
				from[w[1 - i]] = [l, btn]
				line.append(w[1 - i])
	if not from.has(to): return false
	while from[to][0] != here: to = from[to][0]
	var name_: String = from[to][1]
	if not _button(name_): return false
	return await _press(name_)

func fight(s: Dictionary) -> void:
	super(s)
	var now: Variant = s.campaign.regional_arcs.get("active_combat")
	if not now is Dictionary:
		p._fault("nothing says which fight of the region this is")
		return
	_seen.fighting = (now.encounter_id as String).trim_prefix("encounter.")
	_seen["fought " + _seen.fighting] = true
	_hurt = true
	_rested = 0

## A fight that went wrong is taken back with the save from before it, as a player would: since regional server fixes (9959369 / d756d6b), fallen heroes wake at 1 HP after victory too, while dead heroes (0 max HP or failed death saves) stay dead.
func defeat() -> void:
	await p.shot("defeat", .3)
	if loses:
		print("  every hero is down, the party concedes")
		if not _button("ConcedeConfirm") and not await p.press("Concede"): return
		await p.shot("defeat_sure", .1)
		p._expect("ConcedeConfirm")
		if not await p.press("ConcedeConfirm"): p._fault("the defeat cannot be accepted")
		return
	if _first("think again") and await p.press("Concede"):
		await p.shot("defeat_sure", .1)
		await p.press("ConcedeCancel")
		return
	print("  every hero is down")
	await _takes_back("Menu")

func _takes_back(way: String) -> void:
	lost += 1
	dead = _dead_before.duplicate()
	at = _at_before
	_hurt = false
	_seen.erase("fighting")
	if lost > 16:
		p._fault("lost too often")
		p._finish(2)
		return
	_loads = true
	if not await p.press(way): p._fault("no way to the menu")

func in_menu(m: Menus) -> bool:
	if not _loads: return await super(m)
	if m.screen == "menu":
		if not await p.press("Load"): p._fault("the menu loads nothing")
	elif m.screen == "load":
		print("  loads ", m.manual[0].name)
		await p.shot("menu_takes_back", .1)
		await p.press("Manual_" + m.manual[0].id)
	return true

static func fallen(c: Dictionary) -> Array: return c.party.filter(func(x: Dictionary) -> bool: return "unconscious" in x.unit.conditions).map(func(x: Dictionary) -> String: return x.record.name)

## Once out of a fight by the way the region offers, and once something from the supplies.
func turn(s: Dictionary, me: Dictionary, foes: Array) -> bool:
	if loses: return await p.press("EndTurn")
	if s.round_number >= 2 and not resumes and _first("withdraws"):
		await p.shot("withdraws", .1)
		p._expect("Withdraw")
		if await p.press("Withdraw"): return true
		p._fault("no way out of the fight")
	var may := func(id: String) -> bool: return s.combat_actions.any(func(a: Dictionary) -> bool: return a.id == id and a.enabled)
	var low: Array = s.units.filter(func(u: Dictionary) -> bool: return u.controller == "player" and not u.get("dead", false) and u.hp <= u.hp_max * .4)
	if s.get("armed_action_id") == "mass_healing_word":
		for u: Dictionary in low: if s.attackable_unit_ids.any(func(a: Dictionary) -> bool: return a.unit_id == u.id) and not u.id in Clicks.list(s, "selected_target_ids") and p._once("mass " + u.id): return await p.tile(int(u.position.x), int(u.position.y))
		return await p.press("Confirm") or await p.press("CancelAim")
	if s.get("armed_action_id") == null:
		if low and may.call("mass_healing_word") and p._once("arm mass"): if await p._use(s, "mass_healing_word"): return true
		var hydra: Array = foes.filter(func(f: Dictionary) -> bool: return f.kind == "hydra")
		if hydra:
			if may.call("alchemists_fire") and not "burning" in hydra[0].get("conditions", []) and p._once("arm af"): if await p._use(s, "alchemists_fire"): return true
			if may.call("fire_bolt") and me.action_available and p._once("arm fire_bolt"): if await p._use(s, "fire_bolt"): return true
		elif foes.any(func(f: Dictionary) -> bool: return f.kind in ["treant", "flesh_golem"]) and may.call("fire_bolt") and me.action_available and p._once("arm fire_bolt"): if await p._use(s, "fire_bolt"): return true
		elif foes.any(func(f: Dictionary) -> bool: return f.kind in ["water_elemental", "red_dragon", "fire_elemental", "salamander"]) and may.call("ray_of_frost") and me.action_available and p._once("arm frost"): if await p._use(s, "ray_of_frost"): return true
		elif may.call("sorcerous_burst") and me.action_available and p._once("arm burst"): if await p._use(s, "sorcerous_burst"): return true
	return await super(s, me, foes)

func _end(s: Dictionary) -> void:
	var r := Region.of(s.campaign)
	print("region: %s at %s, day %d, %s gp; %d choices, %d rests, %d fights begun, %d times lost, %d new levels" % [land, r.location_name, District._day(s.campaign.view), r.party_gp, choices, rests, fights, lost, levels])
	for x: Dictionary in s.campaign.party: print("   %s, level %d, %d XP, %d/%d HP%s" % [x.record.name, x.record.class_level, x.record.xp, x.unit.hp, x.unit.hp_max, ", dead" if x.unit.get("dead", false) else ""])
	for k: String in ["quests", "encounters", "site_status"]: if r.get(k) is Dictionary: print("   %s %s" % [k, r[k]])
	for e: String in FIGHTS.get(land + " " + route, FIGHTS[land]):
		print("   %s: %s" % [e, "won" if _seen.has("won " + e) else "fought" if _seen.has("fought " + e) else "never fought"])
		if not _seen.has("fought " + e) and route != "quick" and not until and not loses and (land_part == "" or not FIRST_PART.has(land) or land_part == ("1" if (FIRST_PART[land] as Array).any(func(f: String) -> bool: return e.begins_with(f)) else "2")): p._fault("%s was never fought" % e)
	await p.shot("ending", .8)
	p._ends.append("%s to the end" % land)
	p._finish(0)
