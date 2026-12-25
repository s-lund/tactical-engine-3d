# Candidate8 botanical procedure-v5 guidance

This additive guide applies with the unchanged [Candidate8 contract](authoring-guide-candidate-v8.md),
[exported schema](v8.schema.json), botanical manuscript, G1 contracts and approved
authoring sources through [revision 7](../adventures/blackmarsh/BOTANICAL_AUTHORING_V7.md).
It introduces no type, schema default, operation, reward, clock or runtime grant.
The complete source packet and independently frozen expectations must be reviewed
before a new five-context generation set is released.

## Complete inherited fields

Read each applicable schema definition and its `required` array, including inherited
types. Required fields do not become optional because a later guide focuses on a
different feature. Preserve exact scalar types and explicit nullable values.

Every encounter combatant declares its own actor, creature, grid x/y origin,
`facing` and recoverable gear. The eight botanical initial `facing` values are
explicitly authored as `S` in Source-v7. Read that source's complete actor table
for the exact identities, existing origins and footprints. Initial facing does
not rotate with the camera or reset a retained actor after movement or loading.

Every supplied TextRef is a mapping containing `text_id`, including non-null
`Action.confirmation` values. A confirmation string containing an asset ID is
not a TextRef. Use only an approved asset whose kind and source context fit the
consuming field. Neither visible prose nor a schema default supplies missing
mechanics or an unreviewed name.

## Real location descriptions

The unchanged description model selects the first matching `variants` entry,
otherwise its `fallback`. Each variant contains `when` and `text`; fallback is
a TextRef. These are read-only presentation values and contain no effects.

Source-v7 supplies three approved actor-independent narration assets:

| Own location | Neutral physical fallback |
| --- | --- |
| `loc.bmb.glasshouse` | `bmb.glasshouse.neutral` |
| `loc.bmb.court` | `bmb.court.neutral` |
| `loc.bmb.annex` | `bmb.annex.neutral` |

Preserve the original state-specific paragraphs as guarded variants wherever
their actual source conditions are met. An unresolved encounter alone does not
establish a living, present, eligible guardian. Speaking, watching or holding an
approach requires the source's actual actor eligibility. Peaceful agreement,
combat resolution, completed isolation, inspection and repair require their
actual retained method or stage. Resolve the complete claim in a paragraph,
including its light, admission, actor and stage context. The existing Candidate8
actor, witness, encounter and recursive All/Any predicates express their declared
meaning; they do not create another quiet sight rule or revive an actor.

Use the neutral physical paragraph when no truthful dynamic variant matches.
Those neutral assets remain valid after dead, unconscious or departed guardians
and across the legitimate stages specified by Source-v7. They do not grant access,
complete a check or action, teach the research method, resolve an encounter or
award a reward. The annex description remains behind actual annex admission and
entry. A fallback is not permission to show annex prose on a core map or offer.

## Catalog membership and source fidelity

Keep `text_catalog: blackmarsh_botanical`. The existing additive text consumer
loads supplements by filename stem under `content/text/supplements/`, and each
supplement has the same base catalog identity. Preserve the existing authoring-v3
and authoring-v4 memberships; add `blackmarsh_botanical_neutral` through the
candidate's `text_supplements` list. The approved merge has 206 assets and the same
eight profiles. Do not replace the base catalog, copy its assets into a new
identity, change narrator profiles or reuse historical standalone fingerprints.

Treat Source-v7 as an additive source alongside every earlier source. Its facing
table and neutral prose do not replace the original geometry, party arrival,
actors, guarded paragraphs, operations, ledgers, light, once-only inspection,
routes, outcomes, dependencies, reward claims or four BM24 decisions. Every source
membership row in the new packet belongs in Candidate.sources with its exact
approved ID/path/LF digest. The canonical PDF is a separately pinned binary
reference and never an LF text source row.

## Five fresh initial outputs

Follow the [canonical five-run procedure](../../.agents/skills/story-to-game/parser.md#five-run-agent-not-ci).
All five new initial candidates must pass their unchanged checks and independent
source comparison. A successful subset cannot rescue a failed set. Keep every
previous raw artifact and result immutable. Produce each new candidate/report
once from its frozen public sources, without prior candidates, private
expectations, evaluator feedback, executable code or repair passes. Preserve all
initial raw outputs and actual access transcripts before evaluating any of them.

Static shape/text validity, actual dependency composition, source fidelity,
runtime/persistence, inspected pixels and earned-player acceptance remain
separate gates. This guide alone releases none of those gates. Automatic
repository/environment instructions and transcript visibility limits must be
reported honestly; a procedural read allowlist is not capability isolation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
