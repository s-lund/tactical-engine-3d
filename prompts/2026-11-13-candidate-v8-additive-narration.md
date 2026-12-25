# Candidate8 additive narration guidance prompt

Prepare a concise generic guide explaining that the first matching description
variant replaces the scalar base, while additional state-dependent narration
belongs in separately eligible ordinary Scene paragraphs. Preserve
source-required bases and complete warning predicates. Explain owned and
imported description scope, approved text contexts and duplicate paragraph
handling. Use typed, schema-valid fictional examples containing only references.

Ground the guide in the story-to-game skill and rules, public Candidate8 types
and schema, released approved text contexts, and the actual
`DistrictSession.description` and `_view` consumers. Keep the guide generic.
Prepare the guide in an isolated branch from
`9ceb82bc99dd570ef63a26f28c1487a202df027d` and send it for Root review before
publication. Packet release and new generation require separate reviewed work.

Writer and initial contract/editorial rereads were delegated Codex
`botanical_span_art_runtime`. Root reviewed consumer compatibility on
13 November 2026 and authorized the reviewed guide's commit and push.

Extract both YAML blocks from the
[guide](../docs/adventure-candidates/authoring-guide-candidate-v8-additive-narration.md)
with `yaml.safe_load`, validate them respectively with Candidate8 `Display`
and `Scene`, and verify typed JSON roundtrips. Resolve relative Markdown links
against each document's directory and run `git diff --check`. The original
example checks and `scripts/adventure_candidates_v8.py schema --check`
passed on 11 November 2026. Repeat the document checks after the review
attribution update. Hosted Actions remain waived by the user's instruction.
