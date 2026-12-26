# Botanical Candidate8 authoring preflight (v12)

Use the released manuscript, G1 contract and explicit refinements in the
Source list for story, mechanics and approved text. This supplement clarifies
how to represent those requirements cleanly in Candidate8 and supersedes the
earlier v11 preflight.

## Quest, reward, and encounter method variants

- Every Quest has a nonempty `required_success` list of quest states. For
  the reserve quest (`quest.bmb.annex`), include `resolved`. The completed
  intervention report transitions the quest to that state. Keep the offer,
  encounter settlement, intervention and report as distinct steps.
- The reserve report claims `reward.bmb.annex_report` variant `reported`
  for 0 XP and 40 gp, transitioning `quest.bmb.annex` to `resolved`.
- **Distinct `reward.bmb.annex` method variants:** `BOTANICAL_CONTRACTS.md`'s
  summary table shorthand (`scene 900/0`) is superseded by Candidate8's
  method-specific bookkeeping rule (`authoring-guide-candidate-v8.md`). Declare
  two distinct variants on `reward.bmb.annex`: `peaceful` (`party_xp: 900`,
  `gp: 0`, `quest_status: null`) and `combat` (`party_xp: 900`, `gp: 0`,
  `quest_status: null`). On `encounter.bmb.annex`, set `reward_event:
  reward.bmb.annex`, `reward_variant: combat`, and
  `resolution_reward_variants: {peaceful: peaceful, combat: combat}`.

## Safe Access split, scouting, and completion guards

- **Split Safe Access `claim_reward` actions on `fact.bmb.safe_access`:** The
  district runtime preflight aborts any transaction with `reward_already_claimed`
  if a `claim_reward` effect names an event already claimed in the campaign.
  Because a party may complete the eastern detour after repairing the western
  span, or repair the western span after surveying the eastern detour, declare
  separate first-claim and post-claim actions for **both** `attempt_repair` (at
  both `loc.bmb.fork` and `loc.bmb.glasshouse`) and `survey_detour` (at both
  `loc.bmb.fork` and `loc.bmb.east_walk`):
  - **First-claim actions** require `campaign_fact(fact.bmb.safe_access, false)`;
    their `success.effects` set `fact.bmb.safe_access` and call
    `claim_reward(reward.bmb.safe_access, variant: repair|detour)` (and
    `learn(fact.bmb.east_plan)` on `survey_detour`).
  - **Post-claim actions** require `campaign_fact(fact.bmb.safe_access, true)`;
    their `success.effects` omit `claim_reward` (and omit redundant
    `set_campaign_fact`) while still executing `attempt_repair` or
    `survey_detour` + `learn(fact.bmb.east_plan)` so later access work updates
    real access state without a second payment or `reward_already_claimed`.
  - Expose both the first-claim and post-claim action IDs in the local scene's
    `actions` list at each endpoint.
- **Guard `survey_detour` on `fact.bmb.east_plan` absence:** Every
  `survey_detour` action (first-claim and post-claim, at both `loc.bmb.fork`
  and `loc.bmb.east_walk`) must include `facts([fact.bmb.east_plan], minimum: 0,
  maximum: 0)` in `requires`, so the detour survey action disappears once the
  eastern circuit is learned.
- **Guard cabinet `damage_authored_object` on `container_open: false`:** Every
  `damage_authored_object` action targeting `object.bmb.herbarium_cabinet` must
  include `container_open(container.bmb.herbarium_cabinet, false)` in `requires`
  (alongside admission, visual witness, and carried light), so attacking the
  cabinet is hidden once the cabinet is unlocked or destroyed.
- **Scouting on both banks before and after repair:** At both `loc.bmb.fork`
  and `loc.bmb.glasshouse`, declare the running and standing `scout_span`
  actions for an admitted party (`campaign_fact(fact.bmb.admitted, true)`). The
  native operation checks the jump; do not add a broken-span phase condition
  that would hide scouting after repair.

## Additive neutral descriptions and far-bank span narration

