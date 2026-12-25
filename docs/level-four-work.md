# Characters through level 4

Accepted scope (2026-09-07): Fighter, Wizard, Cleric, Rogue, Bard, Sorcerer,
Paladin, Druid, Ranger, and the new Barbarian. Include missing prerequisites
from levels 1–3. Existing saves must receive pending choices without restoring
spent resources. Monk and Warlock are outside this batch. Previously deferred
Wizard scroll transcription remains deferred.

Update, 14 September: the [C1 audit and incremental evidence](c1-class-features.md)
supersede the earlier pending mastery/feat rows below. Mastery advancement and
rest replacement, optional legacy reviews, Alert, L4 Savage Attacker/Skilled/
Grappler, Disciple of Life, Draconic Resilience and Potent Cantrip consumers are
implemented. The remaining class features, Magic Initiate and complete class
journeys are still pending; C1 is not checked off.

Story-facing spells use authored requests and outcomes at supported locations
(user decision, 2026-09-07). No free-text GM adjudication layer is requested.

## Barbarian combat contract

Source: Classes → Barbarian → Rage, Unarmored Defense, Danger Sense,
Reckless Attack, Primal Knowledge, Path of the Berserker → Frenzy in the pinned
PDF. Names and all mechanics below are `pdf`; machine IDs and engine hooks
are `common-sense`. Normal combat now uses individual Initiative; side-turn
fixtures are diagnostic only (see [Initiative delivery](initiative-work.md)).

Rage is a self feature, Bonus Action, two uses at L1/L2 and three at L3/L4;
no slot or Concentration. It prevents spellcasting and Concentration, requires
no Heavy armor, grants physical damage resistance and +2 Strength-attack damage
through L4, and Advantage on Strength checks/saves. It ends on incapacitation,
Heavy armor, the end of the next turn without extension, or 100 rounds. Enemy
attack rolls, forcing enemy saves, or an explicit Bonus Action extend it to
the end of the next turn. Resistance never stacks multiplicatively.

Reckless Attack is an optional decision at the first attack roll of the turn;
Strength attack rolls and incoming attacks have Advantage until the next turn
starts. It costs no action/slot/use. Frenzy at Berserker L3 adds 2d6 of the
weapon's damage type on the first qualifying hit of the Barbarian's own turn
while both Rage and Reckless Attack are active; critical hits double these dice.
Danger Sense is passive Dexterity-save Advantage unless incapacitated.

No target shape, travel projectile, save DC, healing, or cure is involved.
Damage riders apply to the existing weapon attack resolver and playback.
Invalid activations and canceled choices spend nothing. Persistent counters
belong to Unit and survive serialization; each combat turn resets only its
own attack/Frenzy bookkeeping. Active controls need HUD art/verification;
passives need sheet and trigger evidence, not cast buttons.

Canonical source: `rules/SRD_CC_v5.2.pdf`, Character Creation → Level
Advancement; Classes → the ten named classes and their SRD subclasses;
Feats; Equipment → Weapons; each relevant Spell Description. This is character
level 4, not fourth-level spells. Proficiency remains +2.

## Delivery ledger

Champion passive contract (Classes → Fighter → Champion,
`rules/SRD_CC_v5.2.pdf`): at L3, weapon and Unarmed Strike attack rolls score
critical hits on a selected d20 of 19 or 20. Spell attacks retain 20. Natural 1
still misses; Advantage/Disadvantage selects the face before this rule applies.
The backend hit estimate uses the same threshold. Remarkable Athlete grants
Athletics Advantage, canceled by Disadvantage normally. No resource, action,
duration, target shape, icon or cast playback is involved; existing attack dice
and damage evidence display the outcome. Initiative Advantage and the optional
immediate half-Speed movement after a critical hit shipped with E3; see
[combat engine delivery](combat-engine-work.md). Legacy advancement backfills an absent Champion
subclass without replenishing resources; explicit subclass values are preserved.

Combat catalog availability alone does not classify passive features. Use the
generator's passive/context entries and their character/trigger evidence;
neither classification certifies every class journey.

