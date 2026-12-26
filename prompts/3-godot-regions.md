# 3. Godot version: the six regions that are still missing (step 7, parts C to H)

A starting prompt for a new thread. Written on 26 December 2026 by the thread that built steps 1 to 6 and
step 7, parts A and B. What stands here was checked against the code and a running server that day,
unless it says otherwise. If the code says something else now, the code is right.

## 1. The task

Continue the Godot version of the game in `C:\Users\big10\projects\tactical-engine-3d`. The Blackmarsh
campaign can be played in it with the districts (part A) and the region Borders (part B). Six regions are
missing. Build them one after the other, **stop after each one, report, and wait for my yes**:

| Part | Region | Levels (server) | Parts of the region |
|---|---|---|---|
| C | Legacy (Atacyl's Legacy) | 5–8 | one |
| D | Ostrobard | 5–10, part 2 from 7 | two |
| E | Raven | 6–8, then 8–10 | two |
| F | Vasan | 6–8, then 8–10 | two |
| G | Smoking Bay | 8–12, part 2 from 10; fights under water | two |
| H | Dragon Mountain | 10–12, part 2 from 11 | two |

The levels are only information. The server lets any party in, so do not lock anything yourself.

**A region is done when**
- all its parts can be played to the end with the mouse, and with the keyboard alone;
- every one of its fights can be fought, left by the way the region offers, and lost;
- the party can leave for the castle in the middle and come back to the region as it was;
- saving, closing the game and loading works in the middle of it, also during a fight;
- `game-godot/tests/same_campaign.mjs` finds no difference from the browser's own components;
- you have looked at pictures of it at 1920x1080 and 2560x1440, taken from a window;
- `game-godot/PROGRESS.md`, `game-godot/PARITY.md`, `PLAN.md` and `learnings/2026-12-26-godot-regions.md`
  are up to date.

Not part of this: visible equipment (step 8), other remaining gaps (step 9), the installer (step 10).

## 2. Before you start

**Work in the main folder, not in a worktree.** `workshop-3d/` and `game-godot/heroes`, `models`,
`sprites`, `art`, `pictures` are not in Git and exist only there. Parts A and B are commit `896d93b`.

**Others work in the same folder.** On 26 December two jobs ran: one builds 3D models (`workshop-3d/`,
`game-godot/models/`, `prompts/2-sprites-to-3d-models.md`), one works on the campaign's server and on parts
of the browser version. Anything changed in `engine-backend/`, `map-visualizer/`, `scripts/`,
`docs/adventures/blackmarsh/` and every file with "botanical" in its name is theirs. Never change, revert
or commit it. A third job lets older saves from a fight be loaded ("Load before this fight"). On 26 December it had
uncommitted changes in `game-godot/scripts/menus.gd`, `tests/menus.gd`, `tests/same_campaign.mjs`,
`tests/same_campaign.gd`, `tests/browser_campaign.mjs` and `tools/pack.py`; `game-godot/RIGHTS.md` was changed by
somebody else too. You need the two `same_campaign` files yourself: look with `git diff` whether that job is finished, ask
me if not, and never put its lines into your commit. Read `git log` before each region and tell me what is new for it.

**Read first**
- `AGENTS.md`, `prompts/1-game-to-godot.md` (the whole task), `game-godot/PROGRESS.md`, `game-godot/PARITY.md`
- `learnings/2026-12-26-godot-regions.md`, `learnings/2026-12-26-godot-campaign.md`
- `game-godot/scripts/region.gd`, `borders.gd`, `regionplay.gd`, and in `district.gd` everything with `region`
- `map-visualizer/components/regions/shared.tsx` and the `*ArcWorkspace.tsx` of the region
- `docs/adventures/blackmarsh/<region>/` (at least `PLAN.md` and `GRILL_DECISIONS.md`) and
  `docs/writing/blackmarsh-<region>.md`
- `.agents/rules/text-authoring.md` and `docs/writing/guide.md`, before you write a text for players

**Compare the browser version again first.** My comparison was made against the last commit. On 26 December
these were changed and not committed: `regions/shared.tsx` (new `showDetail`; in the compact travel group the
details stand only in the tooltip, smaller gaps), `regions/SmokingBayArcWorkspace.tsx` (compact rows),
`CampaignHUD.tsx` and `app/page.tsx` (spacing, floating controls). See `git diff -- map-visualizer`.
With these changes two of the Borders players of `same_campaign.mjs` still found no difference (`WAYS=6,8`); run all.

## 3. How a region works

**On the server.** `campaign.regional_arcs` holds `active_arc`, `available_arcs` (the list to enter from) and
one entry for each region. Everything the player does there is one intent through `/campaigns/{id}/intent`:

    {type: "regional_arc", arc, method, params}

`arc`, `method` and `params` stand ready in every action, exit and travel leg the server lists. Entering
(`enter_<region>`, with `{slice: "slice1"}`), going home (`return_to_castle`) and going on to part 2 use the arc
`hub`. A fight is described in `regional_arcs.active_combat` (`title`, `encounter_id`, `can_withdraw`,
`can_retreat_bluff`, `sunlight_active`, `coven_ward_active`). The code is in
`engine-backend/campaign_arcs.py`, `campaign_arcs_<region>.py`, `adventure/<region>_operations.py` and
`srd/creatures_<region>.py`.

**In Godot.** `region.gd` is the common frame (what `shared.tsx` is in the browser), `borders.gd` the pattern
for one region in 64 lines. `district.gd` shows place, choices and ledger, `camp.gd` (`Regions`) the list of
regions, `corner.gd` the status of a regional fight, `story.gd` the large map.

**Adding a region**
1. New file `game-godot/scripts/<region>.gd`, `class_name <Region> extends Region`, with
   `tags(r)` (over the picture), `groups(r)` (`[heading, choices]`), `tabs()`, `page(r, to)`, `chart()`
   (name of the large map) and, only where the browser has that button, `next_part(r)`.
   Ready pieces for the pages: `heading, card, pair, small, factions, knowledge, clocks, chips, map`.
2. In `region.gd`: its id in `READY` and a line in `make`. From then on the list of regions and the
   commissions in the castle that lead there open by themselves.
3. In `regionplay.gd`: `ROUTES`, `WAYS_OF`, `NIGHT`, `FIGHTS`.
4. In `tests/same_campaign.mjs`, function `regions()`: for each part one player with a plan and one by chance.
   `browser_campaign.mjs` mounts the whole `CampaignHUD` and needs nothing new.
5. Kinds of creatures without an entry: `tools/kinds.py`, then `python game-godot/tools/import_models.py <kind>`.
6. Bare codes the server answers with: a sentence in `CODES` in `scripts/link.gd`. The code of the six regions
   raises about 160 different ones; write sentences only for those a player can really get.

## 4. What the shared code assumes and only Borders has

This is the part that will cost you time if you do not know it. Generalize it in part C, once.

**Fields.** Each region has other ones:

| | slice | local_exits | travel_legs | quests | encounters | factions, knowledge, clocks | site_status | ending_text |
|---|---|---|---|---|---|---|---|---|
| Borders | yes | yes | yes | yes | yes | yes | – | – |
| Legacy | **–** | yes | **–** | yes | yes | **–** | – | – |
| Ostrobard | yes | – | yes | **–** | **–** | yes | yes | yes |
| Raven | yes | – | yes | yes | yes | yes | – | – |
| Vasan | yes | – | yes | yes | **–** | yes | – | yes |
| Smoking Bay | yes | – | yes | **–** | **–** | yes | yes | – |
| Dragon Mountain | yes | – | yes | **–** | **–** | yes | yes | yes |

(`node ask.mjs …` from the appendix prints the fields of a region.)

Places that read them without asking:
- `region.gd`, `quests(r)` reads `r.quests`; `district.gd` calls it for every region.
- `regionplay.gd`, `_stays` reads `slice`, `quests`, `encounters`, `factions`; `_end` prints `quests` and
  `encounters`. For regions with `site_status`, compare that when the party comes back.
- `tests/same_campaign.mjs`: `[...far.actions, ...far.local_exits, ...far.travel_legs]` throws where one is missing.
- `tests/same_campaign.gd`, `_left_out` reads `r.clocks` and `r.knowledge`.

**Part 2.** `Region.ends_part` and the question `ONWARD` ("Go on to part 2? The party cannot return to part 1 of
this region.") were written for Borders, where the server really cuts part 1 off. Elsewhere that sentence would be
**wrong**: in Ostrobard, Raven, Smoking Bay and Dragon Mountain the places of part 1 stay open in part 2. As it
stands, `ends_part` would ask in all of them. Let the region say whether it is a one-way step.
How part 2 is reached:
- Raven: button above the choices like Borders (`advance_raven_slice2`, when `can_advance_slice2`), and also an action
  `rv:enter_s2`. The list in the castle lets a party into part 2 at any time and still lists both parts afterwards.
- Vasan: only an action `vs:enter_s2`. The list in the castle offers part 2 as well, but once part 1 has begun the
  server refuses with `vasan_slice1_coastal_raiders_unresolved` until its main quest is settled. That needs a
  sentence in `CODES`. A new party can start with part 2 directly (tried). The data of part 2 know only its own four
  places (`adventure/fixtures/development/blackmarsh_vasan_slice2.yaml`), so this probably is a one-way step like
  Borders: try it, then decide about the question.
- Ostrobard, Smoking Bay, Dragon Mountain: an action `…:unlock_slice2`. `can_advance_slice2` is there in Ostrobard and
  Dragon Mountain too, but the browser shows no button for it. Once part 2 is open the list has only part 2.
- Legacy has one part and enters with empty `params`. In `same_campaign.mjs` the check
  `i.params?.slice === part` compares with `null` and would never let it in.

**The scripted player.**
- `_goes` knows only the buttons `Arc_leg:<leg>:fwd|rev` and `Arc_local:<place>`. Elsewhere they are called
  `leg_travel:<place>` (Legacy, in `local_exits`), `rv_travel:<place>`, `bmo:travel:<place>`, `sb:travel:<place>`,
  `bmdm:travel:<place>`, and `vs_travel:<leg>` in Vasan.
- `_end` decides by the beginning `bmb1` whether a fight belongs to part 1.
- `is_fight` looks for `combat_` in the id. Ostrobard has `bmo:1103:combat` and `bmo:1706:fight_…`, Smoking Bay
  `sb:1112:fight`, Vasan `vs:combat:<encounter>` and `vs:holmgang:<encounter>`, Legacy `l1:combat:<encounter>`.
- What became of a fight is read from "Victory", "Withdrew", "Conceded" or "Defeated" in the messages. All six
  regions use these words, except Legacy after a retreat: its sentence comes from the text catalog.
- `MEND` presses actions with `mend` in the id. That was for damaged weapons and armor in Borders.
- `ledger` and `ExpandMap`: the script opens the large map on the last page of the ledger. Keep the map there.

**One kind, several sizes.** `tools/kinds.py` has one height and one footprint for each kind, and `figure.gd` changes the
size only for enlarged and reduced figures. In Dragon Mountain the young dragon (2x2), Dakack (3x3) and Scytheback (4x4)
are all `red_dragon`, so they would look equally big. Find out how the browser does it (`SpriteBillboard.tsx`) and let
the footprint the server sends decide. Check the other regions' borrowed kinds for the same.

**The comparison.** `Borders.SIGRUN` is named in `_left_out`. Vasan has a force of its own in `large_forces` (Egil's).

## 5. The regions one by one

`hub:<region>:…` are commissions in the castle. Ids in braces are filled in by the server. "Ledger" names the pages
of the browser's dossier; leave the planning words "K1" and "K3" out of our own headings, as in Borders.

### C. Legacy (`LegacyArcWorkspace.tsx`, 259 lines)
- Entry `blackmarsh_legacy_slice1`, method `enter_legacy`. **It begins in the castle**, at `loc.bm.temple`, and has the
  castle's `loc.bmu.gate` and `loc.bm.inn` as places too: the same ids as in the districts. Check that place, picture
  and exits are those of the region while it is active.
- Places of its own: `loc.bml.bluff_overlook, gatehouse, scriptorium, barracks, sanctum` (hex 0918),
  `coven_landing, coven_shrine` (hex 1214).
- Fights: `encounter.bml.gatehouse, scriptorium, barracks, darkheart, coven_shrine`. All creatures have a drawing.
- Ledger: Sun-Shutters & Ward · Temple Scrolls · Conclave Map (with the list of encounters).
- Special: skylight shutters that a hero opens (`l1:shutter:{shutter}:{hero}`, with a cooldown per hero) and that bring
  sunlight into a fight; the coven's ward for one fight (`l1:ward:{encounter}`); a shop for spell scrolls with the
  heroes who can cast them (`l1:scroll:{spell}`); healing at the temple and the coven
  (`l1:temple_restore:…`, `l1:coven_restore:…`); quick ways out of fights (`l1:quick:{encounter}`, `l1:combat_coven` or
  `l1:parley`). A fight at 0918 can be left with "Retreat to Sunlit Bluff Overlook" (`can_retreat_bluff`). `corner.gd`
  has that button and the lines "Sun-Shutter Sunlight" and "Coven Marsh-Ward", but nobody has seen them in a real fight.
- Categories of actions: `action, scroll_shop, shutter, ward, restoration, retreat, rest, combat`.
- Rest: `l1:inn_long_rest`, `l1:bluff_short_rest`.
- The browser's text on rumor 13 gives the answer away and speaks of "SRD/Blackmarsh canon". Leave the planning words
  out and tell me what you did.
- The commissions `hub:legacy:offer, accept, open, gate_enter, ilvaren, restore:{hero}` in the castle are locked today.

### D. Ostrobard (`OstrobardArcWorkspace.tsx`, 255 lines)
- Entries `blackmarsh_ostrobard_slice1` and `_slice2`, begins at `loc.bmo.muncaester_1305`.
- Part 1: `muncaester_1305, wedmor_1002, centaur_range_1103, egberts_farm_1503`. Part 2 adds
  `camden_1302, ethanfeld_1506, roc_kill_1706`.
- Fights: `encounter.bmo.1103_centaurs, 1503_hippogriffs, 1302_camden_mines, 1706_roc_isolated, 1706_roc_unprepared`.
  The last two are two ways to the same rocs, so one party can probably fight only one of them.
- Without drawing in Godot: `centaur_trooper, griffon, hippogriff` (2x2 tiles) and `roc` (4x4). All four have
  sprites in `assets/sprites/enemies/`.
- Ledger: Sites & Gear (`site_status`, `supply_stock`, Dragonbane volley, cold iron) · Factions & Lore · Clocks & Map.
- Groups of choices: `prep` (salve and charm), actions, `supply`, routes, `rest`. Over the picture also hex, rations.
  At the end `ending_text`.
- Rest: `bmo:rest:long`, `bmo:rest:short`. The code names four fortified places for it (`FORTIFIED_REST_LOCATIONS`).

### E. Raven (`RavenArcWorkspace.tsx`, 321 lines)
- Entries `blackmarsh_raven_slice1` and `_slice2`, begins at `loc.bmr.wessex_keep`.
- Part 1: `wessex_keep, rinisar_ridge, rinisar_camp, hydra_approach, hydra_cave` and `loc.bm.harbor`. Part 2 adds
  `bateater_hollow, tribute_gate, tribute_hall, bloodcrusher_ledge, taldane_ridge, raven_ravines, raven_stockade,
  elana_sanctum`. Most ways are locked until the commission is accepted (`rv:s1_offer`, `rv:s1_accept`; `rv:s2_…`).
- Fights: `encounter.bmr.rinisar_camp` (`rv:combat_1905`), `hydra_cave` (`rv:combat_hydra`, own way out
  `rv:retreat_hydra`), `bateaters` (`rv:combat_1911`), `tribute_place` (`rv:combat_2109`), `bloodcrushers`
  (`rv:combat_2207`), `elana_sanctum` (`rv:combat_1807`). All creatures have a drawing; the hydra is 3x3.
- Ledger: Fire Stores & Ops (shared supplies; in part 2 the levers of the headquarters; the hydra drive with its time;
  collected evidence) · Factions & Lore · Clocks & Map (with encounters).
- The time of the hydra drive runs while the party travels and rests. Go to the fights before you rest often.
- The browser shows documents and evidence by id. Show names, as in Borders.
- Rest: `rv:long_rest`, `rv:short_rest`. Shop: `rv:shop:{item}`. Raven has fire for sale (alchemist's fire, oil), which
  matters against the hydra and trolls.

### F. Vasan (`VasanArcWorkspace.tsx`, 226 lines)
- Entries `blackmarsh_vasan_slice1` and `_slice2`. Part 1 begins at `loc.bmv.ysby_harbor` and the way there already
  costs a boat trip (12 hr, 15 gp).
- Places: `ysby_harbor, tavis_shrine, kostbera_hut, crab_shoals, supply_cove, egil_anchorage`; part 2, which begins at
  `taldane_hall`: `taldane_hall, daretop_hall, gamla_thingstead, thingstead_council`; and `loc.bm.harbor`.
- Fights: `encounter.bmv.crab_shoals, supply_guards, egil_vanguard, egil_command`; part 2 `daretop_hamdir, gamla_yngvar,
  taldane_ragnar`. Some can be fought in two ways, by force (`vs:combat:…`) or as a duel (`vs:holmgang:…`); play both. All creatures have a drawing. The crabs are 2x2.
- Ledger: Succession & Fleet (`VasanSuccessionCard`, Egil's fleet in three stages out of `large_forces`, omens) ·
  Factions & Lore · Clocks & Chart. `ending_text` at the end, if it differs from the description.
- Groups: actions, coastal charters, rest and provisions (`rest` and `shop`).
- Commissions in the castle: `hub:vasan:signet_inquire, signet_haggle, signet_redeem`.
- Rest: `vs:long_rest`, `vs:short_rest`.

### G. Smoking Bay (`SmokingBayArcWorkspace.tsx`, 240 lines, changed on 26 December)
- Entries `blackmarsh_smoking_bay_slice1` and `_slice2`. Begins at `loc.bmsb.harbor_viz_club`; a new party that starts
  with part 2 begins at `mermaid_isle_2114`. No quests; `site_status` for ten hexes.
- Part 1: `harbor_viz_club, neptar_grotto, imperial_fleet_1112, maelstrom_0909, ochre_lagoon_1816, ochre_ship_2618`.
  Part 2 adds `mermaid_isle_2114, viz_pillars_2410, azure_grottos_2416, crystalline_2714, dragon_turtle_1914`.
- Fights: `encounter.bmsb.0909_maelstrom` (50 ft deep, rough water), `1112_wreck` (60), `1816_lagoon` (40),
  `2618_ochre_ship` (on deck, the only dry one), `2416_azure_trial` (80), `2714_skeleton` (100, or `_partial` or
  `_colossus`, depending on how far it has rebuilt itself), `1914_dragon_turtle` (30, rough water; challenge rating 17).
  All creatures have a drawing. The dragon turtle and the sea serpent are large.
- **Fights under water:** `s.underwater` and `s.underwater_depth_feet` stand in the state of the fight. `land.gd` has a
  ground "sea", `corner.gd` a line about it. Nobody has looked at such a fight of the campaign in Godot yet. Look at
  figures, heights, light, spells with fire and the hit chances with their reasons. Depth has to be shown in metres.
- Before a dive: `sb:prep:wb_potion, wb_ritual, wb_viz` (breathing water). The server lists `dive_warnings`.
- Ledger: Viz, Lunar & Sites · Factions & Lore · Clocks & Chart. Over the picture also the moon, the day, depth, breathing.
- The moon matters: `sb:2114:wait_moon` waits for the full moon.
- Rest: `sb:rest:long`, `sb:rest:short`.

### H. Dragon Mountain (`DragonMountainArcWorkspace.tsx`, 302 lines)
- Entries `blackmarsh_dragon_mountain_slice1` and `_slice2`, begins at `loc.bmdm.ethanfeld_1506`.
- Part 1: `ethanfeld_1506, ruined_settlement_1902, scytheback_caverns_2105`. Part 2 adds
  `naomis_island_1307, mountain_slopes_1309, wizards_isle_1309`.
- Fights: `encounter.bmdm.1902_silver_mines, 2105_young_red_dragon, 2105_scytheback_lethal, 2105_dakack_lethal,
  1307_naomi_glade, 1309_slopes_flyers, 1309_wizard_defiance_lethal`. "Lethal" is meant so: the script will hardly win
  those. For "can be fought" it is enough that they begin, are played for some rounds, and can be left or lost.
- Without drawing in Godot: `cee_three, chimera, dryad, gargoyle, manticore, naomi, red_dragon, wizard_of_the_isle,
  wyvern`, and `hippogriff` from part D. In the browser chimera and manticore borrow the drawing of the griffon, wyvern
  that of `draconic_spirit`, naomi that of `sapphire_enchantress`, dryad that of `woodland_druid`. `import_models.py` takes the
  drawings from the same list (`assets_index.json`), so an entry in `kinds.py` should be enough. Say in PARITY.md which are
  borrowed. For the sizes see "One kind, several sizes" in section 4.
- Ledger: Sites & Gear (`site_status` with the browser's own words in `SITE_LEDGER_LABELS` and `SITE_STATUS_LABELS`,
  `supply_stock`, knowledge from other regions) · Factions & Lore · Clocks & Map. At the end `ending_text`.
- Flying enemies, cliffs and heights: look at them on the map.
- Rest: `bmdm:rest:short` everywhere; `bmdm:rest:long` only in Ethanfeld and, once it is peaceful, on Naomi's island.
  The script has to go back there or to the castle.

## 6. Decisions that hold

From me:
- Players read metric with American spelling. `scripts/metric.gd` converts when a text is shown. Rules, server, saves
  and the browser version stay in feet and pounds.
- Places are painted pictures with text and choices. Only the room map and the fights are 3D.
- The look follows the browser version. Tidy up where Godot makes it easy, do not design it anew.

Made in part B and shown to me; keep them for all regions:
- The ledger is a row of pages and takes the height that the choices leave free (`District._fit`).
- "Part 2", not "Slice 2". No "K1", "K3" in our own headings. Names instead of ids. Labels of buttons are the server's
  and stay as they are, also with "(Live 3D Battle)" and hex numbers.
- What belongs to other regions is left out (their forces, their unnamed sleeping clocks).
- A message that only repeats the description is not shown twice. The map of the region can be opened large.
- One question before a step that cannot be taken back, and only there.
- A region that Godot cannot play yet is listed, says so, and stays locked, with its commissions.

Open and mine to decide. Do not settle these, and ask only if you cannot go on: export templates and a packing tool; what
of `workshop-3d/` goes into Git; commit `19d20985`; `game-godot/RIGHTS.md`; saves after an update; the game's name.

## 7. Testing

**Never use port 8000 or `engine-backend/data`.** Every test gets a server and a folder of its own. Take the server from
a **clean copy** of the last commit: a save made in a fight only loads if every Python file of the server is unchanged, and
somebody else is changing them. The scripts in the appendix do this; I tried them on 26 December.

| What | How | Good when |
|---|---|---|
| Compiles | `bash check.sh` | only `checked` (a line about leaked fonts at the end is harmless) |
| What a region offers | `. ./env.sh; node ask.mjs <server> <region> slice1 <action> …` | – |
| Same as the browser | `BACKEND=$S/clean/engine-backend node game-godot/tests/same_campaign.mjs "$GODOT" 45` | "all the same" |
| Only some of its players | the same with `WAYS=6,7` in front | |
| Stories, still the same | `BACKEND=… node game-godot/tests/same_story.mjs "$GODOT" 45` | "all the same" |
| Demonstrations | `"$GODOT" --headless --path game-godot --script res://tests/demos.gd` | all open (77 on 26 Dec) |
| A region played | `bash party.sh <region> <level> <name> 2400 --part 1 [--keys]`, then `bash st.sh <name>` | no `FAULT`, `exit 0` |
| Whole project | `uv run --project engine-backend --locked python scripts/verify.py` in the clean copy | see below |

- `same_campaign.mjs` also takes recorded games as third argument (files with commas between them, made with
  `--record <file>`), and a file for all states as fourth. Record a whole game of each part and compare it: that finds
  more than the players by chance.
- `game-godot/tests/places.tscn` makes pictures out of such a file of states:
  `"$GODOT" --path game-godot res://tests/places.tscn -- <states> <folder> 1920x1080 5`.
- `verify.py` takes 12 to 20 minutes. Start it early and in the background. While working, `--without-backend` is enough.
  Known failures that are not yours: two tests in `test_campaign_arc_migration.py` (commit `19d20985` is missing here)
  and, depending on chance, `test_vasan_operations.py::test_schema13_roundtrip_and_slice1_to_slice2_handoff`
  (always fails with `PYTHONHASHSEED=15`, passes with `14`). `same_body.mjs` reports one difference in clothes since 26 Dec.

**Playing with the script** (`regionplay.gd`). One part took up to 40 minutes, so give 2400 seconds and run it in the
background. Let mouse and keyboard, part 1 and part 2 play at the same time, each with its own party and server. Six to
eight windows at once were fine on this computer. Useful options: `--goal <id>` (begins there), `--stop-at <n>` (saves
after n choices and closes; the next run with `--resume first` compares and plays on), `--route quick` (settles fights
without fighting), `--shots <folder>`, `--record <file>`, `RES=2560x1440` in front of `go.sh`.

**What I learned while playing**
- If every hero only ends the turn, look at the conditions of the units first. Mine had been unconscious for six fights,
  and I was looking for the fault in the script.
- Order matters. In Jorvik one fight is only offered while a quest is open. Read in the server's code when a fight is
  offered, and put it before anything that settles the matter.
- A party without fire cannot beat trolls, and probably not the hydra. Give it alchemist's fire, or accept "fought and lost".
- The script saves before every fight and loads that save when somebody stays unconscious (see faults, below).
- Test windows must not be minimized: Godot does not draw then. `--headless` draws nothing at all.
- Open every picture yourself. `sheet.py` puts many on one sheet; look at the doubtful ones in full size.
- The first start of a server can take more than half a minute when others are using the computer.
- `find` over the whole project takes minutes (`workshop-3d`, `node_modules`). Search in single folders.

**Package.** Before packing, record `tools/server_files.json` again if the server opens new files: run
`uv run --project engine-backend --locked python game-godot/tools/record_files.py` in the clean copy (as long as
`verify.py`) and copy the result back. Then
`BACKEND=$S/clean/engine-backend python game-godot/tools/pack.py <new folder outside the project> --godot "$GODOT"`.
It was 1870 MB after part B (1868 after part A, 1672 after step 6). Tell me the new size at every stop.

## 8. Faults of the server that are known

Report faults of the server, do not repair them. If Godot cannot go on without a change there, tell me first.
- **A hero who falls in a regional fight stays unconscious** after conceding, withdrawing, or a won fight. A long rest
  gives back hit points, not consciousness. If all are unconscious, the expedition is stuck. All seven regions use this
  code (`_apply_resource_delta` in `campaign_arcs.py`). A proposal to repair it exists; ask me whether it was done.
- Inside a region the server lists supplies, light, healing, rest and changes of equipment as possible and refuses all of
  them. New levels and choosing spells work.
- Rarely a fight cannot be finished (`native_elapsed_actual_same_interval_combat_replay_required`). Godot then opens the
  menu after six refusals, and "Restore precombat checkpoint" helps. The browser version hangs.
- Choices that are offered and refused, ids in labels, words of the planning. Write down what you find for each region.

## 9. Rules

- Do not change the browser version. Do not change the server without asking me.
- Godot works out no rule. It shows what the server lists and sends the player's choice.
- `assets/` is only read. Rules come only from `rules/SRD_CC_v5.2.pdf`. Keep to the section "No trademarks" in `AGENTS.md`.
- New texts for players follow `docs/writing/guide.md`. List them in PROGRESS.md.
- Ask before any download.
- Commit and push only when I say so, only your own files, each named. "No ci" means `[skip ci]` in the message.
- Stop only servers and games you started, by their process id.
- Clean up test folders at the end. In the clean copy remove the link `map-visualizer/node_modules` first, by itself
  (`cmd /c rmdir <link>`), so that nothing deletes the real folder behind it.

## 10. At every stop

Tell me in plain words: what works, what does not yet, which fights were won, lost or only begun (mouse and keyboard),
what you decided without me, which faults of the server you found, what others changed meanwhile, and the package size.
Then wait for my yes.

## Appendix: helper scripts

Put them into one folder outside the project and set `S` in `env.sh` to it. Paths inside scripts need the form
`C:/…`, not `/c/…`. They run in Git Bash.

First `bash copy.sh` (about a minute). Then for example:

    bash party.sh legacy 7 c1 2400 &            # mouse
    bash party.sh legacy 7 c2 2400 --keys &     # keyboard alone
    bash st.sh c1 c2

For `ask.mjs` a server has to run: make a party with
`"$PY" $P/game-godot/tests/campaign_party.py $S/data_q 8 sorcerer $S/clean/engine-backend`, start `bash serve.sh q` in the
background, wait until `q.json` is there, and end it with the process id in that file. The party of `party.sh` goes on where it is with
`bash serve.sh <name>` and `bash go.sh <name> <new run> <seconds> --region <region> --resume first`.
After changes in `game-godot/`, `sync.sh` lays them over the clean copy; after new commits make a new copy.

`env.sh`

```bash
export P=C:/Users/big10/projects/tactical-engine-3d
export S=C:/path/to/your/test/folder      # change this
export GODOT="C:/Users/big10/AppData/Local/Microsoft/WinGet/Packages/GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe/Godot_v4.7.2-stable_win64_console.exe"
export PY=$P/engine-backend/.venv/Scripts/python.exe
port() { python -c "import json,sys;print(json.load(open(sys.argv[1]))[sys.argv[2]])" "$S/$1.json" "$2"; }
```

`copy.sh`

```bash
#!/bin/bash
# copy.sh: a clean copy of the last commit in $S/clean, for the server of the tests
. "$(dirname "$0")/env.sh"; [ -e $S/clean ] && { echo "$S/clean exists already"; exit 3; }
git clone --shared -q $P $S/clean && git -C $S/clean log --oneline -1
powershell -NoProfile -Command "New-Item -ItemType Junction -Path '$S/clean/map-visualizer/node_modules' -Target '$P/map-visualizer/node_modules' | Out-Null"
bash "$(dirname "$0")/sync.sh"
```

`sync.sh`

```bash
#!/bin/bash
# sync.sh: lays the changed files of the Godot version over the clean copy; its server stays as committed
. "$(dirname "$0")/env.sh"; cd $P
git status --short -uall -- game-godot PLAN.md learnings | cut -c4- | grep -v botanical | while read -r f; do [ -f "$f" ] && mkdir -p "$S/clean/$(dirname "$f")" && cp "$f" "$S/clean/$f"; done
```

`serve.sh`

```bash
#!/bin/bash
# serve.sh <name>: a server of the clean copy with the saves in $S/data_<name>; its port and process id are written to $S/<name>.json
. "$(dirname "$0")/env.sh"; rm -f $S/$1.json
"$PY" $P/game-godot/server/serve.py --backend $S/clean/engine-backend --data $S/data_$1 --tell $S/$1.json --log $S/$1.log
```

`go.sh`

```bash
#!/bin/bash
# go.sh <server> <run> <seconds> <options>: the scripted player in a window; log in $S/play/<run>.log
. "$(dirname "$0")/env.sh"; srv=$1; run=$2; t=$3; shift 3; mkdir -p $S/play/$run; cd $P
timeout $((t+30)) "$GODOT" --path game-godot --resolution ${RES:-1920x1080} -- --server http://127.0.0.1:$(port $srv port) --data $S/play/$run --play --menus --adventure blackmarsh_opening --heroes 4 --pace 6 --limit $t "$@" > $S/play/$run.log 2>&1
echo "exit $?" >> $S/play/$run.log
```

`party.sh`

```bash
#!/bin/bash
# party.sh <region> <level> <run> <seconds> <options>: a new party with a server of its own plays a region; the server ends with it
. "$(dirname "$0")/env.sh"; H=$(cd "$(dirname "$0")" && pwd); land=$1; level=$2; run=$3; t=$4; shift 4
[ -e $S/data_$run ] && { echo "data_$run exists already"; exit 3; }
"$PY" $P/game-godot/tests/campaign_party.py $S/data_$run $level sorcerer $S/clean/engine-backend || exit 4
bash $H/serve.sh $run & for i in $(seq 1 90); do [ -s $S/$run.json ] && break; sleep 1; done; sleep 1
bash $H/go.sh $run $run $t --region $land --resume first "$@"
powershell -NoProfile -Command "Stop-Process -Id $(port $run pid) -Force"
```

`st.sh`

```bash
#!/bin/bash
# st.sh <run> ...: what matters in the logs
. "$(dirname "$0")/env.sh"; date +%T
for n in "$@"; do [ -f $S/play/$n.log ] || continue; echo "--- $n"; grep "FAULT\|SCRIPT\|  fight \|region:\|loaded\|unconscious\|goes to the\|exit\|never fought" $S/play/$n.log | cut -c1-190 | tail -n ${K:-8}; grep "==" $S/play/$n.log | tail -n 1; done
```

`check.sh`

```bash
#!/bin/bash
# check.sh: compiles every script of the game and says only what is wrong
. "$(dirname "$0")/env.sh"; cd $P
for o in "--import" "--quit-after 3"; do timeout 60 "$GODOT" --headless --path game-godot $o 2>&1 | grep -i error | grep -v "still in use" | head -20; done; echo checked
```

`ask.mjs`

```js
// ask.mjs <server> <region> <slice1|slice2|-> [action ids ...]: goes into a region without the game, takes these choices and prints what is offered then
import { randomUUID } from "node:crypto"; import { readFileSync } from "node:fs";
const [name, land, slice, ...todo] = process.argv.slice(2), base = `http://127.0.0.1:${JSON.parse(readFileSync(`${process.env.S}/${name}.json`, "utf8")).port}`, session = randomUUID();
let inc = "", rev = "0", view = null, error = "";
const ask = async (path, body) => {
  const r = await fetch(base + path, { method: body ? "POST" : "GET", headers: { "X-Game-Session": session, "Content-Type": "application/json", "X-Request-Id": randomUUID(), ...(body && { "X-Game-Incarnation": inc, "If-Match": rev }) }, body: body && JSON.stringify(body) });
  const j = await r.json(); inc = r.headers.get("X-Game-Incarnation") ?? inc; rev = r.headers.get("X-State-Revision") ?? rev;
  if (!r.ok) { error = JSON.stringify(j.detail); return null; }
  if (j.view && j.maps) view = j; return j;
};
const arc = (a) => ask(`/campaigns/${view.id}/intent`, { revision: view.revision, intent: { type: "regional_arc", arc: a.arc, method: a.method, params: a.params ?? {} } });
const all = (r) => [...r.actions ?? [], ...r.local_exits ?? [], ...r.travel_legs ?? []];
await ask("/game/state"); const rows = await ask("/campaigns"); if (!await ask(`/campaigns/${rows[0].id}/resume`, {})) console.log("resume:", error);
if (![land, "none"].includes(view.regional_arcs.active_arc)) await arc({ arc: "hub", method: "return_to_castle" });
if (view.regional_arcs.active_arc === "none" && !await arc({ arc: "hub", method: `enter_${land}`, params: slice === "-" ? {} : { slice } })) console.log("enter:", error);
for (const id of todo) {
  const a = all(view.regional_arcs[land]).find((x) => x.id === id);
  if (!a) { console.log("not offered:", id); break; }
  if (!await arc(a)) { console.log("refused:", id, error); break; }
  if (view.combat) { console.log("a fight begins:", JSON.stringify(view.regional_arcs.active_combat), view.combat.units.filter((u) => u.controller !== "player").map((u) => `${u.kind} ${u.footprint_w ?? 1}x${u.footprint_h ?? 1} ${u.hp_max} HP`).join(", ")); break; }
}
const r = view.regional_arcs[land];
if (r) { console.log("fields:", Object.keys(r).join(" ")); console.log("at", r.location_id, "|", r.location_name, "|", (r.messages ?? []).join(" / ").slice(0, 300)); for (const a of all(r)) console.log(`  ${a.enabled ? " " : "-"} ${a.id} [${a.category ?? ""}] ${a.label}${a.reason ? " (" + a.reason + ")" : ""}`); }
```

`sheet.py`

```python
# sheet.py <out.jpg> <columns> <pictures ...>: many pictures on one sheet
import sys; from PIL import Image
out, cols, *files = sys.argv[1:]; cols = int(cols); w, h = 1920 // cols, 1080 // cols
im = Image.new("RGB", (w * cols, h * ((len(files) + cols - 1) // cols)))
for i, f in enumerate(files): im.paste(Image.open(f).convert("RGB").resize((w, h), Image.LANCZOS), (i % cols * w, i // cols * h))
im.save(out, quality=88)
```
