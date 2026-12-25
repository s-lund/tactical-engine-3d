# Literal InputSource provenance in frozen authoring packets

Date: 16 October 2026. Documentation-only clarification.
Base: `14d22ca80be98f080a68d31d6a93bc0cda80a9d1`.

The ambiguity was the phrase "repository-relative POSIX path": a reader could
mistake an original authoring path or content-equivalent copy for a frozen
manifest path. The existing CLI already treats the literal path as provenance.
Its input-freeze comparison uses the exact set of `(source.path, source.sha256_lf)`
pairs and also checks the number of source rows. It does not compare source IDs
at that membership step. The released guide separately requires retaining IDs,
paths and digests, and evidence resolution requires a declared InputSource ID.

[Guidance revision 7](../docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v7.md)
retains the complete revision-6 guidance and adds a narrow provenance subsection:
keep the full frozen-packet prefix, preserve all triples/count, do not substitute
titles/original paths/basenames/cwd-relative paths/copies, keep equal basenames
distinct, and apply LF normalization only to digest input. Its assembly-manual
and assembly-checklist examples use invented non-adventure paths, IDs and digest
strings. Root `sources` is file metadata; `Evidence.source` resolves its ID;
gameplay `Document.source` resolves an own gameplay item source instead.

Technical basis reviewed without executing or importing backend code:

- [Existing revision 6](../docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v6.md),
  especially Source and text closure; unchanged field tables/examples remain in
  revision 7. Its baseline Git blob is `78ef68d194cb0e1d9c92821d3d097adbb11f7283`
  and its UTF-8/LF SHA-256 is
  `8d1d4294c5ba13500b36d63b06204771faf6f530f23a05b66f006c652b9b60c5`.
- [V8 CLI](../scripts/adventure_candidates_v8.py): exact path/digest set and row
  count comparison under the existing input-freeze option.
- [Freeze helper](../scripts/adventure_candidates.py): UTF-8 text digest and
  generation-input rows; file resolution does not rewrite submitted path strings.
- [InputSource/Evidence types](../engine-backend/adventure/candidate.py),
  [v8 schema](../docs/adventure-candidates/v8.schema.json), and
  [direct v8 checks](../engine-backend/adventure/candidate_v8_validation.py):
  strict properties, digest/ID format, evidence closure and relative POSIX path
  restrictions. The current Document/ItemSource shapes retain gameplay bindings.

Documentation checks compare the new guide against revision 6, require all
inherited tables and fenced examples to remain exact, compare relevant metadata
shapes to the exported schema and literal CLI code, resolve local Markdown links
against approved files or pinned Git object existence, inspect headings/anchors
and whitespace, and recheck all approved input hashes. Ignored audit receipts
are in `tmp/guidance-v7/` in the assigned worktree. No candidate validation or
runtime test was performed. Old guides, all four frozen controls, the schema,
validators and existing procedure remain unchanged. The existing 39 public text
inputs are neither added to nor re-released by this successor document.

Writer and separate editorial/contract-review pass: delegated Codex
botanical_guidance_v7, the same agent. Root's independent review remains pending.
This source-only documentation preparation supplies no candidate, composition,
source-fidelity, runtime, persistence, visual, earned-player or release acceptance.
