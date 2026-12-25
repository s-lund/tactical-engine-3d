# BM25a — quartet level-five mechanics contracts

Contract revision: `bm25a-g0-v1`. Author: BM25a sub-agent. Separate reviewer:
coordinator, accepted G0-FND/F/R/CS/L/D-FEAR/S on 2 October 2026.
Base: `810f991f981831af879e77e3f38ea51b57c7561c`.
This is an authoring contract, not evidence of implemented gameplay.

The four [BM24 choices](BM24_RECONCILIATION.md#accepted-decisions) remain fixed:
0814 botanical dwellings next; Champion Fighter, Draconic Sorcerer, Life Cleric
and Thief Rogue level five first; the continuing full route earns level five;
connected optional arcs. On 2 October 2026 the user additionally chose **Fireball
for Sorcerers, retaining existing lower-level selections**. Fly adaptation is
pending; it blocks only the flight consumer and flight-dependent authored routes.

## Source and release boundaries

All `pdf` rows mean the named section of
[rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf), read from a fresh extraction
of that exact file on 2 October 2026. Printed pages and PDF pages agree.
No newer rules, wiki recollection or live SRD is substituted. `user` means an
accepted decision cited here; `common-sense` means an engine/API or presentation
choice preserving the named rule. No `web` rows are needed.
The [interfaces](C5_L5_INTERFACES.md) define ownership and dependency release.

| Slice | Version | Source sections / PDF pages | Release condition |
| --- | --- | --- | --- |
| G0-FND | v1 | Character Advancement p22; Cleric Features p36; Fighter Features p47; Rogue Features p62; Sorcerer Features p65 | Separate coordinator review; independent of Fly |
| G0-F | v1 | Fighter: Extra Attack/Tactical Shift p48; Attack Action p177; Champion p49 | Reviewed attack continuation and optional movement signatures |
| G0-R | v1 | Rogue: Cunning Strike/Uncanny Dodge p63; Poisoner's Kit p90 | Reviewed pre-roll choice, personal kit and visible-hit Reaction signatures |
| G0-CS | v1 | Cleric: Sear Undead p37; Sorcerer: Sorcerous Restoration/Font of Magic p66; named cantrips | Reviewed rest/scaling/Turn Undead hooks |
| G0-L | v1 | Life Domain p39; Mass Healing Word p148; Revivify p159; Dead p180; Components p105–106 | Reviewed material, death-time and revival-state signatures |
| G0-D-FEAR | v1 | Fear p130; Frightened p182; Attack Action p177; Interacting with Things p13 | Reviewed drop/retrieval, forced turn and sight signatures |
| G0-D-FLY | v1, held | Fly p133; Flying/Fly Speed/Falling p182; Speed p188–189 | User's bounded-flight adaptation and measured geometry contract |
| G0-S | v1 | Fireball p131; Font of Magic p66; Spell Slots p103–104; named lower-rank entries | Fireball scope accepted; reviewed effective-slot contract |

Every implementation worker rereads its entries. New signatures or play choices
change the affected slice version; retain evaluated historical freezes.

## Current consumers

| Surface | Actual base consumer | Existing behavior / C5 dependency |
| --- | --- | --- |
| XP/advancement | [progression.py](../../../engine-backend/adventure/progression.py), [advancement.py](../../../engine-backend/adventure/advancement.py), [district_progression.py](../../../engine-backend/adventure/district_progression.py) | XP table and preview cap four; district record XP and revisioned sequential commit already work. Raise only accepted roster's ceiling. |
| Capacity/recovery | [resources.py](../../../engine-backend/adventure/resources.py) | Durable/arena copies, spent-capacity preservation, Hit Dice, Short/Long Rest exist; slot loops currently `(1,2)`. |
| Types/access | [models.py](../../../engine-backend/models.py), [spell_access.py](../../../engine-backend/srd/spell_access.py) | Unit slot fields and cast intent stop at two; choice tables and pending view stop at four; ordinary pools contain no tier-three metadata. |
| Features | [feature_rules.py](../../../engine-backend/srd/feature_rules.py), [sneak.py](../../../engine-backend/srd/sneak.py) | Idempotent Draconic HP and Disciple healing exist; Sneak dice already scale to 3d6. New L5 features absent. |
| Optional interrupts | [game_decisions.py](../../../engine-backend/game_decisions.py), [game_reactions.py](../../../engine-backend/game_reactions.py) | Stable Use/Skip, queued decisions, pre-damage Shield continuation exist. Reuse; do not roll twice. |
| Spells | [game.py](../../../engine-backend/game.py), [game_l2.py](../../../engine-backend/game_l2.py), [game_status.py](../../../engine-backend/game_status.py) | Owned damaging cantrips hardcode one die. Selected status upcasts exist; other first-level paths hardcode base dice. |
| Death/drain | [dying.py](../../../engine-backend/srd/dying.py), [drain.py](../../../engine-backend/srd/drain.py) | Death saves, instant death, zero-HP sources, dropped weapon and maximum reduction exist; no timestamp or Revivify/material consumer. |
| Terrain | [grid.py](../../../engine-backend/grid.py) | Authored heights in feet and swimming cost; no airborne altitude/landing/fall runtime. |
| Saves | [campaign_state.py](../../../engine-backend/adventure/campaign_state.py), [campaign_manual_saves.py](../../../engine-backend/campaign_manual_saves.py), [storage_records.py](../../../engine-backend/storage_records.py) | Campaign schema 4 recursively complete; named digest version 4; JSON character/legacy schema 1. Explicit migration required. |
| Exploration healing | [district_healing.py](../../../engine-backend/adventure/district_healing.py) | BM18 one-round time, rank-one-only Cure Wounds/Healing Word, shared potions; retain default. C5 pair needs actual new consumers. |

## Quartet foundation

| Requirement | Contract | Source |
| --- | --- | --- |
| Attained level / XP | L5 at individual 6,500 XP; 6,499 retains L4; excess preserved, no L6. BM23 starts 2,775 each: at least 14,900 new party XP on full route. | `pdf` Character Advancement p22; `user` BM24 pacing |
| Supported builds | Exact accepted class/subclass pairs. Other builds retain L1–L4 resources/choices/XP with truthful L5 limitation. No grant by sprite kind. | `user` BM24 quartet |
| Confirmation | Quiet exploration, one next level at a time, exact target/revision and required spell/feature choices; stale/duplicate/invalid changes nothing. Earlier pending choices first. | `common-sense` existing advancement |
| Proficiency | PB 3 after confirmation; recompute weapon/spell attacks, proficient saves, skills/Expertise, DC and Initiative consumers idempotently. | `pdf` Character Advancement; Proficiency |
| HP / Hit Dice | Existing deterministic average+CON minimum 1; Fighter d10, Rogue/Cleric d8, Sorcerer d6. Five total dice, preserve spent/damage. Draconic Resilience adds exactly one more maximum/current HP if living; drain amount retained. | `pdf` Core Traits/Level Advancement; `common-sense` existing average/sync |
| Fighter capacities | Second Wind 3, Action Surge 1, mastery 4; no new feat/mastery pick merely at five. | `pdf` Fighter Features p47 |
| Rogue capacities | Sneak 3d6 once per turn; preserve accepted facing/flank/Advantage adaptation. No new Expertise/mastery choice at five. | `pdf` Rogue Features p62; trigger `user` |
| Cleric capacities | Slots 4/3/2, Channel Divinity 2; four cantrips plus existing Thaumaturge extra; ordinary prepared 9; four previous Life spells+Mass Healing Word/Revivify excluded from nine. | `pdf` Cleric Features p36/Life p39 |
| Sorcerer capacities | Slots 4/3/2, SP 5, Innate Sorcery 2, five cantrips, ordinary prepared 9; four previous Draconic spells+Fear/Fly excluded from nine. No new Metamagic count at five; existing replacement rule. | `pdf` Sorcerer Features p65/Draconic Spells p70 |
| Lower selections | Preserve legal lower picks, gear, supplies/spending. Fireball eligible ordinary pick, not silently forced into every saved build. | `user` Fireball; preservation `common-sense` |
| Capacity delta | Preserve spent slots/uses and Font excess. L4→L5 adds 2 rank 3 slots and 1 maximum/current SP; no refund rank 1/2 spending. Preserve HP-maximum reduction. | `common-sense` existing advance behavior |
| Long Rest | Restore eligible capacities/normal maximum/HP/Hit Dice through existing authored rest; Font excess vanishes, Restoration resets. No revival from rest. | `pdf` Long Rest/class entries |
| Short Rest | Existing recovery, optional Hit Dice; Sorcerer may choose up-to 2 missing SP once until Long Rest. Skip/full spends no Restoration use. | `pdf` Sorcerous Restoration; optional controls `common-sense` |
| Durable saves | Require all new fields in new complete snapshots. Explicit old version migration never refunds spending. Old dead records have unknown death time, never recent-death eligibility fabricated. | `common-sense` fail-closed records; deadline `pdf` |

## Full property checklist: inherited rows

Every per-ability row below inherits these filled properties. An override wins.
This is the ability-creation checklist expressed as shared defaults plus explicit
individual values, including n/a with a reason; it is not a skipped checklist.

| Checklist field | Filled value unless overridden below | Source |
| --- | --- | --- |
| SRD name / section / filename | Exact English label and source section in identity/release tables; `rules/SRD_CC_v5.2.pdf`. | `pdf` |
| Machine id | Identity table; existing ids preserved. | `common-sense` |
| Kind / class source / level / prepared-known-always | Identity table; feature level is character class level, spell rank separate. | `pdf` |
| Reuse key | Existing id for existing art; new id for new active icon. Passive n/a because feature is triggered, not cast. | `common-sense` |
| Cost / slot / rest uses / concentration / duration | Individual economy table. n/a rest uses for unlimited passives/cantrips; n/a slot for nonspells. | `pdf` |
| When slot consumed | Actual paid slot and economy once after legal confirmation; targeting, cancel, stale/invalid and whole guaranteed no-op spend nothing. | slot `pdf`; hybrid boundary `common-sense` accepted lock |
| Ritual | n/a: new entries are nonritual spells or class features; existing rituals unchanged. | `pdf` |
| Components V/S/M | Exact spell entries below; features n/a unless personal Kit. Retain accepted existing component-limited sandbox except BM24 required personal Revivify diamond; Verbal silence consumer still applies. | mechanics `pdf`; scope `user` existing lock/BM24 |
| Shape / range / radius-length / origin / targets / max | Individual targeting row; feet divided by 5 in backend's existing grid metric. | `pdf`; grid mapping `common-sense` |
| LOS / clear path | Seeing required when named entry says so; total cover blocks direct targeting per actual LOS consumer; no hidden ids disclosed. | `pdf`; projection `common-sense` |
| Friendly fire | All sides where entry permits; damaging areas include allies and caster; choose exclusions only where entry permits. | `pdf` |
| Preview / cancellation | Backend `strike_tiles` and `attackable_unit_ids`; ground area also `ability_tiles`; self no targeting mode. Esc/Cancel no spend. No new `ability_unit_ids` or client ranges/shapes. | `common-sense` existing architecture |
| Attack-save-auto-contest / save ability / success | Individual resolution table; n/a save/DC for attack/auto/movement/rest rows. | `pdf` |
| DC | Spell 8+PB+casting modifier; existing Innate Sorcery +1 for Sorcerer spells; Cunning Strike 8+PB+DEX. | `pdf` |
| Crit | Attack damage dice twice, modifiers once; forgone Sneak die removed before doubling. n/a for saves/heal/revival/movement/rest because no attack roll. | `pdf` |
| Damage / type / upcast | Individual resolution row; n/a for heal/status/movement/rest because no damage; no assumed upgrade without named entry. | `pdf` |
| Heal cap / temporary HP | Restore at most current maximum minus HP, including drain; temporary HP separate. n/a for nonheals; revival exact return state separate below. | `pdf`; cap `common-sense` |
| Forced movement / conditions / terrain change | Individual resolution row; n/a if no such effect; authored tags alone cannot mutate conditions. | `pdf`; tags `common-sense` |
| Resistance / vulnerability / immunity | Typed damage pipeline once; condition immunity per actual condition. n/a for pure healing/revival/movement/rest. | `pdf` |
| Cover | Actual AC/DEX-save and total-cover consumers; Sacred Flame ignores half/three-quarters save benefit. No tint-only mechanics. | `pdf` |
| Footprints / partial area / own area | A creature affected once if an occupied legal cell lies in area; normal full-footprint movement legality; no per-tile damage duplication. n/a partial/own area for single/self effect. | `common-sense` existing grid geometry |
| Ranged-in-melee | Ranged attack rolls only: eligible adjacent hostile who sees caster. n/a for save/automatic/touch/self/rest rows. | `pdf` |
| Existing concentration / overlaps | Legal new concentration replaces old; same spell effect never stacks; expiry/interrupt removes linked effects. n/a if no concentration/area. | `pdf` |
| Wrong condition / adventure tags | Cure n/a unless specified; do not infer Poisoned etc. from narrative tags. | `common-sense` existing contract |
| Enemy AI | New player quartet grants do not expand enemy spell AI. Required Fear/Turn Undead forced turn consumers do run. | `common-sense` bounded roster |
| HUD / travel / impact / persist / pose / demo | Individual art rows; active dedicated icons in Spells / Abilities, passives readable inspection and actual trigger. Spell attack pose reused; diagnostic helpers use isolated data, no grants in earned journey. | `common-sense` ability/visual workflow |

## Ability identities and economy

| Id / label | Kind / source / access | Cost, slot, rest uses, concentration, duration | Source |
| --- | --- | --- | --- |
| `extra_attack` / Extra Attack | class_feature, Fighter 5, automatic own-turn Attack | Attack Action continuation; slot 0, unlimited, no concentration; remainder ends at turn end | `pdf` Fighter p48 |
| `tactical_shift` / Tactical Shift | class_feature, Fighter 5, optional Bonus-Action Second Wind trigger | No additional action/slot/use, no concentration; immediate half-Speed movement window | `pdf` Fighter p48 |
| `cunning_strike_poison` / Cunning Strike: Poison | class_feature, Rogue 5, optional Sneak damage | Forgo 1d6 before rolling; no extra action/slot/use/concentration; Poisoned 1 minute, repeat CON at target turn end | `pdf` Rogue p63 |
| `cunning_strike_trip` / Cunning Strike: Trip | class_feature, Rogue 5, optional Sneak damage | Forgo 1d6; no extra action/slot/use/concentration; Prone until normal standing/ending | `pdf` Rogue p63 |
| `cunning_strike_withdraw` / Cunning Strike: Withdraw | class_feature, Rogue 5, optional Sneak damage | Forgo 1d6; no extra action/slot/use/concentration; immediately after attack movement | `pdf` Rogue p63 |
| `uncanny_dodge` / Uncanny Dodge | class_feature, Rogue 5, optional seen attack hit | Reaction, slot 0; shared availability until next own turn; instantaneous one-hit mitigation, no concentration | `pdf` Rogue p63 |
| `sear_undead` / Sear Undead | class_feature, Cleric 5, optional Turn Undead trigger | Same Magic Action/one Channel use, no extra slot/use/concentration; instant damage | `pdf` Cleric p37 |
| `sorcerous_restoration` / Sorcerous Restoration | class_feature, Sorcerer 5, optional completed Short Rest | No combat action/slot; once per Long Rest, no concentration; restore up to 2 expended SP | `pdf` Sorcerer p66 |
| `mass_healing_word` / Mass Healing Word | spell rank 3, Life Cleric 5 always prepared | Bonus Action, paid rank 3, slots limit uses; no concentration; instant; V | `pdf` entry p148/Life p39 |
| `revivify` / Revivify | spell rank 3, Life Cleric 5 always prepared | Action, paid rank 3 + consumed diamond 300+gp; no concentration; instant; V/S/M | `pdf` entry p159/Life p39; personal material `user` BM24 |
| `fear` / Fear | spell rank 3, Draconic Sorcerer 5 always prepared | Action, paid rank 3; concentration up to 1 minute; V/S/M white feather, unpriced/unconsumed | `pdf` entry p130/Draconic Spells p70 |
| `fly` / Fly | spell rank 3, Draconic Sorcerer 5 always prepared | Action, paid rank 3; concentration up to 10 minutes; V/S/M feather, unpriced/unconsumed | `pdf` entry p133/Draconic Spells p70 |
| `fireball` / Fireball | spell rank 3, Sorcerer 5 ordinary selectable | Action, paid rank 3; no concentration; instant; V/S/M guano+sulfur, unpriced/unconsumed | `pdf` entry p131; scope `user` 2 October |
| `font_convert_slot_3` / Convert L3 slot | class_feature, Sorcerer 5 Font control | Free, consume one rank 3 slot→3 SP capped 5; no concentration, instant | `pdf` Font p66 |
| `font_create_slot_3` / Create L3 slot | class_feature, Sorcerer 5 Font control | Bonus Action, spend 5SP→one rank 3 slot; no concentration; created excess vanishes Long Rest | `pdf` Font p66 |

## Fighter contracts

| Fields / interactions | Extra Attack | Tactical Shift | Source |
| --- | --- | --- | --- |
| Shape/range/origin/max/LOS | Current weapon or Unarmed Strike profile separately each attack; target may change; two attacks per own-turn Attack action. | Self, path starts after Second Wind; half effective Speed, full footprint/current legal backend route. | `pdf`; path mapping `common-sense` |
| Resolution/save/damage/conditions/terrain | Independent normal attack/AC/critical/damage/mastery; no new save/type/terrain. | Movement only, no save/damage/healing/terrain mutation; suppress OA on entire awarded path. | `pdf` |
| Action Surge/Light/Nick/OA | Each additional Attack Action gets two; Light/Nick extra separately bounded, OA remains one Reaction attack. Ordinary movement between attacks and one weapon equip/unequip per attack. | Second Wind activation spends Bonus Action/use once, restores available HP, then offers Tactical Shift; Tactical Mind does not trigger. No shift from preview/cancel/refused whole action. | `pdf`; no-spend `common-sense` |
| Full HP/downed/immune/wrong condition | No healing/cure; ordinary attack legal targets/typed defenses unchanged. | At L5, full HP or blocked healing may activate Second Wind when a legal beneficial Shift route exists: restore 0 HP, spend Bonus Action/use once, offer Shift. Refuse the whole action only when neither healing nor legal awarded movement can benefit. Downed/incapacitated cannot activate; Speed 0 offers no route. Existing full-HP/healing-blocked admission and resolver guards require a shared integrator correction. | Trigger `pdf` Fighter p48; whole-action no-op `common-sense` |
| Interruption/overlap/concentration | Remainder survives legal movement/mastery/Reaction/select/settle; target death allows retarget; end turn forfeits it. No concentration. | Use/Skip window distinct from Champion postcritical/Withdraw; do not overwrite awards. Revalidate living actor, effective Speed, path, full footprint and occupancy on Use and every playback beat; discovery interruption retains consumed path only. Existing `free=True` bypass requires a shared fix, not reuse as safe validation. No concentration. | `common-sense`; movement rule `pdf` |
| Ally/enemy/scenery/empty/footprint/own area | Weapon legal targets unchanged; no area. | Movement normal ally pass-through/occupancy/footprint; no creature target/damaging area. | `pdf`; grid mapping `common-sense` |
| Art | Passive sheet/trigger evidence; existing separate attack playback each strike; no fake cast/icon. | Dedicated optional movement icon/control; existing move playback; no travel projectile/impact/persistent VFX. | `common-sense` |

## Rogue contracts

| Fields / interactions | Poison / Trip / Withdraw / Uncanny Dodge | Source |
| --- | --- | --- |
| Shape/range/origin/max/LOS | Strike effects use eligible weapon/Sneak target. Poison/Trip one creature; Withdraw self path after attack. Dodge self against one visible attack hit. No area. | `pdf` Rogue p63 |
| Pre-roll cost | Offer after eligible hit established and before damage dice. L5 at most one effect or none; remove one original Sneak d6 before doubling remaining dice on critical. No post-roll change/refund. | `pdf`; offer timing `common-sense` |
| Poison | Personal physical Poisoner's Kit required, not another hero's stash or proficiency-only `tools`. Kit unconsumed. CON vs 8+PB+DEX; failure Poisoned 10 rounds; repeat at target turn end; success removes only source. | `pdf` Rogue/Poisoner's Kit |
| Trip | Target Large or smaller; DEX vs 8+PB+DEX after damage; failure Prone. No fixed expiry/heal/damage addition/terrain change. | `pdf` |
| Withdraw | Immediately after attack half effective Speed without OA; no save/damage/condition/terrain change. Declining movement does not refund sacrificed die. | `pdf`; no refund `common-sense` |
| Dodge | Seen attacker; attack-roll hit includes weapon/spell/critical/OA. Reaction halves that attack's damage rounded down; no save damage, automatic Magic Missile or unrelated hit pool. Shared damage pipeline before tempHP/HP/drain/concentration; original roll retained. | `pdf`; hook order `common-sense` |
| Immune/resist/vuln/downed/full/cure | Typed defense unchanged. Condition immunity blocks status without refunding die. Dead receives no new status, no resurrection/heal. Incapacitated rogue cannot Reaction. FullHP/cure n/a, not healing. | `pdf`; refusal `common-sense` |
| Ally/enemy/scenery/empty/partial/own/footprint | Eligible creature strike, one footprint once; partial/own area n/a, not an area. Withdraw normal footprint/occupancy/source-aware Speed rules, backend reachable list only. | `pdf`; projection `common-sense` |
| Once-turn/overlap/concentration/ranged melee | Accepted Sneak trigger unchanged, once per turn including off-turn. Sources isolated; Dodge competes for same Reaction as OA/Shield. Weapon ranged-melee unchanged; no concentration. | mechanics `pdf`; accepted trigger `user` |
| Art | Dedicated Poison/Trip/Withdraw decision and Dodge Reaction icons; normal hit/prone/poison/move playback; condition persist indicator. No invented projectile. | `common-sense` |

## Cleric and Sorcerer feature contracts

| Fields / interactions | Sear Undead | Sorcerous Restoration | Font rank 3 | Source |
| --- | --- | --- | --- | --- |
| Shape/range/origin/max/LOS | Same chosen Undead as Turn within 30 ft caster, each once, existing sight/cover. | Self after completed authored Short Rest, no area/range/LOS. | Self, no area/range/LOS. | `pdf`; existing targeting `common-sense` |
| Roll/save/result | Optional one shared max(1, WISmod)d8 Radiant roll; damage only original WIS failures. This damage does not end turn effect. | Chosen up to 2 missing SP, capped 5; no dice/save/damage/heal/status/terrain. | Slot→3 SP capped 5; 5 SP→one slot even over natural max; no dice/save/damage/heal/status/terrain. | `pdf` |
| Downed/dead/full/immune/partial/cure | Legal caster, live Undead only; typed Radiant defense. Fear immunity does not cancel Incapacitated/Sear on failed Turn save. Saved targets no Sear. No heal/cure. | Living eligible Sorcerer; fullSP no use. Repeated Short Rest cannot repeat until Long Rest; Skip/invalid no use. No heal/revive/cure. | Acting Sorcerer; cappedSP whole-no-op convert refuses; insufficient SP/slot refuses no spend. | `pdf`; hybrid `common-sense` |
| Overlap/concentration/own area | Only Sear damage exempt; later ordinary damage ends source. Self legal only if actual Undead type; no concentration. | No area/overlap/concentration; Long Rest resets use, durable marker survives restart. | No area/overlap/concentration; excess survives short rest/arena/save, vanishes Long Rest; minimum creation L5. | `pdf`; continuity `common-sense` |
| Art | Optional Sear icon at Turn activation, existing Turn burst+Radiant impact; no separate action. | Dedicated rest-option icon, no travel/impact/persist/attack pose because rest choice. | Existing Font icon/reuse with L3 detail; no projectile/area/persistent VFX. | `common-sense` |

## New spell contracts

Each row in this table is `pdf` from its named entry except the engine mapping,
hybrid refusal, ownership/atomicity and presentation, marked `common-sense` in
their cells. Personal Revivify material is additionally `user` BM24.

| Fields / interactions | Mass Healing Word | Revivify | Fear | Fly | Fireball |
| --- | --- | --- | --- | --- | --- |
| Shape/range/origin/radius/max | Seen chosen creatures within 60 ft, up to 6 including self. | Touch one dead creature within 5ft, retained body identity. | Self-origin 30 ft cone, every creature including allies. | Touch one willing creature; higher effective rank adds one per rank above 3. | Point within 150 ft, 20 ft-radius sphere; all creatures incl allies/caster. |
| Roll/save/success/crit | Auto healing, no save/crit. | Auto revival, no attack/save/crit. | WIS vs spell DC; success none; failure drop held things + Frightened. No damage/crit. | Auto speed/hover, no attack/save/crit. | DEX vs spell DC; fail 8d6 Fire, success half rounded down, no crit. |
| Heal/damage/upcast | 2d4+casting modifier; +1d4 per above 3; Life Disciple +2+effective rank each restored creature, current maximum cap. | Return 1HP; no rolled heal/upcast. Ongoing drain/effects retained. Maximum 0 refuses: return 1 HP cannot fit and maximum 0 kills (`common-sense` guard from rules). | No damage/heal/numeric upcast; sourced Frightened and end-turn retry below. | Fly Speed 60 ft + hover; no heal/damage; upcast adds targets. | +1d6 per above 3; uncarried/unworn flammable objects burn through actual authored object consumer. |
| Downed/dead/full/wrong condition | Living downed may recover consciousness; dead refused; all full/blocked no spend, mixed targets allow unaffected 0 (`common-sense` hybrid). | Dead within the last minute; unknown/overdue/old age/missing indispensable body/live refused. Legal revival clears death/zeroHP source/counters, retains Prone/dropped gear and ongoing conditions. | Immune Frightened blocks condition; failed-save drop separately occurs. Dead/scenery not valid creature. No heal/cure. | Willing living recipient; equal effect nonstacking, no heal/cure; scope held pending choice. | Downed damage normal death rules; creature once; objects only actual authored burning, no heal/cure. |
| Forced move/conditions/expiry/terrain | Instant, no movement/terrain/concentration. | Instant, no movement/terrain/concentration; no restoration of missing parts or reduced maximum. | Affected turn Dash + safest route away unless nowhere. End-turn WIS only if no LOS to caster. Concentration 1 minute; no wall clip/teleport. | Concentration 10 minutes/100 rounds; source loss/expiry removes flight. Hover prevents Prone/Incapacitated/Speed 0 fall **while active**; spell end aloft falls unless stopped. Measured clearance/landing/fall consumer required. | Instant area, no movement/concentration; real burning-object effects must resolve. |
| Sight/cover/partial/footprint/own | Seeing required; total cover blocks; chosen creature once. | Touch clear path; backend corpse list needed, no hp>0 filter (`common-sense`). | Cone clear path; each creature once; cannot exempt allies silently. | Touch clear path; full footprint/declared ceiling and landing; unmapped terrain unavailable (`common-sense`). | Sphere clear-path; each footprint once; partial area spends once; real own/allied damage. |
| Material/time/ownership | Personal slot, no material. | Personal accessible diamond 300+gp consumed; item+slot+revival atomic, no gold-subtraction substitute. Spirit may refuse per Dead. Durable actual death round, never now on load (`common-sense`). | Every actual held object drops at target tile; deactivate corresponding equipment; same owned item retained, no duplicate salvage. Existing weapon flag alone insufficient (`common-sense` implementation). | No invented carry capacity or flight over undeclared regional routes; flight-dependent route must supply measurements (`common-sense`). | Ordinary selectable, no free grant or overwritten lower picks (`user` scope); unpriced material retains current component limitation. |
| Art (`common-sense`) | Dedicated icon, cast pose, per-recipient healing impact; no travel/persist. | Dedicated icon, revival impact/legal corpse selection; no travel/persist. | Dedicated icon, cone preview/impact, persistent condition; no projectile. | Dedicated icon, cast/buff impact, backend flight state/declared altitude; no fake wings replacing rules. | Dedicated icon, traveling ball then area burst on point; no miss overshoot/persist unless actual burning. |

Revivify returns exactly 1HP: its specific entry and Dead determine the revival
return state. Disciple of Life modifies restored HP, not the separately specified
revival return state. Coordinator separately reviewed and accepted this source
interpretation for G0-L. Unknown legacy death time never becomes current time. Retain
the corpse's durable identity/state before removing an arena unit. Spirit refusal
and no-spend boundary require review of actual optional decision wiring; do not
silently fabricate consent for an NPC or add another clock.

## Cantrip upgrade ledger

All rows inherit the full property checklist. All are Action/slot 0 known choices,
no rest-use limit/numeric upcast. Damage uses **character level**; scope remains
accepted quartet 5. Exact named entries are `pdf`; existing id/art/API is
`common-sense`. Existing utility limitations remain truthful.

| Id / entry / PDF page | L5 targeting/resolution/components/duration | Actual base consumer / needed change | Interactions / art |
| --- | --- | --- | --- |
| `acid_splash` / Acid Splash p107 | Point 60 ft, 5 ft sphere; DEX none on success, 2d6 Acid; V/S instant | `game_status._resolve_area_spell`: base count 1→2 | Existing icon/bubble/burst; own/allied area, each footprint once |
| `chill_touch` / Chill Touch p115 | Touch melee attack 2d10 Necrotic; heal-block until end of the caster’s next turn; V/S instant | `game_status._resolve_c2_spell` ATTACKS 1→2 | Existing icon/contact; no heal-block on miss, no projectile/area |
| `fire_bolt` / Fire Bolt p132 | Creature/object 120 ft ranged attack 2d10 Fire; unworn/uncarried ignition; V/S instant | `game._resolve_ability`:1→2 | Existing bolt/icon; ranged-melee, actual authored ignition limitation |
| `poison_spray` / Poison Spray p153 | Creature 30 ft ranged attack 2d12 Poison; V/S instant | `game_status._resolve_c2_spell`:1→2 | Existing icon/spray; attack not CON save; no implicit Poisoned |
| `ray_of_frost` / Ray of Frost p157 | Creature 60 ft ranged attack 2d8 Cold; Speed−10 ft until start of the caster’s next turn; V/S instant | `game_status._resolve_c2_spell`:1→2 | Existing bolt/icon; source expiry/Speed floor 0 |
| `shocking_grasp` / Shocking Grasp p162 | Touch melee attack 2d8 Lightning; no OA until start of the target’s next turn; V/S instant | `game._resolve_ability`:1→2 | Existing contact/icon; does not disable every Reaction |
| `sorcerous_burst` / Sorcerous Burst p163 | Creature/object 120 ft ranged attack 2d8 chosen listed type; 8 explodes, extra dice maximum casting modifier; V/S; instantaneous | `game._resolve_sorcerous_burst`:1→2, preserve critical/explosion cap/type | Existing bolt/icon; no miss rider, explosion cap shared across original dice |
| `sacred_flame` / Sacred Flame p159 | Seen creature 60 ft DEX none on success;2d8 Radiant; half/threequarters cover ignored; V/S instant | `game._resolve_sacred_flame`:1→2 | Existing column/icon; no projectile/area/ranged-melee |
| `spare_the_dying` / Spare the Dying p163 | Creature 30 ft at L5 (15 ft at L1);0 HP not dead→Stable; V/S instant; no healing | Effective `srd.status_catalog`15 ft→30 ft | Existing icon/impact; dead/already Stable/nonzero HP refuse; no concentration/projectile |
| `guidance` / Guidance p138 | Touch willing, chosen skill +1d4 matching checks; V/S, concentration 1 minute | No L5 numerical upgrade; keep actual skill/source consumer | Existing icon/buff; invalid skill refuses, no heal/damage |
| `light` / Light p144 | Touch Large-or-smaller object not worn/carried by another; bright 20 ft+dim 20 ft; V/M, 1 hour | No L5 upgrade; authored object/light context and disabled fight reason remain | Existing icon/light; recast replaces, opaque cover blocks; no damage/heal |
| `dancing_lights` / Dancing Lights p121–122 | Range 120 ft, up to 4 lights dim 10 ft; V/S/M, concentration 1 minute; Bonus Action move 60 ft/adjacency 20 ft | No L5 upgrade; existing context/combat limitation remains | Existing icon/lights; no creature flight/damage/heal |
| `mage_hand` / Mage Hand p145 | Point 30 ft, 1 minute, V/S; object manipulation max 10 lb, no attacks/magic item activation | No L5 upgrade; actual authored interactions only | Existing icon/hand; no damage/heal/creature condition |
| `prestidigitation` / Prestidigitation p154 | Range 10 ft, V/S; minor listed effects, up to 3 noninstantaneous effects, up to 1 hour | No L5 upgrade; existing bounded utility consumer | Existing icon/context; no XP/gear/poison/damage from harmless effect |
| `thaumaturgy` / Thaumaturgy p169 | Range 30 ft, V; listed effects, up to 3 one-minute effects; booming voice Intimidation advantage | No L5 upgrade; existing authored utility consumer | Existing icon/context; no unsupported reveal/reward/damage |

The complete PDF-derived metadata also names `mending`, `resistance`,
`elementalism`, `message`, `minor_illusion`, `true_strike`; none is in current
executable `ABILITIES`, so not newly selectable in this C5 slice. No claim of a
complete Cleric/Sorcerer cantrip catalog or universally usable utility magic.

## Effective rank and existing lower selections

Intent `slot_level` is **paid** rank 1/2/3. Effective rank is separate (Twinned Fly
can be effective 4 while paid 3). Targeting, dice, Disciple, detail and spend use the
reviewed pair; do not make every rank>=2 spell spend slot 2. Existing one-slot
spell-per-turn and Action Surge no-Magic restriction remain. Subtle still has its
component limitation; no new claim to general hand/component simulation.

BM28-S owns Fireball/tier 3 Font and a dated per-existing-owned-spell upcast audit.
Every newly offered rank 3 cast must reread its exact entry and execute required
numeric/target/duration upgrade; otherwise that paid rank is not offered as live.
Audit hardcoded Cure Wounds, Healing Word, Guiding Bolt, Magic Missile, Spiritual
Weapon, Acid Arrow and all other owned non-status paths; existing correct status
upcast math reused and tested at 3. Preserve lower picks. BM18 rank 1 exploration
defaults remain; any expansion requires explicit reviewed revision. New Mass
Healing Word/Revivify exploration consumers use existing one-round convention.

## Review and implementation gates

Coordinator separately reviewed source and architecture and accepted
G0-FND/F/R/CS/L/D-FEAR/S at `bm25a-g0-v1`. This covers capacities, spending,
personal materials, original-roll/Reaction hooks, exact revival return state,
the existing campaign clock and the closed typed schema-five fields. Release to
implementation follows this branch's exact-commit passed Verify and coordinator
integration/reverification. Fly remains held pending the accepted adaptation;
its structural fields do not release a flight consumer. No documented grant is
shipped gameplay. Owners must
provide real access/resolver/resource/persistence/art/checks before acceptance.
BM25a itself needs doc/link/whitespace checks and exact-commit hosted Verify.
[Verification](BM25A_VERIFICATION.md) records actual results; implementation's
root/browser/visual/earned-player gates remain with the responsible owners.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
