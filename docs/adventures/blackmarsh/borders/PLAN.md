# Blackmarsh — Rangers & Disputed Borders (L5–7) — Integration & Arc Plan

Status: **Phase 2 Sequential Integration Complete on `master` (11 December 2026)** — merged from `feat/blackmarsh-borders` (`0f9ce8b1` → merge `29c69232`, integration `c2c0ee3e`).
Author / reviewer: Antigravity primary agent (same-agent planning, implementation, visual QA, and verification; independent semantic/X2 review remains open).

> **Integration Status:** Phase 1 isolated build in `../tactical-engine-borders` is merged cleanly onto `master` with **Schema-13** K1/K3 persistence, live `/borders/slice1/*` + `/borders/slice2/*` FastAPI routes, **Troll** (Check B/C visually verified), **5 Borders NPC portraits**, and **all 8 Slice 1 + Slice 2 scene/map paintings** indexed and synced into `map-visualizer/public/assets/`. See §10 below for the exact **Done vs. Missing** checklist.

---

## 1. Scope and Baseline

- **Source authority & license:**
  - Setting text & maps: *Blackmarsh* by **Robert S. Conley** (copyright 2011, CC BY 4.0), primary extracted text [`docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt`](../intake/extracted/Blackmarsh_Ver_11.rtf.txt), governed by [`SOURCE_REVIEW.md`](../SOURCE_REVIEW.md) and [`SOURCE_COVERAGE.md`](../SOURCE_COVERAGE.md). Originals under `story/Blackmarsh/` are preserved unchanged.
  - Rules authority: **only** `rules/SRD_CC_v5.2.pdf` (CC-BY-4.0; verbatim attribution preserved in [`NOTICE`](../../../../NOTICE)). No SRD 5.1, SRD 5.2.1, or unlicensed material is used.
