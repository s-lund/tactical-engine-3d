---
name: ability-creation
description: >-
  Mandatory pipeline for new hero or monster abilities in the tactical engine.
  Mechanics are grounded in the canonical SRD PDF named by rules/README.md
  (today: rules/SRD_CC_v5.2.pdf). Reads that named entry, fills the contract,
  implements missing engine primitives, then resolve → art → pytest plus
  Playwright check → fix. Use when the user asks to add, implement, or wire a
  spell, cantrip, class feature, heal, cure poison, fireball, fog cloud, area
  effect, item ability, Second Wind, Channel Divinity, or says to use
  ability-creation. Do not use for SRD skill proficiencies (Athletics, Stealth)
  or character sprites (asset-creation).
---

# Ability creation

Player-facing names, descriptions, tooltips and outcome messages also follow
[text-authoring](../text-authoring/SKILL.md). Mechanical terminology and numbers
remain grounded in this skill's canonical rules contract; a writing pass cannot
change behavior or imply unsupported effects. Record editorial review for current
Python/UI consumers that have not yet migrated to text catalogs.

Mandatory pipeline for any new hero or monster **ability**. Do not implement a spell, cantrip, class feature, heal, area/cloud/cone/line, or item ability without this skill.

The in-game thing is an **ability**: machine `id`, English `label`. This is not an SRD Skill proficiency (Athletics, Stealth, …). Character/NPC/monster sprites stay on [asset-creation](../asset-creation/SKILL.md).

Tables, the property checklist, playback taxonomy, primitive map, and test matrix: [reference.md](reference.md). If asked to “just add a heal quickly”, still follow this skill.

## When this skill applies

User asks to add/implement/wire a spell, cantrip, class feature, heal, condition-cure, area/cloud/cone/line effect, or item ability — or says to use ability-creation. Force use: do not implement those without this skill.

**Out of scope:** SRD skill proficiencies; character/NPC/monster/building sprites (asset-creation); HUD-only chrome with no rules.

## Source of truth (do this first)

Do not implement from model memory of “5e”, a wiki, D&D Beyond exclusive text, SRD 5.1, or a newer SRD than the pin.

1. Read **`rules/README.md`**. That file names the canonical PDF. Today it is **`rules/SRD_CC_v5.2.pdf`** (System Reference Document 5.2, not 5.1, not 5.2.1). If README and this skill disagree, README wins — update this skill in the same change.
2. **Open that PDF** (or a text extract of *that same file*). Find the named spell, cantrip, class feature, or item. Index: `rules/engine-mapping.md`.
3. Fill mechanics (range, dice, save, duration, targeting, conditions) from that entry. Cite **section title + PDF filename** in comments, tests, and `learnings/`. Quote only what is needed. NOTICE / CC-BY-4.0. No D&D or Wizards branding. See `AGENTS.md`.

If the named ability is **not in this PDF**: stop. Do not import it from another SRD or a wiki. Tell the user it is missing here; they pick a PDF entry or explicitly authorize a house ability.

### Gaps the PDF does not answer

Presentation, REST, playback, isometric VFX, and any mechanical line the named entry is truly silent on. Fill in this order (detail: [reference.md](reference.md)):

1. **User** — grill if the gap changes play, targeting, spend, or duration.
2. **Common sense** — only if it does not contradict the PDF; prefer existing engine locks (1 square = 5 ft, overlays on world XZ, hybrid no-op).
3. **Web search** — last. Art/VFX/presentation only, or a pointer back into *this* PDF. Never replace PDF numbers with wiki or a live SRD page (that page may already be a newer version). Cite the URL. If web and PDF disagree, PDF wins.

Mark every contract row `pdf` / `user` / `common-sense` / `web`. Mechanical rows must be `pdf` unless the entry is silent and the user confirmed.

## Grill

First read the current task's accepted decisions. Do not ask again about scope,
UI flows, defaults, or policies the user has already approved. Use a structured
question tool when available; do not call an stdin-based grill that cannot
return user input in this host. Ask only unresolved questions that change play.

