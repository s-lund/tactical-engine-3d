# Blackmarsh — Vasan Succession & Coastal Conflict (L6–10): Authoring Manuscript

Status: **Phase 1 Authored Adaptation** (11 December 2026)

Source Authority: *Blackmarsh* by **Robert S. Conley** (2011, CC BY 4.0), [`Blackmarsh_Ver_11.rtf.txt`](../intake/extracted/Blackmarsh_Ver_11.rtf.txt) (`L134`, `L324–325`, `L332–333`, `L365–366`, `L388–413`).

Rules Authority: `rules/SRD_CC_v5.2.pdf` exclusively (see [`NOTICE`](../../../../NOTICE)).

Grill Decisions: [`GRILL_DECISIONS.md`](GRILL_DECISIONS.md) (Q1–Q4 locked).

> **Provenance Discipline:** Every paragraph below marks **Source Facts** (`[RTF L...]`) separately from **Authored Additions** (tactical interiors, dialogue, K3 coastal legs, holmgang duel mechanics, and succession resolution). Canonical spellings follow [`SOURCE_REVIEW.md`](../SOURCE_REVIEW.md): **Castle Taldane** (`2505`, PDF alias `Castle Taldene`) and **Gamla** (`blackmarsh.hex.2509`, PDF alias `2508`).

---

## Slice 1 — Coastal Raider Crisis & Omens (Levels 6→8)

### 1. `2411` Ysby — Fishing Harbor & Chief Bjarni (`loc.bmv.ysby_harbor`)
- **Source Facts ([RTF L388–391](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L388)):** Pop 80, Man (Vasan), Align N; Ruler **Chief Bjarni** (`Ftr5, N`); Resource: Fish. Founded 200 years ago by an impoverished clan; served as a waystation for refugees fleeing the Grand Kingdom's conquest of Vasa; now a sleepy fishing hamlet since Castle Taldane's founding.
- **Rumor Hook ([RTF L134](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L134)):** **Rumor 8 (True):** *"King Ragnar's grip on the throne of Castle Taldane is weak. Civil war is about to ensue."*
- **Authored Scenes:**
  - *Entry & Briefing:* Party arrives either by coastal charter from Castle Blackmarsh (`0913`) or along the eastern shore. Bjarni dries cod nets by a timber slipway. He openly confirms Rumor 8 is whispered across every oar-bench (`rumor_heard`, never promoted to full fact without witnessing Taldane/Gamla), warns that **Egil Longhair's** raiding sails were sighted past Sheltered Bay (`1406`), and suggests consulting **Tavis** (`1515`) on sea-currents or **Kostbera** (`2707`) before blind sea travel.
  - *Coastal Charters & Resupply:* Ysby's slipway provides skiff charters (`k3_travel` coastal legs), rations restock, and a fortified harbor longhouse rest.

### 2. `1515` Tavis's Shrine to Mannann (`loc.bmv.tavis_shrine`)
- **Source Facts ([RTF L332–333](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L332)):** Shrine to the sea god **Mannann** maintained on the island by **Tavis** (`Clr8`). Holy duty to aid shipwreck survivors. Uses a small single-mast sailing boat to search surrounding waters.
- **Authored Scenes:**
  - *Sanctuary & Survivor Intel:* Wave-washed basalt chapel ringed with bleached whalebone lanterns. Tavis tends half-drowned sailors pulled from Sheltered Bay currents. Talking with Tavis reveals concrete sightings: two Vasan longships drifting at `1406` preparing a **sunrise raid**, and a sheltered shingle cove (`2015`) where ten Vasan guards watch return-voyage casks and salted stores.
  - *Hook Trigger:* Hearing Tavis's verified sighting (or Kostbera's omen, or scouting `2015`) activates `clock.bm.1406.sunrise_raid` (`hook_triggered`, never ticking before discovery).
  - *No-Cleric Parity Service:* Tavis offers Mannann's sea-sanctuary healing/restoration (`Lesser Restoration` / wound tending at fair shrine donation) and limited counter-sea-raider scroll stock (`Daylight`, `Lesser Restoration`, `Revivify`, disclosing SRD 5.2 class-list eligibility upfront).

