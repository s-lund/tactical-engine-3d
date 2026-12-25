# Candidate v3 authoring guide, revision 5

Use the complete supplied v3 schema and guides2–4. This addendum clarifies
semantic obligations; it adds no mechanics, operations or player prose.

## Structural validity is only the first layer

The exported JSON schema describes allowed shapes. Semantic validation also
checks registry-specific requirements, references, ownership, text kinds and
composition. An optional field in the general schema is not permission to omit
it where a supported registered type requires it.

**Every supported SRD trap requires its own nonempty `adaptation` string.** This
includes both Fire-Breathing Statue and Poisoned Needle. Missing, null and empty
values fail semantic validation, even though the general Trap shape permits null.
Describe the source-declared exploration mapping honestly for each trap: its
trigger, affected actors, timing or spatial/reset abstraction as applicable.
Matching the numeric SRD values does not remove the declaration requirement.
A trap's evidence anchor, another trap's adaptation, or a package reward-review
paragraph does not populate this field. Do not invent a new rule to fill it.

This string is authoring metadata. Player text must still use the reviewed
catalog. Every trap keeps its prescribed values, discovery, methods and trigger.

## Behavioral policies and representation

- Preserve the source's light prerequisites. An action may reject before its
  device primitive; error-code wording is not an authored gameplay rule.
- “Nothing paid” requires no currency, XP or item award. A terminal zero-valued
  reward event and no event can both represent that policy if they do not create
  another claim or reopen a settled quest. Do not add a payout to fit bookkeeping.
- Menu dismissal is presentation. Physical retreat uses the declared return
  route and its travel cost. Report any one-click withdrawal/UI requirement that
  the supplied navigation types cannot express; do not invent instant movement.
- Report intended-entry-level metadata separately from actual admission guards.
  Do not turn advisory entry metadata into a source-invented level restriction.

Review all entity declarations, guards, effects, ordered messages, navigation,
callbacks and policy fields against the source before writing the raw output.
Report remaining consumer/presentation requirements without claiming execution.
