# Godot client: findings from the regions of the Blackmarsh campaign (from 26 December 2026)

Step 7, parts B to H of [prompts/1-game-to-godot.md](../prompts/1-game-to-godot.md). State and tests:
[game-godot/PROGRESS.md](../game-godot/PROGRESS.md). The districts are in
[2026-12-26-godot-campaign.md](2026-12-26-godot-campaign.md).

## How to add a region

- `game-godot/scripts/region.gd` has what `regions/shared.tsx` has. A region is a file that extends it
  (`borders.gd`: tags, groups of choices, pages of the ledger), its name in `READY` and a line in `make`.
- `scripts/regionplay.gd` needs its list of goals, its ways and its fights; `tests/same_campaign.mjs`
  needs a player for each part.
- Everything a region sends has the same shape: `{type: "regional_arc", arc, method, params}`. The
  launcher, the way home, part 2 and conceding use it too.

## Faults of the server, written down and not changed

- **A fallen hero stays unconscious for good after "Accept defeat and regroup" or "Withdraw & Regroup".**
  `recover_all_downed_to_1hp` in `campaign_arcs.py` (`_apply_resource_delta`) sets the hit points to 1 and
  leaves the conditions `downed`, `incapacitated`, `prone` and `unconscious`. A long rest then gives back
  all hit points and not the consciousness. `srd.dying.recover_consciousness` is what a fight calls when
  somebody is healed (`Game._stand_up`). All seven regions use this path.
  Seen in Borders with one hero down (level 7) and with the whole party down (level 5): in the next fight
  those heroes have no action and no tile to go to. When the whole party is unconscious, the castle offers
  "Long Rest" and refuses it with `eligible_exploration_party_required`, so the expedition cannot go on.
  After a won fight a fallen hero stays down at 0 hit points too (seen with the fighter after the prowling
  trolls), and a rest in the camp skips whoever is at 0 (`rest_recovery`, read in the code).
- Inside a region the server lists the ordinary services (supplies, light, healing, utility spells, rest,
  changes of equipment) as possible and refuses every one: "Return to Castle Blackmarsh from the active
  borders regional arc before performing this action." (`_require_ordinary_intent_compatible` in
  `adventure/campaign.py`). In its fights "Light & supplies" is refused with
  `finish_active_arc_combat_first`. New levels and choosing spells work.
- Offered and refused in Borders: settling the signal watch after its time (`clock_already_expired:…`),
  the sabotage of the baggage after Sigrun's march is over (`sigrun_clock_expired_defend_blackoak_palisade`),
  the way back from Jorvik to Inuacus Keep (`unsupported_slice2_destination:…`).
- Names: that way back is called "Return to loc.bmb1.inuacus_gate (3 hex)". In part 2 the way to Blackoak
  is called "Return to Blackmarsh Borders — Bright Ruins, Brigand March & Jorvik Court", in part 1 the way
  to the harbor "Return to Blackmarsh Borders — Northern Watch & Trolls".
- On entering part 1 the party stands at the harbor, and the message describes the landing on the island.
- Labels contain words of the planning: "Live 3D Tactical Battle", "K3 Camp Rules", hex numbers,
  "Traveled 1 hexes".

In the browser version only: under Sigrun's march it lists the forces of all regions as brigands, ten clocks
stand there with their ids, and rumors that nobody has heard are there with their whole text.

## The client

- **The ledger must not have a fixed height.** With seven choices in the column it was too tall, with two
  it left a hole. It now takes what the choices leave free, between a quarter and just under half of the
  window, and measures again whenever they change (`District._fit`).
- **Taking a picture waited forever** when somebody had minimized the test window, because Godot does not
  draw then. `cli.gd` asks for one picture by force in that case.

## The scripted player

- When every hero does nothing but end the turn, look at the conditions of the units first. The player had
  played on with four unconscious heroes for six fights, and it looked like a fault of the script.
- Trolls of part 1 beat a party of level 5 to 7 that only strikes. The script heals with a spell for
  the whole party when somebody is low, throws spells, saves before every fight and loads that save.
- Trying several times costs hours when one fight after the other runs. Each part has a party and a server
  of its own, so mouse and keyboard, part 1 and part 2 play at the same time.
- **Order matters in Jorvik.** The fight at Lord Maracan's court is offered only while the quest at the
  court is open. Whoever sends the envoy or settles the matter first never sees it, so the script goes
  to the manor before the envoy.

## A fight the server cannot finish

- Once in about fifteen long games the server refused to go on in the middle of an enemy's turn, in the
  Hall of oaths: `native_elapsed_actual_same_interval_combat_replay_required`
  (`rebind_native_combat_after_revival_restore` in `game_botanical_scene_elapsed.py`). Every further
  confirmation got the same answer, and afterwards the server no longer had the fight open. What sets it
  off was not found out; the check compares the clock and the round of a fight that is replayed, so a
  change of round in between is a likely reason.
- Both clients keep the way to the menu closed while something is being played. Here that lasted forever,
  and the only way out was to close the game. In Godot the menu now opens as soon as a confirmation has
  been refused six times (`battle.stuck`), and "Restore precombat checkpoint" brings the party back to the
  place before the fight. Checked with a copy of that very expedition. The browser version still hangs.
