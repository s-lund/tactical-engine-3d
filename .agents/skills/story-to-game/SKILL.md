---
name: story-to-game
description: >-
  Turns a tabletop adventure script, fixture markdown, or openly licensed
  module in story/ into a playable engine adventure, or integrates new source
  with existing adventures. Produces an adventure-specific integration and model
  division-of-labor plan, ingests prose into IR, loads a golden YAML when Part 2
  exists, extends the deterministic world
  runtime, derives assets, and registers a picker scenario. Use when the user
  drops a file into story/, asks to turn a story, script, P&P module, or PDF
  adventure into a game, or mentions fixture Part 1 ingest, adventure IR, or
  Hollowbeck / drowned mill pipeline.
---

# Story to game

Mandatory pipeline for a new **adventure** from `story/` (fixture markdown, GM script, or user-owned / openly licensed PDF). Do not improvise at runtime. Do not convert the SRD itself into a campaign. Character sprites stay on [asset-creation](../asset-creation/SKILL.md). Spells and item abilities stay on [ability-creation](../ability-creation/SKILL.md).

Seam (locked):

```
adventure text --[generative, once, reviewable]--> IR --[deterministic]--> running game
                                                    |
                                                    +--[derived]--> asset manifest --> asset-creation
```

Detail: [reference.md](reference.md). Parser procedure: [parser.md](parser.md).

For a **sandbox setting, campaign folder or staged build**, also read
[settings.md](settings.md). Inventory the whole source, then author and validate
bounded playable increments. Sparse setting material needs a reviewed adventure
design step before IR; extraction alone cannot supply missing gameplay.

## When this skill applies

User drops a source into `story/`, asks to turn a script / tabletop module / adventure PDF into a game, combines source with existing adventure content, or names fixture ingest (Part 1 → Part 2). Force use. Do not skip IR. For a planning-only request, deliver the integration plan without implementing the adventure.

**Out of scope:** unlicensed commercial modules (refuse); SRD skill proficiencies; sandbox `?check=` demos as adventures; converting `rules/SRD_CC_v5.2.1.pdf` into a story.

## Loop

Copy and track:

```
Adventure: <id>
- [ ] Inventory source in story/ (license: original, user-owned, or open)
- [ ] Read current PLAN.md, CAPABILITIES.md, relevant delivery ledgers and learnings; verify required consumers in code/tests
- [ ] Write docs/adventures/<id>/PLAN.md using planning.md: source coverage, reuse/gaps, A/B/C labor, dependencies and acceptance; expose it before implementation
- [ ] For gameplay work, load existing authored runtime YAML; for parser evaluation, withhold source-matched goldens during candidate generation
- [ ] Else ingest source → candidate IR with traceability and independent expectations; follow parser.md for source-only evaluation
- [ ] Resolve source-required unsupported operations and engine adaptations; implement only the needed reusable schema/runtime consumers
- [ ] Write engine-backend/adventure/fixtures/<id>.yaml; validate; resolve every srd_ref
- [ ] Follow text-authoring for new/changed player-facing prose: scene brief, dedicated strong-writing pass, continuity/editorial review, catalog references and current review fingerprints. Declare voice/translation metadata as preparation only.
- [ ] Review reward pacing, party fit and regional plausibility using `docs/equipment-rewards.md`; populate `adventure.reward_review`, explicit regional cache pools and consequence previews. Run `adventure.rewards.validate_rewards` before registration.
- [ ] Review authored interaction and traversal opportunities under the contract below; record suitable opportunities or explain why the source has none.
- [ ] Derive asset manifest; commission via asset-creation; item/spell-like via ability-creation
- [ ] Register catalog + picker aliases (GET /meta/scenarios and GET /game/adventures)
- [ ] Validate structure/rules/rewards and prove declared normal-UI routes, earned progression, recovery and persistence using acceptance.md; inspect affected presentation/yaws
- [ ] Fix defects and rerun affected checks until the declared acceptance criteria pass
- [ ] Update the adventure plan with evidence and retained limitations; maintain root roadmap and prompt/learning records without claiming unrelated backlog complete
```

Complete the declared acceptance scope or report concrete blockers and unfinished tasks. Preserve affected existing adventures, including Mill and Hollowbeck; a smoke check of one arena is not whole-adventure acceptance.

## Integration plan before implementation

Read [planning.md](planning.md) and create `docs/adventures/<id>/PLAN.md` after
source/capability reconnaissance and before runtime edits or image commissions.
This is the adventure's integration backlog, not a copy of the engine roadmap.
Show its path and critical dependencies as an intermediate deliverable, then
continue authorized work; the plan is not an extra approval gate. Ask only about
consequential unresolved source choices or engine adaptations under the repo's
Grill workflow. Existing accepted contracts and pinned rules need no re-grill.

Every task names **A: strong reasoning model**, **B: smaller/less capable model for
bounded work**, or **C: image-capable model/tool**, its prerequisites, deliverable,
acceptance evidence and reviewer. Record reusable work as already available;
schedule only gaps and integration checks. Assign by capability rather than
hardcoded model names. Recording assignments does not launch agents, change model
settings or authorize image generation outside the requested implementation scope.

## Writing and presentation text

Use [text-authoring](../text-authoring/SKILL.md) before finalizing dialogue,
room descriptions, documents, endings and choice labels. Keep source manuscripts
as provenance; runtime prose has one canonical catalog. Assign substantial scene
writing to the strong-writing role, separately from IR wiring. Preserve authored
knowledge boundaries, conditions, rewards and empty locations. Text validation is
part of root verification; it does not replace editorial or normal-HUD review.

## Equipment and rewards contract

