# BM21 revision 2, run 01: generation report

Raw output: `run-01/candidate.yaml` (adventure-candidate, `schema_version: 5`,
profile `authored-district-v5`, package `blackmarsh_undercastle_l2` version 1,
campaign `blackmarsh`, extending `blackmarsh_undercastle@3`). No serialization
helper was written; the YAML was authored directly.

## Generator identity and settings

- Model: Claude Opus 5.5 (model ID `claude-opus-5-5`, as stated in this
  session's system context), running as a subagent inside Claude Code (Claude
  Agent SDK) on Windows 11, launched by a parent agent with the task text.
- Sampling settings (temperature, top-p, reasoning budget) are not exposed to
  me; I do not report values I cannot see.
- Fresh context for this task. The harness injected, without my reading them,
  the repository's `CLAUDE.md`/`AGENTS.md` project instructions, the user's
  memory index and a git-status snapshot (branch, recent commit subjects,
  untracked paths). None of these was used as generation input. A shared
  filesystem is not OS isolation; this run makes no isolation claim beyond
  following the read rules below.

## Files read

1. `docs/adventures/blackmarsh/imports/undercastle-l2-v2/run-01/prompt.md` (frozen generator instruction)
2. `docs/adventures/blackmarsh/imports/undercastle-l2-v2/packet/manifest.json`

The sixteen manifest files, each read in full from beneath
`docs/adventures/blackmarsh/imports/undercastle-l2-v2/packet/`:

