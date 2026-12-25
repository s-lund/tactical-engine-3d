# BM28 Aid actual consumer preparation

Worker: fear_consumer_preparation, 4 October 2026. Separate runtime/source and
editorial reviewer: Root (approved owned module, filled contract and ten-file
shared packet on 4 October 2026). Assigned exact base
`abb1467914396028aea99a39d6bc6c5f0794e591`; isolated branch
`codex/blackmarsh-aid-consumers`. Shared integration is a separate Root revision.

## Contract filled before resolution

Fresh source: Aid107, Combining Spell Effects106, Targets106, Healing/Hit Point
Maximum of0 (17), Disciple of Life39 and Extended Spell67 in the canonical
`rules/SRD_CC_v5.2.pdf`. Existing accepted source/aggregate interpretation is
`BM28_AID_VERIFICATION.md`; G0 slot/clock/access authority is
`C5_L5_CONTRACTS.md` and `C5_L5_INTERFACES.md`.

| Checklist | Filled contract | Source |
| --- | --- | --- |
| Identity/kind/access | Aid; `aid`; Level2 Abjuration spell. Bard/Cleric/Druid/Paladin/Ranger lists; existing actual prepared/granted selection, Life Cleric3 always prepared. No new grants. | `pdf` Aid107/Life39 |
| Art/reuse | Existing Aid icon, heal/buff impact and caster attack pose. No travel projectile or area/persistent map asset required; Root owns actual visual inspection. | `common-sense` existing presentation |
| Economy | Action; actual chosen paid2/3 slot once after valid confirmation. No rest use or Ritual; slots bound uses. Cancel/targeting/stale/whole no-benefit requests spend nothing. | `pdf` casting; `common-sense` accepted hybrid |
| Concentration/duration/components | Nonconcentration,8hours/4800six-second rounds; V/S/M whitecloth unpriced/unconsumed. Existing bounded components policy retained. Caster death/loss does not end effect. | `pdf` Aid107; component handling `user` existing lock |
| Clock | Every retained casting advances once with actual game-round elapsed time, including quiet rest/travel. Actor timers do not tick Aid. | `pdf` duration; existing clock `user`/reviewed G0 adaptation |
| Targeting | One to three distinct allied creatures including self;30ft/6ordinary squares, no area radius, chosen creatures are recipients. Source has no sight clause, actual Total Cover/clear path still required. Whole footprint measured range/path remains Root seam. | `pdf` Aid107/Targets106; allies/current grid `common-sense` bounded roster |
| Preview/cancel | Existing strike_tiles/attackable_unit_ids/selected target list; same confirmation; Cancel no spend. Empty/scenery/enemy/dead/maximum0 refused. | `common-sense` existing REST/roster; maximum0 `pdf`17 |
| Resolution | Automatic duration increase, no attack/save/DC/crit/damage/forced move/terrain. Both current/max +5, +5per effective rank above2; paid3 gives+10. Damage defenses/cover bonuses/ranged-in-melee n/a. | `pdf` Aid107 |
| Overlap | Most potent active bonus, latest if equal; retain independent old sources and resume after expiry. Apply aggregate active-bonus delta to current/max; no stacked/fresh renewal healing. | `pdf` Combining106; reviewed interpretation BM28_AID_VERIFICATION |
| Healing/TemporaryHP | Increase is not restored/regained HP. No Disciple/Empowered additive healing or Chill Touch regain block; actual later healing caps at boosted current maximum. TemporaryHP untouched except zero-maximum death cleanup. | `pdf` Aid107/Healing17/Disciple39; Root source review4October |
| Full/downed/dead | Full HP can increase. Living downed positive-max recipients can recover zero-HP unconsciousness; no Prone/drop/unrelatedsleep removal, action or movement refresh. No resurrection. Expiry can cause zeroHP/maximum0 and invokes real dying/death consumers. | `pdf`17; reviewed aggregate boundary |
| Multi-target/partial/no-op | Validate all targets and closed bags first; spend once if at least one target has future benefit. Only beneficial recipients receive new source. Shorter weaker/equal covered source is no-op; longer source can benefit after stronger expires. | `common-sense` hybrid + reviewed planner |
| Metamagic | Actual supported shared Distant/Extended/Quickened/Subtle admission/effective definition; Aid not Sorcerer-list spell, no free Sorcerer grant. Twinned/save/damage options ineligible. | `pdf` Metamagic; actual access |
| Other conditions/AI | No cure of adventure tags/SRD conditions except actual zeroHP recovery. Existing enemy AI does not choose Aid; no new AI policy. | `common-sense` existing consumer |
| Persistence | Existing typed Unit source carrier/mirrors retain effective rank/bonus, duration, caster identity and monotonic recipient serial; actual resource accounting records the paid slot. Semantic admission must reject corrupt carriers before publication. No new metadata-only storage owner. | reviewed existing Pydantic source contract |
| Acceptance | Actual focused dispatch/API/fresh-process named/precombat evidence, shared Root integration, visual and earned-player gates are separate; none inferred from helper or catalog presence. | `user` execution task |

## Writing brief and verification

