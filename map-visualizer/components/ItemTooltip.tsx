"use client";

import { useState, type ReactNode } from "react";

export interface ItemCardData {
  id: string;
  name: string;
  category?: string;
  slot?: string | null;
  rarity?: string;
  price_gp?: number;
  sell_gp?: number | null;
  weight_lb?: number;
  qty?: number;
  quality?: "dax" | null;
  icon_url?: string | null;
  description?: string;
  stats_lines?: string[];
  magic?: boolean;
  identified?: boolean;
  requires_attunement?: boolean;
  attuned?: boolean;
  attune_reason?: string | null;
  charges?: number | null;
  max_charges?: number | null;
  stock?: number | null;
  max_stock?: number | null;
  locked_reason?: string | null;
  from_buyback?: boolean;
  rotating?: boolean;
  equipped?: boolean;
  acquired_round?: number;
  acquired_seq?: number;
  model_status?: string;
}

export const RARITY_RANK: Record<string, number> = {
  mundane: 0,
  common: 1,
  uncommon: 2,
  rare: 3,
  very_rare: 4,
  legendary: 5,
  artifact: 6,
};

export const RARITY_LABEL: Record<string, string> = {
  mundane: "Mundane",
  common: "Common",
  uncommon: "Uncommon",
  rare: "Rare",
  very_rare: "Very Rare",
  legendary: "Legendary",
  artifact: "Artifact",
};

export const RARITY_THEME: Record<
  string,
  { border: string; glow: string; text: string; badge: string }
> = {
  mundane: {
    border: "border-stone-600/90",
    glow: "bg-stone-900/85",
    text: "text-stone-100",
    badge: "border-stone-600 bg-stone-800/90 text-stone-300",
  },
  common: {
    border: "border-stone-400/80",
    glow: "bg-gradient-to-b from-stone-800/80 to-stone-950/95",
    text: "text-stone-100",
    badge: "border-stone-500 bg-stone-800/90 text-stone-200",
  },
  uncommon: {
    border: "border-emerald-500/90",
    glow: "bg-gradient-to-b from-emerald-950/60 to-stone-950/95 shadow-[inset_0_0_12px_rgba(16,185,129,0.28)]",
    text: "text-emerald-300",
    badge: "border-emerald-500/70 bg-emerald-950/80 text-emerald-200",
  },
  rare: {
    border: "border-sky-400/95",
    glow: "bg-gradient-to-b from-sky-950/65 to-stone-950/95 shadow-[inset_0_0_14px_rgba(56,189,248,0.34)]",
    text: "text-sky-300",
    badge: "border-sky-400/75 bg-sky-950/80 text-sky-200",
  },
  very_rare: {
    border: "border-fuchsia-400/95",
    glow: "bg-gradient-to-b from-fuchsia-950/65 to-stone-950/95 shadow-[inset_0_0_16px_rgba(217,70,239,0.36)]",
    text: "text-fuchsia-300",
    badge: "border-fuchsia-400/75 bg-fuchsia-950/80 text-fuchsia-200",
  },
  legendary: {
    border: "border-amber-400",
    glow: "bg-gradient-to-b from-amber-950/70 to-stone-950/95 shadow-[inset_0_0_18px_rgba(251,191,36,0.42)]",
    text: "text-amber-300",
    badge: "border-amber-400/80 bg-amber-950/85 text-amber-200",
  },
  artifact: {
    border: "border-rose-400",
    glow: "bg-gradient-to-b from-rose-950/70 to-stone-950/95 shadow-[inset_0_0_18px_rgba(251,113,133,0.45)]",
    text: "text-rose-300",
    badge: "border-rose-400/80 bg-rose-950/85 text-rose-200",
  },
};

export function rarityStyle(rarity?: string) {
  return RARITY_THEME[rarity ?? "mundane"] ?? RARITY_THEME.mundane;
}

export function categoryGlyph(category?: string): string {
  switch (category) {
    case "weapon":
      return "⚔";
    case "armor":
      return "⛨";
    case "shield":
      return "🛡";
    case "potion":
      return "🧪";
    case "scroll":
      return "📜";
    case "wand":
    case "staff":
    case "rod":
      return "✦";
    case "apparel":
    case "wondrous":
      return "💍";
    case "consumable":
      return "⚗";
    default:
      return "🎒";
  }
}

