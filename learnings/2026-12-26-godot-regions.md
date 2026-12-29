# Godot client: findings from the regions of the Blackmarsh campaign (from 26 December 2026)

Step 7, parts B to K of [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). State and tests:
[game-godot/PROGRESS.md](../game-godot/PROGRESS.md). The districts are in
[2026-12-26-godot-campaign.md](2026-12-26-godot-campaign.md).

## How to add a region

- `game-godot/scripts/region.gd` has what `regions/shared.tsx` has. A region is a file that extends it
  (`borders.gd`: tags, groups of choices, pages of the ledger), its name in `READY` and a line in `make`.
- `scripts/regionplay.gd` needs its list of goals, its ways and its fights; `tests/same_campaign.mjs`
  needs a player for each part.
- Everything a region sends has the same shape: `{type: "regional_arc", arc, method, params}`. The
  launcher, the way home, part 2 and conceding use it too.
- The second region (Legacy) showed what Borders alone had hidden, and `region.gd` now has a hook for each:
  `warns` (a box about something that lasts), `indoors` (light of the fight), `force` (whose march is
  counted) and `ONE_WAY` (only there the game asks before the next part). Ostrobard (part D) added `ending`
  (a final verdict box for regions with `ending_text`). Lists a region does not have
  (`clocks`, `witness_reports`, `slice`, `quests`) are simply missing in its data, so ask for them with a default.
- A region can use places of the castle as its own. Legacy begins in the temple and also has the gate and
  the inn. What is remembered for a place therefore needs the name of the region in its key.
- Our words and the browser's may differ on purpose. Every such pair stands in `SAID` or `TIDY` in
  `tests/same_campaign.gd`; anything else is a fault.

## Faults of the server

Found with commit `e8d1023` and written down, not changed by this job. On the same day other jobs repaired
most of them on the server; what is said here about the new state was checked on commit `498d61e`.

### Repaired

- A fallen hero stayed unconscious for good after "Accept defeat and regroup" or "Withdraw & Regroup", in all
  seven regions: `abb0534`, see [2026-12-26-regional-downed-recovery.md](2026-12-26-regional-downed-recovery.md).
- Light, healing and utility spells were offered inside a region and refused (`f844c23`). In the comparison
  of 344 states of Borders and Legacy no such refusal came up any more.
- Choices that were offered and refused (`f844c23`): in Borders the signal watch after its time, the sabotage after
  the march and the way back from Jorvik; in Legacy withdrawing from the coven (it now leads to the landing), the
  ward charm at the gatehouse, the partial report, and "Scout" after it has been done.