| Work | Source/contract | Resolver/access | Art | Verification |
| --- | --- | --- | --- | --- |
| L4 spell counts, slots, class resource capacities | Source read | Implemented | Existing selection UI | Arithmetic and spending tests pass |
| L4 feats and derived-stat recalculation | Source read | ASI implemented; other feats pending | Sheet/review presentation | ASI tests and actual review/choice/confirm UI checked |
| Existing-save advancement choices and persistence | Accepted | L4 pending ASI and sequential confirmation implemented | Review UI | Unit/save tests and existing L3→L4 browser journey pass |
| Barbarian L1: Rage, Unarmored Defense, Weapon Mastery | Source read | Rage, defense, creator mastery training and common mastery primitives implemented; replacement choices remain C1 | Four directional poses, portrait, active icons | Rules tests, Rage HUD and E3 mastery evidence |
| Barbarian L2: Danger Sense, Reckless Attack | Source read | Implemented | Separate attack choice | Helper and player-action tests pass |
| Barbarian L3: Primal Knowledge, Berserker Frenzy | Source read | Skill choice, Frenzy, optional Strength Hide/Search implemented; other story checks pending | Sheet/trigger evidence | Frenzy action test and Primal Search browser action pass |
| Barbarian L4: feat, third mastery, three Rages | Source read | ASI and Rage capacity implemented; mastery and other feats pending | Review UI | ASI confirmation and spent-resource tests pass |
| All ten class prerequisites and subclass features | Audit in progress | Pending | Per-feature | Pending |
| Fighter Champion: Improved Critical / Remarkable Athlete | Source read | Critical threshold, Athletics/Initiative benefits and optional post-critical movement implemented | Existing roll evidence and movement choice | Champion/mastery regressions and E3 inspected movement evidence |
| Eligible cantrips and L1/L2 spells, including missing resolvers | Audit in progress | Pending | Per-spell | Pending |
| Druid known forms (Wolf and Rat at L2, Black Bear at L4) | SRD eligibility and user-scoped roster | Known-form combat choice, level grants and legacy learning | Eight-direction idle and combat sheets, HUD portraits | [C3 verification](c3-wild-shape.md) |
| Required shared primitives: mastery, optional interrupts, rest recovery, areas | E2–E6 and rest contracts delivered | Common mastery, Use/Skip, healing allocation, rest recovery, Fog Cloud/Entangle fields implemented; further consumers remain C1/C2 | Backend-owned controls/overlays | See combat-engine delivery and rest evidence below |
| Short Rest / Hit Point Dice / Arcane Recovery | Source read | Implemented in authored rest locations; slot options enforce once per Long Rest | Backend-authored world buttons | Rules tests, save/reload, actual rest/heal/recover browser journey pass |

Barbarian art: dedicated eight-direction idle/attack/defend/hit sheets, 384×512
portrait, Rage and Extend Rage icons are indexed and synchronized. Contact sheets
and isolated Playwright map screenshots were read: four idle camera yaws, three
combat poses, and the Rage activation HUD. QA fixture: `barbarian-level-four`.
Root verification passed with 644 backend tests, full TypeScript, zero-warning
lint, frontend assertions, asset checks and generated inventories. A subsequent
gold-only Barbarian fix passed 37 targeted combat, Barbarian and Champion tests:
Unarmed Strike is usable with zero damage dice, including Opportunity Attacks;
critical hits do not double its flat damage. These checks do not certify the
pending ledger rows. The shared Barbarian pose still depicts the default greataxe
loadout; equipment-specific unarmed art is not present.
The `level-four-advancement` isolated fixture supports the actual review, ASI choice
and confirmation journey. Constitution +2 advances the test Barbarian from 32 to
45 maximum HP; the separate legacy-L4 save test adds four retroactive HP without
granting another class level or replenishing spent Rage uses.
Root verification included all 722 image decodes, eight fixture checks,
fixture/import/capability inventories and canonical skill mirror checks.

## Shared progression contract

Short Rest contract (Rules Glossary → Short Rest / Long Rest, pinned PDF):
one hour in an authored rest location; living characters recover the specific
short-rest feature uses. Players may spend Hit Point Dice one at a time after
seeing each result (die + Constitution, minimum one HP, capped at maximum HP).
The backend persists spent dice and the current rest's eligible characters.
Leaving the rest closes further spending; invalid/stale choices spend nothing.
Long Rest restores all Hit Point Dice. Existing adventure restrictions on active
ongoing damage and authored safe rest locations remain the engine adaptation;
resting does not introduce random encounters. No spell slot, combat action,
Concentration, save, target shape or new art is involved. User policy on level-up
resource preservation applies to the added Hit Point Die capacity as well.
Wizard Arcane Recovery (Classes → Wizard → Level 1): after a Short Rest,
choose a legal combination of expended slots totaling at most half Wizard level,
rounded up; once per Long Rest. Through L4, offer one/two L1 slots or one L2 slot
when expended and eligible. Skipping the choice spends nothing. The rest action
list is backend-owned; this is not a combat cast button.

| Property | Decision | Source |
| --- | --- | --- |
| Identity | Class advancement, passive class feature, levels 1–4 | pdf |
| Access | Ten classes above; saved and new characters; explicit pending choices | user |
| Economy | No combat action, slot, Concentration, target, save, damage, area, projectile, or duration: character configuration | common-sense |
| HP | Fixed class gain plus Constitution modifier, minimum 1; Constitution modifier changes adjust HP maximum for all attained levels | pdf |
| Resources | Apply capacity increases while preserving amount already spent; no level-up reset | user |
| Spells | Class feature tables; cantrip gain at L4 for full casters; full caster slots 4/3; Paladin/Ranger slots 3/0 | pdf |
| Feats | Choose a qualifying feat; ASI +2 to one or +1 to two, maximum 20 | pdf |
| Validation/cancel | Atomic validation on a copy; canceled or stale submissions change nothing | common-sense |
| Ownership | Python computes eligibility, counts, stats, choices and persisted state | common-sense |
| Art | No new sprite for passive advancement; readable review and character-sheet evidence; active abilities have separate contracts | common-sense |
| Checks | Rules-based expectations, invalid/stale submissions, spending, save/reload, actual isolated UI screenshots | common-sense |

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
