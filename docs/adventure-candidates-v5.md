# Candidate v5: a district that extends a joined district

Version 5 (BM20) extends v4 through strict Pydantic types. It uses
`schema_version: 5`, `profile: authored-district-v5`. The v1–v4 schemas,
validators and the frozen composition file are unchanged. The current
composition adapter dispatches v5 validation and proves v5 imports. The complete
exported `v5.schema.json` lists the allowed fields.

v5 exists for the undercastle's second level
([contracts](adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md),
[gaps](adventures/blackmarsh/ENGINE_GAPS.md#undercastle-level-two-bm19)). Its
first user is the hand-authored development fixture; the BM21 import is the
first candidate written against it.

| New field or rule | Meaning and consumer |
| --- | --- |
| `extends[].facts` | Read-only imports of the dependency's facts, for example a level-one room observation. Composition proves each against the pinned package. A `learn` effect on an imported fact is a cross-package write and is refused. |
| Imported location site | An imported location may name a site that the dependency itself imports (the castle gate is the undercastle's location in the opening's site). Composition proves the dependency imports it. |
| Imported quest giver | A quest's `giver` may be an imported actor. |
| `imported_descriptions` | Entities with an imported `location` and description `variants`. Each variant reads only this package's own declared state (no imported state, carried light or party level). The first matching variant replaces whatever the owner's description would show; otherwise the owner's description applies. Later packages take precedence. Runtime: `DistrictSession.description`. |
| `locations[].rest.requires` | The rest profile is offered only while this own-state condition holds. Runtime: `DistrictSession.rest_profile`, used by the rest intent and the player projection. |
| Trap `srd_trap: Poisoned Darts` | The reviewed v5 registry entry (Gameplay Toolbox → Traps, p. 200): DC 13 Dexterity, `damage.count` 1d3 darts of 1d6 Poison each, `on_success: no_damage`, `reset: rearm_until` with `max_triggers: 3` and optional `exhausted_message`, two discovery tiers at 15 (the SRD's two DC 15 Search actions merged as one search; declared adaptation), disarms `consume_item` (iron spike) and `no_item`. A route trigger only. |
| Trap `damage.count` | The number of darts is rolled, then each dart's dice, once per firing for every hero who fails. |
| Disarm `method: no_item` | No roll and no item; its time is the action's duration. |
| v5 trap actions | Search and disarm actions of a v5 trap stand at the trap's location or, with `access: route_ends`, at the route's other end directly. v4 mirrors are not used for them. |
| `srd_ref: Specter`, `srd_ref: Wight` | The exact SRD 5.2 blocks in [srd/monsters_v5.py](../engine-backend/srd/monsters_v5.py). Recoverable gear must be listed in the block (the Wight's studded leather; the Specter carries nothing). |

Not added, because v4 already expresses it: a delivery request that starts on
the first pickup is two actions, one requiring the request `unavailable` (take
the source and transition to `active` atomically) and one requiring it `active`
(take the source again after it was left on its stand). Accept defeat keeps the
v3 rule: a package may declare its own concession, and only one package in a
campaign may declare `scope: campaign`; level two relies on the undercastle's
campaign-scope concession.

## Validation

1. The **v4 projection** passes the complete, unchanged v4 validation (and with
   it v3 and v2). The projection neutralizes each v5 construct with a strictly
   weaker stand-in: conditions on imported facts or on a v5 trap become
   `always`; search/disarm effects on a v5 trap are removed and v5 trap rows are
   dropped; a Specter or Wight slot becomes a gearless Zombie; an imported quest
   giver becomes an own actor; an imported location's transitively imported site
   is listed with its extension; rest conditions, imported facts and imported
   descriptions are omitted. Every other row is validated exactly as authored.
2. The **v5 checks** ([validator](../engine-backend/adventure/candidate_v5_validation.py))
   then cover every neutralized construct: the trap registry, trap references,
   locality and texts; imported facts (no duplicates, no writes, every `facts`
   condition names own or imported facts); imported givers; imported
   descriptions and rest conditions (own state, approved narration); and exact
   creature gear.
3. **Composition** ([adapter](../engine-backend/adventure/composition_current.py))
   proves imported facts and transitively imported sites against the earlier
   pinned dependency, and that imported description identities are unique.

Run `scripts/adventure_candidates_v5.py validate PATH` through the backend
Python environment. It composes the candidate after the pinned opening and the
registered `blackmarsh_undercastle@3`. It does not certify solvability, source
fidelity, balance or player acceptance.

## Runtime consumers (BM20)

| Consumer | Where |
| --- | --- |
| Poisoned Darts firing, no damage on a success, firing limit, no-item disarm, exhausted message | `adventure/district_devices.py` (`trigger`, `disarm`), `adventure/district.py` (`travel`) |
| Imported descriptions and conditional rests | `adventure/district.py` (`description`, `rest_profile`), `campaign_player.py` |
| Exact Specter and Wight in arenas | `adventure/district_combat.py`, `srd/monsters_v5.py`, `game_monsters.py`, `game.py` (Incorporeal Movement), `game_initiative.py` (printed Initiative), `srd/saves.py` (printed saves) |
| Hit Point maximum reduction | `srd/drain.py`; `hp_max_reduction` on units and character records; Long Rest restore in `adventure/resources.py`; record schema 4 (`record-v3-to-v4`) and manual-save digest version 4 |

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
