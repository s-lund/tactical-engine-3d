# Candidate7 source authoring

Use `schema_version: 7` and `profile: authored-district-v7`. The
[exported schema](v7.schema.json) gives the complete strict shape. All
[candidate6 authoring requirements](authoring-guide-candidate-v6-bm26b.md) continue
to apply, together with the bounded semantics below. The
[candidate7 contract](../adventure-candidates-v7-bm30a.md) defines these additions.

Keep source declarations and their reviewed LF pins exact. Every entity needs
evidence grounded in the supplied source. Reference declared own IDs and the
explicit imported surface. Dependency declarations are attach/read points;
actual pinned-package composition must prove their identities, locations, facts,
quest states and transitive sites. Imported state cannot be written.

Use the approved catalog and additive supplements declared in the reviewed
packet. A text reference's kind and meaning must match its slot and source
anchor. In particular, fact text requires a truthful observation message and
ordinary attack confirmation requires a message describing that source action.
Source names, unrelated observations or different outcomes do not supply those
meanings. Request a separately authored and reviewed addition when no supplied
text asset truthfully fills a slot. Do not invent new player prose inside IR or
change a frozen catalog.

## Existing quest milestone

An earned nonterminal milestone may use an existing own quest as its owner when
the reviewed source mapping assigns it there. Set all event variants'
`quest_status` to null and leave `consumes_source` null. Claiming that milestone
preserves its owner quest status; do not add an owner transition to its result.
The event is still payable once, across all mutually exclusive variants.

For terminal settlement, every variant instead names a real terminal owner
status and its result atomically transitions that owner to the declared status.
Do not mix terminal and milestone variants in one event. Do not invent a new
quest or encounter to hold a milestone. Preserve the source's actual earning
conditions; milestone ownership itself adds no active-only gate.

## One attempt with a failure encounter

For a reviewed check whose failure actually starts a fight, use the ordinary
SkillCheck fields with `kind: encounter_check` and required `failure_encounter`.
Bind it to the actual own encounter at the action location. Preserve the reviewed
ability, skill, DC, positive duration and one-party-attempt policy. Supply its
truthful reviewed confirmation message. Navigation and mirrors are forbidden.

Each alternative in `requires` must include the target's unresolved status. If
that target has `alerted_flag`, every alternative also requires the flag false.
Dark checks need active carried light for the whole authored duration.

Success contains exactly one peaceful-resolution effect for that same target.
Failure effects are empty; the typed consumer starts the real failure encounter
after charging the check's time. Result messages may report the source outcome.
Do not duplicate the start, reward or alert as authored effects. Ordinary
SkillCheck still cannot start combat; ordinary attack actions remain fixed,
confirmed, local and sole-effect starts.

## Shared alert latch and object noise

An encounter's optional `alerted_flag` names one own initially-false flag. Only
the engine writes it when the actual encounter starts. Authors may read it in
prerequisites, but cannot write it with SetFlag or use it as a greeting flag.
One latch belongs to one encounter. Source-defined object/container noise and
the typed check failure refer to that actual same encounter when appropriate.

Preserve candidate6 HP-owned object definitions, key-source identity, optional
contents collection, exact defenses and real selected-hero operation. Its noise
metadata already declares the actual fight; add no duplicate start effect.
An owned object may declare noise in the encounter's own room. `noise_locations`
lists additional own rooms and excludes the encounter's own location. Ordinary
containers retain their existing additional-room noise requirement.

## Authoring check

Run `scripts/adventure_candidates_v7.py static-validate` on the original authored
file with the supplied input/contract freeze arguments. Read the exact static
result. A successful authoring check reports runtime admission and composition
not performed. Installed consumers, actual dependency composition, transactions,
RNG/checkpoints, saves, battle outcomes and playable acceptance are later
integration gates. Do not claim those from schema validity or catalogs.

## Rules attribution

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
