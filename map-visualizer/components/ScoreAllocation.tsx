"use client";

import type { AbilityName, CharacterDraft, CharacterOptions } from "@/lib/frame";
import { canChangePointBuy, effectiveAbilityScore, pointBuySpent } from "@/lib/scores";
import { characterLabel } from "@/components/CharacterSummary";

/** Character Creation → Generate Your Scores (Point Cost), rules/SRD_CC_v5.2.pdf. */
export function ScoreAllocation({ draft, options, onScores }: {
  draft: CharacterDraft; options: CharacterOptions; onScores: (scores: Record<string, number>) => void;
}) {
  const klass = options.classes.find((item) => item.id === draft.class_id)!;
  const scores = draft.scores ?? klass.suggested_scores;
  const spent = pointBuySpent(scores, options.abilities, options.point_buy_costs);
  const remaining = options.point_buy_points - (spent ?? 0);
  const background = options.backgrounds.find((item) => item.id === draft.background_id)!;
  return <div className="space-y-4 text-sm text-zinc-300">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <p aria-live="polite" className="text-lg font-semibold text-amber-200">{remaining} / {options.point_buy_points} points remaining</p>
      <button type="button" onClick={() => onScores({ ...klass.suggested_scores })} className="rounded border border-zinc-600 px-3 py-2">Reset to class suggestion</button>
    </div>
    <p>Use + and − to allocate your points. Base scores range from 8 to 15; higher scores cost more. Your {background.name} bonuses are included in the final score.</p>
    <div className="overflow-x-auto">
      <table className="w-full text-left tabular-nums">
        <thead className="text-xs text-zinc-400"><tr><th className="pb-2">Ability</th><th className="pb-2 text-center">Base</th><th className="pb-2 text-center">Bonus</th><th className="pb-2 text-center">Final</th><th className="pb-2 text-center">Modifier</th></tr></thead>
        <tbody>{options.abilities.map((ability: AbilityName) => {
          const score = scores[ability];
          const final = effectiveAbilityScore(score, ability, draft.background_asi, background.abilities);
          const modifier = Math.floor((final - 10) / 2);
          return <tr key={ability} className="border-t border-zinc-700">
            <th scope="row" className="py-3 pr-2 font-medium">{characterLabel(ability)}</th>
            <td className="py-3"><div className="flex items-center justify-center gap-2">
              {([-1, 1] as const).map((delta) => <span key={delta} className="contents">
                {delta === 1 && <span aria-label={`${ability} base score`} className="min-w-5 text-center">{score}</span>}
                <button type="button" aria-label={`${delta === 1 ? "Increase" : "Decrease"} ${ability}`}
                  disabled={!canChangePointBuy(score, delta, remaining, options.point_buy_costs)}
                  onClick={() => onScores({ ...scores, [ability]: score + delta })}
                  className="h-8 w-8 shrink-0 rounded border border-zinc-600 text-lg disabled:opacity-30">{delta === 1 ? "+" : "−"}</button>
              </span>)}
            </div></td>
            <td className="text-center text-amber-200">{final > score ? `+${final - score}` : "—"}</td>
            <td aria-label={`${ability} final score`} className="text-center font-semibold text-zinc-100">{final}</td>
            <td className="text-center">{modifier >= 0 ? "+" : ""}{modifier}</td>
          </tr>;
        })}</tbody>
      </table>
    </div>
    <p className="text-xs text-zinc-400">Spend all {options.point_buy_points} points to continue. Changing class keeps your allocation; Reset applies the current class suggestion.</p>
  </div>;
}