- Places with ids or with the name of the region, hex numbers and words of the planning in labels (`f844c23`).
- The full commission of Legacy said 500 gp and paid 450. It now says 450.
- Cross-region manual save refusal after regional combat (`campaign_manual_saves.py` origin disagreement from `movement_remaining` `int(0)` vs JSON `float(0.0)`), post-combat `grappled`/`restrained` persistence in Ostrobard (`campaign_arcs.py`), Raven server polish (Rinisar's combat name, defeated boss portraits, post-victory taunts, Wessex Keep vendor multiplier, standalone Part 2 `rinisar_ridge` dead-end), and Raven browser UI parity (`RavenArcWorkspace.tsx`): see [2026-12-27-manual-save-origin-and-raven-polish.md](2026-12-27-manual-save-origin-and-raven-polish.md).

### Still there, in Legacy

- **Every try at a sun-shutter rolls a 15** (read in the code). `_create_fresh_session` starts the dice with the
  fixed number 918 and `from_snapshot_json` starts them anew at every request, so the first roll comes again and
  again. With DC 12 to 15 nearly every hero opens every shutter at once; the rule about a second try after a
  short rest hardly ever applies. In the played games every try opened it.
- The answer to a shutter does not say what was rolled, nor whether it opened.
- Whoever fights the coven can never file the partial report: the server asks for a look at a room of the
  conclave or for what the coven knows, and "Scout" is offered only on the bluff. The button no longer appears.
- After a won fight the message is the warning from before it ("Expect …", "You may withdraw …"), after the
  coven the description of the living coven. Withdrawing and healing answer with the label of a choice.
- `collect_cache` (three hidden caches) exists in the code and is never offered.
- The shutters of a room are still offered after its fight.
- Mara speaks of the rumor when she gives the commission, and `rumor13_status` stays `unheard`.
- After the coven has been beaten, Elder Maren's portrait still stands at the shrine. The fight is called
  "Coven Shrine Hostile".
- **Saving with a name was refused once** (on `e8d1023`), in the sanctum after the shutter had been opened, on day 6
  of a long game: "Quiet manual save origin disagrees with committed campaign record; records were preserved."
  (`_validate_quiet_session_against_origin` in `campaign_manual_saves.py`). Every further try was refused
  too. The campaign in memory and the one on disk no longer agreed, although both had the same revision. After
  closing and opening the game the same expedition was there as it was, and saving worked. The other runs saved
  at the same place without trouble, and 67 saves after random choices in the region (without fights) all
  went through; what sets it off was not found out. Commit `acc5732` has changed the saves since.

In the browser version only: the ledger tells what is true about the rumor before the party finds out; it
says that a scroll can be read by anybody with a check, although the spell must be on the reader's own class
list and the check is only for a spell of a higher level than the reader can cast ("Spell Scroll",
rules/SRD_CC_v5.2.pdf); it calls the ward used up while it still waits for its fight.

### New since `d9e337a`: nothing opens after `visual_f6`

As soon as the demonstration `visual_f6` has been opened, every other demonstration and every sandbox fight of
the same session ends with "Internal Server Error" (`object_support_exact_current_hero_required`, from
`_has_support` in `game_botanical_support_actions.py`, called by `to_state` in `reset`). Its new room gives the game
a `_botanical_scene_owner`, and `reset` seems not to take it away. Each of the 77 demonstrations opens in a
session of its own, and only `visual_f6` spoils the next one. `demos.gd` and `same_choices.mjs` use one
session for many, so they report faults until this is repaired. Without `visual_f6`, `same_choices` passes;
in `demos.gd` the only faults are the 14 demonstrations that come after it.

### Found in Ostrobard (27 December 2026, on commit `45b2ae4`)

- **Post-combat `grappled` and `restrained` conditions never clear (`campaign_arcs.py` lines 1576–1603) — repaired (see [2026-12-27-manual-save-origin-and-raven-polish.md](2026-12-27-manual-save-origin-and-raven-polish.md)).**
  `_sync_party_from_arena` clears `dodge`, `disengage`, `burning`, `oil_coated`, and temporary regional prep
  buffs and calls `stand_outside_combat`, but leaves `grappled` (from Camden Highland Griffons' `Rend`) and
  `grappled`/`restrained` (from the Roc's `Talons`) on heroes permanently after combat ends, even across a
  long rest in Castle Blackmarsh. Affected heroes enter later battles with Speed 0 (and Restrained disadvantage).
- **Manual save refused after winning Camden Mines — repaired (see [2026-12-27-manual-save-origin-and-raven-polish.md](2026-12-27-manual-save-origin-and-raven-polish.md)):** `"Quiet manual save origin disagrees with committed campaign record; records were preserved."`
  (`_validate_quiet_session_against_origin` in `campaign_manual_saves.py` line 747). Reproduced deterministically
  in three runs after winning `encounter.bmo.1302_camden_mines`, while runs that settled Camden via patrol saved
  without error. Reopening the game in a second sitting restored the expedition intact and saving worked again
  (the same class of failure previously seen once in Legacy on day 6).
- **Rumor 20 spoiler in the server's knowledge summary — repaired on 28 December (see [2026-12-28-regional-server-fixes.md](2026-12-28-regional-server-fixes.md)):** `OSTROBARD_KNOWLEDGE["rumor.bm.20"].summary` begins
  with `"False rumor claiming..."` while its status is still `rumor_heard`, before the party asks Duke Caedwine.

### Found in Raven (27 December 2026, on commit `e820713` — all repaired, see [2026-12-27-manual-save-origin-and-raven-polish.md](2026-12-27-manual-save-origin-and-raven-polish.md))

- **Manual save refused after winning Tribute Hall and resting at Castle Blackmarsh:** `"Quiet manual save origin disagrees with committed campaign record; records were preserved."`
  (`_validate_quiet_session_against_origin` in `campaign_manual_saves.py`, triggered in `rv_p2_keys` sitting 1
  at `bloodcrusher_ledge` after winning `encounter.bmr.tribute_place` and returning to Castle Blackmarsh).
  Reopening the expedition in a second sitting restored everything intact and saving worked again (the same
  class of failure previously seen in Legacy and Ostrobard).
- **Rinisar Anothil named `"Warrior Veteran"` in combat (`campaign_arcs_raven.py` line 1641):** uses
  `b.srd_ref` (`"Warrior Veteran"`) for `RINISAR_ANOTHIL` instead of `"Rinisar Anothil"`.
- **Defeated boss portraits and pre-combat taunts after clearing sites:** after slaying the Hydra
  (`hydra_cave`), defeating Autarch Elana (`elana_sanctum`), or routing Rinisar (`rinisar_camp`), the defeated
  boss's portrait still appears at the cleared location, and Kinkaris's / Elana's post-victory messages begin
  with their pre-combat taunt.
- **Faction vendor multiplier hardcoded to `1.0` (`campaign_arcs_raven.py` line 973):** faction view always
  shows `Vendor price ×1.00` even though Wessex Keep shop prices actually apply Ostrobard standing discounts
  (`0.90`/`0.85`, e.g. `45 gp` / `42 gp` vs `50 gp` base).
- **Part 2 standalone dead-end edge (`raven_operations.py` line 121):** `rinisar_ridge <-> raven_ravines` is
  gated on `s2`, allowing a part-2-only party to travel into `rinisar_ridge` where every other exit
  (`wessex_keep`, `rinisar_camp`, `hydra_approach`) is locked behind `s1`.

In the browser version only (`RavenArcWorkspace.tsx`): `RavenHQLeversCard` disagrees with the server's
`active_hq_levers` count (it marks Lever 2 `Ready` at `slave_revolt_tier > 0` instead of `>= 3`, and evaluates
Lever 1 as `bateaters_halted && (bloodcrushers_halted || suduk_allied)`, omitting `kinkaris_resolution`);
`Captured Evidence` and `Knowledge & Rumors` display raw IDs (`item.bmr.*`, `knowledge_id`); and `Encounters`
shows raw underscores, an always-empty `○` circle (because Raven stores `"combat"`/`"parley"` instead of
`"resolved"`), and an empty `Encounters` heading before any encounter is resolved. Godot follows the server's
true lever rules, shows canonical document names, hides raw knowledge IDs, formats encounter statuses cleanly,
and omits `Encounters` until populated.

### Found in Vasan (27 December 2026, on commit `e7b6ae5` — all repaired on 28 December, see [2026-12-28-regional-server-fixes.md](2026-12-28-regional-server-fixes.md))

- **In-region field services fail with `vasan_outer_nested_k3_mismatch` (`engine-backend/adventure/campaign_regions.py` lines 2132–2136):**
  `sync_active_region_from_state` updates `data["vasan"]["payload"]["vasan_state"]["k3_travel"]` via
  `_sync_local_clocks_and_supplies` when an in-region field service (`light`, `heal`, `utility_spell`) runs,
  but never updates outer `data["vasan"]["payload"]["k3_travel"]`. Whenever the service mutates supplies or
  advances an active Vasan clock (`sunrise_raid` or `daretop_succession`), `VasanArcSnapshot._validate_consistency`
  (lines 1021–1022) rejects the snapshot with Pydantic `ValueError: vasan_outer_nested_k3_mismatch`.
- **Egil Longhair's portrait remains at `loc.bmv.egil_anchorage` after truce/yield (`campaign_arcs_vasan.py`):**
  `vasan_portraits` checks only `vs.egil_alive`, so after Egil's fleet sails away via truce or holmgang yield
  (with cleared narration describing quiet gulls on an empty gravel bar), his portrait still appears on the shore.
- **Post-victory dialogue after slaying King Ragnar (`vasan_operations.py`):** `taldane_ragnar_audience(action="combat")`
  returns `bmv2.ragnar.drunk` (living drunken dialogue) as the victory message after setting `ragnar_alive = False`.
- **Static `contested_standoff` ending text (`content/text/blackmarsh_vasan_slice2.yaml`):**
  `bmv2.ending.contested_standoff` states that Ragnar holds Taldane and Yngvar fortifies Gamla even when both
  claimants have been slain in combat.
- **Unheard knowledge summaries exposed & Huscarl combat naming:** `build_vasan_view` sends full summaries for
  all `VASAN_KNOWLEDGE` entries even while `status == "unheard"`, and `vasan_huscarl` spawns use `blk.srd_ref`
  (`"Warrior Veteran"`) as their combat name.

### Found in Smoking Bay (27 December 2026, on commit `4bc716b` — all repaired on 28 December, see [2026-12-28-regional-server-fixes.md](2026-12-28-regional-server-fixes.md))

- **CRITICAL — Winning `encounter.bmsb.2618_ochre_ship` in Slice 1 crashes `settle_combat` (`engine-backend/campaign_arcs_smoking_bay.py:2493`):**
  `SmokingBayArcAdapter.settle_combat` computes `effective_slice = "slice2" if sbsess.state.slice_unlocked >= 2 else "slice1"`
  *before* calling `settle_smoking_bay_victory()`, which calls `resolve_ochre_ship_2618(mode="defeated")` and sets
  `slice_unlocked = 2`. Constructing `ArcSliceSnapshot(slice="slice1", ...)` then fails Pydantic validation with
  `ValueError: smoking_bay_slice_mismatch:slice=slice1,slice_unlocked=2` on the killing blow (`apply_command` on
  line 2270 computes `effective_slice` *after* mutating state, so noncombat resolution works, and combat works if
  `sb:unlock_slice2` was already triggered beforehand).
- **`clock.bm.2714.crystalline_rebuild` skips `"complete"` (`Crystalline Skeleton Colossus`) on a single-jump clock expiry (`engine-backend/adventure/smoking_bay_operations.py:635`):**
  When a single `wait_for_full_moon` leap crosses the 28-day (`672 hr`) deadline, `advance_clocks_and_signals` marks
  `c2714.status = "expired"` before `_advance_rounds` checks `if c2714.status == "active":`, leaving
  `crystalline_stage` at `"coalescing"` (`Partial Crystalline Skeleton`, 145 HP) instead of advancing to `"complete"`
  (`Crystalline Skeleton Colossus`, CR 11, 225 HP). Reaching active Stage 2 (`480–671 hr`, e.g. surveying just after
  Full Moon Day 5 and waiting to Day 31 at `616 hr`) triggers `"complete"` properly.
- **Smoking Bay monsters inherit Fighter's `Savage Attacker` feat (`engine-backend/campaign_arcs_smoking_bay.py:338–351`):**
  `spawn_smoking_bay_unit` falls back to `base_kind = "fighter"` in `apply_sheet(...)` for creatures absent from
  `SHEETS`, leaking `SHEETS["fighter"]`'s `Savage Attacker` weapon-dice reroll onto Smoking Bay bosses (observed live
  in combat logs for `Dragon Turtle` and `Crystalline Skeleton Colossus`).
- **Misleading underwater/suffocation effect labels (`engine-backend/srd/effects.py:217–249`):**
  `"underwater"` reuses label/icon key `"water_breathing"` (so unprepared heroes without Water Breathing show
  `"Water Breathing · Underwater (SRD 5.2 p. 16)..."`), and `"suffocating"` reuses `"ray_of_enfeeblement"`.
- **Underwater Fire Resistance `playback.damage` / log reporting:** underwater `Fire Bolt` properly halves actual
  boss HP (`184 → 174`, `-10` HP) and hover-card preview (`1–10 dmg`, `Resistant (½)`), but emits the un-halved
  `21` in `playback.damage` and `combat_log` (`21 fire (critical)`).
- **Minor presentation & epistemic quirks:** `assess_dive_readiness` emits dive warnings even at `depth_feet == 0`
  surface locations (`0913`, `2114`); `build_smoking_bay_view` sends full summaries for `unheard` knowledge entries
  and spoiler text in `rumor.bm.07` (`(partially false: he actually offers 200 gp per Viz)`) and `rumor.bm.17`
  (`False rumor claiming...`) while `rumor_heard`; and `_portraits_for_location` is static by location, keeping
  defeated bosses (`Dragon Turtle`, `Lord Travvarn`, `Archon Devers`) or off-site NPCs (`Lord Travvarn` at `1816`,
  `Sapphire Enchantress` at `2410`) visible.

### Found in Dragon Mountain (28 December 2026, on commit `3843c38` — repaired, see [2026-12-28-regional-server-fixes.md](2026-12-28-regional-server-fixes.md))

- **Dragon Mountain monsters inherit Fighter's `Savage Attacker` feat (`engine-backend/campaign_arcs_dragon_mountain.py:407`):**
  `spawn_dragon_mountain_unit` falls back to `base_kind = "fighter"` in `apply_sheet(...)` for creatures absent
  from `SHEETS`, leaking Fighter's `Savage Attacker` weapon-dice reroll onto Dragon Mountain monsters (observed
  live in `1902_silver_mines` combat logs: `"... keeps second."` on Ridge Manticore / Wyvern — same class of
  bug as Smoking Bay).
- **Downed hero stays unconscious after combat victory (`engine-backend/campaign_arcs_dragon_mountain.py:1576`):**
  `settle_combat` passes `recover_all_downed_to_1hp=True` on defeat/retreat/concede, but not on victory, leaving
  any hero who ended a won battle at 0 HP unconscious on the map (observed live after winning `1307_naomi_glade`
  and `2105_young_red_dragon`).
- **Rumor 6 spoiler & unheard knowledge exposure (`engine-backend/adventure/dragon_mountain_operations.py:118`, `campaign_arcs_dragon_mountain.py:920`):**
  `DRAGON_MOUNTAIN_KNOWLEDGE["rumor.bm.06"].summary` begins with `"False rumor claiming..."` while its status is
  still `rumor_heard` (before testing the riddle on the Wizard's Isle), and `build_dragon_mountain_view_dict`
  sends full summaries for all `unheard` knowledge entries.
- **Static portraits after combat victories (`engine-backend/campaign_arcs_dragon_mountain.py:936–944`):**
  `portrait_keys` is static by `location_id`, keeping defeated bosses (`Wyvern`, `Manticore`, `Young Red Dragon`,
  `Naomi`, `Dryad`, `Chimera`, `Gargoyle`) visible on the scene after clearing sites in battle.
- **Wizard of the Isle friendly-fire `Lightning Bolt`:** observed live in `1309_wizard_defiance_lethal` — the
  Archmage's `Lightning Bolt` struck his own bound Shield Guardian `Cee-Three` for 33 Lightning damage alongside
  two heroes.
- **Airborne `flight_altitude_feet` without `hover_z`:** `flight_rules.py` updates `unit.flight_altitude_feet`
  without setting `hover_z` or `foot_heights_feet` outside botanical scenes, so airborne Dragon Mountain flyers
  stay visually grounded in the browser; Godot handles `flight_altitude_feet` directly in `figure.gd`.
- **Browser-only `SITE_STATUS_LABELS` key mismatch (`DragonMountainArcWorkspace.tsx:26–45`):** backend
  `site_status_summary()` emits `"staging"`, `"tribute_parley"`, and `"young_dragon_slain"`, while the browser
  workspace maps `"tribute_truce"` and `"young_slain"` (falling back to raw lowercase text); Godot formats them
  cleanly via `STATUSES` and `HeroDraft.words`.

### Found in Western Wilds (28 December 2026, on commit `e8ef187` — all repaired the same day, see [2026-12-28-regional-server-fixes.md](2026-12-28-regional-server-fixes.md))

- **CRITICAL — `encounter.bmww.0415_nixie_sisters` and `encounter.bmww.0515_lake_king_court` fail to launch combat (`engine-backend/campaign_arcs_western_wilds.py:166–181`, `srd/creatures_western_wilds.py:766`):**
  `ENCOUNTER_SPECS` passes `"western_wilds:nixie_sister"` for both encounters, while `NIXIE_SISTER` has
  `id="nixie"` and `WESTERN_WILDS_SPRITE_KINDS` keys `"nixie"`. Calling `start_tactical_combat` for either
  encounter fails in `resolve_western_wilds_creature("nixie_sister")` with HTTP 400
  `unknown_western_wilds_creature:nixie_sister`.
- **King Graptar's missed `+1 Warhammer` attack still deals Poison rider damage (observed live in `0211_graptar_guard`):**
  `King Graptar the Stupendous attacks Bram with +1 Warhammer — miss (2d20 7/5 keep 7 + 7 = 14 vs AC 17 · Advantage)`
  still logs and applies `+1 Warhammer: 1 extra Poison damage.`, reducing Bram's HP from 80 to 66 after one
  13-damage hit and one miss.
  *Explained on 28 December:* the log wrote extra damage before its own attack line, so the poison belonged to the
  next hit (13 + 1 = 14). A miss does no damage.
- **Western Wilds monsters inherit Fighter's `Savage Attacker` feat and `second_wind` (`engine-backend/campaign_arcs_western_wilds.py:372`):**
  `spawn_western_wilds_unit` falls back to `base_kind = "fighter"` in `apply_sheet(...)` for creatures absent
  from `SHEETS`, leaking `origin_feat='savage_attacker'` and `granted_abilities=['second_wind']` onto Western
  Wilds monsters (observed live in `0318_giant_boars` combat logs: `Giant Boar Savage Attacker weapon dice
  6+2+2+5 vs 5+6+3+3; keeps second.` — same class of bug as Smoking Bay and Dragon Mountain).
- **Downed heroes stay unconscious after combat victory (`engine-backend/campaign_arcs_western_wilds.py:1857`):**
  `settle_combat` passes `recover_all_downed_to_1hp=True` on defeat/retreat/concede, but omits it on victory,
  leaving any hero who ended a won battle at 0 HP unconscious on the map (observed live after winning
  `0105_daur_anthar_guardian`: `down after the fight: Bram, Tamsin, Corin`).
- **Rumor 1 & Rumor 11 spoilers and unheard knowledge exposure (`engine-backend/adventure/western_wilds_operations.py:160–193`, `campaign_arcs_western_wilds.py:1058`):**
  `WESTERN_WILDS_KNOWLEDGE["rumor.bm.01"]` and `["rumor.bm.11"]` summaries begin with `"False rumor claiming..."`
  while still `rumor_heard`, and `build_western_wilds_view_dict` sends full summaries for all `unheard`
  `fact.bmww.*` entries.
- **Static portraits after combat victories (`engine-backend/campaign_arcs_western_wilds.py:1079–1089`):**
  `portrait_keys` is static by `location_id`, keeping defeated bosses (`White Mountain Tusker`, `King Graptar`,
  `High Chief Cruk`, `Daur Anthar Guardian`, `Gorge Bridge Guardian`, `Black Dragon Mother`) visible on scenes
  after clearing sites in battle.

### Found in Southern Frontier (28 December 2026, on commit `494ddfa` — all repaired the same day, see [2026-12-28-regional-server-fixes.md](2026-12-28-regional-server-fixes.md))

- **CRITICAL — `encounter.bmsf.1709_weretiger_monolith` cannot settle, withdraw, or concede once any hero passes a Weretiger Bite CON save (`engine-backend/game_monsters.py:271`):**
  `meta_def["weretiger_curse_immune"] = immune_ids` writes a Python `list[str]` (e.g. `['bmsf_wt_elder']`) into
  `Unit.spell_modifiers`, which `models.py` types as `dict[str, dict[str, Any]]`. Every subsequent `settle_combat`,
  `retreat_active_combat`, or `concede_combat` attempt fails Pydantic `CampaignRecord` validation with
  `Input should be an object [type=dict_type, input_value=['bmsf_wt_elder'], input_type=list]`. Reproduced four
  times (mouse round 11 killing blow, keyboard round 17 killing blow, Level 12 killing blow, and `same_campaign.mjs`
  round-2 withdraw). Godot's `battle.stuck` recovery opens Menu after six refusals so the player can restore the
  precombat checkpoint, whereas the browser hangs.
- **Downed heroes stay unconscious after combat victory (`engine-backend/campaign_arcs_southern_frontier.py:1490–1499`):**
  `settle_combat` omits `recover_all_downed_to_1hp=True` on victory (observed live: `Tamsin` after `1217_hill_giants`,
  `Bram`/`Tamsin`/`Corin` after `1306_smuggler_cove`, `Bram` after `1014_chimera_pair`), matching Dragon Mountain
  and Western Wilds.
- **`sf_silver_edge` only adds `+1` to `attack_bonus`, not weapon damage (`engine-backend/campaign_arcs.py:1735`):**
  Supply, preparation, and effect copy promise `+1 weapon attack & damage`, while `campaign_arcs.py:1735` only
  increments `u.attack_bonus += 1` (and the combat-start log at `campaign_arcs_southern_frontier.py:1435` says
  `+1 to attack rolls`).
- **`sf_bog_waders` has no mechanical combat effect (`engine-backend/campaign_arcs.py:1747–1748`):**
  Only appends `"sf_bog_waders"` to `u.conditions` and strips it post-combat; no snare/trap hazard or stat modifier
  consults it.
- **Static portraits after combat victories (`engine-backend/campaign_arcs_southern_frontier.py:352–372`):**
  `_portraits_for_location` depends only on `location_id` (and `is_full_moon` at `1709`), keeping defeated bosses
  (`Westwall Hill Giant`, `Captain Halvar Reed`, `Black Marsh Chimera`, `Chief Skrak Oysterfang`) visible on
  cleared scenes.
- **Unheard knowledge summaries exposed (`engine-backend/campaign_arcs_southern_frontier.py:919–928`):**
  `_build_southern_frontier_view_dict` sends full `decl.summary` for `unheard` `fact.bmsf.*` knowledge entries.
- **Empty monster status icon keys (`hill_giant_trash_lob`, `pirate_charm`):**
  Both emit `icon=""` and `rounds=10` (mapped to crisp icons in Godot via `Signs.LIKE`).
- **Verified non-bugs:** `shelleater_chief` / `shelleater_trapmaster` Poison riders trigger ONLY on hits (verified
  `0` damage on misses vs AC 30, `+6` Poison on hits vs AC 5), and `spawn_southern_frontier_unit` calls
  `apply_southern_frontier_block` directly (no Fighter `Savage Attacker` leak).

### Found in Greywoods & Halfling Shire (28 December 2026, on commit `763829d` — all repaired the same day, see [2026-12-28-regional-server-fixes.md](2026-12-28-regional-server-fixes.md))

- **CRITICAL — Bloodied `Swarm of Venomous Snakes` crashes combat (`engine-backend/game_monsters.py:480`):**
  `_resolve_block_event` assigns `attacker.attack_die = block.swarm_bloodied_die` whenever a
  `Swarm of Venomous Snakes` in `encounter.bmgw.0302_rednut_snakes` attacks while Bloodied (`hp <= hp_max // 2`,
  i.e. `1–18 HP`). `Unit` uses `damage_die` and has no field `attack_die`, raising Pydantic
  `ValueError: "Unit" object has no field "attack_die"` on every subsequent confirmation (`368–1,578` refusals
  across 5 separate L9, L10, and L12 mouse runs). Avoidable only when both swarms are killed outright before
  acting while Bloodied (as happened in L9 keyboard `gw_p2_keys`).
- **Downed heroes stay unconscious after combat victory (`engine-backend/campaign_arcs_greywoods_shire.py:1545–1555`):**
  `settle_combat` omits `recover_all_downed_to_1hp=True` on victory (observed live: `Bram`/`Tamsin` after `0409`
  mouse, `Bram` after `0409` keyboard, `Bram`/`Tamsin`/`Corin` after `0605` keyboard, and `Corin` after `0302`
  keyboard), matching Dragon Mountain, Western Wilds, and Southern Frontier.
- **`gw_ash_ward` only adds `+1` to `attack_bonus`, not weapon damage (`engine-backend/campaign_arcs.py:1770–1775`):**
  Copy promises `+1 weapon attack & damage`, while `campaign_arcs.py:1772` only increments `u.attack_bonus += 1`
  (and `gw_alkali_lime` adds flat `u.attack_bonus += 1` against all targets rather than only oozes).
- **Static portraits after combat victories (`engine-backend/campaign_arcs_greywoods_shire.py:381–397`):**
  `_portraits_for_location` depends only on `location_id`, keeping defeated bosses (`Breach Fire Elemental`,
  `Planar Salamander`, `Giant Constrictor Snake`) visible on cleared scenes.
- **Unheard knowledge summaries exposed and `rumor.bm.03`/`04` reset to `"unheard"` (`engine-backend/campaign_arcs_greywoods_shire.py:406–416, 984–994`):**
  `_sync_ledgers_into_gw` overwrites `_default_k1()`'s `rumor_heard` status for `rumor.bm.03`/`04` back to
  `"unheard"` from the campaign ledger, while `_build_greywoods_shire_view_dict` sends full `decl.summary` for
  all `unheard` entries, leaking `rumor.bm.04`'s `"False tavern slander..."` spoiler before the court audience.
- **`charmed` (`pirate_charm`) and `innate_sorcery` persist in exploration after leaving combat (`engine-backend/campaign_arcs.py:2126–2158`):**
  Observed on `Bram` (`charmed` after withdrawing from `0610_sack_extortion`) and `Tamsin` (`innate_sorcery`
  after `0605`/`0302`).
- **Verified non-bug:** `grappled`, `restrained`, and `burning` ARE cleanly cleared post-combat (`0` occurrences
  in explore states after `0608`, `0605`, and `0302`).

### Found in Northeast Wilds (28 December 2026, on commit `a987ea6` — all repaired the same day, see [2026-12-28-regional-server-fixes.md](2026-12-28-regional-server-fixes.md))

- **CRITICAL — Ghost `Horrific Visage` crashes combat settlement, retreat, and concede (`engine-backend/game_monsters.py:2155`):**
  When any hero passes the WIS save against a Twisted Black-Stone Ghost's `Horrific Visage` in
  `encounter.bmnw.2201_cursed_castle_fullmoon`, `_resolve_block_event` writes
  `tmeta[f'hv_immune_{hunter.id}'] = True` (`bool`) into `Unit.spell_modifiers`, which `models.py` types as
  `dict[str, dict[str, Any]]`. Every subsequent `settle_combat`, `retreat_active_combat`, or `concede_combat`
  fails Pydantic `CampaignRecord` validation (`Input should be an object [type=dict_type, input_type=bool]`).
  Reproduced live in both mouse (`nw_castle_mouse`, 7 errors) and keyboard (`nw_castle_keys`, 6 errors); `2201`
  settles cleanly via Full-Moon `nw:2201:consecrate` in default routes.
- **Downed heroes stay unconscious after combat victory (`engine-backend/campaign_arcs_northeast_wilds.py:1505–1515`):**
  `settle_combat` passes `recover_all_downed_to_1hp=True` on defeat (`line 1468`) but omits it on victory,
  leaving heroes who ended a won battle at 0 HP unconscious/prone/incapacitated in exploration (reproduced live
  after winning `2306_crimson_ravine` at L9: `Tamsin` and `Corin` in mouse `nw_ravine_mouse`, `Tamsin` in
  keyboard `nw_ravine_keys`).
- **`nw_ant_balm` only adds `+1` to `attack_bonus`, not weapon damage (`engine-backend/campaign_arcs.py:1797–1800`):**
  Supply, preparation, and combat-start copy promise `+1 to weapon attack and damage rolls`, while
  `campaign_arcs.py:1799` only increments `u.attack_bonus += 1` (and `line 2176` decrements only `attack_bonus`).
- **Static portraits after clearing sites (`engine-backend/campaign_arcs_northeast_wilds.py:374–402`):**
  `_portraits_for_location` drops `warchief_grokk` at `2306` once relieved, but keeps `treant` (`Old
  Bramblebough`), `cursed_ghost`, `giant_ant`, and `stone_golem` visible at `2203`, `2201`, and `2401` even
  after clearing or settling those sites (visually observed at `2203` `Canopy Cleared` and `2401` `Queen Slain` /
  `Cube Sentinel Defeated`).
- **Rumor 18 spoiler & unheard knowledge summaries (`engine-backend/adventure/northeast_wilds_operations.py:130`, `campaign_arcs_northeast_wilds.py:948–955`):**
  `NORTHEAST_WILDS_KNOWLEDGE["rumor.bm.18"].summary` begins with `"False rumor claiming..."` while still
  `rumor_heard`/`unheard`, and `_build_northeast_wilds_view_dict` sends full `decl.summary` for unheard entries.
- **`slowed` (`stone_golem_slow`) and `innate_sorcery` persist in exploration after leaving combat (`engine-backend/campaign_arcs.py:2126–2158`):**
  Reproduced live in `nw_sentinel.jsonl`: after leaving `2401_cube_sentinel`, `Bram` and `Sera` carried
  `'slowed'` into exploration until cleared by Long Rest, while `Tamsin` carried `'innate_sorcery'` even across
  Long Rest (`nw_p1_*`, `nw_p2_*`, `nw_ravine_*`, `nw_sentinel`, `nw_break_resume`). `'frightened'`
  (`horrific_visage`) is likewise absent from `_sync_party_from_arena`'s condition strip set.
- **Verified non-bugs:** `grappled` (`nw_mandible_grapple`), `charmed` (`pixie_sprite` Enchanting Bow), and all
  four Northeast Wilds field-kit conditions (`nw_moon_salts`, `nw_pixie_bells`, `nw_ant_balm`,
  `nw_cold_iron_pitch`) ARE cleanly cleared post-combat (`0` occurrences across all 17 recorded runs).

### Found in Castle Intrigue (28 December 2026, on commits `5ff1c84` and `92cee7b` — repaired: most in `d756d6b` / `b8f9477`, the charm against Life Drain, the lantern's banner and the message after conceding on 29 December, see [2026-12-28-regional-server-fixes.md](2026-12-28-regional-server-fixes.md))

- **CRITICAL — Clay Golem Acid Slam and Vampire Spawn Bite crash with `TypeError` whenever `Vault Anchor Charm` / `Aura of Life` is NOT active (`engine-backend/game_monsters.py:509, 2501`, `game_c5_revivify.py:144`):**
  Both call `self._native_reduce_hp_max(..., source=..., attack_name=...)`, whereas `_native_reduce_hp_max(self, unit, amount)`
  only accepts `(self, unit, amount)`. Fighting `encounter.bmci.deep_vault_scriptorium` or
  `encounter.bmci.deep_vault_crucible` without `Vault Anchor Charm` (`ci_vault_anchor_ward`) or `Aura of Life`
  raises `TypeError: _native_reduce_hp_max() got an unexpected keyword argument 'source'` on the first Vampire Bite
  or Clay Golem Slam.
- **CRITICAL — Shadow `Draining Swipe` writes an `int` into `Unit.spell_modifiers` (`engine-backend/game_monsters.py:486–487`):**
  `meta["ci_str_drain"] = prior_drain + str_loss` writes an `int` into `Unit.spell_modifiers: dict[str, dict[str, Any]]`,
  failing Pydantic `Unit.model_validate` (`type=dict_type, input_type=int`) and emitting serialization warnings on
  `model_dump()`. Post-fight `settle_combat`/`retreat_active_combat`/`concede_combat` currently escape only because
  `_reconcile_arena_party_to_state` (`campaign_arcs.py:2310`) pops `"ci_str_drain"` before committing `CampaignRecord`,
  but any mid-fight `Unit` validation/autosave checkpoint after a Shadow hits fails validation.
- **`Vault Anchor Charm` (`ci_vault_anchor_ward`) does NOT protect against `Specter` / `Wraith` Life Drain (`engine-backend/game_c5_revivify.py:144–160`, `game_monsters.py:557, 742`):**
  `Specter` and `Wraith` Life Drain call `self._native_reduce_hp_max(defender, taken)` directly, and
  `_native_reduce_hp_max` checks only `_aura_of_life_protects(unit)`, not `"ci_vault_anchor_ward" in unit.conditions`.
  Observed live across two separate Crucible victories (`ci_p2_keys`: `Tamsin −19 max HP`; `ci_crucible_keys`:
  `Tamsin −33 max HP`) even though all four heroes had `Vault Anchor Charm` active ("Shields maximum Hit Points
  from Necrotic/Acid drain").
- **Downed heroes stay unconscious after combat victory (`engine-backend/campaign_arcs_castle_intrigue.py:1661`):**
  `settle_combat` passes `recover_all_downed_to_1hp=True` on defeat/retreat/concede, but omits it on victory
  (reproduced live in `ci_p2_mouse`: `Tamsin`/`Corin` unconscious after winning `sandstone_smugglers` and
  `Sera`/`Tamsin` unconscious after winning `honorable_men_cellar`).
- **`ci_vault_anchor_ward` only adds `+1` to `attack_bonus`, not weapon damage (`engine-backend/campaign_arcs.py:1919–1920`):**
  `srd/effects.py:249` and combat-start logs promise `+1 to weapon attack and damage rolls`, while
  `campaign_arcs.py:1920` only increments `u.attack_bonus += 1` (and `line 2291` decrements only `attack_bonus`).
- **Honorable Men Cutthroat portrait kept after `raided_combat` (`engine-backend/campaign_arcs_castle_intrigue.py:324`):**
  `_portraits_for_location` cleanly drops Deep Vault boss portraits after combat victories (verified live after
  `deep_vault_scriptorium` → `Warden Ilvaren Sael` alone and `deep_vault_crucible` → `Governor Tyrilas` alone),
  but at `honorable_men_cellar` only drops `honorable_assassin` on `truce_pact`, leaving it visible after
  `raided_combat`.
- **Unheard knowledge summaries exposed (`engine-backend/campaign_arcs_castle_intrigue.py:1107–1117`):**
  `_build_castle_intrigue_view_dict` sends full `decl.summary` for `unheard` `fact.bmci.*` entries.
- **Post-combat condition persistence & minor combat/concede quirks (`engine-backend/campaign_arcs.py:2250–2310`, `campaign_arcs_castle_intrigue.py:1592`):**
  `grappled` (`ci_adhesive_grapple`, `ci_vampire_grapple`), `restrained`, `fire_aversion`, `ci_str_drain`, and all
  4 Castle Intrigue prep conditions ARE cleanly cleared post-combat (`0` occurrences across all 15 recorded runs);
  however, `innate_sorcery` persists on `Tamsin` into exploration and `poisoned` (`assassin_poison`) is absent from
  the strip set. `Solar-Prism Lantern` (`sun_lens_active`) does not set `sunlight_active=True` on `ArcCombatSetup`
  (so the `Sun-Shutter Sunlight` banner chip does not appear, though `ci_thoth_sun_lens` works mechanically), and
  `concede_combat` logs `"The party regroups at Merry Legs Banquet Hall."` while `location_id` remains at the
  encounter site.

### Borders, in the browser version only

Under Sigrun's march it lists the forces of all regions as brigands, ten clocks
stand there with their ids, and rumors that nobody has heard are there with their whole text.

## The client

- **The ledger must not have a fixed height.** With seven choices in the column it was too tall, with two
  it left a hole. It now takes what the choices leave free, between a quarter and just under half of the
  window, and measures again whenever they change (`District._fit`).
- **The log kept lines of the fight before.** `RichTextLabel.text = x` does nothing when the last `x` was the
  same, even if `add_text` has added lines since. Two fights that began with the same line ("Round 1: …")
  therefore showed the end of the old one. `record.gd` now clears and adds. It could happen in every fight
  since step 4, not only in regions.
- **Size of a figure:** the server gives a creature its footprint, and it can differ from the usual one of its
  kind. `figure.gd` now follows the footprint.
- Fights in the conclave have the light of a room. The browser version goes by the place where the party
  stood in the castle.
- **Taking a picture waited forever** when somebody had minimized the test window, because Godot does not
  draw then. `cli.gd` asks for one picture by force in that case.
- **Wrapping picture tags (`place.gd`):** Ostrobard can show up to seven tags over the picture at once (title/part/hex,
  gold/XP, rations, Pyrocantha Salve, Feather-Fall Charm, Camden Cold Iron, Dragonbane Ridge Flare). Changing
  `Place._tags` to a wrapping `HFlowContainer` sized to the picture frame width keeps all tags inside the frame
  at both 1920×1080 and 2560×1440.
- **Region ending box (`region.gd`, `district.gd`):** `Region.ending(r)` returns `[heading, text]` for regions
  with `ending_text` (starting with Ostrobard's `Heartland Warrant Sealed`), displayed below the scene description.
- **Indoor fight lighting (`raven.gd`, `vasan.gd`):** Hydra Cave, Tribute Hall, and Elana's Inner Sanctum in Raven,
  plus Castle Taldane Mead-Hall (`loc.bmv.taldane_hall`) in Vasan, use stone indoor flooring and room lighting via
  `indoors()`, while outdoor encounters (including Daretop yard and Gamla Thingstead) remain dusk meadow.
- **Vasan ending box and `Link.CODES` (`vasan.gd`, `link.gd`):** `Vasan.ending(r)` returns `["", r.ending_text]`
  when `ending_text` is non-empty and differs from `description`, matching `VasanArcWorkspace.tsx` without
  inventing a heading; 14 bare Vasan server error codes (including `vasan_slice1_coastal_raiders_unresolved`,
  `signet_haggle_already_failed`, and `truce_requires_sabotaged_2015_and_coastal_warning`) are mapped to plain
  sentences in `Link.CODES`.
- **Load-screen async refresh race (`autoplay.gd`, `regionplay.gd`):** `menus.open()` starts an async `refresh()`
  with `loaded = false`, and `autoplay.gd` previously waited for `m.loaded` only on `"parties"` (not `"load"`),
  so reloading `Before <n>` after a combat defeat could race `refresh()` rebuilding `Manual_` buttons while
  `regionplay.gd` cleared `_loads` prematurely. `autoplay.gd` now waits for `m.loaded` on `["parties", "load"]`,
  and `regionplay.gd` clears `_loads` in `next(s)` once gameplay resumes.
- **Smoking Bay cautions box, amphibious status icon, and underwater parity (`smoking_bay.gd`, `region.gd`, `district.gd`, `signs.gd`, `link.gd`):**
  `Region.cautions(r)` renders `dive_warnings` in a warm orange `Underwater readiness` panel below the scene
  description with metric depth translation; `Region.clocks()` accepts an optional progress-bar tint (teal `#14B8A6`
  for Smoking Bay); `Signs.LIKE.amphibious = "water_breathing"` replaces raw `"AM"` text above amphibious creatures
  (`dragon_turtle`, `azure_king`, `chuul`, `merrow`); full-moon days omit the duplicate `" · Full Moon"` suffix on
  the amber pill; `same_campaign.gd` applies `SAID` rewrites to the underwater combat banner inside `_round()` and
  checks dormant-only clock notes strictly; and 15 bare Smoking Bay error codes are mapped in `Link.CODES`.
- **Dragon Mountain airborne altitude, portrait/vitals `Signs.LIKE`, and `Link.CODES` (`dragon_mountain.gd`, `figure.gd`, `signs.gd`, `party.gd`, `vitals.gd`, `link.gd`):**
  Dragonbone Caverns (`loc.bmdm.scytheback_caverns_2105`) uses stone indoor flooring and room lighting via
  `indoors()`, while Wizard's Isle (`loc.bmdm.wizards_isle_1309`) remains outdoor dusk matching its basalt
  landing-terrace prose and scene painting. `figure.gd` now lifts airborne units with `flight_altitude_feet > 0`
  even when `hover_z == 0` (`float_to = minf(fly * Land.FOOT * 0.55, 3.6)`) and draws the vertical altitude
  drop-line (`_line`), while `red_dragon` scales dynamically across `2×2` (1.0×), `3×3` (1.5×), and `4×4` (2.0×)
  footprints. `Signs.LIKE` maps `dragon_fire_res = "protection_from_energy"` and `dragon_anchor_bolts = "magic_weapon"`,
  and both `party.gd` and `vitals.gd` now check `Signs.LIKE` so portrait badges and dock/hover effect rows show
  crisp icons instead of raw `"Dr"` letters. Ten bare Dragon Mountain error codes are mapped in `Link.CODES`.
- **Western Wilds cutout fix, Daur Anthar indoor lighting, `Signs.LIKE`, and `Link.CODES` (`western_wilds.gd`, `kinds.py`, `signs.gd`, `link.gd`):**
  `black_dragon` auto-selected `dark` cutout mode (`WAYS["dark"] = (4, 7, 0)`), trapping solid black pockets
  inside its tattered wings and around its green acid breath; setting `CUT["black_dragon"] = "light"` in
  `tools/kinds.py` produces clean alpha cutouts across all 32 frames while `figure.gd` scales `black_dragon`
  dynamically across `2×2` Young (`1.0×`) and `3×3` Adult (`1.5×`) footprints. Daur Anthar
  (`loc.bmww.daur_anthar_0105`, vaulted Dwarven forge-hall) uses stone indoor flooring and room lighting via
  `indoors()`, while all other Western Wilds combat sites remain outdoor dusk. `Signs.LIKE` adds fallback
  mappings for `ww_acid_res`, `ww_viz_alloy_edge`, and `frightful_presence = "fear"`, and 16 bare Western Wilds
  server error codes are mapped to plain sentences in `Link.CODES`.
- **Southern Frontier 9-pill wrapping, Full-Moon swap, `Signs.LIKE`, and `Link.CODES` (`southern_frontier.gd`, `kinds.py`, `signs.gd`, `link.gd`):**
  All 3 bespoke Southern Frontier sprites (`hill_giant` `3×3`, `weretiger` `2×2`, `shelleater_chief` `1×1`) cut
  cleanly in auto `light` mode; all 6 coastal/marsh/foothill scenes are outdoor (`indoors()` stays `false`).
  Up to 9 simultaneous picture pills (Part/Hex, gold/XP, Rations/Shared Viz, indigo Full-Moon calendar badge, and
  5 conditional tactical buffs) wrap cleanly in two rows inside `Place._tags` at both `1920×1080` and `2560×1440`.
  `Signs.LIKE` adds fallback mappings for `sf_fire_ward`/`fire_ward`, `sf_silver_edge`/`silver_moon_edge`,
  `sf_giant_bane`/`giant_bane_footing`, `sf_bog_waders`/`marsh_waders`, `weretiger_curse`, `hill_giant_trash_lob`/
  `poisoned`, `pirate_charm`/`charmed`, and `prone`, and 15 bare Southern Frontier server error codes are mapped to
  plain sentences in `Link.CODES`.
- **Greywoods & Halfling Shire `"flame"` cutout mode, wrapping region title, 10-pill header, `Signs.LIKE`, and `Link.CODES` (`greywoods_shire.gd`, `district.gd`, `import_models.py`, `kinds.py`, `signs.gd`, `link.gd`):**
  Default `light` cutout left puffy black glow halos around `fire_elemental` flames and `salamander`'s glowing
  spearhead because `cut()` requires `chroma <= 10` & `top <= 13`; adding `"flame"` mode (`cut_flame` with
  `glow=48, closed=14.0, thin=2.2`) in `tools/import_models.py` and assigning `CUT["fire_elemental"] = "flame"`,
  `CUT["salamander"] = "flame"` in `tools/kinds.py` yields 96/96 clean frames across all 3 new sprite suites
  (`giant_constrictor_snake` `3×3` Huge also scales cleanly via `figure.gd` to `0.80 m` for `1×1` Medium vipers
  and swarms). `District._region_place` previously used non-wrapping `Ui.label` for `r.location_name`, causing
  `"Rock-Carved Temple of Silvanus Behind Stardell Falls"` to push `Just now` ~25 px over the sidebar ledger;
  switching it to wrapping `Ui.words` + `Ui.display()` keeps long location titles cleanly wrapped at both
  `1920×1080` and `2560×1440`. Up to 10 simultaneous picture pills (including the cyan/slate behind-the-falls
  badge with `40-ft` → `12-m` metric translation) wrap cleanly in two rows; `Signs.LIKE` maps `gw_viz_flask`/
  `stardell_mist_ward`, `gw_antivenom`/`ashdown_antivenom`, `gw_ash_ward`/`grey_ash_ward`, `gw_alkali_lime`/
  `alkali_ooze_ward`, `burning`, `grappled`, and `restrained`; and `supply_not_in_stock` was generalized plus 13
  Greywoods Shire error codes were added to `Link.CODES`.
- **Northeast Wilds prime-foot `Metric`, 11-pill wrapping, `2401` indoor lighting, `Signs.LIKE`, and `Link.CODES` (`northeast_wilds.gd`, `metric.gd`, `kinds.py`, `signs.gd`, `link.gd`):**
  All 5 new bespoke Northeast Wilds 4-pose 8-direction creature sprites (`pixie_sprite` `1×1` Tiny `0.90 m`,
  `treant` `3×3` Huge `3.65 m`, `cursed_ghost` `1×1` Medium `1.88 m`, `giant_ant` `2×2` Large `1.75 m`,
  `stone_golem` `2×2` Large `2.65 m`) cut cleanly in auto `light` mode with zero trapped halos or pockets, and
  `figure.gd`'s footprint scaling cleanly differentiates the `3×3` Huge `Giant Ant Brood Queen` from `2×2` Large
  soldiers and guards. Subterranean `loc.bmnw.ant_warrens_2401` (`2401_ant_queen_chamber` and
  `2401_cube_sentinel`) uses indoor stone flooring and room lighting via `indoors()`, while `2306`, `2203`, and
  `2201` ruins remain outdoor dusk. `Metric` (`metric.gd`, `tests/metric.py` expanded to `77` wordings) now
  converts prime-foot notation (`10'×10'×10'` → `3×3×3 m`, `10' Cube` → `3 m Cube`) alongside `Half-Mile` →
  `750-meter` with strict guards so `'10'`, `Queen's`, and `utf-8'` stay untouched. All 11 simultaneous picture
  pills (including rose Part/Hex, indigo Full-Moon calendar, cyan/amber `2401` view badge, `Rumor 18 Refuted
  (20/20)`, `Pixie Pollen-Musk`, and all 4 tactical buffs) wrap cleanly in two rows at both `1920×1080` and
  `2560×1440`. `Signs.LIKE` maps `nw_moon_salts`/`moon_ward_salts`, `nw_pixie_bells`/`pixie_honey_bells`,
  `nw_ant_balm`/`formic_ant_balm`, `nw_cold_iron_pitch`/`pitch_flame_brand`, `horrific_visage`/`frightened`, and
  `stone_golem_slow`/`slowed` (verified live in combat screenshots with zero raw Northeast Wilds two-letter
  chips), and 16 bare Northeast Wilds error codes are mapped to plain sentences in `Link.CODES`.
- **Castle Intrigue `"solid"`/`"cloak"` cutout modes, 10-pill wrapping, indoor subterranean lighting, `Signs.LIKE`, and `Link.CODES` (`castle_intrigue.gd`, `import_models.py`, `kinds.py`, `signs.gd`, `link.gd`):**
  Checkerboard inspection of the 5 newly imported Castle Intrigue 4-pose 8-direction sprite suites caught defects
  in 3 auto-selected cutouts: `vampire_spawn` auto-picked `dark` (leaving floating black floor blobs, fixed via
  `CUT["vampire_spawn"] = "light"`); `vault_mimic` auto-picked `light` (`closed=2.6`), which punched a transparent
  hole through its dark open mouth throat in `atk S`/`atk SW` (fixed via new `WAYS["solid"] = (13, 4, 0)` and
  `CUT["vault_mimic"] = "solid"`, with `STAND` set to `LOW, shade=.85`); and `honorable_assassin` left dark edge
  fuzz in `dark` mode while `light` nibbled dark trousers in `atk SW`/`def SW` (fixed via new
  `WAYS["cloak"] = (8, 5, 0)` and `CUT["honorable_assassin"] = "cloak"`). All 160 frames across all 5 suites
  (`flesh_golem` and `clay_golem` clean on first try in `light`) plus `figure.gd`'s `2×2` vs `1×1` scaling on
  `giant_boar` (`thornbrush_boars`) verified clean live. All 4 subterranean/cellar combat locales
  (`honorable_men_cellar`, `deep_vault_gallery`, `deep_vault_scriptorium`, `deep_vault_crucible`) use stone indoor
  flooring and room lighting via `indoors()`, while Grey Sea isles and surface town stay outdoor dusk. All 10
  simultaneous picture pills wrap cleanly in two rows at both `1920×1080` and `2560×1440`; `Signs.LIKE` maps all
  Castle Intrigue prep buffs and monster statuses (zero raw two-letter chips); 33 Castle Intrigue server error
  codes are mapped to plain sentences in `Link.CODES`; and unlocking `"castle_intrigue"` in `Region.READY`
  completes all `12/12` regions (`23/23` cards) in `RegionalArcsLauncher`.

## The scripted player

- When every hero does nothing but end the turn, look at the conditions of the units first. The player had
  played on with four unconscious heroes for six fights, and it looked like a fault of the script.
- Trolls of part 1 beat a party of level 5 to 7 that only strikes. The script heals with a spell for
  the whole party when somebody is low, throws spells, saves before every fight and loads that save.
- Trying several times costs hours when one fight after the other runs. Each part has a party and a server
  of its own, so mouse and keyboard, part 1 and part 2 play at the same time.
- After a fight that was loaded in the middle the script compared the party with a note from before that
  fight and reported 12 faults that were none. It now leaves the comparison out there; that the fight itself
  came back as it was can be read from the two lines "broken off" and "begins".
- **Order matters in Jorvik.** The fight at Lord Maracan's court is offered only while the quest at the
  court is open. Whoever sends the envoy or settles the matter first never sees it, so the script goes
  to the manor before the envoy.
- **Closing open sheets before `--stop-at` (`districtplay.gd`):** `_leave()` now calls `_clears()` before
  pressing `StoryMenu`, so stopping on a choice inside an open sheet (such as `Utility spells`) does not try to
  click `Menu` behind the sheet.
- **Raven fight detection, Fire priority, and Part 2 routing (`regionplay.gd`):** Raven records specific encounter
  outcomes (`"combat"`, `"skirmish"`, `"rinisar_camp_split"`, etc.) instead of `"resolved"` and omits `"Victory"`
  from `r.messages`, so `won` now checks for any non-empty, non-`"unresolved"` encounter status. Against the 3×3
  Hydra, `turn()` prioritizes `alchemists_fire` (when not burning) and `fire_bolt` so Fire suppresses head
  regrowth. `_goes()` now skips disabled first-hop travel buttons, and `WAYS_OF.raven` omits `rinisar_ridge <->
  raven_ravines` so Part 2 standalone routes via `tribute_gate <-> raven_ravines`.
- **Vasan directed travel legs and `0913` harbor signet round-trip (`regionplay.gd`):** Vasan's coastal charters
  include one-way legs (`tavis_shrine → supply_cove → egil_anchorage → ysby_harbor`, the Slice 2
  `taldane → daretop → gamla → taldane` cycle, and the one-way Thingstead moot sink) keyed by leg ID
  (`vs_travel:leg.bmv.*`). `_goes()` now supports directed 4-tuple edges `[origin, dest, leg_id, true]` so BFS
  never plans nonexistent reverse hops. A dedicated `SIGNET` goal exercises the Castle Blackmarsh `0913` harbor
  signet hook (`FoldHooks` → `signet_inquire` → `signet_haggle` / `signet_redeem`) and verifies signet recovery +
  intact Vasan state upon return, alongside pure unchanged `HOME` round-trips in both parts.
- **Smoking Bay combat detection, Cold priority, and server-bug workarounds (`regionplay.gd`):** `_fights` now
  matches `:trial` (`sb:2416:trial`) alongside `:combat`, `:fight`, and `:holmgang`; `turn()` prioritizes
  `ray_of_frost` against `water_elemental` to exercise Cold slow (`Freeze`); `ROUTES.smoking_bay` triggers
  `sb:unlock_slice2` at `harbor_viz_club` before `2618_ochre_ship` combat so winning the dry-deck battle works
  around the server's Slice 1 `smoking_bay_slice_mismatch` bug; and `"smoking_bay colossus"` advances past the
  first Full Moon (`Day 6`) before surveying `2714` and waiting one cycle (`Day 32`, `616/672 hr`) so the clock
  reaches active Stage 2 and spawns CR 11 `Crystalline Skeleton Colossus` (225 HP).
- **Dragon Mountain routes, directed skiff returns, cold priority, and `NEXT` double-increment fix (`regionplay.gd`):**
  `WAYS_OF.dragon_mountain` encodes the two directed skiff return legs from `wizards_isle_1309` back to
  `naomis_island_1307` and `ethanfeld_1506`; `turn()` prioritizes `ray_of_frost` against fire-immune `red_dragon`
  targets; four named routes (`dakack`, `scytheback`, `defiance`, `tribute`) exercise every lethal boss and the
  silver tribute truce alongside the full Part 1 / Part 2 / continuous noncombat (`quick`) routes; and
  `_special_way("NEXT")` no longer increments `at` before returning `false` when Part 2 is already unlocked
  (which previously caused the main loop to skip the goal right after `NEXT`).
- **Western Wilds directed lake return, Viz/gold sequencing, and bounded `same_campaign.mjs` concurrency (`regionplay.gd`, `same_campaign.mjs`):**
  `WAYS_OF.western_wilds` encodes the one-way `lake_king_court_0515 -> oldan_hold_0217` leg as a directed edge;
  Part 2 routes sequence `gamli_viz_alloy_edge` (3 Viz), `viz:cast_ff` (1 Viz), `0616` (+4 Viz), `0217:sell_viz`
  (+200 gp), and `bolzak_acid_mantle` so standalone Part 2 parties starting with 650 gp afford every supply,
  commission, slotless Viz cast, and 250 gp dragon tribute cleanly while working around the server's `0415`/`0515`
  `nixie_sister` bug via escort/reunion; and `same_campaign.mjs` now bounds its player fork pool to 12 concurrent
  workers instead of spawning all 38 uvicorn servers simultaneously, eliminating Windows `ECONNRESET` storms.
- **Southern Frontier raid detection, excise & monolith routes, and `1709` workaround (`regionplay.gd`, `same_campaign.mjs`):**
  `_fights` in `regionplay.gd` now matches `:raid` (`sf:1306:raid`) alongside `:combat`, `:fight`, `:holmgang`,
  and `:trial`; named routes `"southern_frontier excise"` and `"southern_frontier monolith"` exercise the Muncaester
  excise report and live `1709_weretiger_monolith` combat respectively, while the default `ROUTES.southern_frontier`
  and `same_campaign.mjs` player 39 settle `1709` via Full-Moon `sf:1709:accord` (with round-2 withdrawal in
  `1014_chimera_pair`) so automated runs reach the `1518` Chronicle debrief around the server's `weretiger_curse_immune`
  settlement crash.
- **Greywoods & Halfling Shire backup Mist-Flask, Cold priority, and `0302` Bloodied Swarm workaround (`regionplay.gd`, `same_campaign.mjs`):**
  `turn()` now prioritizes `ray_of_frost` against `fire_elemental` and `salamander` targets (triggering Cold
  Water Susceptibility); `ROUTES.greywoods_shire` buys a backup `stardell_viz_flask` at `0610` so Part 2 `0605`
  fights prepared even after a round-2 withdrawal consumes the first flask, and settles `0302` via `convoy` while
  named route `"greywoods_shire rednut"` exercises `0302_rednut_snakes` combat directly around the server's
  Bloodied Swarm `attack_die` crash.
- **Northeast Wilds Fire priority, `castle` & `sentinel` routes, and `2201` `hv_immune` workaround (`regionplay.gd`, `same_campaign.mjs`):**
  `turn()` prioritizes `fire_bolt` against Fire-Vulnerable `treant` (`Old Bramblebough`); named routes
  `"northeast_wilds castle"` and `"northeast_wilds sentinel"` exercise `2201_cursed_castle_fullmoon` and
  `2401_cube_sentinel` directly (the latter with round-2 withdrawal and indoor Stone Golem combat screenshots),
  while default `ROUTES.northeast_wilds` and `same_campaign.mjs` player 47 settle `2201` via Full-Moon
  `nw:2201:consecrate` around the server's `hv_immune` `bool` Pydantic validation crash and win all 4
  server-settleable encounters (`2306`, `2203`, `2401` Queen, `2401` Stone Golem) live.
- **Castle Intrigue `flesh_golem` Fire priority, `--route pills`, and standalone Part 2 `--goal vault:unseal` (`regionplay.gd`, `same_campaign.mjs`):**
  `turn()` prioritizes `fire_bolt` against `flesh_golem` (triggering `Aversion to Fire`); named route
  `"castle_intrigue pills"` exercises the full 11-location noncombat XP-parity route (`200,000 XP`), Viz Club,
  Rare Signet, all 10 simultaneous wrapping pills, and Civic Accord; and because `ROUTES.castle_intrigue` places
  Part 1 goals ahead of Part 2 goals, launching Part 2 directly from `deep_vault_gallery` pairs `--part 2` with
  `--goal vault:unseal` (while `--part 2` without `--goal` plays Part 1 + Part 2 continuously). `same_campaign.mjs`
  adds players `50–53` (54 total, keeping the 12-worker cap) and `same_campaign.gd` adds `"← Castle Blackmarsh Harbor"
  = "← Castle Blackmarsh"` to `TIDY`.

## A fight the server cannot finish

- Once in about fifteen long games the server refused to go on in the middle of an enemy's turn, in the
  Hall of oaths: `native_elapsed_actual_same_interval_combat_replay_required`
  (`rebind_native_combat_after_revival_restore` in `game_botanical_scene_elapsed.py`). Every further
  confirmation got the same answer, and afterwards the server no longer had the fight open. What sets it
  off was not found out; the check compares the clock and the round of a fight that is replayed, so a
  change of round in between is a likely reason. Commit `6f46676` has repaired it since:
  [2026-12-26-combat-replay-across-round-wrap.md](2026-12-26-combat-replay-across-round-wrap.md).
- Both clients keep the way to the menu closed while something is being played. Here that lasted forever,
  and the only way out was to close the game. In Godot the menu now opens as soon as a confirmation has
  been refused six times (`battle.stuck`), and "Restore precombat checkpoint" brings the party back to the
  place before the fight. Checked with a copy of that very expedition. The browser version still hangs.