- **Unconditional neutral base descriptions:** On `loc.bmb.glasshouse`,
  `loc.bmb.court`, and `loc.bmb.annex`, set `description.fallback` to
  `bmb.glasshouse.neutral`, `bmb.court.neutral`, and `bmb.annex.neutral`
  respectively, with `description.variants: []`. Place all state-specific
  paragraphs (`unresolved`, `peaceful`, `combat_resolved`, `resolved`,
  `isolated`, `inspected`, `repaired`) in guarded ambient `scenes` rather than
  replacing the neutral base via `description.variants`.
- **Both far-bank span paragraphs at Glasshouse:** At `loc.bmb.glasshouse`,
  declare guarded ambient `scenes` for **both** `bmb.fork.unrepaired` (eligible
  when admitted and `span.bmb.west` is `prepared` or `needs_preparation`) and
  `bmb.fork.repaired` (eligible when admitted and `span.bmb.west` is
  `repaired`), retaining `bmb.glasshouse.neutral` as the base description.

## Presentation map layers, artwork, dialogue, light, documents, and actions

- **Match room `map_layer` with background asset `visibility`:** Presentation
  validation requires every single-room `background` asset request to use
  `visibility: exterior` when its room has `map_layer: exterior`, and
  `visibility: revealed_interior` when its room has `map_layer: interior`.
  - The apron painting binds only `loc.bmb.apron`; distant locations depicted
    in its background do not become subjects.
  - The reserve outlet (`loc.bmb.annex`) is an outdoor scene: declare **both**
    `loc.bmb.annex.map_layer: exterior` (with `initially_known: false`,
    disclosed on offer via `reveal_location` and route-gated on
    `fact.bmb.annex_admitted`) **and** `visibility: exterior` on its background
    asset request.
  - Similarly, `loc.bmb.herbarium` and `loc.bmb.cistern` use `map_layer:
    interior` with `visibility: revealed_interior`, while `apron`, `fork`,
    `glasshouse`, `court`, `east_walk`, and `annex` use `map_layer: exterior`
    (with `visibility: exterior` on declared background assets).
- **Court guardian dialogue consistency:** Verify that every scene's `requires`
  is satisfiable together with the `requires` of each action attached in
  `scene.actions`. At `loc.bmb.court`, when admitted, `encounter.bmb.court` is
  `unresolved`, the guardians are alive, and both `fact.bmb.research_method`
  and `flag.bmb.samples_documented == true` are satisfied, both
  `actor.bmb.court_tree_1` and `actor.bmb.court_tree_2` must remain eligible
  talkable speakers whose ready dialogue scene exposes the peaceful agreement
  action (do not gate their only unresolved speaker scenes on a missing
  prerequisite).
- **Un-gated dark Herbarium ordinary attack:** The ordinary confirmed combat
  start action at `loc.bmb.herbarium` (`start_encounter` for
  `encounter.bmb.herbarium`) and its hosting scene must **not** require
  `carried_light` or `visual_witness`; an admitted party in an unlit Herbarium
  must still be able to start the spider fight. Do not add an overbroad
  `retained_web: false` gate directly onto `route.bmb.fork_herbarium` (the
  runtime departure consumer enforces binding-web refusal). Keep
  `visual_witness: true` on visual inspection actions (`glasshouse`, `court`).
- **Cistern sample record readable before pickup:** `document.bmb.sample_record`
  must be readable **both** while `source_state(source.bmb.sample_record,
  available)` at the Cistern (after `flag.bmb.samples_documented == true`, with
  admission/light/visual witness) **and** while `source_state(
  source.bmb.sample_record, carried)` — not carried-only. (The runtime document
  consumer restricts `available` source-bound documents to their source room.)
- **No empty no-op actions:** Do not declare player-triggered `fixed` actions
  with `effects: []`, `messages: []`, and `navigation: null` unless the action
  is an actual timed inspection whose completion is read by an
  `action_completed` predicate. (Dismiss actions use `navigation: {kind:
  dismiss}`, and document-opening actions use `navigation: {kind: document,
  document: ...}`.)

Before writing the initial candidate, check every declared ID against its
references and the strict schema, including collection minimums and allowed
enum values. Read each route and action from the player's side. Check it
before and after its prerequisite changes, on both banks where applicable, and
for both repair-after-detour and detour-after-repair orders. Check every quest
settlement's terminal state, reward event and variant individually. Report
ambiguities and remaining supported-surface gaps in the generation report. Use
the approved catalog for all displayed text.
