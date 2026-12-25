# BM21 generator run 01: generation report

Raw output of the fresh-context generator for `blackmarsh_undercastle_l2@1`.
Outputs in this directory:

| File | Role | SHA-256 (as written, LF) |
| --- | --- | --- |
| `candidate.yaml` | Raw candidate, 3,193 lines | `d9e9144c0a7ee32a72e8abd8fd591f540df14556dce0d3fef4f8a3cbeee0c6e0` |
| `serialize_candidate.py` | Serialization helper (standard library only; imports nothing from the repository) | `5123f4602d02cd08ed85127fa9113aeabb77e82eace43bdaacf4e0b20a86ee59` |
| `generation-report.md` | This report | not self-hashed |

The candidate was produced by running the helper, which builds the document as
Python data and writes YAML in UTF-8 with LF newlines. No repository validator,
test, CLI or evaluator was run. No validator or evaluator feedback was used.

## Model identity and settings

- Model: Claude Opus 5.5, model ID `claude-opus-5-5`, as stated in my system
  context. Knowledge cutoff stated there: June 2026.
- Harness: a Claude Code subagent (Claude Agent SDK). The parent agent launched
  it with the run-01 task. I launched no further agents.
- Sampling settings (temperature, token limits, reasoning effort): not exposed to
  me. I do not report values I cannot see.
- Date in context: 2026-10-01. Platform: Windows 11, Git Bash and PowerShell.

## Isolation statement

This was a fresh context on a shared filesystem, not OS isolation. The harness
injected the following into my context before I made any tool call. I did not
read them with a tool, but they were visible:

- The project instructions `CLAUDE.md` / `AGENTS.md` (repository map, workflow
  rules, SRD notice).
- The user's auto-memory index (two one-line entries about Playwright and sprite
  art).
- A git status snapshot. It named modified and untracked paths, including
  `scripts/verify.py`, `scripts/undercastle_extension_surface.py` and this
  `imports/undercastle-l2/` directory, plus five recent commit subjects. I opened
  none of these except the packet copies listed below.

None of that context contained oracle, fixture or implementation content. I did
not use it as generation input beyond the task instructions.

## Files read

All reads were from the packet copies under
`docs/adventures/blackmarsh/imports/undercastle-l2/packet/`, except the first
two files. Every file was read in full. The catalog was read in two parts
(lines 1–826 and 827–1259). The schema was read in four parts (lines 1–1250,
1251–2500, 2501–3750 and 3751–4880).

1. `docs/adventures/blackmarsh/imports/undercastle-l2/run-01/prompt.md` (the frozen instruction)
2. `docs/adventures/blackmarsh/imports/undercastle-l2/packet/manifest.json`
3. `packet/docs/adventures/blackmarsh/UNDERCASTLE_L2.md`
4. `packet/docs/adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md`
5. `packet/content/text/blackmarsh_undercastle_l2.yaml`
6. `packet/docs/adventure-candidates/v5.schema.json`
7. `packet/docs/adventure-candidates-v2.md`
8. `packet/docs/adventure-candidates-v3.md`
9. `packet/docs/adventure-candidates-v4.md`
10. `packet/docs/adventure-candidates-v5.md`
11. `packet/docs/adventure-candidates/authoring-guide-v2.md`
12. `packet/docs/adventure-candidates/authoring-guide-v3.md`
13. `packet/docs/adventure-candidates/authoring-guide-v4.md`
14. `packet/docs/adventure-candidates/authoring-guide-v5.md`
15. `packet/docs/adventures/blackmarsh/opening-extension-surface.json`
16. `packet/docs/adventures/blackmarsh/undercastle-extension-surface.json`
17. `packet/docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_L2.md`

Other filesystem contact (no content read):

- `wc -l -c` over the 12 packet files after the first three, to plan split reads.
- `python --version` (3.12.4) and `ls` of `run-01/`. The listing showed
  `launch.json`, `prompt.md` and `record.json`. I did not open `launch.json` or
  `record.json`.
- `sha256sum` and `wc -l` of my own outputs.
- A self-review script in the session scratchpad, outside the repository. It ran
  the helper (which rewrote `candidate.yaml` byte-identically) and checked four
  things: text IDs against the packet catalog, scene-action locality, duplicate
  IDs and catalog coverage. It used only Python's standard library and the
  packet catalog. Result: every `bmu2.*` text ID exists, every catalog asset is
  used, no action is in two scenes and every player action is in a scene. This
  is my own review, not a validator.

