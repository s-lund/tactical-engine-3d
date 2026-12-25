import assert from "node:assert/strict";
import {
  hashString,
  hashTile,
  pickSeeded,
  seededFloat,
  seededRange,
  seededTileFloat,
} from "./seededRandom";
import {
  VISUAL_QA_FROZEN_TIME,
  consumePlaybackDelta,
  getAmbientDelta,
  getVisualTime,
  isReducedMotion,
  isTuneMode,
  isVisualQA,
  resetHitStop,
  setReducedMotion,
  setVisualQAOverride,
  triggerHitStop,
} from "./visualClock";

// Seeded PRNG determinism.
assert.equal(hashString("goblin-1"), hashString("goblin-1"));
assert.notEqual(hashString("goblin-1"), hashString("goblin-2"));
assert.equal(hashTile(7, 12), hashTile(7, 12));
assert.notEqual(hashTile(7, 12), hashTile(12, 7));

const f = seededFloat("fighter-1");
assert.ok(f >= 0 && f < 1);
assert.equal(f, seededFloat("fighter-1"));

const r = seededRange("oak-1", 0.9, 1.1);
assert.ok(r >= 0.9 && r < 1.1);
assert.equal(seededTileFloat(3, 4, 2), seededTileFloat(3, 4, 2));
assert.equal(pickSeeded(["a", "b", "c"], "hit:1"), pickSeeded(["a", "b", "c"], "hit:1"));

// Visual QA clock freezing & query parsing.
assert.equal(isVisualQA("?visualQA=1"), true);
assert.equal(isVisualQA("?check=visual_f2&visualQA=1"), true);
assert.equal(isVisualQA("?check=visual_f2"), false);
assert.equal(isTuneMode("?tune=1"), true);
assert.equal(isTuneMode("?check=visual_f2"), false);

setVisualQAOverride(true);
assert.equal(getVisualTime(42.5), VISUAL_QA_FROZEN_TIME);
assert.equal(getAmbientDelta(0.016), 0);
assert.equal(isReducedMotion(), true);

// Hit-stop is suppressed under visualQA.
resetHitStop();
triggerHitStop(120);
assert.equal(consumePlaybackDelta(0.05), 0.05);

// Normal mode advances time and respects hit-stop unless Reduce Motion is set.
setVisualQAOverride(false);
setReducedMotion(false);
assert.equal(getVisualTime(12.25), 12.25);
assert.equal(getAmbientDelta(0.016), 0.016);

triggerHitStop(100);
assert.equal(consumePlaybackDelta(0.04), 0);
assert.ok(Math.abs(consumePlaybackDelta(0.08) - 0.02) < 1e-6);

setReducedMotion(true);
triggerHitStop(100);
assert.equal(consumePlaybackDelta(0.05), 0.05);

setReducedMotion(false);
setVisualQAOverride(null);
resetHitStop();

console.log("visualClock & seededRandom tests passed");
