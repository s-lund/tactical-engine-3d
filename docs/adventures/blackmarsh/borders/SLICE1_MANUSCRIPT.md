# Blackmarsh Borders Slice 1 — Northern Watch & Trolls (Manuscript)

Status: **Reviewed Authoring Manuscript v1** (10 December 2026).
Canonical runtime prose lives in [`content/text/blackmarsh_borders.yaml`](../../../../content/text/blackmarsh_borders.yaml); this document provides source provenance, scene structure, and explicit separation of source facts from authored additions.

Source authority: *Blackmarsh* by **Robert S. Conley** (2011, CC BY 4.0), [`Blackmarsh_Ver_11.rtf.txt`](../intake/extracted/Blackmarsh_Ver_11.rtf.txt), governed by [`SOURCE_REVIEW.md`](../SOURCE_REVIEW.md).
Rules authority: `rules/SRD_CC_v5.2.pdf` (CC-BY-4.0; see [`NOTICE`](../../../../NOTICE)).

---

## Source Facts vs. Authored Additions

| Element | Source Anchor | Authored Addition (Labeled) |
| --- | --- | --- |
| **Blackoak Castle (`0407`)** — High Captain Sinerian (`Ftr4/Mu6, L, Elf`), 170 multiracial Rangers, Silvanus clerics, practical magic school, founded by Geran Blackoak, allied with Temple of Thor, foe of Brotherhood of the Raven, Rumor 9 (T: recruiting) | RTF L170–179, L135 | Bounded three-node castle layout (`blackoak_gate`, `blackoak_hall`, `blackoak_stores`), Quartermaster **Doran**, ration/fire-oil restock service with K1 standing discount, and Sinerian's Muncaester caravan commission (`quest.bmb1.caravan_smoke`). |
| **Ruined Caravan (`0702`)** — Six trolls (`HD 6, Regen`) feasting on corpses from a slain merchant caravan from **Muncaester** (`1305`), cooking smoke visible from **2 miles away** | RTF L204–205; `SOURCE_REVIEW.md` L68 | Three-node staged site (`caravan_ridge` 2 miles out, `caravan_wagons`, `caravan_hollow`), K3 distant-smoke scouting approach, bounded 2-troll pack staging (avoiding a blind 6-troll TPK pile), recoverable **Muncaester Trade Ledger & Seal**, and optional hidden strongbox cache. |
| **Fishing Island (`0912`)** — 100 fishermen granted the island by Castle Blackmarsh lords in exchange for watching against Vasan raiders; 20' wooden tower at south end relays fire signals to Castle Blackmarsh (`0913`) | RTF L218–219 | Bounded two-node site (`fishing_dock`, `signal_tower`), Watch-Captain **Halvor**, 5 gp coastal charter from `0913`, hook-triggered raider-sighting clock (`clock.bm.0912.raider_watch`), beacon ignition/relay verification (`signal.bm.0912.south_tower`), and bounded 5-enemy raider vanguard (`encounter.bmb1.shore_scouts`). |
| **Inuacus Keep (`1113`)** — Castle Blackmarsh outpost protecting farms against Black Marshes monsters and Jorvik Atacyl-loyalists; **Sir Causari** (`Ftr10, L`) & 50 men; political faction seeking return of human rule; **Rumor 10 (F)** (*gathering forces to overthrow elves*) is FALSE | RTF L288–290, L136; `SOURCE_REVIEW.md` L71 | Bounded two-node site (`inuacus_gate`, `inuacus_hall`), inspectable garrison patrol muster board, explicit Rumor 10 refutation & lawful-advocacy verification (`fact.bm.1113.causari_lawful_advocacy`), and three-stance K1 witness report (`truthful` / `slanted` / `omitted`). Absent `1213` *Ruins of Ramat* is excluded. |

---

## Scene Flow & Text Asset Mapping

### 1. Fishing Island (`0912`) — Coastal Watch & Signal Relay
- **Landing (`loc.bmb1.fishing_dock`):** `bmb1.fishing_dock.description`. Watch-Captain Halvor (`actor.bmb1.halvor`) explains the island's compact with Castle Blackmarsh (`bmb1.halvor.intro`), offers the south-headland watch check (`bmb1.halvor.offer`), and warns that longship sails spotted off the bar mean lighting the pyre fast (`bmb1.halvor.watch_active`).
- **South Headland Signal Tower (`loc.bmb1.signal_tower`):** `bmb1.signal_tower.description` (unlit) / `bmb1.signal_tower.relayed` (after `signal.bm.0912.south_tower` relays to `0913` & `1113`). Lighting the beacon starts the 30-round (3-minute) relay; confronting or deterring the shore scouts (`encounter.bmb1.shore_scouts`: 1 Warrior Veteran, 2 Scouts, 2 Bandits) secures the headland (`bmb1.halvor.settled_full` / `bmb1.halvor.settled_relayed`).

