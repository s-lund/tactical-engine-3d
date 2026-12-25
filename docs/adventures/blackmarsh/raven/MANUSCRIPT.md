# Blackmarsh — Raven Pressure & Resistance (L6–10): Narrative Manuscript

Version: `1.0` (11 December 2026)  
Package Scope: Phase 1 — **Slice 1 (*Hydra Crisis*: `1602`, `1905`, `1701`, L6–8)** & **Slice 2 (*Tribute Network & Raven HQ*: `1911`, `2109`, `2207`, `2306`, `1807`, L8–10)**  
Canonical Setting Source: *Blackmarsh* (Robert S. Conley, 2011, CC BY 4.0) — `docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt` (`L138`, `L139`, `L340–383`).  
Grill Locks: [`GRILL_DECISIONS.md`](GRILL_DECISIONS.md) (Q1–Q4).  
Quantitative Balance Grounding: [`X2_BALANCE_REVIEW.md`](X2_BALANCE_REVIEW.md).

---

## 1. Story Frame & Lore Guardrails

East of the Tave Marshes, the **Brotherhood of the Raven** (`1807`) treats every non-elf on Blackmarsh soil as trespasser, chattel, or pawn. Unlike **Greywood Court** (`0804`/`0913`) and **Lord Commander Sinerian's Blackmarsh Rangers** (`0407`)—whom the Raven actively despises—Autarch Elana's supremacist enclave maintains no treaty with Castle Blackmarsh. While the **two-hundred mostly-orc slaves** inside the Raven ravines dig fortifications and fletch war-arrows, Raven field warden **Rinisar Anothil** (`1905`) prepares to rouse the eight-headed **hydra** sleeping in the coastal sea-caves at **`1701`** and drive it southwest across **Bedewald the Atheling's** Ostrobard steadings (`1602`).

**Strict Narrative Boundaries:**
1. **Greywood ≠ Brotherhood of the Raven:** No line of text conflates Greywood Court (`0804`), Castle Blackmarsh Rangers (`0407`), or Warden Ilvaren Sael (`0913`) with the Brotherhood of the Raven (`1807`/`1905`). Rumor 12 (*"Beware of those who march underneath the Raven's wings"*, `RTF L138`) resolves `true` strictly for the Brotherhood and their coerced Orc tributaries (`1911`/`2109`/`2207`).
2. **Rumor 13 Stays Untouched & False:** Atacyl's old vampire rumor (`rumor.bm.13`) never appears as true evidence in any Raven document or dialogue.
3. **Scytheback (`2105`) Stays Regional Intelligence Only:** Recovered Raven ciphers reveal that the red dragon **Scytheback** (`2105`) views the Brotherhood as disposable western pawns—providing crucial postwar political leverage at Castle Blackmarsh without initiating a premature L6–10 dragon battle.
4. **Kinkaris Dual Reputation (`2109`, Grill Q2):** Officially styled by Raven writ as *"Lawful Tribute Collector"* (`L371`), **Kinkaris** (`Ftr7` Chaotic Orc Warlord, `L372`) uses his paper commission as cover at the Tribute Place gate while skimming cattle, iron, and gold from both the Bateaters (`1911`) and King Suduk's Bloodcrushers (`2207`).

---

## 2. Optional Entry & Regional Geography (No Prerequisite Gate)

- **Optional L6+ Commission (`1602` Wessex Keep):** Veterans arriving by coastal charter from Castle Blackmarsh (`0913`) or marching cross-country reach **Wessex Keep** (`1602`), easternmost Ostrobard coastal outpost (50 garrison spears, two longships, timber palisade over stone foundations).
- **Bedewald the Atheling** (`Ftr6, L` human lord, fighting beside his fifteen-year-old son **Eadric**—canonical timeline before Eadric falls two years later in a separate skirmish) lays two plain problems on the harbor map table:
  - **Coastal Patrol Report (`1701`):** A towering multi-headed beast lurks under the northern chalk outcropping (`5–8` heads described by terrified sailors; exact SRD 5.2 CR 8 **Hydra** starts with 5 heads and regrows 2-for-1 unless seared with **Fire**).
  - **Ravine Smoke (`1905`):** An elven hunting band flying black-winged pennants (`15` elves under **Rinisar Anothil**) has pitched drums and pitch braziers above the cove, rigging lances and musk-pots to shepherd the beast south toward Ostrobard pastures.
