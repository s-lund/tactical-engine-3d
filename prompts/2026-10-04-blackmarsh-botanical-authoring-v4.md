# Blackmarsh botanical v4 source preparation prompts

4 October 2026. Responsible author: Codex worker
`/root/botanical_import_v3_01`; independent source/editorial reviewer:
coordinator `/root`. This record preserves the core instructions and actual
decisions for the completed source step. It is an ordinary reproducibility
record, not a substitute for a complete immutable task transcript or a new
candidate-generation prompt.

Assigned checkout: `tmp/blackmarsh-parallel/botanical-authoring-v4`, branch
`codex/blackmarsh-botanical-authoring-v4`, preparation base
`b28da23df59b47ee17c99ff874d20b2a26378866`. The initial four-file source commit
is **`bfe365db9c9f71ddd1c25481420275e75b08b88a`**, pushed and confirmed on that
branch. This follow-up adds reproducibility documentation only; those four
approved files are preserved exactly.

## Source-step instructions

Root assigned a new independent source-authoring step after the worker's
earlier import generation was permanently closed. The instruction was to
read the approved botanical manuscript, contracts, revision-3 mapping and
original/additive catalogs; read the actual accepted primary, undercastle@3
and lower-works@1 dependencies and their ownership resolver; then prepare only
new v4 source, public dependency surface, one-label supplement and writing
record. Private expectations, rejected outputs, evaluations, readiness audits,
fresh generator inputs and root scratch were excluded. The worker was and
remains ineligible for fresh candidate generation.

Core excerpts from the source-authoring instruction were:

> Create ONE reviewed truthful noun label bmb.name.cabinet (suggestion
> 'Herbarium cabinet', never an action label; valid locked/open/destroyed/
> contents-taken states, no hidden-loot disclosure) in additive supplement,
> retain all previous assets/profiles byte-identical.

> Derive precise read-only public dependency surface JSON with source package
> versions and Git/LF pins/owner rows from actual accepted packages, not a
> golden botanical candidate.

The technical guidance to preserve was explicit: required non-null
`Message.when`, unconditional `{op: always}`, required non-null
`Container.name/lock/force`, required `Force.method/adaptation`, strict integer
source durations, outer hero-operation duration0, disjoint transition
`from_states`/`to_state`, and separate first/later pickup behavior. It did not
authorize new actions, flags, rewards, deadlines or geometry.

## Actual decisions and provenance

| Subject | Actual authority and result |
| --- | --- |
| Optional cache clock | User chose first eligible lit inspection10 rounds/1 minute; existing DC14, persistent once-only result and no retry remain. |
| Cabinet association | Separate reviewed source mapping, approved by Root: `cache.bmb.herbarium_choice` is inside the same actually opened `container.bmb.herbarium_cabinet`; equipment collection is independent of its atomic two-potion contents. This association is not attributed to the user's duration answer. |
| Object noun | One new `label`, `bmb.name.cabinet`, exact text **Herbarium cabinet**; context covers locked, open, damaged, destroyed and contents-taken states without action, intactness or hidden-content claims. |
| Site owner | Actual accepted opening@1 declares `site.bm.castle`; importing it does not transfer ownership. |
| Gate/commissioner owners | Actual accepted undercastle@3 declares `loc.bmu.gate` at `site.bm.castle` and `actor.bmu.ilvaren` at that gate. Existing gate label/profile/choices remain authoritative. |
| Lower-works precedent | Actual accepted lower-works@1 extends undercastle@3 with `sites: [site.bm.undercastle]`; the imported gate's `site.bm.castle` is absent from that list and supplied transitively through undercastle's opening import. It is not an accepted empty site list. |
| First method read | User resolved the held scope: first timed read wherever the actual ledger is carried at any quiet location,10 rounds with sufficient actual owned light throughout. After delivery that ledger cannot supply first learning; a learned fact remains known. |