I did not read the oracle, any engine or script source, tests, the development
fixture, prior imports or evaluations, campaign plans or git history, and I did
not search the repository. Links inside the packet (for example to
`ENGINE_GAPS.md`, `UNDERCASTLE_CONTRACTS_V2.md`, the freeze records and the
asset brief) were not followed.

## Sources declared

Exactly the three content inputs, using the manifest's original paths and LF
digests:

| `sources[].id` | Path | `sha256_lf` |
| --- | --- | --- |
| `src.bmu2.manuscript` | `docs/adventures/blackmarsh/UNDERCASTLE_L2.md` | `dcbe730f…956640` |
| `src.bmu2.contracts` | `docs/adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md` | `60a33563…2400857` |
| `src.bmu2.catalog` | `content/text/blackmarsh_undercastle_l2.yaml` | `f2292306…c8d` |

## What the candidate declares

- **Identity:** `adventure-candidate`, schema 5, `authored-district-v5`,
  `blackmarsh_undercastle_l2` version 1, campaign `blackmarsh`, catalog
  `blackmarsh_undercastle_l2`, no supplements.
- **Extension:** one `extends` entry, `blackmarsh_undercastle@3`. It imports:
  - site `site.bm.undercastle`;
  - locations `loc.bmu.gate` (site `site.bm.castle`, transitively imported) and
    `loc.bmu.chapel`, with the owner's name labels;
  - actor `actor.bmu.ilvaren` at the gate;
  - quest `quest.bmu.chart`, reading `full` and `partial`;
  - fact `observation.bmu.chapel`.

  All IDs come from the undercastle surface.
- **Campaign fact:** `fact.bmu2.admitted` is set only by the accept action. Route
  `route.bmu2.chapel_descent` reads it, and so does the chapel description
  variant.
- **Site and locations:** `site.bmu2.lower`, with seven own locations. The
  descent is dim; the other six are dark. Description variants:
  - hall, cistern and castellan's hall: guarded or cleared by encounter state,
    whatever the light;
  - archive and workroom: dark or lit;
  - binding room: dark, bound (lit and unresolved) or cleared (lit).
- **Imported description:** `description.bmu2.chapel_unsealed` shows
  `bmu2.chapel.unsealed` at `loc.bmu.chapel` while `fact.bmu2.admitted` holds.
- **Routes:** the seven contract edges, bidirectional, 10 rounds each, with
  their exact requirements. The chapel edge is a `passage`; the others are
  `local`. The exit label from the chapel is `bmu2.name.descent`. The return
  label is the imported `bmu.name.chapel`.
- **Actors:** `actor.bmu2.thale` (named, speaking) and the non-speaking
  combatants `skeleton_1`–`_6`, `zombie_1`–`_10`, `ghoul_1`–`_5` and
  `specter_1`–`_3`. Each is placed at the location of its contract assignment.
- **Encounters:** the four encounters, each on a 15×15 grid with `attacking`,
  approach `S`, explicit confirmed trigger and the precombat checkpoint
  recovery.
  - Every contract position is used, facing `S`.
  - Each creature is an exact SRD creature (`Skeleton`, `Zombie`, `Ghoul`,
    `Specter`, `Wight`).
  - Gear: skeletons `[shortbow, shortsword]`; Thale `[studded_leather]`; all
    others none.
  - The cistern has `noise_locations: [loc.bmu2.archive]`.
- **Rewards:**
  - Encounter events: hall 500, cistern 700, ring 600, castellan 1,300 party
    XP (variant `combat`, 0 gp).
  - `reward.bmu2.chart`: full 120 gp / 2,700 XP; partial 40 gp / 800 XP.
  - `reward.bmu2.ledger` and `reward.bmu2.notes`: 40 gp / 600 XP each.
- **Quests:**
  - `quest.bmu2.chart`: unavailable → offered → active → full / partial /
    abandoned.
  - `quest.bmu2.ledger` and `quest.bmu2.notes`: unavailable → active →
    delivered.
  - The giver of all three is the imported warden.
- **Facts:** the seven `observation.bmu2.*`, each learned by a once-only
  `Chart this room` action using the contract's room rules.
