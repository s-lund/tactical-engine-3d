# Candidate8 language IDs

This guide supplements [guidance revision 8](../../../../botanical-v8/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v8.md) for `schema_version: 8` and `profile: authored-district-v8`. The [Candidate8 schema](../../../../botanical-v8/packet/docs/adventure-candidates/v8.schema.json) still governs the field.

In a combatant declaration, `second_language` takes a canonical language ID matching `^[a-z][a-z0-9_.-]*$`. For example, the display name **Dwarvish** would be written as `second_language: dwarvish` if the released source chose that language. Use the ID for the language the source actually selects. Add the field only when the creature and released source authorize a distinct second language. Keep display text and the exact spelling of `creature.srd_ref` as supplied.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
