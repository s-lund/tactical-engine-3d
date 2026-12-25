import assert from "node:assert/strict";
import type { ArcOptionView, RegionalArcIntent } from "./campaign";
import {
  advanceSlice2Intent,
  arcOptionActionLabel,
  canLaunchArcOption,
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

console.log("regional-launch assertions passed");
