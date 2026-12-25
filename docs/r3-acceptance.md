# R3: supported player-journey acceptance

Accepted 9 September 2026. This matrix consolidates the normal UI journeys in
[the reliability ledger](reliability-work.md) and the final coverage below.
It certifies existing supported behavior, not every possible build, random
outcome or story permutation. Future mechanics and equipment rules remain C/E/W
work. R4 continues to require verification for each changed revision.

## Coverage matrix

| Required behavior | Executed evidence |
| --- | --- |
| Creator → saved party → adventure → combat → exploration → checkpoint | Four saved heroes completed both adventures; the post-Initiative duo completed Mill. The new Fighter/Wizard/Cleric/Druid party completed Hollowbeck's crypt, cemetery, adit, rats, Specter and pen-guard fights through normal Initiative and then the bargain ending. No enemy removal or resource grants in these journeys. |
| All three scenarios; roster sizes 1–4 | Solo Mill and Hollowbeck defeats; two-hero Mill success; three-hero Hollowbeck defeat; four-hero adventure success. Final normal Combat sandbox picker selected three saved heroes, confirmed formation, settled enemy turns, moved and advanced to the next hero. Sandbox is a training encounter, without adventure saving/settlement. |
| Creator backtracking, class changes, scores, Expertise, disabled reasons | Earlier Fighter/Wizard/Fighter and Rogue/Wizard/Rogue backtracking; point-buy validation and Rogue Expertise. Final Elf Druid/Sage creation selected Nature/Medicine, checked incomplete skills disable Next and the unavailable Primal Order explanation. Invalid two-cantrip replacement at level two was rejected without upgrading the character; recommended choices then succeeded. |
| Mill dialogue, water, obstacles, surrender, aftermath | Recorded food and escort dialogue alternatives; sluice lever/force and counterweight-chain routes; key/strongbox, lowered-water exploration, normal dogs/bandits, surrender, ledger departure and Kessel combat/Undertow escape, wheel restoration and 80-silver settlement. Solo defeat and spent-key/duplicate-payment regressions also recorded. |
| Hollowbeck clues and obstacles | Crypt key, burial ledger, journal, cemetery tailings, Ilve's name/mine gate; ordinary crypt/cemetery combat. Opening the trapped lead box with no thieves' tools reduced Fighter HP 12→9 and awarded its contents once; disarm showed the missing-tool reason. Shore timber cost time; optional Specter combat unlocked the winch route. |
| Hollowbeck prisoners, bribe and endings | Earlier 30-gp bribe, four prisoners, dig-floor/Vale combat and 150-gp settlement. Final guard combat preserved four bystanders; two-prisoner walkaway paid 50 gp. A separate full rescue/winch/Vale bargain branch paid 125 gp with all objectives complete. The name-the-dead persuasion attempt failed normally before the bargain. Partial completion correctly leaves the stop-dig objective unfulfilled. |
| Clock and failure | Three/one-hero combat wipe reports and checkpoints; final ordinary paid rests reached day-four starvation, day five and day-six timeout with one prisoner freed and living heroes. Failed quest saved/reloaded; corrected screen disables world/equipment/advancement operations with the appropriate failure reason. |
| XP, progression and resources | Four individual level-two reviews, choices, preparation and confirmations; Druid earned Wild Shape and used it in the rats fight. Earlier level-four and Short Rest/Arcane Recovery fixtures cover the existing higher progression/recovery UI. |
| Complete checkpoint comparisons | Earlier full-resource and cross-adventure comparisons plus actual backend restart/load. Final 13 UI Save → Menu → Load checkpoints compare every serialized resource field, party, advancement, inventory, flags, currency, equipment, quests, conditions, XP and level. All passed, including active Wild Shape resources, partial/bargain endings and clock failure. |
| Movement, allies, multi-tile obstacles, Dash/cancel | Normal formation and movement across the journeys; seeded movement/deployment cases. Final diagnostic Dash raised movement to 12, Cancel stopped partway at 11 remaining, blocked boulder click preserved position/resources; occupied cells of both 2×2 scenery footprints were excluded from backend reachability. |
| Enemy turns, inspect, hits/misses, target cancel | Ordinary Initiative fights recorded hits, misses, downing, enemy actions, melee/spells and depleted slots. Adjacent enemy inspection; Bless two-target Cancel preserved slots; three valid targets plus Confirm spent one slot and affected exactly those allies. |
| Guidance, Hide/Search | Existing diagnostic setup, then HUD Guidance on the Rogue's Stealth and Hide: the log included +4 Guidance, success and concealment. Fighter Search revealed the hidden enemy. This verifies the actual skill contribution, without claiming an unsupported consumption rule. |
| Dodge, Disengage, Opportunity Attack | Existing paired diagnostic placements: leaving spear reach without protection caused 6 damage and spent the enemy Reaction; Disengage preserved HP and the Reaction. Dodge followed by enemy turns produced disadvantage in both attack logs. |
| Wild Shape | The normally created/advanced Druid transformed in the actual rats encounter: wolf form, 2 temporary HP, one use spent, Bonus Action spent and incompatible spells/weapon switching blocked. Continued combat/exploration and checkpoint equality passed. |
| Shared consumables and depleted resources | Named `reliability-supplies` fixture: normal formation/Initiative; cancel targeting without cost; spend the sole shared healing potion; next hero sees the disabled control and no stock. Actual journeys also exhausted spell slots and Second Wind uses. |
| Carrying overflow | Named `reliability-capacity` fixture: overweight collect leaves the source intact; drop two chain mails, collect the original cache below capacity, retry remaining loot without duplication. Earlier normal salvage/transfer/equip/switch and cross-adventure persistence remain in the ledger. |
| Resilience and presentation | R1/R2 fault, session, stale/duplicate request and recovery regressions remain required. Inspected final crypt, wolf, partial ending, corrected timeout, Guidance/Search, Dodge, movement and shared-potion PNGs, plus both new automated regression PNGs. |

