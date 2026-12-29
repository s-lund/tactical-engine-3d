# Editorial Review Record — The Road to the Castle

Date: 29 December 2026  
Scope: `content/text/blackmarsh_road.yaml` plus the six continuity edits in `content/text/drowned_mill.yaml`, `content/text/hollowbeck.yaml`, `engine-backend/adventure/fixtures/hollowbeck.yaml`, `engine-backend/adventure/arena.py`, `engine-backend/srd/w4_social.py`, and `engine-backend/adventure/world_spells_l4_l6/commune_with_nature.py`.  
Design authority: `docs/adventures/blackmarsh/road_to_the_castle/DESIGN.md` (all decisions closed 29 December 2026).  
Writing & review roles: Same-agent authoring and separate read-aloud continuity/editorial pass (disclosed per `.agents/skills/text-authoring/SKILL.md`).

---

## 1. Scene Briefs & Continuity Locks

- **Geography & units:** River Ash runs north from Southland through hexes `1118` (Drowned Mill), `1117` (Ashgate), `1116` (Hollowbeck, with Ridgewater Mine east in `1216`), `1015` (marsh mouth), to `0913` (Castle Blackmarsh Harbor). All backend/catalog prose uses imperial units (`5 miles`) so Godot's `metric.gd` converts automatically while browser stays imperial.
- **Voice constraints:**
  - `actor.bm.mara` (exact profile from `blackmarsh_opening.yaml`): plain, attentive, businesslike complete short sentences; adds at most one remark to her first conversation; never changes her existing commission, payment, or Atacyl uncertainty.
  - `actor.wren` (exact profile from `drowned_mill.yaml`): plain, direct, short defensive clauses; survives in every Mill ending with a splinted ankle; came from downriver (Castle Blackmarsh).
  - `actor.hessian` (displayed as **The Southlander**; internal ID preserved for save compatibility): reserved caravan scout for Matthew Thanes; terse until safe on the quay; explains why he stayed silent in the mine without inventing combat/quest rewards.
  - `narrator` (exact profile from `blackmarsh_opening.yaml`): restrained present-tense low fantasy; never dictates player feelings, never names the cart's driver, never explains Kessel's change, never links Atacyl to either road story.
- **Forbidden revelations:**
  - Do not name or catch the cart's driver on the road.
  - Do not link the grey sphere to Kessel's change or open the stone door.
  - Do not mention `"eleven crossings"` inside Hollowbeck (`mill_bleed` guardrail).
  - Do not invent rewards, mechanical buffs, or new quests in prose remarks.

---

## 2. Read-Aloud Editorial & Continuity Audit

### `content/text/blackmarsh_road.yaml`
- `road.intro.*` & `road.stop.*.summary`: Checked numeric distance (`5 miles`) for clean Godot metric translation (`8 km`); no heroes pictured or narrated as feeling eager/afraid; matches the Ash valley map pins.
- `road.leave.warning*`: Clear consequence warning before abandoning an active stop; Hollowbeck variant explicitly warns that leaving after taking Bettan's work counts as abandoning it (`DESIGN.md` §2).
- `road.barge.*`: All five variants fit the single tarpaulin-covered barge illustration (`barge_marsh-v1.png`), covering both `mill_running` vs other cargo and Hollowbeck landing vs Ashgate departure when Hollowbeck is silent/lost.
- `road.mara.*`: Preserves `DESIGN.md` §3 wording verbatim; each remark works cleanly before Mara's existing survey offer without contradicting revisit state.
- `road.quay.stamped_sack`: Shows one stamped sack among quay freight without identifying the driver or pre-solving Castle Intrigue.
- `road.quay.wren.*`: Covers all three Mill outcomes (`promised`, `fed`, `left_hungry`); acknowledges her splinted ankle and downriver return consistently with `drowned_mill.yaml`.
- `road.quay.southlander.freed`: Reveals his role as a scout for Matthew Thanes's Southland caravans who followed the flour cart; keeps Castle Intrigue optional and self-contained.

### Six Continuity Edits in Mill & Hollowbeck (`DESIGN.md` §5)
1. `drowned_mill.yaml` (`mill.floor.description`): Appended one plain sentence noting the small wheel stamped on each flour sack. Preserves revisit validity after wheel restoration.
2. `hollowbeck.yaml` (`hb.location.m1.description`): Appended one sentence noting two flour sacks stamped with a small wheel beside the tunnel mouth, one empty. Shows the link without explaining it or introducing Mill bleed.
3. `fixtures/hollowbeck.yaml` (`clock.thresholds` `at: 6`, day 4): Updated to `"The last of the flour is gone. The prisoners stop being fed."` (inline threshold field, not in `TEXT_SLOTS`).
4. `hollowbeck.yaml` (`hb.actor.hessian.name`), `adventure/arena.py:361`, `srd/w4_social.py:240`, `game_demos.py:841`: Display name updated from `"The Hessian"` to `"The Southlander"` while preserving internal IDs (`actor.hessian`, `npc_hessian`, `flag.hessian_alive_freed`).
5. `world_spells_l4_l6/commune_with_nature.py` (`drowned_mill` settlements): Updated `"Hollowbeck hamlet"` -> `"Ashgate village"`.
6. `world_spells_l4_l6/commune_with_nature.py` (`hollowbeck` prevalent_mineral): Updated `"northern mine"` -> `"eastern mine"`.

All lines read aloud for rhythm, clarity, and HUD wrapping at `1280×720`, `1440×900`, `1920×1080`, and `2560×1440`.
