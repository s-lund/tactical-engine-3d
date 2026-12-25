# Blackmarsh — Vasan Succession & Coastal Conflict: Grill Decisions (Phase 1)

Date: 11 December 2026

Worktree / Branch: `c:\Users\big10\projects\tactical-engine-vasan` (`feat/blackmarsh-vasan`)

Status: **User-Approved Lock** — governs all Phase 1 creatures, X2 balance probes, manuscript, contracts, reviewed text catalogs, standalone runtime operations, fixtures, and art specs.

---

## Approved Decisions

| # | Topic | Approved Option | Key Mechanical & Narrative Consequences |
| --- | --- | --- | --- |
| **Q1** | **Phase 1 Slice Scope** | **Both Slice 1 & Slice 2 in Phase 1 with Snapshot Continuity** | **Slice 1 ("Coastal Raider Crisis & Omens", L6→L8):** `2411` Ysby, `1515` Tavis's Shrine to Mannann, `2707` Kostbera's Seeress Hut, `2706` Giant-Crab Hunting Island, `2015` Vasan Supply Guards, and `1406` Egil Longhair's Raiding Fleet. **Slice 2 ("Vasan Succession Crisis", L8→L10):** `2505` Castle Taldane, `2509` Gamla (`blackmarsh.hex.2509`), and `2704` Daretop, linked via `VasanSlice2Session.from_slice1_snapshot()` preserving persistent NPC fates, standing, clocks, supplies, and spent resources. |
| **Q2** | **King Ragnar's Signet Ring (`2505`, RTF L398)** | **True Optional Lead via Additive `0913` Hub-Hook Descriptor** | Ragnar's severed royal signet ring genuinely sits in a Castle Blackmarsh (`0913`) jeweler's shop. Modeled in Phase 1 as an additive hub-hook descriptor in `vasan_operations.py` + `INTEGRATION_HANDOFF.md` with **zero edits to `0913` files today** (and standalone test support for the `0913` jeweler purchase/persuasion check). Returning the ring snaps Ragnar out of his drunken stupor (`ragnar_sober = True`), strengthens Taldane morale & diplomatic leverage, and shifts his duel/command resolve — while every succession outcome remains fully solvable without recovering the ring. |
| **Q3** | **Succession & Duel / Rebellion Resolution (`2505`/`2509`/`2704`)** | **Multi-Path Deterministic Resolution (No Forced Winner)** | Four durable outcomes with zero forced winner: (1) **Ragnar Retained**, (2) **Yngvar Ascendant**, (3) **Daretop / Ysby Thingstead Accord** (sparing both rulers via Hamdir + Bjarni settlement), or (4) **Contested Standoff**. Supports **Honor Holmgang** duels (non-lethal yield at threshold preserving NPCs unless party presses to lethal finish), bounded 3-stage clashes (never 200-troop spawns), explicit `dormant` trigger-on-hook Daretop succession clock (`clock.bm.2704.daretop_succession`), and persistent `Kalfvald` alive/dead + `Hamdir` allegiance + grain-supply states. |
| **Q4** | **XP Budget, Level Band & Entry Charter (`L6–L10`)** | **Full L6→L10 Progression (`200,000` Party XP Total) & Optional Entry** | Per SRD 5.2 p. 23 (`engine-backend/adventure/progression.py`), Slice 1 budgets **80,000 party XP** (`20,000/hero`, carrying L6 [14k] → L8 [34k]) and Slice 2 budgets **120,000 party XP** (`30,000/hero`, carrying L8 [34k] → L10 [64k]), totaling **200,000 party XP** across full routes. Noncombat routes (supply sabotage, parley, holmgang yield, omen investigation, Thingstead accord) keep strict XP parity with combat. Entry is strictly optional from Castle Blackmarsh (`0913`) harbor charter or Ysby (`2411`) with zero prerequisite gates on Borders, Atacyl's Legacy, or Botanical Dwellings. |

---

## Non-Negotiable Locks Preserved

- **Canonical Names & Keys (`SOURCE_REVIEW.md`):** `Castle Taldane` (`2505`, alias `Castle Taldene`) and `blackmarsh.hex.2509` (`Gamla`, alias `2508`). `blackmarsh.rumor.08` remains `canonical_truth = "true"`.
- **No Ship-to-Ship Naval Combat & No Giant-Army Spawns:** Authored coastal legs (`k3_travel`), `2015` supply sabotage, warning/interception, parley/holmgang, and bounded 3-stage skirmishes replace 150-raider / 200-garrison swarms.
- **Trigger-on-Hook Clocks:** `clock.bm.1406.sunrise_raid` and `clock.bm.2704.daretop_succession` stay `dormant` until discovered/triggered and tick strictly on committed rounds.
- **Exact SRD 5.2 Stats (No Downscaling):** `Chief Yngvar` (`Ftr12`) and `King Ragnar` (`Ftr9`) keep full high-tier martial danger; reconnaissance, diplomacy, yield-duels, and withdrawal provide real counterplay.
- **100% Parallel Isolation:** Zero edits to `map-visualizer/**`, `assets_index.json`, `map-visualizer/public/**`, root/campaign `PLAN.md`, shared `campaign_*.py` / `district*.py` / `models.py` / `k1_factions.py` / `k3_travel.py`, or any Borders/Legacy/Raven/historical frozen files.

---

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; CC BY 4.0 ([SOURCE_REVIEW.md](../SOURCE_REVIEW.md)).

Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
