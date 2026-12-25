# BM01/BM02 source-foundation evidence

Historical checkpoint record. BM03 has since completed; its separate authoring
evidence and next task are in [BM03_VERIFICATION.md](BM03_VERIFICATION.md) and
[the campaign plan](PLAN.md). The statements below describe BM01/BM02 only.

Date: 26 September 2026. Base commit:
`0fe4b44245a83f54cd3df5e60b3a794fb2cb6b42`, plus the uncommitted source-foundation
changes in this working tree. No push or hosted CI run is claimed.

## Checks actually run

| Check | Result |
| --- | --- |
| Source intake and coverage regression tests | 10 passed; independent synthetic Markdown, RTF, PDF, malformed/unsupported input, stale/invalid/duplicate coverage, source/output protection |
| Blackmarsh extraction `--check --review` | Pass; eight original files and 143 anchored entries; warnings remain visible |
| Rendered source-coverage `--check` | Pass; 75 locales, 20 rumors, 11 establishments, 17 geographical features, 9 background sections and 11 principal faction entries |
| Canonical story-to-game skill validation | Pass |
| Root `scripts/verify.py` | Pass; 1,176 backend tests passed, 3 skipped; reviewed text, asset manifests/mappings/decoding, fixture/import/capability inventories, source evidence, agent adapters, fresh Next route types, strict TypeScript, zero-warning lint and frontend assertions |
| Git source filters | Pass; all eight original files hash identically with/without Git filtering; generated intake files require LF |
| Diff/links review | Checked after final documentation updates |

Full local Verify output: `tmp/blackmarsh-source-verify.log` (gitignored scratch).
The small Git-attribute/documentation follow-up was checked separately after
the suite; no runtime code changed after the passing suite.

Reproduction uses the locked development dependencies:

```powershell
uv run --project engine-backend --locked python -m pytest engine-backend/tests/test_source_intake.py engine-backend/tests/test_source_review.py -q
uv run --project engine-backend --locked python scripts/intake_source.py story/Blackmarsh --output docs/adventures/blackmarsh/intake --check --review docs/adventures/blackmarsh/coverage.json
uv run --project engine-backend --locked python scripts/render_source_review.py docs/adventures/blackmarsh --check
uv run --project engine-backend --locked python scripts/verify.py
```

This host required `--cache-dir tmp/uv-cache` and sandbox escalation for the uv
interpreter launch. These are local execution details, not runtime requirements.
No application backend/frontend processes were started or changed for this stage.

## What the result does not prove

Source summaries and precedence decisions were reviewed by the same Codex agent
that performed extraction. The tests certify deterministic evidence handling,
not semantic interpretation. The original maps were visually inspected; there
is no automated terrain extraction or new generated map.

No five-run source-only import, adventure IR, rules conversion, campaign runtime,
player-facing text change, new image asset, browser playthrough or full Blackmarsh
acceptance was performed. These remain BM03–BM09. Existing backend/UI behavior
was unchanged, so no new player-visible screenshot journey was applicable.

The entire campaign remains larger than this checkpoint and will go beyond
level four. BM03 is the next executable task in the integration plan.
