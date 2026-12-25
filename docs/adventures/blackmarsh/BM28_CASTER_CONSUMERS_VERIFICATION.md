# BM27-CS / BM28 — actual caster consumer preparation

Author: BM25q sub-agent, 3 October 2026. Separate source/code reviewer: root;
the final shared effective-copy reviewer is BM25b. This worker owns `game_l2.py`, new
`game_c5_casters.py`, its two unique tests and this unique evidence/prompt. Root
also narrowly assigned regeneration of `CAPABILITIES.md` and
`docs/import-capabilities.json` for this publication; their generators are unchanged.
No shared models/catalog/roll/slots/decisions, UI, assets, oracle or source data
are edited. No gameplay, persistence, visual or earned acceptance follows this
preparation without the real shared hooks.

## Inputs and release before code

Actual primary working tree was copied by 316 raw and LF-normalized checked
tracked backend/text/rules files to ignored
`tmp/bm25q/review-caster-consumer-base-v1`; exact input hashes are retained in
`input-hashes.json`. It comprises committed `712da4b9b721d9180b453c71dea2d1ac43913713`
plus staged independently reviewed, exact-green Fighter consumer
`b545a5e53f92ab148859b32ed38ffd98b3d7656d` and CS helper
`211bb6b72befb7f9b01f93a895417aa3ae4699f8`. This is actual working input,
not a falsely certified combined commit. Root subsequently released actual
Fighter/CS integrated `e58183b0fa701e28fa66e8bc37b6fd964e84dc10`, exact
Verify37110753188 successful, as the accepted shared base; caster-hooks
shared edits remain separate and unpublished. Imported `game_l2.py` raw SHA:
`5e4fa34cd1a39cfc398338a8b4f701e7ef8cabf74585a94dfa4d5034518de0b3`;
LF SHA `378222d298f2409031ea0e45cdd3d3765a9a30a1dd26d2e4d11dafa6a4683047`.
The original imported L2 bytes are preserved separately at
`original-inputs/game_l2.py`; owned overlays in the review tree and the reviewed
selected-spell helper dependency are explicitly additional, not original inputs.

Root concretely released and I read `C5_CASTER_CONSUMER_INTERFACES_V2.md`
in the separate caster-hooks checkout before implementation. Raw contract SHA
`d53af236a2fbf06dd2829f1367454d3c85371e8e3a0bb4febe14ca1f7770a3ec`. The original
named dispatch precedes generic Metamagic begin, `None` means fall through.
Burst hook is exactly
`_c5_burst_damage_faces(caster, ability, *, faces, die, dice, hit) -> list[int]`,
after kept Empowered faces and before sum/Cutting Words/typed harm. Optional
replay keys are `c5_sear`, `c5_burst_type`, `c5_burst_extra`; root enables the
actual replay even without another eligible actor. Sear alone uses additive
`_hurt(..., preserve_turn=True)` for its originally failed targets. No MRO
shadowing assumption or copied generic attack pipeline.