### 3. `2707` Kostbera's Seeress Hut (`loc.bmv.kostbera_hut`)
- **Source Facts ([RTF L412–413](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L412)):** Deserted island except a single driftwood hut. **Kostbera**, a Vasan seeress, reads omens by building a fire of driftwood and seaweed in exchange for food and supplies.
- **Authored Scenes:**
  - *Provision Trade & Omen Fires:* Wind-scoured spit of grey shingle and stacked oak spars. Offering `2` days of rations (or `20 gp` fresh supplies) prompts Kostbera to burn kelp and salted driftwood. She delivers three distinct, verifiable omens across visits/asks:
    1. **Omen of the Red Tide (`1406`/`2015`):** Ash spirals northeast toward Sheltered Bay — confirming Egil's dawn timetable and exposing the unfortified return-supply cove (`2015`).
    2. **Omen of the Failing Heart (`2704`):** Split oak-ember cracks before dawn — warning that **Chief Kalfvald** of Daretop is failing in strength while his son **Hamdir** sharpens a different loyalty.
    3. **Omen of the Severed Seal (`2505`):** Gold gleams in cold river-stone — pointing back toward the Castle Blackmarsh (`0913`) jeweler rumor around King Ragnar's lost signet ring.

### 4. `2706` Giant-Crab Hunting Island (`loc.bmv.crab_shoals`)
- **Source Facts ([RTF L410–411](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L410)):** Island crawling with **giant crabs** (`3 HD`). Longships from Daretop (`2704`), Castle Taldane (`2505`), Gamla (`2509`), and Ysby (`2411`) hunt them for dangerous sport.
- **Authored Scenes:**
  - *Tidal Reef Trial:* Jagged tidal pools strewn with broken lobster pots and splintered oars. Longship crews from all four Vasan holds anchor offshore watching contenders wade the surge.
  - *Encounter (`encounter.bmv.crab_shoals`):* Exact SRD 5.2 **Giant Crabs** (×4, `3d8` = 3 HD, `Amphibious`, `Claw` + `Grappled` DC 11) led by a massive **Reef Crab Matriarch** (X1 CR 4, `Claw` + `Grappled` DC 14). Players can either fight the pack directly, drive the Matriarch back into deep surf via tactical grappling/ranged discipline (`noncombat/sport parity`), or withdraw cleanly to Ysby's longboat.
  - *Optional Wreck Cache (`cache.bmv.crab_wreck`, Perception DC 14):* Half-buried longship rib-cage holding salvaged coastal armor/arms from past hunters (bounded regional pool, persisted attempt).

### 5. `2015` Vasan Supply Guards (`loc.bmv.supply_cove`)
- **Source Facts ([RTF L365–366](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L365)):** **Ten Vasan Vikings** (`HD 1`) stand guard over supplies for the return voyage of Egil Longhair's fleet (`1406`).
- **Authored Scenes:**
  - *Bounded Picket & Sabotage:* Misty shingle cove stacked with tarred water-barrels, oars, and salted pork casks. Rather than a flat 10-on-party slog, the party faces a bounded picket (`1 Berserker` lookout + `4 Warrior Infantry` with `Pack Tactics`, or `3 Warrior Infantry` if scouted stealthily via K3 approach; remaining pickets hold the inland trail/retreat).
  - *Three Resolution Paths (Shared `reward.bmv.supply_cove` lock):*
    - **Combat Breach:** Defeat or drive off the picket; living guards surrender or flee into the scrub (retaining their personal gear).
    - **Stealth Sabotage / Poisoning or Spoiling Casks:** Succeed on Stealth/Thieves' Tools (`DC 14`) or Athletics cask-staving to ruin water/oars without fighting all guards.
    - **Parley / Bribe / Bluff:** Convince the cold, poorly paid guards that Taldane's coast is already alerted (`Deception`/`Persuasion DC 14`).
  - *Mechanical Impact on `1406`:* Breaking/sabotaging `2015` immediately cuts Egil's raid strength (`compute_egil_raid_modifiers`), extends `clock.bm.1406.sunrise_raid` deadline by `+1,800` rounds per stage, and strips Egil's opening frenzy ambush!

