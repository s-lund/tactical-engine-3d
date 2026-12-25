# C1 class features, feats and subclasses

Scope: the ten accepted single classes, character levels 1–4. Source audited
14 September 2026: Classes and Feats in `rules/SRD_CC_v5.2.pdf` (fresh extract
in `tmp/c1-source.txt`). C2 owns missing spell resolvers and subclass spell
access; C3 owns expanded Wild Shape forms; W4 owns authored story consumers.
This ledger is an implementation checklist, not a completion claim.

## Accepted adaptations

- Retain the facing-based flank/behind Sneak Attack trigger. The user reaffirmed
  this on 14 September; do not replace it with the canonical Advantage/ally trigger.
- Climbing and jumping opportunities must be supplied by the engine and fit the
  authored narrative. Class benefits affect those opportunities; they do not
  create arbitrary traversal through scenery.
- Existing saves may postpone missing choices. Retain their current abilities;
  apply new benefits only after selection. Never restore spent uses or damage.
- Reuse backend-owned Use/Skip decisions, atomic validation, REST playback,
  individual Initiative, and existing rest locations. No new timing policy.

## Per-class/per-level audit

Existing code: `srd/character.py`, `srd/kits.py`, `srd/abilities.py`,
`srd/l2_abilities.py`, `srd/spell_access.py`, `adventure/level_choices.py`,
`adventure/progression.py`, `adventure/resources.py` and their maintained tests.
“Existing” below means code exists, not that this revision has passed acceptance.

| Class | L1 | L2 | L3 | L4 |
| --- | --- | --- | --- | --- |
| Barbarian | Existing Rage, Unarmored Defense, mastery training | Existing Danger Sense, Reckless Attack | Existing Berserker/Frenzy, Primal Knowledge; story checks W4 | Third mastery, ASI, Alert, Savage Attacker, Skilled and qualifying Grappler implemented; Magic Initiate pending |
| Bard | Existing spellcasting and Bardic Inspiration; audit optional roll use | Existing Expertise, Jack of All Trades | Lore: three skill choices and Cutting Words needed | Feat choices; spell counts existing |
| Cleric | Existing spellcasting/Divine Order, extra cantrip/check bonus | Existing Divine Spark, Turn Undead and recovery | Life: Disciple of Life implemented; Preserve Life pending; domain spells C2 | Shared feat increment; spell counts existing |
| Druid | Spellcasting, Primal Order (`magician` Arcana/Nature bonus + extra cantrip; `warden` armor/martial), `Druidic` language & `Herbalism Kit`, `speak_with_animals`; Druidic story consumers W4 | Wolf Wild Shape (expanded forms C3); `Wild Companion` familiar consumer (Fey Owl, Wild Shape or L1+ slot, Long Rest expiry) | Circle of the Land: `Land's Aid` (10-ft Sphere CON save 2d6 Necrotic/half + chosen ally 2d6 heal) & land spells | Feat choices; forms C3 |
| Fighter | Second Wind verified; shared style/mastery work below | Action Surge verified; optional Tactical Mind implemented | Champion critical/Athletics/Initiative/movement verified | Sequential advancement preserves spending; three-use Second Wind capacity verified; shared choices below |
| Paladin | Existing spellcasting, Lay On Hands, mastery training | Existing Smite and styles; cantrip choices need access work | Devotion: Channel Divinity, Divine Sense, Sacred Weapon needed; oath spells C2 | Feat choices |
| Ranger | Existing spellcasting, Favored Enemy, mastery training | Existing Deft Explorer and styles; cantrip choices need access work | Hunter: Lore and choice of Colossus Slayer/Horde Breaker needed | Feat choices |
| Rogue | Existing Expertise, directional Sneak Attack, mastery; audit language access | Existing Cunning Action | Thief: Fast Hands, authored Second-Story Work and Steady Aim needed | Feat choices |
| Sorcerer | Existing spellcasting, Innate Sorcery | Existing Font and bounded Empowered/Quickened; all ten Metamagic choices and exact consumers needed | Draconic Resilience implemented; Draconic spells C2 | Shared feat increment; spell counts existing |
| Wizard | Existing spellcasting, spellbook and Arcane Recovery; ritual consumers W4 | Existing Scholar | Evoker: Potent Cantrip implemented for live damaging cantrips; Evocation Savant C2 | Shared feat increment; spell counts existing |

