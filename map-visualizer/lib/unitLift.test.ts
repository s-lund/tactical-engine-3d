import assert from "node:assert/strict";

import { easeLift, unitFootY, unitLift } from "./unitLift";

const near = (a: number, b: number, what: string) =>
  assert.ok(Math.abs(a - b) < 1e-9, `${what}: ${a} is not ${b}`);
const unit = (more: object) => ({
  id: "wyvern",
  kind: "wyvern" as const,
  position: { x: 3, y: 4, z: 0 },
  hover_z: 0,
  flight_altitude_feet: 0,
  ...more,
});

// 1. Who stands on the ground is not lifted.
near(unitLift(unit({}), 0), 0, "ground");
near(unitLift(unit({}), 10), 0, "on top of a 10-foot object");

// 2. A flyer in an arena without measured heights: the server sends only its altitude.
near(unitLift(unit({ flight_altitude_feet: 20 }), 0), 3.3, "20 feet up");
near(unitLift(unit({ flight_altitude_feet: 5 }), 0), 0.825, "5 feet up");
near(unitLift(unit({ flight_altitude_feet: 120 }), 0), 3.6, "never out of the picture");

// 3. A measured scene counts the altitude in foot_heights_feet; it must not count twice.
near(unitLift(unit({ flight_altitude_feet: 20 }), 20), 0, "measured flyer");
near(unitFootY(unit({ flight_altitude_feet: 20 }), { wyvern: 20 }), 6, "measured flyer's feet");
near(unitFootY(unit({ flight_altitude_feet: 20 }), {}), 3.3, "plain flyer's feet");
near(unitFootY(unit({}), undefined), 0, "no heights sent");

// 4. Hovering keeps its own height: Levitate reports both numbers.
near(unitLift(unit({ hover_z: 2, flight_altitude_feet: 20 }), 0), 1.65, "Levitate");
near(unitLift(unit({ kind: "familiar_owl", hover_z: 1 }), 0), 0.33, "owl");

// 5. Going up and down takes time and ends exactly at the height.
near(easeLift(0, 3.3, 0.1), 0.25, "first step up");
near(easeLift(3.3, 0, 0.1), 3.05, "first step down");
near(easeLift(3.2, 3.3, 0.1), 3.3, "arrives");
near(easeLift(1, 1, 0.1), 1, "stays");