### 2. Inuacus Keep (`1113`) — Sir Causari & Rumor 10
- **Gatehouse (`loc.bmb1.inuacus_gate`):** `bmb1.inuacus_gate.description`. Garrison muster tallies (`bmb1.document.inuacus_muster`) list border patrols along the marsh fringe and Jorvik road — zero siege stores, zero mercenaries, zero coup preparations.
- **Audience Hall (`loc.bmb1.inuacus_hall`):** `bmb1.inuacus_hall.description`. Sir Causari (`actor.bmb1.causari`) greets travelers with stiff soldierly candor (`bmb1.causari.intro`). When asked about **Rumor 10** (`bmb1.causari.rumor10`), he states plainly that he speaks openly in council for restoring human governance in Castle Blackmarsh, despises Jorvik's treacherous tribute-dodgers, and keeps his oath to hold the southern border (`fact.bm.1113.causari_lawful_advocacy`, refuting `rumor.bm.10`).
- **Witness Report Choice:** At Blackoak (`0407`) or Castle Blackmarsh dispatch, the party may file a **truthful** witness report (boosting both `faction.bm.inuacus` and `faction.bm.greywood_court`), a **slanted** anti-Causari report (pleasing suspicious courtiers while angering Inuacus), or **omit** the political rumor altogether.

### 3. Blackoak Castle (`0407`) — Rangers HQ & High Captain Sinerian
- **Courtyard (`loc.bmb1.blackoak_gate`):** `bmb1.blackoak_gate.description`. Fortified safe rest; overland roads east to Castle Blackmarsh (`0913`) and northeast to the Muncaester road (`0702`).
- **High Captain's Hall (`loc.bmb1.blackoak_hall`):** `bmb1.blackoak_hall.description`. High Captain Sinerian (`actor.bmb1.sinerian`) confirms the Rangers are recruiting (`rumor.bm.09`, true; `bmb1.sinerian.intro`), commissions an expedition to investigate cooking smoke reported along the northern Muncaester road (`bmb1.sinerian.offer`), and warns that fire or acid is mandatory against trolls (`bmb1.sinerian.troll_warning`). At `cordial` or `allied` standing with `faction.bm.rangers`, Sinerian provides trail scouting notes granting automatic ridge advantage (`bmb1.sinerian.ranger_intel`).
- **Ranger Stores & Silvanus Shrine (`loc.bmb1.blackoak_stores`):** `bmb1.blackoak_stores.description`. Quartermaster Doran (`actor.bmb1.doran`) sells trail rations, water, oil flasks, and torches at K1-standing-adjusted gp prices (`bmb1.doran.welcome`) and points wounded travelers to the Clerics of Silvanus for plain rest and tending.

### 4. Ruined Muncaester Caravan (`0702`) — Staged Troll Encounters
- **Smoke-Watched Ridge (`loc.bmb1.caravan_ridge`):** `bmb1.caravan_ridge.description`. Two miles out, black greasy smoke rises over splintered wagons (`fact.bm.0702.troll_smoke`). Supports K3 wilderness camping (`Tiny Hut`, `Alarm`, `Goodberry`, `Create Food & Water`), a DC 14 Stealth/Survival scout check (`bmb1.caravan.scout_success` / `bmb1.caravan.scout_fail`), oil/fire preparation, or clean withdrawal back to Blackoak.
- **Smashed Muncaester Wagons (`loc.bmb1.caravan_wagons`):** `bmb1.caravan_wagons.description` / `bmb1.caravan_wagons.cleared`. Two gorging **Trolls** (`encounter.bmb1.troll_wagon_pack`, SRD 5.2 p. 330) guard the broken carts. Clearing them exposes the **Muncaester Trade Ledger & Seal** (`bmb1.document.muncaester_ledger`) and permits a persisted DC 14 Perception check for the hidden wagon-bed strongbox (`cache.bmb1.caravan_strongbox`).
- **Carrion Hollow (`loc.bmb1.caravan_hollow`):** `bmb1.caravan_hollow.description` / `bmb1.caravan_hollow.cleared`. Remaining four trolls split into two bounded encounters: **2 Perimeter Prowlers** (`encounter.bmb1.troll_prowlers`) and **2 Carrion-Pit Trolls** (`encounter.bmb1.troll_carrion_pair`). After slaying the Wagon Pack and setting pitch/oil fires around the pit, a party may also choose to **drive off the remaining trolls** (`driven_off` resolution) instead of fighting the third pair directly.
