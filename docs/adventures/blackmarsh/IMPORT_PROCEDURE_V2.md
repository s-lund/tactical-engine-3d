# BM04 generation/evaluation procedure, revision 2

Frozen for the second five-run trial on 26 September 2026. Candidate schema
version 1 and the BM03 content/oracle remain unchanged. The procedure freeze
and generation packet live under `imports/v2/`; execution status is recorded
outside this immutable procedure. Original instructions and outputs stay retained.

## Generator packet

Supply exactly these seven files in five fresh contexts:

1. `docs/adventures/blackmarsh/OPENING.md`
2. `docs/adventures/blackmarsh/CONTRACTS.md`
3. `content/text/blackmarsh_opening.yaml`
4. `docs/adventure-candidates/v1.schema.json`
5. `docs/adventure-candidates.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. This procedure.

The first three must match the existing BM03 input freeze. Schema and semantic
validator dependencies must match the original candidate-contract freeze.
Record the new guide/procedure hashes in a new freeze and packet manifest;
never rewrite the old manifest to conceal a revision.

Generator instruction: Produce one complete `adventure-candidate` v1 YAML for
the adapted opening. Use only the supplied packet and its digests. Follow the
schema plus the slot kinds, reference domains, callback ownership and
presentation rules in the authoring guide. Declare the three content inputs in
`sources`; every identified entity needs source/anchor/derivation evidence.
Preserve the source's graph, state changes, independent quests, alternatives,
timing, checks, rewards and revisit behavior. Use reviewed text references,
typed effects and pending art requests. Report requirements that cannot be
represented separately; do not invent fields, display prose or runtime support.

No generator may read the oracle, implementation, tests, prior candidates,
evaluations, a golden or parent conversation. Packet links are provenance, not
permission to follow them. No validator feedback or evaluator corrections are
fed into a retained generation. Each writes only its own candidate and report.
Record actual available model/settings and fresh-context isolation; shared
filesystem access is not OS isolation. Use only authorized agent/model settings.

## Retention and independent evaluation

Retain prompts, packet hashes, launch metadata, raw output and generation report
before evaluation. Hash raw candidates and never repair them in place. Record
CLI output against the unchanged content/validator freezes and new procedure
freeze. The evaluator alone reads the unchanged 22-case oracle and maps every
case, inventory, edge and fixed value to exact candidate paths.

Review source fidelity independently of CLI validity, including partial report
followed by supplies delivery, failed checks/manual alternatives, free reread,
state-dependent prose, physical source ownership and shared encounter rewards.
Separate authored policies from unimplemented runtime, save and visual behavior.
The existing conservative prerequisite filter is not a full solvability proof.

All five must pass. Preserve every failure; another substantive procedure/schema
revision requires another independent set. Never combine passing runs from
different procedures into a five-run pass. Acceptance covers this reviewed
adaptation only, not raw Blackmarsh conversion or a playable campaign.
