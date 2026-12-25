import assert from "node:assert/strict";
import { validateSpellMetadata } from "./spellMetadata";

const response = { editable_fields: ["cantrips", "prepared", "spellbook"], cantrip_count: 0, prepare_count: 0,
  spellbook_count: 0, options: [], recommended: { cantrips: [], prepared: [], spellbook: [] } };
assert.equal(validateSpellMetadata(response), response);
for (const broken of [null, {}, { ...response, editable_fields: undefined }, { ...response, recommended: {} },
  { ...response, options: [null] }, { ...response, prepare_count: -1 }]) {
  assert.throws(() => validateSpellMetadata(broken), /incompatible/);
}
