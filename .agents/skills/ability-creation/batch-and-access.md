# Batch abilities, spell access, and interrupts

Use for class progression, spell selection, passive features, and Reactions.
Mechanics still come from the PDF named by rules/README.md, not this document.

## Establish and track the batch

Record accepted scope: character level versus spell level, classes, subclass
choices, demo versus saved-character behavior, and explicitly deferred work.
List every requested feature with its source section and separate statuses for
contract, resolver, access/progression, art, and tests/visual evidence. Reuse a
shared contract for identical rows, but enumerate every feature's differences.

Audit backend models, actual resolver branches, persistence, and maintained tests
before claiming a primitive exists or is missing. Cite paths and the audit date.
Check failures independently: catalog entry, enabled control, resolver, and live
visual are different evidence. Do not count disabled spells as completed.

## Spell-access contract

Read each class's Spellcasting entry and Features table. Record:

- Legal class lists and spell levels, cantrip counts and replacement timing.
- Learned/prepared counts by character level; Wizard spellbook contents and
  additions separately from preparation; always-prepared subclass grants.
- When changes become legal: creation, level gain, Short/Long Rest as specified.
- Player choice UI and backend validation, including uniqueness, class membership,
  count limits, ownership, and rejection before any resource or clock mutation.
- Legacy records and existing adventures; saved choices must not silently expand
  to a demo catalog or disappear during encounter reconstruction or checkpoint load.
- Durable spell selections versus temporary slots, uses, effects, and rest state.
  Selection changes must not replenish resources.
- Explicit demo access, independent of saved-character access. A demo loadout name
  on a legacy saved character is not authorization to grant the whole catalog.
- Scroll transcription only if requested; otherwise record it as deferred. Do not
  grant an entire spellbook to simulate learning.

Use the source's terminology: do not impose a remembered known/prepared class
distinction from another edition. Surface disabled/unimplemented options honestly.

## Passive and Reaction contracts

For passives, specify trigger, eligible roll/effect, stacking, duration, and how
the player observes the result. Test the qualifying and nonqualifying paths.
An active icon, cast intent, and travel sheet may be n/a with a concrete reason.

For optional Reactions, agree the interaction policy only if unresolved. A paused
choice must be owned by the backend: stable pending id, eligible actor, displayed
roll/trigger, Use/Skip, resource validation, and continuation. Prevent unrelated
actions while pending; duplicate/stale choices must not spend twice or replay the
trigger. Consider multiple eligible reactors, refresh, and save restrictions.
Do not invent a client-only interrupt or silently auto-spend optional resources.

For target allocation, expose backend legal recipients and limits; validate the
whole choice atomically before spending. Editable recommendations must not remove
the player's legal choices or override their submitted allocation.

## Evaluation

When asked to evaluate this skill, keep short observations with evidence: useful
instruction, friction/failure, suggested revision, and whether it was verified.
Separate workflow validation from completion of the features it authors. Update
the canonical skill in `.agents/skills/` when edits are authorized.
