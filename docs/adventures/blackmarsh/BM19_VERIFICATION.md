# BM19 — level-two contract checkpoint evidence

Status: complete, 30 September 2026. Scope: adapted manuscript v1, scene/state/
reward contracts, a 107-asset reviewed English catalog, 33 withheld expectations,
a frozen input manifest, code-grounded engine gaps and the final art manifest.
This is authoring delivery, not playable content: there is no candidate IR,
scenario registration, game-code change or art. The standard is
[BM10](BM10_VERIFICATION.md). Author and reviewer: Claude (Opus 5.5), primary
agent, with a separate same-agent review pass. No independent reviewer or model
is claimed.

## Decisions (grill, answered by the user on 30 September 2026)

`tactical_skills` failed to connect, so the [BM16 §6](BM16_RECONCILIATION.md#6-grill-questions-that-open-bm19)
questions and one size question were asked in chat.

| Question | Answer | Where applied |
| --- | --- | --- |
| Level target | The full level-two route reaches level 4 on its own | Contracts, reward review: 7,000 party XP, 1,025 → 2,775 each; L2-31 |
| Descent gate | Chapel resolved and a level-one report filed (full or partial); the warden's people break the seal; heroes below level 3 are warned, not refused | Manuscript §1; transitions; L2-01 to L2-07 |
| Creatures | "Add what is mentioned by the source material", and add a plan step with a detailed brief for the sprites the user will create | Only the Wight is new (RTF line 274 lists "skeletons, zombies, wights, and lesser wraiths"). The Wraith (CR 5, 1,800 XP) exceeds a level-3 party's High budget and is deferred. Ghast and Minotaur Skeleton, suggested in the question, are not in the source and are not used. [Asset brief](BM19_ASSET_BRIEF.md); plan step BM19a |
| Size | 6–7 rooms, 4 fights | Seven rooms, four fights; the binding room can be left alone for good |
| Atacyl's traces | Documents only | A ledger and binding notes for the warden; plain numerals and drawings only, never the cipher; no helmet; ordinary treasure (gp and Potions of Healing) |
| Rest | One secured Short Rest room | The hall of oaths after its fight; Long Rest in town only |

Clarification: the first creature answer ("Add what is mentioned") was
ambiguous. A follow-up question confirmed that it meant the source, not the
creatures the question had listed.

## Paper route review

Traced for the BM15 quartet (1,025 XP each, level 3; Ada 28, Ember 26, Dawn 24,
Shade 24 HP) unless stated. XP is party XP.

| Route | Path and outcome | XP / gp |
| --- | --- | --- |
| No offer | Level-one chart abandoned, or partial without the chapel: `bmu2.choice.ask_seal` never appears. Refused or abandoned survey parties never reached level one. | 0 |
| Leave undecided | Offer, then Leave; the offer remains. | 0 |
| Descent and withdrawal | Accept → chapel shows the broken seal → chart the dim stair without light → hall guarded → Withdraw. Nothing starts. | 0 so far |
| Combat: hall | Confirm; six skeletons and four zombies; victory opens three exits and the Short Rest. | 500 |
| Trap failure | Unsearched crossing to the archive: DC 13 Dexterity, 1d3 darts × 1d6 Poison on each failure (for example 2 darts × 4 = 8 to each failed hero). Return crossing fires again; the third firing empties it. | none |
| Trap success, both sides | Search from the hall (best ≥ 15) then wedge or plug; or cross, then search and disarm from the archive (route_ends). No second firing is forced. | none |
| Coffer | Pick (DC 15, repeatable) or force (10 minutes). Forcing with the cistern unresolved previews the noise, checkpoints, then fights three ghouls and two zombies in the archive. | 90 gp, 1 potion; +700 if the noise fight is won |
| Binding room declined | Chart it lit from the threshold; the specters stay bound for good; the notes cannot be taken. | chart only |
| Binding room fought | Confirm (lit only); three specters; Life Drain lowers maximums until a Long Rest; take the notes. | 600, then 600 + 40 gp on delivery |
| Cistern, castellan | Cistern (three ghouls, two zombies), then the castellan's challenge, then Wight, two ghouls and four zombies. | 700; 1,300 |
| Workroom | Chart; pick or force the chest (no noise). The rubble-filled stair is a boundary. | 160 gp, 2 potions |
| Defeat | All heroes at 0 HP in any fight: Accept defeat restores the precombat checkpoint (party, including earlier drains, clock, RNG). | none |
| Partial | Descent and hall charted only; confirm. | 800, 40 gp (total 1,300 → 1,350 each) |
| Full | All seven, all four fights, both writings. Level 4 arrives with the full report (running total 2,100 → 2,775 each). | 7,000, 450 gp |
| Novice | A level-2 hero triggers the warning; the full route ends at 2,550 for an 800-XP hero (level 3). | as full |

Solvability: every essential gate is a fight (hall, cistern, castellan) or
light. No essential progress depends on a check, a class, a spell or a tool.
The darts can always be crossed, at worst three times with damage, and are
disarmable without tools (plug) or with a spike (Dax sells them). Both
containers can be forced by any party. The ring and the notes are optional.

## Creature provenance and challenge review

Exact SRD 5.2 blocks (Monsters, `rules/SRD_CC_v5.2.pdf`), read from the PDF:
Skeleton (CR 1/4, 50 XP, p. 322), Zombie (CR 1/4, 50 XP, p. 340), Ghoul (CR 1,
200 XP, p. 285), Specter (CR 1, 200 XP, p. 324), Wight (CR 3, 700 XP, p. 338);
Wraith (CR 5, 1,800 XP, p. 339) for the deferral. Page numbers follow the
extraction's page markers.

| Encounter | XP | Level-3 party of four (Low 600 / Moderate 900 / High 1,600) | Notes |
| --- | --- | --- | --- |
| Hall | 500 | below Low | Six shortbows at range; the guard fight, like level one's ossuary |
| Cistern | 700 | Low | Three ghouls: Paralyzed on a failed DC 10 Con save |
| Binding room | 600 | Low | Most weapon and elemental damage is resisted; Radiant, Force and Psychic are not. Each hit lowers a maximum until a Long Rest. Optional. |
| Castellan | 1,300 | between Moderate and High | Wight Multiattack (+4, 1d8 + 2 plus 1d8 Necrotic, twice) or Life Drain (DC 13 Con) |

The same fights are harder for a level-2 party (Low 400 / Moderate 600 / High 800):
the castellan is above High, hence the warning. Combat is 44% of the level's XP
and the chart and writings 56%, the same split as level one.

Rules consulted, in the PDF: Monsters (the six blocks above; Experience Points
by Challenge Rating); Gameplay Toolbox → Traps (all level 1–4 traps compared;
Poisoned Darts chosen as the one deadly trap that resets but exhausts) and
Combat Encounter Difficulty; Playing the Game → Hit Point Maximum of 0; Resting →
Long Rest; Equipment → Lock, Iron Spikes, Studded Leather Armor, Selling
Equipment; Magic Items → Potion of Healing; Character Creation → Level
Advancement.

## Both-side hazard review

Required by the story-to-game interaction review after the BM15 statue finding.

| Edge / device | From the near side | From the far side | Decision |
| --- | --- | --- | --- |
| Hall ↔ archive, Poisoned Darts | Search, wedge, plug | The same (route_ends); the archive is a dead end | No forced second firing; at most three firings ever |
| Coffer noise (archive) | Preview only while the cistern is unresolved | The fight arrives in the dead end; the darts are unchanged by it | Reviewed: the party must still cross the passage to leave, as before the fight |
| Hall ↔ binding room, hall ↔ cistern, cistern ↔ castellan, castellan ↔ workroom, descent ↔ hall, chapel ↔ descent | No hazard | No hazard | — |
| Level one's statue | Not on the level-two route (the gallery is a side branch) | — | Unchanged |

A light-bearer who drops on the first crossing leaves the archive dark until
another conscious hero lights a light. That is correct behaviour and was
reviewed (BM17 found the same with the statue).

## Separate same-agent review of the design

A second pass over the manuscript and contracts, after the first draft, changed:

- **Journal leak.** Both writing requests started at admission, naming documents
  before discovery. Each now starts on its first pickup (transitions, documents,
  L2-05, L2-17, L2-22).
- **The warden's own seal.** The first offer treated the sealed stair as a
  discovery. Level one shows elven script on the ward-stone, so it is the elves'
  seal. The manuscript now gives her motive (loyalists want it open); the text
  review records the wording change.
- **Chapel continuity.** Level one's chapel texts say the ward-stone is unbroken,
  which becomes false. The contracts now require a description override on the
  imported chapel, and the brief adds an unsealed chapel painting.
- **Chained extension.** First listed as unsupported; the composition code
  already accepts any earlier pinned package. It is now listed as unproven, with
  BM20 tests.
- **Darts on a success.** SRD Poisoned Darts deal no damage on a success. The
  existing trap contract only allows half damage, so this became an explicit gap
  rather than a silent reuse.

Prose changes are in the [text review](../../writing/blackmarsh-undercastle-l2.md).

## Local artifact checks

- `scripts/text_assets.py`: PASS; 107 new approved assets; Ilvaren's profile is
  identical to level one's (composition check); earlier catalogs unchanged.
- `adventure_candidates.py check-freeze docs/adventures/blackmarsh/undercastle-l2-freeze.json`:
  PASS; added to root Verify.
- Oracle cross-check: every inventory ID appears in the contracts; every text ID
  named by the oracle, manuscript and contracts exists in the catalog.
- Every earlier freeze (opening, undercastle, @3, contract v1–v4 with their
  releases) still passes: no frozen input changed.
- Root Verify results are in the [campaign plan](PLAN.md) delivery record.

## Freeze and next work

[undercastle-l2-freeze.json](undercastle-l2-freeze.json) pins the manuscript,
contracts and catalog as BM21's generation input, with the expectations withheld.
Do not refresh these hashes to pass a check. Changing an input needs a new
reviewed version.

Next: **BM20** (consumers and contract v5, [gaps](ENGINE_GAPS.md#undercastle-level-two-bm19)),
and in parallel **BM19a** (the user's Wight sprites, portrait and paintings,
[brief](BM19_ASSET_BRIEF.md)).

Source credit: Blackmarsh text and cartography by Robert S. Conley (CC BY 4.0);
see [SOURCE_REVIEW.md](SOURCE_REVIEW.md). Rules attribution: [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
