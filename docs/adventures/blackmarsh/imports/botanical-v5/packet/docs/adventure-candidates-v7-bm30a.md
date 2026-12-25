# Adventure candidate contract 7 — bounded authoring additions

Candidate7 is `format: adventure-candidate`, `schema_version: 7`,
`profile: authored-district-v7`. Its strict Pydantic model is
[candidate_v7.py](../engine-backend/adventure/candidate_v7.py); its exported shape
is [v7.schema.json](adventure-candidates/v7.schema.json). This is a new contract.
Candidate1–6 models, validators, exports and historical freezes remain unchanged.

All existing candidate6 tables, exact creature registries, terrain geometry,
selected-hero operations, reference ownership, reviewed text slots and ordinary
combat safety apply. See the [candidate6 contract](adventure-candidates-v6-bm26b.md)
and [candidate7 authoring guide](adventure-candidates/authoring-guide-candidate-v7-bm30a.md).
The new direct checker inspects the actual input. It never creates a legacy
projection or substitutes a creature, predicate, effect or reward.

## Quest-owned status-preserving milestone

The existing `RewardEvent.quest` and `RewardVariant.quest_status` fields define
two exclusive modes. A terminal settlement has a nonnull status on every variant;
each status must be terminal in the own quest, and its claim must atomically
transition that owner to that status. Existing delivery consumption remains
mandatory when declared.

A status-preserving milestone has an own quest owner and null status on every
variant. It has no `consumes_source`; a result claiming it cannot transition its
owner quest. Variants cannot mix these two modes. The existing one-time event
claim still prevents repeat or alternate-variant payment. An encounter cannot
own a quest event, and unowned events still require one actual encounter owner.
There is no implicit active-quest prerequisite or new quest transition. Any
prerequisite must follow the reviewed source contract.

## Confirmed encounter check

`EncounterCheck` inherits the ordinary SkillCheck fields and one-attempt policy.
Its discriminator is `kind: encounter_check`; its additional required field is
`failure_encounter`, naming one own encounter at the action's location.

The action must be a confirmed, positive-duration player action with neither
navigation nor mirroring. Every prerequisite alternative must require that
target to be unresolved. If the encounter declares an alert latch, every
alternative must also require that latch to be false. A dark location requires
carried light for the entire action duration. Skill/ability pairing, strict DC,
attempt identity and supported selected-hero policy remain unchanged.

Success has exactly one effect: peaceful resolution of that target. This invokes
the encounter's existing one-time peaceful resolution reward. Failure effects
are empty; messages may describe the source outcome. The actual typed runtime
consumer must record the attempt, charge the action duration, and then start
the declared encounter on failure. Ordinary SkillCheck results continue to
refuse combat starts. Ordinary explicit starts remain fixed, confirmed, local
player actions whose start is the sole result effect.

## Engine-owned encounter alert latch

`Encounter.alerted_flag` is optional and defaults to null. When present, it names
an own initially-false flag belonging to exactly one encounter. It cannot be a
greeting flag, and authored SetFlag effects cannot write it. Prerequisites may
read it. The actual encounter-start consumer sets it on a real start, including
ordinary explicit entry, a typed failed check or declared object noise.

The latch does not create an extra combatant, encounter, quest, reward, greeting
or authored start effect. Object noise uses the actual owned object's existing
container/noise binding; ordinary box locality restrictions remain in force.

## Static validation and integration boundary

From the repository root:

```powershell
uv run --project engine-backend --locked --group qa python scripts/adventure_candidates_v7.py schema --check
uv run --project engine-backend --locked --group qa python scripts/adventure_candidates_v7.py static-validate candidate.yaml
```

The static command validates the actual supplemented, reviewed text catalog. It
supports `--text-root`, `--input-freeze` and `--contract-freeze`. Frozen-input
checks read generation inputs only, require exact source membership and verify
their LF-normalized pins. Candidate and text files are not rewritten.

Successful output explicitly reports `runtime_enabled: false`,
`runtime_admission: not_performed` and `composition: not_performed`. Static
validation cannot certify actual dependency identity/version/site ownership,
installed operation handlers, transaction settlement, checkpoint/RNG behavior,
save restoration, battle victory, complete solvability or player acceptance.
Transitive imported sites require proof against the actual dependency at
composition, as in candidate5. The prerequisite solver is explicitly optimistic
about imported state, light, party level and eligible resources; typed check and
operation consequences contribute their actual monotone domains.

Integration must separately dispatch candidate7 through real composition,
install the encounter-check/time/failure and alert-start consumers, and prove
transaction rollback and restoration with actual runtime tests. Candidate7 reuses
the unchanged candidate6 hero-operation intent and settlement types. This
contract does not add a runtime admission API or an author-declared support flag.

## Rules attribution

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
