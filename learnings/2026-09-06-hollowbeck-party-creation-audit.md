# Hollowbeck party creation walkthrough — 2026-09-06

Completed through the real browser UI at localhost:3000, approximately 20:38–20:48 Europe/Berlin. Created four new characters and clicked Start once. Stopped at The Kettle and Crow; no travel, dialogue, rest, combat, or manual Save actions followed. No application source was modified for this audit.

| Character | Selection | Starting HP |
| --- | --- | --- |
| Mira | Human Fighter, Soldier, Defense | 12/12 |
| Thalin | Wood Elf Rogue, Criminal, Stealth/Sleight of Hand Expertise | 10/10 |
| Bryn | Dwarf Cleric, Acolyte, Protector | 10/10 |
| Elian | Human Wizard, Sage | 8/8 |

All used the class standard array and equipment package A. Existing Rook was not selected. Backend state confirms exactly these four, adventure `adv.hollowbeck`, location `loc.tavern`, and only the initial description in the log.

## Failures, ordered for the fixing agent

### P1 — Explicit class-skill selection prevents character creation

Reproduction: create a Human Fighter with Soldier background; on Skills select Perception and Survival; advance through Equipment and Spells to Confirm; click Create.

Observed: HTTP 400, `Background requires proficiency in athletics.` The Skills screen already displays Athletics and Intimidation checked and disabled. The player cannot use those controls to satisfy the error. Validation occurs only after finishing the whole wizard.

Captured POST `/characters` request contained `skills: ["perception", "survival"]`, with `background_id: "soldier"`. The background skills visible in the UI were absent from the payload.

Source evidence: `map-visualizer/components/CharacterCreator.tsx`, around lines 442–456, renders `draft.skills.includes(skill) || locked`, but stores `skills: next`. It computes a union with background skills only for Expertise filtering. `engine-backend/srd/character.py::_validate_skills`, around line 283, expects background skills in the submitted list. Agree on whether the API accepts class picks or complete proficiencies; normalize consistently, including species-granted proficiencies. Do not merely remove the backend validation.

Workaround verified: uncheck both explicit picks, leave class skills empty, and Create succeeds. Mira's persisted skills became Athletics, Intimidation, Acrobatics, Animal Handling, and Perception. Survival was therefore sacrificed to complete this walkthrough. The other three heroes also used default class skills. Regression check should cover an explicit valid selection, empty defaults, background changes, and Elf Keen Senses.

### P1 — Missing spell metadata blocks every class, with no recovery control

At initial startup, `/meta/spell-options?class_id=fighter&divine_order=&primal_order=` returned 404. Name onward displayed only `Not Found`. Fighter reached Spells and remained at `Loading spell choices…`, Next disabled, despite not selecting spells. No Retry button or useful recovery guidance appeared.

The checked-out route existed in `engine-backend/main.py`. Restarting the stale backend changed this request to 200. This was an observed runtime/source mismatch, not evidence that the route is absent from current code.

Frontend follow-up: give metadata failures a terminal error state and Retry action instead of a perpetual loading state; identify the failed operation. `CharacterCreator.tsx` around lines 106–113 fetches metadata, and around 170–175/543–544 gates progression and renders loading. Successful refetch did not clear the earlier `Not Found` banner; it persisted to Confirm until submission cleared it.

### P1 — Incompatible spell metadata crashes the entire creator and loses the draft

After the first backend restart, creating Bryn as Dwarf Cleric/Acolyte and advancing Equipment → Spells crashed with `Cannot read properties of undefined (reading 'includes')`, at `map-visualizer/components/SpellPicker.tsx:32`: `view.editable_fields.includes(field)`. The fallback page offered Reload/Back instead of the creator.

A direct GET confirmed the running response lacked `editable_fields`. The current `SpellChoiceView` source already contained it; `engine-backend/models.py` was modified at 20:42:35, after the backend had started. Source was changing during the audit. A second backend restart, with reload enabled, resolved this observed crash. The later Cleric and Wizard spell pages worked.

Fix/recheck: synchronize the API contract and running versions, and validate metadata before rendering so a missing field yields an actionable error instead of losing the form. Reloading returned to Credits/scenario selection, discarded unfinished Bryn, and cleared party selection. Saved Mira and Thalin survived. Consider persisting the draft and selected IDs for recovery. Do not report the missing field as still absent from the latest schema.

