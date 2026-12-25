# W4 NPC & guard reactions: brief and editorial review

Date: 9 December 2026. Scope: six reaction assets added to
`content/text/drowned_mill.yaml` and nine reaction assets in new catalog
`content/text/hollowbeck.yaml` (with character profiles for Bettan Rus, Sister
Ilve, Hallam Vetch, and the narrator).

Source authority: `story/fixture-drowned-mill.md`, `story/fixture-hollowbeck.md`,
existing authored fixtures (`drowned_mill.yaml`, `hollowbeck.yaml`), and the
W4 reaction contract in `docs/f3-class-spell-paths.md#adventure-authoring-follow-up`.

## Scene brief

All lines report concrete witness reactions triggered by declared engine events
(`disguise`, `visible_casting`, `suspicious_sound`, `lighting`, `theft`,
`hostile_act`). Copy must:

- Use restrained, present-tense low fantasy matching `docs/writing/guide.md`.
- Stay strictly within established character knowledge, disposition, and room
  geography; never promise new clues, hidden routes, mechanical penalties, or
  rewards not executed by the engine.
- Work cleanly on revisits and across alternate dialogue or combat branches.
- Keep existing Drowned Mill and Hollowbeck main routes unobstructed unless an
  authored trigger actually fires.

### Character notes

- **Wren Halloway (`actor.wren`, Mill Floor):** Hungry, injured ankle, wary of
  strangers. Notices overt spellcraft or a broken disguise; hostility freezes
  her cooperation until food reopens trust (`flag.wren_fed`).
- **Bettan Rus (`actor.bettan`, Hollowbeck Tavern):** Businesslike village
  speaker counting losses. Scrutiny on a stranger's false face is dry and
  guarded, not theatrical.
- **Sister Ilve (`actor.ilve`, Hollowbeck Chapel):** Quiet, composed healer who
  minds the chapel. Visible spellcasting inside her small sanctuary draws a
  calm, watchful rebuke.
- **Hallam Vetch (`actor.hallam`, Hollowbeck Smithy):** Blunt, protective of his
  forge tools. Caught unauthorized taking shuts down conversation until a Long
  Rest cools tempers.
- **Guards & Threats (Narrator):** Mill undercroft bandits (`encounter.bandits`),
  Kessel below (`encounter.kessel`), Hollowbeck Mine M5 pen guard
  (`encounter.pen_guard`), and Corrin Vale (`encounter.vale`). Concise sensory
  reporting of alertness without over-dramatizing.

## Writing and review execution

Same-agent execution disclosed per `.agents/skills/text-authoring/SKILL.md`:
the current Antigravity agent performed the initial writing pass from this
brief, followed by a separate continuity, branch, and read-aloud editorial pass.
No independent external model was dispatched.

## Editorial review table

### `content/text/drowned_mill.yaml` (new assets)

| Asset | Kind | Continuity & prose review |
| --- | --- | --- |
| `mill.reaction.wren_disguise_spotted` | `dialogue` | Short, clipped suspicion matching Wren's established cadence. Does not claim she knows the caster's true identity or lock out her food/escort branch. |
| `mill.reaction.wren_disguise_holds` | `message` | Restrained present-tense observation; confirms the guise passes without granting automatic dialogue bypass. |
| `mill.reaction.wren_casting` | `dialogue` | Pain-clipped reaction to overt spellcraft; stays wary without blocking main conversation options. |
| `mill.reaction.wren_hostile` | `dialogue` | Matches her existing threatened refusal; reminds the party clearly that hostility shuts her down until food mends trust. |
| `mill.reaction.kessel_noise` | `message` | Concrete acoustic detail through the mill timbers; matches `alert_encounter: encounter.kessel` without revealing Kessel's backstory early. |
| `mill.reaction.bandits_light` | `message` | Strictly gated on `flag.sluice_open`; describes light spilling down the wet archway to alert the undercroft lookouts. |

### `content/text/hollowbeck.yaml`

| Asset | Kind | Continuity & prose review |
| --- | --- | --- |
| `hb.reaction.bettan_disguise_spotted` | `dialogue` | Dry, guarded scrutiny fitting Bettan's businesslike voice; does not block quest acceptance or settlement. |
| `hb.reaction.bettan_disguise_holds` | `message` | Plain observation that Bettan takes the face at value without promising extra trust or coin. |
| `hb.reaction.ilve_casting` | `dialogue` | Measured chapel rebuke fitting Ilve's calm manner; leaves healing and clues available. |
| `hb.reaction.hallam_theft` | `dialogue` | Blunt forge-owner refusal matching `refuse_dialogue: true` with `reset: long_rest`; communicates the consequence clearly. |
| `hb.reaction.pen_guard_sound` | `message` | Concrete mine-gallery echo matching `alert_encounter: encounter.pen_guard` and `set_flag: flag.alarm_raised`. |
| `hb.reaction.pen_guard_light` | `message` | Concrete lantern/torch glare down the damp tunnel; matches `alert_encounter: encounter.pen_guard`. |
| `hb.reaction.pen_guard_disguise_spotted` | `message` | Clear recognition failure at the prisoner pen; alerts `encounter.pen_guard` without auto-forcing combat over bribe/rescue choices. |
| `hb.reaction.pen_guard_disguise_holds` | `message` | Guard mistakes the disguised hero for one of Vale's crew; does not auto-clear the encounter or free prisoners without action. |
| `hb.reaction.vale_hostile` | `message` | Restrained alert beat when hostile provocation reaches Corrin Vale in M7; matches `alert_encounter: encounter.vale`. |

Editorial status: approved after continuity, branch-safety, and read-aloud
checks. Exact review fingerprints were inspected via `scripts/text_assets.py
--inspect` and recorded in both catalogs.
