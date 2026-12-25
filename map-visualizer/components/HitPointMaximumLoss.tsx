/** BM22: paint the persisted backend reduction; current hp_max already includes it. */
export function HitPointMaximumLoss({ reduction = 0, compact = false }: {
  reduction?: number; compact?: boolean;
}) {
  if (reduction <= 0) return null;
  const explanation = `Hit Point maximum reduced by ${reduction} until a Long Rest.`;
  return <span title={explanation} aria-label={explanation}
    className="block text-xs leading-4 text-violet-200">
    {compact ? `−${reduction} max HP` : `Max HP reduced by ${reduction} · Long Rest restores it`}
  </span>;
}
