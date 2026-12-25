# Shared agent tooling

The project owns its instructions and workflows independently of the editor used
to run them. Edit the canonical sources directly:

```text
AGENTS.md                     Lean root instructions, legal red lines, and workflow router
engine-backend/AGENTS.md      Scoped backend architecture, SRD citation, and pytest guidance
map-visualizer/AGENTS.md      Next.js managed block + scoped frontend invariants pointer
docs/visualizer-invariants.md Locked billboard, ground-picking, overlay, and portrait specs
docs/deployment-contract.md   Locked 3x3 hero deployment zone and formation contract
.agents/
  rules/*.md                  Concise workflow trigger rules (ordinary Markdown)
  skills/<name>/SKILL.md      Full skill pipelines
  skills/<name>/scripts/      Skill-specific executable helpers
config/mcp.json               Shared MCP server definitions
scripts/sync_agent_config.py  Client adapter generation and drift check
scripts/check_invariants.py   Hard-coded legal, boundary, and repo-hygiene checks
```

`rules/` remains the game rules and licensed SRD source directory. It is separate
from agent workflow rules. Application code stays in `engine-backend/` and
`map-visualizer/`.

## Client setup

Use `AGENTS.md` as the project entrypoint (with scoped `engine-backend/AGENTS.md`
and `map-visualizer/AGENTS.md` loaded when working inside those directories).
Clients with skill discovery load `.agents/skills/`; otherwise open the skill
named by `AGENTS.md` explicitly. Read the applicable `.agents/rules/*.md` file
before running that workflow.

`config/mcp.json` is the repository's shared server definition, not a claim that
every client automatically reads this path or accepts the same JSON schema.
Register those commands in your client's MCP settings. Relative paths and `cwd`
are relative to the repository root. For a client without `cwd` support, launch
the tactical server from the repository root with
`uv run --project mcp-skills python mcp-skills/server.py`, or use absolute paths
for both the project and script. Keep credentials and machine-specific overrides
in local client settings, outside shared configuration.

The repository retains small compatibility adapters where clients still need them:

- `.cursor/mcp.json`: generated copy of `config/mcp.json`.
- `.mcp.json`: generated Claude Code project MCP servers. Claude Code has no
  `cwd` key, so `tactical_skills` launches from the repository root with
  `uv run --project mcp-skills python mcp-skills/server.py`. Approve the project
  servers when Claude Code asks; they take effect in a new session.
- `.cursor/rules/project.mdc`: generated pointer to `AGENTS.md` and
  `.agents/rules/*.md`. Keep `.agents/rules/*.md` concise because this Cursor
  adapter uses `alwaysApply: true`; detailed specs belong in `docs/`.

`CLAUDE.md` and `map-visualizer/CLAUDE.md` pointer shims are retired: Claude Code
natively falls back to `AGENTS.md` (and nested subdirectory `AGENTS.md` files)
when no `CLAUDE.md` is present, and Next.js's `generate-agent-files.js` skips
recreating `map-visualizer/CLAUDE.md` while `map-visualizer/AGENTS.md` hosts the
`<!-- BEGIN/END:nextjs-agent-rules -->` block.

These adapters contain no independent workflow policy. Skills are never copied
into client directories. No symlinks or Windows junctions are required.

## Validation

From the repository root:

```sh
uv run --project engine-backend --locked python scripts/sync_agent_config.py
uv run --project engine-backend --locked python scripts/sync_agent_config.py --write
uv run --project engine-backend --locked python scripts/check_invariants.py
```

The default sync command checks drift and flags retired `CLAUDE.md` shims or
unexpected adapter files without deleting them automatically; `--write`
regenerates the known adapters. Root `scripts/verify.py` runs both checks under
the `catalogs` scope. `scripts/sync_skills.py` remains a compatibility command
for old automation, but only runs adapter verification and never copies skills.

Before the vendor-neutral migration, `.cursor/skills/` was canonical and
`.agents/skills/` was a mirror. Maintained scripts, tests, and active agent
instructions must use `.agents/skills/` (enforced by `scripts/check_invariants.py`).
Dated `learnings/`, `prompts/`, and archived plan documents retain historical
paths; translate `.cursor/skills/` to `.agents/skills/` when replaying an old
command.
