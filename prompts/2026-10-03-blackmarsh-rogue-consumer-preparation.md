# BM27-R actual consumer preparation prompt

Assigned on 3 October 2026 by Root under the user's authorized BM25–BM33
parallel execution. Work only in the isolated
`tmp/blackmarsh-parallel/rogue-consumer-preparation` checkout, branch
`codex/blackmarsh-rogue-consumer-preparation`, accepted base
`d3738a71e6ebe6d0e835a5a5ebc53eb256f3995f`.

Prepare real Cunning Strike, Poison, Trip, Withdraw and Uncanny Dodge consumers.
Read AGENTS, applicable rules, PLAN, ability-creation, the actual canonical
`rules/SRD_CC_v5.2.pdf` Rogue pages 62–63/Damage pages 16–17/Round Down page 5,
reviewed C5_L5_CONTRACTS/C5_L5_INTERFACES and the full BM27_R_VERIFICATION
integration checklist. Preserve the independently reviewed `srd/c5_rogue.py`
unchanged and preserve the accepted Sneak flank/behind/Advantage trigger.

Exclusive tracked writes: new `engine-backend/game_c5_rogue.py`, new
`engine-backend/tests/test_bm27_rogue_consumers.py`, new
`docs/adventures/blackmarsh/BM27_ROGUE_CONSUMER_PREPARATION.md`, this new prompt
and a uniquely named `learnings/2026-10-03-blackmarsh-rogue-*.md` if needed.
Root owns all shared hooks/models/resolver/status/reactions/turns/world/
persistence/catalog/frontend/plan/freezes. Stage exact shared-hook requests and
isolated review snapshots only under ignored `tmp/rogue-consumer-v1/`.
No map/browser/services, nested worker or PR. Explicit assigned workdir on
every command.

Implement actual server mixin consumers. Exercise staged actual Game/action/API
dispatch rather than fake hit/damage results or manufactured spell access.
Retain a real hit after Shield but before ALL damage rolls, remove one original
Sneak d6 before critical doubling, offer one effect at L5 or free Skip, and spend
no die on a Shield-converted miss. Revalidate actual personally carried Kit,
DEX DC, source-owned ten-round Poison/retry/immunity and real Trip/Prone.

Offer Dodge after actual final damage rolls and permitted rerolls, before one
damage application. Revalidate the seen attack-roll hit/current Reaction/source
identity, but do not require the completed attacker still alive. Share one
Reaction with Shield/OA, exclude saves/Magic Missile, and never reroll/reapply
damage or spend the attack twice. Keep the separately reviewed typed inference:
aggregate same types within this attack, halve/round down, then traits;
Fire5 vulnerability→4, Fire3+Fire3→6, different types separately. Concentration,
temporary HP, death and Life Drain run once. Retain spell types across a pending
choice even if live caster modifier state changes.

Use the existing actual source-owned feature move for Withdraw: half current
effective Speed, no ordinary movement/Bonus spend/OA, current occupancy/route/
footprint/discovery/playback revalidation. No bare free-move flag substitute.

Send early actual-hook checkpoints and precise immutable review packet/hashes
to Root, the separate reviewer. Label every incomplete integration/acceptance
consumer. After review and focused/full-root verification, record actual evidence,
scoped commit/push without shared/upstream configuration changes, and wait for
GitHub Actions Verify SUCCESS on the exact pushed commit. Return SHA, CI URL,
checks and remaining real integration gates.

Root reviewed review-v1's ordering, attack-cost commit, typed mitigation,
source-owned Poison and Reaction flow; requested retention of the actual
dead-attacker/Dodge test and component assertions, explicit L2/quiet/save/
height-sight gaps, and Root attribution as independent editorial reviewer of
the new Python decision/log wording. Review-v2 adds the guarded spell-type
resumption and negative test; immutable snapshots/manifest are under
`tmp/rogue-consumer-v1/review-v2/`.

The preparation worker performed an explicit writing pass and separate
same-worker editorial pass under text-authoring and the writing guide. Root
separately reviewed new explanations/log wording; no independent writing model
or visual inspection is claimed. Canonical tool entry confirmed on PDF page94;
Rogue's physical-kit requirement is page63. Actual verification evidence and
remaining gates are in the [delivery record](../docs/adventures/blackmarsh/BM27_ROGUE_CONSUMER_PREPARATION.md).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