- **Trap:** `trap.bmu2.darts`, `Poisoned Darts`, at the hall with
  `access: route_ends`, triggered by crossing route `route.bmu2.hall_archive`.
  - Save and damage: DC 13 Dexterity; 1d3 darts of 1d6 Poison each; no damage
    on a success; no condition.
  - Reset: `rearm_until` with `max_triggers: 3` and `exhausted_message`
    `bmu2.darts.empty`.
  - Discovery: tiers `holes` and `plate` at 15.
  - Disarms: `wedge` (`consume_item`, one iron spike, needs `plate`) and `plug`
    (`no_item`, needs `holes`).
  - Warning `bmu2.warning.darts_cross` once `plate` is found.
  - It has its own nonempty `adaptation` string.
- **Trap actions:** search, wedge and plug at both ends, using the hall-side and
  archive-side labels. These are v5 direct actions, not v4 mirrors. Durations:
  search and wedge 10 rounds; plug 100 rounds.
- **Containers:** both use the SRD Lock (Thieves' Tools, DC 15 Dexterity
  (Sleight of Hand)), no trap, light required, `take_action` contents and
  no-roll forcing.
  - The coffer's forcing noise starts `encounter.bmu2.cistern` with warning
    `bmu2.warning.force_coffer`. The force action has no authored confirmation,
    because the engine owns the noise preview.
  - The chest has no noise.
  - Contents: coffer 90 gp and one potion; chest 160 gp and two potions.
- **Documents for the warden:** `item.bmu2.ledger` (2 lb) and `item.bmu2.notes`
  (1 lb) are quest bundles with no sale value. Their sources are initially
  revealed and visible only with carried light.
  - Each has two pickup actions with the same label and mutually exclusive
    guards. The first requires the request `unavailable` and takes the item
    while setting the request `active` atomically. The second requires it
    `active`. This is the pattern from the v5 format document.
  - Notes pickups also require `encounter.bmu2.ring` resolved.
  - No `documents` entries: the writings are unreadable, and the catalog has no
    `document` text.
- **Rest:** the hall uses `existing_srd52_hub_rest` with a Short Rest, no Long
  Rest (`long_rest_gp: null`), and `requires: encounter.bmu2.hall = combat`. No
  other own location has a rest.
- **Castellan's challenge:** scene `scene.bmu2.castellan_guarded` (speaker
  Thale, while unresolved) has a `greeting` with dedicated flag
  `flag.bmu2.thale_challenged` (initially false) and text
  `bmu2.thale.challenge`. The flag is not used anywhere else.
- **Gate:**
  - `ask_seal` requires level-one chart full or partial, the chapel charted and
    this chart unavailable; it emits `bmu2.ilvaren.offer` and transitions to
    offered.
  - `accept` transitions offered → active and sets the fact. Its messages are
    `bmu2.ilvaren.warning_novice` (when `party_level_below 3`), then
    `bmu2.ilvaren.accepted`.
  - `report_full` (7/7 observations), `report_partial` (1–6, confirmed) and
    `abandon` (0, confirmed). Each emits the settlement line, then `rubble` if
    the workroom was charted, then the ending.
  - Two deliveries (carried and active). Each consumes the item, transitions to
    `delivered`, claims its event and emits its line.
  - `ask_lower` after settlement.
  - `Leave` (navigation `dismiss`) while the chart is offered or active.
- **Revisits:** no action is gated on the chart being active except the
  reports. Rooms, the trap, containers, the specters and deliveries stay usable
  after settlement. Resolved encounters cannot restart, because attacks require
  `unresolved`.

## Assumptions

1. **Package title:** `bmu2.name.lower_site` ("The lower works"). The catalog
   has no dedicated package title asset; this is the only label naming the
   district.
2. **Entry:** `loc.bmu.gate`, the imported location where the package's first
   interaction (the offer) happens. The sources do not name an entry. Guide 4
   allows a declared imported campaign entry.
3. **`entry_level: 3`, `party_size: 4`:** advisory metadata from "The party and
   promise". There is no level guard on admission; heroes below level 3 only
   get the warning line.
4. **Time:** 10 rounds = 1 minute (the schema states 600 rounds = 1 hour).
   - Edges, chart, search, wedge and pick: 10 rounds.
   - Plug and both forces: 100 rounds.
   - Gate intents and pickups: 0 rounds.
