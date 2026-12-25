# Level 4–6 Spell Adaptation Contracts (User-Approved 2026-12-20)

All four bounded gameplay adaptation contracts below were approved by the user on **2026-12-20** for `MS-3` (`PLN-3`, `SUB-16`). They resolve every `needs_decision` entry flagged in [docs/c5-l4-l6-spell-matrix.md](c5-l4-l6-spell-matrix.md) §3 without overriding any numeric rule, range, casting time, save, damage, or duration in `rules/SRD_CC_v5.2.pdf` (verbatim CC-BY-4.0 attribution in [NOTICE](../NOTICE)).

## A1 — Authored-Scope Travel & Persistent World Changes

**Topics:** `world_travel`, `persistent_world_change`

**Contract:**
- Scope cross-location travel, sanctuary/circle anchors, remote observation, extraplanar chest storage, terrain/passage reshaping, wards, and awakened creatures to **authored adventure locations, routes, and combat arenas** (no general world-map travel engine required).
- Persist anchors, wards, reshaped stone/routes, awakened allies, and chests across reloads and restarts using the **single campaign world clock** (matching existing campaign/district persistence and expiry semantics).
- Clear transient combat overlays when Concentration or spell duration ends; preserve permanent/timed world changes (`Awaken`, `Hallow`, `Stone Shape`, `Teleportation Circle` daily permanence, `Secret Chest` 60-day check) across saves and reloads without duplicating party members or inventory items.

**Spells:** `control_water` (`TKT-68`), `secret_chest` (`TKT-77`), `stone_shape` (`TKT-78`), `awaken` (`TKT-81`), `dream` (`TKT-86`), `hallow` (`TKT-87`), `passwall` (`TKT-90`), `scrying` (`TKT-93`), `teleportation_circle` (`TKT-96`), `find_the_path` (`TKT-100`), `forbiddance` (`TKT-102`), `guards_and_wards` (`TKT-103`), `instant_summons` (`TKT-104`), `move_earth` (`TKT-107`), `transport_via_plants` (`TKT-110`), `wind_walk` (`TKT-112`), `word_of_recall` (`TKT-113`).

## A2 — Backend-Supported Menus for Oracles, Commands & Services

**Topics:** `dm_oracle`, `open_ended_command`, `planar_service`

