# BM29 native Monster Web preparation

Owner: `/root/g2_v3_contract_review`; author/reviewer are the same Codex worker
in distinct passes, with separate coordinator review before publication.
Base `abb1467914396028aea99a39d6bc6c5f0794e591`, exact
[Verify37149152216 SUCCESS](https://github.com/s-lund/tactical-engine/actions/runs/37149152216).
Branch `codex/blackmarsh-web-runtime-preparation`, isolated worktree
`tmp/blackmarsh-parallel/web-runtime-preparation`.

This is independent runtime preparation under the [parallel plan](PARALLEL_PLAN.md),
not generation, frozen-import or player/visual acceptance. BM24's four decisions
and all historical sources/contracts/catalogs/freezes/trials remain unchanged.
No withheld oracle is read. Root owns shared installation, model/storage and
measured geometry; this worker has no frontend/browser/service ownership.

## Contract before implementation

Source: Giant Spider, printed p351 of `rules/SRD_CC_v5.2.pdf`, as named by
`rules/README.md`; [G1](BOTANICAL_CONTRACTS.md) native Web, State6, registered contact,
joint Attack round and aftermath sections. Root corrected its initial dispatch's
"ranged attack" phrase: native Web is a Dexterity saving throw, not an attack roll.

| Checklist family | Reviewed values and authority |
| --- | --- |
| Identity | Web; machine `monster_web`; native monster action (the skill's class/spell/item categories do not describe monster actions); Giant Spider p351, `pdf`. Level/preparation/known: n/a, printed monster action. No borrowed spell access or grant. |
| Economy | Action; Recharge5–6; no slot, ritual, components, Concentration or rest-based hero use. Restrained until actual object destruction, no generic expiry. `pdf`; ordinary round and existing recharge seam reused. |
| Targeting | One visible creature within60ft; bounded botanical AI selects actual party heroes. Full-footprint equal-cost5ft grid metric, actual sight/clear path/cover; source range `pdf`, grid/G1 policy `user`. No area/radius/friendly-fire sweep/self/caster-area. Ordinary adapter refuses heights/flight; Root owns measured sight/volume hooks. Cancellation and stale queued target spend nothing, existing engine `common-sense`. |
| Resolution | DC13 DEX save through actual resolver, no crit/damage/heal/temp HP/forced movement on Web application. Failure creates AC10/HP5 native object and its own Restrained source; Fire vulnerability, Poison/Psychic immunity. `pdf`. No new terrain, concentration, escape check, source-death cancellation or whole-party release. |
| Interactions | Real saves preserve Dodge/Restrained/automatic-failure/cover/Bless/optional Inspiration rules. This bounded AI excludes downed and Restrained-immune heroes before spend; those are target-policy choices, not printed target prohibitions or future general Web admission. Each live native object remains independent of concurrent native objects and spell restraints; destroyed objects remain tombstones. Large footprints use every cell. Sight remains required even with same-web awareness. Existing spell Concentration/areas/fire/timers remain separately owned. G1 `user`, printed conditions/defenses `pdf`. |
| AI | Reviewed deterministic policy: ready Web on nearest visible unrestrained legal hero, otherwise actual native Bite; planning does not roll/spend, activation revalidates. G1 `user`. |
| Art/presentation | Root owns dedicated object kind/binding, effect rendering, Web travel/impact/persist and visual inspection. Prepared transport reports source save fields; exact label Web is `pdf`. No asset, demo flag, active player cast button or visual completion is supplied. |

Every property is sourced above; overheal/wrong-cure/partial-area/upcast are n/a
because this native action applies one source restraint and no healing/area/spell.
Measured gallery, Spell Web registry/walker integration and common object Attack
round remain separately reviewed shared seams; no flat substitute is promised.

## Capability audit and owned step

The base already supplies exact `monsters_v6.WebAction`, real start-turn recharge,
native Giant Spider arenas, actual saves/optional transaction replay, typed
MonsterWebState/WebContactCell and complete schema6 snapshots. It lacks an installed
native Web action/object kind, source-safe status ticking, native effect projection,
object weapon targets and actual retained-aftermath validation/controls.

[game_monster_web.py](../../../engine-backend/game_monster_web.py) owns save/use/queue
execution, typed object/contact projections, authoritative HP/defenses and
destroy-only-own-source lifecycle, native contact descriptors/awareness, forced
contact refresh and exact pre-normalization aftermath origins. Bind its actual
transaction State again for every copied Work; never retain a second copied HP bag.
The first step does not complete the shared weapon/object action round. Cabinet
preparation will supply that common consumer for native Web break attacks too.

Shared proposals/tests belong only in ignored `tmp/monster-web-v1/`; Root reviews
and reproduces the precise patch before production integration. No historical
validator, projection or schema is changed to admit this preparation.

The exact proposal changes only `models.py`, `srd/status.py`, `game_status.py`,
`srd/effects.py`, `srd/abilities.py`, `game.py`, `adventure/district.py` and
`adventure/district_combat.py`. These are review proposals, not this branch's
tracked writes. The public GameSession wrapper puts native apply/HP consumers
ahead of class-owned methods. Actual Work binding survives optional replay;
speculative native tables roll back with the game, and replay's RNG state returns
to the same Work.rng object before outgoing validation/CAS. A scoped reference
points at that actual State; it creates no independent authority.
Aftermath refresh updates attached contacts, disposable object position and all
retained party origins together, including bodies; source death changes none of
the object's ownership or lifetime.

The proposed effects row uses the source label `Restrained` and original interface
detail `Held by Web until that object is destroyed.` It has no escape hint, timer,
invented attack or reward. Writing and continuity review were separate passes by
this same worker; Root's independent mechanical/editorial integration review is
still required. This is proposed legacy-interface copy, not a text catalog edit.

## Evidence and remaining gates

Local focused evidence: **77 passed**, covering24 owned native cases plus the
unchanged arena/schema6/Spell Web tests. The ignored exact shared snapshot has
**11 passed**: both fresh import orders/method precedence; real API Inspiration
Use/Skip/request replay/stale revision with owner/RNG identity; independent
source aggregation, ticking and effects; a valid selected Sorcerer Fire Bolt
object cast; failed native-creation API CAS and failed damage Work CAS; real
forced-walk contact refresh and separate Spell Web fire; actual terminal
settlement, exact living/body aftermath origins, stored schema6 resume and
corrupt source-pair refusal. Existing pinned opening@1, undercastle@3 and
lowerworks@1 definitions remain unchanged in those synthetic diagnostics.

Root separately authored/reviewed two verification budget edits after concurrent
whole-suite runs exceeded the local cap. This branch carries that identical
timeout-only diff: backend pytest may take1,800 seconds; every other verifier
step retains1,200 seconds; hosted Verify may take45 minutes. Every command,
test, assertion and skip remains unchanged. Root explicitly released only
`scripts/verify.py` and `.github/workflows/verify.yml` for this policy change.

Full local root `scripts/verify.py` passed on the frozen native code and exact
shared review packet: **3,286 passed,3 existing skips in1,047.63 seconds**; every
remaining schema/text/source/freeze/asset/image/TypeScript/lint/frontend assertion
gate passed. The whole log is ignored `tmp/monster-web-v1/fullverify-policy-frozen.log`.
Earlier interrupted/mixed-source runs remain explicitly unsuccessful evidence
in that packet. Hosted exact-head Verify is required after this step's push;
the publication handoff will report its SHA and result.
Production shared dispatch/kind/effects/replay hooks, measured sight/support,
central Spell Web/Walker registry, common weapon/object Attack rounds and
retained-aftermath player controls remain integration gates. No G3, earned journey,
five fresh imports, cabinet strike, art or frontend acceptance is claimed.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
