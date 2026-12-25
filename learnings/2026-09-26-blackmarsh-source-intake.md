# Blackmarsh exposed a missing boundary before adventure IR

The first real campaign intake contained an RTF manuscript, an older PDF booklet,
image-only maps and supplemental neighboring-region notes. The existing
`extract_part.py` understands only fixture PART headings. The story-to-game skill
described ordinary sources, but offered no reproducible extraction inventory or
coverage-reference check. A setting also requires reviewed adventure design before
it can become executable IR; a parser cannot honestly extract missing interiors.

Added offline `source_intake.py`, `source_review.py` and root CLI helpers. They
record source hashes, tool versions, page/line spans, text digests and reader
diagnostics. An authored coverage ledger retains whole-setting requirements while
separating the opening district from later work. Root verification checks its
reproduction and references; it does not certify semantic fidelity or gameplay.

Two extraction defects were found while using the tool:

- Decoding raw RTF bytes as Latin-1 preserves bytes but corrupts literal Windows
  punctuation. Respect `ansicpg` for raw bytes as well as escaped characters.
  A regression combines a literal smart apostrophe, an escaped accent, Unicode
  and a table row. This is independent synthetic input, not a Blackmarsh regex.
- A PDF map page may yield only its page number. Nonempty text is not proof of
  coverage. Flag sparse/empty pages and retain visual review for every PDF/RTF;
  record reader repair warnings instead of losing them in terminal output.

Cross-platform evidence also needs explicit Git attributes: this checkout uses
`core.autocrlf=true`. Preserve the supplied Blackmarsh source bytes with scoped
`-text` and force generated intake to LF. Without that, a Windows/Linux checkout
could invalidate source/excerpt hashes even when no author changed content.

Source/interpretation findings: the RTF corrects Gamla's coordinate and several
PDF cross-references, but still contains inconsistent Kinkaris descriptions,
chronology and a Lake King self-reference. Preserve original sources; record
canonical aliases, decisions and unresolved adaptations separately. Treat false
rumors as beliefs. Maps have five-mile regional and forty-foot town scales;
neither is a combat grid. No terrain extraction or generated map art is claimed.

The user explicitly confirmed that the full campaign goes beyond level four.
Store that in both the campaign record and C5 in root PLAN.md, so a later agent
does not mistake current engine limits for intended campaign scope.

The skill's new `settings.md` routes sandbox/mixed-source/staged work without
adding Blackmarsh-specific lore or mandatory counts to ordinary adventure intake.
No runtime story-ID branch, scenario entry or new combat mechanic was added.

Actual reviewer: Codex primary agent, also the extractor implementer. Ten focused
tests passed before root verification. Full verification evidence belongs to
the campaign delivery record. No independent five-run import is claimed.