3. `docs/adventures/blackmarsh/UNDERCASTLE_L2.md` (291 lines)
4. `docs/adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md` (360 lines)
5. `content/text/blackmarsh_undercastle_l2.yaml` (1,258 lines; read as lines 1–650 and 650–1,259)
6. `docs/adventure-candidates/v5.schema.json` (4,880 lines; read as 1–1,000, 1,000–1,999, 2,000–2,999, 3,000–3,999, 4,000–4,880)
7. `docs/adventure-candidates-v2.md`
8. `docs/adventure-candidates-v3.md`
9. `docs/adventure-candidates-v4.md`
10. `docs/adventure-candidates-v5.md`
11. `docs/adventure-candidates/authoring-guide-v2.md`
12. `docs/adventure-candidates/authoring-guide-v3.md`
13. `docs/adventure-candidates/authoring-guide-v4.md`
14. `docs/adventure-candidates/authoring-guide-v5.md`
15. `docs/adventure-candidates/authoring-guide-v6.md`
16. `docs/adventures/blackmarsh/opening-extension-surface.json`
17. `docs/adventures/blackmarsh/undercastle-extension-surface.json`
18. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_L2_V2.md`

Other filesystem operations: one listing of the packet directory (file names,
line and byte counts) before reading. After writing, I ran two standalone
Python/PyYAML checks on my own output: a YAML parse with an LF check and a
duplicate-ID and scene-membership count, and a cross-check of referenced
`text_id`s against the packet copy of the catalog. All catalog assets are
referenced; the only IDs outside the catalog are `bmu.name.gate` and
`bmu.name.chapel`, the owner labels taken from the `@3` surface. These checks
import nothing from the repository. They are not the repository validator, a
test or a CLI. No repository validator, test or CLI was run. I did not read any
oracle, engine or script source, test, development fixture, prior import or
evaluation, campaign plan or git history. I did not search the repository or
follow packet links.

## What the candidate declares

- `sources`: exactly the three content inputs, using manifest paths and LF
  digests (`src.bmu2.manuscript`, `src.bmu2.contracts`, `src.bmu2.catalog`).
- `extends` (one entry, `blackmarsh_undercastle` version 3): site
  `site.bm.undercastle`; locations `loc.bmu.gate` (site `site.bm.castle`, which
  the dependency itself imports, v5) and `loc.bmu.chapel`, with owner name
  labels; actor `actor.bmu.ilvaren`; quest `quest.bmu.chart` statuses
  `[full, partial]`; fact `observation.bmu.chapel`.
- Own: campaign fact `fact.bmu2.admitted`; site `site.bmu2.lower` (source key
  `blackmarsh.town.01`) with a pending `site_map` asset request; seven interior
  locations (descent dim, the rest dark, all `initially_known: false`); seven
  bidirectional one-minute (10-round) routes matching the contract graph (the
  chapel edge is a `passage` gated by the fact, the others `local`); 25 actors
  with the contract assignment; three quests; seven observation facts; two
  quest-bundle items (2 lb, 1 lb) and their sources; seven reward events;
  four encounters with the exact positions, all facing S, on a 15×15 grid,
  `attacking`/`S`; trap `trap.bmu2.darts`; containers `container.bmu2.coffer`
  (noise to `encounter.bmu2.cistern`, which lists `loc.bmu2.archive` in
  `noise_locations`) and `container.bmu2.chest` (no noise); an imported chapel
  description; 43 actions; 19 scenes.
- Exact creatures: `Skeleton` (gear shortbow, shortsword), `Zombie`, `Ghoul`,
  `Specter` (no gear), `Wight` (studded_leather).
- Trap: `Poisoned Darts`, DC 13 Dexterity, damage 1d6 poison with `count` 1d3,
  `on_success: no_damage`, `reset: rearm_until`, `max_triggers: 3`,
  `exhausted_message: bmu2.darts.empty`, two tiers at 15 (`darts_holes`,
  `darts_plate`), disarms `wedge_plate` (consume one `iron_spikes`, plate tier)
  and `plug_holes` (`no_item`, holes tier), warning on the plate tier,
  `access: route_ends`, and its own nonempty `adaptation`. Search and disarm
  actions stand directly at both route ends (hall and archive), not as mirrors.
- Conditional rest: hall Short Rest only, `long_rest_gp: null`, `requires`
  `encounter.bmu2.hall` = `combat`. No rest elsewhere.
- Castellan's one-time challenge: `greeting` on the guarded castellan scene
  (speaker `actor.bmu2.thale`) with dedicated flag
  `flag.bmu2.thale_challenge_seen`, initially false and not used anywhere else.
- Requests on first pickup: per the v5 format pattern, two take actions per
  document. One requires the request `unavailable` and atomically takes the
  source and transitions it to `active`. The other requires `active` and only
  retakes a source that was left behind. Deliveries consume the source,
  transition to `delivered` and claim the quest event (40 gp, 600 party XP).
- Chart settlement: full (7 observations, 120 gp, 2,700 XP), partial (1–6,
  confirmed, 40 gp, 800 XP), abandon (0, confirmed, no event). Messages are the
  warden line, `bmu2.ilvaren.rubble` when the workroom observation is held, and
  then the ending. The settled gate offers `bmu2.choice.ask_lower` →
  `bmu2.ilvaren.repeat`.

## Assumptions and interpretations

1. **Entry** is the imported `loc.bmu.gate`, where the commission starts. The
   format allows an imported entry. Whether the relaxed reachability check
   follows the dependency's gate↔chapel routes cannot be verified from the
   packet.
2. **Package title** uses `bmu2.name.lower_site` ("The lower works"). The
   catalog has no dedicated package-title label.
3. **`entry_level: 3`** is advisory metadata for the intended level-3 quartet.
   No admission guard uses party level. The below-level-3 advice is an ordered
   result message (`party_level_below: 3`) shown before `bmu2.ilvaren.accepted`
   in the accept result.
4. **`required_success`** for the chart is `[full, partial]`. Both are paid
   terminal outcomes; `abandoned` is not success.
5. **Light thresholds**: display variants, source visibility, take actions and
   the ring attack use `carried_light` with `minimum_rounds: 0`. Timed actions
   (chart, search, wedge, pick: 10 rounds; plug, force: 100 rounds) require
   `minimum_rounds` equal to their duration, following guide 6's rule for timed
   lit actions. The contracts say only "needs light". This choice is stricter
   than a bare active-light check.
6. **Hall-side dart actions are gated on `encounter.bmu2.hall` resolved.** The
   catalog says the guarded hall offers attack/withdraw only. Search, wedge and
   plug have no armed-only or undiscovered-only gates. Wedge and plug require
   their tier found and the trap armed, matching the label contexts ("plate
   found, trap armed"). Search is repeatable in every trap state.
7. **Search result messages** key on the plate tier. Both tiers share threshold
   15, so they are found together.
8. **Chart actions** are `once: true` and also hidden once their observation is
   known. A repeated chart is therefore not offered, rather than offered as a
   zero-time no-op.
9. **Encounter reward variants** are named `defeated` (0 gp, SRD XP). The
   abandon outcome has no reward event. Guide 5 allows "no event" for "nothing
   paid".
10. **Combat-resolution callbacks** carry the matching attack label because the
    schema requires a label. They are not in any scene.
11. **Withdraw** (`bmu2.choice.withdraw`) and gate **Leave**
    (`bmu2.choice.leave`) are typed `dismiss` navigation actions. Physical
    retreat is the declared return route (one minute). Two gate Leave actions
    exist, one for the offered state and one for the active state, and are
    never offered together. Withdraw is offered in all four encounter rooms
    while unresolved. For the binding room this reads the catalog's
    "and leave" as the same withdrawal choice.
12. **Item sources** are `initially_revealed: true` with
    `visible_when: carried_light`. They are visible from any lit visit and
    hidden in darkness, so no separate reveal action was invented. The
    level-one papers' ownership, overflow and transfer rules were not an input.
    I relied on the schema's fixed `return_to_source` leave policy and added the
    retake action.
13. **Presence and contents lines** (`bmu2.ledger.found`, `bmu2.notes.found`,
    `bmu2.coffer.contents`, `bmu2.chest.contents`) are paragraphs of
    condition-gated, speakerless scenes. Their conditions follow light, source
    state, and container open/not-taken state. Pick/force results show only the
    picked/failed/forced line. Contents are collected by the engine's generic
    `collect_container` intent (`contents_policy: take_action`).
14. **Asset request** visibility is `revealed_interior`. The site has only the
    one map asset required by `map_asset`.
15. **Evidence derivations**: `extracted` where the contracts or manuscript
    state the value; `adapted` where a format mechanism stands in, such as the
    greeting flag, withdraw navigation, retake actions and the map asset.

## Requirements the format cannot express

These are reported, not silently accepted. They depend on engine or
integration consumers, or are not representable in v5:

1. **Site hierarchy and provenance**: "below `site.bm.undercastle`" and
   "within locale 0913" have no field. Only `source_key: blackmarsh.town.01` is
   declared.
2. **Map disclosure**: "the public lower-works map shows the broken stair only;
   rooms appear only when entered" is presentation (guide 6). It is carried
   only by the pending map asset request and `initially_known: false`.
3. **Arena composition**: "no scenery, cover, water or elevation" and "the
   cistern water is scenery only" have no encounter field. Default flat
   walkable arenas are assumed.
4. **Non-pursuit and binding**: "undead do not pursue", "the occupants do not
   follow the party out" and "the specters cannot leave the ring and do not act
   while the party stays outside" have no field. No pursuit mechanic is
   authored, so they hold by absence.
5. **Creature adaptations**: Specter flight on a flat arena, the inapplicable
   object Force damage, and the unsimulated Wight zombie rise have no
   per-creature adaptation field. The trap's `adaptation` covers the trap only.
   These rest on the engine's exact `Specter`/`Wight` blocks.
6. **Hit Point maximum reduction**: persistence across fights, Short Rests,
   save/load and restart; restoration only by a Long Rest; death at a maximum
   of 0. These are engine semantics with no candidate field.
7. **Accept defeat**: no own declaration. The candidate relies on `@3`'s
   campaign-scope concession, since only one package may declare
   `scope: campaign`. The contract's demand that BM20 confirm coverage of a
   package joined after `@3` cannot be expressed or proven here.
8. **Precombat checkpoint and forcing order** (checkpoint before the forcing
   commit; restore of campaign, party including drains, clock and RNG): fixed
   enum and engine noise semantics only.
9. **Atomicity and rejection** ("commit payment, item movement, quest
   transition and event claim together"; rejected or repeated intents change
   nothing): engine guarantees.
10. **Castellan "first arrival"**: expressed as a greeting on the eligible
    speaker scene. It matches "first arrival" only if the engine treats entering
    the room as the first conversation.
11. **Noise-started cistern fight in the archive**: the resolution callback must
    stand at the encounter's own location (cistern). Applying it when the fight
    happened in the archive is engine behaviour.
12. **One-click withdrawal**: not expressible. Withdraw is only menu dismissal,
    and leaving the room is the return route.
13. **Journal visibility** (a request named only after first pickup; the chart
    objective naming no specific document): only quest status is expressible.
    Journal and objective presentation are integration bindings (BM22).
14. **Light-bearer eligibility** ("from an eligible living hero, under the
    opening's light rules") and the Dax-quality +1 on Dax Thieves' Tools: engine
    rules.
15. **Shared XP split, level advancement, recoverable-gear prices**: engine-owned.
    No prices are authored.
16. **Level one's rests** (the warded stair's Short Rest; Long Rests in town)
    belong to earlier packages and are not restated.
17. **Level-one contract wording** (UNDERCASTLE_CONTRACTS_V2.md) is referenced
    by the level-two contracts but is not an input. Gaps where it is the stated
    authority: the ownership, overflow and transfer rules for papers, and the
    level-one pens and darkness rules. These were applied only as restated in
    the level-two documents.
18. **Possible label collisions with the dependency**: `@3`'s own gate actions
    are not visible in the packet. If `@3` offers its own "Leave" at the gate at
    the same time as this package's Leave, a label-based resolver could see two
    offered actions with one label. This cannot be checked from the packet.
19. **Art**: the castellan's portrait and billboards, and the room backgrounds,
    are not requested. The asset brief is not in the packet. Only the
    `map_asset` request required by the schema is declared.

## Not done

No validation, composition, tests, commit or push. The raw outputs are
unrepaired, as written.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
