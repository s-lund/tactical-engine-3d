/** Character Creation → Generate Your Scores. rules/SRD_CC_v5.2.pdf. */

import type { AbilityName, CharacterDraft, ScoreMethod } from "./frame";

type BackgroundAsi = CharacterDraft["background_asi"];

const ABILITY_SCORE_CAP = 20;

export function costOf(
  score: number,
  costs: Record<string, number>,
): number | undefined {
  const value = costs[String(score)];
  return typeof value === "number" ? value : undefined;
}

export function zipScores(
  abilities: readonly AbilityName[],
  values: readonly number[],
): Record<string, number> {
  return Object.fromEntries(
    abilities.map((ability, index) => [ability, values[index] ?? 8]),
  );
}

export function isStandardAssignment(
  scores: Record<string, number> | null | undefined,
  abilities: readonly AbilityName[],
  array: readonly number[],
): boolean {
  if (!scores) {
    return false;
  }
  const assigned = abilities.map((ability) => scores[ability]);
  if (assigned.some((value) => typeof value !== "number")) {
    return false;
  }
  const left = [...assigned].sort((a, b) => a - b);
  const right = [...array].sort((a, b) => a - b);
  return left.length === right.length && left.every((value, i) => value === right[i]);
}

export function assignStandardScore(
  scores: Record<string, number>,
  ability: AbilityName,
  next: number,
  abilities: readonly AbilityName[],
): Record<string, number> {
  const current = scores[ability];
  if (current === next) {
    return scores;
  }
  const swapped = { ...scores, [ability]: next };
  const other = abilities.find((key) => key !== ability && scores[key] === next);
  if (other !== undefined && current !== undefined) {
    swapped[other] = current;
  }
  return swapped;
}

export function pointBuySpent(
  scores: Record<string, number> | null | undefined,
  abilities: readonly AbilityName[],
  costs: Record<string, number>,
): number | null {
  if (!scores) {
    return null;
  }
  let spent = 0;
  for (const ability of abilities) {
    const cost = costOf(scores[ability], costs);
    if (cost === undefined) {
      return null;
    }
    spent += cost;
  }
  return spent;
}

export function backgroundIncreaseFor(
  ability: AbilityName,
  asi: BackgroundAsi,
  backgroundAbilities: readonly AbilityName[],
): number {
  if (asi.mode === "plus1_all") {
    return backgroundAbilities.includes(ability) ? 1 : 0;
  }
  if (asi.plus2 === ability) {
    return 2;
  }
  if (asi.plus1 === ability) {
    return 1;
  }
  return 0;
}

/** Bought score plus background increase, capped at 20. */
export function effectiveAbilityScore(
  bought: number,
  ability: AbilityName,
  asi: BackgroundAsi,
  backgroundAbilities: readonly AbilityName[],
): number {
  return Math.min(
    ABILITY_SCORE_CAP,
    bought + backgroundIncreaseFor(ability, asi, backgroundAbilities),
  );
}

export function canChangePointBuy(
  score: number,
  delta: 1 | -1,
  remaining: number,
  costs: Record<string, number>,
): boolean {
  const next = score + delta;
  const currentCost = costOf(score, costs);
  const nextCost = costOf(next, costs);
  if (currentCost === undefined || nextCost === undefined) {
    return false;
  }
  return remaining >= nextCost - currentCost;
}

export function scoresForMethod(
  method: ScoreMethod,
  current: Record<string, number> | null | undefined,
  abilities: readonly AbilityName[],
  classArray: readonly number[],
  standardArray: readonly number[],
  costs: Record<string, number>,
  budget: number,
): Record<string, number> | null {
  if (method === "class_array") {
    return null;
  }
  const fallback = zipScores(
    abilities,
    classArray.length === abilities.length ? classArray : standardArray,
  );
  if (method === "standard") {
    return isStandardAssignment(current, abilities, standardArray)
      ? current!
      : fallback;
  }
  const spent = pointBuySpent(current, abilities, costs);
  return spent === budget ? current! : fallback;
}

export function scoresStepReady(
  method: ScoreMethod,
  scores: Record<string, number> | null | undefined,
  abilities: readonly AbilityName[],
  standardArray: readonly number[],
  costs: Record<string, number>,
  budget: number,
): boolean {
  if (method === "class_array") {
    return true;
  }
  if (method === "standard") {
    return isStandardAssignment(scores, abilities, standardArray);
  }
  return pointBuySpent(scores, abilities, costs) === budget;
}
