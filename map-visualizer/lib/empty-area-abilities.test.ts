import assert from "node:assert/strict";
import { EMPTY_AREA_ABILITIES } from "./empty-area-abilities";

// Summons and placements must be confirmable on ground that holds no creature.
for (const id of [
  "control_water", "faithful_hound", "faithful_hound_move", "giant_insect", "stone_shape", "arcane_hand",
  "conjure_elemental", "conjure_fey", "conjure_fey_command", "passwall", "guardian_of_faith", "wall_of_fire",
  "secret_chest_recall",
]) {
  assert.ok(EMPTY_AREA_ABILITIES.has(id), id);
}
// A spell that needs a creature target keeps the ordinary target count.
assert.equal(EMPTY_AREA_ABILITIES.has("blight"), false);