function ItemDetailCard({
  item,
  heading,
  actions,
}: {
  item: ItemCardData;
  heading?: string;
  actions?: ReactNode;
}) {
  const r = rarityStyle(item.rarity);
  const rarityText = RARITY_LABEL[item.rarity ?? "mundane"] ?? "Mundane";
  const slotText = item.slot ? item.slot.replaceAll("_", " ") : item.category ?? "gear";
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const showImg = Boolean(item.icon_url && failedUrl !== item.icon_url);

  return (
    <div
      className={`rounded-lg border ${r.border} bg-[#14110e] p-3 text-xs text-stone-200 shadow-lg`}
      data-testid="item-tooltip-card"
    >
      {heading && (
        <p className="mb-1 text-[10px] font-semibold uppercase tracking-widest text-stone-400">
          {heading}
        </p>
      )}
      <div className="flex items-start gap-2.5">
        <div
          className={`flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded border ${r.border} ${r.glow}`}
        >
          {showImg ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={item.icon_url!}
              alt=""
              className="h-full w-full object-contain p-0.5"
              onError={() => setFailedUrl(item.icon_url ?? null)}
            />
          ) : (
            <span className="text-lg">{categoryGlyph(item.category)}</span>
          )}
        </div>
        <div className="min-w-0 flex-1">
          <h4 className={`font-serif text-sm font-semibold leading-snug ${r.text}`}>
            {item.name}
            {item.quality === "dax" ? " (Dax)" : ""}
          </h4>
          <div className="mt-1 flex flex-wrap items-center gap-1">
            <span className={`rounded border px-1.5 py-0.5 text-[10px] ${r.badge}`}>
              {rarityText}
            </span>
            <span className="rounded border border-stone-700 bg-stone-900 px-1.5 py-0.5 text-[10px] capitalize text-stone-300">
              {slotText}
            </span>
            {item.identified === false && (
              <span className="rounded border border-violet-500/70 bg-violet-950/70 px-1.5 py-0.5 text-[10px] text-violet-200">
                Unidentified
              </span>
            )}
            {item.attuned && (
              <span className="rounded border border-amber-400/80 bg-amber-950/70 px-1.5 py-0.5 text-[10px] text-amber-200">
                ◆ Attuned
              </span>
            )}
            {item.from_buyback && (
              <span className="rounded border border-teal-500/70 bg-teal-950/70 px-1.5 py-0.5 text-[10px] text-teal-200">
                Buyback
              </span>
            )}
            {item.rotating && !item.from_buyback && (
              <span className="rounded border border-indigo-400/70 bg-indigo-950/70 px-1.5 py-0.5 text-[10px] text-indigo-200">
                Rotating Curio
              </span>
            )}
          </div>
        </div>
      </div>

      {item.stats_lines && item.stats_lines.length > 0 && (
        <ul className="mt-2 space-y-0.5 border-t border-stone-800 pt-2 text-[11px] text-amber-100/95">
          {item.stats_lines.map((line, i) => (
            <li key={i}>{line}</li>
          ))}
        </ul>
      )}

      {item.description && (
        <p className="mt-2 border-t border-stone-800 pt-2 leading-4 text-stone-300">
          {item.description}
        </p>
      )}

      <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-stone-800 pt-2 text-[11px] text-stone-400">
        <span>
          {item.price_gp !== undefined
            ? `Price: ${item.price_gp.toLocaleString()} gp`
            : item.sell_gp != null
              ? `Sell value: ${item.sell_gp.toLocaleString()} gp`
              : "Not for resale"}
        </span>
        {item.weight_lb !== undefined && <span>{item.weight_lb.toFixed(1)} lb</span>}
        {item.max_charges ? (
          <span className="text-sky-300">
            Charges: {item.charges ?? item.max_charges}/{item.max_charges}
          </span>
        ) : null}
        {item.stock !== undefined && item.stock !== null && (
          <span className="text-amber-300">
            Stock: {item.stock}
            {item.max_stock ? `/${item.max_stock}` : ""}
          </span>
        )}
      </div>

      {item.locked_reason && (
        <p className="mt-2 rounded border border-red-800/70 bg-red-950/40 px-2 py-1 text-[11px] text-red-200">
          🔒 {item.locked_reason}
        </p>
      )}

      {item.attune_reason && item.requires_attunement && !item.attuned && (
        <p className="mt-1.5 text-[11px] text-amber-300/90">{item.attune_reason}</p>
      )}

      {actions && <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-stone-800 pt-2">{actions}</div>}
    </div>
  );
}

export function ItemTooltip({
  item,
  equippedCompare,
  actions,
}: {
  item: ItemCardData | null;
  equippedCompare?: ItemCardData | null;
  actions?: ReactNode;
}) {
  if (!item) {
    return (
      <div className="rounded-lg border border-stone-800 bg-stone-950/60 p-3 text-xs text-stone-400">
        Hover or select an item tile to inspect its SRD 5.2.1 stats, rarity, attunement, and slot comparison.
      </div>
    );
  }

  return (
    <div className={equippedCompare && equippedCompare.id !== item.id ? "grid gap-2 md:grid-cols-2" : ""}>
      <ItemDetailCard item={item} actions={actions} />
      {equippedCompare && equippedCompare.id !== item.id && (
        <ItemDetailCard item={equippedCompare} heading="Currently Equipped" />
      )}
    </div>
  );
}
