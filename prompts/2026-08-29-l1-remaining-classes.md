# Remaining level-1 class kits (Wizard, Rogue, Sorcerer, Fighter, Bard, Paladin, Druid, Ranger)

Paste this whole file into a **new** chat. Do not re-implement the Cleric L1 Protector kit. That kit, its primitives, and the compact HUD already shipped.

Repo: tactical-engine. Canonical rules: `rules/README.md` pin → `rules/SRD_CC_v5.2.pdf` (System Reference Document 5.2, not 5.1, not 5.2.1, not wiki memory). Legal: repo-root `NOTICE` / CC-BY-4.0. No “Dungeons & Dragons”, “D&D”, or Wizards logos/trade dress.

## Goal

Create **abilities + spells + weapon skills + class skills** for **level 1** Wizard, Rogue, Sorcerer, Fighter, Bard, Paladin, Druid, and Ranger — the same bar of honesty as the L1 Dwarf Acolyte Cleric (Divine Order: **Protector**) kit.

For each class: open SRD 5.2 **Classes → [Class]** Core Traits + **Features table** + L1 feature text + recommended spells if any. List only **level 1** features, cantrips, prepared/known spells, and weapons from starting equipment **as used by the sandbox sheet** (or a documented demo loadout if the class is not in the party). Implement that recommended/prepared L1 kit. Do **not** dump entire class spell lists.

## Skills / architecture (mandatory)

1. Follow `.cursor/skills/ability-creation/SKILL.md` and fill `reference.md` for **every** spell, cantrip, class feature, or item ability. Open the PDF named in `rules/README.md`. Do not implement from memory, wiki, or a newer SRD than the pin. Every contract row: fill it (`n/a` + why). Source each row `pdf` / `user` / `common-sense` / `web`. Mechanical rows must be `pdf` unless the entry is silent and the user confirmed.
2. SRD **Skill proficiencies** (Athletics, Stealth, …) are **out of scope**. Do not put them on the HUD as abilities.
3. Character sprites stay on `.cursor/skills/asset-creation/SKILL.md`. This task is abilities. HUD icons and grid VFX still go through asset-creation when new art is required.
4. After any player-visible change, follow `.cursor/skills/visualizer-playwright/SKILL.md`. Playwright MCP server **`playwright` only**. **Never** `cursor-ide-browser`. At most **one** agent may edit `map-visualizer/` or screenshot the battle map.
5. Backend owns targeting lists, playback, `enabled` / `reason` / `detail` / `description` / `icon`, and `effects[]`. The visualizer only paints. Do not invent frontend-only game state.
6. REST already shipped: weapons `{ type: "attack" }`; abilities `{ type: "arm" }` / `{ type: "cast" }` (`target_id` / `target_ids` / `confirm`). Do **not** invent a second protocol.
7. HUD: weapons under Attack; non-weapon abilities `group: "spell"` heading **“Spells / Abilities”**. Hide empty groups. Dedicated grimdark icons. **Fire Bolt is already `group: "spell"` / `type: "cast"` — keep it there; do not duplicate it as Attack.**
8. Hybrid no-op: refuse **before** spend with English `reason` (custom tooltip + `CombatActionView.reason`, not only native `title=`). Disabled recommended spells stay on the bar.
9. Components V/S/M ignored unless the user asks.
10. Cover math is unimplemented — do not fake Half Cover +2.
11. Cancel / Esc / empty ground = **no spend**.

## What already shipped (reuse; do not rebuild)

Sandbox party (do **not** replace): Fighter / Wizard (`kind: mage`) / Cleric / Wood Elf Rogue.

**Cleric L1 Protector kit (live):** Mace in Attack; Spells / Abilities has Guidance, Sacred Flame, Thaumaturgy, Bless, Cure Wounds, Guiding Bolt, Shield of Faith; 2 L1 slots; Bonus Action for Shield of Faith; Concentration clock; Guiding Bolt Advantage clock. Guidance is disabled: “No skill checks in this fight.” Magic Initiate (Acolyte) unwired. Life Domain is L3. Channel Divinity is L2. Mace has no Sap (Cleric has no Weapon Mastery).

