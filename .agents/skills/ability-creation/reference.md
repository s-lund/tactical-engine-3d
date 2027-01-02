# Ability creation reference

Fill every contract row. Never skip: write `n/a` and why. Copy the checklist into the chat (or a working note) before Resolve. SKILL.md is the workflow; this file is the tables.

Terminology: **ability** (`id` + `label`). Not “hero skill”. SRD Skills (Athletics, Stealth, …) are out of scope.

HUD machine group is always `spell`. Player-facing heading: **Spells / Abilities**.

---

## 0. Rules pin and gap fill

**Canonical PDF** is the file named in `rules/README.md`. Today: `rules/SRD_CC_v5.2.1.pdf` (SRD 5.2.1). Open that file. Do not implement from memory. Index: `rules/engine-mapping.md`. Legal: `NOTICE`, `rules/README.md`.

If README names a different PDF than this paragraph, README wins. Update this file in the same change as the pin.

| Kind of question | Source |
| --- | --- |
| Named ability missing from this PDF | Stop. User picks a PDF entry or authorizes a house ability. Do not pull 5.1 / 5.2.1 / wiki / Beyond-only text. |
| Range, dice, save, DC, duration, targeting, conditions, slot, Action/Bonus/Reaction | This PDF. Mark the row `pdf`. |
| PDF entry exists but is silent, and the gap **changes play** | **User** (grill). Then mark `user`. |
| PDF silent, presentation / REST / isometric VFX / HUD, no play change | **Common sense** that does not contradict the PDF; reuse engine locks. Mark `common-sense`. Grill if unsure. |
| Still stuck after that | **Web search**, last. Prefer art/VFX references. Do not treat a live SRD webpage as this pin (it may already be a newer version). Cite URL. PDF still wins on conflict. Mark `web`. |

Every checklist row gets a **Source** cell: `pdf` / `user` / `common-sense` / `web`. Mechanical rows must be `pdf` unless the named entry is silent and the user confirmed.

### Changing the SRD version

When a new SRD is adopted (e.g. 5.2.1 or later), do not keep implementing against the old filename.

1. Put the new PDF in `rules/`. Keep the old file until the diff is done if you need it.
2. Update `NOTICE` to that version’s **verbatim** required statement (CC-BY-4.0; still no extra Wizards attribution).
3. Retarget the pin in `rules/README.md` (filename + “this project is on SRD X, not Y”).
4. Update the SRD PDF filename pin in `AGENTS.md` and `engine-backend/AGENTS.md` (and `REQUIRED_NOTICE` in `scripts/check_invariants.py`, `map-visualizer/components/StartupCredits.tsx`, and `game-godot/scripts/menus.gd`).
5. Diff `rules/engine-mapping.md` against the new PDF; fix locked rows that moved or changed.
6. Search the repo for the old filename (`SRD_CC_v5.2.pdf`) and the old version label. Update this skill (`SKILL.md`, this file), `.agents/rules/ability-creation.md`, code comments, tests, and `learnings/` citations that should point at the new pin.
7. Re-read each **shipped** ability against the new named entry. If numbers or targeting changed, treat it as a new ability-creation pass (contract → tests), not a silent tweak.
8. Do not mix two SRDs in one ability. Presentation (camera, sprites, REST, playback timing) stays original.

---

## 1. Property checklist

### Identity

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | | `pdf` (or `user` if house) |
| SRD section (title + canonical PDF filename) | | `pdf` |
| Machine `id` | | `common-sense` |
| English `label` | | `pdf` (SRD name) |
| Kind (`spell` / `cantrip` / `class_feature` / `item`) | | `pdf` |
| Source (class list, monster action, item name) | | `pdf` |
| Level (cantrip = 0) | | `pdf` |
| Prepared vs known vs always-on | | `pdf` |
| `reuse_key` (existing stem, or new) | | `common-sense` |

### Economy

| Field | Fill | Source |
| --- | --- | --- |
| Cost (`Action` / `Bonus` / `Reaction` / free) | | `pdf` |
| Slot level (0 = cantrip) | | `pdf` |
| When slot consumed (legal cast only; never on cancel) | | `pdf` / `user` if silent |
| Concentration (yes/no) | | `pdf` |
| Duration (instant / rounds / minutes → sandbox turns) | | `pdf`; clock `user` if PDF silent |
| Uses per rest | | `pdf` |
| Ritual | `n/a` default (sandbox) | `user` (sandbox lock) |
| Components V/S/M | ignored unless the user explicitly asks | `user` (sandbox lock) |

Sandbox slots (when the first 1st-level spell lands): L1 Wizard and Cleric get **2** 1st-level slots (SRD). Show remnant on `detail` / `reason`. Cantrips do not spend slots.

