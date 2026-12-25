import assert from "node:assert/strict";

import type { AbilityName } from "./frame";
import {
  assignStandardScore,
  backgroundIncreaseFor,
  canChangePointBuy,
  costOf,
  effectiveAbilityScore,
  isStandardAssignment,
  pointBuySpent,
  scoresForMethod,
  scoresStepReady,
  zipScores,
} from "./scores";

const abilities: AbilityName[] = [
  "strength",
  "dexterity",
  "constitution",
  "intelligence",
  "wisdom",
  "charisma",
];
const standard = [15, 14, 13, 12, 10, 8];
const fighter = [15, 14, 13, 8, 10, 12];
const costs: Record<string, number> = {
  "8": 0,
  "9": 1,
  "10": 2,
  "11": 3,
  "12": 4,
  "13": 5,
  "14": 7,
  "15": 9,
};

const classScores = zipScores(abilities, fighter);
const allFifteens = zipScores(abilities, [15, 15, 15, 15, 15, 15]);

assert.equal(costOf(14, costs), 7);
assert.equal(costOf(15, costs), 9);
assert.equal(isStandardAssignment(classScores, abilities, standard), true);
assert.equal(isStandardAssignment(allFifteens, abilities, standard), false);
assert.equal(pointBuySpent(classScores, abilities, costs), 27);
assert.equal(pointBuySpent(allFifteens, abilities, costs), 54);

const swapped = assignStandardScore(classScores, "intelligence", 15, abilities);
assert.deepEqual(swapped.intelligence, 15);
assert.deepEqual(swapped.strength, 8);
assert.equal(isStandardAssignment(swapped, abilities, standard), true);

assert.equal(canChangePointBuy(15, 1, 0, costs), false);
assert.equal(canChangePointBuy(15, -1, 0, costs), true);
assert.equal(canChangePointBuy(8, -1, 27, costs), false);
assert.equal(canChangePointBuy(13, 1, 2, costs), true);
assert.equal(canChangePointBuy(13, 1, 1, costs), false);

assert.equal(
  scoresForMethod("class_array", allFifteens, abilities, fighter, standard, costs, 27),
  null,
);
assert.deepEqual(
  scoresForMethod("standard", allFifteens, abilities, fighter, standard, costs, 27),
  classScores,
);
assert.deepEqual(
  scoresForMethod("point_buy", allFifteens, abilities, fighter, standard, costs, 27),
  classScores,
);
assert.equal(
  scoresForMethod("point_buy", classScores, abilities, fighter, standard, costs, 27),
  classScores,
);

assert.equal(
  scoresStepReady("class_array", null, abilities, standard, costs, 27),
  true,
);
assert.equal(
  scoresStepReady("standard", allFifteens, abilities, standard, costs, 27),
  false,
);
assert.equal(
  scoresStepReady("point_buy", classScores, abilities, standard, costs, 27),
  true,
);

const acolyte = ["intelligence", "wisdom", "charisma"] as const;
const acolyteAsi = {
  mode: "plus2_plus1" as const,
  plus2: "charisma" as const,
  plus1: "wisdom" as const,
};
assert.equal(backgroundIncreaseFor("charisma", acolyteAsi, acolyte), 2);
assert.equal(backgroundIncreaseFor("wisdom", acolyteAsi, acolyte), 1);
assert.equal(backgroundIncreaseFor("strength", acolyteAsi, acolyte), 0);
assert.equal(effectiveAbilityScore(15, "charisma", acolyteAsi, acolyte), 17);
assert.equal(effectiveAbilityScore(8, "strength", acolyteAsi, acolyte), 8);
assert.equal(
  effectiveAbilityScore(15, "intelligence", { mode: "plus1_all" }, acolyte),
  16,
);
assert.equal(
  effectiveAbilityScore(19, "charisma", acolyteAsi, acolyte),
  20,
);

console.log("score assignment helpers ok");
