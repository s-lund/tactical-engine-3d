# Story to game (mandatory)

After any request to turn a story, script, tabletop module, or adventure PDF into a playable game, or after a new file lands in `story/`:

1. Follow `.agents/skills/story-to-game/SKILL.md`. If Part 2 / golden YAML exists, load it. Else ingest Part 1. Do not improvise at runtime.
2. Resolve every `srd_ref` against the PDF named in `rules/README.md` (today `rules/SRD_CC_v5.2.1.pdf`) or fail loudly. Do not substitute monsters from memory.
3. Register the adventure in the backend catalog so it appears next to existing scenarios. Visualizer paints `GET /meta/scenarios` / `GET /game/adventures` only.
4. Grid-visible art: `.agents/skills/asset-creation/SKILL.md`. Spells and item abilities: `.agents/skills/ability-creation/SKILL.md`.
   New/changed player-facing prose: `.agents/skills/text-authoring/SKILL.md`; brief, dedicated writing pass, review and catalog validation before playable registration.
5. Visual checks: `.agents/skills/visualizer-playwright/SKILL.md` (Playwright MCP server `playwright` only).
