"""Emit engine-backend/adventure/fixtures/hollowbeck.yaml from fixture 002 Part 2."""

from __future__ import annotations

from pathlib import Path

import yaml

OUT = Path(__file__).resolve().parent / "hollowbeck.yaml"

DATA = {
    "adventure": {
        "id": "adv.hollowbeck",
        "title": "The Hollowbeck Digging",
        "tone": ["gritty", "low_fantasy", "mundane", "folk_horror"],
        "ruleset": "srd_5_2",
        "party_size": 4,
        "level_start": 1,
        "level_end": 3,
        "level_band": [1, 3],
        "entry_site": "site.village",
        "entry_location": "loc.tavern",
        "structure": "hub_and_spokes",
        "wandering_encounters": False,
    },
    "sites": [
        {
            "id": "site.village",
            "name": "Hollowbeck",
            "kind": "settlement",
            "is_hub": True,
            "revisitable": True,
            "locations": ["loc.tavern", "loc.chapel", "loc.smithy", "loc.street"],
            "services": ["svc.healing", "svc.smith", "svc.rest"],
            "map_scale": "settlement",
        },
        {
            "id": "site.cemetery",
            "name": "Hollowbeck Cemetery",
            "kind": "site",
            "revisitable": True,
            "locations": ["loc.grounds", "loc.desecrated_row", "loc.shed", "loc.crypt"],
            "map_scale": "site",
        },
        {
            "id": "site.mine",
            "name": "The Old Ridgewater Mine",
            "kind": "dungeon",
            "revisitable": True,
            "locked": True,
            "unlocked_by": "gate.mine_located",
            "locations": [
                "loc.m1",
                "loc.m2",
                "loc.m3",
                "loc.m4",
                "loc.m5",
                "loc.m6",
                "loc.m7",
            ],
            "map_scale": "interior",
        },
    ],
    "travel": {
        "map": "map.overland",
        "edges": [
            {
                "from": "site.village",
                "to": "site.cemetery",
                "cost_halfdays": 0,
                "description": "A quarter mile north on the rise.",
                "hazard": "none",
            },
            {
                "from": "site.village",
                "to": "site.mine",
                "cost_halfdays": 1,
                "description": "Two hours east on a spur track through birch scrub.",
                "hazard": "none",
                "requires_gate": "gate.mine_located",
            },
            {
                "from": "site.cemetery",
                "to": "site.mine",
                "cost_halfdays": 1,
                "requires_gate": "gate.mine_located",
            },
        ],
    },
    "clock": {
        "id": "clock.dig",
        "unit": "halfday",
        "total": 12,
        "starts_at": "quest_accepted",
        "thresholds": [
            {
                "at": 6,
                "day": 4,
                "effect": "set_flag: flag.prisoners_starving",
                "narrative": "The prisoners stop being fed.",
            },
            {
                "at": 12,
                "day": 6,
                "effect": "set_flag: flag.too_late",
                "terminal": True,
                "outcome": "outcome.failure",
            },
        ],
        "visible_to_player": "partial",
    },
    "quests": [
        {
            "id": "quest.missing",
            "title": "The missing",
            "hook": (
                "Eleven people have gone missing from Hollowbeck in five weeks. "
                "The village speaker is paying to find out where they went."
            ),
            "giver": "actor.bettan",
            "acquisition": "dialogue",
            "acquisition_node": "node.bettan_offer",
            "refusable": True,
            "objectives": [
                {
                    "id": "obj.investigate",
                    "summary": "Find out what happened to the missing",
                    "satisfied_by": ["gate.mine_located", "flag.mine_known"],
                    "satisfaction_mode": "any",
                },
                {
                    "id": "obj.rescue",
                    "summary": "Bring back whoever can be brought back",
                    "type": "rescue",
                    "tracked_entities": [
                        "actor.tam",
                        "actor.sela",
                        "actor.ned",
                        "actor.hessian",
                    ],
                    "satisfied_by": ["flag.prisoner_returned"],
                    "partial_credit": True,
                },
                {
                    "id": "obj.stop_dig",
                    "summary": "End the digging",
                    "satisfied_by": [
                        "flag.vale_dead",
                        "flag.vale_fled",
                        "flag.vale_bargain",
                    ],
                    "satisfaction_mode": "any",
                },
            ],
            "completion": {
                "all_of": ["obj.investigate", "obj.rescue", "obj.stop_dig"],
                "on_complete": [{"set_flag": "flag.quest_complete"}],
            },
            "failure": {"any_of": ["flag.too_late", "flag.party_wiped"]},
        }
    ],
    "clues": [
        {
            "id": "clue.tailings",
            "found_at": "loc.desecrated_row",
            "method": "examine_spoil",
            "text": "Grey crushed rock through the grave spoil — Ridgewater mine tailings.",
        },
        {
            "id": "clue.journal",
            "found_at": "loc.crypt",
            "method": "search_shelves",
            "text": (
                "Chapel journal naming a dismissed acolyte whose grandfather was shaft "
                "foreman at Ridgewater, and a shaft sealed rather than worked out."
            ),
        },
        {
            "id": "clue.name",
            "source": "actor.ilve",
            "method": "dialogue",
            "requires_any": ["clue.tailings", "clue.journal"],
            "text": "The acolyte's name — Corrin Vale.",
        },
        {
            "id": "clue.gorney_sighting",
            "source": "actor.wat",
            "method": "dialogue",
            "text": (
                "Diggers in the cemetery eleven nights ago, one of them Merle Fenn, "
                "buried in spring."
            ),
            "grants_item": "item.crypt_key",
        },
    ],
    "gates": [
        {
            "id": "gate.mine_located",
            "type": "clue_aggregation",
            "requires_any_n": 2,
            "from": ["clue.tailings", "clue.journal", "clue.name"],
            "on_satisfied": [
                {"reveal_site": "site.mine"},
                {"set_flag": "flag.mine_known"},
            ],
        }
    ],
    "actors": [
        {
            "id": "actor.bettan",
            "name": "Bettan Rus",
            "role": "quest_giver",
            "location": "loc.tavern",
            "disposition": "businesslike",
            "combatant": False,
            "dialogue": {
                "root": "node.bettan_offer",
                "nodes": [
                    {
                        "id": "node.bettan_offer",
                        "speaker": "Bettan Rus",
                        "intent": "offers_work",
                        "options": [
                            {
                                "id": "opt.accept",
                                "label": "Accept the work",
                                "leads_to": "node.bettan_terms",
                                "accepts_quest": "quest.missing",
                                "starts_clock": "clock.dig",
                                "sets_flag": "flag.quest_accepted",
                            },
                            {
                                "id": "opt.haggle",
                                "label": "Ask for more coin",
                                "leads_to": "node.bettan_refuses_more",
                            },
                            {
                                "id": "opt.press_on_details",
                                "label": "Press her on the missing",
                                "leads_to": "node.bettan_admits",
                            },
                            {
                                "id": "opt.decline",
                                "label": "Decline for now",
                                "leads_to": None,
                            },
                        ],
                    },
                    {
                        "id": "node.bettan_terms",
                        "speaker": "Bettan Rus",
                        "intent": "states_terms",
                        "options": [
                            {
                                "id": "opt.leave_terms",
                                "label": "Leave",
                                "leads_to": None,
                            }
                        ],
                    },
                    {
                        "id": "node.bettan_refuses_more",
                        "speaker": "Bettan Rus",
                        "intent": "refuses",
                        "options": [
                            {
                                "id": "opt.back_to_offer",
                                "label": "Hear the offer again",
                                "leads_to": "node.bettan_offer",
                            }
                        ],
                    },
                    {
                        "id": "node.bettan_admits",
                        "speaker": "Bettan Rus",
                        "intent": "reluctant_admission",
                        "grants_knowledge": ["know.two_searchers_lost"],
                        "options": [
                            {
                                "id": "opt.after_admit",
                                "label": "Continue",
                                "leads_to": "node.bettan_offer",
                            }
                        ],
                    },
                    {
                        "id": "node.bettan_settles_up",
                        "speaker": "Bettan Rus",
                        "intent": "pays_out",
                        "options": [
                            {
                                "id": "opt.done",
                                "label": "Take the purse",
                                "leads_to": None,
                            }
                        ],
                    },
                ],
            },
            "knowledge": [
                {
                    "id": "know.two_searchers_lost",
                    "text": "The village already sent two men. They did not come back. They are numbers ten and eleven.",
                }
            ],
        },
        {
            "id": "actor.kellow",
            "name": "Odd Kellow",
            "role": "rumour_source",
            "location": "loc.tavern",
            "combatant": False,
            "dialogue": {
                "root": "node.kellow",
                "nodes": [
                    {
                        "id": "node.kellow",
                        "speaker": "Odd Kellow",
                        "intent": "sells_gossip",
                        "options": [
                            {
                                "id": "opt.buy_drink",
                                "label": "Buy him a drink (1 gp)",
                                "leads_to": "node.kellow_talks",
                                "requires": "currency:1",
                            },
                            {"id": "opt.leave_kellow", "label": "Leave", "leads_to": None},
                        ],
                    },
                    {
                        "id": "node.kellow_talks",
                        "speaker": "Odd Kellow",
                        "intent": "shares_rumour",
                        "grants_knowledge": ["know.gorney_hiding"],
                        "options": [
                            {"id": "opt.leave_after", "label": "Leave", "leads_to": None}
                        ],
                    },
                ],
            },
            "knowledge": [
                {
                    "id": "know.gorney_hiding",
                    "text": "Wat Gorney has been sleeping in the tavern common room for a fortnight and will not say why.",
                }
            ],
        },
        {
            "id": "actor.ilve",
            "name": "Sister Ilve",
            "role": "rumour_source_and_service",
            "location": "loc.chapel",
            "combatant": False,
            "dialogue": {
                "root": "node.ilve",
                "nodes": [
                    {
                        "id": "node.ilve",
                        "speaker": "Sister Ilve",
                        "intent": "withholds_name",
                        "options": [
                            {
                                "id": "opt.ask_name",
                                "label": "Ask who was dismissed",
                                "leads_to": "node.ilve_name",
                                "requires": "clue_any:clue.tailings,clue.journal",
                            },
                            {
                                "id": "opt.ask_wounds",
                                "label": "Ask about the missing",
                                "leads_to": "node.ilve_nights",
                            },
                            {"id": "opt.leave_ilve", "label": "Leave", "leads_to": None},
                        ],
                    },
                    {
                        "id": "node.ilve_name",
                        "speaker": "Sister Ilve",
                        "intent": "gives_name",
                        "grants_knowledge": ["know.vale_name"],
                        "options": [
                            {"id": "opt.leave_named", "label": "Leave", "leads_to": None}
                        ],
                    },
                    {
                        "id": "node.ilve_nights",
                        "speaker": "Sister Ilve",
                        "intent": "night_takings",
                        "options": [
                            {"id": "opt.back_ilve", "label": "Back", "leads_to": "node.ilve"}
                        ],
                    },
                ],
            },
            "knowledge": [
                {
                    "id": "know.vale_name",
                    "text": "Eight years ago the chapel dismissed an acolyte named Corrin Vale.",
                    "grants_flag": "flag.clue_name",
                }
            ],
        },
        {
            "id": "actor.hallam",
            "name": "Hallam Vetch",
            "role": "service_and_interpreter",
            "location": "loc.smithy",
            "combatant": False,
            "yields": ["item.crowbar", "item.lantern"],
            "dialogue": {
                "root": "node.hallam",
                "nodes": [
                    {
                        "id": "node.hallam",
                        "speaker": "Hallam Vetch",
                        "intent": "asks_after_brother",
                        "options": [
                            {
                                "id": "opt.take_tools",
                                "label": "Take the crowbar and lantern",
                                "leads_to": "node.hallam_tools",
                            },
                            {
                                "id": "opt.show_tailings",
                                "label": "Show him the grey rock from the graves",
                                "leads_to": "node.hallam_reads",
                                "requires": "clue:clue.tailings",
                            },
                            {"id": "opt.leave_hallam", "label": "Leave", "leads_to": None},
                        ],
                    },
                    {
                        "id": "node.hallam_tools",
                        "speaker": "Hallam Vetch",
                        "intent": "gives_tools",
                        "options": [
                            {"id": "opt.back_hallam", "label": "Back", "leads_to": "node.hallam"}
                        ],
                    },
                    {
                        "id": "node.hallam_reads",
                        "speaker": "Hallam Vetch",
                        "intent": "interprets_tailings",
                        "options": [
                            {"id": "opt.leave_read", "label": "Leave", "leads_to": None}
                        ],
                    },
                ],
            },
        },
        {
            "id": "actor.wat",
            "name": "Wat Gorney",
            "role": "rumour_source",
            "location": "loc.tavern",
            "condition": ["drunk"],
            "combatant": False,
            "yields": ["item.crypt_key"],
            "dialogue": {
                "root": "node.wat",
                "nodes": [
                    {
                        "id": "node.wat",
                        "speaker": "Wat Gorney",
                        "intent": "will_not_return",
                        "grants_knowledge": ["know.gorney_sighting"],
                        "options": [
                            {
                                "id": "opt.take_key",
                                "label": "Take the crypt key",
                                "leads_to": None,
                            },
                            {
                                "id": "opt.show_wat_rock",
                                "label": "Ask about the grey rock",
                                "leads_to": "node.wat_rock",
                                "requires": "clue:clue.tailings",
                            },
                        ],
                    },
                    {
                        "id": "node.wat_rock",
                        "speaker": "Wat Gorney",
                        "intent": "interprets_tailings",
                        "options": [
                            {"id": "opt.leave_wat", "label": "Leave", "leads_to": None}
                        ],
                    },
                ],
            },
            "knowledge": [
                {
                    "id": "know.gorney_sighting",
                    "text": "He saw men digging in the cemetery eleven nights ago. One of them was Merle Fenn, whom he buried in the spring.",
                    "grants_flag": "flag.clue_gorney",
                }
            ],
        },
        {
            "id": "actor.tam",
            "name": "Tam Vetch",
            "role": "rescuable",
            "location": "loc.m5",
            "combatant": False,
            "escortable": True,
        },
        {
            "id": "actor.sela",
            "name": "Sela Corry",
            "role": "rescuable",
            "location": "loc.m5",
            "combatant": False,
            "escortable": True,
        },
        {
            "id": "actor.ned",
            "name": "Ned",
            "role": "rescuable",
            "location": "loc.m5",
            "combatant": False,
            "escortable": True,
        },
        {
            "id": "actor.hessian",
            "name": "The Hessian",
            "role": "rescuable",
            "location": "loc.m5",
            "combatant": False,
            "escortable": True,
        },
        {
            "id": "actor.vale",
            "name": "Corrin Vale",
            "role": "antagonist",
            "location": "loc.m7",
            "srd_ref": "Cultist Fanatic",
            "combatant": True,
            "negotiable": True,
            "dialogue": {
                "root": "node.vale_offer",
                "nodes": [
                    {
                        "id": "node.vale_offer",
                        "speaker": "Corrin Vale",
                        "intent": "offers_terms",
                        "options": [
                            {
                                "id": "opt.accept_terms",
                                "label": "Accept his terms",
                                "sets_flag": "flag.vale_bargain",
                                "ends_encounter": True,
                                "outcome": "outcome.bargain",
                                "leads_to": None,
                            },
                            {
                                "id": "opt.refuse",
                                "label": "Refuse",
                                "leads_to": "combat",
                            },
                            {
                                "id": "opt.ask_about_door",
                                "label": "Ask what is behind the door",
                                "leads_to": "node.vale_ignorant",
                            },
                            {
                                "id": "opt.name_the_dead",
                                "label": "Name Merle Fenn",
                                "requires_knowledge": "know.merle_fenn",
                                "leads_to": "node.vale_unmoved",
                            },
                        ],
                    },
                    {
                        "id": "node.vale_ignorant",
                        "speaker": "Corrin Vale",
                        "intent": "he_does_not_know",
                        "options": [
                            {
                                "id": "opt.back_vale",
                                "label": "Back",
                                "leads_to": "node.vale_offer",
                            }
                        ],
                    },
                    {
                        "id": "node.vale_unmoved",
                        "speaker": "Corrin Vale",
                        "intent": "he_is_unmoved",
                        "options": [
                            {
                                "id": "opt.back_unmoved",
                                "label": "Back",
                                "leads_to": "node.vale_offer",
                            }
                        ],
                    },
                ],
            },
        },
    ],
    "locations": [
        {
            "id": "loc.tavern",
            "site": "site.village",
            "name": "The Kettle and Crow",
            "description_seed": "Low room, peat smoke, six tables, one fire.",
            "contains": ["actor.bettan", "actor.kellow", "actor.wat"],
            "exits": [{"to": "loc.street"}],
            "is_quest_hub": True,
        },
        {
            "id": "loc.chapel",
            "site": "site.village",
            "name": "Chapel",
            "description_seed": "Slate roof, plain interior, whitewash over older paint.",
            "contains": ["actor.ilve"],
            "exits": [{"to": "loc.street"}],
        },
        {
            "id": "loc.smithy",
            "site": "site.village",
            "name": "Smithy",
            "description_seed": "Open forge shed, cold half the day, nobody buying.",
            "contains": ["actor.hallam"],
            "exits": [{"to": "loc.street"}],
        },
        {
            "id": "loc.street",
            "site": "site.village",
            "name": "Hollowbeck Street",
            "description_seed": "One muddy street, eleven doors, most of them shut.",
            "exits": [
                {"to": "loc.tavern"},
                {"to": "loc.chapel"},
                {"to": "loc.smithy"},
                {"to": "loc.grounds", "via": "travel"},
                {
                    "to": "loc.m1",
                    "via": "travel",
                    "blocked_by": "gate.mine_located",
                },
            ],
        },
        {
            "id": "loc.grounds",
            "site": "site.cemetery",
            "name": "Cemetery Grounds",
            "description_seed": "Fieldstone wall, two hundred years of graves, a rise.",
            "exits": [
                {"to": "loc.desecrated_row"},
                {"to": "loc.shed"},
                {"to": "loc.crypt", "blocked_by": "item.crypt_key"},
                {"to": "loc.street", "via": "travel"},
                {
                    "to": "loc.m1",
                    "via": "travel",
                    "blocked_by": "gate.mine_located",
                },
            ],
        },
        {
            "id": "loc.desecrated_row",
            "site": "site.cemetery",
            "name": "Desecrated Row",
            "description_seed": "Nine opened graves along the east wall, spoil heaped neatly beside each.",
            "contains": ["encounter.row_skeletons", "clue.tailings"],
            "arena_playable": True,
            "exits": [{"to": "loc.grounds"}],
        },
        {
            "id": "loc.shed",
            "site": "site.cemetery",
            "name": "Caretaker Shed",
            "description_seed": "Tools, a cot, a burial ledger.",
            "contains": ["item.burial_ledger"],
            "exits": [{"to": "loc.grounds"}],
        },
        {
            "id": "loc.crypt",
            "site": "site.cemetery",
            "name": "Crypt",
            "locked": True,
            "unlocked_by": "item.crypt_key",
            "optional": True,
            "description_seed": "One vaulted chamber, eleven stone shelves, eight of them empty.",
            "contains": ["encounter.ghoul", "clue.journal", "container.lead_box"],
            "arena_playable": True,
            "exits": [{"to": "loc.grounds"}],
        },
        {
            "id": "loc.m1",
            "site": "site.mine",
            "name": "The Adit",
            "description_seed": "Timber-framed tunnel mouth, pried boards stacked outside.",
            "contains": ["encounter.adit"],
            "arena_playable": True,
            "exits": [
                {"to": "loc.street", "via": "travel"},
                {"to": "loc.m2"},
            ],
        },
        {
            "id": "loc.m2",
            "site": "site.mine",
            "name": "The Sorting Floor",
            "description_seed": "Wide low gallery, rotten timbers, roof down at the west end.",
            "contains": ["obstacle.roof_gap"],
            "exits": [
                {"to": "loc.m1"},
                {"to": "loc.m3", "blocked_by": "obstacle.roof_gap"},
            ],
        },
        {
            "id": "loc.m3",
            "site": "site.mine",
            "name": "The Flooded Drift",
            "water_depth": "knee",
            "description_seed": "Standing water for forty feet, spoil heaps either side.",
            "contains": ["encounter.rats"],
            "arena_playable": True,
            "exits": [
                {"to": "loc.m2"},
                {"to": "loc.m4", "via": "ladder"},
                {"to": "loc.m5"},
            ],
        },
        {
            "id": "loc.m4",
            "site": "site.mine",
            "name": "The Winch Head",
            "description_seed": "Rotted winch platform over a vertical shaft; adit to daylight.",
            "contains": ["encounter.specter", "interactable.winch"],
            "arena_playable": True,
            "exits": [
                {"to": "loc.m3", "via": "ladder"},
                {"to": "loc.m7", "via": "shaft", "blocked_by": "encounter.specter"},
            ],
        },
        {
            "id": "loc.m5",
            "site": "site.mine",
            "name": "The Pen",
            "description_seed": "Old powder store, iron door, dry, four chained villagers.",
            "contains": [
                "encounter.pen_guard",
                "actor.tam",
                "actor.sela",
                "actor.ned",
                "actor.hessian",
            ],
            "arena_playable": True,
            "exits": [{"to": "loc.m3"}, {"to": "loc.m6"}],
        },
        {
            "id": "loc.m6",
            "site": "site.mine",
            "name": "The Dig Floor",
            "description_seed": "Cavern cut into the west wall, spoil heaps, plank ramp, hanging lanterns.",
            "contains": ["encounter.dig_floor"],
            "arena_playable": True,
            "exits": [{"to": "loc.m5"}, {"to": "loc.m7"}],
        },
        {
            "id": "loc.m7",
            "site": "site.mine",
            "name": "The Sealed Shaft",
            "description_seed": "Round dry chamber, cold, a stone door with a fist-sized socket in it.",
            "contains": ["encounter.vale", "interactable.stone_door"],
            "arena_playable": True,
            "exits": [
                {"to": "loc.m6"},
                {"to": "loc.m4", "via": "shaft", "blocked_by": "encounter.specter"},
            ],
        },
    ],
    "encounters": [
        {
            "id": "encounter.row_skeletons",
            "location": "loc.desecrated_row",
            "shape": "melee_ambush_static",
            "combatants": [
                {
                    "srd_ref": "Skeleton",
                    "count": 3,
                    "placement": ["grave_2", "grave_5", "grave_7"],
                }
            ],
            "terrain": {
                "surface": "open_ground",
                "hazards": ["open_graves_as_difficult_terrain"],
                "cover": ["headstones_half_cover"],
                "approx_grid": "12x12",
                "lighting": "daylight",
            },
            "xp_base": 150,
            "victory_condition": "all_hostiles_down",
            "on_victory": {"set_flag": "flag.row_cleared"},
        },
        {
            "id": "encounter.ghoul",
            "location": "loc.crypt",
            "optional": True,
            "shape": "solo_lurker",
            "combatants": [{"srd_ref": "Ghoul", "count": 1, "placement": ["rear_shelf"]}],
            "terrain": {
                "surface": "stone",
                "cover": ["stone_shelves_half_cover"],
                "approx_grid": "8x8",
                "lighting": "dark",
            },
            "xp_base": 200,
            "victory_condition": "all_hostiles_down",
        },
        {
            "id": "encounter.adit",
            "location": "loc.m1",
            "shape": "mixed_melee_plus_runner",
            "combatants": [
                {"srd_ref": "Zombie", "count": 2, "placement": ["tunnel_dark"]},
                {"srd_ref": "Cultist", "count": 1, "placement": ["crate"]},
            ],
            "terrain": {
                "surface": "gravel",
                "cover": ["crates_half_cover"],
                "approx_grid": "10x10",
                "lighting": "lantern_pool_in_darkness",
            },
            "xp_base": 125,
            "victory_condition": "all_hostiles_down",
        },
        {
            "id": "encounter.rats",
            "location": "loc.m3",
            "shape": "swarm_in_difficult_terrain",
            "combatants": [
                {
                    "srd_ref": "Swarm of Rats",
                    "count": 2,
                    "placement": ["spoil_north", "spoil_south"],
                }
            ],
            "terrain": {
                "water_depth": "knee",
                "difficult_terrain": ["water"],
                "cover": "none",
                "approx_grid": "10x14",
                "lighting": "dark",
            },
            "xp_base": 100,
            "victory_condition": "all_hostiles_down",
        },
        {
            "id": "encounter.specter",
            "location": "loc.m4",
            "optional": True,
            "shape": "incorporeal_vertical",
            "combatants": [
                {"srd_ref": "Specter", "count": 1, "placement": ["shaft_midair"]}
            ],
            "terrain": {
                "vertical": True,
                "elevation": ["platform", "shaft_void"],
                "cover": "none",
                "approx_grid": "8x8",
                "lighting": "dark",
            },
            "xp_base": 200,
            "victory_condition": "all_hostiles_down",
            "on_victory": {"set_flag": "flag.winch_flank"},
        },
        {
            "id": "encounter.pen_guard",
            "location": "loc.m5",
            "shape": "single_negotiable",
            "combatants": [
                {"srd_ref": "Cultist", "count": 1, "placement": ["door"]}
            ],
            "resolutions": [
                {
                    "id": "res.bribe",
                    "method": "dialogue",
                    "cost_currency": 30,
                    "sets_flag": "flag.guard_bought",
                },
                {"id": "res.kill", "method": "combat"},
            ],
            "terrain": {
                "surface": "stone",
                "cover": ["iron_door"],
                "bystanders": ["actor.tam", "actor.sela", "actor.ned", "actor.hessian"],
                "approx_grid": "8x8",
            },
            "xp_base": 25,
            "victory_condition": "all_hostiles_down",
        },
        {
            "id": "encounter.dig_floor",
            "location": "loc.m6",
            "shape": "melee_with_bystanders",
            "combatants": [
                {
                    "srd_ref": "Skeleton",
                    "count": 3,
                    "placement": ["spoil_a", "spoil_b", "ramp"],
                },
                {"srd_ref": "Cultist", "count": 1, "placement": ["ramp_top"]},
            ],
            "terrain": {
                "surface": "spoil_and_plank",
                "elevation": ["ramp", "spoil_heaps"],
                "cover": ["spoil_heaps_half_cover"],
                "lighting": "hanging_lanterns",
                "lighting_destructible": True,
                "approx_grid": "16x14",
                "bystanders": ["actor.tam", "actor.sela", "actor.ned", "actor.hessian"],
            },
            "xp_base": 175,
            "victory_condition": "all_hostiles_down",
            "on_victory": [
                {"set_flag": "flag.dig_floor_cleared"},
                {"grant_knowledge": "know.merle_fenn"},
            ],
        },
        {
            "id": "encounter.vale",
            "location": "loc.m7",
            "shape": "boss_with_screen",
            "combatants": [
                {
                    "ref": "actor.vale",
                    "srd_ref": "Cultist Fanatic",
                    "placement": ["at_the_door"],
                },
                {"srd_ref": "Zombie", "count": 2, "placement": ["forward"]},
                {"srd_ref": "Skeleton", "count": 2, "placement": ["flanks"]},
            ],
            "terrain": {
                "surface": "dry_stone",
                "cover": "none",
                "approx_grid": "12x12",
                "lighting": "none_but_carried",
            },
            "xp_base": 650,
            "resolutions": [
                {"id": "res.fight", "method": "combat", "sets_flag": "flag.vale_dead"},
                {
                    "id": "res.bargain",
                    "method": "dialogue",
                    "node": "node.vale_offer",
                    "sets_flag": "flag.vale_bargain",
                    "outcome": "outcome.bargain",
                },
            ],
            "loot": [
                "item.sphere",
                "item.wand",
                "item.potion_healing",
                "item.vale_purse",
            ],
            "victory_condition": "all_hostiles_down",
            "on_victory": {"set_flag": "flag.vale_dead"},
        },
    ],
    "obstacles": [
        {
            "id": "obstacle.roof_gap",
            "location": "loc.m2",
            "blocks_exit": "loc.m3",
            "solutions": [
                {
                    "id": "sol.shore",
                    "method": "labour",
                    "outcome": "open_permanently",
                    "cost": {"clock_halfdays": 1},
                },
                {
                    "id": "sol.crowbar",
                    "method": "item",
                    "requires_item": "item.crowbar",
                    "outcome": "open_permanently",
                },
            ],
        }
    ],
    "containers": [
        {
            "id": "container.lead_box",
            "location": "loc.crypt",
            "locked": False,
            "contents": [
                "item.grave_goods_40gp",
                "item.holy_symbol",
                "item.potion_healing",
            ],
            "solutions": [{"method": "open"}],
        }
    ],
    "items": [
        {"id": "item.crypt_key", "name": "Crypt Key", "type": "key"},
        {
            "id": "item.crowbar",
            "name": "Crowbar",
            "type": "tool",
            "used_by": ["obstacle.roof_gap"],
        },
        {"id": "item.lantern", "name": "Lantern", "type": "tool"},
        {"id": "item.burial_ledger", "name": "Burial Ledger", "type": "readable"},
        {"id": "item.pen_key", "name": "Pen Key", "type": "key"},
        {"id": "item.grave_goods_40gp", "type": "currency", "value_gp": 40},
        {"id": "item.holy_symbol", "name": "Silver Holy Symbol", "type": "treasure", "value_gp": 25},
        {"id": "item.potion_healing", "srd_ref": "Potion of Healing", "type": "consumable"},
        {"id": "item.wand", "srd_ref": "Wand of Magic Missiles", "type": "magic_item"},
        {"id": "item.vale_purse", "type": "currency", "value_gp": 35},
        {
            "id": "item.sphere",
            "name": "The Grey Sphere",
            "type": "plot_item",
            "mechanical_effect": None,
        },
    ],
    "interactables": [
        {
            "id": "interactable.winch",
            "location": "loc.m4",
            "on_use": [{"set_flag": "flag.winch_flank"}],
        },
        {
            "id": "interactable.stone_door",
            "location": "loc.m7",
            "socket_fits": "item.sphere",
            "on_use": "NOT_IMPLEMENTED",
            "note": "The door does not open in this adventure.",
        },
    ],
    "services": [
        {"id": "svc.healing", "provider": "actor.ilve", "cost": "free", "effect": "restore_hp"},
        {"id": "svc.smith", "provider": "actor.hallam", "cost": "standard", "effect": "buy_repair"},
        {
            "id": "svc.rest",
            "provider": "loc.tavern",
            "cost_gp": 1,
            "effect": "long_rest",
            "clock_cost_halfdays": 1,
        },
    ],
    "flags": [
        "flag.mine_known",
        "flag.row_cleared",
        "flag.alarm_raised",
        "flag.guard_bought",
        "flag.prisoners_starving",
        "flag.dig_floor_cleared",
        "flag.vale_dead",
        "flag.vale_fled",
        "flag.vale_bargain",
        "flag.tam_alive_freed",
        "flag.tam_dead",
        "flag.too_late",
        "flag.party_wiped",
        "flag.quest_complete",
        "flag.quest_accepted",
        "flag.clue_name",
        "flag.clue_gorney",
        "flag.clue_tailings",
        "flag.clue_journal",
        "flag.prisoner_returned",
        "flag.winch_flank",
        "flag.tools_taken",
        "flag.kellow_paid",
        "flag.quest_accepted",
        "flag.clue_tailings",
        "flag.clue_journal",
        "flag.tools_taken",
        "flag.prisoner_returned",
        "flag.sela_alive_freed",
        "flag.ned_alive_freed",
        "flag.hessian_alive_freed",
        "flag.villager_killed",
    ],
    "outcomes": [
        {"id": "outcome.full", "requires": ["flag.vale_dead"]},
        {"id": "outcome.bargain", "requires": ["flag.vale_bargain"]},
        {"id": "outcome.walkaway", "requires": ["flag.prisoner_returned"]},
        {"id": "outcome.failure", "requires": ["flag.too_late"], "terminal": True},
    ],
}

