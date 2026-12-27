import assert from "node:assert/strict";
import type { ArcOptionView, RegionalArcIntent } from "./campaign";
import {
  advanceSlice2Intent,
  arcOptionActionLabel,
  canLaunchArcOption,
  filterBordersClocks,
  filterBordersForces,
  filterHeardKnowledge,
  formatLegacyRumorStatus,
  LEGACY_RUMOR_REFUTED_NOTE,
  LEGACY_SPELL_SCROLL_RULE,
  legacyWardBadge,
  legacyWardDescription,
  resolveArcLaunchIntent,
  returnToCastleIntent,
} from "./regional-launch";

function makeOption(overrides: Partial<ArcOptionView> & Pick<ArcOptionView, "id" | "arc" | "slice">): ArcOptionView {
  return {
    title: `${overrides.arc} (${overrides.slice})`,
    subtitle: "Optional regional arc",
    level_band: [5, 8],
    map_url: "/assets/maps/blackmarsh.png",
    active: false,
    started: false,
    ...overrides,
  };
}

// 1. All 5 arcs consume backend-provided launch_intent verbatim
const allFiveArcs: ArcOptionView[] = [
  makeOption({
    id: "borders:slice1",
    arc: "borders",
    slice: "slice1",
    launch_intent: {
      type: "regional_arc",
      arc: "hub",
      method: "enter_borders",
      params: { slice: "slice1" },
    },
  }),
  makeOption({
    id: "borders:slice2",
    arc: "borders",
    slice: "slice2",
    launch_intent: {
      type: "regional_arc",
      arc: "hub",
      method: "enter_borders",
      params: { slice: "slice2" },
    },
  }),
  makeOption({
    id: "legacy:slice1",
    arc: "legacy",
    slice: "slice1",
    launch_intent: {
      type: "regional_arc",
      arc: "hub",
      method: "enter_legacy",
      params: {},
    },
  }),
  makeOption({
    id: "raven:slice1",
    arc: "raven",
    slice: "slice1",
    launch_intent: {
      type: "regional_arc",
      arc: "hub",
      method: "enter_raven",
      params: { slice: "slice1" },
    },
  }),
  makeOption({
    id: "vasan:slice2",
    arc: "vasan",
    slice: "slice2",
    launch_intent: {
      type: "regional_arc",
      arc: "hub",
      method: "enter_vasan",
      params: { slice: "slice2" },
    },
  }),
  makeOption({
    id: "smoking_bay:slice1",
    arc: "smoking_bay",
    slice: "slice1",
    launch_intent: {
      type: "regional_arc",
      arc: "hub",
      method: "enter_smoking_bay",
      params: { slice: "slice1" },
    },
  }),
];

for (const opt of allFiveArcs) {
  const intent = resolveArcLaunchIntent(opt);
  assert.ok(intent, `expected launch intent for ${opt.id}`);
  assert.equal(intent.type, "regional_arc");
  assert.equal(intent.arc, opt.launch_intent?.arc);
  assert.equal(intent.method, opt.launch_intent?.method);
  assert.deepEqual(intent.params, opt.launch_intent?.params ?? {});
  assert.equal(canLaunchArcOption(opt, false), true);
  assert.equal(canLaunchArcOption(opt, true), false, `busy must disable ${opt.id}`);
}

// 2. Backend-owned method/params are never overridden or re-selected by arc name
const customMethodOpt = makeOption({
  id: "borders:custom",
  arc: "borders",
  slice: "slice1",
  launch_intent: {
    type: "regional_arc",
    arc: "borders",
    method: "resume_disputed_borders_checkpoint",
    params: { slice: "slice1", resume_token: "tok-123" },
  },
});
const customResolved = resolveArcLaunchIntent(customMethodOpt);
assert.deepEqual(customResolved, {
  type: "regional_arc",
  arc: "borders",
  method: "resume_disputed_borders_checkpoint",
  params: { slice: "slice1", resume_token: "tok-123" },
});
// Params must be cloned so caller mutations cannot corrupt ArcOptionView
assert.ok(customResolved && customResolved.params);
customResolved.params.mutated = true;
assert.equal(customMethodOpt.launch_intent?.params?.mutated, undefined);

// 3. Missing or malformed launch_intent disables launch safely (no fallback switch)
const missingIntentCases: ArcOptionView[] = [
  makeOption({ id: "borders:missing", arc: "borders", slice: "slice1" }),
  makeOption({ id: "legacy:null", arc: "legacy", slice: "slice1", launch_intent: null }),
  makeOption({
    id: "raven:empty-method",
    arc: "raven",
    slice: "slice1",
    launch_intent: { type: "regional_arc", arc: "hub", method: "", params: {} },
  }),
  makeOption({
    id: "vasan:wrong-type",
    arc: "vasan",
    slice: "slice1",
    launch_intent: {
      type: "other" as unknown as "regional_arc",
      arc: "hub",
      method: "enter_vasan",
      params: {},
    },
  }),
  makeOption({
    id: "sb:empty-arc",
    arc: "smoking_bay",
    slice: "slice1",
    launch_intent: {
      type: "regional_arc",
      arc: "" as unknown as RegionalArcIntent["arc"],
      method: "enter_smoking_bay",
      params: {},
    },
  }),
];