## Shared checklist

- [x] Mastery advancement, legacy backfill and legal Long Rest replacement within the live weapon catalog (every live weapon property tag reconciled with `srd/mastery.py`).
- [x] Origin feats: Alert (Initiative proficiency/swap), Magic Initiate (Cleric/Druid/Wizard lists, INT/WIS/CHA casting ability, 2 cantrips + 1 always-prepared L1 spell, 1/Long Rest free cast + owned-slot & upcast support, level-up Spell Change, repeatable on distinct lists, nonblocking legacy Acolyte/Sage backfill, creator/level-up/combat/exploration/Shield consumers), Savage Attacker (existing weapon consumer), Skilled (three skill/tool choices, repeatable).
- [x] General feats: preserve ASI; Grappler ability increase, Punch and Grab,
  attack Advantage and Fast Wrestler. No feats from other publications.
- [x] Fighting Styles: Archery, Defense, Great Weapon Fighting and Two-Weapon
  Fighting, plus class cantrip alternatives; legal gain/replacement choices.
- [x] Durable feature choices, nonblocking backfill, atomic rejection and
  resource preservation through advancement/rest/save/export/reconstruction (for all art-free C1 items: shared feats/styles/weapons, Fighter, Rogue, Bard, Cleric, Paladin, Ranger, Wizard, Barbarian; Sorcerer except user-deferred Subtle).
- [x] Resolver and access evidence for Druid non-form features (`Land's Aid`, `Wild Companion` Fey Owl familiar, `Primal Order: Magician` Arcana/Nature bonus, `Druidic` language & `Herbalism Kit` tool proficiency — shipped 2 December 2026 in `srd/wave_d2.py`, `game_wave_d2.py`, `srd/checks.py`, `srd/character.py`, `srd/feature_rules.py`, `tests/test_c1_druid_and_wave_d2.py`; expanded Wild Shape forms remain deferred C3).
- [x] Active feature icons/playback and inspected isolated Playwright screenshots for shipped C1 items (`c1-wizard`, `c1-barbarian`, Magic Initiate creator/combat/L4, and `?check=wave_d2` + Drowned Mill exploration on isolated ports `3069`/`8069` & `3071`/`8071`).
- [x] Local verification and C4 ten-class L1–L4 acceptance completed **3 December 2026** ([acceptance record](c4-ten-class-acceptance.md), `tests/test_c4_ten_class_acceptance.py`, isolated Playwright QA on `3075`/`8075`). Hosted CI evidence remains pending an authorized push.

## Implemented increment

- Fighter's optional Tactical Mind preserves the failed check and defers its
  consequences until Use/Skip. Only a successful bonus spends Second Wind.
  Saved-character progression, active features, Champion triggers and recovery
  are covered in [the Fighter acceptance record](c1-fighter.md).

- Mastery additions at advancement or later, nonblocking older-save choices,
  and Long Rest replacement within the live catalog. Fighter/Barbarian may
  replace at most one; Rogue/Paladin/Ranger may replace their chosen kinds.
- Alert proficiency and optional Initiative Swap before tie resolution;
  each owner receives one decision, and stale/invalid input changes nothing.
- L4 Alert, Savage Attacker, Skilled (three skill/tool proficiencies) and
  Grappler choices alongside ASI. Origin-granted nonrepeatable feats cannot
  be selected again. Conditional Skilled choices do not grant anything when
  another feat is selected.
- Grappler ability increase, source-owned attack Advantage, Fast Wrestler
  dragging costs and optional Punch and Grab after an eligible unarmed hit.
- Life Domain Disciple of Life, Draconic Sorcery Draconic Resilience, and
  Evoker Potent Cantrip for existing damaging cantrip resolvers. Missing
  spell consumers remain C2. Other features of those subclasses are pending.
