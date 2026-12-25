# Rogue, Bard and Cleric C1 delivery

Implemented C1 increment, 16 September 2026. This records bounded local delivery;
it does not certify complete subclasses or full adventure journey acceptance.
Source: Classes → Rogue / Thief, Bard / College of Lore, Cleric / Life Domain,
`rules/SRD_CC_v5.2.pdf`. Attribution: [NOTICE](../NOTICE).

## Accepted decisions

Preserve directional Sneak Attack, Expertise, Cunning Action, Jack of All
Trades, equipment-derived salvage and spent resources. Use existing backend
Use/Skip decisions and atomic healing allocations. Legacy choices may be
postponed. User approved explicit Action/Bonus Action selection for Fast Hands,
authored locks/traps/pockets with declared checks and consequences, and suitable
opportunities in existing adventures. Worn armor is not pocket loot. Adventure
onboarding must review interactions and traversal, without runtime improvisation.

## Ability contract

Shared identity (`pdf`): all entries below are class features, named as in the
source. Machine identifiers are snake_case (`common-sense`). No spell slots,
Concentration, rituals, spell components, or upcasting apply. Existing REST,
cancel-without-spending, queue/refresh and backend targeting remain authoritative
(`user`). No new automatic AI feature policy (`common-sense`). Passive choices
have sheet evidence; active controls require icons and inspected HUD evidence.

| Feature / access | Economy and duration | Target / resolution / limits | Source |
| --- | --- | --- | --- |
| Steady Aim / Rogue 3 | Bonus Action; current turn | Only before moving; Speed zero through end of turn; Advantage on next attack roll, including spells; does not alter directional Sneak Attack | pdf |
| Fast Hands / Thief 3 | Optional Bonus Action replacing eligible Action | Dexterity (Sleight of Hand) to pick lock/disarm with Thieves' Tools, or pick pocket; Utilize or Magic action using an item. No acceleration of spellcasting or already-Bonus-Action items | pdf |
| Second-Story Work / Thief 3 | Passive | Climb Speed equals Speed; may use Dexterity for jump distance; existing authored routes only, no invented flight/height | pdf + user |
| Thieves' Cant / Rogue 1 | Permanent access | Cant plus one chosen language from Standard/Rare tables, in addition to creation languages; legacy extra choice may be postponed | pdf + user |
| Bonus Proficiencies / Lore 3 | Permanent choice | Three distinct skills not already proficient; retain Expertise/Jack of All Trades | pdf |
| Cutting Words / Lore 3 | Reaction and one Bardic Inspiration use | Visible creature within 60 ft; successful ability check/attack or damage roll; subtract Bardic die; optional backend decision before consequences | pdf |
| Bardic Inspiration / Bard 1 | Bonus Action to grant; use expended on grant; recipient die expended only when rolled; one hour | Another creature within 60 ft who can see or hear Bard; one die at a time; optional after failed D20 Test; d6 through L4; CHA modifier uses (minimum one), Long Rest recovery | pdf |
| Preserve Life / Life 3 | Magic Action and one Channel Divinity use | Allocate up to five times Cleric level HP among Bloodied creatures within 30 ft including self; no recipient above half maximum HP (round down); no ally/type restriction | pdf |

Preserve Life uses minimum footprint distance, existing line-of-effect blocking,
backend recipient caps and editable allocations (`common-sense`). Entire allocation
is validated before spending. Dead targets cannot revive; zero-HP living targets
may heal, with normal dying cleanup. Healing-blocked targets are unavailable;
zero allocations and whole-action no-ops spend nothing. Partial legal allocations
may leave unused energy. No attack/save/critical, damage traits, forced movement,
terrain, temporary HP or Concentration interaction. Disciple of Life does not
increase this class-feature healing (`pdf`). Reuse healing impact/caster pose;
no projectile or persistent field (`common-sense`).

Steady Aim has no creature target, range, area, damage, healing, save, conditions
on others, travel or persistent VFX. Normal Advantage cancellation still applies.
Movement restriction lasts after the attack benefit is consumed. Fast Hands
inherits item targeting/playback and authored interaction checks/consequences;
invalid targets/cancellation spend nothing, failed committed checks spend their
chosen action. Pocket contents are explicit; normal enemy equipment remains
recoverable through the existing post-combat salvage owner (`user`).

## Authored opportunities and boundaries

Mill B2 provides a loose bandit ration pouch and a locked toolbox; its existing
three-foot ledges use the Thief's Climb Speed. Hollowbeck's dig floor provides a
workbench tripwire and a five-foot standing hop. Lock/trap checks require carried
Thieves' Tools; tool and skill proficiency grant Advantage without adding the
Proficiency Bonus twice. New and restored Rogues receive their class's Thieves'
Tools proficiency. Committed failures spend the selected action and close
that opportunity for the encounter; Skip spends nothing. Loot sources persist
and deduplicate independently of weapon/armor salvage.

Traversal supports authored climb legs and adjacent five-foot standing hops,
with Dexterity-based jump eligibility for Thieves. It uses existing movement
costs, occupancy, interruption and playback. Running/high jumps, longer gaps,
arbitrary scenery climbing and general falling remain unimplemented. The distance
helper alone does not certify those routes. The canonical story-to-game skill
and its generated mirror require future adventures to review appropriate
interactions and traversal during ingestion.

## Cleric audit

Divine Spark targets another visible creature and offers explicit radiant or
necrotic damage. Turn Undead uses selected targets; condition immunities are
independent, turned enemies flee despite Incapacitated, and the effect ends on
damage, expiration or source incapacitation/death. Existing Divine Order,
Disciple of Life, Channel Divinity recovery and C2 domain spell access retain
their consumers and regression coverage. Preserve Life does not trigger
Disciple of Life's spell-healing bonus.

## Verification ledger

Backend regressions cover allocation atomicity/caps/spending, Steady Aim,
climb/jump benefits, choices and persistence, tool checks, explicit Fast Hands
costs and wand charges, optional Inspiration/Cutting Words, shared area rolls,
nested decisions, rest recovery, Turn Undead and separate equipment salvage.
Final `scripts/verify.py`: **passed**, with **1,010 backend tests passed and
3 skipped**, frontend TypeScript/lint/assertions, 800 image decodes, asset and
capability/import inventories, 39 QA fixtures and skill mirror checks.
Log: `tmp/c1-verify-tools.log`. The QA fixtures use disposable services on
3053/8053; the live game services were not restarted.

Inspected screenshots: `tmp/visual-checks/c1-preserve-life.png`,
`c1-preserve-life-final.png`, `c1-fast-hands.png`, `c1-steady-aim.png`,
`c1-cutting-words.png`, `c1-rogue-language.png` and `c1-rogue-confirm.png`.
The browser exercised an edited 5/5/5 allocation, the Fast Hands Bonus Action,
Steady Aim's movement lock, Cutting Words Skip followed by damage-roll Use,
and Rogue creation with automatic Cant plus the chosen Abyssal language and
Thieves' Tools proficiency. The final creator screenshot includes the correction.
These are bounded controls checks, not a replacement for R3 adventure journeys.
Hosted CI status is reported separately for the exact pushed commit; local
results above do not substitute for that run.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
