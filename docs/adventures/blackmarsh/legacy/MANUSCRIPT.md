# Blackmarsh: Atacyl's Legacy (Slice 1) — Adapted Manuscript, Version 1

Status: **Reviewed Phase 1 Authoring Input** (Slice 1: `0918` Darkheart's Conclave + `1214` Atacyl's Surviving Coven; deeper undercastle beneath `0913` stays Slice 2).  
Date: 10 December 2026  
Worktree / Branch: `../tactical-engine-legacy` (`feat/blackmarsh-legacy`)  
Companions: [CONTRACTS.md](CONTRACTS.md) · [X2_BALANCE_REVIEW.md](X2_BALANCE_REVIEW.md) · [GRILL_DECISIONS.md](GRILL_DECISIONS.md) · [Editorial Review](../../../writing/blackmarsh-legacy.md) · [Text Catalog](../../../../content/text/blackmarsh_legacy.yaml)

---

## Authority, Source Facts & Strict Locks

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; supplied Blackmarsh manuscript (`Blackmarsh_Ver_11.rtf`, SHA-256 `852316ea8141f6f935ea3fba168fcffb3d544ee7b229874a3afb9c3e84274d5b`), licensed under Creative Commons Attribution 4.0 International (CC BY 4.0). All specific bluff interiors, marsh-island shrine details, NPC dialogues, tactical encounters, rewards, and Elder Maren Vael are **reviewed authored additions**, clearly distinguished from extracted source facts.

