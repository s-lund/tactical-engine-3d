# Blackmarsh — Raven Pressure & Resistance: Grill Decisions (Phase 1)

Date: 11 December 2026  
Worktree / Branch: `c:\Users\big10\projects\tactical-engine-raven` (`feat/blackmarsh-raven`)  
Status: **User-Approved Lock** — governs all Phase 1 creature blocks (`srd/creatures_raven.py`), X2 balance modeling (`adventure/raven_balance.py`), narrative/contracts (`MANUSCRIPT.md`, `CONTRACTS.md`, `content/text/blackmarsh_raven.yaml`), standalone deterministic runtime (`adventure/raven_operations.py`), and art specs (`ART_SPECS.md`).

---

## Approved Decisions

| # | Topic | Approved Option | Key Mechanical & Narrative Consequences |
| --- | --- | --- | --- |
| **Q1** | **Slice 1 vs. Slice 2 Scope** | **Two-slice Phase 1: Slice 1 Hydra Crisis (`1602`, `1905`, `1701`) + Slice 2 Tribute Network & Raven HQ (`1911`, `2109`, `2207`, `1807`)** | Phase 1 delivers **both** connected slices inside `feat/blackmarsh-raven`: **Slice 1** opens at Bedewald's Wessex Keep border camp (`1602`) and tracks Rinisar Anothil's 15-elf hydra-driving plot (`1905`) + the eight-headed Hydra cave (`1701`); **Slice 2** continues seamlessly (via `from_slice1_snapshot()` OR standalone L7–8+ entry) into the Orc tribute network (`1911` Bateaters, `2109` Kinkaris's Tribute Place, `2207` King Suduk & G'mung's Bloodcrushers) and the Brotherhood of the Raven HQ (`1807` Autarch Elana, rival commanders, and 200 mostly-orc slaves). |
| **Q2** | **`2109` Kinkaris Source Contradiction (`RTF L371` vs. `L372`)** | **Dual-reputation `Ftr7` Chaotic warlord masking behind a Lawful Raven commission** | Mechanically **CR 6 (`Ftr7` Chaotic Orc Warlord)** built on SRD 5.2 Gladiator + Orc species traits; personally greedy, brutal, and hated by King Suduk (`2207`). Uses Raven-issued *"Lawful Tribute Collector"* credentials (`L371`) as cover at the Tribute Place gate. Unlocks three routes: (1) expose Kinkaris's tribute-skimming ledger to Suduk or Raven superiors, (2) blackmail/leverage him into standing down or turning blind eye to Orc defection, or (3) defeat him and his `Ftr 3` Orc guards in bounded combat. |
| **Q3** | **Captivity, Tribute & Large-Force Mechanics (`1807`, `1911`, `2207`)** | **Bounded 3-lever deterministic model (Tribute-Chain Disruption + Slave-Revolt Meter `0–3` + Autarch Elana Rival-Commander Split)** | Never spawns 100+ units (`158` Elves, `200` slaves, `105` Bateaters, `243` Bloodcrushers). Instead: (a) breaking/flipping `2109` tribute and winning `1911`/`2207` Orc backing cuts Raven external levies and patrol strength; (b) infiltrating `1807` work-stockades and arming/freeing slave cells raises a deterministic **Slave-Revolt Meter (`0..3`)** that pins down the bulk of the 158 elves off-grid; (c) exploiting Autarch Elana's weak coalition splits rival commanders (`Shadow-Wing` infiltrators vs. `Ash-Spear` line officers), enabling targeted `<= 6–8`-foe encounters, prisoner extraction, or forced compromise/surrender with Elana. |
| **Q4** | **Entry Policy, Level Band & Noncombat XP Parity** | **Optional L6+ entry from `0913`/`1602`, `L6→L8` Slice 1 & `L8→L10` Slice 2, near-full noncombat/sabotage XP parity** | Strictly optional arc from Castle Blackmarsh (`0913`) or Wessex Keep (`1602`) with zero hard prerequisite gate on Borders (`0407+`) or Atacyl's Legacy (`0918`/`1214`). Sabotaging `1905` drive-horns/beacons, negotiating Orc tribute treaties, exposing Kinkaris, and splitting Raven's coalition grant `85–100%` of combat XP via **mutually exclusive once-only reward locks** (zero double-dipping). Combined Slices 1 + 2 XP budget carries a 4-hero L6 party across `L6 → L8 → L10` cleanly. |

---

## Strict Source & Isolation Locks Preserved

- **Greywood ≠ Brotherhood of the Raven:** Greywood Court (`0804`/`0913`) and Blackmarsh Rangers (`0407`) stay completely separate from the supremacist Brotherhood of the Raven (`1807`/`1905`).
- **No Downscaling:** Exact SRD 5.2 **Hydra** (CR 8, p. 297: 184 HP, 5 heads, 25+ damage/turn severance, 2-for-1 head regrowth + 20 HP heal unless Fire damage taken, Reactive Heads) and L6–L10 commanders keep full intended danger.
- **Scytheback (`2105`) Boundary:** Appears strictly as recovered alliance intelligence in `1807`/`1905` — never becomes a playable Dragon encounter in this arc.
- **False Rumor 13 Boundary:** `rumor.bm.13` stays untouched and `false`; `rumor.bm.12` (*"Beware of those who march underneath the Raven's wings"*) stays `true`.
- **SRD 5.2 Exclusivity & Attribution:** All mechanics cite `rules/SRD_CC_v5.2.pdf` exclusively; verbatim CC-BY-4.0 notice preserved in `NOTICE`; zero Wizards trademarks.
- **Parallel Isolation:** Zero edits outside exclusive Raven paths in `c:\Users\big10\projects\tactical-engine-raven`.