### 6. `1406` Egil Longhair's Raiding Fleet (`loc.bmv.egil_anchorage`)
- **Source Facts ([RTF L324–325](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L324)):** Two Vasan longships drift in the current resting after several days of hard sailing; 75 warriors per ship (`150` total); chief **Egil Longhair** (`Ftr8`); **plans to raid at sunrise**.
- **Authored Scenes:**
  - *Bounded 3-Stage Force (`force.bm.1406.egil_fleet`, never 150 units, never ship-combat engine):*
    - **Stage 1 (`supply_or_signal_sabotage`):** Sabotaging `2015` / relaying coastal warning via Ysby/Tavis.
    - **Stage 2 (`vanguard_outriders`):** Boarding/landing reef skirmish (`encounter.bmv.egil_vanguard` — `1–3 Berserkers` + `0–3 Warrior Infantry` per `compute_egil_raid_modifiers`, or evaded via Stealth/harbor warning).
    - **Stage 3 (`command_tent_strike`):** Flagship deck / leeward gravel bar confrontation with **Egil Longhair** (`Ftr8`, CR 6) + `1–3 Vasan Huscarls`:
      - **Combat Assault** (deadly `92%–99%` TPK if unweakened per `X2_BALANCE_REVIEW.md`, `96%–100%` win once sabotaged & warned).
      - **Honor Holmgang Duel** (single/champion honor challenge yielding at `<= 25%` HP).
      - **Transacted Withdrawal / Truce** (if `2015` supplies are ruined AND coastal beacons/patrols are warned, Egil accepts an oath to steer clear of Ysby/Taldane coasts rather than starve at sea).
    - **Fail-Forward Clock Expiry:** If `clock.bm.1406.sunrise_raid` expires before resolution, Egil strikes the outer fishing steadings at dawn (burning stores, lowering Ysby readiness, then withdrawing seaward — preserving campaign forward playability without dead-ending Slice 2!).

---

## Slice 2 — Vasan Succession Crisis (Levels 8→10)

### 7. `0913` Optional Signet-Ring Hub Inquiry (`CASTLE_BLACKMARSH_SIGNET_HOOK`)
- **Source Facts ([RTF L398](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L398)):** King Ragnar lost his royal signet ring when his finger was cut off in a raid on Castle Blackmarsh; rumor says it sits in a jeweler's shop in Castle Blackmarsh (`0913`).
- **Grill Q2 Adaptation:** Modeled strictly as an additive hub-hook descriptor in `vasan_operations.py` + `INTEGRATION_HANDOFF.md` (zero edits to `0913` files today!). In Phase 1 runtime, inquiring through harbor/jeweler courier (`resolve_signet_ring_inquiry`) recovers `item.bmv.ragnar_signet_ring` via `250 gp` purchase OR Persuasion (`DC 15`) reduced `125 gp` redemption. Completely **optional** — all succession branches resolve cleanly even if never recovered.

