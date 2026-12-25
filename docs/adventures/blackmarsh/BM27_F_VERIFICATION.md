# BM27-F — isolated Fighter helpers and integration request

Author: BM25q/BM27-F sub-agent. Prepared 3 October 2026 against separately
reviewed `bm25a-g0-v1`, G0-F, read directly from the BM25a checkout. Coordinator
`/root` separately reviewed and accepted helper code/tests, the complete property
checklist and eight integration requests on 3 October 2026. These helpers do not
hook a live feature.
Publication branch: `codex/blackmarsh-bm27-f`, assigned accepted base
`eb41608b400b0425721d98942a060ccad8a86afc`. That exact integration base passed
[Verify attempt 2](https://github.com/s-lund/tactical-engine/actions/runs/37099671321/attempts/2).
The original BM25q published SHA is preserved on its own branch. Rogue draft
files are held in ignored scratch and excluded from this Fighter revision.

## Inputs and implementation scope

Read [mechanics](C5_L5_CONTRACTS.md#fighter-contracts),
[interfaces](C5_L5_INTERFACES.md#shared-feature-hooks),
[parallel ownership](PARALLEL_PLAN.md#file-ownership-and-integration),
[root roadmap](../../../PLAN.md), [ability creation](../../../.agents/skills/ability-creation/SKILL.md)
and its property checklist/batch rules before implementation. The named source is
[rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf), Fighter: Second Wind,
Extra Attack and Tactical Shift p48, Attack [Action] p177, and Unarmed Strike
p190. The p175 Attack
locator in an earlier draft was corrected after independent source inspection.

Read-input SHA-256 values:

| Input | SHA-256 |
| --- | --- |
| SRD 5.2 pin | `cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa` |
| G0 mechanics | `6810ec52392d71f96a0f47184a28a0940fd98dadb9324bf4fad318b9716c4775` |
| G0 interfaces | `57495acf1a407f9c9c12a4e46e593f867f9941db55cc9d625ee6ab317457397d` |

The accepted-base checkout uses CRLF for these Markdown files. Its raw checkout
hashes are mechanics `87dd772de06ecf7942820e0630b4243c279f43772984247e79e7c5a80991a8a6`
and interfaces `51fae29c802a32f8dd90f4e82d1b7700517b28307ad2a98564cb301a32e93974`.
The author's original files mixed CRLF/LF; both author and accepted checkout
normalize identically to mechanics
`5e9b9e13208b8c3f4be8ed6864e21cb741b36c6f6074b83b218a958ca253a65a`
and interfaces `3abb9aa852eb53ec92f6804dc0419c8fd7ac5e5837665c2c53a84f03b34e4a52`.
No G0-F rule or signature changed. Local G0 links now resolve on the assigned base.

Only `engine-backend/srd/c5_fighter.py`, its uniquely named test file, this
document and the BM27-F prompt are written. Shared models/action/decision/ability/
playback files, frontend, saved data and services remain owned by their assigned
workers. No new durable Unit field, action protocol, icon or visible copy is added.

`attack_limit(Unit) -> int` returns two for the canonical Fighter kit with
Champion subclass at minimum class level five, otherwise one. The canonical
classifier honors an explicit kit over sprite kind and preserves its existing
empty-kit legacy behavior. This is build capacity; shared own-turn/action/weapon
admission still decides whether an actual attack is legal. The currently accepted
advancement ceiling remains five; this helper does not implement level eleven.

`tactical_shift_distance(Unit, speed_squares: float) -> float` returns half
current effective Speed for a living, non-Incapacitated eligible Fighter, zero
otherwise. Nonfinite/negative input refuses. Zero Speed is a valid zero budget.
The caller supplies current effective Speed, not remaining ordinary movement.
This function does not infer activation or a legal path, spend resources, or
restore HP. Post-spend Bonus availability/use count cannot remove the last-use
award. Full HP or healing prevention cannot remove a genuine movement benefit.

## Completed property checklist

Each row fills both features; `n/a` is scoped to the helper, not a missing runtime
obligation. Source tags follow ability-creation's checklist.

| Property | Extra Attack | Tactical Shift | Source |
| --- | --- | --- | --- |
| Name / section / level / class | Extra Attack; Fighter p48; Fighter 5 | Tactical Shift; Fighter p48; Fighter 5 | `pdf` named pin |
| Machine id / label / kind | `extra_attack`; Extra Attack; class_feature | `tactical_shift`; Tactical Shift; class_feature | id `common-sense`; label/kind `pdf` |
| Access / prepared or known | Automatic accepted Champion build; n/a spell preparation | Optional Second Wind trigger on accepted Champion build; n/a spell preparation | rule `pdf`; supported build `user` BM24 |
| Reuse key | Existing weapon attack playback; no new asset key | Existing movement playback; optional control icon needs visual owner | `common-sense` |
| Action / slot / spend / rest | Each own-turn Attack Action permits two attacks; n/a slot; no rest limit | Activation spends Second Wind Bonus/use once; movement spends no additional action/use/slot | `pdf`; legal-only/no duplicate spend `common-sense` |
| Concentration / duration | No concentration; remainder ends at turn end | No concentration; immediate post-activation movement window | `pdf` |
| Ritual / V/S/M | n/a, class feature | n/a, class feature | `pdf` |
| Shape / origin / range / length | Each current weapon/Unarmed Strike target/range; two attacks per action | Self; path begins at actual post-Second-Wind position; half current Speed | `pdf`; grid five ft/square `common-sense` existing lock |
| LOS / target types / friendly fire / max targets | Existing weapon legality each strike; retarget permitted; no new friendly-fire override; one target per attack | Existing full-footprint movement legality; no creature target or damage | `pdf`; route representation `common-sense` |
| Preview / cancel | Backend attack targets/profile; invalid/cancel does not consume attack remainder | Backend routes and Use/Skip; declining movement does not refund completed activation | `common-sense` G0 interface |
| Resolution / save DC / ability / success | Existing independent attack/AC resolution; n/a feature save | Movement only; n/a attack/save/DC | `pdf` |
| Critical / damage dice / type / upcast | Existing each-strike critical/damage/mastery; n/a upcast | n/a, no damage or strike | `pdf` |
| Heal cap / temp HP | n/a, no healing/temp HP | Existing Second Wind caps healing at actual current maximum; Shift adds no HP/temp HP | `pdf`; cap `common-sense` existing resolver |
| Conditions / forced movement / terrain | No new condition or terrain | Voluntary awarded movement, suppresses OA; no terrain mutation | `pdf` |
| Defenses / cover | Existing attack consumer retains actual typed defenses/cover | n/a, movement causes no damage/save/attack | `pdf`; no parallel defenses code `common-sense` |
| Full HP / wrong cure condition / downed | n/a healing/cure; actual incapacitated attack admission remains shared | Full HP/blocked healing allows beneficial legal Shift; no whole-action no-op spend; downed/dead/Incapacitated cannot activate/move | trigger `pdf`; whole-action refusal `common-sense` reviewed G0 |
| Partial area / overlapping areas | n/a, no new area | Existing route costs/terrain apply; no new area | `pdf`; backend route `common-sense` |
| Ally/enemy/scenery/empty/footprint/own area | Existing weapon target filters; n/a own damaging area | Existing movement occupancy and full footprint; n/a own damaging area | `pdf`; grid rules `common-sense` |
| Ranged-in-melee / concentration already up | Existing each-attack disadvantage; does not replace concentration | n/a ranged attack; preserves unrelated concentration | `pdf` |
| Adventure tags / AI | No narrative-tag inference; no new enemy progression grant | No narrative-tag inference; player optional movement through shared decision | `common-sense` bounded G0 |
| Icon / travel / impact / persist / pose | Passive inspection/trigger evidence; existing attack pose/beat; n/a new active icon/VFX | Dedicated optional move control pending visual owner; existing move; n/a projectile/impact/persist/caster pose | `common-sense` G0 art contract |
| Demo init / REST | No new demo or protocol in helper; shared attack intent integration pending | No new demo or protocol in helper; existing cast/decision integration pending | `common-sense` ownership |

## Precise shared patch request

The integrator owns these edits and their real-engine tests. File locators refer
to the BM25q planning base; review exact lines again on the integrated revision.

1. In `GameSession`, introduce a typed server-only own-turn Attack-action budget
   distinct from durable Unit resources, monster Multiattack, Light/Nick, Cleave/
   Horde, Opportunity Attacks and the restricted Action Surge token. Admit a real
   legal first strike, consume the chosen action once, initialize remaining
   attacks from `attack_limit`, and decrement once per committed strike, hit or
   miss. Invalid targets must not roll/spend. A continuation cannot pay for a
   Magic action, Dash, Utilize or another unrelated action. Grapple's existing
   `CastAction` transport is still a source-legal Unarmed Strike, not Magic.
   Every genuine further Attack Action gets its own
   two attacks; Surge cannot pay for Magic. Preserve the existing policy that a
   restricted Surge action is consumed before an ordinary action when possible.
2. Extend `combat.can_afford_attack`, `GameSession._try_resolve_combat`,
   `_resolve_held_weapon` / `_finish_held_weapon`, `_combat_actions`, `to_state`
   target calculations and `torch_strike` admission. The current false action
   flags select offhand/Light once the ordinary action is spent. A remaining
   Attack-action strike must select its intended main/torch profile first and
   must not accidentally spend Bonus/Nick or consume an independent Light award.
   Each strike uses current weapon, independent target/roll and one source-legal
   equip/unequip opportunity. Existing Grapple (`game_status` context resolution
   and `srd.status_catalog`) must consume one attack from this budget even though
   its current `_spend_cast` consumes a whole action. Its admission/targeting/HUD
   must allow an eligible remaining strike; a resisted grapple still consumes
   that strike, and `escape_grapple` remains an unrelated whole action. Test both
   Grapple→weapon and weapon→Grapple. No current Shove consumer was found; this
   module does not silently claim a new Unarmed targeting/resolve primitive.
3. Keep the remainder through legal ordinary movement, selection, settled
   playback, retarget after target death and optional mastery/Reaction decisions.
   Reset/forfeit at every real turn end/start, arena clear/build, deployment/new
   combat or actor replacement. Refuse use by a now-dead/Incapacitated actor;
   do not invent a second action or refill the remainder when eligibility changes.
   Replay uses the changed engine fingerprint, not a durable field.
   Preserve completed rolls across paused decisions/refresh and forbid duplicate
   settle/confirm from creating or spending another action/attack.
4. Correct Second Wind's whole-action admission in `srd.abilities` and the
   `GameSession._resolve_heal` branch. For eligible L5, determine whether healing
   or an actual legal beneficial Shift route can help before spend. Full HP or
   `healing_blocked` may restore zero HP and still legally activate the movement
   benefit. No route plus no possible healing refuses without RNG/resource/time
   change. Preserve earlier-level healing-only refusals and all dead/downed/
   Incapacitated, no-use, spent-Bonus and unrelated ability guards. A legal cast
   spends Bonus/use once, including zero-heal activation; Tactical Mind, preview,
   cancel and refused activation never trigger Shift.
5. After actual activation/healing playback, offer a stable `tactical_shift`
   Use/Skip through the reviewed `_offer_feature_move` hook. Query
   `tactical_shift_distance(actor, current_effective_speed)` after the spend,
   compute legal full-footprint paths and store a separate typed award. No route
   means no move offer, even when legal healing still happened. Ordinary movement
   remaining stays unchanged. Declining a completed activation's movement cannot
   refund its Bonus/use. Distinct Champion, Shift and Withdraw windows queue in
   a stable order rather than overwriting `pending_decision` or its context.
6. Fix `game_playback._validate_queued_walk`: `free=True` currently returns True
   before any actor/start/path check. Give voluntary feature awards explicit
   feature/budget/consumed-cost/no-OA metadata, distinct from forced Push. Validate
   actor existence/alive/eligible state, current Speed, actual path start,
   adjacency, full footprint, latest blocked/no-stand/difficult/swim/climb/prone/
   drag costs at Use and every remaining playback beat. Zero normal-movement
   spending never bypasses legality. If Speed changes after some movement,
   remaining award is bounded by current half-Speed minus already consumed award
   cost; do not refill the award. Stop safely on stale/newly blocked geometry or
   discovery interruption. Suppress Opportunity Attacks on the entire awarded
   voluntary path; do not suppress them on later ordinary movement.
7. Project passive Extra Attack and actual optional Tactical Shift access via
   existing backend-owned UI, with the sole visual owner inspecting the real
   control/icon and strike/move playback. No frontend attack/path calculation or
   fake passive Cast button. New visible copy requires text-authoring review;
   this helper changes no visible text.
8. Add real shared-consumer regressions before labeling either feature hooked:
   two independent strikes/movement/retarget; invalid/miss/critical and target
   death; fourth strike from two Attack Actions via Surge; Magic distinction;
   Light/Nick/torch/OA/mastery separation, mixed Grapple/weapon and refused/resisted
   Grapple versus whole-action escape; fresh turn/arena/reset/replay refusal;
   Second Wind final-use, injured/full/blocked/dead/L4, no-op/Skip/duplicate/stale;
   Speed/actor/path/occupancy/footprint changes before Use and between beats;
   no OA/no ordinary movement spending; distinct overlapping optional awards.

The voluntary-move refactor must not silently make forced Push require a living
actor's current Speed or ordinary movement budget. Its distinct semantics need
preserved existing regressions. The integration request identifies the shared
primitive; it is not a claim that the unsafe old free-move path has been fixed.

## Actual verification and publication status

Focused command, from the assigned checkout:

```powershell
uv run --project engine-backend --locked python -m pytest engine-backend/tests/test_bm27_fighter.py -q --basetemp tmp/bm25q/pytest-bm27-f
```

Passed: **40 tests** against real `Unit`, canonical class/subclass predicates and
current `srd.mastery.effective_speed`. Cases include supported/unsupported and
legacy builds, minimum level, dead/zero-HP/all incapacitating conditions, exact
half/fractional/zero Speed, live Slow/Frost/Grapple/Restrained/Steady Aim changes,
spent ordinary movement, full/blocked healing, final-use/Bonus-spent state,
resource/state immutability and invalid Speed refusal. These are meaningful pure
helper tests; they cannot prove action continuation, actual activation, paths,
no-OA, persistence/replay, ordinary player UI or inspected visual acceptance.

The focused suite plus maintained `test_champion.py` also passed: **46 tests**.
Draft link/anchor/whitespace review passed eight links and three anchors; two
pending-base G0 links were checked against the reviewed owner's actual files.

Full root verification also passed on BM25q published base
`11f5f0a8b114b45721358a54d44ca265c7e81242` plus these four uncommitted draft files:
`uv run --project engine-backend --locked python scripts/verify.py`, without
`--browser`. A task-specific `PYTEST_ADDOPTS` basetemp and root verification's
built-in disposable engine data were used. Backend: **1,867 passed, 3 skipped** in
858.66 seconds. Remaining text/schema/assets/source/freezes/catalog/coverage/
capability/agent adapters, fresh route types, strict TypeScript, zero-warning
lint and frontend assertions all passed; 894/894 images decoded. Log retained
at ignored `tmp/bm25q/bm27-f-root-verify.log`. This did not start a service or
perform browser/map/visual acceptance. All sixteen original and preserved-copy
BM23 file hashes/sizes were rechecked unchanged after verification.

Final root verification repeated on the assigned Fighter-only branch from
accepted base `eb41608b400b0425721d98942a060ccad8a86afc`: **1,867 passed,
3 skipped** in 762.44 seconds. All remaining root stages passed, including
text/schema/894 image decodes/freezes/catalog/source coverage/agent adapters,
fresh Next types, strict TypeScript, zero-warning lint and frontend assertions.
Command remained `uv run --project engine-backend --locked python scripts/verify.py`
without `--browser`, with unique isolated basetemp. Log:
`tmp/bm25q/bm27-f-publication-verify.log`. The affected Fighter/Champion suite
also repeated: **46 passed**. Local links/anchors/whitespace and reviewed helper/
G0 normalized input hashes passed; Rogue files were excluded.

Implementation commit/push/exact-commit hosted Verify are pending at this
record's commit. Shared integration and actual runtime/player/visual gates
remain pending even after this pure helper publication passes CI.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
