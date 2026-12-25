# Candidate8 additive narration

Use this clarification with the Candidate8 contract and the released source,
catalogs and supplements. Read each asset's approved context as well as its
text kind. A physical base required on entry and revisit must remain visible
in every source-required state. Approval of a warning does not establish that
it contains the complete room description. [Candidate8 contract](../../../../botanical-v8/packet/docs/adventure-candidates/authoring-guide-candidate-v8.md)

The description consumer returns one TextRef. It selects the first matching
description variant, otherwise the fallback. A matching variant replaces the
scalar description, including its base. Several matching variants do not
concatenate. Candidate8 names these types `Display` and `DisplayVariant`.
Use variants for source-authorized complete alternatives and retain their
authored priority. [Scalar and Scene field guidance](../../../../botanical-v8/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v7.md#scene-text-and-action-shapes)

When the source requires a base plus a conditional warning or other additional
paragraph, retain the base description and put the additional TextRef in an
ordinary Scene's `paragraphs`. Put its complete predicate in that Scene's
`requires`. Each independently eligible paragraph needs its own Scene when
its eligibility differs. Each list element is a TextRef, so the predicate
belongs on the containing Scene. An ambient Scene uses `speaker: null` and
can have `actions: []` when it has paragraphs. [Scene fields](../../../../botanical-v8/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v7.md#scene-text-and-action-shapes)

Preserve every source-required warning predicate, including applicable actor
outcomes, admission, light, visibility, encounter method and work stage.
Select predicates for the complete claim made by the approved paragraph.
Moving a warning into a Scene retains its source eligibility and the base's
own disclosure boundary. Projection reads the declared state. Gameplay
consequences retain their authored Actions or talk consumers.

The following two objects validate separately as `Display` and `Scene`.
For this fictional example only, assume the source already declares
`loc.fiction.room` and `flag.fiction.warning_active`, requires the base on
every eligible view, and gives the warning exactly the flag predicate below.
Its approved catalog supplies the two fictional narration TextRefs. A complete
candidate must supply those declarations and its actual source evidence.

```yaml
fallback: {text_id: fiction.room.base}
variants: []
```

```yaml
id: scene.fiction.room_warning
evidence:
  - source: source.fiction
    anchor: "# Ambient narration"
    derivation: authored
location: loc.fiction.room
speaker: null
requires:
  op: flag
  flag: flag.fiction.warning_active
  value: true
paragraphs:
  - {text_id: fiction.room.warning}
actions: []
```

| Fictional flag | Selected description | Additional paragraph |
| --- | --- | --- |
| false | `fiction.room.base` | none |
| true | `fiction.room.base` | `fiction.room.warning` |

Description fallbacks and variants accept approved `narration`. Scene
paragraphs accept approved `narration`, `message`, or dialogue matching the
Scene's speaker. A usable text kind also needs the right location and state
context. Choose from the released catalog membership and preserve review
fingerprints. Source-required prose missing from the available text or
representation remains an explicit authoring gap. [Text slots](../../../../botanical-v8/packet/docs/adventure-candidates/authoring-guide-v6.md)

Owned locations and imported locations retain distinct attachment rules.
For an owned location, its own `description` supplies the variants and
fallback. An `imported_descriptions` row instead targets an exactly imported
location and has variants without a fallback. Its matching variants precede
the owner's variants and fallback, replacing the owner's selected description.
With no extender variant matching, the owner's selection applies. These
override predicates retain the existing own-state restrictions. Additional
narration at an imported location belongs in an ordinary eligible Scene
attached to that declared location, using the extending package's approved
text and permitted references. Importing a location grants no ownership of
its base, state or catalog. [Imported description contract](../../../../botanical-v8/packet/docs/adventure-candidates/authoring-guide-v6.md#version-5-additions)

Keep each paragraph attached once for its intended eligibility. The view
deduplicates identical TextRef IDs across the selected description and eligible
Scenes. It does not compare prose under different IDs or reconstruct omitted
base text. Inspect overlapping Scene guards, repeated source lines and the
selected description together. Preserve an approved paragraph's complete
meaning when deciding whether it is a replacement or an addition.

Review false and true warning states, overlapping predicates, first entry and
revisit, and any source-required light, actor and admission boundaries. Type
validation checks the fragments' shapes. Full candidate validation checks
reference ownership and approved text membership. Source review and runtime
projection establish that the required base and every eligible warning
actually appear together. A later generation procedure requires its own
reviewed packet release and fresh source-only outputs.

This frozen supplement retains the inherited Candidate8 scalar and Scene field guidance linked above. Packet review and dispatch evidence belong to the coordinator records.