Duration clock: grill only for the first persist/Concentration ability. Recommended sandbox default: decrement / check expiry at the **start of the caster’s side**. Do not invent a second clock in React.

### Targeting

| Field | Fill | Source |
| --- | --- | --- |
| Shape (creature / self / point / sphere / cylinder / cone / line / cloud) | | `pdf` |
| Range (SRD feet → squares, ÷5) | | `pdf` + grid lock |
| Radius / length (squares) | | `pdf` |
| Origin (caster, point, target creature) | | `pdf` |
| LOS vs line of effect | | `pdf`; `user` if silent |
| Valid targets (creature types, ally/enemy/self/object) | | `pdf` |
| Friendly fire | | `pdf` |
| Max targets | | `pdf` |
| Preview lists | unit: `strike_tiles` + `attackable_unit_ids`; ground/area: also `ability_tiles` | `common-sense` (engine) |
| Cancel | Esc / empty ground / Cancel = **no spend** | `common-sense` (engine) |

Range uses the same grid metric as live Fire Bolt (Playing on a Grid: 1 square = 5 ft; ortho or diagonal counts 1). Do not invent a second range.

### Resolution

| Field | Fill | Source |
| --- | --- | --- |
| Attack vs save vs auto vs contest | | `pdf` |
| Save DC | `8 + PB + spellcasting ability modifier`. Never vs AC | `pdf` |
| Save ability | | `pdf` |
| Success (half / none) | | `pdf` |
| Crit | attack rolls only | `pdf` |
| Damage dice / type / upcast | | `pdf` |
| Heal cap | `min(rolled, hp_max - hp)` | `pdf` + `common-sense` |
| Temp HP | separate from HP; do not fold into heal cap | `pdf` |
| Forced movement / conditions | | `pdf` |
| Terrain change | | `pdf` |
| Resistance / vulnerability / immunity | | `pdf` |
| Cover | **gap** — do not fake Half Cover +2 | `pdf` (unimplemented) |

### Interactions (enumerate every ability)

Write a one-line outcome for each. `n/a` + why is allowed; silence is not.

| Case | Outcome |
| --- | --- |
| Overheal / already full HP | |
| Wrong condition (cure when not present) | |
| Downed target (`hp <= 0`; death saves not live) | |
| Immune / resist / vuln | |
| Partial area (some occupants affected, some not) | |
| Ally / enemy / scenery / empty tile | |
| Multi-tile footprint (which cells count) | |
| Caster in own area (e.g. Fireball) | |
| Ranged-in-melee Disadvantage | ranged **attacks** only; not saves, not auto-hit |
| Concentration already up | |
| Overlapping areas | |
| Adventure tags vs SRD conditions | `restrained` / `drowning` / `injured_shoulder` are **not** Poisoned/etc. |
| Enemy AI may choose this? | current chase AI does not choose Dash; say yes/no |

Hybrid no-effect (SKILL.md): whole action guaranteed no-op → refuse **before** spend, disable with English `reason`. Area/multi-target that might affect someone → allow; unaffected occupants take no effect. Invalid target type → refuse, no spend.

### Art deliverables

| Asset | Required |
| --- | --- |
| HUD icon | Active controls: dedicated thumbnail; grimdark; no glow; ~40° iso; `#000000` void. Passive features: n/a with trigger and character-sheet evidence. |
| Travel | if the effect travels (bolt, ball, dart) |
| Impact | if there is a burst / connect / column |
| Persist | if duration / cloud / aura / zone |
| Caster pose | reuse `attack` until a `cast` pose exists |

Do not ship without a Playwright HUD shot of the icon on the selected hero’s Spells / Abilities group.

### Demo init flag

So the next agent can screenshot without a long setup. Match existing pattern:

| Visualizer | Init |
| --- | --- |
| `?check=projectile` | `projectile_demo=1` |
| `?check=downed` | `downed_demo=1` |
| `?check=bandit` | `bandit_demo=1` |
| `?check=<ability_id>` | `<ability_id>_demo=1` (new) |

Park units/tiles so targeting, travel, impact, and persist are visible. Item abilities may use a demo flag to **grant** the ability until the character store exists. Do not invent a visualizer inventory.

---

## 2. Playback taxonomy

Current `CombatPlayback` is **one beat** (`kind: "combat"`). HP is already applied when the visualizer plays it. New abilities may need a longer sequence: **extend the `Playback` union** (Pydantic + TypeScript + visualizer). Do not fake extra beats with a frontend lerp.

Beats:

| Beat | What the player sees | Who owns it |
| --- | --- | --- |
| Windup | Caster `attack` pose (reuse until `cast` exists) | playback start |
| Travel | Projectile / ball / darts from origin to point | `ProjectileSpec` or successor |
| Impact | Burst, column, heal flash, dart connect | new impact spec as needed |
| Persist | Tiles/aura that remain after the beat | `kind: "area"` (or equivalent) + duration |

