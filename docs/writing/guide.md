# Player-facing writing guide

## Voice and purpose

Default to concrete, restrained low fantasy. Adventure briefs may vary the tone;
preserve a shared clarity of controls and consequences. Narration uses present
tense and describes what the party can perceive. Do not dictate feelings or
invent thoughts for player characters. Endings report the selected outcome.

Give a room one or two distinctive details and clear orientation. Avoid adjective
stacks, repeated damp/dark/dread motifs and an ominous closing sentence in every
room. Mention a usable feature clearly when it is already visible; do not reveal
hidden loot, routes or identities early. Account for revisits: a static paragraph
must not claim the wheel is silent after the party restores it. Put changing
facts in engine-selected variants rather than asking prose to predict state.

Dialogue is an attempt to do something: bargain, evade, reassure, threaten, ask.
Write the conversation together, including choices and information gained, so
characters answer what was actually asked. Distinguish an NPC's belief or lie
from established fact. Do not make every speaker eloquent or equally terse.
Characterization belongs in profiles; emotions and intentions belong to each line.

UI labels, errors, objectives and rules explanations prioritize precision. A
choice label must match its actual effect, cost and reversibility. Do not turn
an intent summary into quoted player speech or silently make the protagonist voiced.
Rules terminology follows the canonical source and existing supported mechanics;
editorial improvements cannot invent abilities, penalties, interactions or rewards.

## Working lengths

Aim initially for 25–60 words per room paragraph, 10–45 per dialogue turn and
30–70 per ending beat. These are editing prompts, not automatic rejection limits.
Split a long scene into coherent turns only if its existing gameplay timing and
knowledge boundaries permit it. Check actual HUD wrapping and scrolling.

## Canonical terms and localization preparation

Keep names and mechanical terms consistent with their declared identities. Use
the exact authored actor/name mapping; a display name is not an ID. A future
glossary may give each locale an appropriate spelling, grammar and pronunciation.
Keep accented speech readable; convey most accent through performance notes.

Each asset is one complete message with a stable semantic ID. Do not reuse a
single ID merely because two English strings currently match: context may differ.
Do not rename an ID for copy edits. Source locale is currently `en`; locale
selection and translation are not implemented. No ad-hoc placeholder interpolation
is added by the catalog resolver. Dynamic messages remain with their current
consumer until a typed, plural-aware formatting contract is implemented.

When localization is commissioned, retain whole messages and named typed
parameters, use a proper plural/grammar-aware message system, and give translators
the scene, speaker, constraints and source digest. An English phrase assembled
from fragments is not an acceptable cross-language contract.

## Review checklist

- Are names, facts, route instructions, numbers and knowledge timing accurate?
- Does the line work on every branch that can reach it, and on revisits?
- Does the character sound distinct and have a clear immediate intention?
- Does the prose promise an action, rescue, reward or discovery the engine lacks?
- Can a reader find the actionable information without losing the atmosphere?
- Does delivery describe creative intent without assuming a speech provider?
- Has the text been read aloud as an editing exercise and inspected in context?

Use `docs/writing/mill-pilot.md` and `content/text/drowned_mill.yaml` as the first
worked brief, review and approved examples. Do not imitate Wren's manner for every
NPC. Preserve required attribution via the repository's NOTICE for SRD-derived text;
source manuscripts and historical evidence remain provenance, not editable duplicates.
