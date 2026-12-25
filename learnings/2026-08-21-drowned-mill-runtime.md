# Drowned Mill fixture 001 — world runtime

Date: 2026-08-21

## What shipped

Hand-fed Part 2 IR for *The Drowned Mill of Ashgate* (`story/fixture-drowned-mill.md`). No parser. Backend `WorldSession` is the source of truth. The visualizer only paints `world.actions`, overlays, and existing combat lists.

## Root cause / design notes

- **Seam:** IR is deterministic input. Dialogue lines use IR `intent` + knowledge `text`, not invented lore (Part 5 gaps stay empty).
- **Quest flag `flag.knows_kessel`:** Part 2 only writes it from Wren. Acceptance check 9 requires finishing without talking to Wren. Runtime also writes the flag from the ledger, bandit surrender, or reciting the crossings — same fact, other sources.
- **Cover / elevation:** Not the SRD Cover slice. Bandit ledges are `elevation_tiles`; water is Difficult Terrain already in the engine; grain sacks reuse bush sprites (no LOS block). Half Cover +2 AC is still on PLAN.md.
- **Undertow:** Expressible as combat playback `attack_name: "Undertow"` plus `escape` (contested Strength, SRD D20 Tests). Restrained ⇒ Speed 0. Full Restrained attack-roll Advantage/Disadvantage is not wired.
- **Sprites:** `scavenger_dog` / `river_bandit` / `kessel` reuse skeleton / goblin spear / fighter sheets until the derived manifest is commissioned through the asset-creation skill.
- **Food:** Party kit `item.ration` (not an IR item) so Wren’s `item_of_type.food` branch is playable. Promise-escort still works without it.

## Verify

`uv run pytest` in `engine-backend`. Visualizer: `http://localhost:3000/?adventure=drowned_mill` with backend `:8000`.
