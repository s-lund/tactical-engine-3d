# Fighter action and optional movement consumer preparation

Coordinator implementation in isolated `codex/blackmarsh-fighter-hooks`, from
green mechanics revision `dd803c965f686341b000d23a445793e2ae695868`. This is a
reviewable shared-consumer step; full BM27-F gameplay acceptance remains pending.
The BM27-F worker owns the pure helper/test pair. Its exact reviewed publication
`2245ecc446b36f36823c4b54f8110cf7d5604e1a` is included after its
[Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37103977866).

Named source: Fighter: Extra Attack/Tactical Shift p48; Attack [Action] p177;
Unarmed Strike p190; Playing on a Grid and Difficult Terrain, in
[SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf), SHA256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Reviewed inputs are [G0 mechanics](C5_L5_CONTRACTS.md#fighter-contracts),
[shared interfaces](C5_L5_INTERFACES.md#shared-feature-hooks) and the worker's
specific hook request. No retained BM23 source, historical freeze or frontend
is changed in this preparation.

Actual consumers open one backend-only two-strike Attack budget on the accepted
Champion's own turn, retain it through selection/movement and close it at turn/
arena boundaries. Real Action Surge opens its own Attack action. Grapple uses
an Unarmed Strike even though its existing intent transport is CastAction.
Light/Nick, Opportunity, Cleave and stat-block Multiattack keep their separate
consumers. Magic cannot spend an Attack remainder. Existing action previews
show an actual remaining strike and use backend target lists.

Real Bonus-Action Second Wind spends a use once, including its last use, then
offers Tactical Shift. At full HP or with blocked healing, a legal beneficial
movement route permits zero healing; if neither effect benefits, the whole
action refuses before rolls or resources. The optional award is distinct from
ordinary movement and Champion's critical award. Skip never refunds activation.

Live typed movement awards retain an allowance and consumed path cost across
Web-interrupted beats. Use checks the original route and actor; settlement
checks current Speed, life/incapacity, occupancy, full footprint, corners and
dragged companions again. A blocked retained path is never silently rerouted.
Forced Push is tagged separately: lack of voluntary Speed does not prevent
forced movement, but actual route/full-footprint collisions still do. `free`
resource spending alone is no movement permission. Existing Champion movement
uses the same corrected validation, preserving its original trigger.

Actual final targeted verification: 98 tests passed in 15.00s, including real
GameSession intents for two strikes, Action Surge, Grapple, Light, full/blocked
HP and last-use Shift, stale/repeated decisions, full-footprint obstruction,
Speed changes and actual spell-Web entry/Restrained interruption. Maintained
Champion, Grapple, Mastery, action and Web regressions passed in that command.
These are deterministic engine fixtures, not earned campaign evidence.
BM25a independently reviewed hash-pinned copies and ran 21 tests in 6.49s,
including atomic Tactical Mind rollback and copied award identity. That review
found discovery stops and the legacy Quickened gate incorrectly affecting the
first Grapple strike; both were corrected and independently rechecked. Ordinary
HUD inspection found stale weapon targeting guidance after the final strike;
the shared finish consumer now clears only an exhausted armed weapon action.

Final root verification passed: **1,884 tests passed, three skipped, in 807.44s**;
all remaining schema/text/asset checks, fresh route types, strict TypeScript,
zero-warning lint and frontend assertions passed. Hosted exact-SHA Verify is
required after this step's push and is not substituted by this local result.

The sole visualizer operator used official Playwright with disposable data and
owned ports 3037/8037. The maintained eight-square diagnostic was explicitly
adapted to Champion5/PB3/HP36; it is not earned progression. Ordinary HUD actions
retained one strike after the first attack, disabled it after the second, and
activated full-HP Second Wind using its last use. Tactical Shift survived page
refresh with the same pending choice; choosing a destination settled playback
without ordinary movement expenditure or an Opportunity Attack. The operator
read the actual PNGs at 1280×720, 1920×1080 and 3440×1440, then inspected settled
sprites and feet at all four actual camera yaws with sceneReady true and no asset
errors. Screenshots and API observations are retained in ignored
`tmp/visual-checks/`. The scoped visual harness ended and removed its owned
processes; original player ports and BM23 databases were not operated. Skip's
no-refund behavior has engine-intent tests; ordinary UI Skip acceptance remains
part of the final campaign journey.

Additive **G0-F v2** records the concrete optional-move signature:
`GameSession._offer_feature_move(actor, feature, *, paths=None) -> None`.
The closed feature identifiers are `champion_move`, `tactical_shift` and
`cunning_strike_withdraw`; an optional supplied paths map is backend-produced.
The method derives the allowance and OA policy from the actual feature and
offers through the existing decision owner. Callers obtain state through their
existing outer transaction; no client budget or permission is accepted.

Remaining BM27-F acceptance includes the source's per-attack single weapon
equip/unequip consumer; real campaign authored-object Attack-round integration;
save/restart handling of pending combat transactions; dedicated optional-control
art and final campaign HUD/playback; ordinary progression/use and earned BM23
continuation. The
existing complete-weapon-set switch still costs an Action and does not prove
per-attack equipment support. Pure helper/source metadata is not shipped gameplay.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