- **Integration mode & save compatibility:**
  - Connected **optional** Blackmarsh campaign arc (per [`BM24_RECONCILIATION.md`](../BM24_RECONCILIATION.md#campaign-arc-and-level-outline)), continuing from Castle Blackmarsh (`0913`) alongside — never mandating completion of — **Botanical Dwellings (`0814`)** or **Atacyl's Legacy (`0918`/`1214`)**.
  - Introduces reusable **K1** (factions, standing, epistemic knowledge/rumor separation, witness reporting) and **K3** (regional overland/coastal travel, supplies, signal relays, away-time clocks, wilderness camping/interrupts, travel-derived approach) primitives designed for **Campaign Record Schema 13** (`record-v12-to-v13`), preserving full compatibility with Schema 1–12 saves and legacy Mill/Hollowbeck sessions.
- **Intended party, entry levels & progression:**
  - Target band: **Levels 5–7** (earned play continuing after `0814` or concurrent with `0918`).
  - L1–L12 progression across all 12 SRD classes & 9 species plus L0–L6 spells and Spell Scrolls is **already shipped** (`adventure/progression.py`, `srd/c5_*`, `adventure/district_w4.py`). No new character levels are invented.
  - SRD 5.2 XP thresholds (`rules/SRD_CC_v5.2.pdf` p. 23):
    - L5: **6,500 XP/hero** (26,000 party XP for 4 heroes)
    - L6: **14,000 XP/hero** (+7,500/hero = **+30,000 party XP** from L5 floor)
    - L7: **23,000 XP/hero** (+9,000/hero = **+36,000 party XP** from L6 floor)
  - Supports arbitrary legal 1–4 hero parties (never assumes only the diagnostic quartet or a Wizard); reward pools and camp/utility interactions work with or without specific classes/spells.
- **Explicit exclusions (preserved from `SOURCE_REVIEW.md`):**
  - *The Ruins of Ramat* (`1213`) is an absent external module — **do not** reconstruct it or invent its dungeon.
  - Rumor 10 (Sir Causari gathering forces to overthrow the elves) and Rumor 13 (Atacyl Oathbinder alive in Jorvik raising an army) remain **strictly false**.
  - Large forces (115 brigands at `0107`, 170 Rangers at `0407`, 100 fishers at `0912`, 50 men at `1113`) are **never** flattened into giant tactical combats.
  - Free-hex overland movement, ship-to-ship naval combat, and global sandbox AI simulation remain outside this bounded arc.

---

## 2. All Seven Border Locales: Source Facts vs. Authored Additions

Every locale entry below separates verbatim source facts (anchored to `Blackmarsh_Ver_11.rtf.txt`) from necessary authored game adaptations.

| Hex / Source Key | RTF Anchor | Source Facts (Locked) | Authored Additions (Labeled Adaptation) | Key Dependencies |
| --- | --- | --- | --- | --- |
| **`0407` Blackoak Castle & Blackmarsh Rangers** (`blackmarsh.hex.0407`) | L170–179; Rumor 9 (L135, T) | Ranger HQ founded 15 centuries ago by Geran Blackoak to preserve inter-racial peace & fight monsters. High Captain **Sinerian** (`Ftr4/Mu6, L, Elf`, leader >100 yr); 50 elves, 60 men, 40 dwarves, 20 halflings. Training ground, workshops/stores, biannual captain meetings, Clerics of Silvanus (aid/support), practical magic school. Mortal enemy: Brotherhood of the Raven (`1807`); ally: Temple of Thor (`0913`). Threats: Vasan raids, Grand Kingdom expansion, Rurasin north. | Bounded playable castle nodes (Gatehouse & Ward, Captain's Hall, Ranger Stores/Silvanus Shrine). Authored quartermaster/re-supply services, recruit/envoy commission board, witness debriefing with Sinerian, and optional Ranger scout accompaniment flags (no 170-unit roster). | K1 (`faction.bm.rangers`), K3 overland route from `0913` / `0912`, camp/supply restock |
| **`0107` Sigrun's Brigand March on Blackoak** (`blackmarsh.hex.0107`) | L152–153 | Brigand band bent on vengeance against the Rangers, marching east toward Blackoak Castle (`0407`, 3 hexes / ~15 mi). Led by **Sigrun the Boneless** (`Ftr9`), 2 captains (`Ftr6, 5`), 3 lieutenants (`Ftr4`), and **115 brigands**. | Bounded tactical abstraction of the 115-brigand column into discrete, solvable interventions: (a) scout/interdict vanguard outriders, (b) raid/sabotage supply wagons or signal Blackoak early, (c) challenge/strike Sigrun's command tent while Rangers engage the main body off-grid. Away-time clock governs approach stages (Grill Q2). | K3 away-time clock, K3 travel approach, exact SRD 5.2 Bandit / Bandit Captain / Warrior Veteran / Gladiator / Tough Boss blocks |
| **`0309` Ruined Wizard's Keep with Oozes** (`blackmarsh.hex.0309`) | L166–167; `0409` L184 | Crumbling Bright Empire wizard's keep (1,000 yr old). Experiment gone awry left it infested with numerous **ochre jellies** (`HD 5`) and one very large **black pudding** (`HD 10, 60 hp`) in the old great hall. Occasional monsters emerge toward halfling village Strangeholms (`0409`), which feeds Blackoak (`0407`). | Bounded 3–4 room interior graph (Collapsed Gatehouse, Alchemy Annex, Collapsed Gallery, Old Great Hall), containment/sealing vs. eradication paths, acid-corrosion warnings & Mending recovery notes, and Strangeholms grain-supply consequence tied to Ranger standing. | Exact SRD 5.2 **Ochre Jelly** (p. 309) & **Black Pudding** (pp. 262–263) with Split + Corrosive Form + Amorphous + Spider Climb |
| **`0702` Six Trolls at the Ruined Muncaester Caravan** (`blackmarsh.hex.0702`) | L204–205; `1305` L302–307 | **Six trolls** (`HD 6, Regen`) feast on corpses from a slain merchant caravan from **Muncaester** (RTF canonical over PDF "Englafeld" per `SOURCE_REVIEW.md` L68). Smoke from their cooking fire is visible from **2 miles away**. | 2-mile smoke visibility becomes an explicit K3 travel-approach scouting opportunity: party can reconnoiter, prepare fire/acid/oil, lure/split the gorging pack into bounded tactical engagements (e.g., 2 feeding trolls at the wagons, 2 perimeter prowlers, 2 brood/carrion-pit trolls — never a blind 6-troll TPK pile), recover Muncaester trade ledger/strongbox, and report to Blackoak or Muncaester envoys. | Exact SRD 5.2 **Troll** (p. 330) + **Troll Limb** (p. 330) with Regeneration (15 HP, Fire/Acid suppression) & Loathsome Limbs; K3 approach + X2 lethality review |
| **`0912` Fishing Island & Signal Towers** (`blackmarsh.hex.0912`) | L218–219 | Island home to 100 fishermen granted the land by Castle Blackmarsh lords in exchange for standing watch against raiders (especially Vasan Vikings). South end has a **20' wooden tower** visible from the mainland; on danger, a fire is lit and relayed along signal towers to Castle Blackmarsh (`0913`). | Bounded coastal landing & south-headland watchtower nodes. Authored boat charter from Castle Blackmarsh Harbor (`0913`), watch-captain NPC (**Halvor**, authored), signal-chain test/maintenance/intercept hooks, and K3 `SignalBeaconState` relay clock linking coastal warnings to `0913` and `1113`. | K3 coastal charter, K3 `SignalBeaconState` relay clock, K1 (`faction.bm.greywood_court`, `faction.bm.inuacus`) |
| **`1113` Inuacus Keep & Sir Causari** (`blackmarsh.hex.1113`) | L288–290; Rumor 10 (L136, F) | Outpost of Castle Blackmarsh protecting surrounding farms from Black Marshes monsters and Atacyl loyalists in Jorvik (`1316`). **Sir Causari** (`Ftr10, L`, canonical spelling per `SOURCE_REVIEW.md` L71) commands 50 men. Leads a political faction wanting the Greywood Elves to leave Castle Blackmarsh and restore human rule. Rumor 10 (gathering forces to overthrow elves) is **FALSE**. | Playable gatehouse & audience ward, garrison patrol dispatch, Rumor 10 investigation/refutation path (distinguishing lawful political advocacy from treasonous coup rumors), witness reporting to Castle Blackmarsh vs. Causari, and optional escort/border-defense commission. Excludes `1213` *Ruins of Ramat*. | K1 (`faction.bm.inuacus` vs. `faction.bm.greywood_court`), K1 rumor refutation, SRD 5.2 **Knight** (p. 299) / **Guard Captain** (p. 293) / **Guard** (p. 293) |
| **`1316` Jorvik & Lord Maracan** (`blackmarsh.hex.1316`) | L318–323; Rumor 13 (L139, F) | Walled town (pop 481 humans, Market) fortified by Atacyl's fleeing supporters 100 yr ago; nearly ruined aiding Atacyl 40 yr ago (`0712`) and forced to pay tribute to Castle Blackmarsh. Ruler **Lord Maracan** (`Ftr11, C`) poses as a regional expert to newly arrived **Grand Kingdom scouts** while enflaming resentment against the Greywood Elves and "their ranger lackeys." Rumor 13 (Atacyl alive in Jorvik) is **FALSE**. | Playable harbor/market square, town hall audience, and dockside Grand Kingdom envoy camp. Authored propaganda-countering, intelligence-gathering, tribute-dispute mediation, and Rumor 13 refutation. Never allies Causari and Maracan into one villain block; never resurrects Atacyl. | K1 (`faction.bm.jorvik`, `faction.bm.grand_kingdom`, `faction.bm.greywood_court`), witness reporting, SRD 5.2 **Noble** (p. 309) / **Gladiator** (p. 286) / **Spy** (p. 326) |

---

## 3. Faction Identities & Epistemic Boundaries (K1 Contract)

Per `SOURCE_REVIEW.md` (L85–99), Blackmarsh's border actors have **distinct, non-interchangeable interests**. K1 enforces both **identity separation** and **knowledge vs. rumor separation**:

| Faction ID | Canonical Source Anchor | Core Interest & Stance | Distinct From |
| --- | --- | --- | --- |
| `faction.bm.rangers` | `0407` Blackoak Castle (L170–179); `0608` Ashdown (L194–197) | Multiracial frontier defense, inter-racial cooperation, monster suppression; allied with Temple of Thor (`0913`), mortal foe of Raven (`1807`). | Not elven political rulers (`greywood_court`) despite Maracan calling them "ranger lackeys." |
| `faction.bm.greywood_court` | `0913` Governor Tyrilas (L220–237); `0804` Stardell Falls (L208–213) | Elven stewardship of Castle Blackmarsh to keep Atacyl's dungeons sealed and enforce Jorvik's tribute; relies on `0912` watch and `1113` outpost. | Distinct from both the Rangers and the supremacist Brotherhood of the Raven (`1807`). |
| `faction.bm.inuacus` | `1113` Sir Causari (L288–290) | Loyal military outpost defending farms from marshes & Jorvik; advocates peaceful/lawful restoration of human rule in Castle Blackmarsh. | **Not** plotting violent rebellion (Rumor 10 is False); **not** allied with Maracan/Jorvik or the Company of Honorable Men. |
| `faction.bm.jorvik` | `1316` Lord Maracan (L318–323) | Resentful tributary ex-Atacyl stronghold; courts Grand Kingdom scouts as "local experts" and stokes anti-elf / anti-ranger resentment. | Distinct from Causari's lawful human-rule faction; does **not** harbor a living Atacyl (Rumor 13 is False). |
| `faction.bm.temple_thor` | `0913` Temple of Thor (L241–243) | Monster-hunting & newcomer patronage; steadfast ally of the Rangers (already introduced in Opening). | Civic religious ally, not a territorial lord. |
| `faction.bm.grand_kingdom` | `1316` (L322); Southland / `1518` (L51–53, L62) | Newly arrived frontier scouts assessing Blackmarsh politics and trade; target of Maracan's propaganda. | External imperial scouts, not Atacyl loyalists. |

### Epistemic State Separation (K1 Invariant)
- Every tracked proposition has an explicit `KnowledgeStatus`:
  - `unheard` → `rumor_heard` (heard from an NPC/tavern/notice; carries source attribution; **never** unlocks factual gates or secret rooms)
  - `verified_true` (only permitted when declaration's `canonical_truth in {'true', 'partial'}` and backed by firsthand inspection, document, or authoritative witness)
  - `refuted_false` (explicitly proves a false rumor like `rumor.bm.10` or `rumor.bm.13` wrong; can unlock diplomatic/report options without fabricating truth)
  - `witnessed` (direct firsthand observation by living party members)
- **Hard Guard:** Attempting to set `verified_true` on a rumor whose `canonical_truth == 'false'` raises a strict `ValueError` in `k1_factions.py`.

---

## 4. Reusable K1/K3 Architecture & Schema-13 Payload Contract

Both `engine-backend/adventure/k1_factions.py` and `engine-backend/adventure/k3_travel.py` are standalone Pydantic v2 modules (strict `extra='forbid'`, deterministic JSON round-trip, zero frontend coupling, zero runtime edits to `campaign_state.py` in Phase 1).

### Proposed Schema-13 Payload Shape (`record-v12-to-v13`)
Current `campaign_state.py` is at `CURRENT_SCHEMA = 12` (`State8`). Schema 13 adds exactly **two** top-level durable tables to `State` (migrated atomically into both `snapshot` and `precombat` snapshots, rejecting any Schema-12 save that already holds those keys):

```python
SCHEMA13_STATE_DEFAULTS = {
    "k1_factions": {
        "standings": {},        # dict[FactionId, FactionStanding]
        "knowledge": {},        # dict[KnowledgeId, KnowledgeEntry]
        "witness_reports": {},  # dict[ReportId, WitnessReport]
        "applied_events": [],   # list[EventId] — once-only idempotency guard
    },
    "k3_travel": {
        "supplies": {
            "rations_days": 0,
            "water_days": 0,
            "conjured_food_until_round": None,
            "conjured_water_until_round": None,
            "days_without_food": 0,
            "days_without_water": 0,
            "travel_exhaustion": {},  # dict[HeroId, int]
        },
        "clocks": {},           # dict[ClockId, AwayClockState]
        "signals": {},          # dict[SignalId, SignalBeaconState]
        "active_camp": None,    # CampSessionState | None
        "pending_approach": None, # TravelApproachContext | None
        "travel_log": [],       # list[TravelLegReceipt]
    },
}
```

### Cross-Arc Reuse (Atacyl's Legacy `0918`/`1214` & Future Arcs)
- **Atacyl's Legacy (`0918`/`1214`)** plugs directly into Schema 13 with zero schema changes:
  - Uses `k1_factions` for `faction.bm.greywood_court`, `faction.bm.temple_thor`, `faction.bm.rangers`, `faction.bm.jorvik`, `rumor.bm.13` (strictly false), and witness debriefings on Darkheart's conclave / the surviving coven.
  - Uses `k3_travel` for bog/lake travel legs to `0918`/`1214`, camp shelter checks (`Tiny Hut`/`Alarm`), supply tracking, and travel-derived combat approach.
- **Future arcs (Raven `1807`, Vasan `1406`/`2505`, Smoking Bay `0909`)** reuse `AwayClockState`, `SignalBeaconState`, `TravelLegReceipt` (`coastal_charter`), and `WitnessReport`.
- Detailed hook specification will be published in `docs/adventures/blackmarsh/borders/SCHEMA_13_INTEGRATION_SPEC.md` during Phase 1 build.

---

## 5. Exact SRD 5.2 Creature Conversions (`srd/creatures_borders.py`)

All stats are copied verbatim from `rules/SRD_CC_v5.2.pdf` (no SRD 5.1 stats or memory).

| Creature | SRD 5.2 Page | Size / Type | AC / HP / Speed | CR (XP) | Signature SRD 5.2 Mechanics Implemented in `srd/creatures_borders.py` |
| --- | --- | --- | --- | --- | --- |
| **Troll** | p. 330 | Large (2×2) Giant | AC 15, HP 94 (`9d10+45`), 30 ft | CR 5 (1,800 XP) | **Regeneration**: +15 HP at start of turn; disabled on next turn if damaged by **Acid** or **Fire**; dies only if starting turn at 0 HP without regenerating. **Loathsome Limbs (4/Day)**: ending any turn Bloodied after 15+ Slashing damage that turn severs a limb → spawns **Troll Limb** + adds 1 Exhaustion level until next HP regain. **Multiattack**: 3× Rend (+7, reach 10 ft, 2d6+4 Slashing). **Bonus Action — Charge** (½ Speed straight toward visible enemy). |
| **Troll Limb** | p. 330 | Small (1×1) Giant | AC 13, HP 14 (`4d6`), 20 ft | CR 1/2 (100 XP) | **Regeneration**: +5 HP at start of turn (Acid/Fire suppression, dies only at 0 HP without regenerating). **Troll Spawn** (24-hr metadata hook). Rend (+6, 5 ft, 2d4+4 Slashing). |
| **Ochre Jelly** | p. 309 | Large (2×2) Ooze | AC 8, HP 52 (`7d10+14`), 20 ft, Climb 20 ft | CR 2 (450 XP) | **Resistances**: Acid. **Immunities**: Lightning, Slashing + Charmed/Deafened/Exhaustion/Frightened/Grappled/Prone/Restrained. **Blindsight 60 ft**. **Amorphous**, **Spider Climb**. **Pseudopod** (+4, 5 ft, 3d6+2 Acid). **Reaction — Split**: while Large/Medium with 10+ HP, triggered on becoming **Bloodied** OR taking **Lightning or Slashing** damage → splits into two jellies one size smaller (half HP rounded down, same Initiative). |
| **Black Pudding** | pp. 262–263 | Large (2×2) Ooze | AC 7, HP 68 (`8d10+24`), 20 ft, Climb 20 ft | CR 4 (1,100 XP) | **Immunities**: Acid, Cold, Lightning, Slashing + ooze conditions. **Blindsight 60 ft**. **Amorphous**, **Spider Climb**. **Corrosive Form**: melee hit deals 1d8 Acid recoil; nonmagical ammo destroyed; nonmagical weapon takes cumulative -1 attack penalty (destroyed at -5; cleared by *Mending*). **Dissolving Pseudopod** (+5, reach **10 ft**, 4d6+3 Acid; nonmagical armor takes -1 AC, destroyed at AC 10; cleared by *Mending*). **Reaction — Split** (same Large/Medium, 10+ HP, Bloodied or Lightning/Slashing trigger). |
| **Bandit** | p. 258 | Medium Humanoid | AC 12, HP 11 (`2d8+2`), 30 ft | CR 1/8 (25 XP) | Exact Scimitar (+3, 1d6+1 Slashing) & Light Crossbow (+3, 80/320, 1d8+1 Piercing), Leather Armor. |
| **Bandit Captain** | pp. 258–259 | Medium Humanoid | AC 15, HP 52 (`8d8+16`), 30 ft | CR 2 (450 XP) | Multiattack (2× Scimitar +5 / Pistol +5 1d10+3; also note melee/ranged loadout disclosure), **Reaction — Parry** (+2 AC vs melee hit). |
| **Warrior Veteran** | p. 334 | Medium Humanoid | AC 17, HP 65 (`10d8+20`), 30 ft | CR 3 (700 XP) | Multiattack (2× Greatsword +5 2d6+3 / Heavy Crossbow +3 2d10+1), Splint Armor, **Reaction — Parry** (+2 AC). Suitable for Sigrun's captains/lieutenants & senior Rangers. |
| **Knight** | p. 299 *(printed under errant "Iron Golem" heading in SRD 5.2 PDF)* | Medium Humanoid | AC 18, HP 52 (`8d8+16`), 30 ft | CR 3 (700 XP) | Immune: Frightened; Plate Armor; Multiattack (2× Greatsword +5 2d6+3+1d8 Radiant / Heavy Crossbow +2 2d10+1d8 Radiant); **Reaction — Parry** (+2 AC). Suitable for Sir Causari's sworn officers. |
| **Noble** | p. 309 | Medium Humanoid | AC 15, HP 9 (`2d8`), 30 ft | CR 1/8 (25 XP) | Breastplate, Rapier (+3, 1d8+1 Piercing), Deception +5, Insight +4, Persuasion +5, **Reaction — Parry** (+2 AC). |
| **Scout** | p. 319 | Medium Humanoid | AC 13, HP 16 (`3d8+3`), 30 ft | CR 1/2 (100 XP) | Multiattack (2× Shortsword +4 / Longbow +4 150/600), Nature +4, Perception +5, Stealth +6, Survival +5. |
| **Guard** / **Guard Captain** | p. 293 | Medium Humanoid | AC 16 HP 11 / AC 18 HP 75 | CR 1/8 (25) / CR 4 (1,100) | Garrison soldiers & Inuacus/Blackmarsh watch officers (Guard Captain: Multiattack 2× Longsword +6 2d10+4 / Javelin +6 3d6+4). |
| **Tough Boss** | p. 329 | Medium Humanoid | AC 16, HP 82 (`11d8+33`), 30 ft | CR 4 (1,100 XP) | **Pack Tactics**, Multiattack (2× Warhammer +5 2d8+3 + 10 ft push / Heavy Crossbow +4 2d10+2). Suitable for Sigrun's heavy enforcers. |
| **Gladiator** | p. 286 | Medium Humanoid | AC 16, HP 112 (`15d8+45`), 30 ft | CR 5 (1,800 XP) | Multiattack (3× Spear +7 2d6+4, can replace 1 with **Shield Bash** DC 15 STR 2d4+4 + Prone), **Reaction — Parry** (+3 AC). Strong SRD 5.2 commander conversion for **Sigrun the Boneless** (`Ftr9`) / **Lord Maracan** (`Ftr11`) / **Sir Causari** (`Ftr10`) if confronted. |

### X2 Lethality & Adaptation Review (Proactive)
1. **Six Trolls (`0702`):** Six CR 5 Trolls at once = 10,800 XP / 564 HP / 90 HP/round regen = certain TPK for an L5 party. Preserving exact SRD 5.2 Troll stats requires **scouting & staged engagement**: the 2-mile smoke plume gives guaranteed advance warning (`K3 TravelApproachContext`), letting the party ambush 2 gorging trolls at the wagons, withdraw/prepare fire or acid, use terrain/torches/alchemist's fire, and face remaining patrols in bounded 2-troll waves (or drive the rest off after slaying the lead pair).
2. **Black Pudding (`0309`) Corrosive Form:** Permanent destruction of nonmagical gear is devastating if sprung silently. Authored exploration clues (pitted blades and melted iron bands in the gatehouse) + pre-combat corrosion warning + *Mending* repair notice ensure fair player counterplay without nerfing SRD 5.2 rules.
3. **Bandit Captain Pistol (SRD 5.2 p. 259):** SRD 5.2 prints Bandit Captain with a Pistol. We preserve the exact SRD 5.2 stat block in `srd/creatures_borders.py` for strict rules fidelity, while using **Warrior Veteran**, **Tough Boss**, **Gladiator**, **Scout**, and **Bandit** (Crossbow/Scimitar) for Blackmarsh's non-gunpowder brigand encounters unless explicitly approved.

---

## 6. Bounded Slice 1 vs. Slice 2 Recommendation

Building all 7 border locales in one pass risks scope bloat and unverified interactions. We recommend splitting into **Slice 1 (Vertical Frontier Core)** and **Slice 2 (Border Escalation & Politics)**:

### Recommended Slice 1 — **"Blackoak Watch & the Northern Smoke" (3 tightly connected locales)**
- **`0407` Blackoak Castle** (Ranger hub, High Captain Sinerian, K1 standing & witness reports, supplies/rest, Silvanus shrine, commission board)
- **`0702` Ruined Muncaester Caravan** (K3 overland march + wilderness camp/supplies + 2-mile smoke scouting approach + staged SRD 5.2 **Troll** encounters + Muncaester trade ledger recovery)
- **`0912` Fishing Island & Signal Towers** + **`1113` Inuacus Keep (perimeter/envoy hook)** — *or* **`0309` Ruined Wizard's Keep (Oozes)** (subject to Grill Question 1!)

### Alternative Slice 1 Options (Presented in Grill Question 1)
1. **Option A (Recommended): `0407` Blackoak + `0702` Troll Caravan + `0912`/`1113` Signal Island & Inuacus Keep** — exercises the full K1 political triangle (Rangers vs. Greywood Court vs. Sir Causari + Rumor 9/10) AND full K3 overland/coastal/signal-clock loop + Trolls. Leaves `0309` Ooze Keep, `0107` Sigrun's March climax, and `1316` Jorvik for Slice 2.
2. **Option B: `0407` Blackoak + `0309` Wizard's Ooze Keep + `0107` Sigrun's Brigand Vanguard** — tightest 3-hex western cluster; exercises Ochre Jelly + Black Pudding + Sigrun's away-time march clock immediately. Leaves `0702` Trolls and the coastal/political locales (`0912`/`1113`/`1316`) for Slice 2.
3. **Option C: `0407` Blackoak + `0702` Troll Caravan + `0309` Wizard's Ooze Keep** — showcases all three signature new monster families (Troll, Ochre Jelly, Black Pudding) plus Rangers & K3 overland camping in Slice 1; leaves `0107` Sigrun's March and the political/coastal triangle (`0912`/`1113`/`1316`) for Slice 2.

*(Note: Regardless of Slice 1 choice, `srd/creatures_borders.py`, `k1_factions.py`, and `k3_travel.py` will deliver ALL reusable primitives and ALL required SRD 5.2 stat blocks in Phase 1.)*

---

## 7. Asset Reuse Audit & Staged Phase 1 Commissions

Checked against `assets_index.json` (read-only):
- **Reusable existing sprites/portraits (no re-commission needed):**
  - Humanoid brigands / guards / rangers / scouts can reuse indexed humanoid combatant sheets (`bandit_short_sword`, `river_bandit_crossbow`, `fighter`, `human_male_fighter_two_handed_sword`, `ranger` portrait) during Phase 1 development; dedicated unique NPC portraits are commissioned only for actual Slice 1 dialogue speakers as needed.
- **Genuinely missing combatant sprites (MUST commission via `asset-creation` into exclusive subdirectories — 4 held 8-dir sheets `idle`/`attack`/`defend`/`hit` + 3:4 `384×512` portrait, with pixel & contact-sheet verification, NO edits to `assets_index.json` or `map-visualizer/`):**
  - `assets/sprites/enemies/troll/troll/` + `assets/sprites/portraits/troll/troll_portrait.png` (Large hunched moss-and-slate grimdark giant)
  - `assets/sprites/enemies/ochre_jelly/ochre_jelly/` + `assets/sprites/portraits/ochre_jelly/ochre_jelly_portrait.png` (Large amber-ochre translucent slime mass)
  - `assets/sprites/enemies/black_pudding/black_pudding/` + `assets/sprites/portraits/black_pudding/black_pudding_portrait.png` (Large glossy obsidian-tar corrosive ooze)
  - *(Phase 1 stages the new combatant sprites matching the user-selected Slice 1 encounters first, plus optional additional monster families if time/scope permits, with `proposed-bindings.json` ready for the sequential visualizer lock-holder!)*
- **Staged Slice 1 scene paintings:**
  - `assets/scenes/blackmarsh_borders/` — regional border route overview + 1 painted scene per Slice 1 playable node, accompanied by `assets/scenes/blackmarsh_borders/proposed-bindings.json`.
- **Battle-map visual check boundary:** Because another thread holds the single-agent `map-visualizer/` lock in this parallel phase, Phase 1 completes **Check A (pixel/alpha/dimension checks via `check_sheet.py` + direct visual inspection of all gray/checker contact sheets, raw SW/SE frames, portraits, and scene paintings)** and records **Check B/C (live battle-map 4-yaw + HUD portrait inspection)** in the Integration Handoff Gate checklist.

---

## 8. Division of Labor (A / B / C) & Dependencies

| Task ID | Status | Deliverable & Exclusive Write Scope | Role | Depends On | Acceptance Evidence | Reviewer |
| --- | --- | --- | --- | --- | --- | --- |
| **BB-01** | **done** | `docs/adventures/blackmarsh/borders/PLAN.md` (this plan) + user Grill answers | A | Required grounding read | Source anchors verified, factions separated, Schema-13 defined, all 4 Grill Qs answered & locked | A (same-agent) |
| **BB-02** | **done** | `engine-backend/adventure/k1_factions.py` + `engine-backend/adventure/k3_travel.py` + `docs/adventures/blackmarsh/borders/SCHEMA_13_INTEGRATION_SPEC.md` + `engine-backend/tests/test_k1_k3_primitives.py` | A | BB-01 (Grill Q2, Q3) | Strict Pydantic serialization, Schema-13 round-trip, false-rumor guard, away-time clock & camp-spell tests passing | A (same-agent) |
| **BB-03** | **done** | `engine-backend/srd/creatures_borders.py` + `engine-backend/tests/test_creatures_borders.py` | A | BB-01 | Exact SRD 5.2 stat blocks & mechanics (Troll Regen/Fire-Acid/Loathsome Limbs, Ooze Split/Corrosive Form/Amorphous/Spider Climb, Humanoid Parry/Pack Tactics/Shield Bash) with page citations & unit tests passing | A (same-agent) |
| **BB-04** | **done** | Slice 1 manuscript (`docs/adventures/blackmarsh/borders/SLICE1_MANUSCRIPT.md`), contracts (`SLICE1_CONTRACTS.md`), expectations (`slice1-expectations.json`), editorial brief/review (`docs/writing/blackmarsh-borders-slice1.md`), canonical reviewed text (`content/text/blackmarsh_borders.yaml`) | A writing + separate A editorial pass | BB-01 (Grill Q1–Q4) | `scripts/text_assets.py` PASS on all 39 approved assets with SHA-256 digests; separate continuity & read-aloud editorial pass logged | A (separate pass) |
| **BB-05** | **done** | `engine-backend/adventure/borders_operations.py` + `engine-backend/adventure/fixtures/development/blackmarsh_borders_slice1.yaml` + `engine-backend/tests/test_borders_slice1.py` | A / B | BB-02, BB-03, BB-04 | End-to-end isolated backend route, combat, K1 faction/witness, K3 travel/camp/clock, defeat/withdrawal, and reward-pacing tests passing | A (same-agent) |
| **BB-06** | **done (integrated & visually verified)** | Indexed & synced Slice 1+2 scenes (8 PNGs in `assets/scenes/blackmarsh_borders/`), **Troll** (`idle`/`attack`/`defend`/`hit` 8-dir sheets + portrait, wired into `UnitKind` & `?check=troll`), and **5 NPC portraits** (`High Captain Sinerian`, `Sir Causari`, `Harbormaster Halvor`, `Sigrun the Boneless`, `Lord Maracan` under `NPC_PORTRAITS`) | C + A QA | BB-01, BB-04 | `scripts/sync_assets.py --write` + `scripts/validate_assets.py` PASS (`688` entries, `1376/1376` image decodes); live Playwright Check B/C PASS for Troll (4 yaws, 3 poses, HUD portrait) and live Chromium HTTP-200 gallery PASS for all 5 NPC portraits + 8 scenes (0 console/HTTP errors) | A (visual inspection) |
| **BB-07** | **done (merged onto `master`)** | Schema-13 (`State9`, `CURRENT_SCHEMA = 13`, `record-v12-to-v13`, manual-save digest v13, active K3 clocks, `Create Food and Water` L3 hook, travel-derived combat approach + `Alarm` override), live `borders_api.py` routes, `test_schema13_persistence.py`, roadmap updates, and local `[skip ci]` commits | A / B | BB-02..06 | Full `scripts/verify.py` (all 296 backend files, `5,615` passed; 20 test-fixture/shard-order fixes re-verified `260/260` passed), `scripts/verify.py --without-backend` PASS (`Verification PASSED`), `check_invariants.py` PASS | A (same-agent) |
| **BB-08** | **done (complete & visually verified)** | Slice 2 (`0309`, `0107`, `1316`) narrative, 36 reviewed text assets, fixture, `BordersSlice2Session`, live `/borders/slice2/*` API, 3 Slice 2 scenes + 2 Slice 2 NPC portraits indexed; **`ochre_jelly` (Large 2×2, height 164) & `black_pudding` (Large 2×2, height 180) complete 4-pose 8-dir sprite packages + 3:4 portraits** wired into `assets_index.json`, `UnitKind`, `?check=ochre_jelly`/`?check=black_pudding`, and live campaign spawns | A / B / C | BB-02..05 | Backend tests, `text_assets.py` (75 assets), Check A (`check_sheet.py` PASS + contact sheets & `1_SW`/`7_SE` inspected across all 8 Ooze sheets), and live isolated Playwright Check B (4 camera yaws + 3 poses) & Check C (3:4 HUD portrait cards, `384×512`, 0 console/HTTP/broken-image errors) PASS | A (visual inspection) |
| **BB-09** | **done (complete)** | Optional Borders campaign-package registration (`campaign_packages.optional_arc_packages()` / `campaign_arcs.py` + `RegionalArcPanels.tsx`), live tactical combat loop wiring for Troll & Ooze traits (`game.py`/`game_monsters.py`/`combat.py`/`district_combat.py`), faction vendor pricing & wilderness camp rest hooks (`district_services.py`/`district_w4.py`), 13,200-trial Borders X2 balance proof (`adventure/borders_balance.py` + `X2_BALANCE_REVIEW.md`), and earned L5→L7 normal-UI Playwright playtest with true restart & manual-save reload | A / B | BB-07, BB-08 | Targeted backend suites (incl. `test_borders_live_combat_traits.py`, `test_borders_services_and_camp_rest.py`, `test_borders_x2_balance.py`, `test_campaign_regional_arcs.py`), `scripts/verify.py --without-backend` PASS (`1,438/1,438` image decodes), and isolated Playwright playtests (`:8096`/`:3096` campaign + `:8099`/`:3099` Ooze Check B/C) with all PNGs inspected (`overflowX=0`, 0 errors) | A (same-agent) |

**Critical path:** `BB-01..BB-09 COMPLETE on master.`

---

## 9. Accepted Grill Decisions (10 December 2026)

All four consequential design choices were locked via user Grill answers before implementation and artwork commissions began:

| # | Decision | Accepted Choice | Implementation Consequence |
| --- | --- | --- | --- |
| **Q1** | **Slice 1 locales** | **Northern Watch & Trolls:** `0407` Blackoak Castle + `0702` Ruined Muncaester Caravan (Trolls) + `0912` Fishing Island & Signal Towers + `1113` Inuacus Keep & Sir Causari | Slice 1 manuscript, reviewed text catalog, development fixture, route tests, and staged art cover `0407`, `0702`, `0912`, and `1113`. Slice 2 retains `0309` Ooze Keep, `0107` Sigrun's March climax, and `1316` Jorvik. Phase 1 still ships all K1/K3 engines and all SRD 5.2 creature blocks (`Troll`, `Troll Limb`, `Ochre Jelly`, `Black Pudding`, and humanoid templates). |
| **Q2** | **K3 clocks & large-force abstraction** | **Explicit trigger-on-hook clocks + 3-stage bounded skirmishes** | Clocks (`0107` Sigrun's march, `0912` signal relay/raider alerts) stay `dormant` until discovered/accepted via an authored hook, then advance strictly on committed travel/rest/action rounds (never wall-clock time). Large forces (115 brigands) use reusable 3-stage bounded engagements (`vanguard_outriders` → `supply_or_signal_sabotage` → `command_tent_strike` while Rangers tie down the main body off-grid). |
| **Q3** | **K3 camp spells & K1 standing** | **Strict SRD 5.2 camp rules + non-blocking K1 gating** | `Tiny Hut` blocks random night ambushes (non-magical foes wait/move on); `Alarm` prevents `party_surprised` on night interrupts; `Goodberry` (1 berry/hero/day) and `Create Food and Water` (up to 15 Humanoids/24 hr) satisfy daily rations. K1 standing gates faction discounts, Ranger intel/escorts, and alternate diplomatic endings without hard-locking core travel. |
| **Q4** | **XP budget & entry policy** | **L5→L7 across full arc; Slice 1 budgets ~18,000–22,000 party XP; optional entry** | Slice 1 budgets **20,000 party XP** across full combat + scouting + signal + diplomatic/witness routes (carrying an earned L5 quartet to mid/near-L6 or L6 with bonus routes); Slice 2 carries through L7. Strictly optional from Castle Blackmarsh (`0913`) alongside `0814` and `0918` with no prerequisite completion gate. |

---

## 10. Current Status Snapshot (11 December 2026): Done vs. Missing

### Done (Integrated & Verified on `master`)
- [x] **K1 & K3 Reusable Primitives:** `adventure/k1_factions.py` (6 non-conflated Blackmarsh factions, standing tiers, rumor-vs-fact separation blocking false promotion of `rumor.bm.10`/`rumor.bm.13`, atomic once-only `WitnessReport`, non-blocking price multipliers) and `adventure/k3_travel.py` (overland/coastal legs, trigger-on-hook away-time clocks, `0912` signal-tower relay, 3-stage bounded force abstraction, SRD 5.2 camp spell rules, `TravelApproachContext`).
- [x] **Schema-13 Campaign Persistence & Core Hooks:** `State9` (`district_state.py`), `CURRENT_SCHEMA = 13` + lossless `record-v12-to-v13` (`campaign_state.py`), manual-save digest v13 (`campaign_manual_saves.py`), active K3 clock advancement on committed elapsed rounds (`district_services.py`), L3 `create_food_and_water` travel-supply hook (`district_w4.py`), and travel-derived combat approach + `Alarm` surprise override (`district_combat.py`).
- [x] **15 Exact SRD 5.2 Border Creatures (`srd/creatures_borders.py`):** `Troll` (Regeneration + Fire/Acid suppression, Loathsome Limbs), `Troll Limb`, `Ochre Jelly` & `Black Pudding` (Amorphous, Spider Climb, Split, Corrosive Form, Dissolving Pseudopod, `Mending` repair), plus 11 humanoid templates (`Bandit`, `Bandit Captain`, `Scout`, `Guard`, `Guard Captain`, `Noble`, `Warrior Veteran`, `Knight`, `Tough`, `Tough Boss`, `Gladiator`), all cited to `rules/SRD_CC_v5.2.pdf`.
- [x] **Slice 1 (`0407`/`0702`/`0912`/`1113`) & Slice 2 (`0309`/`0107`/`1316`) Narrative, Fixtures & Live API:** Full manuscripts, contracts, expectations, editorial reviews, **75** SHA-256-approved text assets (`content/text/blackmarsh_borders.yaml` + `blackmarsh_borders_slice2.yaml`), development YAML fixtures, `BordersSlice1Session` + `BordersSlice2Session` (`borders_operations.py`), and live `/borders/slice1/*` + `/borders/slice2/*` REST endpoints (`borders_api.py`).
- [x] **Indexed, Synced & Visually Verified Art (`assets_index.json`, `719` total entries):**
  - **Troll** (`idle`/`attack`/`defend`/`hit` 8-dir sheets + 3:4 portrait, wired as Large `2×2` `UnitKind` and `?check=troll`, live Playwright Check B/C passed across 4 yaws, 3 poses, and HUD portrait).
  - **Ochre Jelly (`ochre_jelly`)** (`idle`/`attack`/`defend`/`hit` 8-dir sheets at `--target-height 164` + 3:4 portrait, wired as Large `2×2` `UnitKind`, `?check=ochre_jelly`, and live `0309` campaign spawns; Check A `check_sheet.py` + contact sheets and live Playwright Check B/C across 4 yaws, 3 poses, and `HP 52/52` HUD portrait card passed with 0 errors).
  - **Black Pudding (`black_pudding`)** (`idle`/`attack`/`defend`/`hit` 8-dir sheets at `--target-height 180` + 3:4 portrait, wired as Large `2×2` `UnitKind`, `?check=black_pudding`, and live `0309` campaign spawns; Check A `check_sheet.py` + contact sheets and live Playwright Check B/C across 4 yaws, 3 poses, and `HP 68/68` HUD portrait card passed with 0 errors).
  - **5 Borders NPC Portraits** (`384×512`, `NPC_PORTRAITS`): `High Captain Sinerian` (Elf), `Sir Causari`, `Harbormaster Halvor`, `Sigrun the Boneless`, `Lord Maracan` (all 5 verified HTTP 200 & visually inspected live in Chromium).
  - **8 Borders Scene/Map Paintings** (`1344×756` RGB): all 5 Slice 1 + all 3 Slice 2 (`wizards_ooze_keep`, `sigrun_march_road`, `jorvik_manor`), all verified HTTP 200 & visually inspected live.
- [x] **Live Tactical Combat Loop Wiring for Troll & Ooze Traits (`game.py`, `game_monsters.py`, `game_initiative.py`, `combat.py`, `srd/abilities.py`, `adventure/district_combat.py`, `adventure/district_w4.py`):** Wired `resolve_troll_regeneration_tick`, `resolve_troll_loathsome_limbs` (severed `Troll Limb` spawning & acting + Exhaustion until next HP regain), `resolve_ooze_split` (Reaction Split on Bloodied or Lightning/Slashing spawning two smaller half-HP oozes on parent Initiative), `resolve_corrosive_form_hit` (1d8 Acid melee recoil, ammo destruction, cumulative -1 weapon hit penalty destroyed at -5), `resolve_dissolving_pseudopod_hit` (-1 nonmagical armor AC destroyed at AC 10), and `Mending` repair directly into live combat turn/damage resolution (`tests/test_borders_live_combat_traits.py`).
- [x] **Faction Pricing & Wilderness Rest Hooks in District Services (`district_services.py`, `district_devices.py`, `district.py`, `district_w4.py`):** Connected faction-tagged vendor pricing to `k1_factions.faction_price_multiplier(...)` (preserving existing untagged Dax/Temple prices) and non-authored wilderness campsite rests to `k3_travel.resolve_wilderness_rest(...)` honoring SRD 5.2 camp spells (`Tiny Hut`, `Rope Trick`, `Alarm`, `Goodberry`, `Create Food and Water`) with save/reload persistence (`tests/test_borders_services_and_camp_rest.py`).
- [x] **Normal Campaign Package Registration & Painted-CRPG Visualizer UI (`campaign_packages.py`, `campaign_arcs.py`, `campaign_api*.py`, `campaign_player.py`, `campaign_manual_saves.py`, `session_runtime.py`, `map-visualizer/components/RegionalArcPanels.tsx`, `CampaignHUD.tsx`):** Registered Borders Slice 1 & Slice 2 via `optional_arc_packages()` (preserving frozen `registered_districts()`), backed by SQLite sidecar `ArcStore` + Schema-13 `State9` sync + live 3D arena launch/settle/withdraw/concede. Visualizer paints backend-authoritative K1 standings/witness reports, K3 travel/clocks/signals, wilderness camp rest, `0309` corrosion/`Mending`, `0107` 3-stage skirmishes, and all 8 scenes + 5 NPC portraits cleanly at `1440×900` and `1280×720` (`tests/test_campaign_regional_arcs.py`).
- [x] **Borders X2 Quantitative Balance Proof (`adventure/borders_balance.py`, `tests/test_borders_x2_balance.py`, `docs/adventures/blackmarsh/borders/X2_BALANCE_REVIEW.md`):** 13,200 deterministic seeded trials across 4 L5–L7 party compositions (including no-Fire/Acid and no-Cleric builds) verifying staged `0702` Trolls (torches/oil/Alchemist's Fire), `0309` Ochre Jelly Split & Black Pudding corrosion pressure (`Mending` / ranged / magical weapon mitigation), and `0107` 3-stage skirmishes without downscaling SRD 5.2 stats.
- [x] **Earned L5→L7 Normal-UI Playwright Playtest & Full Local Verification:** Isolated Playwright playtest (`:8096`/`:3096`, disposable `ENGINE_DATA_DIR`) verified Castle hub hooks, 3-column `Regional arcs` modal, `0912` signal relay, `1113` Causari inquiry, `0407`/`0702` live 3D Troll combat (multiple real rounds, Troll Rend hits, withdrawal/settle), wilderness rest + Wizard L5 Memorize Spell, Slice 2 `0309` Black Pudding corrosion & live `Mending` repair, `0107` 3-stage Sigrun resolution, `1316` Jorvik manor, and true backend restart + manual-save branch reload (`1440×900` & `1280×720`, all PNGs visually read, `overflowX=0`, 0 console/HTTP/health errors). Post-fix local checks passed `218/218` targeted backend tests and `scripts/verify.py --without-backend` (`1,402/1,402` image decodes, `17/17` freezes, TS, ESLint 0 warnings, invariants).

### Missing / Open Follow-Ups
- *(None — all Rangers & Disputed Borders Slice 1 & Slice 2 engineering, balance, art, and live Playwright QA deliverables are complete and verified locally. Hosted GitHub Actions CI remains paused until 2027-01-01 per repo policy.)*

---

Blackmarsh source: Robert S. Conley, CC BY 4.0; [source credit and decisions](../SOURCE_REVIEW.md).
Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