Read [ability creation](../../../.agents/skills/ability-creation/SKILL.md),
[PLAN](../../../PLAN.md), [G0 contracts](C5_L5_CONTRACTS.md),
[interfaces](C5_L5_INTERFACES.md) and accepted source-locked CS/S property
contracts. Read named sections in [the canonical PDF](../../../rules/SRD_CC_v5.2.pdf):
Sear/Turn Undead p37; Font p66; Acid Arrow/Aid/Acid Splash p107;
Flame Blade p133; Scorching Ray/Sacred Flame p159; Spiritual Weapon p164;
Sorcerous Burst/Spare p163; Magic Weapon p145; Metamagic/Empowered/Transmuted
p67; general Damage/critical/modifier order p16–17, Spellcasting p103–106.
PDF SHA `cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.

## Batch and completed property contract

Completed before consumer code. The full accepted CS and selected-spell
property tables are incorporated, including all named range, component,
concentration, targets, saves, defenses and higher-slot facts; this packet
changes only the concrete paths below. `pdf` is pinned SRD5.2, `user` is
reviewed L5 quartet/Fireball selection, `common-sense` is original engine
transport/replay and closed source metadata.

| Slice | Actual behavior / source property | Owner and source |
| --- | --- | --- |
| Sear | Optional on actual Life Cleric5+ Turn; one max(1,WISmod)d8 common Radiant roll; only original WIS failures, no second save; own damage retains own Turn; n/a attack/crit/upcast/heal/projectile/material/extra resource | new mixin plus root preserve-turn/replay; Sear37 `pdf`, bounded subclass `user` |
| Turn admission | Actual chosen qualifying undead, range30ft, existing original DC/saves/independent immunities; both Use/Skip complete exactly one Channel/Action activation and unchanged sourced expiry; mixed recipients resolve, no dead target | new mixin only for actual Sear trigger; existing legacy Turn reused otherwise; Turn37 `pdf` |
| Font | Actual Sorcerer2+; L1/L2/L3 slot conversion yields1/2/3 up to represented max; creation Bonus uses2/3/5 SP and minimum2/3/5; creates excess slots, no invented maximum+1 cap, Long Rest removes excess; n/a targets/range/dice/status/attack/area | L2 mutation plus root catalog/admission/rest; Font66 `pdf` |
| Scorching Ray | At effectiveL3 four original independent 2d6 Fire ranged attacks; Action/paid slot once, no additional cost per ray; retain existing sequential Shield/Seeking continuation and remaining rays | L2; Scorching159 `pdf`; target allocation still shared |
| Acid Arrow | At effectiveL3 initial5d4, later3d4 Acid; original ranged spell attack/crit, miss half initial only; retain actual original source rank/type to target next-turn tick, even after caster other spell | L2 + existing typed/damage/turn hooks; Acid107 `pdf` |
| Flame Blade | EffectiveL3 later4d6 plus real casting mod; initial Bonus/paid slot/concentration source retains effective rank; later Magic Action spell attack uses source rank, not a new slot; no extra crit on modifier | L2; Flame133 `pdf`; actual free hand/light existing limitations remain |
| Spiritual Weapon | EffectiveL3 initial and later2d8 plus casting mod; initial paid slot/Bonus/concentration, later Bonus only; retain source rank; reuse existing typed Force and Shield contexts | L2; Spiritual164 `pdf`; existing force positioning limitations disclosed |
| Aid | EffectiveL3 current/max +10, original8-hour duration up to3 chosen creatures; same spell does not stack, stronger benefit replaces by difference, dead recipient never revived | L2 and shared target admission/expiry; Aid107/CombiningSpells106 `pdf` |
| Eight cantrips | Actual Acid Splash/Chill Touch/Fire Bolt/Poison Spray/Ray of Frost/Sacred Flame/Shocking Grasp/Burst original damage +1die at5; once before crit, all original riders/saves/target paths retained | accepted count helper plus root generic/area/save consumers; each named entry `pdf` |
| Burst | Choose one actual seven printed types before attack/spend; any kept original/extra8 permits optional next d8, total extra cap actual casting modifier; Skip retains rolled harm; no extra critical doubling; unchanged120ft onecreature/object attack | new mixin + actual early dispatch/pre-damage/replay; Burst163 `pdf`, kept-empower ordering reviewed engine `common-sense` |
| Spare | Effective actual15ft doubled to30 at5 for preview and resolution; stabilizes living0HP, never heals/revives; immutable catalog | accepted helper and root definitions; Spare163 `pdf` |
| Magic Weapon | EffectiveL3 actual touched nonmagical weapon +2 attack/damage, one hour, no concentration; cannot repair with self-only old concentrating+1 stand-in | explicitly root inventory/weapon/catalog/combat owner; MagicWeapon145 `pdf` |
| Shared exclusions | No new free actions/slots/ownership/targets/death metadata, no disabled spells enabled, no new adventure rewards or Fly; complete lower-spell39-entry audit still root generic/status owner | original contracts `user`/`common-sense` |

All actual guaranteed no-effect/stale/illegal/cancel refusals occur before spend;
partial valid effects resolve once. Backend owns validated current full footprints,
LOS/conditions, exact paid/effective context, target choices and typed harm; UI
paints it. Original art/poses/icons/aim/target and yaw are unchanged in this packet,
with new Sear/Font3/type/extra ordinary control proof delegated to sole visual worker.
AI keeps existing optional Skip; no new AI cast policy. Ranged melee/cover/critical,
concentration replacement, downed/dead, resist/vulnerable/immunity and source expiry
use actual existing helpers; Sear preserves only its own damage exception. Wrong
cures, materials and new spell grants are n/a to these changed consumers. REST
remains existing cast/decide intents; no new schema keys, demos or source data.

## Concrete shared patch requests

1. Root explicitly installs C5CasterMixin and calls its named early dispatcher;
   no mixin override claim. For ordinary counts patch existing generic original
   attack, Sacred Flame save/Potent and Acid Splash area exactly once before
   critical. Shocking Grasp's missing sourced hit rider must prevent only
   Opportunity Attacks until target's next START, retaining general Reaction;
   existing opportunity helper recognizes `no_opportunity`, generic hit resolver
   currently never applies it. Source is Shocking Grasp162. Ray of Frost's
   existing start-of-source expiry is correct and remains unchanged.
   Burst enters generic attack with unscaled1d8, selected type and new
   pre-damage faces hook, including after Shield/Seeking resumes.
2. Root optional runner forces named Turn/Burst casts even without another
   eligible actor and maps exact three keys; original replay baseline/RNG/answers
   is authoritative. Sear Use/Skip does not cancel Turn; Burst type Skip cancels
   before spend; extra Skip stops additions while retaining original damage.
3. Root implements additive preserve_turn on actual typed harm only for Sear;
   original defense/death/concentration effects still run, all other harm ends Turn.
4. Font3 catalog, selection, enablement, actual Bonus and source SP maximum,
   created-slot Long Rest, HUD and persistence must use strict rank/minlevel/cost.
5. Generic paid rank3 spend/enable/preview retained independently from effective
   rank; no `(1,2)` loop or `>=2 -> slots2` fallback. Metamagic actual Burst type
   must be received before begin; Psychic has no eligible elemental Transmutation.
6. Root actual Shield/Seeking receives retained original count/die/modifier and
   type/critical/source metadata for Acid/Spiritual/Burst; no restored base4/1/1.
7. Actual Magic Weapon target/weapon/current owner/source lifetime/bonuses are
   root-owned; lower generic/status upgrades and full Scorching target allocation
   remain required. Flame/Spiritual/Acid existing metadata retains each source's
   effective rank through later actions, source replacement and persistence.
   Existing-effect Flame/Spiritual activation bypasses fresh Metamagic begin
   and paid slot selection: a later Bonus/action must not overwrite source rank
   or spend readiness as though it were a new cast. Root owns those shared hooks.
8. Real engine integrated action and replay tests, current/precombat/named save,
   true process restart, ordinary visual and earned new-tool acceptance follow
   reviewed shared hook integration. Pure or direct consumer checks cannot close
   those gates. Source data remains verified immutable; oracle unavailable.

## Verification

Implemented only in ignored held packet. New mixin explicitly dispatches Sear
choice into the one existing Turn pipeline with additive `sear=True`; it does
not duplicate saves. One common kept damage roll uses actual Cutting Words
before typed harm to original failures only. Actual shared preserve-turn and
ordinary replay/count hooks are not faked here; their integrated tests await
root's concrete full-source release.

Unique owned consumers: **63 passed**, and the two maintained L2/C1 suites
with them: **94 passed in 4.81 seconds**. Tests cover real GameSession L2
mutation/refusal, actual Font rank/cost/minlevel/excess/Long Rest, four independent
rays, Acid initial5/later3/miss/critical/type after other casting, Flame4/later
critical, Spiritual initial/later2, stronger Aid by difference/dead/nonstack/
expiry and beneficial same-rank timer-only renewal, actual Unit JSON and deep
metadata copies. Real feature_choices/AwaitCheck protocol checks cover all seven
Burst types through existing generic typed harm at L4, nonlast original8,
multiple original8, added8, once-per-cast actual modifier cap/critical original
faces, Skip/stale/no mutation and Sear offer before save/cost plus actual Skip
Turn without extra dice. They explicitly do not certify the missing originalL5
count/admission/replay/Sear own-damage shared hooks.

Aid source limitation: inherited one `aid_bonus` and timer cannot represent
multiple overlapping weaker/stronger different-duration source records or
restore an unexpired weaker effect after stronger expiry. Current strongest
benefit/renewal is tested; root separately reviews this gap before acceptance.
No full inherited overlap claim. Existing force positioning, Flame free-hand/
light and split-ray allocations likewise are not silently certified.

Writer is this sub-agent: concise Python choice/detail/refusal/log text follows
the writing guide; separate continuity/editorial reviewer is root, pending.
There is no model improvisation or prose-created mechanic/reward. No new catalog
text asset, icon or art is created here.

Separate complete source/code review, released exact-green combined dependency,
full root, branch publication and exact hosted Verify remain pending. Actual
runtime, persistence, ordinary visual and earned gates remain pending.

## Independent actual shared-source review

The coordinator released a separate 325-file actual shared-hook source packet
`caster-consumer-hooks-v1`, with input manifest SHA-256
`730aaa210f69e8fdbfc7da4cd9f0dc35b244e7ca2f30e0fc93c2c81f5c63aacd`.
This worker copied and independently checked every raw file hash into a new
`review-caster-shared-v1` scratch and recorded LF hashes too. The original
316-file review scratch and immutable BM23 data remain unchanged. The input
packet is unpublished preparation; its committed/staged green dependencies
do not certify its combined changes. No oracle, fake damage hook or fake MRO
adapter was used.

Actual ordinary Cast/Decide checks now cover Sear Use/Skip, common original
save failures only, Radiant resistance, independent fear immunity, own damage
retaining Turn and later damage ending it, refresh and stale decisions without
extra Channel spend. Burst covers original two dice and four critical dice,
nonlast eight, added eights, the three-extra modifier cap, kept-Empowered faces
both creating and removing permission, type Skip before cost and extra Skip
retaining rolled harm. All eight named damaging cantrips have actual attack,
save or common-area scaling checks; melee/ranged hit riders remain exercised.
Font3 ordinary Cast actions create and convert the exact slot/points once.
Acid Arrow's real Shield continuation retains original rank/count/die/modifier;
Shield then actual Seeking replay uses ten critical d4s at rank3, with the last
paid slot, one Reaction and one Sorcery Point spent exactly once.

Independent review found and reproduced an owned Acid Arrow continuation gap:
the retained context lacked original die/modifier. This packet corrects the
context to d4/modifier0 and accepts those fields on the callback. Coordinator
review accepted that fix. A second owned correction preserves nonplayer Burst
fallthrough before the player-only type chooser; it does not introduce an AI
casting policy. Root explicitly approved preserving the authored Fire route,
scaling once through the generic resolver and AI optional extra-die Skip.

Shared-owner refinements remain required: the legacy AI Fire Burst wrapper
must use that generic path and retain original count/die/modifier for Shield;
Psychic Burst must refuse elemental Transmutation before choice or spending;
source activation enablement must not reapply a newly readied Metamagic option
or require its Sorcery Points. The last diagnostic uses an explicit Sorcerer
Spiritual Weapon grant to exercise the shared source interface; it does not
claim that spell belongs to the earned Sorcerer selection. Its later-turn
context is explicitly synthetic. These findings were sent to the coordinator,
who owns the shared files and will release versioned refinements.

At this checkpoint the actual copied-packet tests report **100 passed,
2 deselected in 3.66 seconds**; the two reproduced shared AI/source-admission
cases are withheld from a pass claim. The Psychic refusal regression is also
prepared for the versioned shared correction. This is not full acceptance.
The original direct-consumer result above remains a narrower historical check.

The coordinator then froze a four-file shared refinement,
`caster-shared-refinement-v2`, manifest SHA-256
`f57e30c987e973615c3eecade877ab6121c2da7f174ff2cd81ade86a4ecd795f`.
This worker independently copied the original325, refined4 and hash-pinned
owned4 files into a fresh `review-caster-shared-v2` scratch, checked every raw
copy twice and recorded LF hashes. All four refinement diffs were separately
reviewed. The AI Fire wrapper now uses the generic original-count path,
Transmuted refuses the actual Psychic type before cost/choice, and source
Spiritual enablement preserves readied Metamagic without requiring points.
The multiple-target Blind/Deaf condition selection retains both actual targets.
There is no remaining blocker in these reviewed refinements.

All **117 actual checks passed in 9.52 seconds**, with none deselected: this
worker's90 owned checks, root's14 actual shared actions and13 maintained Shield
tests. Root independently ran the same revised packet: **117 passed in
8.04 seconds**. Code/test pins below are unchanged by the shared refinements.
Root instructed that multi-source Aid remains explicitly incomplete for this
bounded step and requires a separate typed source/expiry packet. Server-produced
effective descriptions and actual HUD visual review remain root-owned follow-up
refinements; this worker has not performed browser or visual checks.

On the same unchanged actual v2 source, additional maintained spell/feature
regressions report **149 passed in 27.36 seconds** across L1 kits, C1
Sorcerer/Paladin/Ranger, subclass passives, Rogue/Bard/Cleric, C2 and status
spells. The F3 suite could not collect from this backend/rules/text freeze
because `scripts/qa_f3_fixtures.py` is not included. This worker neither
fabricated that helper nor cross-imported another tree. Final full branch
verification contains the real helper and must cover that maintained journey.

An additional actual Initiative boundary regression confirms inherited correct
Acid Arrow timing: individual turn start keeps the effect and consumes no later
dice; the target's turn end deals the retained rank3 three d4s and clears that
source. All **41 affected L2 checks passed in 1.62 seconds**. The initial
partial caller-only timing concern was retracted after reading the complete
skip/end-turn consumers; legacy side-turn diagnostics are distinct. This adds
one test to the prior90 owned checks without changing either consumer module.

The publication plan is one self-contained shared-hook/owned-consumer step:
apply the separately authored, reviewed root shared patch commit exactly, then
commit only this worker's owned files on top. Verify the final combined branch,
push and wait for hosted Verify at that exact final SHA. The coordinator then
reviews and integrates the green pair and repeats full verification/CI. The
unpublished root preparation commit is not itself a completed or green step.
Actual saved-process, visual and earned gates remain separately pending.

Exact held code/test pins, unchanged in the publication tree:

| File | SHA-256 |
| --- | --- |
| `engine-backend/game_l2.py` | `a1cc22c58ceb343cd4dd9816cb2b48fd357cd8c3e519064c6e456726fed84bb7` |
| `engine-backend/game_c5_casters.py` | `68fded05befae90494b218f4b9544b75c7870dda0f367ddc8342caee1f892857` |
| `engine-backend/tests/test_bm28_l2_consumers.py` | `01f23b4e770f4840f6f3dd7fba8fb4fc37204199d810de0cfe80f2003651560c` |
| `engine-backend/tests/test_bm27_caster_consumers.py` | `409cea80b529001412b9c9d726fd6fa3af95fb0edd6703110e979820247145a3` |

## Self-contained joint publication

Coordinator released exact unpublished shared preparation
`16a870b09b6dae4029d49ef8e777a7db9fe7523a`, whose parent is accepted
`712da4b9b721d9180b453c71dea2d1ac43913713`. Its 71 files carry the reviewed,
exact-green Fighter, CS, Life, selected-spell and six-icon dependencies plus
actual shared hooks/HUD. This worker created
`codex/blackmarsh-bm28-caster-consumers` directly on that commit and overlaid
only the six owned files. The ignored held packet remains unchanged. This
publication copy updates only the owned evidence/prompt; all four code/test
pins above remain identical. No Aid, Rogue or other held draft is included.

The worker checked all 49 declared actual shared source LF hashes independently.
The coordinator's committed [preparation evidence](evidence/caster-shared-preparation-v3.json)
has LF SHA-256 `12327198fa64a2475b62c697079c7c6d216f5444de689e14cdae12f61a7feffe`.
Git checkout CRLF normalization gives raw SHA
`45b403ec518e3d946b8e3ac46b872cc34f39f733f0de2353a3e43aea59e805fc`;
this is recorded explicitly, not treated as changed source. Parent/owned pins
and every source row passed. All 49 declared source files remain unchanged from
the exact prep. The two generated inventories have the separately reviewed
updates described below.

Actual final combined focused tests passed **134 in 10.07 seconds**, with no
omissions: 41 L2 consumers, 50 caster consumers, 30 shared casting and 13 maintained
Shield cases. Coordinator independently recorded **134 in 8.56 seconds**; BM25b
reviewed the five final shared code pins and ran 54 rendered-copy cases plus 11
focused in-memory cases. These are actual reviewer identities. The previous
v1/v2 freezes/results remain separate historical evidence, not refreshed pins.

The coordinator alone operated and personally inspected the latest diagnostic
ordinary UI for Burst type/extra Skip, Sear Use/Skip, paid-level-three Life
Healing Word and Font3 create/convert at 1280/1920/3440 widths, with zero console
JavaScript errors. [Shared preparation](BM28_CASTER_SHARED_PREPARATION.md)
records the exact source/screenshot hashes and what each observed control did.
This worker did not start UI services or inspect map screenshots. Diagnostic
control evidence does not certify an earned-player journey.

The first locked full root verifier, without `--browser`, finished with
**2,365 backend tests passed, 3 skipped in 754.91 seconds**, and successful
frontend/static checks except the two stale generated inventories. Its final
status was failure: Importer rules inventory and Capability inventory. The
original failed log remains at `tmp/bm25q/bm28-caster-root-verify.log`.

Root explicitly enlarged this step's allowlist from six to eight files for
the actual `scripts/import_capabilities.py --write` and
`scripts/capabilities.py --write` outputs. Both add precisely the
`font_create_slot_3` and `font_convert_slot_3` rows, preserving existing bounded
resolver and class-resource caveats. Their own checks pass with 174 catalog
abilities. Root separately reviewed the exact two diffs and accepted these LF
SHA-256 pins before the final full rerun:

| Generated output | LF SHA-256 | Raw checkout SHA-256 |
| --- | --- | --- |
| `CAPABILITIES.md` | `a4ebd768d0f8316a130836922ca1c91ce6b8c9ef8f7ca3e53418d19ce6a3be22` | `ffd4661836c213860fddc21849b3d93bded1bdb1536265817b443bd2ab838058` |
| `docs/import-capabilities.json` | `a24311cab400be16e6b60038940e453bea8bec078aea395fcc915f0e2a26182b` | `7839126124aac7cc2ccce6064a62cfb32848f1e2bfa2abaa6418f9aa0314a17f` |

The final locked full root verifier **passed**, exit 0, on the corrected actual
tree without `--browser`: **2,365 backend tests passed, 3 skipped in 806.59
seconds**, with all required static/frontend steps passed, including both
generated inventories and strict TypeScript. The final log is retained at
`tmp/bm25q/bm28-caster-root-verify-final.log`. Post-run checks passed for the four
owned code/test pins, all 49 shared source LF pins, both generated LF pins,
seven local documentation links and whitespace. All 16 original and preserved
BM23 files still match their recorded byte hashes; no SQLite connection was
made to either retained dataset. The eight allowed files alone enter this
worker's commit. Push and hosted Verify for that exact self-contained revision
remain pending at authoring; the handoff records their actual result.
The coordinator must review/integrate the green pair and repeat full checks/CI.
Actual process-restart persistence, multisource Aid application/expiry, Magic
Weapon3, remaining selected spell/feature consumers, botanical runtime and earned
acceptance remain pending. The newly user-approved measured Fly scope is outside
this packet; no Fly consumer is claimed here.


This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