**Primitives live:** spell slots (`spell_slots_1` / remnant on `detail`), saves (`8+PB+mod`, Sacred Flame DEX), Concentration (tick/expiry at **start of caster’s side**), Bonus Action (`bonus_available`, independent of Action, one per turn), heal cap (Cure Wounds `min(rolled, hp_max - hp)`), `arm`/`cast`, `Unit.effects[]`, `CombatActionView.description`, `AttackableUnit.sneak_applied` / gold ring.

**HUD live:** compact icon-first bar (~40px, wrap); one context line under the **armed** group only; canvas inset `bottom-36` so the south rank stays visible; do not change `gridToWorld` / stand nudge. Reuse these; do **not** rebuild a tall text wall. Add `description` / `effects[]` for new abilities the same way.

**Sneak Attack** is already wired with the sandbox flank/behind deviation. HUD already previews sneak-eligible tiles. Do **not** “fix” it to Advantage / ally-within-5ft unless the user asks.

**URL:** `?check=<ability_id>` and `?check%3D<ability_id>` must both work (encoded `=`), same as adventure aliases. `queryValuesFromSearch` / `checkIdFromSearch` in `map-visualizer/lib/api.ts`. Tests: `map-visualizer/lib/api.test.ts`. Demo flags: `<ability_id>_demo=1` on `POST /game/init`.

**Sleep/stale tab** (black canvas + Next Issues after hibernate) is **not** a kit bug. Do not chase WebGL after hibernate.

Contracts and bugs from the Cleric pass: `learnings/2026-08-22-cleric-l1-kit-contract.md`, `learnings/2026-08-22-cleric-l1-kit.md`, `learnings/2026-08-29-hud-compact-effects-sneak.md`, `learnings/2026-08-29-encoded-check-parser.md`. Snapshot: `PLAN.md`.

## Lessons from the Cleric chat (must follow)

1. **Read the class Features table.** Subclass is often **level 3** (Cleric Life Domain is L3). Channel Divinity is L2. Do **not** implement higher-level features “to be complete.” Level 1 only unless **this** PDF says the feature is L1.
2. **Divine Order / equivalent L1 choices:** sandbox Cleric is **Protector** (martial + heavy; gear still Chain Shirt + Shield + Mace). Grill remaining PDF-forced choices (Fighting Style, Divine Order, Sorcerer subclass if L1 in 5.2 — **verify in the PDF**; 2024/5.2 subclass levels differ from 2014). Do not guess.
3. **Recommended cantrips/spells stay on the bar** even if the sandbox cannot run them (Guidance pattern: disabled with English `reason`). Implement honestly; disable with English reason visible in the tooltip/`reason` field, not a hidden `title` only.
4. **Background feats (Magic Initiate, etc.) stay unwired** until character creation — same as Acolyte Magic Initiate.
5. **Duration clock (locked):** End Turn cycle = 1 round (~6s). Concentration decrement/expiry at **start of caster’s side**. “Until the end of your next turn” under shared sides = rest of this player side **plus** the next full player side (Guiding Bolt pattern).
6. **Multi-target:** Bless pattern is click-up-to-N-then-confirm; cancel no spend.
7. **Bonus Action is live** — use it for BA spells/features (Shield of Faith pattern). One BA per turn, independent of Action.
8. **Weapon Mastery** is not a universal L1 feature. Cleric has Simple weapons and **no** Mastery — Mace has no Sap. Fighter/Rogue may have Weapon Mastery at L1 — **read the PDF**. Dual-wield Light extra attack is still unwired for the rogue; do not silently add it.
9. **Sneak Attack** — see above. Reuse `sneak_applied` / `implicit_effects` if another implicit-on-hit preview is needed later. Do not retune the trigger.
10. **Sandbox roster** is Fighter / Wizard (`kind: mage`) / Cleric / Wood Elf Rogue. Sorcerer, Bard, Paladin, Druid, Ranger are **not** party members. Implement their L1 kits in backend data/resolvers so a later creator can attach them; **do not** replace the four heroes. Optional `?check=` demos / init flags to park a **temp** unit for visual checks (like `bandit_demo`) without deleting the party. Grill if a demo spawn is needed.
11. **URL parsing:** `?check=sacred_flame` and `?check%3Dsacred_flame` must both work.
12. **HUD:** reuse compact bar, `effects[]`, `description` tooltips, south-rank inset. Do not rebuild.
13. **Sleep/stale tab** is not a kit bug.
14. **Contracts** before Resolve. First save DC `8+PB+mod`. Slots: L1 full casters **2** 1st-level slots (SRD); half-casters as the PDF table says at L1 (Paladin/Ranger may have **zero** slots at 1 — **read the table**).
15. Pytest + Playwright (or `screenshot_hud.py` fallback). Demo flags `<ability_id>_demo=1` / `?check=<ability_id>`.