## Batch work and current capabilities

For a class level or a group of abilities, read [batch-and-access.md](batch-and-access.md).
Distinguish character level from spell level. Audit current code and maintained
tests before identifying missing primitives; older snapshots in this skill,
AGENTS.md, and PLAN.md are not authoritative capability inventories.
Track each requested feature through source/contract, resolution, access,
art, and verification. A registered but disabled entry is not implemented.

The single maintained workflow is in `.agents/skills/ability-creation/`.
Edit its instructions and references directly; there is no generated skill mirror.
Do not overwrite unrelated skill assets or invoke tools merely because an old
document names them; discover their actual availability first.

Do not implement until the contract in [reference.md](reference.md) is filled. Grill 3–5 questions only for engine adaptations and PDF-silent gaps (HUD, playback beats, sandbox slot counts, duration clock under side-based turns). Do not re-grill rules the current PDF already locks.

If `tactical_skills` `grill_user` is unavailable, ask in chat and wait.

## Loop

Copy and track:

```
Ability: <srd name> (<id>)
- [ ] Read named entry in the canonical PDF (rules/README.md pin; today rules/SRD_CC_v5.2.pdf)
- [ ] Contract (reference.md checklist; n/a with why; each row sourced pdf/user/common-sense/web)
- [ ] Primitives (implement missing slices this ability needs)
- [ ] Resolve (backend + REST; visualizer paints lists only)
- [ ] Art (icon + travel/impact/persist as required) via asset-creation
- [ ] Check (pytest + Playwright map/HUD; yaw for areas)
- [ ] Fix until both pass
```

Stop only when Check passes.

### Contract

Fill every row in [reference.md](reference.md). Never skip a row: write `n/a` and why. Identity uses `id` + `label`. Kind is `spell` / `cantrip` / `class_feature` / `item`.

### Primitives

If this ability needs a slice that is not live (saves, slots, conditions, Concentration, Bonus Action, area playback, …), **implement that slice as part of this ability**. Do not fake a save as d20 vs AC. Do not invent frontend-only game state. Live vs not live: [reference.md](reference.md).

### Resolve

Backend is source of truth. Visualizer is dumb: it paints backend lists only.

**HUD group (locked):** `CombatActionView.group` is `"attack" | "dash" | "spell"`. Weapons stay `group: "attack"`. Fire Bolt and every new non-weapon ability use `group: "spell"`. Player-facing heading: **Spells / Abilities**. Hide the group when empty. No placeholder buttons. Backend owns `enabled`, English `reason`, optional `detail` (slot remnant), and `icon` (machine key).

Moving Fire Bolt out of Attack is an explicit sandbox behavior change. When the first ability **or** this regroup lands: migrate Fire Bolt to `group: "spell"`, update pytest and HUD copy, and add `type: "cast"` so the spell group is not a mixed `attack`/`cast` path. Weapons remain `type: "attack"`.

**REST (locked):** do not invent a second protocol. Extend `/game/action`. Keep settle/cancel (Esc / empty ground / Cancel = no spend).

| Kind | Intent |
|------|--------|
| Weapon | `{ type: "attack", unit_id, target_id, attack_id }` |
| Ability (self) | `{ type: "cast", unit_id, ability_id }` — resolve on click, no targeting mode |
| Ability (unit) | `{ type: "cast", unit_id, ability_id, target_id }` |
| Ability (ground/area) | `{ type: "cast", unit_id, ability_id, target }` |

**Targeting lists (locked):** unit-target reuses `strike_tiles` + `attackable_unit_ids`. Ground/area also emits `ability_tiles` (preview shape on world XZ). Do not add `ability_unit_ids`. Do not compute shapes in React. Overlays stay on world XZ; a 90° yaw must not remap them.

### Art

Follow [asset-creation](../asset-creation/SKILL.md). Merge **both** `assets_index.json` files. Reuse existing stems (`fire_bolt`, `mage_bolt`) via `reuse_key`.