**Contract:**
- Use **explicit backend-supported topic, trigger, command, and service menus** grounded in authored adventure/combat state (matching `Legend Lore` and [docs/c2-combat-spells.md](c2-combat-spells.md) precedent), with **no free-form text parsing**.
- Oracle spells (`Divination`, `Commune`, `Commune with Nature`, `Contact Other Plane`, `Scrying`) answer from curated authored topics/facts tied to the current region, route, or creature state (and track cumulative failure chances such as `Divination`'s 25% per repeat across reload/Long Rest).
- Command/trigger/memory/service spells (`Dream`, `Modify Memory`, `Contingency`, `Planar Binding`, `Planar Ally`) offer deterministic backend-validated options, negotiated GP terms, and trigger predicates; invalid/forged choices are rejected before resource mutation.

**Spells:** `divination` (`TKT-69`), `commune` (`TKT-82`), `commune_with_nature` (`TKT-83`), `dream` (`TKT-86`), `modify_memory` (`TKT-89`), `planar_binding` (`TKT-91`), `scrying` (`TKT-93`), `contingency` (`TKT-98`), `planar_ally` (`TKT-108`), `contact_other_plane` (`TKT-115`).

## A3 — Bounded Fabrication/Creation & Persistent Identity Boundaries

**Topics:** `free_form_object`, `possession_identity`

**Contract:**
- `Fabricate` (`TKT-71`) and `Creation` (`TKT-85`) use a **bounded backend recipe/item catalog** enforcing SRD material, volume, craftsmanship, tool proficiency, and timed expiry via the campaign world clock; rejected or interrupted conversions never duplicate or consume inputs prematurely.
- `Reincarnate` (`TKT-92`) **permanently replaces only old species traits** on the hero record (preserving identity, class progression, non-species abilities, and party ownership across reload with no duplicate heroes; supports fixed-seed rolls and required choices).
- `Magic Jar` (`TKT-105`) enforces **single-owner soul/host/vessel persistence** across possession, return, host death, range limits, vessel destruction, and dispelling, separating host stats from retained caster traits with zero duplicated characters.

**Magic Jar decisions (`TKT-105`, recorded 2026-12-22 before implementation; Spell Descriptions → Magic Jar, `rules/SRD_CC_v5.2.pdf`, p. 146):**
- **One record, one hero.** The caster's single party `Unit` is always the soul. It shows the body the soul occupies: the caster's own body while the soul is in the container, or the host's. The other body is stored in the same record and never appears twice.
- **Container.** A 500 GP gem is bought once and reused until the spell ends, which destroys it.
- **100 feet.** In a fight, distance is measured on the grid. During exploration, the same location is within 100 feet and any other location is beyond it. The party carries the empty body and the container unless it sets one down. A container holding the caster's soul is always carried.
- **Hosts.** Enemy Humanoids with combat statistics qualify, either in a fight or waiting at the current location. Story characters without combat statistics and fellow heroes are not offered.
- **Host statistics.** Hit Points, Strength, Dexterity, Constitution, Speed, senses, size, worn armor and held weapon come from the host. The caster keeps level, Proficiency Bonus, Intelligence, Wisdom, Charisma, spells, slots, features and defenses. Weapon attacks use the caster's proficiency. The host's Hit Point Dice are not in every stat block, so none can be spent in a host. Gear changes and level gains wait for the caster's own body.
- **Conditions** stay with the body they affect, with Aid's bonus and any Concentration on that body. Their timers catch up when that body is used again. Concentration on a host freed outside a fight ends, because encounters keep only its Hit Points.
- **The caster's own traits** still work in a host. Relentless Endurance can leave the host's body at 1 Hit Point before it would die.
- **Empty body.** In a fight, the catatonic body lies on the grid beside the container. It can be harmed and dies at 0 Hit Points, because no soul is there to make Death Saving Throws. It is not a party member and can't be placed during deployment. A container and body brought into a fight stay on one tile beside the caster's starting position, and 100 feet is measured from there.
- **A soul without a body beside it** can't be targeted, healed or rested. Dispel Magic still reaches it.
- **Casting is exploration only** (1 minute). Possessing, returning to the container and returning to the body are Magic actions in both modes.
- **Breaking the container** is an explicit exploration choice that states its consequence. Enemies do not target it.
- **Dispel Magic** on the possessed creature, the soul's body or the container makes the normal ability check against a level 6 spell. It works on the possessed creature even when the container was left elsewhere.
- **Released hosts** return to the encounter they came from with their current Hit Points. Dead hosts stay dead, and a possessed host is absent from its own encounter. A host freed in another encounter fights there and keeps its own identity.
- **Saved parties** record the caster's own body, never the host's. The spell continues in the next adventure, where anything set down is out of reach and earlier hosts are forgotten. Blackmarsh has no exploration controls for the soul, so a party must end the spell first.

**Spells:** `fabricate` (`TKT-71`), `creation` (`TKT-85`), `reincarnate` (`TKT-92`), `magic_jar` (`TKT-105`).

## A4 — SRD Material/GP Costs & `Geas` Casting-Time Fix

**Contract:**
- Enforce exact SRD 5.2 material/GP costs (consumed and non-consumed focus/replica/gemstone/oil requirements) on **campaign/exploration casts** (combat sandbox focus exemption remains per existing `docs/c2-combat-spells.md` contract unless a spell specifically requires tracked linked items such as `Contingency`/`Magic Jar`/`Secret Chest`/`Instant Summons`).
- Fix `Geas` (`TKT-115`) to its canonical **1-minute casting time** (`Spell Descriptions → Geas`, `rules/SRD_CC_v5.2.pdf`, p. 135): combat-restricted (matching `Contact Other Plane` and `Longer Casting Times`, p. 105) with an explicit exploration cast and backend-supported command menu.
