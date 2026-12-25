# BM25q — preservation and preparation evidence

Date: 2 October 2026. Owner: BM25q Codex worker. Base:
`810f991f981831af879e77e3f38ea51b57c7561c`; branch
`codex/blackmarsh-bm25q`. Independent coordinator review completed 2 October 2026;
branch publication is pending at authorship. No runtime, UI, visualizer or
source-only generation change.

## Scope

Prepared [acceptance obligations](BM25_ACCEPTANCE.md) against BM24/BM23 evidence,
the pinned SRD PDF, current resource/manual-save consumers and genuine legacy
inputs. Authored [provenance](evidence/bm25q-provenance.json) and the
[reproduction prompt](../../../prompts/2026-10-02-blackmarsh-bm25q.md).
G0/G1 remain pending reviewed releases; no botanical expected-value oracle,
new runtime implementation, tracked QA helper or gameplay test was created.

All commands used the assigned checkout:
`C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/bm25q`.
The retained source was read-only:
`C:/Users/big10/projects/tactical-engine/tmp/bm23-accepted-data`.
The complete preserved copy is local/gitignored:
`tmp/bm25q/retained-bm23`; its 16 files are read-only.
PowerShell copied bytes and recorded source-before/copy/source-after SHA-256
and byte sizes. Subsequent inventories rechecked source hashes against the
manifest. No source SQLite connection, source write or service launch occurred.

## Actual checks

- Complete file inventory: two SQLite files, four character JSON, eight party
  JSON and two legacy save JSON; all 16 copy hashes equal the unchanged source.
- Copied SQLite queried only via `mode=ro&immutable=1`; both
  `PRAGMA integrity_check` results are `ok`; 12 campaign rows and four named saves.
- Content assertions distinguish named revision 1044/clock 106,666 from primary
  revision 1053/clock 106,747, with matching 499 gp, 2,775 XP each, L4 quartet,
  36/34/31/31 full HP, zero drain and exact three-package pins. Source snapshot/RNG,
  record/unit hashes, personal gear and resources are recorded.
- Named-save event inventory: all four exploration sources have zero replay
  events; no old combat replay compatibility is inferred.
- Genuine BM08 Mill/Hollowbeck save locations/clocks/L1 party snapshots inspected;
  tracked BM10/BM11/BM15 compatibility fixture identities/hashes inventoried.
- Pinned `rules/SRD_CC_v5.2.pdf` freshly extracted with `pypdf` through
  `uv run --project engine-backend --locked python`; named advancement/class/spell
  entries read. Extraction and copy-only inventory scripts live in gitignored
  `tmp/bm25q/`, not shipped gameplay.
- Root/public rich asset indexes compare equal as JSON; 61 selected metadata
  entries have existing source/public files with matching hashes. No fresh pixel,
  screenshot or in-map acceptance is claimed.
- Local documentation checker: 24 local links and three heading anchors passed;
  no trailing whitespace; provenance counts/identities/UTF-8 titles/asset
  source-public hashes passed. Staged `git diff --check` passed.

The first non-escalated uv run could not access the installed user runtime/cache.
The authorized `uv run` then created an isolated ignored worker virtualenv;
no tracked dependency/lock changes or source-data mutations occurred.

## Review and publication

Coordinator `/root` independently reviewed the documents/provenance and approved
preparation after two edits: objective-XP majority is BM25b's design proposal for
G1 review, and Sear ordinary-UI evidence is explicitly separate from earned
botanical annex evidence unless a reviewed undead opportunity exists. Both
edits were applied; the post-report annex proposal remains pending G1.

Only the four allowlisted artifacts are committed. Exact worker commit, GitHub
Actions Verify run and conclusion are supplied in the publication handoff and
coordinator execution ledger. Publication checks must pass for the exact pushed
SHA and the worker base before this preparation is released as completed.
No prior commit's CI certifies this preparation; gameplay gates remain pending.

## Remaining integration needs

Release reviewed G0/G1 and final source/reward/interface values; finalize and
withhold independent oracle from fresh-context generation. BM26a must implement
and verify new resources/schema/defaults, event-bound replay refusal/migration,
death-time persistence and effect/held-item continuity. Later owners must run
real-engine C5/world checks, frozen runtime acceptance, sole-owner visual checks,
ordinary earned L5 journeys, true restart/named load and affected legacy paths.
No G2–G5 gate is closed by this preparation.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
