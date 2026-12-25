# BM28-S — prepared Fireball and Font helpers

Author: BM25q/BM28-S sub-agent, 3 October 2026. Isolated ignored draft, then
separately published on `codex/blackmarsh-bm28-s` from exact-green foundation
`9fec2417a29a27d7e6198f67af802362ebceb655`;
root is the actual separate reviewer and accepted both complete modules/tests/
evidence against freshly read Fireball131/Font66. Root independently copied
the exact declared pins into the actual integrated tree: **32 passed in
0.56 seconds**. Publication local checks passed; exact pushed commit hosted
Verify must still pass before completed handoff. No actual cast, Font control or lower-spell upcast is shipped by
these pure count/cost helpers. Life, CS, Fighter, Rogue and Fear stay separate.

## Source and scope

Read [the pinned PDF](../../../rules/SRD_CC_v5.2.pdf): Fireball p131,
Font of Magic/Creating Spell Slots p66, Sorcerer Features p65, Damage and
modifier order p16–17/Round Down p5. Actual enabled lower spell entries were
freshly read individually; the dated complete ledger below records each page.
Pin SHA-256:
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Read [G0-S](C5_L5_CONTRACTS.md#cleric-and-sorcerer-feature-contracts),
[spell/upcast contract](C5_L5_CONTRACTS.md#effective-rank-and-existing-lower-selections),
[interfaces](C5_L5_INTERFACES.md#slot-material-time-and-spell-hooks),
[ownership](PARALLEL_PLAN.md#file-ownership-and-integration),
[PLAN](../../../PLAN.md) and the complete
[ability-creation workflow](../../../.agents/skills/ability-creation/SKILL.md).

The user selected ordinary Sorcerer Fireball while retaining lower selections.
It is an eligible ordinary choice, never a free universal grant or silent
replacement. Four accepted BM24 decisions remain fixed. Fly remains held;
no flight helper is in this packet. Botanical oracle is unavailable.

Concrete G0-S pure signatures are `font_cost(rank: int) -> int` and
`fireball_dice(effective_rank: int) -> int`. Font cost admits only represented
ranks1/2/3 and returns2/3/5 respectively, requiring strict integer rank. Minimum
creation class levels2/3/5 remain shared actual admission, not inferred by this
rank-only helper. Fireball returns8+(effective rank-3) for strict integer>=3.
Caller supplies real effective rank from the paid/effective slot context before
rolling one common casting damage result; no attack critical doubling. Printed
higher arithmetic does not unlock higher progression or ordinary choices.

## Batch and completed property checklist

| Slice | Prepared pure rule | Actual consumer / art / acceptance |
| --- | --- | --- |
| Fireball | G0-S fireball_dice exact count/source | Ordinary ownership/catalog/point sphere/save/typed harm/object ignition, dedicated travel/burst/icon and earned use pending |
| Font L3 conversion/creation | G0-S font_cost source table, no grant/spend | Actual minimumclass5/cappedSP/paid3/Bonus/createexcess/LongRest controls and durable runtime pending |
| Existing lower spell rank3 audit | Every actual eligible enabled source entry read; disabled entries retained | Correct arithmetic reused; each missing numeric/target/duration consumer must be patched before offering3 |

Every row is filled before implementation. `n/a` identifies an inapplicable
source effect. Mechanical entries are `pdf`; accepted choice/retention is
`user`; transport/refusal/original presentation is `common-sense`.

| Property | Fireball | Tier3 Font | Source |
| --- | --- | --- | --- |
| Name / section / kind / rank | Fireball; Spell Descriptions131; level3 Evocation spell | Font of Magic/Creating Spell Slots66; Sorcerer class feature2, tier3 creation minimum5 | `pdf` |
| Id / label / class list / access | fireball/Fireball; Sorcerer/Wizard source list; selected Sorcerer5 ordinary pick, counts within9 | font_convert_slot_3/Convert L3 slot; font_create_slot_3/Create L3 slot; actual Sorcerer5 grant | names/list `pdf`; ids `common-sense`; bounded selection `user` |
| Reuse / icon / travel / impact / persist / pose | Dedicated icon; traveling fireball then real point-sphere burst; no persistent VFX unless actual burning; existing cast pose | Existing Font convert/create icon reuse with L3 detail; n/a projectile/impact/persist/pose because resource control | `common-sense` |
| Cost / slot / consume / uses / rest | Magic Action, actual paid3 once after legal confirmation; slots limited, no rest use | Convert consumes one actual L3 slot, no action; create consumes5SP and Bonus once, no slot spell spend; excess vanishes LongRest only | `pdf`; atomic no-cancel spend `common-sense` |
| Concentration / duration / ritual / components | Nonconcentration/instant/nonritual; V/S/M guano+sulfur, accepted unpriced-component limitation | No concentration/instant/nonritual/components n/a feature; created slot survives arena/ShortRest/named load, LongRest removes excess | `pdf`; represented continuity `common-sense` |
| Shape / origin / range / radius / max | Point within150ft/30squares, 20ft/4square-radius Sphere; every actual creature once, no target cap | Self/caster resource, n/a radius/length/target geometry, one slot | `pdf`; grid/full-footprint lists `common-sense` |
| LOS / path / sides / own | Clear-path point sphere, includes caster/allies/enemies; source requires no seen-target creature condition | Actual caster resources only, no other hero slot/SP use; sight/path n/a | `pdf`; backend projection `common-sense` |
| Preview / cancel / partial | Backend legal aim/area/affected lists, mixed targets once; Cancel/invalid/whole guaranteed no-op before spend | Backend enabled/detail from actual ownedslot/SP/Bonus/class; cappedSP whole-no-opconvert/insufficientSP/slot refuses no spend | `common-sense` G0 |
| Resolve / save / DC / success / crit | One common8d6 Fire, DEX vs real spell DC, success floorhalf; n/a attack/critical | Auto exact resource conversion; n/a save/DC/critical | `pdf` |
| Dice / type / upcast / healing / tempHP | +1d6 per effective rank above3, actual typed Fire; no healing/tempHP/cure | Convert gainedSP=min(missingSP,3), maximum5 atL5; create cost5 grantsone L3 even over natural2; no dice/damage/heal/tempHP | `pdf` |
| Conditions / movement / terrain / objects | No direct condition/forcedmove; flammable uncarried/unworn objects actually burn, never worngear or fake sceneryflag | No condition/forcedmove/terrain/object effect; no new slot maximum increase | `pdf`; actual burning consumer `common-sense` |
| Defense / cover / immune / full / wrong cure | Save half before typed resistance/vulnerability, defenses once; actual DEX cover/clearpath rules; fullHP irrelevant/no cure; allimmune/noworthwhileobjects no-op refuses | FullSP refuses conversion; deficientSP or slot refuses; creation not capped at naturalmax, source minimum5; defenses/fullHP/cures n/a | `pdf`; hybrid refusal `common-sense` |
| Downed / dead / ally / enemy / scenery / empty | Living downed normal damage/death rules; dead not creature-damage target; objects separate ignition; empty/noobject no-op refuses | Acting living Sorcerer only, no downed/dead action; conversion does not spend Action/Bonus, creation Bonusrequired | `pdf`; shared admission `common-sense` |
| Footprint / overlap / concentration | One damage/save per creature footprint per cast; repeat separate casts normal; preserves existing concentration except actual harm to its owner | No area/overlap/newconcentration; slot excess persists and spending remains actual personal resource | `pdf`; identity/idempotence `common-sense` |
| Ranged-in-melee / Metamagic | Save spell no ranged attack disadvantage; actual Careful saves+nohalfdamage/Heightened target/Empowered selectedcommondice/Transmuted type/Quickened action adapt; Twinned no addedtarget upcast | No spell Metamagic; Font actioncost unaffected, never leveled_spell_this_turn stamp | `pdf`; actual shared consumers `common-sense` |
| Adventure tags / AI / REST / durable | Tags not ignition/defense; no new automatic AI casting; no new protocol/model/state from helper | Tags no resources; no AI policy, newdurableSPkeys or resourcecopies; actual current slots/uses/LongRest used | `common-sense` |

## Dated complete lower spell audit

3 October 2026 against exact-green BM26a foundation9fec. Audit covers the
actual Cleric/Sorcerer level5 eligible pools and separate always-prepared
Command, plus Acid Arrow required by G0. It is the union of possible actual
owned lower spells; each character still uses only its own retained selection.
No pool entry is an automatic grant. All39 enabled entries below were read
from the pinned named entry. No rank3 is certified merely by arithmetic: the
shared paid3/projection/admission/resolve context must also be correct.

| Id / pinned page | Exact rank3 source outcome | Current consumer audit | Required treatment |
| --- | --- | --- | --- |
| `acid_arrow` / p107 | 5d4 initial and 3d4 at next target end-turn; miss half initial only | game_l2:227/250/939 hardcodes4/4/2; retain exact effective rank for deferred tick | Required G0 audit; not a quartet grant |
| `aid` / p107 | +10 current/max HP for up to3 for8hours | game_l2:382 hardcodes+5 and aid_bonus5; expiry must remove actual earned bonus once | Patch before offering3 |
| `alter_self` / p107 | No higher-slot numeric/target/duration benefit | game_focused_spells:17 preserves source options | Reuse base effect; no new benefit claim |
| `bless` / p113 | Up to5 targets, one shared1d4 rider | game.py:2875 confirmation uses frozen max_targets3; effective limit3+rank-1 required | Patch before offering3 |
| `blindness_deafness` / p113 | Up to2 seen creatures, one chosen condition/save each | game_status:458/469 one target and condition-choice retention; effective multi-target projection required | Patch before offering3 |
| `blur` / p114 | No higher-slot benefit | game_l2 self buff existing | Reuse base effect |
| `burning_hands` / p114 | 5d6 Fire, DEX half; actual uncarried/unworn objects ignite | game_status:97 count=rank+2 already5 | Reuse count; paid3/target/object hooks required |
| `charm_person` / p115 | Up to3 Humanoids | game_status:508/520 cap uses effective rank; game.py:717 UI cap only handlesrank2 | Reuse admission count; patch ordinary3 projection |
| `chromatic_orb` / p115 | 5d8 chosen type, up to3 leaps, once per creature | game_chromatic:49/60 count=rank+2/leapbudget=rank already correct | Reuse counts/visited rules; paid3 source context required |
| `color_spray` / p116 | No higher-slot benefit | game_status area/base expiry existing | Reuse base effect |
| `command` / p116 | Up to3 seen creatures, same chosen command | game.py:667/2780 max_targets=effective rank; focused source stores one command | Reuse count; paid3/control cap parity required |
| `cure_wounds` / p121 | 6d8+real casting modifier; qualifying Life adds5, current max cap | game.py:3338 hardcodes2d8; shared effective rank needed | Patch before offering3 |
| `dragons_breath` / p126 | 4d6 of chosen type for every later breath | game_status:495 stores slot; exhale:103 count=source slot+1 already4 | Reuse source count; paid3/retention required |
| `false_life` / p129 | 2d4+14 temporaryHP, does not stack | game_status:45 +4+5*(rank-1) already14 | Reuse math/no-effect guard; paid3 required |
| `flame_blade` / p132 | 4d6+casting modifier on every later source attack | game_l2:93 hardcodes3d6; source effective-rank retention required | Patch before offering3 |
| `fog_cloud` / p133 | 60ft/12-square radius; source duration unchanged | game_status:344 radius=4*effective rank already12 | Reuse area math; paid3/preview/resolve parity required |
| `guiding_bolt` / p138 | 6d6 Radiant, retained next attack advantage boundary | game.py:3313 hardcodes4d6 | Patch before offering3 |
| `healing_word` / p139 | 6d4+real casting modifier; qualifying Life adds5/current max cap | game.py:3342 hardcodes2d4 | Patch before offering3 |
| `hold_person` / p141 | Up to2 seen Humanoids, distinct saves/end-turn source | game_l2:hold_people list resolves but ordinary frozen target limit1 lacks rank3 expansion | Patch projection/admission before offering3 |
| `inflict_wounds` / p143 | 4d10 Necrotic, CON half | game_status:47 count=effective rank+1 already4 | Reuse count; paid3 required |
| `invisibility` / p143 | Up to2 touched creatures, independent per-target source end | game_status:458 generic targets list but ordinary max_targets1/one target admission | Patch target projection/admission before offering3 |
| `lesser_restoration` / p144 | No higher-slot benefit | game_l2 existing exact cure; source Bonus/Touch | Reuse base effect |
| `mage_armor` / p145 | No higher-slot benefit | game.py existing armor refusal/base AC | Reuse base effect |
| `magic_missile` / p146 | 5 darts, each1d4+1 Force, actual split allocation/Shield per target | game.py:4116 ordinary dart_count=constant3; wand charges separate | Patch before offering3 |
| `magic_weapon` / p146 | +2 attack/damage on actual nonmagical weapon, source1hour/nonconcentration | combat.py:228/294 hardcodes+1/concentrating_ability; old base discrepancy disclosed | Patch actual source before offering3 |
| `mirror_image` / p150 | No higher-slot benefit | game_status existing duplicates3/specific attacks | Reuse base effect |
| `misty_step` / p150 | No higher-slot benefit | game_l2:176 actual visible teleport | Reuse base effect |
| `protection_from_evil_and_good` / p157 | No higher-slot benefit | game_status existing protected-type source; current component limitation remains disclosed | Reuse base effect within accepted material limits |
| `protection_from_poison` / p157 | No higher-slot benefit | game_status actual Poisoned cleanup and sourced resistance/saveadv | Reuse base effect |
| `ray_of_sickness` / p158 | 4d8 Poison, hit-specific Poisoned rider | game_status:30 base2+(rank-1) already4 | Reuse count; paid3 required |
| `scorching_ray` / p159 | 4 actual separate spell-attack rays; same or several legal targets | game_l2:211 remaining=3; actual bounded target allocation must be explicit | Patch before offering3 |
| `see_invisibility` / p160 | No higher-slot benefit | game_status sourced seeing1hour existing | Reuse base effect |
| `shatter` / p161 | 4d8 Thunder, CON half, Construct disadvantage; actual eligible objects | game_status:97 count=rank+1 already4 | Reuse math; paid3/actual object hooks required |
| `shield` / p161 | No higher-slot benefit, Reaction only exact trigger | game_reactions retained attack context/slot branch currently1or2 | Shared paid3 Reaction selector required if offered |
| `shield_of_faith` / p162 | No higher-slot benefit | game.py sourced+2AC/concentration base consumer | Reuse base effect |
| `sleep` / p163 | No higher-slot benefit; no legacy5d8 HP pool | game_status two-stage WIS/source wake boundaries existing | Reuse base effect |
| `spiritual_weapon` / p165 | 2d8+casting modifier, both initial and later Bonus attacks | game_l2:612 hardcodes1d8; actual original effective rank must survive later turns | Patch before offering3 |
| `thunderwave` / p169 | 4d8 Thunder, CON half/no push on success | game_status:97 count=rank+1 already4 | Reuse math/push policy; paid3 required |
| `web` / p174 | No higher-slot benefit | game_web existing source-owned cube/one-per-turn trigger | Reuse base effect |

The22 currently disabled eligible entries retain their actual refusal and must
not become live because a third-level slot exists:

`augury`, `calm_emotions`, `continual_flame`, `darkness`, `darkvision`, `detect_magic`, `detect_thoughts`, `enhance_ability`, `enlarge_reduce`, `find_traps`, `flaming_sphere`, `gentle_repose`, `gust_of_wind`, `knock`, `levitate`, `locate_object`, `prayer_of_healing`, `silence`, `spider_climb`, `suggestion`, `warding_bond`, `zone_of_truth`.

No-upgrade source entries may retain their base effect with an explicitly
chosen higher paid slot only after shared consumer review; the audit promises
no new benefit. If required numeric/target/duration work is absent, rank3 is
not offered. Current BM18 exploration Cure Wounds/Healing Word remain rank1
by the accepted clock/default contract; this audit changes no exploration rule.
Old Magic Weapon's concentration/self-only/+1 representation is a disclosed
pre-existing incomplete slice; exposing rank3 needs an actual source-correct
consumer, not a renamed +1 effect. Acid Arrow is not taught to the quartet.

## Shared integration requests

1. Register actual Fireball and tier3 Font definitions/access deliberately;
   `spell_access.eligible` already admits only selected Sorcerer Fireball among
   ordinary tier3 metadata, but filters through executable ABILITIES. Preserve
   lower selections/nine ordinary choices/separate Life and Draconic grants.
2. Shared SlotContext preserves paid3 separately from effective rank for every
   preview/admission/roll/Disciple/duration/sourced later effect. Existing
   `game.py:713` slot choices(1,2), `abilities.slot_detail:1226`, enablement1593
   and `_spend_cast:2983` treat every>=2 as L2. They cannot charge/show L2 for3.
   Preserve existing slot-spell-per-turn, Action Surge no-Magic and reaction
   rules; Font conversion/creation are class resources, not slot spells.
3. Actual Font path is `_cast:2783 -> game_l2._c1_feature:963`, not the older
   `_resolve_font_convert/create` stand-ins. Current `rank=2 if suffix_2 else1`
   at975 and creationcost3else2 would silently spend L1/2SP for a new `_3` id.
   Use validated exactrank1/2/3, creation minimum2/3/5, font_cost and real slots.
   Convert decrements onlypaidrank and caps SP at reallevel; whole-full refuses
   before pay. Create spendsBonus+cost once and can exceed naturalmax, without
   raising storedmax. LongRest restores naturalmax and clears excess; ShortRest/
   arenas/advancement/named save/true restart preserve actual excess/spending.
4. Fireball legal aim uses current range, clear path and full-footprint Sphere.
   Affect own/allied/enemy creatures once. One common rolled face list and
   effective-count context survives Metamagic/optional reactions/playback.
   Actual DEX save result/cover, success half first, then typed defenses, tempHP,
   death/provenance, damage concentration once. No critical dice or AC attack.
5. Apply Careful/Heightened/Empowered/Transmuted/Quickened at actual consumers.
   Careful chosen saved targets take no half-on-save damage; Heightened one
   actual target, Empowered chooses original common rolled dice once, Transmuted
   carries actual chosen type. Existing `srd.metamagic.reason:72` rejects
   Fireball from the elemental allowlist; `begin:103` omits its original Fire
   type. Update both actual consumers rather than only the UI/control. Twinned
   cannot add Fireball targets. Invalid/
   Cancel/whole guaranteed no-op uses no action/slot/SP; mixed effect spends once.
6. Actual flammable uncarried/unworn objects ignite through authored object
   rules, not every sprite/tree or arbitrary scenery. Burning continuation and
   extinguishing must consume authoritative object/state/clock rules once;
   no false persistent presentation substitutes for missing burning mechanics.
7. Complete every numeric/target/duration patch in the dated ledger before
   offering ordinary paid3 for that owned spell. Reuse already-correct math
   and test at3 with actual paid3/effective context and later-source boundaries.
   Existing `game_reactions._decide_shield:84` Seeking defaults hardcode Acid
   Arrow4d4/Spiritual Weapon1d8 (and Sorcerous Burst1d8); an attack changed to a
   miss by Shield must retain the exact original effective/critical/rider
   context before a Seeking reroll, not restore base counts after the upcast.
   Preserve old lower behavior and explicit disabled reasons. Do not overclaim
   pure helper tests as actual upcast, split-ray or retained-slot acceptance.
8. Sole visual owner supplies actual selected Fireball/L3Font controls, dedicated
   icon/travel/point burst, own/ally/partial/immune/object and Metamagic views.
   Runtime/persistence/currentprecombat/named load/true restart and earned casts
   remain mandatory separately from helper CI. No Fly or oracle dependency.

## Verification

Actual publication branch focused suite: **32 passed in 0.49 seconds**. Full
root `uv run --project engine-backend --locked python scripts/verify.py` passed:
**1,952 passed, 3 skipped in 696.62 seconds**, with all reviewed-text/schema,
asset/fixture/import freeze, capability/adapter and frontend static/assertion
checks. This pure packet has no local browser scope. Publication log
`tmp/bm25q/bm28-s-publication-verify.log` SHA-256:
`f98275530c8f7389c73f08398174861f3de6599ff11b8f72bc06f75b9f1f4b71`.
Document links/anchors, exact tested source pins, whitespace and all 16 retained
source and immutable-copy sizes/hashes are checked before commit. Hosted Verify
is required for the exact publication revision; no consumer or acceptance claim.


Copied the independently reviewed corrected foundation by all 1,022 checked
file hashes into separate ignored S scratch. Focused suite: **32 passed in
0.51 seconds**. It verifies strict rank refusal before actual dice, exact Font
costs, one common original eight-die roll, odd save half then real typed
defenses, unchanged represented spending/excess and no spell/progression grant.
Actual separate root source/code review is accepted at the two exact pins below.
| File | SHA-256 |
| --- | --- |
| `srd/c5_selected_spells.py` | `c3c431836e8e13f3710b5d1ac4312872ced704181f4b897abcfffea3d07fda73` |
| `tests/test_bm28_selected_spells.py` | `d8a4e55c350b3fd89a7c75e8875de7878d311d14a54a9da5fa43b7073050f986` |

No actual cast/resource/UI/persistence or earned acceptance claim follows pure
helper preparation. Helper ValueError strings are bounded programmer-facing
validation; actual player controls/reasons need the shared writing/render pass.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
