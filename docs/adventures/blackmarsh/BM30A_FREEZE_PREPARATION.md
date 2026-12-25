# BM30a — G2 input and validator freeze preparation

Prepared 3 October 2026 by `/root/g2_freeze` under the story-to-game workflow.
Independent preparation review and evaluation ownership: `/root`.
This step prepares immutable source/validator inputs. **G2 is not released**:
the coordinator still owns the independent evaluation freeze/review, release
decision, five fresh imports and evaluation. No candidate was generated here.

## Exact authority and reserved output

The full executable checkout starts at approved World
`3a5b6a222c1b0ada2df633291e43a6a5ebc124b7`, tree
`af70d2fefa557803af79dfb41f10f29b1ab7d596`.
Every inherited tracked file remains unchanged. The 34 executable pins supplement
that whole checkout; they are not a miniature copied backend.

Source selection comes only from the held `recommendations.md` and
`input-pin-audit.json`, preparation revision 1. The authored manuscript/catalog/
writing package is `1e64699d96c8023f2f014381254317421d9561a1`; G1 is
`41a100eceadcafa174fc2c26eadd388da831b315`. Guides/schema/procedure have the
approved per-file origins recorded in the frozen source metadata. This proves
imports of the reviewed authored 0814 adaptation, not automatic extraction of
the sparse original source or arbitrary settings.

New output is limited to these files and the uniquely named prompt/learning:

- [Generation inputs](imports/botanical-v1/generation-inputs.json): exactly 19
  stable source IDs, packet paths and actual UTF-8 LF hashes.
- [Validator contract](imports/botanical-v1/validator-contract.json): the actual
  whole executable commit/tree, exactly 34 executable UTF-8 rows and a separate
  raw binary PDF authority.
- [Procedure](imports/botanical-v1/procedure.json): five fresh `fork_turns:none`
  trials, their exact read/output scope, initial raw preservation before
  validation, the real CLI and code-level composition recipe, and retained-failure
  / newly versioned five-trial policy.
- [Frozen source metadata](imports/botanical-v1/packet/frozen-source-metadata.json)
  and the 19 mirrored source copies beneath `packet/`. These preserve approved
  Git blob bytes and original audit/catalog review records. A packet-local
  `.gitattributes` disables Git text conversion for this snapshot.
- [Prompt](../../../prompts/2026-10-03-blackmarsh-g2-freeze-preparation.md) and
  [learning](../../../learnings/2026-10-03-blackmarsh-g2-freeze-preparation.md).

No existing authored source, schema, runtime, historical freeze, registry,
service or frontend file is changed. No evaluation authority or digest is copied
into any generator-visible artifact.

## Byte and review preservation

The packet selects each approved Git blob's original bytes, without a newline
rewrite. Raw packet SHA256 equals approved blob-byte SHA256. The CLI digest is
SHA256 of UTF-8 after Python universal-newline decoding and UTF-8 re-encoding.
The candidate must use these actual LF hashes in `sources[].sha256_lf` and retain
all 19 exact source IDs/paths. Source paths point at the packet, not mutable main
authored files.

The held main-working-file raw hashes remain recorded as historical transport
metadata. In particular the reviewed catalog's main CRLF raw hash `f30f432f38df69b897909f896b63c4fa4b60fbf547da409b30ec18037a488f69`
is not substituted for its LF hash `615f67bfe9c1f9ae255a26d7de52423d191aa7674b74b7ae08eeed1a51968c57`.
The published packet catalog selects the exact approved LF Git blob.
All 194 original asset review status/digest/record entries and eight original
speaker profiles, including imported Ilvaren, are retained. The pinned
`load_catalog` accepts every original review fingerprint. None was refreshed.

The canonical `rules/SRD_CC_v5.2.pdf` is raw-pinned separately at SHA256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`,
5,953,304 bytes. It is not put in UTF-8 `generation_inputs` / `files` rows and
is not a supplied generator input. The approved G1 adaptation supplies this
import's mechanical declarations.

## Actual tool and path contract

Inspected `scripts/adventure_candidates.py::check_freeze`: rows resolve against
that executable repository's `ROOT`, regardless of the manifest's directory or
`--text-root`. Both manifests therefore name paths within the full World3a
checkout. `generation_only=True` checks generation/file rows without reading a
private evaluation entry; these new manifests contain no such entry.

The v6 CLI has only `schema` and `static-validate`. Its static success states
`runtime_enabled: false` and `runtime_admission: not_performed`. Composition is
the actual `composition_current.Package.of` and `composition_current.compose`
Python API with coordinator-pinned earlier packages in opening@1,
undercastle@3, lower-works@1 order. The preparation supplies a callable recipe,
not an invented `compose` CLI. Actual dependency artifacts are evaluator-only;
they must be recorded before the coordinator runs that recipe.

Fresh agents share filesystem/tools. The procedure records a prompt/read/write
allowlist and actual file/tool-access transcript, rather than claiming physical
capability isolation. Only the 19 source files and explicit task/procedure
metadata may enter each fresh context. It prohibits repository searches, outside
link reads, tests, validator sources, earlier outputs, sibling context and
evaluation feedback. Contaminated trials remain retained failures.

All five initial raw outputs must be preserved and hashed before parsing or
validation. Static errors and independent evaluation results never return to a
trial agent for repairs. A changed procedure gets new paths and five new trials;
the old freeze and rejected bytes stay unchanged.

## Preparation verification

Actually performed in this isolated full World3a checkout:

- Exact approved blob/object/byte/LF checks for all 19 input copies and 34 actual
  executable authorities; original audit data retained.
- Separate canonical PDF raw byte/hash check; no binary in the UTF-8 rows.
- Original catalog approval/fingerprint check: 194 assets, eight profiles.
- `uv run --project engine-backend --locked python scripts/adventure_candidates_v6.py --help`:
  only the supported `schema` and `static-validate` commands.
- `uv run --project engine-backend --locked python scripts/adventure_candidates_v6.py schema --check`:
  all three schema exports match typed models.
- Pinned `scripts/adventure_candidates.py check-freeze` accepts both exact
  manifest formats (19 source rows / 34 executable rows).
- Existing freezer format probes refuse duplicate paths, changed hashes, path
  escape and empty rows. These are freezer-format checks, not candidate
  acceptance checks.
- All six new document links resolve; the exact 27-file output allowlist and
  unchanged inherited tracked tree pass; `git diff --check` passes. Original
  source-snapshot links are preserved provenance and are not new read authority.

Local draft diff/link/hash/schema/freezer checks pass. `/root` independently
accepted this bounded preparation on 3 October 2026 after checking the actual
CLI/recipe, all 19 approved blobs, all 34 actual World pins, original catalog
approvals, both ROOT-based freezer manifests and the 27 staged raw files.
Its separate `g2-preparation-review-v1.json` has raw SHA256
`30578fc9db739d13013395f0a7f8d098c8d46f5e262f7fc9480523160d216da1`.
That preparation review does not release G2 or certify a generated candidate.
The four control artifacts and all 19 source copies stayed immutable after review.
Publication and exact-head hosted Verify evidence are returned
in the worker handoff; pending or earlier-commit CI cannot certify this step.
Documentation-only local checks do not substitute for the withheld evaluation
freeze, candidate/import runs, real composition, runtime admission, gameplay or
visual/player acceptance. Root verification is hosted on the exact pushed branch
commit; no frontend/service/map check is needed for this source-only preparation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
