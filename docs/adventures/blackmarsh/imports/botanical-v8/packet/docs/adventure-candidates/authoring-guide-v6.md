# Candidate authoring guide, revision 6: the rules validation enforces

Use with the complete schema of the candidate version you write and the earlier
guides. This revision adds no mechanics, operations or player prose. It states
in words every semantic rule that the v2 to v5 validators and package
composition enforce, so an author never has to discover one by failing. It was
written by reading the validator code (BM21 revision 2). Where an earlier guide
already explains a rule, this list repeats it briefly.

The JSON schema gives only shapes and defaults. A field that the schema allows
can still be refused by one of the rules below.

## Discovery and presentation

- **Every `map_layer: interior` location must have `initially_known: false`.**
  Interior rooms are discovered by visiting them; the profile has no other
  discovery rule.
- Source prose about what a map, plan or picture *shows* (for example "the
  public map shows only the stair") is presentation. It is delivered by map art
  and integration bindings, not by `initially_known`, and needs no candidate field
  beyond the site's map asset request. Report such a requirement as
  presentation; do not encode it as discovery state.
- A site's `map_asset` must name a declared asset whose role is `town_map` or
  `site_map`. An asset's `subjects` may name only this package's sites,
  locations or actors.

## Identity, imports and evidence

- Every `id` is unique across all tables of the package, and across every
  package in the campaign at composition.
- One `extends` entry per dependency package; a package cannot extend itself.
  Within an entry, imported IDs are unique, and no imported ID may also be
  declared by this package or imported twice.
- An imported location's `site` must be one of that entry's `sites`, or (v5) a
  site the dependency itself imports. An imported actor's `location` must be an
  imported location. Imported quest `states` are unique.
- Composition proves every import against the pinned dependency: the ID exists,
  with the same site, name label, actor location, and the listed quest statuses
  and (v5) facts. The dependency must be an earlier pinned package at exactly
  `package_version`.
- `sources[].path` is repository-relative POSIX (no drive, backslash, `..` or
  leading `/`). Every `evidence[].source` names a declared source.
- `text_catalog` equals the catalog's own ID; every referenced text is approved.
  Text IDs and speaker profiles are unique across the campaign's catalogs, and a
  reused speaker profile must be identical to its owner's.

## Text slots

Each slot accepts only these catalog kinds; dialogue must belong to the slot's
speaker.

| Slot | Kinds |
| --- | --- |
| Package `title`; site, location, actor, item, trap, container, quest `title`, action `label`, stock bundle `name`, `accept_defeat.label` | `label` |
| Quest `objective` | `label` or `message` |
| Fact `text`, action `confirmation`, `accept_defeat.confirmation`, trap `trigger_message`, `warning.text`, `exhausted_message`, container noise `warning` | `message` |
| Location description `fallback` and `variants[].text`; imported description variants | `narration` |
| Result `messages[].text` | `narration`, `message`, `ending`, `document`, or `dialogue` of the action's `speaker` |
| Scene `paragraphs[]` | `narration`, `message`, or `dialogue` of the scene's `speaker` |
| Scene `greeting.text` | `dialogue` of the scene's `speaker` |
| Document `text` | `document` |
| Route `outbound_label`, `return_label` | `label`, or exactly the imported destination's name label |

## Conditions

- An `all` may not require two incompatible values of one thing: the same flag,
  quest (no common status), item source state, encounter status, carried light,
  attempt, cache, `facts` count range, campaign fact, trap armed state, trap tier
  found, container open or taken.
- `quest_status` uses statuses the quest declares; for an imported quest, only
  statuses listed in `extends`. `facts` names own or imported facts. `attempted`
  names the `attempt` of exactly one skill-check action. A skill check's
  `ability` must be that skill's SRD ability.
- `trap_status` (success selector) appears only in result-message `when`.

## Quests, rewards and settlement

- `giver` is an own actor or (v5) an imported actor. `states` are unique;
  `initial` is declared and not terminal; `terminal` and `required_success` are
  declared statuses; every `required_success` status is terminal.
- Only own quests are transitioned, never from a terminal status.
- Each reward event has exactly one owner: a quest (`quest` set) or one
  encounter (`reward_event`). Encounters cannot share an event, and an
  encounter's event cannot name a quest.
- An action never claims an encounter's event; the encounter's combat callback
  or peaceful resolution pays it.
- For a quest event, each variant's `quest_status` is a terminal status of that
  quest, and the result that claims a variant must also transition the quest to
  that status. With `consumes_source`, the same result must also
  `consume_source` that source. These event fields are cross-checks that the
  result's own effects satisfy; they are not separate operations.
- Without a quest owner, variants have no `quest_status` and the event has no
  `consumes_source`.
- Reachability: under a relaxed check from `entry` (light, party level and
  imported state assumed possible), every `required_success` status must be
  producible. A circular gate fails.

## Locations, routes and placement

- Actors, item sources, caches, encounters, obstacles, documents, traps,
  containers and shops stand at own locations. Actions, scenes and services may
  stand at own or imported locations.
- A route joins two different locations, at least one of them own. `kind: local`
  exactly when both ends are in the same site; crossing sites needs `passage` or
  a charter route.
- Speakers of actions and scenes stand at that location.
- An actor may omit `name` only if it is a non-speaking exact-creature combatant
  and not a quest giver.

## Actions and scenes

- `trigger: combat_resolved` exactly when `encounter` is set. That callback
  stands at the encounter's location and resolves exactly its own encounter,
  with `method: combat`. Only such a callback resolves by combat; peaceful or
  departed resolution is a player action. Resolution is local.
- A start of combat is a confirmed, fixed, player action at the encounter's
  location, and `start_encounter` is its only effect.
- One result writes each thing at most once: a quest, flag, campaign fact,
  reward event, item source, cache, trap, container or service.
- `pick_lock` and `force_container` are the only effect of their result. Do not
  put a static confirmation on forcing a container with noise; the engine
  previews the noise. `take_container` only for `contents_policy: take_action`.
  Container interaction and service use are local; every service is offered by
  some action.
- Trap search and disarm are player actions at the trap's location. For a v4
  `route_ends` trap a mirror may stand at the other end; a v5 trap's actions
  stand at either end of its route directly, never as mirrors.
- Revealing an item source in a `dark` location, and inspecting a cache
  anywhere, needs a once-only action of at least one round whose every
  alternative requires active carried light with `minimum_rounds` at least the
  action's duration. Reveals and pickups are local; deliveries may be elsewhere.
- `navigation` actions are free: player, fixed, zero duration, not once-only,
  no confirmation, no effects and no messages. Document navigation targets a
  document that is portable or at the action's location.
- A scene has paragraphs or actions. Its actions are local, player-triggered and
  listed once. `on_talk` needs a speaker and never leaves a terminal status.
- A `greeting` uses its own flag, declared `initial: false`, unique to that
  greeting and never read or written anywhere else.

## Encounters

- `reward_variant` exists in its event. Each combatant actor is an own actor at
  the encounter's location and appears in only one combatant slot in the whole
  package.
- Combatants stand inside the grid, on distinct squares, and outside the 3×3
  player deployment zone (centred on the `approach` edge).
- `noise_locations` are unique own locations other than the encounter's own.
- An exact creature (`kind: srd`) must have an implemented stat block, and its
  `recoverable_gear` may list only items in that block's Gear.

## Traps, containers and shops

- A registered SRD trap must match its registry entry exactly (save, damage,
  dart count, success rule, condition, discovery thresholds, reset and firing
  limit, disarm methods) and declare a nonempty `adaptation`. Tier and method
  IDs are unique; every `requires_tier` and `warning.tier` is a declared tier.
- A route trap stands at one end of its route and targets
  `all_living_heroes`. A lock trap is its container's declared `trap` and
  targets the triggering hero. `access: route_ends` needs a route trigger.
- The v5 options (`damage.count`, `on_success: no_damage`, `reset:
  rearm_until`, `max_triggers`, `exhausted_message`, `method: no_item`) belong
  only to v5 registry traps. `rearm_until` requires `max_triggers`; no other
  reset may set it.
- A container lock is DC 15. A container's noise encounter lists that
  container's location in `noise_locations`.
- A shop keeper stands at the shop; stock items are unique; a bundle needs its
  reviewed `name`; any other item needs a single SRD price and no `name`.

## Version 5 additions

- Imported `facts` are read-only: listed once, never also declared or imported
  under another kind, never written by `learn`.
- An imported description names an imported location, one entry per location;
  its variants use narration and read only this package's own declared state
  (no imported state, carried light or party level). The same applies to
  `rest.requires`.
- In a campaign, only one package may declare an `accept_defeat` with
  `scope: campaign`.

Format validity still does not prove source fidelity, balance, presentation or
persistence. Report every requirement that remains unrepresentable.