### P2 — Equipment selection does not explain class packages

Equipment exposes only `Package A`, `Package B`, `Package C` for Fighter. There is no class equipment contents, equipped weapon/armor, AC, or gold comparison. Background equipment does show a contents sentence, so the distinction is especially confusing. Confirm does not fill this gap. See `CharacterCreator.tsx` around lines 505–516. Present backend-provided package contents and resulting equipment before selection/confirmation.

### P2 — Confirm and Party do not let the player review the complete character

Confirm displays background ability names rather than final numeric scores; it lists background skills only, omitting explicit/default class skills, and omits equipment, HP/AC, and Expertise. Mira's failed submission summary said only Athletics/Intimidation even though Perception/Survival had been chosen. Bryn's persisted record contains History/Medicine as well as Insight/Religion, but Confirm showed only the latter pair. Spell choices are displayed correctly.

Party cards show implementation identifiers such as `fighter · fighter`, `rogue · elf_rogue`, and `wizard · mage`, plus HP. They omit species/background and provide no visible inspect/edit action before Start. Confirm also exposes “Sprite kind reuses … until a commissioned sheet exists.” Replace these with player-facing identity and a complete backend-derived summary. Source: `CharacterCreator.tsx` around lines 546–565 and party rendering in `app/page.tsx`.

### P2 — Wizard recommendations include spells labeled unavailable

Wizard defaults selected Light and Mage Hand, both labeled unavailable in combat, and prepared Sleep and Thunderwave, also labeled unavailable. Thus two of three default cantrips and two of four prepared choices were advertised as unavailable. I replaced Light/Mage Hand with Shocking Grasp/Prestidigitation; swaps worked. Kept default spellbook/prepared choices. This is a recommendation/copy concern observed in the creator, not a combat test proving those spells fail. Align recommendations and limitation labels with the actual supported adventure behavior.

### P3 — Inconsistent explanatory copy and opening-screen labels

Fighter Spells says both “Change your prepared spells after a Long Rest” and “This class does not select spells.” Background labels say skills are stored/not rolled in combat, whereas Skills says Hide/Search/mill checks roll them. Review these against current support rather than asserting untested mechanics.

At the starting screen, SiteMap has the accessible name `Mill site map` in Hollowbeck (`components/SiteMap.tsx:33`), and Smithy/Hollowbeck Street labels visibly overlap. The four portraits render; their buttons are disabled in exploration, consistent with the documented current design, so that is not counted as a new bug.

## What worked

- Credits → scenario catalog → Hollowbeck → party roster navigation.
- Names, species, Elf lineage, class/background selectors, background ability allocation, and ordinary Previous/Next navigation retained input within the mounted form.
- Empty/default skills allowed all four characters to save; Rogue Expertise selections persisted in the creation flow.
- Once the running backend matched the frontend, Cleric/Wizard spell lists loaded, counts and list switching worked, and spell swaps were reflected in Confirm and saved records. Bryn replaced Shield of Faith with Healing Word; Elian replaced two cantrips.
- New characters automatically joined the selected party. Selection survived creating the next character. Persisted characters survived backend/browser restarts.
- Start successfully opened Hollowbeck with exactly the four new heroes, their correct names and HP, and all four portraits.

## Evidence and scope

Screenshots, opened and visually inspected: `tmp/visual-checks/party-creation-blocked.png`, `party-creation-caster-crash.png`, `party-creation-ready.png`, and `hollowbeck-party-started.png`. Saved records: `tmp/visual-checks/party-creation-records.json`. Initial state: `tmp/visual-checks/hollowbeck-start-state.json`. Scratch evidence may be pruned; reproduction details above are durable. Browser snapshots/network logs are in `.playwright-mcp/`.

This was a user-flow audit, not exhaustive class/rules testing. Point buy, manual array assignment, every species/class combination, combat effects, manual save/load, and gameplay were not tested. Concurrent source changes mean the fixing agent should reproduce against a freshly synchronized frontend/backend. No fixes were implemented here; only server recovery, UI-created character records, the started session, and this report.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
