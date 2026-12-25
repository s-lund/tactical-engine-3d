# BM29a — exact botanical reference preparation

Coordinator implementation, separately reviewed by BM25q. This is a prepared
reference/overlay module, not completed BM29a arena, movement, Web or AI work.
Base is the reviewed combined documentation revision `eb41608b400b0425721d98942a060ccad8a86afc`;
its exact hosted Verify passed on attempt2 before publication.

Freshly read Awakened Plants / Awakened Tree p257, Giant Spider pp350–351 and
Creature Size and Space p16 in [rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf).
Pinned SHA-256: `cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`.
Source and stable identities follow [reviewed design](BOTANICAL_DESIGN.md).

[monsters_v6.py](../../../engine-backend/srd/monsters_v6.py) adds exact-name
resolution and new immutable block data beside the unchanged historical
registries. Its overlay sets real HP, attacks, typed defenses, skills and full
Large/Huge footprints on a validated fresh Unit. The two new kind literals and
actual arena registration are separate consumers. Unit probes use a generic
validated kind to test stat overlay; no substitute art or live creature is claimed.

Tree Common plus a distinct language is required explicitly at the call site;
Elvish is the botanical authoring choice. Spider's printed Perception +4,
Stealth +7 and passive 14 flow through the existing skill-bonus consumer. This
uses its existing proficiency representation, without inventing a class feature.
The new typed Web action records one seen target, DC13 Dexterity, recharge5–6,
and Restrained until the actual AC10/HP5 Fire-vulnerable, Poison/Psychic-immune
object is destroyed. Metadata alone does not implement those consumers.

Actual local checks: 17 focused tests passed, including typed damage defenses,
full occupied cells, real skill checks, exact-name refusal, language refusal
without mutation and preservation of the old Wight resolver. BM25q independently
read the pinned entries and ran the initial 16 checks from hash-verified copies.
Its source/code review accepted reference preparation and requested explicit
language/target semantics, now applied. Its final separate review accepted the
module and tests at hashes `bd01586f90f09fa03327f4c983cb59dea3f982c51837e7555f17088f3adb1ca4`
and `1d620d74be175eeb95ad44e9a3449f0561847440537b29898fc1305d9dddad12`.
Final local `uv run --project engine-backend --locked python scripts/verify.py`
passed: 1,844 backend tests passed, three skipped, plus maintained text/schema,
freeze, asset, capability, TypeScript, lint and frontend assertion checks.
The isolated log `tmp/blackmarsh-parallel/coordinator/registry-root-verify-final.log`
has SHA-256 `729a7400c282767a5f53dfd84606807f9a8a3472efad56d9d6c8c085c59228d5`.
No local browser/runtime/visual or earned-player acceptance is claimed for this
unused reference module. Combined documentation checks passed: six documents,
29 local links, three anchors and whitespace. Exact new-commit publication
remains pending and will be recorded in the coordinator ledger.
An initial root run was stopped before editing these refinements and is not
reported as passed.

Remaining integration: next-version candidate resolver; canonical shared block
dispatch; genuine arena kinds/footprints/reach/height; Bite rider and actual Web
action/recharge/objects/contact/aftermath; Spider Climb/Web Walker; real persistence,
AI and scene actions; asset and inspected visual/player checks. Required source
behavior cannot be certified by the prepared registry.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