- **Icon (active controls):** dedicated generated thumbnail, grimdark, no glow, ~40° isometric, `#000000` void. Separate from travel/impact/persist sheets. Backend emits the icon key. Check it in its actual HUD location. Passive features need readable character-sheet or inspection presentation and trigger evidence; do not add fake cast buttons or unnecessary VFX for them.
- **Travel / impact / persist:** only as the taxonomy requires. Grid-visible VFX use the asset-creation sheet/orb path. Missing art falls back; do not ship an ability that only looked right on black.
- **Caster pose:** reuse existing `attack` sheet until a dedicated `cast` pose exists. Do not block Fog Cloud on a new mage animation.

### Check / Fix

Use disposable data and isolated API/frontend ports for demonstrations. Probe
each assigned service with a five-second timeout and allow one process per port.
Never initialize or reset the player's live game for QA. Follow the visualizer
skill's driver fallback order while passing the isolated URLs to its scripts.
Record seed, scenario, viewport/yaw, backend outcome, screenshot, and failures.

Pytest **and** Playwright. Pytest-only is not a visual check. Visual loop: [visualizer-playwright](../visualizer-playwright/SKILL.md) — MCP server `playwright` only; never `cursor-ide-browser`. Areas: screenshot after Q/E yaw. Matrix: [reference.md](reference.md). Fix until both pass.

At most **one** agent may edit `map-visualizer/` or screenshot the battle map at a time.

## Architecture locks

- Backend owns targeting lists, playback, enabled/reason/detail, icon key. Visualizer paints.
- Current `CombatPlayback` is one beat (`kind: "combat"`). New abilities may require extending the `Playback` union (backend models **and** visualizer). Do not hack a lerp. Taxonomy: [reference.md](reference.md).
- Windup (caster pose) → travel → impact → persist. Fireball-class needs travel then impact. Clouds need persist tiles. Sacred Flame is a column, not a bolt. HP/conditions apply when the backend says (on impact, not orb spawn). Spell-attack miss: keep existing overshoot-one-tile. Save area: burst on chosen point, no miss overshoot.
- After a real ability ships from `PLAN.md`: `learnings/` + `prompts/` + check off that item. Keep the sandbox snapshot accurate. Authoring this skill may note that the pipeline exists; do not check off “spell slots”, saves, Concentration, or other unimplemented SRD slices.

## No-effect hybrid rule

If the whole action is a guaranteed no-op (heal at full HP; Cure Poison when the target is not Poisoned), refuse **before** spend — disable button/tile with backend English `reason`; Action and slot stay. If an area/multi-target might affect someone, allow the cast; unaffected occupants take no effect (saved, immune, already full, not poisoned). Invalid target type: refuse, no spend.

## HUD

Weapons in Attack. Non-weapon abilities including Fire Bolt in Spells / Abilities (`group: "spell"`) with dedicated icons. Hide empty group.

## Remaining sandbox locks

- **Duration clock:** grill only when the first persist/Concentration ability is added. Sandbox default (side-based turns stand in for Initiative): decrement / check expiry at the **start of the caster’s side**, unless the named SRD text says otherwise. Do not invent a second clock in React.
- **First save DC:** 8 + proficiency bonus + spellcasting ability modifier. Never vs AC.
- **Sandbox slots:** when the first 1st-level spell lands, L1 Wizard and Cleric get **2** 1st-level slots (SRD). Show remnant on the button/`detail`/`reason`. Cantrips do not spend slots.
- **Item abilities:** implement resolver + HUD + art now; bind to a stored item only when the character store exists. Until then a demo init flag may grant the item ability. Do not invent a parallel inventory in the visualizer.
- **Components V/S/M:** ignore in sandbox unless the user explicitly asks.
- **Cover math** is still unimplemented: mark as gap; do not fake Half Cover +2.
- **Death saves** are not live: read the named spell; do not treat “heal” as stand-up unless the PDF says so for that entry.
- **Adventure tags** (`restrained`, `drowning`, `injured_shoulder`) are not SRD glossary conditions. Do not treat them as Poisoned/etc.
