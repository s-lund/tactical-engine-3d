# Handoff prompt — Blackmarsh BM11 + BM12 (undercastle engine work)

Paste the section below into a new thread. It turns the frozen BM10 undercastle
contracts into engine support. BM10 itself was authoring only.

---

You are continuing the staged Blackmarsh campaign in this repository. BM10 froze
the design for the next district, the first level beneath Castle Blackmarsh.
Your job is the engine work it needs: **BM11, then BM12**. Work on `master`, as
the earlier Blackmarsh milestones did.

## Read first (in this order)

1. `AGENTS.md` and the applicable `.agents/rules/*.md`, especially story-to-game,
   text-authoring, ability-creation and visualizer-playwright.
2. `docs/adventures/blackmarsh/PLAN.md` (the task table and delivery record) and
   the root `PLAN.md` Blackmarsh paragraphs.
3. `docs/adventures/blackmarsh/BM09_RECONCILIATION.md` and `BM10_VERIFICATION.md`,
   including the user's grill answers. **Do not re-grill these.**
4. The frozen BM10 inputs: `UNDERCASTLE.md`, `UNDERCASTLE_CONTRACTS.md` and
   `content/text/blackmarsh_undercastle.yaml`.
5. `docs/adventures/blackmarsh/ENGINE_GAPS.md`, section "Undercastle (BM10)". This
   is your work list, with owners BM11/BM12.
6. The existing implementation you extend: `engine-backend/adventure/campaign*.py`,
   `district*.py`, `candidate*.py`, `srd/sheets.py`, `srd/equipment.py`, the
   manual-save replay (see `prompts/2026-09-26-blackmarsh-manual-saves.md`) and
   the BM05B/BM06/BM08 delivery records.
7. The `.agents/skills/story-to-game/` acceptance.md and settings.md sections
   "Campaign districts need a player gate" and "Adding a second district".

**Do not read `docs/adventures/blackmarsh/undercastle-expectations.json`.** It is
the withheld oracle for BM13's five independent imports. You may use the
contracts to write your own tests, but you must not copy from the oracle.

## Hard constraints

- The frozen inputs must stay byte-identical: opening (`opening-freeze.json`),
  undercastle (`undercastle-freeze.json`), `candidate-contract-freeze.json` and
  `imports/v2/procedure-freeze.json`. Root Verify checks them. Never refresh a
  hash to make a check pass. If a contract turns out to be wrong, stop and ask
  the user, then version it deliberately.
- The v1 candidate schema, validator and BM04 import results stay unchanged. New
  operations go behind a **new versioned candidate contract** (v2), with its own
  freeze.
- No story-ID branches. Build reusable, typed consumers that the undercastle
  package declares.
