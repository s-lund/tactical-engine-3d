# Godot client: findings from the regions of the Blackmarsh campaign (from 26 December 2026)

Step 7, parts B to H of [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). State and tests:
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
- **Rumor 20 spoiler in the server's knowledge summary:** `OSTROBARD_KNOWLEDGE["rumor.bm.20"].summary` begins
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

### Found in Vasan (27 December 2026, on commit `e7b6ae5`)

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
