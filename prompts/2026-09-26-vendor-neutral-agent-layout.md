# Vendor-neutral agent layout

User request: reorganize the project so its rules and skills no longer depend on
the Cursor-specific folder structure.

Consolidate identical skills under `.agents/skills/`, move workflow rules into
ordinary Markdown under `.agents/rules/`, and put shared MCP definitions under
`config/`. Preserve existing clients through generated thin adapters. Update
maintained callers and tests, keep dated historical records, and verify locally.