# Part 1 prose, not mill Wren lines. Structural ingest ignores `line`.
_SPOKEN = {
    "node.bettan_offer": (
        "Eleven people gone in five weeks. Find out where they went. "
        "Bring back whoever can be brought back."
    ),
    "node.bettan_terms": (
        "Fifty gold from the village chest now. Twenty-five more for each "
        "person you return alive. There is no more. I will not go above that."
    ),
    "node.bettan_refuses_more": "I cannot pay more. There is no more in the chest.",
    "node.bettan_admits": (
        "We already sent two men to look. They did not come back. "
        "They are numbers ten and eleven."
    ),
    "node.bettan_settles_up": "The village pays what it promised.",
    "node.kellow": "Buy a drink if you want talk.",
    "node.kellow_talks": (
        "Wat Gorney has been sleeping in the common room a fortnight. "
        "He will not say why."
    ),
    "node.ilve": (
        "I will treat wounds. I will not gossip about the chapel's old shame."
    ),
    "node.ilve_name": "The acolyte we dismissed was Corrin Vale.",
    "node.ilve_nights": "The missing were taken at night.",
    "node.hallam": "Tam is one of the missing. Have you seen him?",
    "node.hallam_tools": "Take the crowbar and the lantern. I am not a fighter.",
    "node.hallam_reads": (
        "That grey rock is mine tailings from Ridgewater. The old adit east of here."
    ),
    "node.wat": (
        "I saw them digging eleven nights ago. One of them was Merle Fenn, "
        "whom I buried in the spring. I will not go back. Take the crypt key."
    ),
    "node.wat_rock": "That's the spoil from Ridgewater. East, up the spur.",
    "node.vale_offer": (
        "Take the living and leave. I will finish the door. I have no interest "
        "in your village."
    ),
    "node.vale_ignorant": "I do not know what is behind it. It is mine by inheritance.",
    "node.vale_unmoved": "Naming the dead does not move him. The offer stands.",
}


def _inject_spoken(data: dict) -> None:
    for actor in data.get("actors", []):
        dialogue = actor.get("dialogue")
        if not dialogue:
            continue
        for node in dialogue.get("nodes", []):
            line = _SPOKEN.get(node.get("id", ""))
            if line:
                node["line"] = line


def main() -> None:
    from adventure.derive_assets import derive_manifest
    from adventure.ir import AdventureIR

    _inject_spoken(DATA)
    ir = AdventureIR.model_validate(DATA)
    DATA["asset_manifest"] = derive_manifest(ir)
    OUT.write_text(
        yaml.safe_dump(DATA, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    print("wrote", OUT)


if __name__ == "__main__":
    main()
