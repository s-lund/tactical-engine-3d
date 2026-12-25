# Vendor-neutral agent layout

The old layout made `.cursor/skills/` authoritative while `.agents/skills/`
duplicated every helper and instruction. Runtime tooling and tests also imported
helpers through Cursor paths. A folder rename alone would leave broken callers
and a synchronization script capable of restoring the old structure.

Verified that both copies matched before removing tracked Cursor skill files.
`.agents/skills/` is now canonical, workflow rules are plain Markdown under
`.agents/rules/`, and MCP definitions live in `config/mcp.json`. Updated maintained
callers and replaced mirror synchronization with adapter validation. Adapter
tests check drift, regeneration, preservation of local files, and failure when
canonical sources are missing. See `docs/agent-tooling.md` for migration details.

Verification: root `scripts/verify.py` passed (1,141 backend tests, 3 skipped;
asset validation/decoding, inventories, adapter check, frontend types, lint and
assertions). All four skill entrypoints passed the skill validator in UTF-8 mode;
four asset-helper unittests passed in the MCP environment. The relocated HUD
screenshot helper's CLI loaded successfully. No player-visible behavior changed,
so no browser journey or visual acceptance was required. No push was made;
hosted CI evidence is unavailable for these local changes.
