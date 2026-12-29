# Blackmarsh — Raven Pressure & Resistance (L6–10) — Phase 1 Integration & Arc Plan

Status: **Phase 1 Complete — R0–R5 Done, Closing R6 Final Verification (`feat/blackmarsh-raven`)**  
Worktree / Branch: `c:\Users\big10\projects\tactical-engine-raven` (`feat/blackmarsh-raven`, branched from `master` at `674a4fb4`)  
Author / Reviewer: Primary agent (same-agent reconnaissance, Grill recording, and planning; independent semantic/balance review remains open).
See [`GRILL_DECISIONS.md`](GRILL_DECISIONS.md) for all four user-approved locks (Q1–Q4).

> **Parallel Isolation Guarantee:** Another active thread is working in the primary workspace on `master` (integrating Borders + Atacyl's Legacy into shared backend modules, `campaign_packages.py`, `map-visualizer/`, and live `:3000`/`:8000` Playwright ports). This worktree edits **zero** shared files, `assets_index.json`, `map-visualizer/`, `PLAN.md`, `CAPABILITIES.md`, `campaign_*.py`, `district*.py`, `k1_factions.py`, `k3_travel.py`, or historical frozen packages.

---

## 1. Scope and Baseline

### 1.1 Source Files, Versions, Hashes, License & Anchors
- **Setting source & license:** *Blackmarsh* by **Robert S. Conley** (copyright 2011, Bat in the Attic Games), licensed under **Creative Commons Attribution 4.0 International (CC BY 4.0)** per [`../SOURCE_REVIEW.md`](../SOURCE_REVIEW.md). Original files in `story/Blackmarsh/` remain untouched.
  - Primary canonical text: `story/Blackmarsh/Blackmarsh_Ver_11.rtf` (SHA-256 `852316ea8141f6f935ea3fba168fcffb3d544ee7b229874a3afb9c3e84274d5b`), extracted at [`../intake/extracted/Blackmarsh_Ver_11.rtf.txt`](../intake/extracted/Blackmarsh_Ver_11.rtf.txt) (`567e280d29131e3dd3d0dd6d4f3ccbebc55d1ee86e908da8524e9aaf751bcc0a`).
  - Comparison PDF checked: `Blackmarsh Rev 5.pdf` (`3f235722...`, removed from the repository on 29 December 2026, see [SOURCE_REVIEW.md](../SOURCE_REVIEW.md)) — hex entries `1602`–`2306` match `Blackmarsh_Ver_11.rtf` verbatim in substance (including the `2109` Kinkaris contradiction).
  - Cartography inspected: `story/Blackmarsh/Blackmarsh Blank.jpg` (`f505de88...`) and `story/Blackmarsh/Blackmarsh Map Rev 3.pdf` (`59aa0ce4...`, 1 Hex = 5 miles).
- **Rules baseline:** **Only** `rules/SRD_CC_v5.2.pdf` (CC-BY-4.0; verbatim attribution preserved in repo-root [`NOTICE`](../../../../NOTICE); zero Wizards trademarks). Never use SRD 5.1, SRD 5.2.1, unlicensed books, or memory.
- **Core Raven Arc Anchors (RTF L340–383 & L138):**
  - `blackmarsh.hex.1905` (RTF L359–360) — Raven encampment of 15 elves led by **Rinisar Anothil** (`Ftr 2/Mu 2`), planning to rouse the `1701` hydra and drive it southwest to ravage Ostrobard lands.
  - `blackmarsh.hex.1701` (RTF L345–346) — Eight-headed hydra (`8 HD`) in a cave beneath a rocky outcropping; **Bedewald the Atheling** (`1602`) sends periodic patrols to check it hasn't moved farther south.
  - `blackmarsh.hex.1807` (RTF L351–354) — **Brotherhood of the Raven** headquarters in a confusing forest network of ravines and hills; 2,000-year elven supremacists opposing Rangers (`0407`) and other races; **158 Elves + 200 slaves (mostly orcs)** nominally led by **Autarch Elana** (`Ftr4/Mu8`), who has minimal authority and must continually negotiate compromises among rival commanders.
  - `blackmarsh.hex.1911` (RTF L361–362) — **Bateater Tribe** orc caves (**105 orcs**, 1 HD), paying annual tribute to Brotherhood of the Raven (`1807`).
  - `blackmarsh.hex.2109` (RTF L371–373) — **The Tribute Place**: *Source Contradiction:* L371 lists `Kinkaris, Ftr6, L, Orc; 20 orcs`, while L372 lists `Kinkaris (Ftr7, Orc, C)` and guards `(Ftr 3, Orc)` collecting annual tribute for Raven (`1807`) from Bateaters (`1911`) and Bloodcrushers (`2207`). **Stats/characterization blocked until Grill Q2.**
  - `blackmarsh.hex.2207` (RTF L380–381) — **Bloodcrusher Tribe** orc caves (**243 Orcs**) ruled by **King Suduk** (`Ftr 8`) assisted by shaman **G'mung** (`Mu6`); Suduk resents paying tribute to Raven and especially hates Kinkaris (`2109`).
  - Adjacent/regional context anchors:
    - `blackmarsh.hex.1602` (RTF L340–342) — **Wessex Keep**, **Bedewald the Atheling** (`Ftr6, L`, 50 men), easternmost Ostrobard outpost shielding western farms/towns (`1305` Muncaester, `1506` Ethanfeld, `1302` Camden).
    - `blackmarsh.hex.2105` (RTF L367–370) — **Scytheback** (red dragon alliance with Raven as pawns). **Locked strictly as background intelligence/diplomatic risk only — NOT the Dragon arc.**
    - `blackmarsh.hex.2306` (RTF L382–383) — 15 Taldane berserkers surrounded by 30 Bloodcrusher orcs in hills/ravines east of `2207` (regional context / optional tie-in hook).
    - `blackmarsh.rumor.12` (RTF L138) — *"Beware of those who march underneath the Raven's wings (T)."*

### 1.2 Integration Mode, Entry Policy & Level Band
- **Integration mode:** Phase 1 delivers an isolated **vertical core & authoring package** (`feat/blackmarsh-raven`) ready for later sequential registration as an optional Blackmarsh regional arc (`blackmarsh_raven_slice1`) alongside `0814` Botanical, `0407+` Borders, and `0918`/`1214` Atacyl's Legacy.
- **Schema-13 alignment:** Standalone modules in Phase 1 make zero runtime imports from shared `campaign_*.py` / `district*.py`, while providing pure Pydantic adapters and K1/K3 hook descriptors (`faction.bm.raven`, `faction.bm.ostrobards`, `rumor.bm.12`, travel legs, trigger-on-hook clocks, and large-force stages) compatible with [`../borders/SCHEMA_13_INTEGRATION_SPEC.md`](../borders/SCHEMA_13_INTEGRATION_SPEC.md).
- **Target level band (`BM24_RECONCILIATION.md`):** **Levels 6–10** (SRD 5.2 XP thresholds p. 23: L6 = 14,000; L7 = 23,000; L8 = 34,000; L9 = 48,000; L10 = 64,000 XP/hero). Supports any legal 1–4 hero SRD 5.2 composition across all 12 shipped classes (L1–L12 progression & L0–L6 spells + Spell Scrolls already shipped).

### 1.3 Strict Lore, Design & Safety Locks
1. **Greywood ≠ Brotherhood of the Raven:** Greywood Court (`0804`/`0913`) and Blackmarsh Rangers (`0407`) are distinct from the supremacist Brotherhood of the Raven (`1807`/`1905`).
2. **Kinkaris `2109` Contradiction Locked Pending Grill:** Neither `creatures_raven.py` nor runtime/prose fixes Kinkaris's alignment/CR/role until Phase R1 Grill resolves L371 vs. L372.
3. **No Giant Whole-Population Combats:** Never spawn 158 elves, 200 slaves, 105 Bateaters, or 243 Bloodcrushers into one battle. Every large site uses bounded tactical encounters (`<= 6–8` foes per fight), tribute-chain disruption, faction-split negotiation, or slave-uprising abstractions.
4. **No Downscaling:** Exact SRD 5.2 **Hydra** (CR 8, 3,900 XP, p. 297) and L6–10 leaders retain full rules lethality; non-lethal scouting, sabotage, Fire-gear preparation, and retreat provide viable survival paths without nerfing stat blocks.
5. **Scytheback (`2105`) & `rumor.bm.13` Boundaries:** Scytheback remains alliance intelligence/consequence backdrop only; `rumor.bm.13` stays untouched and `false`.

---

## 2. Source Coverage: Literal Facts vs. Authored Additions & Gaps

| Source Anchor | Literal Source Facts (Verified) | Authored Additions Needed for Playability (Slice 1 / Slice 2) | Engine Consumer Status / Gap |
| --- | --- | --- | --- |
| `1602` Wessex Keep (RTF L340–342) | Bedewald the Atheling (`Ftr6, L`), 50 men; easternmost Ostrobard outpost; Duke Caedwine's disciplined eldest son; patrols `1701` hydra edge. | Entry hook / patrol briefing at Wessex Keep border camp; supply cache (torches/oil/alchemist's fire info); witness turn-in & partial/full commission settlement (no 50-man garrison battle). | Reuses K1/K3 pattern (`k1_factions`, `k3_travel`); new `faction.bm.ostrobards` descriptor. |
| `1701` Hydra Cave (RTF L345–346) | Eight-headed hydra (`8 HD`) in cave beneath rocky outcropping; patrolled by `1602`. | Measured cave mouth & subterranean pool/ledge approach (`scouting_outcome`, Fire-prep cues, pre-combat retreat); **X1 note on "eight-headed" vs SRD 5.2 Hydra's 5 starting heads** (see §3 below — exact SRD 5.2 Hydra starts at 5 heads and grows 2-for-1 up to 8+ if not suppressed by Fire!). | **GAP (Phase R2):** `Hydra` missing from `srd/monsters*.py`; needs `Multiple Heads`, `Reactive Heads`, Fire suppression, and `Alchemist's Fire` / `Oil` non-spell Fire gear. |
| `1905` Rinisar's Camp (RTF L359–360) | Encampment of 15 Raven elves led by **Rinisar Anothil** (`Ftr 2/Mu 2`), plotting to rouse the `1701` hydra and drive it southwest against Ostrobard lands. | Bounded camp layout (perimeter pickets, central command fire/herding drums & drive-plan ledger), `hook_triggered` drive-clock, sabotage/steal-drive-horns noncombat route, bounded vanguard/command fights (split 15 elves cleanly, never 15 at once unless alerted). | Reuses `AwayClockState` (`hook_triggered`) pattern; new `Rinisar Anothil` + Raven elven scout/warrior blocks. |
| `2109` Tribute Place (RTF L371–373) | Crude heap of stones keep; **Kinkaris** (`Ftr6, L, Orc; 20 orcs` vs. `Ftr7, Orc, C; guards Ftr 3, Orc`) collecting annual Raven tribute from `1911` & `2207`. | Authored keep yard & tribute storehouse; **Grill Q2 resolves Kinkaris contradiction**; tribute ledger/intercept, bribery/parley with Suduk's resentment, or bounded keep assault (never 20 guards in 1 wave). | **BLOCKED ON GRILL Q2** for Kinkaris stats/characterization; needs Orc-species-tagged SRD Humanoid templates. |
| `1911` Bateater Caves (RTF L361–362) | Cave network of 105 Bateater orcs (`1 HD`), tributary to Raven (`1807`). | Border cave parley / tribute-refusal persuasion, hostage/scout probe, or bounded border skirmish (`<= 6` foes). | Large-force abstraction (`LargeForceState` pattern); no 105-unit spawn. |
| `2207` Bloodcrusher Caves (RTF L380–381) | Cave network of 243 Bloodcrusher orcs; **King Suduk** (`Ftr 8`) & shaman **G'mung** (`Mu6`); Suduk resents Raven tribute and hates Kinkaris (`2109`). | Outer war-council ledge for parley / anti-Kinkaris pact / tribute diversion OR bounded honor-guard confrontation; optional `2306` Taldane skirmish hook. | Large-force abstraction + `King Suduk` / `G'mung` blocks + diplomatic state flags. |
| `1807` Raven HQ (RTF L351–354) | Forest ravine/hill network; 2,000-yr supremacists; 158 Elves + 200 mostly-orc slaves; **Autarch Elana** (`Ftr4/Mu8`) has minimal authority and continually brokers compromises between rival commanders. | Bounded outer ravine watch, slave-work-stockade (`200` slaves abstracted as revolt/distraction meter & freed-leader witness), rival-commander split (exploit Elana's lack of authority to turn factions against each other or extract captives), bounded Elana parley/confrontation; `2105` Scytheback dispatch note (lore hook only). | Captivity/revolt & rival-commander compromise mechanics (scoped via **Grill Q1 & Q3**). |
| `blackmarsh.rumor.12` (RTF L138) | *"Beware of those who march underneath the Raven's wings (T)."* | Tracked in epistemic ledger (`rumor_heard` → `verified_true` / `witnessed` upon encountering `1905` Raven banner/orders); distinct from `rumor.bm.13` (stays `false`). | Reuses `k1_factions` epistemic status pattern. |

---

## 3. Exact SRD 5.2 Creature & Fire-Gear Mapping (`rules/SRD_CC_v5.2.pdf`)

All creature data and combat mechanics derive **exclusively** from `rules/SRD_CC_v5.2.pdf`:

### 3.1 Exact Unmodified SRD 5.2 Stat Blocks
- **Hydra** (Monsters → Hydra, p. 297): Huge (`3×3`) Monstrosity, AC 15, HP 184 (`16d12+80`), Speed 40 ft / Swim 40 ft, Initiative +4, CR 8 (3,900 XP, PB +3), STR 20 (+5), DEX 12 (+1), CON 20 (+5), INT 2 (-4), WIS 10 (+0), CHA 7 (-2), Perception +6, Darkvision 60 ft, Immune to Blinded/Charmed/Deafened/Frightened/Stunned/Unconscious.
  - *Exact `Multiple Heads` (p. 297):* Starts with 5 heads; whenever it takes `>= 25` damage on a single turn, 1 head dies; dies if all heads are dead; at the end of each of its turns when at least 1 head lives, grows 2 heads per head that died since its last turn **unless it has taken Fire damage since its last turn**, regaining 20 HP when it grows new heads. *(Note: RTF `1701` calls it "an eight-headed hydra"; in SRD 5.2, a standard 5-head Hydra reaches 7–9 heads naturally after 1–2 unsuppressed severances, OR an authored "roused 8-head state" can be checked if desired — standard unmodified 5-head CR 8 Hydra is the clean baseline, with any wounded/roused head-count note documented explicitly.)*
  - *Exact `Reactive Heads` (p. 297):* 1 extra Reaction per head beyond 1, usable only for Opportunity Attacks.
  - *Exact `Multiattack` & `Bite` (p. 297):* Makes `living_heads` Bite attacks (`+8`, reach 10 ft, `1d10 + 5` Piercing).
- **Humanoid & Orc Base Templates (no "Orc" monster block in SRD 5.2 pp. 250–361; use exact SRD 5.2 Humanoid templates + SRD 5.2 Orc Species p. 86 / Elf Species p. 85 traits where appropriate):**
  - **Scout** (p. 319, CR 1/2, 100 XP) — Raven perimeter scouts & Ostrobard border rangers (`+Elf` Fey Ancestry/Trance).
  - **Warrior Infantry** (p. 333, CR 1/8, 25 XP) & **Warrior Veteran** (p. 334, CR 3, 700 XP, Parry +2) — Raven elf troopers (`1905`/`1807`) & elite Orc guards (`2109`).
  - **Knight** (p. 299, CR 3, 700 XP, Parry +2) — Bedewald's sworn Ostrobard knights / Raven elite blades.
  - **Tough** (p. 329, CR 1/2, 100 XP, Pack Tactics) & **Tough Boss** (p. 329, CR 4, 1,100 XP, Pack Tactics, Push 10 ft) — Orc tribal levies & bruisers (`1911`/`2207`/`2109`).
  - **Berserker** (p. 260, CR 2, 450 XP, Bloodied Frenzy) — Bloodcrusher shock fighters / Taldane `2306` context.
  - **Mage** (p. 302, CR 6, 2,300 XP) — Exact SRD 5.2 wizard chassis (`G'mung` `Mu6` baseline + Orc traits).
  - **Gladiator** (p. 286, CR 5, 1,800 XP, 3 attacks + Shield Bash + Parry +3) — Commander chassis (`King Suduk` `Ftr 8` / `Kinkaris` candidate).
  - **Assassin** (p. 257, CR 8, 3,900 XP, Evasion + Cunning Action) & **Cultist Fanatic** (p. 275, CR 2, 450 XP) & **Priest** (p. 313, CR 2, 450 XP) — Raven strike officers / commanders.

### 3.2 X1 Reviewed Conversions (Pending Grill Q1/Q2/Q4)
- **Rinisar Anothil (`1905` — `Ftr 2/Mu 2`, Elf):** SRD 5.2 has no Ftr2/Mu2 NPC block; X1 conversion as **CR 3–4 Elf Eldritch Skirmisher** (e.g., AC 16, HP ~52–65, Multiattack 2 longsword/shortbow + cantrip/L1–2 spells *Shield*, *Misty Step*, *Burning Hands* or *Magic Missile* — fitting `Ftr 2/Mu 2` and L6–7 slice pacing without downscaling).
- **King Suduk (`2207` — `Ftr 8`, Orc):** X1 conversion built cleanly on `Gladiator` (CR 5, p. 286) + `Tough Boss` + Orc `Adrenaline Rush` & `Relentless Endurance` (p. 86) → **CR 6–7 Orc Warlord** (exact stats grounded in SRD 5.2 tables).
- **G'mung (`2207` — `Mu6`, Orc):** Exact SRD `Mage` (CR 6, p. 302) with Orc species traits (`Darkvision 120 ft`, `Relentless Endurance`, `Adrenaline Rush`) or curated tribal spell swap (*Fireball*, *Invisibility*, *Hold Person*, *Shield*).
- **Kinkaris (`2109` — Source Contradiction L371 `Ftr6, L` vs L372 `Ftr7, C`):** **HELD PENDING GRILL Q2.**
- **Autarch Elana (`1807` — `Ftr4/Mu8`, Elf):** X1 **CR 8–9 Arcane Commander** built on `Mage`/`Archmage` (p. 302) + `Knight`/`Gladiator` martial chassis (or scoped to Slice 2 per Grill Q1).

### 3.3 Non-Spell Fire Gear (SRD 5.2 pp. 94, 98–100, 178)
To ensure parties **without** Wizard/Sorcerer/Druid Fire spells can still suppress Hydra head regrowth fairly in X2 balance testing:
- **Torch** (p. 100): already in `srd/carried_light.py` (`torch_profile`, `1 Fire` melee hit).
- **Alchemist's Fire** (p. 94, 50 GP, 1 lb): replace 1 Attack to throw within 20 ft; DEX save (`DC 8 + DEX + PB`) → `1d4 Fire` + **Burning** hazard (`1d4 Fire` at start of each turn until extinguished, p. 178).
- **Oil** (pp. 98–99, 1 SP, 1 lb): replace 1 Attack within 20 ft (DEX save `DC 8 + DEX + PB`) to coat target (`+5 Fire` extra on next Fire hit within 1 min), OR Utilize to douse 5-ft square (`5 Fire` for 2 rounds when lit).

---

## 4. Asset Audit (Read-Only against `assets_index.json`)

- **Reusable existing assets:** `ranger`, `elf_mage`, `elf_rogue`, `fighter`, `bandit_short_sword`, `river_bandit`, `human_male_fighter_two_handed_sword`, `human_female_cleric`, and generic forest/dungeon props.
- **Missing Raven assets (specified in Phase R5 `ART_SPECS.md`; zero `assets_index.json` edits in Phase 1):**
  - **Hydra (`hydra`, Huge `3×3`):** 4-pose 8-dir `2048×256` RGBA sheets (`idle`, `attack`, `defend`, `hit`) + `384×512` 3:4 portrait.
  - **Orc combatants (`orc_warrior` / `orc_boss`, Medium `1×1`):** 4-pose 8-dir sheets + portraits.
  - **Named speaking NPC HUD portraits (`384×512`):** `Bedewald the Atheling`, `Rinisar Anothil`, `Kinkaris`, `King Suduk`, `G'mung`, `Autarch Elana` (as scoped by Grill).
  - **Scene & Site Map Paintings (`1536×1024` RGB):** Raven region overview + 1 scene per playable node (`1602` border camp, `1701` hydra cave mouth/interior, `1905` Raven camp, `2109` Tribute Place, `2207`/`1911` orc caves, `1807` Raven HQ as scoped by Grill).

---

## 5. Division of Labor (A / B / C) & Phase Dependencies

Capability labels: **A** = strong reasoning / SRD interpretation / X2 balance / writing / contracts; **B** = bounded tests / catalogs / packaging; **C** = image generation & pixel QA (optional post-code/tests only if quota permits). Single-agent execution discloses same-agent review.

| Task ID | Status | Deliverable & Exclusive Write Scope | Role | Depends On | Acceptance Evidence | Reviewer |
| --- | --- | --- | --- | --- | --- | --- |
| **R0** | **Done** | Isolated worktree `c:\Users\big10\projects\tactical-engine-raven` (`feat/blackmarsh-raven`) + `docs/adventures/blackmarsh/raven/PLAN.md` | A | Source/SRD reconnaissance | Zero edits outside Raven paths; exact SRD p. 297/94/98/100/86/humanoid citations verified | A (same-agent) |
| **R1** | **Done** | Focused Grill (4 questions) + `docs/adventures/blackmarsh/raven/GRILL_DECISIONS.md` | A + User | R0 | User approved all 4 recommendations: Two-slice Phase 1 (Slice 1 Hydra Crisis `1602`/`1905`/`1701` + Slice 2 Tribute Network & Raven HQ `1911`/`2109`/`2207`/`1807`), dual-reputation `Ftr7` Chaotic Kinkaris masking behind Lawful Raven commission, 3-lever bounded revolt/tribute/faction-split model, optional L6+ entry with near-full noncombat XP parity | User |
| **R2** | **Done** | `engine-backend/srd/creatures_raven.py` + `tests/test_creatures_raven.py` | A | R1 (locked) | Exact SRD 5.2 Hydra (`Multiple Heads`, `Reactive Heads`, Fire suppression), non-spell Fire gear (`Alchemist's Fire`, `Oil`), Orc/Raven blocks + 6/6 unit tests PASS | A (same-agent) |
| **R3** | **Done** | `engine-backend/adventure/raven_balance.py` + `X2_BALANCE_REVIEW.md` + `tests/test_raven_x2_balance.py` | A / B | R2 | 12,800 seeded trials across 64 cells × 4 L6–10 comps (incl. 2 zero-Fire-spell builds) + 6/6 balance tests PASS | A (same-agent) |
| **R4** | **Done** | `MANUSCRIPT.md`, `CONTRACTS.md`, `EXPECTATIONS.json`, `proposed_bindings.json`, `proposed_presentation.json`, `docs/writing/blackmarsh-raven*.md`, `content/text/blackmarsh_raven*.yaml`, `adventure/raven_operations.py`, `adventure/fixtures/development/blackmarsh_raven*.yaml`, `test_raven_*.py` | A writing + A/B runtime | R1–R3 | `scripts/text_assets.py` PASS (`118` approved assets); `scripts/check_invariants.py` PASS; `24/24` pytest across 5 Raven suites PASS (`GameSession` live Fireball/Wall of Fire rehearsal included) | A (same-agent editorial pass) |
| **R5** | **Done** | `ART_SPECS.md` + `INTEGRATION_HANDOFF.md` | A | R4 | Complete art reuse/commission briefs, exact sequential merge patches, and honest Verification Scope Matrix written | A (same-agent) |
| **R6** | **Done** | Phase 1 isolated verification & local `[skip ci]` commit (`e6730687`) on `feat/blackmarsh-raven` | A / B | R5 | Phase 1 tests passing strictly within exclusive Raven ownership; zero remote push | A (same-agent) |
| **R7 (Phase 2)** | **Done (Art Partially Quota-Paused)** | Live engine/SRD/K1/K3/campaign/UI/Hydra+Raven art integration & `:8097`/`:3097` + `:8098`/`:3098` Playwright QA on `feat/blackmarsh-raven` | A + C | R6 + `5800427c` | Shared Hydra combat traits (`Multiple Heads`, `Reactive Heads`, Fire suppression, `Alchemist's Fire`, `Oil`, `Extinguish Flames`, `Parry`, Orc `Relentless Endurance`, `Warchief's Roar`, 3×3 reach/chase), `k1_factions` & `k3_travel`, `campaign_packages` + `campaign_arcs` + `RavenArcWorkspace`, native `3×3` `hydra` 4 poses + portrait, all **9/9** Raven HUD/dialogue portraits & **19/19** bespoke scene/variant/map paintings (`733` manifest keys, `1466/1466` decoded images), staged source-only `autarch_elana` `idle`+`attack`, live Playwright QA, & full `315`-file backend verification PASS | A (same-agent) |

**Critical path:** `R0 (done) → R1 (Grill) → R2 (SRD Hydra + creatures + Fire gear) → R3 (X2 balance) → R4 (narrative + text catalog + standalone runtime + tests) → R5 (art specs + integration handoff) → R6 (isolated commit e6730687) → R7 (Phase 2 combat/campaign/UI/portraits/scenes integrated; 315/315 backend & live QA PASS; sequential sprite sheets queued on quota)`.

---

## 6. Acceptance Matrix (Phase 1 Isolated Scope vs. Phase 2 Integrated Gate)

| Check / Route | Scope in Phase 1 (`feat/blackmarsh-raven`) | Phase 2 Status (`master` Merge Ready) |
| --- | --- | --- |
| SRD 5.2 creature & Fire-gear mechanics (`test_creatures_raven.py`, `test_raven_live_combat_traits.py`) | Pure resolvers + `GameSession` combat rehearsal | **Done** (`game.py` / `game_monsters.py` / `combat.py` / `ai.py` live turn-loop & `3×3` footprint hooks wired) |
| Quantitative X2 lethality & Fire-suppression balance (`test_raven_x2_balance.py`) | 12,800 seeded Monte Carlo trials across 4 L6–10 comps | **Done** (all 4 comps incl. non-Fire-caster viable via Wessex Fire gear) |
| Standalone & integrated campaign routes, K1/K3, Schema-13 (`test_raven_*.py`) | Development YAML + `EXPECTATIONS.json` + Schema-13 round-trip | **Done** (`blackmarsh_raven_slice1` & `slice2` mounted in `campaign_packages.py` + `campaign_arcs.py`) |
| Text catalog & repo invariants (`text_assets.py`, `check_invariants.py`, freezes) | 118 SHA-256 text assets + legal checks | **Done** (`verify.py` non-backend checks PASS, zero frozen edits) |
| Art assets & live Playwright Check B/C + earned L6–10 UI playthrough | `ART_SPECS.md` | **Done for Hydra `3×3`, all `9/9` portraits, and all `19/19` scenes/maps**; bespoke §3 humanoid sprites (`autarch_elana` `defend`/`hit` + `king_suduk`/`kinkaris`/`orc_warrior`) remain queued behind humanoid stand-ins |

---

## 7. Current Status Snapshot (12 December 2026): Done vs. Still Missing

### Done (Verified on `feat/blackmarsh-raven`, `f8a8cf65`)
- [x] **Exact SRD 5.2 Creatures, Live Hydra Mechanics & Fire Gear (`srd/creatures_raven.py`, `game.py`, `game_monsters.py`, `combat.py`, `ai.py`, `srd/abilities.py`, `srd/effects.py`, `srd/opportunity.py`):** Exact CR 8 Huge (`3×3`, `10 ft` reach) `Hydra` (**Multiple Heads** `25+` turn damage severance, **+2 heads / +20 HP** turn-start regrowth suppressed only by Fire since last turn, death at `0 HP` or `0` heads, **Reactive Heads** extra OAs), `Alchemist's Fire` (p. 94) + `Burning` hazard (p. 178), `Flask of Oil` (pp. 98–99, `+5 Fire`) Extra Attack replacement + `Extinguish Flames`, `Parry`, Orc `Relentless Endurance` (p. 86), `Pack Tactics`, `Warchief's Roar`, `?check=hydra` demo, and full `3×3` `occupied_cells` reach/AI chasing.
- [x] **Quantitative X2 Balance Proof (`adventure/raven_balance.py`, `X2_BALANCE_REVIEW.md`):** `12,800` seeded Monte Carlo trials across 4 L6–10 party compositions (including non-Fire-spell builds using Wessex oil/torches/alchemist's fire) without downscaling SRD 5.2 creatures.
- [x] **Schema-13 K1/K3 Integration, Normal Campaign & Painted UI (`k1_factions.py`, `k3_travel.py`, `campaign_packages.py`, `campaign_arcs.py`, `RegionalArcPanels.tsx`, `CampaignHUD.tsx`):** `faction.bm.raven` & `faction.bm.ostrobards` kept strictly separate from `faction.bm.greywood_court`; `rumor.bm.12` verified true, `rumor.bm.13` untouched, `2105` Scytheback scoped to background intel; `clock.bmr.hydra_drive`, Wessex shared fire-gear bag persistence, bounded large-force skirmishes (`1911`/`2207`/`1807`), `118` SHA-256 reviewed text assets, and `RavenArcWorkspace` UI controls.
- [x] **Completed & Live-Verified Artwork (`assets_index.json` `733` keys, `1466/1466` decoded images):**
  - Native Huge `3×3` **`hydra`** 4-pose `2048×256` RGBA spritesheets (`idle`/`attack`/`defend`/`hit` with `void_seeds.json`) + `hydra_portrait.png`.
  - **All `9/9` bespoke `384×512` 3:4 Raven HUD & dialogue portraits** (`bedewald_atheling`, `rinisar_anothil`, `hydra`, `bateater_elder`, `kinkaris`, `king_suduk`, `shaman_gmung`, `tarn`, `autarch_elana`) wired under `NPC_PORTRAITS` & `RAVEN_PORTRAITS`.
  - **All `19/19` bespoke `1536×1024` maps, scenes & continuity state variants** (`raven_region_map`, `raven_hq_map`, `wessex_keep`, `rinisar_ridge`, `rinisar_camp` + `_split` / `_cleared`, `hydra_approach`, `hydra_cave` + `_cleared` / `_sealed`, `bateater_hollow`, `tribute_gate`, `tribute_hall`, `bloodcrusher_ledge`, `taldane_ridge`, `raven_ravines`, `raven_stockade`, `elana_sanctum`), leaving zero Borders/Legacy stand-in images in `RAVEN_SCENES`.
- [x] **Local Test & Live Browser Verification:** Full `315`-file backend pytest sweep (`5,733` passed, `3` skipped across `task-1868` `7/8` workers + `task-1873` Worker-4 `-j 4` follow-up), full `verify.py --without-backend` checks, and isolated Playwright visual QA on `:8097`/`:3097` (`?check=hydra` 4 yaws × 4 poses + `1701` Hydra combat) and `:8098`/`:3098` (`12`-screen showcase of `1602`–`1807` portraits, scenes, and `raven_hq_map-v1.png`, `0` console/HTTP/broken-image errors).

### Still Missing / Queued Follow-Ups
- [x] **All `ART_SPECS.md` §3 Bespoke 8-Direction Combatant Spritesheets Complete & Deployed (Updated 14 December 2026):**
  - [x] **`autarch_elana`** (`1807` Boss), **`kinkaris`** (`2109` Boss), **`king_suduk`** (`2207` Boss), and **`orc_warrior`** (`orc_raider` / `orc_berserker` / `orc_guard_veteran` / `orc_bruiser`): all `4×8` `2048×256` binary-alpha pose sheets (`idle`/`attack`/`defend`/`hit`) + `384×512` HUD portraits indexed in `assets_index.json` (`806` keys), synced via `scripts/sync_assets.py --write`, wired into `UnitKind` / `?check=autarch_elana` / `?check=kinkaris` / `?check=king_suduk` / `?check=orc_warrior` / `RAVEN_PHASE1_KINDS`, and live-Playwright Check B/C verified (`0` errors).
- [x] **Scene Continuity State Browser Click-Through (Verified 26 December 2026):** All 4 continuity variant scenes (`rinisar_camp_split-v1.png`, `rinisar_camp_cleared-v1.png`, `hydra_cave_sealed-v1.png`, `hydra_cave_cleared-v1.png`) were triggered end-to-end via live Playwright browser clicks on isolated ports (`:3097`/`:8097`) and visually inspected at both `1366×768` and `1920×1080` (`8` PNGs read, `0` console/HTTP/broken-image/overflow errors). Live click-through also caught and fixed 2 gameplay bugs (`sabotage_1905_camp` party oil-store draw in `adventure/raven_operations.py` + `campaign_arcs_raven.py`, and `rv:seal_hydra` RNG state persistence in `campaign_arcs_raven.py`) with regression tests in `engine-backend/tests/test_raven_integrated_api_and_combat.py`.
- [ ] **Hosted CI Verification After Pre-2027-01-01 Freeze:** Pre-2027 commits push cleanly with `[skip ci]`; full hosted GitHub Actions `Verify` awaits post-2027-01-01 re-enablement.

---

## Attribution

Blackmarsh setting and cartography: Robert S. Conley, copyright 2011, Bat in the Attic Games; supplied Blackmarsh manuscript, licensed under Creative Commons Attribution 4.0 International (CC BY 4.0).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
