# Blackmarsh — Castle Blackmarsh Intrigue & Deeper Undercastle — Editorial & Continuity Review

Date: 2026-12-28  
Catalogs: `content/text/blackmarsh_castle_intrigue_slice1.yaml`, `content/text/blackmarsh_castle_intrigue_slice2.yaml`  
Author & Reviewer: Primary agent (dedicated scene-writing pass followed by separate continuity and read-aloud editorial pass; same-agent review disclosed per `.agents/skills/text-authoring/SKILL.md`).

## 1. Scene Briefs & Voice Constraints

- **Tone & viewpoint:** Grounded, lived-in low-fantasy prose in present tense (`docs/writing/guide.md`). Contrast the warm clamor of Castle Blackmarsh's harbor quarters—roasted mutton smoke, brass lanterns, singing bards, juggling dwarves, and whispered bargains inside Merry Legs Banquet Hall; peeling ibis murals and dry parchment dust at the decayed Temple of Thoth; tallow-scented curio shelves at Thil the Cowled's Emporium; salt-tarred coasters and iron-shod caravan wagons along Abrams Wharves and Matthew Thanes's yard; damp brick vaults beneath defaced crests in the Company of Honorable Men's cellar—against the wind-whipped outer Grey Sea islands (Driftwood Isle's seaweed-shrouded noble wreck, Thornbrush Island's tangled boar-haunted bramble maze, Sandstone Island's fractured pirate chasms) and the cold, sealed stillness of Atacyl's Deeper Undercastle beneath the rubble-blocked workroom stair. Zero raw four-digit hex codes or planning jargon appear in player-facing copy.
- **Speaker differentiation:**
  - **Brenna (Proprietor, Merry Legs Banquet Hall):** Brisk, sharp-eyed host who keeps merchants, ship captains, caravan masters, and quiet eavesdroppers equally well-fed without asking where their silver came from.
  - **High Archivist Kestrel (Temple of Thoth):** Weary, precise caretaker of a fading sanctuary to the God of Knowledge; apologizes neither for chipped plaster nor for charging honest reading fees to keep centuries of scrolls dry.
  - **Thil the Cowled (Emporium of the Strange & Arcane):** One-hundred-two-year-old retired dungeon-delver and steadfast ally of the elves and Blackmarsh Rangers; lets his apprentices haggle over routine charms while he measures high-value relics and Viz with dry, amused patience.
  - **Captain General Matthew Thanes (Blackmarsh Company of Adventurers):** Road-scarred caravanmaster who measures people by dry axles, kept watches, and whether a guard holds when thugs lean on his drovers.
  - **John Abrams (The Abrams Company):** Measured Grey Sea ship magnate commanding two dozen coasters and ocean caravels; never risks a hull without a trusted recommendation, yet honors clean freight and proven captains.
  - **Varek Vance (Boss, The Company of Honorable Men):** Soft-spoken, bitter scion of a noble line dispossessed during Atacyl's reign; wraps rackets, smuggling, and anti-elven grievances in courtly manners and cold calculation.
  - **Governor Tyrilas (Castle Blackmarsh Council):** Stern Greywood elven magistrate-wizard keeping watch over the city-state and the sealed depths below the castle; weighs civic stability, human pride, and the hard facts of Atacyl's vaults with restrained formality.
- **Knowledge & cross-arc continuity locks verified:**
  - Completes the sole explicitly deferred Slice 2 from `docs/adventures/blackmarsh/legacy/PLAN.md` (`fact.bm.0913.deep_vault_tally`), unsealing the rubble-packed descent beyond the lower works workroom (`loc.bmu2.workroom`).
  - Strictly preserves `rumor.bm.13 = false`: Atacyl Oathbinder died forty years ago when adventurers purged the Lanis lighthouse; the Deeper Undercastle holds only century-sealed constructs, failed undead thralls, and old laboratory ledgers.
  - Strictly preserves the mind-control helmet as an unconfirmed historical rumor (`legacy/PLAN.md` L103): the Deep Crucible contains an empty velvet-lined plinth and cracked glass casing alongside Atacyl's abandoned notes, never confirming or granting a mind-control helmet.
  - Brings all six remaining Castle Blackmarsh establishments (`02`, `04`, `08`, `09`, `10`, `11`), the sole remaining source faction (`faction.bm.honorable_men`, **11/11 factions**), and all three unkeyed Grey Sea geography hooks (`Driftwood Isle`, `Thornbrush Island`, `Sandstone Island`) cleanly to life.

## 2. Read-Aloud Editorial & Continuity Pass

- Read every establishment description, Grey Sea island narration, Deeper Undercastle chamber description, character dialogue speech, and civic settlement ending aloud to confirm crisp cadence, distinct speaker voices, zero raw hex numbers, zero planning/meta terms, zero Wizards trademarks, and strict fidelity to Robert S. Conley's *Blackmarsh* (CC BY 4.0) and `rules/SRD_CC_v5.2.pdf`.
- Computed and locked SHA-256 digests via `scripts/text_assets.py --inspect` after completing review and verified `scripts/text_assets.py` passes cleanly.

## 3. Messages and Labels Changed on 29 December 2026

Written and then checked in a second pass by the same agent; no other reviewer. These are messages of the server and labels of the clients, so no catalog or digest changes.

| Where | Before | Now | Why |
|---|---|---|---|
| After conceding | "Conceded {fight}. The party regroups at Merry Legs Banquet Hall." | "Conceded {fight}. The party recovers safely to plan another approach." | The party stays where it fought. The sentence is the one Dragon Mountain uses. |
| After withdrawing | "Withdrew from {fight} to regroup in Castle Blackmarsh." | "Withdrew from {fight} to regroup." | The same, and three of the sites are islands or vaults. |
| Fight banner, both clients | no label | "Solar-Prism Sunlight" | Names the lantern the player lit. "Sun-Shutter Sunlight" stays for the undercastle's shutters. |
| Fight log | "{hero}'s ward shields their Hit Point maximum from {foe}'s caustic Slam!", or nothing after a bite | "Vault-Anchor Charm shields {hero}'s Hit Point maximum from reduction." | One sentence for all four drains, built like the one of Aura of Life. |
