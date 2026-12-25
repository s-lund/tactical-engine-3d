import type { SpellChoiceView, SpellSelection } from "./frame";

const fields = ["cantrips", "prepared", "spellbook"] as const;
const editable = [...fields, 'savant', 'land', 'warrior_cantrips'];
const list = (value: unknown): value is string[] => Array.isArray(value) && value.every((item) => typeof item === "string");
const selection = (value: unknown): value is SpellSelection => !!value && typeof value === "object"
  && fields.every((field) => list((value as SpellSelection)[field]));

/** Fail at the API boundary, before a malformed response can unmount the form. */
export function validateSpellMetadata(value: unknown): SpellChoiceView {
  const view = value as SpellChoiceView | null;
  if (!view || !list(view.editable_fields) || !view.editable_fields.every((field) => editable.includes(field))
    || !selection(view.recommended) || ![view.cantrip_count, view.prepare_count, view.spellbook_count].every((n) => Number.isInteger(n) && n >= 0)
    || !Array.isArray(view.options) || !view.options.every((option) => option && typeof option.id === "string"
      && typeof option.label === "string" && typeof option.description === "string" && Number.isInteger(option.level))) {
    throw new Error("Spell choices are incompatible with this app. Restart the backend with the current code, then retry.");
  }
  return view;
}
