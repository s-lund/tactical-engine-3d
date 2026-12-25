# Spell-access contract

Sources: Classes → each class's Spellcasting, Features table, and Spell List;
Wizard → Spellbook / Evocation Savant; relevant subclass spell tables in
rules/SRD_CC_v5.2.pdf. Required attribution is in NOTICE.

User decisions: character levels 1–3 for nine existing classes; saved characters
choose spells; demos retain catalog access; creator/level-up/rest choices with
editable recommendations; optional Reactions pause with Use/Skip. Scroll copying
is deferred. This contract concerns access, not individual spell resolution.

| Property | Contract | Source |
| --- | --- | --- |
| Identity | Spellcasting access; class feature; separate selected cantrips, prepared spells, Wizard spellbook | pdf |
| Level | Character levels 1–3; full casters reach spell level 2 at character 3, Paladin/Ranger remain spell level 1 | pdf |
| Counts | Wizard/Cleric/Druid/Bard prepared 4/5/6; Sorcerer 2/4/6; Paladin/Ranger 2/3/4; cantrips 3/3/2/2/4 respectively | pdf |
| Wizard book | Six first-level spells initially; two eligible additions each level; two extra Evocation spells at Evoker 3 | pdf |
| Automatic grants | Always-prepared class/subclass spells excluded from prepared limit; feature controls not selectable spells | pdf |
| Economy | n/a: selection is not casting and never refunds HP/slots/uses | pdf/common-sense |
| Timing | Creator initially; additions on level gain; Wizard/Cleric/Druid prepare on Long Rest; Paladin/Ranger replace one on Long Rest; Bard/Sorcerer replace one on level gain | pdf |
| Cantrip replacement | Follow individual class Spellcasting entry; do not offer unrestricted rest replacement | pdf |
| Target/shape/range/LOS | n/a: owned character configuration, not a battlefield target | common-sense |
| Damage/save/heal/crit/conditions | n/a: selection does not resolve a spell | common-sense |
| Cancellation/no-op | Cancel edits makes no mutation; validation is atomic | user/common-sense |
| Invalid selection | Reject duplicates, cross-class spells, over-level spells, illegal counts and unknown ids before writes | pdf/common-sense |
| Wrong owner/combat changes | Reject selection outside backend-authorized creation, level-up, or rest window | common-sense |
| Legacy/save/encounter | Normalize legacy choices; preserve existing legal selected spells where possible; never infer demo status from a saved loadout id | common-sense |
| Art | n/a new sprite: selection uses existing spell icons/names; new abilities have separate art contracts | common-sense |
| Checks | Tampered requests, progression, rest restrictions, resource preservation, persistence, creator and choice UI screenshots | common-sense |

Wizard preparation chooses from its book. A spellbook addition is not an
automatic preparation. Recommendations are backend data and editable; React
does not compute eligibility or class progression.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
