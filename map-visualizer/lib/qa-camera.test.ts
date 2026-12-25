import assert from "node:assert/strict";
import { yawFromSearch } from "./qa-camera";

assert.equal(yawFromSearch(""), 0);
assert.equal(yawFromSearch("?yaw=3"), 3);
assert.equal(yawFromSearch("?yaw=-1"), 3);
assert.equal(yawFromSearch("?yaw=5"), 1);
assert.equal(yawFromSearch("?yaw=NaN"), 0);
assert.equal(yawFromSearch("?yaw=1.5"), 0);
console.log("QA camera assertions passed");