## Per class

For **each** of Wizard, Rogue, Sorcerer, Fighter, Bard, Paladin, Druid, Ranger:

- Open SRD 5.2 **Classes → [Class]** Core Traits + Features table + L1 feature text + recommended spells if any.
- Implement only what that table grants at **level 1**, plus the recommended/prepared L1 spell kit (not the whole list).
- Reuse primitives already live (slots, saves, Concentration, Bonus Action, heal cap, `cast`/`arm`, `effects[]`, descriptions, sneak preview field).

**Wizard:** Fire Bolt already live in Spells / Abilities. Add the rest of L1 (Spellcasting known/prepared, other recommended cantrips, 1st-level spells, Ritual Adept / other L1 features from **this** PDF, Arcane Recovery if L1, etc.). Do not duplicate Fire Bolt as Attack. Wizard already has 2 L1 slots on the sheet.

**Fighter:** Fighting Style is already partly there (Defense on the Human Soldier sheet) — verify against the PDF. Second Wind is a Bonus Action and is on `PLAN.md` — implement if it is L1 in this PDF.

**Rogue:** Expertise / Thieves’ Cant / Weapon Mastery / Cunning Action — implement only what the PDF grants at L1 **and** that is an **ability** (not skill proficiency lists). Cunning Action is often L2 — verify. Do not retune Sneak Attack.

**Paladin / Ranger L1:** often Divine Sense / Lay on Hands / Hunter’s Mark-style features in 5.2 — **read the PDF**, do not use 2014 memory. Slot table at L1 may be zero.

**Sorcerer / Bard / Druid:** Innate/known spells, Bardic Inspiration if L1, etc. per PDF. Subclass only if the Features table puts it at L1.

Grill 3–5 questions **only** for PDF-silent engine gaps (HUD, playback, demo spawn, duration under side-based turns). Do not re-grill rules the PDF locks. If `tactical_skills` `grill_user` is missing, ask in chat and **wait**.

## Out of scope

- Life Domain, Channel Divinity, character creator, species traits as HUD buttons unless they are real L1 Bonus Action abilities the user asks for (Cleric pass skipped Stonecunning).
- Entire class spell lists — **known/prepared/recommended L1 kit** only, like the Cleric pass.
- Cover math, Initiative, death saves, Fog Cloud / area playback, dual-wield extra attack, “fixing” Sneak Attack to 2014/5.2 ally-within-5ft.
- Replacing the four sandbox heroes with Sorcerer/Bard/Paladin/Druid/Ranger.

## Check

- Pytest for enablement, spend, cancel, slots, saves, Concentration, Bonus Action, demos.
- Playwright MCP `playwright` (never cursor-ide-browser): screenshot HUD + map, **you** Read the PNG, fix what you can see. Fallback: `screenshot_hud.py` / `screenshot_map.py`.
- Update `PLAN.md` snapshot for what actually shipped. Do not check off “spell slots/saves/Concentration” as done for every class.
