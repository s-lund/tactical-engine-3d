# Ability creation (mandatory)

After any request to add a spell, cantrip, class feature, heal, cure, area/cloud/cone/line effect, or item ability:

1. Follow `.agents/skills/ability-creation/SKILL.md`. **Open the PDF named in `rules/README.md`** (today `rules/SRD_CC_v5.2.1.pdf`) and read the named entry. Fill the contract in that skill’s `reference.md` (n/a + why, never skip; each row sourced `pdf` / `user` / `common-sense` / `web`).
2. Do not implement from model memory, wiki, or a newer SRD than the pin. PDF-silent gaps: user, then common sense, then web (presentation only). Do not implement without the contract, missing primitives this ability needs, a dedicated HUD icon, pytest, and a Playwright visual check.
3. Backend owns targeting lists, playback, enabled/reason, and icon key. Do not invent frontend-only game state. Do not fake a save as d20 vs AC.
4. Name the in-game thing **ability** (`id` + `label`). HUD group for non-weapon abilities is `spell` (heading “Spells / Abilities”). Out of scope: SRD skill proficiencies (Athletics, Stealth, …); character sprites (asset-creation).
5. Visual checks: `.agents/skills/visualizer-playwright/SKILL.md` (Playwright MCP server `playwright` only; never cursor-ide-browser). Grid-visible art: `.agents/skills/asset-creation/SKILL.md`.
