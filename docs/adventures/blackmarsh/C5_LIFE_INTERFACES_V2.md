# G0-L v2 — checked revival body and death provenance

Coordinator additive interface release, 3 October 2026. The other Life signatures
in [the shared interfaces](C5_L5_INTERFACES.md#slot-material-time-and-spell-hooks)
remain unchanged. This records the separately reviewed pure helper contract,
not completed catalog, corpse, material, consent or earned-player consumers.

`revivify_reason(caster: Unit, target: Unit, *, now_round: int,
personal_diamond: bool, willing: bool, body_eligible: bool) -> str | None`

The server's actual corpse consumer supplies strict checked body eligibility;
unknown eligibility refuses before spending. A body must be adequate for life.
Missing nonessential parts are not restored and do not automatically make it
ineligible. Neither a client bool nor absent metadata establishes that fact.
This contract adds no durable Unit field to the closed schema-five migration.

Only known `combat` or `hp_max_zero` death provenance and a known nonnegative
timestamp at most ten campaign rounds old can pass. Unknown cause, even with a
recent timestamp, absent/future timing, old age and a current maximum of zero
refuse. Personal material means the caster's accessible physical diamond worth
at least 300 GP; consent is specific to this caster/body/attempt. Shared consumers
still prove touch geometry, actual Action/paid slot and one atomic return.

Source: Dead p180 and Revivify p159 in [SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf).
The existing engine represents neither Exhaustion levels nor attunements; their
Dead-section revival rules remain disclosed gaps, rather than invented fields.
The helper preserves every represented unrelated condition, reduced maximum,
Prone and dropped equipment. Exactly one HP is returned without a Disciple bonus.

BM25q authored the pinned two-file helper packet; the coordinator separately read
the source, code, tests and integration requests and independently verified all
79 tests in 0.95s against the actual integrated foundation. Module SHA-256:
`13050837175d4a27e797e761790d0fa76e6cb172dca01c34c1a64f3a171f91e9`;
test SHA-256:
`1b17113da916a02c98fde391c24c7edfeba0ed908c0075a65d45b552905df539`.
The final worker publication must carry this reviewed v2 release and report its
own exact commit, local checks, hosted Verify and remaining shared consumers.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