- Rules come only from `rules/SRD_CC_v5.2.pdf`. Cite section and file in code
  comments and tests. Implement the five creature stat blocks exactly. If a
  trait truly cannot be done, stop and record a declared variant with provenance
  (as the opening's Shortsword Bandit does); never simplify silently. Mark
  deviations in `PLAN.md`.
- The backend owns all game state. The visualizer only paints backend lists.
  At most one worker edits `map-visualizer/` or screenshots the map at a time.
- Existing Mill/Hollowbeck saves, the opening's saves and named manual saves must
  keep working.
- New player-facing text goes through the text-authoring skill. BM10's catalog
  is frozen; do not edit it. Record any new UI or Python messages in the task's
  prompt file.

## BM11 — campaign ownership across districts (K2 slice)

- A campaign owns an ordered set of pinned package identities, not a single
  `package_id` and fingerprint.
- An explicit, versioned migration adds a newly registered district
  (`blackmarsh_undercastle`) to existing BM06/BM08 autosave records and named
  manual saves. It never rewrites the opening's pinned identity. A refused or
  corrupt migration leaves the source record untouched.
- Combat and pending-decision manual saves stay engine-version-bound. An
  incompatible replay is refused with a clear message.
- Add typed cross-package extensions: edges from `loc.bm.harbor`, actions at
  `loc.bm.temple`, and read-only conditions on the opening's `quest.bm.survey`.
  Add campaign-owned typed facts (`fact.bm.temple_recommendation`,
  `fact.bmu.admitted`). A package can never write another package's state.
- Tests:
  - old opening-only autosaves and manual saves resume, and the district joins;
  - a true subprocess restart preserves the result;
  - stale writers and storage faults are handled;
  - negative validation rejects unknown extension targets and cross-package
    writes;
  - the Mill/Hollowbeck and opening regressions still pass.

## BM12 — district consumers and the v2 candidate contract

Implement each "Undercastle (BM10)" row in ENGINE_GAPS.md that is owned by BM12:

- **Traps:** typed traps (SRD Fire-Casting Statue and Poisoned Needle) that
  trigger on an edge or a lock, with the reset/inert rules. Repeatable persisted
  searches that keep the best discovery threshold. No-roll disarm by a carried
  item class, or by consuming one iron spike.
- **Strongbox:** a Thieves' Tools lock; forcing it open with a previewed noise
  effect that can start a declared encounter in another room, with the
  precombat checkpoint taken before the triggering commit.
- **Encounters:** several declared encounters per site.
- **Creatures:** exact SRD Skeleton, Zombie, Ghoul, Cultist and Cultist Fanatic.
  That includes vulnerability and immunities, Undead Fortitude, Multiattack,
  the Paralyzed save, necrotic riders, and enemy use of the existing Command,
  Hold Person and Spiritual Weapon resolvers. Review legacy sandbox fights for
  changed outcomes.
- **Shop:** an SRD price table for the stocked and salvage kinds, and buy/sell
  intents. Buy price is ceil(1.2 × cost); sell price is floor(cost ÷ 2), with
  the listed exclusions. Add bundle items (Iron Spikes ×10, torches ×5) and the
  non-magical `dax` quality property (+1 to weapon attack rolls and tool
  checks).
- **Temple potions:** a gp-for-item service gated by a campaign fact.
- **Conditions and profiles:** a read-only "any living hero below level N"
  condition, and a check that copied speaker profiles stay identical across
  catalogs.
- **Accept defeat:** a Blackmarsh-only combat intent, offered only when no party
  member has HP above 0, that uses the existing precombat recovery. Death rules
  do not change.
- **Contract and procedure:** freeze the v2 candidate contract and the BM13 import
  procedure (the BM04 method, revised for v2), with an updated authoring guide.
  Add a clearly labelled hand-authored test fixture for development. It is not
  one of the five imports.
- **Tests:** seeded backend routes for every paper route in UNDERCASTLE_CONTRACTS.md.
  Also cover atomicity, cancelled and stale intents, no loot duplication, and
  every refusal.

Player-facing UI (the shop screen, the Accept defeat button and trap/box controls)
is BM14/BM15 work. Add only the minimal frontend needed to keep TypeScript and
existing journeys green. If you change anything player-visible, follow the
visualizer-playwright skill at 1366×768, 1920×1080 and a wide monitor.

No image generation is needed for BM11/BM12.

## Verify, commit, push, CI (required after each milestone)

Treat BM11 and BM12 as separate checkpoints. After **each** one:

1. **Verify locally.** Run the targeted tests during development, then the full
   root check:
   `uv run --project engine-backend --locked python scripts/verify.py`
   Save the log under `tmp/` and report its pass/skip totals. Fix every
   failure; do not skip or weaken tests.
2. **Record.** Update `docs/adventures/blackmarsh/PLAN.md` (task status and
   delivery record), the affected root `PLAN.md` items (K2 for BM11; W1/W3/W6/X1
   for BM12), `ENGINE_GAPS.md` and a delivery record
   (`BM11_OWNERSHIP.md` / `BM12_CONSUMERS.md`). Add `learnings/` for every bug
   you hit, and a `prompts/` log. State the actual writer/reviewer and never
   claim an independent review that didn't happen.
3. **Commit** to `master` with a descriptive message ending in the repository's
   co-author attribution line.
4. **Push** to `origin master`.
5. **Hosted CI.** Find the GitHub Actions **Verify** run for the exact pushed
   commit (`gh run list`, then `gh run watch <id> --exit-status`). If it fails,
   read the logs (`gh run view <id> --log-failed`), fix the cause, then re-verify,
   commit, push and watch again until it passes. Report the commit SHA and run
   URL, and distinguish pending, failed and passed. An earlier green run does not
   certify new commits.

Only then start the next milestone. At the end, report:
- what shipped;
- test totals;
- both commits and their CI run URLs;
- remaining gaps.

The next task after BM12 is **BM13**: five independent imports of the
undercastle, evaluated against the withheld oracle.