HP and conditions apply when the **backend** says so (typically on impact, not when an orb spawns).

Miss vs save:

- **Spell attack miss:** keep existing overshoot-one-tile.
- **Save / auto area:** burst on the chosen point. No miss overshoot.

Examples:

| Ability | Windup | Travel | Impact | Persist |
| --- | --- | --- | --- | --- |
| Fire Bolt | yes | orb to creature | hit/defend on target; miss overshoots | n/a |
| Fireball | yes | traveling ball to **point** | area burst | n/a |
| Sacred Flame | yes | **none** (not a bolt) | column/beam from above | n/a |
| Fog Cloud | yes | n/a | cloud appears | persist tiles + duration |
| Cure Wounds | yes | n/a | heal on target (no bolt) | n/a |
| Magic Missile | yes | auto-hit darts | each dart connects | n/a |

Fire Bolt regroup vs new spells (sandbox):

| | Fire Bolt regroup | Fireball | Cure Wounds | Fog Cloud |
| --- | --- | --- | --- | --- |
| Already resolves? | yes (ranged spell attack) | no | no | no |
| HUD | move to `group: "spell"`; dedicated icon; update tests | new `cast` | new `cast` | new `cast` |
| New primitives | icon + group only (unless `cast` migration) | slots, DEX save, area playback, travel+impact | heal cap, hybrid no-op at full HP | Concentration, persist tiles, duration clock |
| Targeting | unit (`strike_tiles` / `attackable_unit_ids`) | ground (`ability_tiles`) | unit (ally legal) | ground (`ability_tiles`) |

---

## 3. Capability audit

Before implementation, record a dated audit of models, resolver branches,
persistence, and maintained tests in the task's working notes.
Read [batch-and-access.md](batch-and-access.md) for spell access and Reactions.
Do not implement a second primitive because an older roadmap says it is missing.

First ability that needs a missing primitive **implements it**. Do not stub.

| Audit surface | Evidence to inspect |
| --- | --- |
| Economy / resolution | `models.py`, `game.py`, `game_l2.py`, `srd/abilities.py`, `srd/attack.py`, `srd/saves.py` |
| Access / progression | `srd/character.py`, `srd/spell_access.py`, `adventure/progression.py`, class catalogs |
| Ownership / recovery | `persist.py`, `adventure/resources.py`, `adventure/world.py`, character and resource regressions |
| Presentation | Backend playback models, frontend `lib/types.ts`, action handlers and VFX components |
| Verification | Relevant maintained tests and an isolated UI journey; a passing unrelated test is not evidence |

Record limitations per requested feature. In particular, a condition name in an
adventure, a cover tint, or a disabled spell entry does not prove its SRD mechanics.

---

## 4. Test matrix

### Pytest

| Case | Assert |
| --- | --- |
| Happy path | legal cast spends Action (and slot if leveled); effect matches SRD |
| Hybrid no-op | full-HP heal / cure-when-absent refused **before** spend; `reason` English |
| Partial area | at least one occupant affected, one not; slot/Action spent once |
| Heal cap | `min(rolled, hp_max - hp)`; temp HP not mixed in |
| Condition only if present | no-op occupant in a legal area takes no effect; whole-action no-op still refused |
| Spend only on legal cast | cancel, invalid type, disabled button: Action and slot unchanged |
| Targeting lists | `strike_tiles` / `attackable_unit_ids` / `ability_tiles` match the contract |
| Playback payload | beats match taxonomy; no frontend-invented fields |
| Combat log | display names; **no** unit ids; English |

### Visual (Playwright MCP `playwright`)

| Shot | Pass if |
| --- | --- |
| Icon | selected hero shows the ability in **Spells / Abilities** with the dedicated icon; Attack still has weapons only |
| Targeting preview | fill/rim on world XZ from backend lists; 90° yaw does not remap |
| Travel | effect in flight (if taxonomy says travel) |
| Impact | burst/column/heal at the backend point |
| Persist | cloud/zone still on tiles after Q/E yaw |
| Disabled reason | no-op / no slots / Action spent shows backend English |

Pytest-only is not a visual check. Canvas sprites are not in the a11y tree.

---

## 5. Force-use

If the user says “just add a heal quickly”, “wire Fireball”, “give the cleric Cure Poison”, or names any spell / cantrip / class feature / item ability: **still** follow `SKILL.md`. Open the canonical PDF first. Do not skip the contract, primitives, icon, or Playwright HUD check.

Out of scope reminders: Athletics/Stealth/etc. are SRD Skills, not abilities. New billboard characters go through asset-creation, not this skill.