| Source Anchor | Literal Source Fact | Authored Constraint |
| --- | --- | --- |
| `0918` ([RTF L274–275](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L274)) | Bright Empire wizards' conclave ruins on a bluff overlooking a lake; now held by Sir Autse Darkheart (legacy `Ftr12`, transformed into a wraith, Atacyl's former second-in-command) leading skeletons, zombies, wights, and lesser wraiths. | Five linked bluff locales (sunlit Bluff Overlook, Shattered Gatehouse, Collapsed Scriptorium, Guard Barracks, Darkheart's War-Sanctum); exact SRD 5.2 undead + Q2-approved CR 8 Darkheart commander. |
| `1214` ([RTF L294–295](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L294)) | Marsh island held by a coven of warlocks established a century ago; survivors fled here with Atacyl's body and oversaw his vampire resurrection; Atacyl slaughtered half the coven before fleeing into the bogs; only a few aging members remain. | Two marsh-island locales (Reed Landing, Elders' Stone Sanctuary); Elder Maren Vael (`coven_warlock`) and two aging attendants (`cultist_fanatic`). Wary, non-hostile by default; offers anti-Darkheart pact & countermeasures OR optional hostile conflict. |
| `Rumor 13` ([RTF L139](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L139)) | *"Actayl Oathbinder survived the clearing of the lighthouse and is now in Jorvik raising an army (F)."* | **STRICT LOCK: Stays FALSE.** Both Elder Maren's eyewitness testimony and Darkheart's recovered campaign orders confirm Atacyl was destroyed forty years ago. Neither 0918 nor 1214 ever hints that Atacyl survived or returned. |
| `0913` ([RTF L228–237](../intake/extracted/Blackmarsh_Ver_11.rtf.txt#L228)) | Atacyl's lower castle levels remain partially unexplored; the mind-control helmet is only a rumor. | **Slice 2 Deferred.** Darkheart's sanctum yields a ciphered tally referencing a sealed lower archive beneath Castle Blackmarsh beyond the lower works. Slice 1 never opens Slice 2 and never confirms the rumored helmet. |

---

## 1. The Commission & Countermeasure Supplies (Castle Blackmarsh `0913`)

At the **Temple of Thor** (`loc.bm.temple`), **Mara Venn** (`actor.bm.mara`) brings word of marsh-trappers driven off the southern lake bluffs (`0918`) by cold mist and walking dead wearing corroded Bright Empire mail. She also relays talk in town claiming Atacyl Oathbinder escaped the lighthouse forty years ago and gathers troops in Jorvik — and makes clear she treats that as dangerous tavern rumor until proven otherwise.

- **Commission (`quest.bml.conclave`):** Scout the ruined bluff conclave at `0918`, assess what commands the dead there, and — if the party is equipped and ready — break Sir Autse Darkheart's hold over the ruins.
  - **Full Purge & Survey:** **450 gp** and **4,000 party XP** upon clearing Darkheart's sanctum and reporting back.
  - **Partial Reconnaissance Report:** **150 gp** and **1,500 party XP** for inspecting the Bluff Overlook and at least one interior ruin (or returning with the 1214 Coven's eyewitness intelligence) without forcing a confrontation with Darkheart. Designed specifically so an **L5 party earned after Botanical Dwellings (`0814`)** can scout, learn the threat, withdraw safely, and return at L6–7!
  - **Explicit L5 Caution:** If any living hero is below level 6, Mara warns plainly that Wraiths drain a creature's Hit Point maximum on hit with no saving throw, that reaching maximum 0 kills outright, and that the party should scout the bluff, seek sunlight and wards, and never hesitate to withdraw.
- **Temple Counter-Undead Supply & Restoration (`loc.bm.temple`):** Ensures **no-Cleric parties** have reliable access to preparation and recovery:
  - Paid **Temple Greater Restoration Ritual**: **120 gp per hero** (clears all `hp_max_reduction` immediately; requires no Cleric in the party).
  - Curated one-time/limited stock scrolls (sold under strict SRD 5.2 class-list rules, disclosed upfront): `Spell Scroll (Daylight)` (**150 gp**; Cleric/Druid/Paladin/Ranger/Sorcerer), `Spell Scroll (Death Ward)` (**300 gp**; Cleric/Paladin), `Spell Scroll (Aura of Life)` (**350 gp**; Cleric/Paladin), `Spell Scroll (Greater Restoration)` (**400 gp**; Bard/Cleric/Druid/Paladin/Ranger), `Spell Scroll (Sunbeam)` (**500 gp**; Cleric/Druid/Sorcerer/Wizard — Wizard-legal sunlight!).
- **Warden Ilvaren Sael (`loc.bmu.gate`):** Confirms from castle archives that `0918` was a Bright Empire wizards' conclave south of the marshes and that a remnant warlock coven fled to an eastern marsh island (`1214`) a century ago. Offers **120 gp + 1,200 party XP** for intact Bright Empire conclave ledgers (`item.bml.conclave_ledger`) and **180 gp + 1,600 party XP** for Darkheart's campaign seal and orders (`item.bml.darkheart_orders`). Also notes that Ranger scouts from Blackoak (`0407`) have requested word if the bluff threat is broken (clean K1/K3 handoff hook).

---

## 2. Site 1: Sir Autse Darkheart's Conclave (`blackmarsh.hex.0918`)

Travel from Castle Blackmarsh Gate to the southern lake bluff (`loc.bml.bluff_overlook`) takes **3 hours (`1,800` rounds)** along the dry marsh margin ridge; return takes the same. No Long Rest is permitted anywhere on the bluff or inside the ruins.

### 2.1 Bluff Overlook (`loc.bml.bluff_overlook`) — Safe Retreat & Short-Rest Boundary
A wind-scoured limestone ledge overlooking dark lake water in full **exterior daylight**. Broken columns mark the conclave's old approach stair.
- **Safe Boundary:** Conclave undead suffer `Sunlight Sensitivity` and never pursue onto the open bluff. Parties may **Short Rest** here (once between sorties or as normal Hit Dice allow), chart the outer approach (`observation.bml.bluff_overlook`), and retreat back to Castle Blackmarsh for a **Long Rest** at any quiet moment.

### 2.2 Shattered Gatehouse & Courtyard (`loc.bml.gatehouse`) — Outer Watch (`1,200 XP`)
Collapsed vaulting leaves pale daylight shafts broken by deep shadowed arches. A Wight watch-captain commands four Skeletons, two Zombies, and a lurking Specter beneath the portcullis archway (`encounter.bml.gatehouse`).
- **Pre-Combat Warning:** Explicitly warns of Wight CON-save Life Drain, Specter on-hit Life Drain, and death at Hit Point maximum 0; free withdrawal to `loc.bml.bluff_overlook`.
- **Tactical Sun-Shutter:** A jammed bronze storm-grate above the portcullis (`shutter.bml.gatehouse`) can be wrenched open before or during approach (DC 13 STR Athletics or Thieves' Tools), flooding the courtyard with natural daylight and imposing `Sunlight Sensitivity` Disadvantage on the Wight and Specter.

### 2.3 Collapsed Cloister & Scriptorium (`loc.bml.scriptorium`) — Wraith Outpost (`2,300 XP`)
Stone lecterns and slate-lined scroll racks survive under a cracked ribbed roof. A **CR 5 Wraith** prowls the shadowed colonnade with two Specters and two Skeletons (`encounter.bml.scriptorium`).
- **Pre-Combat Warning:** Explicitly discloses exact SRD 5.2 Wraith traits — `4d8 + 3` Necrotic **Life Drain with no save**, `Incorporeal Movement`, **`Create Specter`** (can raise a slain Humanoid within 10 ft within 1 minute), and **`Sunlight Sensitivity`**.
- **Tactical Sun-Shutter (`shutter.bml.scriptorium`):** Corroded skylight counterweights along the gallery wall can be tripped (DC 14 Athletics or Thieves' Tools, or automatic insight if `fact.bml.coven_intel` is held!) to drop the roof shutter and pour daylight across the floor.
- **Rewards:** **Bright Empire Conclave Ledger** (`item.bml.conclave_ledger`, delivers to Warden Ilvaren) on the intact lectern, plus an optional Perception DC 14 hidden reliquary niche (`cache.bml.scriptorium`) holding `140 gp`, one `Potion of Greater Healing`, and a regional party-fitted weapon/armor upgrade from the Bright Empire armory pool.

### 2.4 Guard Barracks / Banner Hall (`loc.bml.barracks`) — Honor Guard (`3,200 XP`)
Rotted wool standards hang beside iron weapon racks before the bronze-bound sanctum doors. **Two Wights and one Wraith** hold formation across the hall (`encounter.bml.barracks`).
- Clearing the barracks opens the sanctum doors and lets the party withdraw cleanly back to the Bluff Overlook (or Castle Blackmarsh!) to rest and prepare before facing Darkheart himself.

### 2.5 Sir Autse Darkheart's War-Sanctum (`loc.bml.sanctum`) — Commander Confrontation (`5,000 XP`)
A domed Bright Empire tactical chamber whose marble floor bears a carved relief of the Smoking Bay. **Sir Autse Darkheart** (`actor.bml.darkheart`, X1 CR 8 Wraith Martial Commander) hovers behind a stone war-table flanked by one Wight lieutenant and two Specters (`encounter.bml.darkheart`).
- **Pre-Combat Parley Beat (Non-Peaceful Challenge):** Darkheart speaks in a cold, clipped military cadence before combat begins. He scorns the town's tavern tales: *"Atacyl burned in that lighthouse forty years ago. I hold this ridge by my own steel and oath, not a dead master's ghost."* (Directly reinforces that **Rumor 13 is FALSE**!)
- **Tactical Oculus Shutter (`shutter.bml.sanctum`):** A rusted chain-winch beside the threshold unlocks the domed ceiling oculus (DC 15 STR Athletics or Thieves' Tools, lowered to DC 12 with `fact.bml.coven_intel`), letting daylight spill down onto the marble table and penalizing Darkheart, his Wight, and his Specters via `Sunlight Sensitivity`.
- **Rewards after Victory:**
  - **Darkheart's Campaign Seal & Command Orders** (`item.bml.darkheart_orders`): written over four decades of bitter isolation; conclusively refutes Rumor 13 AND includes a ciphered supply tally pointing to a sealed deep archive beneath Castle Blackmarsh (`0913`) beyond the lower works (**Slice 2 hook only** — never opens Slice 2, never mentions or confirms any mind-control helmet).
  - **Conclave War-Chest** (`cache.bml.sanctum`): `360 gp`, silvered/masterwork martial reliquary piece from the bounded regional pool, and `Spell Scroll (Greater Restoration)`.

---

## 3. Site 2: Atacyl's Surviving Coven (`blackmarsh.hex.1214`)

Accessible via an authored marsh-skiff passage from Castle Blackmarsh Harbor (`1,200` rounds / 2 hours each way, **20 gp** round-trip charter or free once Mara/Ilvaren issue the commission pass).

### 3.1 Reed Landing (`loc.bml.coven_landing`)
A narrow timber jetty half-sunk in black marsh water, hung with pale bone-and-willow ward chimes. Safe return to Castle Blackmarsh outside combat.

### 3.2 Elders' Stone Sanctuary (`loc.bml.coven_shrine`)
Three weathered figures keep watch beneath a turf-roofed stone hall: **Elder Maren Vael** (`actor.bml.maren`, X1 CR 4 Aging Coven Warlock) and two surviving peers, **Corvin** and **Selene** (`cultist_fanatic`). They are old, tired, and wary — **not immediately hostile**.

- **Branch A — Parley & Anti-Darkheart Pact (`quest.bml.coven` → `allied`, `2,000 party XP`):**
  - Maren speaks plainly when asked about Atacyl: a century ago, a handful of fleeing mages carried Atacyl's corpse here and raised him as a vampire. He woke mad, butchered half their circle before vanishing into the bogs, and was finally destroyed forty years ago when adventurers cleared the Lanis lighthouse. *"Anyone telling you he sits in Jorvik raising banners is selling fear to fools."*
  - Darkheart's wraiths have begun creeping closer across the southern lakes. If the party agrees to break Darkheart at `0918` (no slaughter of the Coven required), Maren seals a pragmatic truce:
    1. Grants **`fact.bml.coven_intel`**: exact tactical warning on Wraith no-save Life Drain, `Create Specter`, `Sunlight Sensitivity`, and the corroded ceiling shutter chains in `0918`'s Scriptorium and Sanctum (lowering the Sanctum winch DC from 15 to 12!).
    2. Grants **Elder Maren's Marsh-Ward Charm** (`item.bml.coven_ward_charm` / `fact.bml.coven_ward_boon`): a once-only single-encounter necrotic-ward blessing usable during the `0918` assault (prevents Hit Point maximum reduction like `Aura of Life` for the sanctum fight — explicitly engineered so **no-Cleric / no-Paladin parties** have a fair, earned diplomatic path to zero-drain survival!).
    3. Unlocks **Coven Marsh Restoration** (`60 gp` paid `Greater Restoration` ritual on the island) and **2,000 party XP** (`reward.bml.coven_parley`, mutually exclusive with hostile kill XP).
- **Branch B — Hostile Conflict (`encounter.bml.coven_shrine`, `2,000 SRD XP`):**
  - If the party chooses to attack the surviving Coven elders, combat engages against Maren (`coven_warlock`, 1,100 XP) + Corvin & Selene (`2 × cultist_fanatic`, 900 XP = **2,000 XP**, exact parity with peaceful parley; `reward.bml.coven_parley` permanently locked).
  - Victory yields the elders' **Marsh Ward Chest** (`180 gp`, `Spell Scroll (Daylight)`, `Spell Scroll (Greater Restoration)`, and Maren's chronicle confirming Atacyl's destruction), while permanently losing Coven Marsh Restoration and the Marsh-Ward Charm.

---

## 4. Attribution

Blackmarsh text and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; supplied Blackmarsh manuscript, licensed under Creative Commons Attribution 4.0 International (CC BY 4.0).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