Root's ownership correction explicitly required preserving the exact accepted
lower-works extension and distinguishing it from a future gate-only attachment
with an empty site list, which would still require actual composition proof.
The public surface records the accepted sources and owners; it does not supply
botanical extension YAML.

The first carried-learning decision was relayed by Root from the user's answer:

> allow the first timed research-method read wherever the ledger is carried at
> any quiet location, 10 rounds with sufficient actual owned light throughout.
> Once delivered, no first learning from that ledger; learned fact remains known.

The author updated the held section to precisely that scope. First pickup,
explicit timed learning and generic portable document rendering remain distinct.
No second copy, teaching action, replacement source, extra reward or re-read XP
was added. Root independently approved the final source and writing scope before
publication.

## Writing and review evidence

The same worker performed the dedicated one-label writing pass and subsequent
continuity pass. Root performed the separate source/editorial review; no
independent second writing model is claimed. The exposed system identity was
Codex based on GPT-6; exact model variant and generation settings were
unavailable. Approval fields were applied only after Root approved the exact
label/context/source/mapping and its actual canonical digest:
`4499d329279ca4bc911b7c3885c8eb07c7140905170cd3b734cb9278809300ef`.

The completed [source mapping](../docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V4.md),
[public dependency surface](../docs/adventures/blackmarsh/botanical-dependency-surface-v4.json),
[one-asset supplement](../content/text/supplements/blackmarsh_botanical_authoring_v4.yaml)
and [writing record](../docs/writing/blackmarsh-botanical-authoring-v4.md)
carry the approved details. The [source-authority learning](../learnings/2026-10-04-blackmarsh-botanical-source-authority-v4.md)
records the practical boundary found during preparation.

## Execution and preserved publication

Dependencies were installed with `uv sync --frozen` in the assigned checkout's
`engine-backend`, with checkout-local `UV_CACHE_DIR` and
`UV_PYTHON_INSTALL_DIR` under `tmp/botanical-authoring-v4/`. Subsequent source
inspection used `engine-backend/.venv/Scripts/python.exe -X utf8`. The actual
registered three-package loader/resolver supplied dependency fingerprints and
ownership; no new botanical candidate was loaded or generated.

Checks passed for the approved 194-asset/eight-profile base catalog, eight v3
messages and one v4 label:203 additive assets with previous assets/profiles/
fingerprints preserved. All19 source/dependency/registry/resolver raw/LF/Git
pins and all13 original new-document links passed. Scoped staged whitespace
and working/index/committed byte comparisons passed. Only the four approved
files were committed, with command-scoped `core.autocrlf=false`; the branch was
pushed without a PR or upstream tracking change and its exact remote SHA was
confirmed.

| Approved initial file | Bytes | Raw/LF SHA-256 |
| --- | ---: | --- |
| `BOTANICAL_AUTHORING_V4.md` |13,965| `a2b0928bdc3223b41dc3c059f35bdb1eaa6da841b2553b5f93cddf635aeeed11` |
| `botanical-dependency-surface-v4.json` |17,007| `9e1d91e54ded1d40e2fc82e52e0b58411918d5c131990072dfe54d5411f06a5b` |
| `blackmarsh_botanical_authoring_v4.yaml` |1,279| `a9d4de5ddc6399f015b9526c7ddd52e8526de61664d160919e82ca090bbb17c3` |
| `blackmarsh-botanical-authoring-v4.md` |8,398| `ca44be0f605dac0730d9a7f49474ed640ee415d0987a192cdb45a36933319ac7` |

Ignored working evidence is retained under `tmp/botanical-authoring-v4/`.
The initial CP1252 console print failed on a Unicode arrow during a catalog
read; UTF-8 output completed the read without changing any source bytes.
No heavy verifier was required for this source/docs-only step. Hosted Actions
lookup/wait/rerun was explicitly waived by the user with Verify disabled;
hosted evidence is intentionally absent. These source checks do not certify
candidate acceptance, botanical runtime/visual/player readiness or integration
into Main, which Root schedules after its separately owned combined verification.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