- **Tactical Fair Warning (`X2_BALANCE_REVIEW.md` Finding #2):** Bedewald and his quartermaster explicitly warn mercenaries who carry no Fire magic: *"Blade alone makes two necks sprout for every stump you lop. Take pitch-oil, torches, or Wessex alchemist's fire before stepping inside `1701`."*

---

## 3. Slice 1 — *The Hydra Crisis* (`1602` · `1905` · `1701`, L6–8)

### Scene 1A — Wessex Keep Yard & Supply Counter (`1602`)
- Bedewald offers `quest.bmr.hydra_crisis`: break Rinisar's driving plot (`1905`) and neutralize the `1701` Hydra threat.
- **Wessex Quartermaster (`shop.bmr.wessex`)** stocks exact SRD 5.2 gear (`Alchemist's Fire`, `Oil`, `Torch`, `Hooded Lantern`, `Potion of Healing`, `Potion of Greater Healing`).
- Safe Short Rests at the keep yard; Long Rest hearth available for modest coin (`10 gp` quartering/watch levy, free once the Hydra crisis settles full).

### Scene 1B — Pine Ridge & Rinisar's Hunting Camp (`1905`)
- Approaching from `loc.bmr.rinisar_ridge` lets scouts survey the `15` elves without springing the alarm.
- **Driving Clock (`clock.bmr.hydra_drive`, `hook_triggered`):** Only after entering the `1905`/coastal theater under `quest.bmr.hydra_crisis` (`active`), a `4-day` (`57,600 rounds`) clock tracks how soon Rinisar rouses the `1701` Hydra toward `1602` pastures if left uninterrupted (never ticks from passive town time!).
- **Multiple Paths at `1905`:**
  1. **Stealth Sabotage & Intercept (Noncombat Route):** Foul the drake-musk pots, cut the bronze herding-horn ropes (`Stealth` / `Sleight of Hand` / `Survival` DC 14 or burning `Oil`), snatch **Rinisar's Drive Dispatch (`item.bmr.rinisar_dispatch`)**, and drive the split camp back down the `1807` trails (`3,200 XP`, mutually exclusive with camp combat).
  2. **Picket Split + Command Raid (`rinisar_camp_split`):** Sabotage the outer signal braziers first (`900 XP`), pulling half the patrols down false trails so the party confronts only **Rinisar Anothil + 2 Raven Elven Blades + 1 Elf Scout** (`2,600 XP` -> `3,500 XP` total).
  3. **Alerted Assault (`rinisar_camp_alerted`):** Storming blindly faces Rinisar + 3 Blades + 3 Scouts (`3,500 XP`, brutal 94.5% L6 lethality per X2).

### Scene 1C — Stony Shelf & Hydra Tide-Cave (`1701`)
- **`loc.bmr.hydra_approach` (Safe Recon & Withdrawal Boundary):** Standing above the tide-streaked boulder arch lets heroes inspect giant claw troughs and smell sulfur/salt (`observation.bmr.hydra_approach`, +`900 XP` first coastal/camp scout intel) and guarantees a **1-round safe withdrawal (`retreat_to_ridge`)** back to `loc.bmr.hydra_approach` if the cave fight turns sour.
- **`loc.bmr.hydra_cave` (Interior Lair — Unmodified SRD 5.2 `Hydra`, CR 8, 3,900 XP):**
  - Exact `Multiple Heads` (25+ damage/turn severs 1 head; end of turn regrows 2 heads + 20 HP per severed head **unless** Fire damage hit since last turn) and `Reactive Heads` (extra Opportunity Attacks per extra head).
  - **Alternate Fire-Seal Resolution:** If Rinisar's drive is already broken (`fact.bmr.hydra_drive_broken`), a party that severs at least 1 head with Fire AND collapses the loose basalt lintel above the tide-sump (DC 15 `Athletics` / siege blast) seals the northern sea-chimney (`3,400 XP` once, locking out direct slay XP and lair salvage).
- **Turn-In at `1602`:** Delivering `item.bmr.rinisar_dispatch` earns `1,700 XP` + `100 gp` + verifies `rumor.bm.12 = true`. Settling `quest.bmr.hydra_crisis` unlocks **Slice 2 Regional Commission (`quest.bmr.raven_resistance`)** and pays `200 gp / 3,500 XP` (partial) up to `450 gp / 8,000 XP` cumulative (full).

---

## 4. Slice 2 — *Tribute Network & Raven HQ* (`1911` · `2109` · `2207` · `2306` · `1807`, L8–10)

Rather than marching blindly against **158 supremacist elves** inside tangled ravines (`0%` X2 win rate unweakened), heroes dismantle the Brotherhood's external supply, foment the captivity revolt, and fracture Autarch Elana's council.

### Lever 1 — *Break the Orc Tribute Chain* (`1911` Bateaters & `2207` Bloodcrushers & `2109` Tribute Place)
1. **Bateater Caves (`1911`, 105 Orcs under Elder Grak):** Tired of shipping salt beef and iron spearheads while Raven elves sneer from the ridge.
   - *Parley Route (`2,800 XP` once):* Prove `1905` is broken OR pledge non-interference / deliver a guarantee from `1602`/`2207` (`Persuasion`/`Intimidation` DC 14, auto-advantage with Rinisar Dispatch) -> Bateaters suspend tribute (`fact.bmr.bateaters_halted`).
   - *Border Skirmish (`3,000 XP` once, bounded `<= 7` foes):* Coerce tribute halt by breaking their gate champions (`1 Orc Bruiser + 1 Orc Guard Veteran + 2 Orc Berserkers + 3 Orc Raiders`), **never** fighting all 105 clan members.
2. **The Tribute Place (`2109`, Kinkaris & 20 Orcs/Guards):** A rough stone mound fort piled like a cairn.
   - At `loc.bmr.tribute_gate`, Kinkaris flashes sealed parchment naming him **Lawful Tribute Collector** (`RTF L371`), yet his counting yard (`loc.bmr.tribute_hall`) stinks of hidden extortion chests and whipped porters (`L372` Chaotic conduct).
   - *Investigate / Exhort (`item.bmr.kinkaris_double_ledger`):* Steal or examine the duplicate tally showing Kinkaris skims a third of Bloodcrusher tribute into his own vault.
   - *Routes (Mutually Exclusive `3,500–3,900 XP`):* Blackmail/expose Kinkaris to flee (`3,500 XP` noncombat), split his disgruntled Orc guards off during challenge (`3,100 XP` fight + `800 XP` split = `3,900 XP`), or cut straight through (`3,900 XP` alerted `tribute_place_direct`).
3. **Bloodcrusher Caves (`2207`, 243 Orcs under King Suduk `Ftr 8` & Shaman G'mung `Mu6`):**
   - Suduk despises Kinkaris and loathes bowing to `1807`.
   - *War-Ledge Alliance (`5,500 XP` once):* Present `item.bmr.kinkaris_double_ledger` OR proof of Kinkaris's death/flight -> Suduk and G'mung sever Raven grain/iron deliveries (`fact.bmr.bloodcrushers_halted` -> sets **`Lever 1: tribute_chain_disrupted`**) and dispatch distraction raids against Raven outer trails.
   - *Hostile Throne (`6,100 XP` once, bounded `4`-foe honor court):* Fight Suduk, G'mung, and 2 Berserkers (`bloodcrusher_hostile`), shattering tribal command enough to sever tribute by chaos.
   - *Adjacent Hills Context (`2306` Taldane Ridge, optional look-in):* East of `2207`, fifteen **Taldane berserkers** stand ringed on a granite spur by thirty Bloodcrusher scouts (`RTF L382–383`). Heroes scouting `2306` record regional disposition toward the Vasan/Taldane frontier without launching an unrelated succession campaign.

### Lever 2 — *The Slave Uprising* (`1807` Ravine Stockades — 200 Mostly-Orc Captives)
- Infiltrating `loc.bmr.raven_stockade` lets heroes coordinate with **Tarn**, spokesperson for the `200` captive smiths, woodcutters, and porters.
- Advancing the **Slave-Revolt Meter (`0 → 3`)** (`+1` each: smuggling iron from `2109`/`2207`, sabotaging overseer lock-chains, rigging the watch-bell signal -> `+3,500 XP` total once at Tier 3):
  - At Tier 3, coordinated revolt erupts across the outer compound when heroes move on the inner ravine, pinning the bulk of the `158` Raven elves off-grid cleanly.

### Lever 3 — *Split Autarch Elana's Rival Commanders* (`1807` Inner Ravines)
- Per `RTF L351–354`, **Autarch Elana** (`Ftr4/Mu8`, CR 9) possesses sharp magic and personal steel, yet minimal political command over rival captains *Shadow-Wing Vaelen* and *Ash-Spear Tharion*.
- Using intercepted `1905` dispatches, Kinkaris's double-ledger, or forged muster-seals at `loc.bmr.raven_ravines` (`Stealth`/`Deception`/`Persuasion` DC 15, lowered to DC 12 with `item.bmr.kinkaris_double_ledger` + `item.bmr.rinisar_dispatch`), heroes provoke the two rival wings into mutual accusation (`fact.bmr.raven_council_split`, **`Lever 3`**, `+3,000 XP` once), stripping Elana of her `Shadow-Wing` Assassin and `Arcanist` bodyguards!

### Climax — *Sanctum of the Raven* (`1807`, Autarch Elana & Scytheback Cipher)
- **0–1 Levers Active (`raven_hq_unweakened`, 12,600 XP):** Foolhardy full-alert brawl against Elana + Shadow Infiltrator + Arcanist + 2 Elven Blades (`0.0%` L8 survival in X2; safe retreat gate kept open back toward ravines only at high risk).
- **2 Levers Active (`raven_hq_two_lever`, 6,400 XP):** Hard L8–9 fight against Elana + 2 Elven Blades.
- **3 Levers Active (`raven_hq_three_lever`, 5,700 XP):** Balanced climax pitting the heroes against **Autarch Elana + 1 loyal Elven Blade** (`94–100%` L8–9 win).
- **Coerced Truce / Withdrawal Route (`elana_forced_truce`, `5,200 XP` noncombat):** Once `>= 2` levers are pulled (`tribute_chain_disrupted` + either `revolt_tier >= 3` or `raven_council_split`), heroes may confront Elana inside `loc.bmr.elana_sanctum` and force an evacuation armistice: Elana abandons the coastal hills east toward dragon-shadowed bluffs, relinquishes the `200` slaves, and surrenders **`item.bmr.scytheback_cipher`** (*Raven–Scytheback Alliance Cipher*) proving that the red dragon at `2105` intends the Brotherhood as expendable vanguard pawns.
- **Turn-In (`1602` / Castle Blackmarsh Hook):** Delivering `item.bmr.scytheback_cipher` (`1,800 XP`, `200 gp`) and settling `quest.bmr.raven_resistance` (`3,000 XP`, `650 gp`) secures the eastern marches, emancipates the `200` captives, and records `fact.bmr.scytheback_whisper` for the future Dragon tier (`10+`).

---

## Attribution

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

Original Blackmarsh setting elements adapted under Creative Commons Attribution 4.0 International (CC BY 4.0) from *Blackmarsh* (2011) by Robert S. Conley / Bat in the Attic Games.