5. **Light:** every "needs light" or "with light" requirement is
   `carried_light` with `minimum_rounds: 0` and the default `active: true`. The
   sources say "active carried light ... under the opening's light rules" and
   give no duration margin.
6. **Site:** `source_key: "blackmarsh.town.01"` (the contract's establishment).
   - The schema requires `map_asset`, so I declared one request,
     `asset.bmu2.lower_map` (`site_map`, `pending_visual_review`, subject the
     site, `revealed_interior`).
   - All locations are `interior`, with `map_reveal: on_visit`.
   - `loc.bmu2.descent` is `initially_known: true`, because the public map
     "shows the broken stair only". The other rooms start unknown.
7. **Trap location:** the trap's own location is `loc.bmu2.hall`. The catalog
   calls the hall labels "Hall side of trap.bmu2.darts" and the archive labels
   "route-end mirror".
   - Tier IDs `holes` and `plate`, in SRD order: walls, then floor.
   - Wedge requires `plate`, plug requires `holes`, and the warning tier is
     `plate`.
8. **Hall-side gate:** hall-side dart actions also require
   `encounter.bmu2.hall = combat`. Reason: the guarded hall "offers
   attack/withdraw only", and the dart actions belong to the post-fight scene.
   Archive-side actions need only light.
9. **Disarm and search guards:** wedge and plug require `trap_armed: true` and
   the relevant tier found, as stated in the label contexts ("plate found, trap
   armed"). Search has no trap-state gate (repeatable in every state). Search
   messages are selected by `trap_found plate`: below 15 gives `nothing`, found
   gives `found`. Disarm success lines use `trap_status: disarmed`.
10. **Reward and quest linkage:** reports and deliveries carry both an explicit
    `transition_quest` and a `claim_reward`. Reward events also declare `quest`;
    variants declare `quest_status`; delivery events declare `consumes_source`,
    and deliveries also have an explicit `consume_source` effect. I read the
    event and variant fields as declarative links checked against the effects.
    If the engine instead applies them as operations, the transition or
    consumption would be duplicated. The packet does not define the semantics.
11. **Abandon:** no reward event is claimed. Guide 5 allows "no event" for
    "nothing paid".
12. **Encounter rewards:** each encounter event has one variant, `combat`, with
    0 gp. XP equals the contract's SRD totals.
13. **Combat callbacks:** `trigger: combat_resolved` actions reuse the
    encounter's attack label, because a label is required. They are in no
    scene.
14. **Withdraw and leave:** both are zero-time `navigation: dismiss` actions.
    - Withdraw appears in each encounter room while the encounter is unresolved
      (binding room: only with light).
    - Leave at the gate is split into two actions with mutually exclusive guards
      (offered and active), so one label is never offered twice. These are
      menu dismissals only; physical retreat uses the return routes and their
      travel time.
15. **Charting** is `once: true` per room ("1 minute first time").
    - Room guards: descent `always`; hall, cistern and castellan's hall need
      their encounter resolved plus light; archive and binding room need light
      only.
    - The workroom needs light and the castellan resolved. The contract says
      this is implied by reaching the room; I made it explicit.
16. **Container contents text:** shown twice by design.
    - As a result message after picking or forcing, only when the box is open
      and the contents are not taken (guide 4: "only if the box actually
      opened").
    - As a scene paragraph while lit, open and not taken (the catalog context:
      "open with light, contents not yet collected").

    Right after opening, both may display. I chose that over omitting either
    selection context.
17. **Gate scenes** have a speaker (the warden) and no paragraphs. The v2
    format allows extension scenes to add choices only. Deliveries are in their
    own scene (`any` request active), so no action belongs to two scenes.
18. **`required_success`:** chart `[full, partial]` (both are successful
    settlements); each request `[delivered]`. The packet does not define this
    field's semantics.
19. **No `accept_defeat`:** the v5 format document says level two relies on the
    undercastle's campaign-scope concession, and only one package may declare
    campaign scope.
20. **No portrait or background asset requests:** the manuscript points to an
    asset brief that is not in the packet. Only the site map request required
    by the schema is declared.
21. **Recoverable gear IDs** are the contract's literal names: `shortbow`,
    `shortsword` and `studded_leather`.
22. **Evidence anchors** cite section titles of the three inputs. `adapted`
    marks format mappings (for example, the map asset, the greeting flag and
    the second pickup action). `extracted` marks contract values carried over
    directly.

## Requirements the format cannot express (reported, not represented)

1. **Creature-level declared adaptations.** There is no field on encounters or
   combatants for them. They hold only in the sources and this report:
   - Specter flight on a flat arena (Fly 50 ft. hover used as ground movement;
     cannot fall or be knocked Prone).
   - Incorporeal Movement's 1d10 Force damage for ending a turn inside an
     object never applies (no objects); moving through creatures as Difficult
     Terrain does apply.
   - The Wight's Life Drain zombie rising after 24 hours is not simulated.
   - Sunlight Sensitivity has no consumer underground.
2. **Hit Point maximum reduction** from Life Drain: per-hero persistence across
   exploration, Short Rests, save/load and restart, restoration only by a Long
   Rest, and death at maximum 0. This is engine behaviour with no candidate
   field.
3. **Arena behaviour:** no field expresses that arena darkness is not
   simulated, that undead do not pursue or follow the party out, or that the
   specters cannot leave the ring and do not act while the party stays outside.
   These are only implied: no encounter starts on arrival.
4. **One-click withdrawal:** the supplied navigation types (`dismiss`,
   `return_root`, `document`) cannot express a single-choice retreat with
   movement. Withdraw is a dismissal; retreat is ordinary travel.
5. **Journal visibility:** request titles must stay hidden until first pickup,
   and the chart objective must name no document. Quest state is represented
   (`unavailable` until pickup); journal presentation is an integration binding
   (BM22). The objective text itself names no specific document.
6. **Accept defeat for a package joined after `@3`:** the contracts ask BM20 to
   confirm that `@3`'s campaign scope covers this package. The candidate cannot
   declare a second campaign scope or verify the first.
7. **Precombat checkpoint before the forcing commit**, and the noise preview
   only while the cistern is unresolved. Both are engine-owned; the candidate
   declares only the noise encounter, the warning and `noise_locations`.
8. **Map disclosure:** "public map shows the broken stair only; rooms appear
   only when entered" is approximated with `initially_known` and `on_visit`.
   The map art is a pending asset request.
9. **Chained extension mechanics:** composition order, joining after an
   `@2` → `@3` upgrade, and refusal while a campaign is still on `@2` are
   composition and runtime proofs, not candidate content.
10. **Engine-owned device rules** have no candidate field:
    - the Dax +1 on Dax Thieves' Tools;
    - the carried Iron Spikes bundle check;
    - capacity and overflow for pickups;
    - the warden's "actually carried" check beyond `source_state carried`;
    - the light rules of the opening (an eligible living hero's active light).
11. **Novice warning timing:** the source says the warden "adds a warning first"
    when a hero is below level 3. A confirmation must be `message` text and this
    line is `dialogue`. So the warning is a result message emitted before
    `bmu2.ilvaren.accepted`, after the accept commits, not a pre-commit
    confirmation. It is advice only, and the source says no refusal, so the
    outcome is unchanged.
12. **First-arrival challenge:** the greeting type emits once "on entering an
    eligible speaker scene" or "first conversation". Whether arrival in the room
    alone counts as entering the scene, before any choice, is a consumer
    question.
13. **Level-one contract wording:** the contracts say level one's
    `UNDERCASTLE_CONTRACTS_V2.md` applies where not overridden. It is not in the
    packet. Affected rules:
    - the papers' source ownership, overflow and transfer rules (applied here
      only as `return_to_source`);
    - the "pens rule";
    - the level-one light and Breaking Objects wording.

    Gap as instructed by the procedure.
14. **Persistence and balance claims are runtime or evaluation properties**, not
    fields:
    - nothing respawns;
    - resolved encounters, the spent or disarmed trap, opened containers and
      collected items persist;
    - the Short Rest at level one's warded stair and Long Rests in town;
    - sale values of recovered gear;
    - encounter difficulty.
15. **The 10-minute plug duration** is authored time (the SRD gives none). It is
    carried only as action duration, plus the trap's adaptation text.

## Stop

Both raw outputs are written. No commit, push, validation or further agent
launch was made.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