Aid outcome/error copy states exact increase or future protection; it does not
claim healing, standing, resurrection or visual acceptance. Worker performs the
dedicated writing pass; Root independently reviews source, branch clarity and
editorial copy. Existing dynamic Python messages are not catalog-migrated.

The worker wrote the actual consumer, explanation and displayed Python outcome
copy. Root separately read the entire module, contract and proposed hooks and
approved the source interpretation, preflight/economy, aggregate expiry and
editorial clarity. Root is also the author and reviewer of the narrowly scoped
verification-budget change: backend-only timeout1800seconds, other per-check
timeouts1200seconds, hosted Verify job45minutes. Assertions, skips, browser
journeys and static gates are unchanged.

## Evidence and pins

Canonical PDF SHA256:
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Owned module SHA256:
`9a143605f5ec9de8a7bb41e2cef45ce119b74df811a5bac58bb3f3e2da5b7823`.
Owned test SHA256:
`a867c664eaf1f1228542c066e14211a9647c22726a2bdeb30c8e40b0f7272271`.

The final29 owned tests passed locally and against the actual composed native
Game dispatcher (1.09seconds). They exercise actual slot/Action use, three
distinct allies, paid2/3 upcast, all-target preflight/refusal preservation,
two real paid casters and native caster death, independent source retention and
resumption, downed recovery, unrelated conditions/resources, actual subsequent
Cure Wounds and Life Drain, corrupt source carriers and no repeated dying/RNG.
Fixtures are synthetic source-valid runtime probes, not earned-player proof.

The final ignored exact-base snapshot passed46 owned plus actual API/named/store
tests (45.19seconds), including the refined native caster-death transition.
Actual API/store coverage has17 cases:
HTTP revision/refusal/retry/playback, unseen unobstructed versus Total Cover,
individual-turn game-round expiry, quiet travel/Short Rest/Long Rest,
fresh-process named current/precombat recovery, and strict persisted corruption
read/refused-overwrite. A broader related run passed190 cases (54.43seconds)
and failed one original direct Aid regression with obsolete single-source
expectations. That original tracked test is untouched; Root retains its narrow
reviewed reconciliation before integrated acceptance.

Named evidence retains exact source/HP/serial/clock and authored/state messages.
Native transient `player.note` revision notifications are not replayed by a fresh
named load; they are excluded only from the persisted-message comparison, with
that existing presentation limitation retained explicitly. Real travel expired
the initial8-hour source before combat; precombat recovery correctly restores
that actual earlier state rather than copying the current combat casting.

First full `scripts/verify.py` was unsuccessful solely because Backend pytest
reached98percent plus28 final progress dots and timed out after1200seconds.
No assertion failure was printed. Every remaining gate passed, including928/928
image decoding, original freezes, schemas, catalogs, reviewed text, strict
TypeScript, zero-warning lint and frontend assertions. That result is not a
successful full verification.

The final full `scripts/verify.py` exited0 with `Verification PASSED` under
Root's reviewed timeout-only policy, after the native Web worker released the
reserved backend slot:3,291 passed/3 existing skips in993.47seconds,928/928 image
decodes and every text/schema/catalog/freeze/configuration/frontend gate passed.
Strict TypeScript, zero-warning lint and all frontend assertions passed. No
assertions, tests or skips changed to obtain that result. Hosted exact-commit
whole Verify remains the next separate publication requirement; its final SHA,
run URL and conclusions are reported in the worker handoff after completion.

## Shared packet and remaining integration

Only the new consumer/tests/evidence/prompt/learning and two specifically
reserved verifier-budget files are published on this branch. Production hooks
remain proposals in the worker-owned ignored `tmp/aid-consumer-v1` directory:

- `shared-hooks-v1.patch`, SHA256
  `7f41d4b3e726a55bd3920fd02fc3ef1119eed236d84e1957a1fb3ae34fd8d603`.
- `shared-hooks-v1-manifest.json`, SHA256
  `a8c32c1284df0ba8a0844f8e4e7a42f67c594510f94bcf8fcb5e87355940658f`.
- `test_staged_aid_api.py`, SHA256
  `2df643bd11ffa8365e1ce413bec1c5c15f4ff85c44118951e5e261ccc4017408`;
  the17 real integration probes remain available for Root's final shared-hook
  regression composition, separate from the29 published owned consumer tests.

The ten-file packet proposes real Game dispatch before generic Metamagic begin,
Aid exclusion from actor timers, once-per-actual-game-round Initiative and quiet
campaign/World clocks, final partial combat rounds, campaign-origin bindings,
source-defined no-sight targeting with ordinary clear path, and semantic source
admission in actual campaign/storage records. The manifest separately pins
Git/checkout bytes and LF-normalized diff text; historical newline policy is
untouched.

Root must install and verify the reviewed hooks on its integrated revision,
adapt whole-footprint30-foot range and clear path to accepted measured geometry,
bind all actual campaign origins, and invoke the native-death observer on the
real zero-maximum transition. `_aid_apply_plan` currently sets native death/cause
after `_remove_dead`; the final shared observer composition remains explicit.
Root must reconcile the obsolete direct regression without weakening source
admission or freezing false expectations. Actual visual/icon/playback checks,
earned advancement and player acceptance remain Root's gates. This preparation
does not certify complete BM28, G5 or BM33.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