## Final journey and evidence boundaries

Official Playwright MCP used disposable services on 3037/8037 and an isolated
library. Created R3 Flint (Fighter), R3 Iris (Wizard), R3 Dawn (Cleric) and R3 Fern
(Druid), named party **R3 Branch explorers**. Gameplay used UI actions; state and
resource snapshots were read-only. Combat outcomes were not forced.

The partial-ending save overwrote its earlier slot. To explore alternatives,
the exact previously captured guard-defeated checkpoint was restored into
disposable storage, then loaded normally into a separate revision branch. No
checkpoint values were edited. The bargain and timeout branches therefore share
an earned checkpoint; they are not three independent from-start runs. Earlier
dig-floor/Vale combat evidence predates Initiative; the final normal Initiative
route adds guard/Specter/bargain integration without relabeling that older run.

Focused combat demos initialize controlled placements and may use legacy side
turns. They certify the specified interaction, not an entire normal adventure.
The two new named supply/capacity cases deliberately author starting resources;
their subsequent actions use the normal UI. Supply competition also uses normal
Initiative. Fixture setup is kept separate from earned journey resources.

Final local evidence: `tmp/visual-checks/r3-final-acceptance.json` contains 54
captures, 77 route steps, creator observations and 13 passing comparisons.
The earlier full request/state export is `r3-acceptance-journeys.json`; it predates
the final diagnostic checks. Exploratory locator failures and expected rejected
choices are not claimed as clean runs. Scratch artifacts are temporary; this
matrix and the repeatable checks are the durable record.

## Regression and future development

The timeout journey exposed inconsistent failed-quest affordances: world actions
looked usable even though the resolver rejected them, and the rejection always
claimed a party wipe. The backend now publishes disabled controls and matching
reasons for wipes versus timeout. Direct world operations are guarded too.
Parameterized regressions verify both failure types before/after snapshot
restore and confirm rejected actions leave the checkpoint unchanged.

`scripts/verify.py --browser` runs the existing exploration, movement and
Initiative smoke checks plus the new supply and capacity checks. GitHub's Verify
workflow already invokes this command on pushes and pull requests and uploads
browser evidence. These repeatable checks preserve the newly covered failures;
manual journey/visual acceptance remains necessary when affected behavior changes.

Final local `scripts/verify.py --browser` passed: **750 backend tests, one
platform-specific skip**, TypeScript, zero-warning lint, frontend assertions,
768 image decodes, generated inventories/asset/skill checks and all five browser
cases. Log: `tmp/r3-completion-verify.log`. The exact commit's hosted result is
reported separately after push; an earlier green revision is not substituted.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