for (const opt of missingIntentCases) {
  assert.equal(resolveArcLaunchIntent(opt), null, `must refuse missing/invalid launch_intent for ${opt.id}`);
  assert.equal(canLaunchArcOption(opt, false), false, `must disable button for ${opt.id}`);
  assert.equal(canLaunchArcOption(opt, true), false);
}

// 4. Direct entry vs resume vs active labels (including Borders regression scenario)
assert.equal(
  arcOptionActionLabel(makeOption({ id: "borders:new", arc: "borders", slice: "slice1", active: false, started: false })),
  "Enter optional arc",
);
assert.equal(
  arcOptionActionLabel(makeOption({ id: "borders:resume", arc: "borders", slice: "slice1", active: false, started: true })),
  "Resume this arc",
);
assert.equal(
  arcOptionActionLabel(makeOption({ id: "borders:active", arc: "borders", slice: "slice1", active: true, started: true })),
  "Continue this arc",
);

// 5. Return & advance helper contracts
assert.deepEqual(returnToCastleIntent(), {
  type: "regional_arc",
  arc: "hub",
  method: "return_to_castle",
  params: {},
});
assert.deepEqual(advanceSlice2Intent("advance_borders_slice2"), {
  type: "regional_arc",
  arc: "hub",
  method: "advance_borders_slice2",
  params: {},
});
assert.deepEqual(advanceSlice2Intent("advance_raven_slice2"), {
  type: "regional_arc",
  arc: "hub",
  method: "advance_raven_slice2",
  params: {},
});

// 6. Legacy UI regression contracts: active ward precedes consumed, Rumor 13 status without spoiler, SRD 5.2 scroll rule
assert.equal(
  legacyWardBadge({ active_ward_encounter: "encounter.bml.gatehouse", coven_ward_consumed: true }),
  "Coven Ward Active",
);
assert.equal(
  legacyWardBadge({ active_ward_encounter: null, coven_ward_consumed: true }),
  "Coven Ward Used",
);
assert.equal(
  legacyWardBadge({ active_ward_encounter: null, coven_ward_consumed: false }),
  "Coven Marsh-Ward Ready",
);
assert.equal(
  legacyWardDescription(
    {
      coven_ward_boon: true,
      active_ward_encounter: "encounter.bml.gatehouse",
      coven_ward_consumed: true,
    },
    (raw) => raw.replace(/^encounter\.bml\./, ""),
  ),
  "Active for gatehouse.",
);
assert.equal(formatLegacyRumorStatus("unheard"), "Not heard yet");
assert.equal(formatLegacyRumorStatus("rumor_heard"), "Heard");
assert.equal(formatLegacyRumorStatus("refuted_false"), "Proved false");
assert.match(LEGACY_RUMOR_REFUTED_NOTE, /Darkheart/);
// "Spell Scroll", rules/SRD_CC_v5.2.pdf pp. 241-242: class spell list is mandatory, check is for higher-level spells only.
assert.match(LEGACY_SPELL_SCROLL_RULE, /class spell list/i);
assert.match(LEGACY_SPELL_SCROLL_RULE, /higher level|level is higher/i);
assert.doesNotMatch(LEGACY_SPELL_SCROLL_RULE, /\(or a DC 10/i);

// 7. Borders UI regression contracts: Sigrun force only, no dormant raw-ID clocks, no unheard rumors
assert.deepEqual(
  filterBordersForces([
    { force_id: "force.bm.0107.sigrun", nominal_force_size: 115, completed_stages: [], morale_disruption: 0, signal_warned: false, resolved: false, outcome: null },
    { force_id: "force.bmr.bateaters_1911", nominal_force_size: 105, completed_stages: [], morale_disruption: 0, signal_warned: false, resolved: false, outcome: null },
    { force_id: "force.bm.1406.egil_fleet", nominal_force_size: 150, completed_stages: [], morale_disruption: 0, signal_warned: false, resolved: false, outcome: null },
  ]).map((f) => f.force_id),
  ["force.bm.0107.sigrun"],
);
assert.deepEqual(
  filterBordersClocks([
    { clock_id: "clock.bm.0912.raider_watch", label: "Signal Tower Raider Watch", status: "dormant", elapsed_rounds: 0, deadline_rounds: 2400, stage: 0, max_stages: 3, stages_fired: [] },
    { clock_id: "clock.bm.1406.sunrise_raid", label: "clock.bm.1406.sunrise_raid", status: "dormant", elapsed_rounds: 0, deadline_rounds: 2400, stage: 0, max_stages: 3, stages_fired: [] },
    { clock_id: "clock.bm.0107.sigrun_march", label: "clock.bm.0107.sigrun_march", status: "active", elapsed_rounds: 600, deadline_rounds: 2400, stage: 1, max_stages: 3, stages_fired: [] },
  ]).map((c) => c.clock_id),
  ["clock.bm.0912.raider_watch", "clock.bm.0107.sigrun_march"],
);
assert.deepEqual(
  filterHeardKnowledge([
    { knowledge_id: "rumor.bm.10", summary: "Unheard rumor", status: "unheard", canonical_truth: "false", evidence_note: "" },
    { knowledge_id: "rumor.bm.13", summary: "Heard rumor", status: "rumor_heard", canonical_truth: "false", evidence_note: "" },
  ]).map((k) => k.knowledge_id),
  ["rumor.bm.13"],
);

console.log("regional-launch assertions passed");
