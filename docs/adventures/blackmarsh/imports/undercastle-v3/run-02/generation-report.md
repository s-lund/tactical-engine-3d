# BM13 revision 3, fresh generator run 02

Raw packet-only generation of `blackmarsh_undercastle`, package version 2, campaign `blackmarsh`, schema 3 and profile `authored-district-v3`. The candidate extends `blackmarsh_opening` version 1 through the supplied public extension surface and starts at imported `loc.bm.harbor`.

## Context and actual reads

The exposed identity is Codex based on GPT-6. An exact serving model identifier, model snapshot, reasoning-effort setting, temperature, seed and token budget are unavailable in this generator context. No model override or additional agent was used. This is a fresh task context on a shared filesystem, not OS isolation.

Read the run-specific `prompt.md` and packet `manifest.json`, then all eleven files below from `docs/adventures/blackmarsh/imports/undercastle-v3/packet/`. Original paths are shown; they were not opened outside the packet. The schema was read in four sequential chunks and catalog in three; all lines of both were read. The packet file inventory and line counts were also inspected.

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v3.schema.json`
5. `docs/adventure-candidates-v3.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventure-candidates/authoring-guide-v4.md`
9. `docs/adventure-candidates/authoring-guide-v5.md`
10. `docs/adventures/blackmarsh/opening-extension-surface.json`
11. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_V3.md`

Only the three content inputs are declared as candidate sources, using their original paths and manifest LF digests verbatim. All evidence-bearing entities cite relevant version2 contract sections; text IDs refer to the supplied unchanged catalog. Nested registry method/tier/variant identifiers inherit their containing entity's evidence because their schema does not allow an evidence member.

No packet links were followed. No implementation, tests, development fixture, oracle, plan, prior/current candidate or evaluation was read. No repository validator, evaluator, game server, browser, commit or push was used. `serialize.py` is a stdlib-only authoring/serialization helper, run with isolated Python (`-I`), without repository imports or input discovery. It writes only this report and the raw candidate, in UTF-8 with LF newlines. No execution or validation success is claimed.

## Authoring choices and assumptions

- Version2 contracts supersede the manuscript/catalog's older behavioral wording. Guides4/5 supersede the earlier first-purchase flag, automatic box loot and missing navigation patterns.
- One minute is ten rounds and one hour 600 rounds, consistent with the schema's explicit timed-condition description. Dark timed actions require enough carried light for the whole action; charting in the dim stair/chapel does not require carried light.
- `entry_level: 2` describes the intended quartet. There is no level restriction in admission actions or routes; living heroes below level 2 receive the reviewed warning before acceptance copy. `party_size: 4` records the intended deployment party, without claiming that metadata implements character-creation policy.
- `srd_ref` values use the exact five stat-block names stated in the packet: Skeleton, Zombie, Ghoul, Cultist, Cultist Fanatic. No statistics were inferred or copied from other sources. Numeric trap values come from the contracts and schema; each trap has its own nonempty source-grounded adaptation.
- The recommendation's own-location provenance anchor is the castle gate because documents must anchor to an owned location. Acquisition is still exclusively Mara's qualified temple action, and portable availability depends only on the campaign recommendation fact. Local reread actions at the temple and gate open that same acquired document with no time, effects or messages.
- The dedicated initially-false potion greeting flag is used only by the greeting consumer. Purchase remains repeatable, independent of greeting and gated by persistent admission.
- Chart observations use ordinary facts. First charting is once-only and has no active-quest guard on its action or scene. The first pens chart also performs the one-shot cache inspection, including after abandonment or partial settlement.
- Search actions are repeatable and remain available after all discoveries, disarm or triggering. Only disarm actions have armed/found guards. Failed needle disarm cannot emit the disarmed-success message.
- Strongbox opening has no take effect. `take_action` delegates later zero-time atomic collection to the standard container consumer. Papers are initially revealed but the available source and its paragraph require carried light. Carried papers use the native inventory rules.
- Departure resolves the loyalists as `departed`, using the same reward as combat and a single departing dialogue message. Chapel descriptions remain location variants. Combat callbacks are declared at each encounter's canonical location; the pens declares the study as a noise location.
- Abandonment transitions the chart quest with no reward claim, currency, XP or items. Full/partial rewards are mutually exclusive variants of one event; papers have an independent source-consuming event. The explicit consume effect and `consumes_source` metadata both identify the delivered bundle under the schema's separate effect/event model.
- Shop prices are not item-authored: the candidate declares the 120% markup, ceiling rule, Dax quality, stock list and stock-only half-price resale policy. The temple's source-prescribed service price is explicitly 40 gp as its schema requires.
- The site map is declared pending visual review. No image, geometry, extra movement edge, sealed-stair destination or crawlway destination is invented.

## Requirements outside this representation and remaining consumer work

- A literal single-click physical withdrawal cannot be expressed by the three permitted navigation variants. Encounter Withdraw dismisses the menu without mutation; physical retreat uses the existing bidirectional route and its one-minute cost. A combined withdraw-and-travel control remains presentation work, not an invented instant-movement effect.
- The candidate cannot supply art, map geometry, a public-map mask limited to the entrance stair, or normal-player UI layout. Interior reveal-on-visit, darkness lighting, pending map art and location variants are declared; visual masking and readable pictures still need a consumer and review. It does not prove dark-room art is hidden.
- Generic shop Buy/Sell and Dax-quality UI labels, Short Rest controls, portable journal access, container-loot controls, capacity selection, conditional noise ellipsis and encounter menus need their native presentation consumers. The schema has no authored label-binding fields for most of those generic controls; no fake player actions or prose were added to simulate them.
- Existing living-party eligibility, selected-hero eligibility, equipment/capacity rules, shared gp, RNG, source transfer/overflow, reward splitting, exact registered monster traits, optional check decisions, checkpoint timing and persistence are interpreter responsibilities. No dedicated living-party condition exists in the condition union; the candidate relies on the native action/effect eligibility policy rather than inventing one. Admission is intentionally not restricted by the intended level metadata.
- No field expresses the combat lighting adaptation as an encounter policy; it is explicitly recorded as source-derived authoring metadata in the reward review. Exact stat-block resolution and the declared checkpoint/accept-defeat policies still require runtime fidelity. The imported inn and temple retain their opening rest behavior unchanged; their implementation was not consulted.
- Normal journeys, save/restart behavior, manual saves across districts, art integration, registration, accessibility and hosted/backend verification are not established by raw generation. These are later acceptance work, not silently certified here.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
