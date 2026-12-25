# L1 kits follow-up: one-variant tests vs character-development choices

Paste after `prompts/2026-08-29-l1-remaining-classes.md` has shipped. Do **not** re-implement Cleric. Do **not** replace the four sandbox heroes.

Repo: tactical-engine. Canonical rules: `rules/README.md` pin → `rules/SRD_CC_v5.2.pdf`.

## User decision

Sandbox / pytest / `?check=` demos keep **one named loadout per class** (one Wizard prepared four, Druid Warden, Magic Missile all darts on one creature, Fighter Defense, Cleric Protector). That is fine for testing.

Those kits are **not** the only forever rules. Later character development must be able to pick other valid SRD 5.2 choices: other prepared lists, other Primal Orders, Magic Missile split across targets, subclasses, other L1 spells/cantrips/class features already in this PDF for these classes.

## This pass (architecture + roadmap, not every remaining spell)

1. Audit hardcoded class kits. If they are a frozen blob, make them **choice-keyed / data-driven** enough that a later creator can select another valid L1 option without rewriting combat. Sandbox heroes keep today’s defaults.
2. Update `PLAN.md`: remaining class choices / subclasses / spells as **selectable** options (not sandbox-only kits). List what is locked for tests vs still to implement.
3. Update `learnings/` (2026-08-29 L1 remaining class kits notes + contract) with this decision.
4. Do **not** invent frontend-only game state. Prefer registry/data so later work can fill resolve/art without another architecture rewrite.
5. Do **not** start a full “every L1 spell in the SRD” marathon unless a small already-partial option is cheap (e.g. Magic Missile multi-target as a targeting mode the engine can already do).
6. Ability-creation skill + the PDF pin if you actually add a new resolve-able spell.

## Then: commit and update the .md files

User asked to **commit** and to update `.md` files where necessary (`PLAN.md`, `learnings/`, `prompts/` per `AGENTS.md`). Commit **only** the L1 remaining class kits + loadout architecture + ability icons for those kits + related tests + those docs. Leave unrelated untracked work (downed sprites, bandit sheets, skill script WIP, `.vscode`) unstaged. Do not push unless asked.