For every new or revised adventure, apply the accepted equipment/reward contract in
`docs/equipment-rewards.md` (repo root). Enemies yield their actual recoverable gear,
grouped for optional pickup; do not adapt enemy equipment to the party. Put curated,
party-fitted rewards in occasional authored stashes, bounded by the region's pool.
Review combat and noncombat routes, usefulness to weapon specializations, resource
pressure, XP and money uses; avoid repeated tiny rewards. Preserve essential keys
on reliable routes. Hidden optional caches require persisted party Perception checks;
author meaningful retry conditions. Locks must support appropriate quiet/tool and
noisy/destructive approaches; preview trap and noise consequences before commitment.
Verify weight overflow, ownership, collection once, equipment persistence and
alternate/failure routes. A reward-review paragraph is not playthrough evidence.

Declare the intended party sizes/builds and entry levels, then audit who can
actually collect, carry, equip and activate each useful reward at the level it
is earned. Do not assume a Wizard or the diagnostic quartet. Include regional
pool exhaustion (no useful choice means no filler), living enemies retaining
gear, and missing class/tool access. For item powers, separate personal ownership,
shared stock and eligible bearer; test assignment, transfer, charges, recovery,
destruction and reacquisition where relevant. Reuse accepted item contracts
(e.g. `docs/f2-adventure-rewards.md`); do not generalize the wand's bearer rules to
all items or grant invented powers to plot treasure. Adventure entry must not
refill portable resources, duplicate rewards or overwrite earned equipment.

## Ingest vs runtime

- **Left of the IR** is generative and reviewable. Five-run regression is an **agent procedure** ([parser.md](parser.md)): all five imports must pass independent source expectations, including structural diff where a source-matched golden exists. CI does **not** call an LLM.
- **Right of the IR** is deterministic. `WorldSession` consumes YAML. No runtime improvisation.
- `srd_ref` resolves against the PDF named in `rules/README.md` (today `rules/SRD_CC_v5.2.1.pdf`) or **fails loudly** with the offending name. Do not substitute a similar monster from memory.

## Scripts

Run from repo root (forward slashes):

- `uv run --project engine-backend --locked python scripts/intake_source.py story/<source-folder> --output docs/adventures/<id>/intake` — mixed Markdown/TXT/RTF/PDF inventory and anchored extraction; maps/unsupported input remain explicit review items, not inferred IR. Add `--check --review docs/adventures/<id>/coverage.json` to check reproduction and authored coverage.

- `python .agents/skills/story-to-game/scripts/extract_part.py story/fixture-drowned-mill.md 1` — Part 1 prose
- `python .agents/skills/story-to-game/scripts/validate_ir.py engine-backend/adventure/fixtures/drowned_mill.yaml`
- `python .agents/skills/story-to-game/scripts/structural_diff.py <candidate.yaml> <golden.yaml>`

## Architecture locks

- Backend owns world state, English action labels, log headings, clock day count, XP. Visualizer paints lists only.
- Picker: Credits → menu → scenario list. `?adventure=` / `?check=` skip the picker.
- Presentation: [PLAN.md](../../../PLAN.md) **P — Controls, readability and art** and [presentation contracts](../../../docs/presentation-work.md).
- Visual checks: [visualizer-playwright](../visualizer-playwright/SKILL.md) — prefer MCP server `playwright`, then its documented fallbacks; never Cursor IDE browser.

## Interaction and traversal review

For new or revised adventures, review places where locks, traps, accessible
pockets, usable objects, climbing and jumping fit the authored setting. Add
suitable opportunities during ingestion, before runtime; do not improvise them
while playing or force every opportunity type into every room. Declare positions,
reachable targets, required tools, DCs, contents, success/failure consequences,
retry policy and traversal distances/heights in executable IR. Use the typed
`Encounter.interactions` contract for supported combat interactions. Preserve
ordinary Action choices and Thief Fast Hands Bonus Action choices. Second-Story
Work improves declared climbing/jumping routes, not arbitrary scenery traversal.
Review every hazard on a route from both sides. If the room beyond is a dead end,
offer the same search/disarm response there, or record a forced return trigger as
an explicit reviewed decision. Blackmarsh's statue passed contract, import and
route review with its response on one side only (BM16 record).

Pocket contents must be accessible loose items. Worn armor and equipped weapons
remain on the creature; actual recoverable equipment still produces normal
post-combat salvage. Keep essential keys on reliable routes and prevent duplicate
loot through interaction, encounter reset or salvage. Verify a normal hero and
a Thief, insufficient resources/tools, failure, cancellation, repeat attempts,
and encounter-to-exploration persistence. Record unsupported source requirements
rather than dropping them or counting metadata-only declarations as playable.

Declare the actual ability/skill/tool check; do not default every obstacle to
Athletics. Author light sources, carried supplies/fuel, rests, costs and clocks
where the source relies on them, using supported operations. Narrative injuries,
noise tags, appearances or painted water do not imply mechanical penalties,
disguises or swimming routes. For relevant NPC reactions to disguise, suspicious
sounds, visible casting, lighting, theft or hostile acts, declare triggers,
witnesses, recognition checks, consequences, persistence and reset rules. Record
missing consumers as dependencies; descriptive metadata grants no social success.
See `docs/f3-class-spell-paths.md` and `docs/f4-adventure-limitations.md` for bounded
existing implementations; W4 in root PLAN.md remains broader unfinished work.

## Acceptance

Read [acceptance.md](acceptance.md) when defining the plan's evidence matrix and
again before closeout. Schema validity, catalog registration, seeded feature
checks and existing-adventure acceptance each prove different things. Keep
source-import readiness separate from the playability of authored runtime YAML.