- Save/library/party capture includes changed mastery, tool proficiencies
  and the idempotent Draconic HP marker. Same-level choice reviews do not
  demand another level or refill spent resources.

C1 remains open: Magic Initiate and its casting-source/access path; remaining
class/subclass features and choices listed above; additional weapon consumers;
and final feature-by-feature acceptance. This increment does not complete C1.

## Local evidence, 14 September 2026

Final root verification passed with 889 backend tests and three skips, frontend
TypeScript/lint/assertions, asset validation/decoding, generated inventories and
skill mirrors. The rest-window regression is included. Diff whitespace checks
also passed with Windows line endings accounted for.

Official Playwright MCP on isolated ports 3041/8041, disposable data:

- Inspected `tmp/visual-checks/c1-alert.png`: optional ally swap and Skip.
- Inspected `tmp/visual-checks/c1-grappler.png`: Punch and Grab follow-up;
  clicking Grapple applied source-owned Grappled, spent no additional action,
  and retained the Bonus Action. Attack setup used the test API; the follow-up
  was a real browser click. This is focused feature evidence, not R3 acceptance.
- Inspected `tmp/visual-checks/c1-skilled.png`: conditional skill/tool selection.
- Inspected `tmp/visual-checks/c1-delayed-mastery.png`: choose a feat at L4,
  postpone mastery, then reopen a same-level review. Grappler Strength increased
  to 18; one remaining Rage use stayed one; unused Skilled choices granted no
  proficiencies. Earlier Alert plus delayed mastery journey also passed.

No push was requested; there is no hosted Verify evidence for these changes.

## Shared configuration contract

Subclass passive contract (`pdf`: Classes → Life Domain / Draconic Sorcery /
Evoker): Disciple of Life adds 2 + slot level when a slotted spell restores HP
on the casting turn. Draconic Resilience adds 3 max HP at L3 and 1 at L4,
and offers unarmored AC 10 + Dexterity + Charisma. Potent Cantrip deals half
cantrip damage on a miss/successful save without riders. The sole pinned
subclasses are assigned at L3, preserving any explicit existing value
(`common-sense`, consistent with Champion). HP gains preserve damage and
never revive a zero-HP character (`user`). No extra action, resource, slot,
Concentration, targeting, travel or duration; each consuming spell retains its
existing contract. Existing healing/attack/armor presentation supplies evidence.

Alert contract: Initiative adds proficiency; optional swap with one willing,
non-incapacitated ally immediately after rolling (`pdf`). The player controls
consent for party allies; multiple owners choose in stable ID order, followed
by the existing tie chooser (`common-sense`). Skip spends nothing. No action,
resource, duration, range/LOS constraint, attack/save, damage/heal, icon or VFX;
evidence is the Initiative display and backend-owned pending decision.

Grappler contract: L4, Strength or Dexterity 13+, +1 Strength or Dexterity
(cap 20); Advantage against one's own grappled target; no extra dragging cost
for a target of equal/smaller size (`pdf`). After an Unarmed Strike hit in the
Attack action on one's own turn, optional Punch and Grab once per turn uses
the existing Grapple save/hand/size/reach rules, without another action (`pdf`).
Use/Skip, stale rejection and queued playback use existing decisions
(`common-sense`). No spell slot, Concentration, healing, projectile or new
duration; grapple source/lifetime remains the existing condition system.

Identity: feature IDs and English PDF labels (`pdf` labels, `common-sense` IDs).
Kind: class feature or feat (`pdf`), available at the levels above (`pdf`).
Selection and persistence: backend owns legal options, counts, prerequisites,
revision and saved selections (`common-sense`); postponement and preservation
of spent resources/damage are `user`. Cancellation or invalid/stale input has
no effect. Configuration has no Action/Bonus Action/Reaction, spell slot,
Concentration, combat target/range/shape/LOS, damage/healing/save, duration,
projectile, impact or persistent VFX (`n/a`: character configuration).
Passives require sheet/trigger evidence, not cast buttons. Active consumers
require their own economy/target/resolution contract and icon/playback evidence.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