### 8. `2505` Castle Taldane & King Ragnar the Ringless (`loc.bmv.taldane_hall`)
- **Source Facts ([RTF L394–399](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L394)):** **King Ragnar the Ringless** (`Ftr9, N`), 200 Vasan men (`Castle Taldene` alias preserved). Grandfather fled Grand Kingdom conquest of Vasa; dreams of reconquest while struggling to survive. Spends days in a drunken stupor beating his dogs.
- **Authored Scenes:**
  - *Mead-Hall & Kennel Court:* Timber-and-fieldstone sea-fort overlooking slate breakers. Guards keep nervous watch outside while Ragnar slumps beside ash-choked hearths surrounded by scarred hounds.
  - *Signet Restoration vs. Confrontation:*
    - Presenting `item.bmv.ragnar_signet_ring` (or proving Egil's threat defeated + rallying his oaths) sobers Ragnar (`ragnar_sober = True`), clears his `ragnar_drunken_stupor` modifier, restores `Indomitable`, and opens royal charter negotiations.
    - Opposing or challenging Ragnar faces a bounded hall guard (`King Ragnar` `Ftr9` + `1–2 Vasan Huscarls`, never 200 men!) OR a formal **Holmgang Duel** (`mode='holmgang'`, yielding at `<= 25%` HP).

### 9. `2704` Daretop Succession & Grain Balance (`loc.bmv.daretop_hall`)
- **Source Facts ([RTF L406–409](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L406)):** Pop 415, Man (Vasan), Align N; Ruler **Chief Kalfvald** (`Ftr8, N`); Resource: Farm. Supplies much of Castle Taldane's food. Kalfvald is aging past his prime, fiercely loyal to Ragnar, and will aid him against Yngvar. Son **Hamdir** (`Ftr7`) does not share his father's loyalties; Kalfvald's death drastically alters the power balance for Ragnar.
- **Authored Scenes:**
  - *Trigger-on-Hook Crisis Clock:* `clock.bm.2704.daretop_succession` stays `dormant` until the party inspects Daretop (or hears Kostbera's second omen). Once active, committed days/rounds advance Kalfvald's failing heart (`stages: kalfvald_faltering -> hamdir_musters_kin -> kalfvald_death`).
  - *Three Deterministic Paths (No Forced Outcome):*
    - **Sustain Kalfvald & Honor Oath:** Tavis's shrine tonic / Cleric Medicine (`DC 14`) / Persuasions stabilize Kalfvald, locking Daretop's grain wagons (`grain_pledge = "taldane"`) for Ragnar.
    - **Back Hamdir's Defection (or Witness Kalfvald's Death):** Side with Hamdir (`grain_pledge = "gamla"` or `"neutral"`), tipping Taldane's food balance away from Ragnar!
    - **Broker Daretop Accord / Duel Hamdir:** Defeat or yield-duel Hamdir (`encounter.bmv.daretop_hamdir`) or negotiate a joint granary-council charter (`grain_pledge = "accord"`), protecting Daretop's 415 farmers from war requisition.

### 10. `2509` Gamla & Chief Yngvar (`loc.bmv.gamla_thingstead`, PDF alias `2508`)
- **Source Facts ([RTF L400–403](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L400)):** Pop 405, Man (Vasan), Align N; Ruler **Chief Yngvar** (`Ftr12, N`); Resource: Farm. Protected by west swamp; prosperous fertile land. Yngvar criticizes Ragnar at every turn and is considering whether to challenge him or raise a rebellion to overthrow him.
- **Authored Scenes:**
  - *Swamp-Dyke Causeway & Thingstead:* Ditch-ringed timber hall raised above prosperous peat-drained barley fields. Yngvar inspects huscarls beneath carved ash pillars, demanding proof of strength or Daretop's alignment.
  - *Multi-Path Reckoning:*
    - **Challenge / Holmgang (`mode='holmgang'`):** Face Yngvar (`Ftr12`, CR 9 — `170 HP`, `AC 18`, 3× Greataxe `+9`) in formal circle combat stopping on honorable yield at `<= 42 HP` (or lethal duel if betrayed/pressed).
    - **Bounded Rebellion Skirmish (`encounter.bmv.gamla_yngvar`):** If Daretop grain was cut or party strikes Gamla directly, bounded Thingstead clash (`Yngvar` + `1` Huscarl with Daretop isolated vs `2 Huscarls + 1 Berserker` unprepared).
    - **Thingstead Pact / Alliance (`yngvar_diplomatic_pact`):** Present Egil's defeat / Daretop's alignment to steer Yngvar either into open rebellion backing his crown claim OR into a joint Thingstead council checking Ragnar's powers!

### 11. Neutral Thingstead Council & Four Persistent Endings (`loc.bmv.thingstead_council`)
Every succession route resolves atomically into durable campaign facts (`VasansSuccessionOutcome`):
1. **`ragnar_retained`:** Ragnar keeps Castle Taldane's crown (with or without signet ring; stronger if `ragnar_sober` & Daretop grain pledged); Yngvar submits, withdraws to Gamla, or falls in battle.
2. **`yngvar_ascendant`:** Chief Yngvar claims Castle Taldane (by holmgang victory, Daretop-backed rebellion, or Ragnar's abdication/death); Ragnar yields crown or falls.
3. **`daretop_accord`:** Hamdir, Chief Bjarni (`2411`), and sober/yielded principals bind a Vasan Thingstead Compact splitting grain tribute, naval watch, and royal council seats — ending civil war with both Ragnar and Yngvar alive.
4. **`contested_standoff`:** The party leaves succession unsettled after completing coastal defense (`1406`) or withdrawing from Gamla/Taldane, persisting exact NPC deaths/allegiances for later Blackmarsh arcs.

---

Blackmarsh setting credit: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0 ([SOURCE_REVIEW.md](../SOURCE_REVIEW.md)).

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
