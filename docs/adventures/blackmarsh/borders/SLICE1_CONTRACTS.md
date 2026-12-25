# Blackmarsh Borders Slice 1 — State, Travel, Faction & Reward Contracts

Version: `1` (10 December 2026). Companion input: [`SLICE1_MANUSCRIPT.md`](SLICE1_MANUSCRIPT.md).

## 1. Identity & Entry Contract
- Campaign: `blackmarsh`; package ID: `blackmarsh_borders_slice1`, version `1`.
- Entry: **Strictly optional** from Castle Blackmarsh (`0913`) alongside `blackmarsh_botanical` (`0814`) and `blackmarsh_atacyl` (`0918`/`1214`). Zero prerequisite completion gates.
- Target level band: **L5–L6** (earned continuation; works for any legal 1–4 hero party).
- All time advances strictly on committed game rounds (`ROUNDS_PER_HOUR = 600`, `ROUNDS_PER_LONG_REST = 4,800`, `ROUNDS_PER_DAY = 14,400`). Wall-clock time never ticks clocks.

## 2. Location Graph & K3 Travel Legs

| Route / Leg ID | Origin → Destination | Mode | Distance / Duration | Cost & Interrupt |
| --- | --- | --- | --- | --- |
| `leg.bm.0913_to_0912` | `loc.bm.harbor` ↔ `loc.bmb1.fishing_dock` | `coastal_charter` | 1 hex (5 mi) / 2 hr (1,200 rounds) | 5 gp charter; 0% interrupt |
| `leg.bm.0913_to_1113` | `loc.bm.harbor` ↔ `loc.bmb1.inuacus_gate` | `overland_road` | 2 hexes (10 mi) / 4 hr (2,400 rounds) | 1 day rations; 10% road outriders |
| `leg.bm.0913_to_0407` | `loc.bm.harbor` ↔ `loc.bmb1.blackoak_gate` | `overland_wilderness` | 7 hexes (35 mi) / 2 days (28,800 rounds) | 2 days rations; 20% frontier raiders |
| `leg.bm.0407_to_0702` | `loc.bmb1.blackoak_gate` ↔ `loc.bmb1.caravan_ridge` | `overland_wilderness` | 6 hexes (30 mi) / 2 days (28,800 rounds) | 2 days rations; guaranteed 2-mile smoke distant warning (`spotted_distant`, no ambush) |
| Local edges (within each site) | Gate/Hall/Stores, Dock/Tower, Ridge/Wagons/Hollow | Local movement | 1 minute (10 rounds) | Free |

## 3. Independent Quests & Once-Only Reward Budget (20,000 Party XP Full Route)

| Reward Event ID | Trigger & Variants | Party XP | Party GP | K1 Standing Deltas |
| --- | --- | --- | --- | --- |
| `reward.bmb1.troll_wagon_pack` | Slay 2 Trolls at `caravan_wagons` (`srd_ref: Troll` ×2, p. 330) | 3,600 | 0 | — |
| `reward.bmb1.troll_prowlers` | Slay 2 perimeter Trolls at `caravan_hollow` (`srd_ref: Troll` ×2) | 3,600 | 0 | — |
| `reward.bmb1.troll_carrion_pair` | Slay final 2 Trolls (`combat`: 3,600) OR fire-drive them off after Wagon Pack slain (`driven_off`: 2,400) | 3,600 / 2,400 | 0 | — |
| `reward.bmb1.caravan_settlement` | Report to Sinerian at `0407`: `full` (all 6 cleared + ledger) / `driven_off` (driven off + ledger) / `partial` (ledger only) | 3,200 / 2,400 / 1,400 | 180 / 130 / 75 | `faction.bm.rangers` +25 / +15 / +10 |
| `reward.bmb1.shore_scouts` | Resolve `encounter.bmb1.shore_scouts` (1 Warrior Veteran, 2 Scouts, 2 Bandits) by combat or deterrence | 950 | 0 | — |
| `reward.bmb1.signal_settlement` | Verify `signal.bm.0912.south_tower` relay to `0913`/`1113` (`secured`: 2,250; `relayed_only`: 1,200) | 2,250 / 1,200 | 120 / 60 | `faction.bm.greywood_court` +15, `faction.bm.inuacus` +10 |
| `reward.bmb1.causari_inquiry` | Refute `rumor.bm.10` + verify `fact.bm.1113.causari_lawful_advocacy` + file witness report (`truthful` / `slanted` / `omitted`) | 2,800 / 2,000 / 1,200 | 100 / 80 / 40 | Truthful: `inuacus` +20, `greywood_court` +15, `rangers` +10. Slanted: `greywood_court` +5, `inuacus` -25, `rangers` -10. Omitted: `inuacus` +5. |

- **Full Route Total:** `3,600 + 3,600 + 3,600 + 3,200 + 950 + 2,250 + 2,800 =` **20,000 party XP** (5,000 XP/hero for 4 heroes), **400 gp** total.
- **Equipment & Rewards Compliance (`docs/equipment-rewards.md`):**
  - Humanoid enemies (`encounter.bmb1.shore_scouts`) drop only their exact SRD 5.2 recoverable gear (`splint`, `greatsword`, `heavy_crossbow`, `leather`, `longbow`, `shortsword`, `scimitar`, `light_crossbow`) when slain; living/deterred foes retain gear.
  - Trolls carry no manufactured gear.
  - One optional hidden cache (`cache.bmb1.caravan_strongbox`, DC 14 Perception, persisted rolls, no retry spam) with regional pool `["breastplate", "longbow", "alchemists_fire", "oil_flask"]`.
  - Essential quest item `item.bmb1.muncaester_ledger` (weight 2 lb) sits on a reliable non-hidden route after clearing `caravan_wagons` — never locked behind a one-shot Perception roll.

## 4. K1 Epistemic & Standing Invariants
- `rumor.bm.10` and `rumor.bm.13` have `canonical_truth = "false"` and can **never** reach `verified_true` or `witnessed`.
- Refuting `rumor.bm.10` requires inspecting `bmb1.document.inuacus_muster` AND speaking with Sir Causari.
- K1 standing discounts apply to Doran's Quartermaster shop at `loc.bmb1.blackoak_stores` (`allied` 0.80×, `cordial` 0.90×, `neutral` 1.00×, `wary` 1.15×, `hostile` 1.30×) and `cordial`+ Rangers standing unlocks Sinerian's scouting notes (`bmb1.sinerian.ranger_intel`), without ever blocking core road/charter travel.

## 5. K3 Clocks, Signals & Camp Spell Invariants
- `clock.bm.0912.raider_watch` and `clock.bm.0107.sigrun_march` start `dormant` (`hook_triggered`) and never tick until activated by their authored hook.
- `signal.bm.0912.south_tower` transitions `unlit → lit → relayed` after 30 committed rounds, notifying `0913` and `1113`.
- Wilderness camping at `loc.bmb1.caravan_ridge` follows strict SRD 5.2 rules:
  - `Tiny Hut` blocks random night ambushes completely.
  - `Rope Trick` blocks Short Rest interrupts.
  - `Alarm` prevents `party_surprised` on camp interrupts.
  - `Goodberry` (1 berry/hero/day) and `Create Food and Water` (24 hr for <=15 Humanoids) satisfy daily rations without spending mundane supplies.
