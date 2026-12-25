# BM27-R — isolated Rogue helpers and shared integration request

Author: BM25q/BM27-R sub-agent. Prepared 3 October 2026 against separately
reviewed `bm25a-g0-v1`, G0-R, read directly from the BM25a checkout. Coordinator
`/root` separately reread Rogue p63, reviewed the full module/checklist and exact
helper/test hashes, and independently passed 72 tests with maintained Sneak
regressions in 3.91 seconds on an isolated source copy. Prepared-helper review
was accepted on 3 October 2026. This preparation does not hook
Cunning Strike, Uncanny Dodge or Withdraw into live gameplay.

Publication branch: `codex/blackmarsh-bm27-r`, assigned accepted base
`eb41608b400b0425721d98942a060ccad8a86afc`, whose
[Verify attempt 2](https://github.com/s-lund/tactical-engine/actions/runs/37099671321/attempts/2)
passed. Fighter's separate helper commit is not a dependency and its module/tests
are excluded. Original BM25q publication remains preserved on its own branch.

## Inputs and scope

Read [mechanics](C5_L5_CONTRACTS.md#rogue-contracts),
[interfaces](C5_L5_INTERFACES.md#shared-feature-hooks),
[parallel ownership](PARALLEL_PLAN.md#file-ownership-and-integration),
[roadmap](../../../PLAN.md),
[ability creation](../../../.agents/skills/ability-creation/SKILL.md), its full
property checklist and batch rules. Reread the exact Rogue: Cunning Strike and
Uncanny Dodge entries p63 in [the named PDF](../../../rules/SRD_CC_v5.2.pdf), plus
Sneak Attack p62 and Damage and Healing: Resistance and Vulnerability p17.

| Read input | SHA-256 |
| --- | --- |
| SRD 5.2 pin | `cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa` |
| G0 mechanics | `6810ec52392d71f96a0f47184a28a0940fd98dadb9324bf4fad318b9716c4775` |
| G0 interfaces | `57495acf1a407f9c9c12a4e46e593f867f9941db55cc9d625ee6ab317457397d` |

The author's files mixed LF/CRLF; the accepted checkout uses CRLF. Both normalize
identically to mechanics
`5e9b9e13208b8c3f4be8ed6864e21cb741b36c6f6074b83b218a958ca253a65a`
and interfaces `3abb9aa852eb53ec92f6804dc0419c8fd7ac5e5837665c2c53a84f03b34e4a52`.
Raw accepted checkout hashes are mechanics
`87dd772de06ecf7942820e0630b4243c279f43772984247e79e7c5a80991a8a6`
and interfaces `51fae29c802a32f8dd90f4e82d1b7700517b28307ad2a98564cb301a32e93974`.
No G0-R rule/signature changed; local links resolve on this accepted base.

Only `srd/c5_rogue.py`, its uniquely named tests, this verification document and
the unique BM27-R prompt are written. No shared models, resolver, status,
decision, inventory, turn, persistence, frontend or service changes are made.
The module adds no durable fields, new action protocol or generated assets.

`strike_options(Unit, Unit, *, sneak_dice: int, has_personal_kit: bool)` returns
the complete legal pre-damage set, including exactly one existing `skip` option,
for a living non-Incapacitated canonical Rogue/Thief at minimum level five with
eligible original Sneak dice and a target that is not dead. The existing
classifier honors explicit kit over appearance and its empty-kit legacy behavior.
Only Trip uses actual target size; Huge/Gargantuan refuse it irrespective of
footprint. Personal kit ownership is a checked boolean supplied by the inventory
owner; tool proficiency grants no item. A target's condition immunity does not
refund the die or remove an otherwise offered option. Living zero-HP targets can
be attacked; the shared post-damage rider must refuse new status if they die.

`strike_dice(int, option_id: str)` subtracts one original d6 for one accepted
effect, before critical doubling, or keeps all dice for Skip. Invalid counts,
unknown or combined option IDs, and an effect without any die refuse. This pure
calculation does not prove that the option was offered or consume Sneak usage.

`strike_dc(Unit)` uses real `8 + PB + Dexterity modifier`; it does not grant a
feature. `can_dodge(Unit, Unit, *, hit, visible, attack_roll)` requires the living,
conscious canonical Rogue/Thief 5, current Reaction and the completed seen
attack-roll hit. Sight comes from the actual server observer, not discovery or
sprite state. The attacker need not remain alive after its completed attack.
None of the helpers spends resources, applies damage/status, or grants movement.

## Completed property checklist

All four features are enumerated. `n/a` identifies a source-inapplicable property,
not an omitted runtime requirement. Source tags follow ability-creation.

| Property | Poison | Trip | Withdraw | Uncanny Dodge | Source |
| --- | --- | --- | --- | --- | --- |
| Name / section / level | Cunning Strike: Poison; Rogue p63; Rogue 5 | Cunning Strike: Trip; same section/level | Cunning Strike: Withdraw; same section/level | Uncanny Dodge; Rogue p63; Rogue 5 | `pdf` named pin |
| Id / label / kind | `cunning_strike_poison`; Poison; class_feature | `cunning_strike_trip`; Trip; class_feature | `cunning_strike_withdraw`; Withdraw; class_feature | `uncanny_dodge`; Uncanny Dodge; class_feature | id `common-sense`; name/kind `pdf` |
| Access / preparation / known | Eligible Sneak Attack hit; accepted Thief build; n/a spell preparation | Same | Same | Seen attack-roll hit; accepted Thief build; n/a spell preparation | rule `pdf`; build `user` BM24 |
| Reuse key | Existing attack/hit and Poisoned indication | Existing attack/hit and Prone indication | Existing attack then move | Existing hit/defend playback | `common-sense` G0 art |
| Cost / slot / consume / rest | Forgo one original Sneak d6; no new action/slot/rest use; personal kit unconsumed | Forgo one original Sneak d6; no new action/slot/rest use | Forgo one original Sneak d6; no new action/slot/rest use; Skip movement does not refund | One Reaction; no slot/rest use; shared reset at own turn | rule `pdf`; no duplicate spend/refund `common-sense` |
| Concentration / duration | No concentration; Poisoned one minute, ten rounds in current clock | No concentration; Prone ends by normal standing/ending | No concentration; immediately after attack | No concentration; only that attack's damage | `pdf`; round mapping `common-sense` G0 |
| Ritual / V/S/M | n/a, class feature; physical personal Poisoner's Kit is required | n/a, class feature | n/a, class feature | n/a, class feature | `pdf` |
| Shape / origin / range / length | One eligible weapon/Sneak target; existing weapon range | Same; actual size Large or smaller | Self from post-attack position; half current effective Speed | Defender against one seen attack; n/a additional range | `pdf`; grid mapping `common-sense` |
| LOS / target types / friendly fire / max | Existing eligible creature strike, one target; no new friendly-fire permission | Same | Normal backend movement legality; no creature target | Attacker actually seen by defender; weapon/spell/critical/OA attack rolls qualify | `pdf`; observer/eligibility transport `common-sense` |
| Preview / cancel | Backend choice after hit before damage; Skip retains dice | Same | Same; awarded route Use/Skip separately; no die refund on movement Skip | Stable Use/Skip; Skip retains Reaction and original attack | `common-sense` reviewed G0 |
| Resolution / save / DC / success | After damage, CON vs 8+PB+DEX; success no Poisoned; retry each target turn end | After damage, DEX vs same DC; success no Prone | Voluntary move; n/a save/DC | Halve attack damage rounded down; n/a save/DC | `pdf` |
| Critical / damage / type / upcast | Remove original d6 before doubling remaining Sneak dice; no extra toxin damage/upcast | Same, no rider damage/upcast | Same, no movement damage/upcast | Halves whole retained critical/noncritical attack; no added damage/upcast | `pdf` |
| Heal cap / temp HP | n/a, no healing/temp HP | Same | Same | No healing/temp HP grant; mitigation precedes temp HP/HP application | `pdf`; pipeline `common-sense` |
| Conditions / forced move / terrain | Source-owned Poisoned; no terrain or forced movement | Prone; no terrain or forced movement | Voluntary half-Speed move without OA; no terrain change | No new condition, movement or terrain | `pdf` |
| Defenses / cover | Condition immunity prevents Poisoned, no die refund; weapon typed defenses/cover remain | Condition immunity prevents Prone, no die refund; weapon typed defenses/cover remain | Full footprint, costs, occupancy and effective-Speed conditions | Shared attack defenses once; modifiers before resistance, then vulnerability | `pdf`; shared pipeline `common-sense` |
| Full HP / wrong cure / downed | Full HP irrelevant; no cure; actor downed/dead/Incapacitated refused; target dead after damage gets no status | Same | Full HP irrelevant; actor must remain alive/eligible for move; no cure | Full HP irrelevant; downed/dead/Incapacitated defender cannot Reaction; no cure | `pdf`; reviewed living guards `common-sense` |
| Partial / overlapping / own area | n/a, no area; separate sources must remain isolated | n/a, no area | n/a, no area; movement awards queue separately | n/a, no area; do not halve unrelated hits | `pdf`; queue/source ownership `common-sense` |
| Ally / enemy / scenery / empty / footprint | Existing eligible creature strike once; scenery/empty are not Sneak creature targets | Same; size from Unit, not footprint | Ordinary full-footprint path rules; no damage to occupants | One attacked creature; sight uses actual occupancy/observer | `pdf`; backend grid `common-sense` |
| Ranged melee / existing concentration | Existing weapon disadvantage unchanged; no new concentration | Same | Same; move does not replace concentration | Weapon/spell attack roll permitted; shared damage determines real concentration save once | `pdf` |
| Adventure tags / AI | No narrative poison/kit inference; no new AI choice consumer | No narrative size inference; no new AI choice consumer | No implied regional route; no new AI choice consumer | No remembered sprite sight; no new AI Reaction consumer | `common-sense` bounded G0 |
| Icon / travel / impact / persist / pose | Dedicated decision icon pending; existing weapon pose/hit and Poisoned persist; no invented projectile | Dedicated decision icon pending; existing weapon pose/hit/Prone; no new travel/persist | Dedicated icon pending; weapon pose then real move; no new projectile/impact/persist | Dedicated Reaction icon pending; existing hit/defend; no new travel/impact/persist | `common-sense` G0 art |
| Demo / REST | No demo/new protocol in pure helper; actual DecideAction consumer pending | Same | Existing decision/move consumer integration pending | Existing stable Reaction/DecideAction consumer integration pending | `common-sense` ownership |

## Precise shared patch requests

The shared integrator owns these files and actual engine tests. Locators refer
to the BM25q planning base and must be reread on the integration revision.

1. Split `GameSession._finish_held_weapon` (`game.py:1092`) into copyable retained
   stages. The present resolver rolls Sneak dice immediately and applies damage
   before consuming the action. Earlier, `srd.attack.resolve_attack:129` already
   rolls base weapon damage on a hit before Shield. Meeting G0's actual
   pre-damage choice requires staged hit/damage resolution in the shared attack
   primitive; pausing only before Sneak rolls is insufficient. First retain the established attack result,
   original defender facing, weapon profile, eligible Sneak check and paid action
   context. After optional Shield, offer Cunning Strike only if still a hit with
   actual once-per-turn Sneak eligibility. Do not re-evaluate the accepted
   positional trigger after facing changes. No die cost on a Shield-converted
   miss. Do not change the accepted Sneak trigger.
2. Use `strike_options` for the complete legal set. Pass only its non-`skip`
   effects into the current `_offer_decision`, which appends Skip itself. Preserve
   one stable id per choice, gate unrelated intents and revalidate actor, target,
   actual eligible original dice and personal kit on Use. The inventory owner
   checks the attacking hero's accessible physical kit; a proficiency, another
   hero's bag, stash or currency is insufficient. Kit is not consumed. Invalid,
   stale or duplicate choices cannot commit damage, a second action or Sneak use.
3. Store one selected effect, call `strike_dice` before rolling/critical doubling,
   then roll retained damage once. Mark Sneak used once for this committed attack,
   including an off-turn OA; refresh/save replay/deciding cannot reroll the hit or
   Sneak damage. Keep Savage Attacker/other permitted rerolls in their existing
   source scope. A failed save, immunity or declined Withdraw never refunds the
   sacrificed die. Do not permit a combined pair at L5.
4. After damage, if the creature survives, Poison calls the real CON save with
   `strike_dc`; a failure adds one source-owned Poisoned effect for ten rounds.
   Repeat that exact source/DC save at each target turn end; success removes
   only this source. `game_status._add_status:202` currently supplies the spell
   DC and catalog duration: deliberately supply Rogue DEX DC/ten rounds without
   treating the feature as a spell/slot. Integrate expiry/source isolation with
   `_status_tick:268`; no new durable Unit field. Trip checks current size and
   living target then real DEX save with that same DC; failure adds Prone through
   the existing condition/standing consumer, not an arbitrary timed spell.
5. Add `_offer_uncanny_dodge` in shared Reaction handling after final attack
   damage rolls and permitted reroll choices, before mitigation/HP side effects.
   Use `can_dodge` with the server-observed retained seen attack-roll hit; weapons,
   spell attacks, criticals and OA qualify, saves/automatic Magic Missile do not.
   Do not infer visibility from `revealed_to`, remembered discovery or billboard
   presence. Recheck current defender life/incapacity/Reaction on Use; do not
   require the original attacker still alive. Skip resumes the original result.
   Use consumes Reaction exactly once and resumes exactly once. Shield and OA
   compete for this same Reaction resource.
6. Integrate the one-attack halving modifier into `_hurt` (`game.py:3176`) without
   a second damage application. Pinned p17 places other damage modifiers before
   resistance and then vulnerability. For raw Fire5 against vulnerability,
   halving gives2 then vulnerability4; applying vulnerability then halving gives
   the wrong5. Coordinator reviewed this bounded mixed rule: aggregate same-type
   components from this one attack, halve each resulting typed amount with round
   down, then apply its defenses. Fire3+Fire3 aggregates6, halves3, then Fire
   vulnerability makes6. Different types stay separate; Fire5+Poison5 halves
   each typed amount to2, then their respective defenses apply. This is an
   explicit engine inference from Damage Types/modifier ordering p16–17 and
   Round Down p5; the PDF does not print this mixed example. Test that same-type
   fragmentation cannot alter rounding, and do not aggregate different types or
   damage from different attacks. Final mitigated amount must reach status damage, temp HP, HP,
   death, drain and concentration once; display original rolls and actual taken
   damage accurately. No reusable global half-damage flag may affect later hits.
7. Award Withdraw immediately after the selected attack/rider using the shared
   `_offer_feature_move` contract. Half current effective Speed, suppress OA, no
   ordinary movement/Bonus spend. Revalidate actor life/incapacity/current Speed,
   original start, full footprint, route costs and current occupancy at Use and
   every playback beat. Existing `_validate_queued_walk:60` returns True for
   `free=True` and therefore requires the shared fix. Queue Withdraw separately
   from Champion postcritical and Tactical Shift awards; death/zero Speed/stale
   routes cannot force movement. Skipping the award keeps the die paid.
8. Sole visualizer owner supplies actual decision/Reaction icons and truthful
   inspection/trigger evidence, then reads screenshots of Poison, Trip, Withdraw
   and Dodge in the ordinary HUD, including refresh, Skip and combined award
   queues. No fake generic cast controls. Shared engine tests must cover real
   Cunning Strike ordering/cost/kit/source lifetime, retained rolled Dodge odd
   mixed damage/defenses/temp HP/concentration/death/drain, stale/duplicate Use,
   off-turn attacks and interrupted/revalidated voluntary movement. Runtime,
   named load/restart and earned journey acceptance remain separate gates.

## Writing and local verification

Applied [text-authoring](../../../.agents/skills/text-authoring/SKILL.md) and
[writing guide](../../../docs/writing/guide.md) to the new Python decision labels.
The consuming context is one optional pre-damage Rogue choice, with no new lore
or rule. Explicit BM25q writing pass used `Skip` and the source names followed by
`(forgo 1d6)`; the separate same-agent continuity/editorial pass checked one
choice, exact cost and no promise of extra poison damage. No independent writing
model is claimed. Coordinator reviewed the full helper and checklist separately;
actual HUD wrapping remains pending. These Python labels have no catalog consumer yet.

Focused independent checks on actual Unit/classifier/Sneak/Reaction behavior:
**59 passed** in 0.58 seconds; **72 passed** in 2.62 seconds including the
maintained real-engine Sneak Attack regressions. Tests cover minimum level/canonical kit overrides,
living/conscious guards, current Reaction, actual size, checked kit ownership,
source DC, one option, precritical die cost, invalid inputs, accepted Sneak
trigger/once-per-turn boundary, immunity without refund, retained dead-attacker
hit eligibility, and no state mutation. This pass does not prove shared runtime
hooks or mitigation, status lifetime, ownership or movement implementation.

On the assigned Rogue-only accepted base, the focused Rogue/Sneak suite passed
again: **72 tests in 2.66 seconds**. Full root
`uv run --project engine-backend --locked python scripts/verify.py` then passed
on 3 October 2026: **1,886 backend tests passed, 3 skipped in 881.20 seconds**,
plus every reviewed-text, strict schema, asset/894-image decoding, fixture,
source coverage/freeze, capability, adapter, fresh Next types, strict TypeScript,
zero-warning lint and frontend assertion check. No `--browser` was used; no
map/browser service was started. The isolated root log is
`tmp/bm25q/bm27-r-publication-verify.log`, SHA-256
`2ca39604ac2b1ceb04206670b7e7db61bcc4020abbb69d41f2f6994b62a6f681`.
Final documentation review passed 8 local links/3 anchors and whitespace checks.
The exact separately reviewed module/test hashes remain respectively
`5f4994179763b6404f643d405e04e24887f0b5a6e224f3de546277313d323467` and
`cf3b38f435e1fc00df0886f226a92df53a09d38e7146e32f42ede90ba6c9a40c`.
All 16 immutable BM23 source/copy files were rehashed unchanged after root
verification; no SQLite connection was opened for that comparison.

Commit/push and exact-commit hosted Verify remain pending at this evidence
revision. The commit is not accepted until its own hosted Verify passes.
Shared runtime hooks, manual visual checks, persistence/restart and earned
acceptance are still required. No saved player data was mutated.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
