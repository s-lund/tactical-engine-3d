"use client";

import { useMemo, useState } from "react";
import {
  categoryGlyph,
  RARITY_RANK,
  rarityStyle,
  type ItemCardData,
} from "./ItemTooltip";

export type CategoryFilter =
  | "all"
  | "weapon"
  | "armor_shield"
  | "potion"
  | "scroll"
  | "arcane"
  | "apparel"
  | "gear";

export type SortMode =
  | "price"
  | "rarity"
  | "type"
  | "name"
  | "weight"
  | "date_found";

export interface GridTileEntry {
  key: string;
  item: ItemCardData;
  badgeText?: string;
  stagedQty?: number;
  disabled?: boolean;
  disabledHint?: string;
}

const CATEGORY_TABS: readonly {
  id: CategoryFilter;
  icon: string;
  label: string;
  matches: (cat?: string) => boolean;
}[] = [
  { id: "all", icon: "∞", label: "All", matches: () => true },
  { id: "weapon", icon: "⚔", label: "Weapons", matches: (c) => c === "weapon" },
  {
    id: "armor_shield",
    icon: "🛡",
    label: "Armor & Shields",
    matches: (c) => c === "armor" || c === "shield",
  },
  {
    id: "potion",
    icon: "🧪",
    label: "Potions & Consumables",
    matches: (c) => c === "potion" || c === "consumable",
  },
  { id: "scroll", icon: "📜", label: "Scrolls", matches: (c) => c === "scroll" },
  {
    id: "arcane",
    icon: "✦",
    label: "Wands, Staves & Rods",
    matches: (c) => c === "wand" || c === "staff" || c === "rod",
  },
  {
    id: "apparel",
    icon: "💍",
    label: "Apparel & Wondrous",
    matches: (c) => c === "apparel" || c === "wondrous",
  },
  {
    id: "gear",
    icon: "🎒",
    label: "Adventuring Gear",
    matches: (c) => !c || c === "gear",
  },
];

export function ItemGrid({
  entries,
  selectedKey,
  onSelect,
  onHover,
  onPrimaryAction,
  includeInventorySorts = false,
  defaultSort = "rarity",
  emptyText = "No matching items.",
  testIdPrefix = "item-grid",
  maxGridHeightClass = "max-h-[340px]",
}: {
  entries: GridTileEntry[];
  selectedKey?: string | null;
  onSelect?: (entry: GridTileEntry) => void;
  onHover?: (entry: GridTileEntry | null) => void;
  onPrimaryAction?: (entry: GridTileEntry) => void;
  includeInventorySorts?: boolean;
  defaultSort?: SortMode;
  emptyText?: string;
  testIdPrefix?: string;
  maxGridHeightClass?: string;
}) {
  const [category, setCategory] = useState<CategoryFilter>("all");
  const [sortBy, setSortBy] = useState<SortMode>(defaultSort);
  const [sortAsc, setSortAsc] = useState<boolean>(defaultSort === "name" || defaultSort === "type");
  const [search, setSearch] = useState("");
  const [brokenIcons, setBrokenIcons] = useState<Record<string, true>>({});

  const sortOptions: { id: SortMode; label: string }[] = useMemo(
    () => [
      { id: "price", label: "Price" },
      { id: "rarity", label: "Rarity" },
      { id: "type", label: "Type" },
      { id: "name", label: "Name" },
      ...(includeInventorySorts
        ? [
            { id: "weight" as const, label: "Weight" },
            { id: "date_found" as const, label: "Date Found" },
          ]
        : []),
    ],
    [includeInventorySorts],
  );

  const visible = useMemo(() => {
    const activeTab = CATEGORY_TABS.find((t) => t.id === category) ?? CATEGORY_TABS[0];
    const q = search.trim().toLowerCase();
    const filtered = entries.filter((entry) => {
      if (!activeTab.matches(entry.item.category)) return false;
      if (q && !entry.item.name.toLowerCase().includes(q) && !(entry.item.category ?? "").includes(q)) {
        return false;
      }
      return true;
    });
    const dir = sortAsc ? 1 : -1;
    return [...filtered].sort((a, b) => {
      let cmp = 0;
      if (sortBy === "price") {
        const pa = a.item.price_gp ?? a.item.sell_gp ?? 0;
        const pb = b.item.price_gp ?? b.item.sell_gp ?? 0;
        cmp = pa - pb;
      } else if (sortBy === "rarity") {
        cmp = (RARITY_RANK[a.item.rarity ?? "mundane"] ?? 0) - (RARITY_RANK[b.item.rarity ?? "mundane"] ?? 0);
      } else if (sortBy === "type") {
        cmp = (a.item.category ?? "").localeCompare(b.item.category ?? "");
      } else if (sortBy === "weight") {
        cmp = (a.item.weight_lb ?? 0) - (b.item.weight_lb ?? 0);
      } else if (sortBy === "date_found") {
        const ra = a.item.acquired_round ?? 0;
        const rb = b.item.acquired_round ?? 0;
        cmp = ra !== rb ? ra - rb : (a.item.acquired_seq ?? 0) - (b.item.acquired_seq ?? 0);
      } else {
        cmp = a.item.name.localeCompare(b.item.name);
      }
      if (cmp !== 0) return cmp * dir;
      return a.item.name.localeCompare(b.item.name);
    });
  }, [entries, category, search, sortBy, sortAsc]);

  return (
    <div className="space-y-2" data-testid={testIdPrefix}>
      {/* Category Filter Icon Bar (BG3 style) */}
      <div
        className="flex flex-wrap items-center gap-1 rounded-lg border border-stone-800 bg-stone-950/90 p-1.5"
        role="toolbar"
        aria-label="Category filter"
      >
        {CATEGORY_TABS.map((tab) => {
          const active = category === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              title={tab.label}
              aria-label={`Filter: ${tab.label}`}
              aria-pressed={active}
              data-testid={`${testIdPrefix}-cat-${tab.id}`}
              onClick={() => setCategory(tab.id)}
              className={`flex h-7 w-7 items-center justify-center rounded-full border text-xs transition ${
                active
                  ? "border-amber-300 bg-amber-900/60 text-amber-100 shadow-[0_0_8px_rgba(251,191,36,0.35)]"
                  : "border-stone-700 bg-stone-900 text-stone-400 hover:border-stone-500 hover:text-stone-100"
              }`}
            >
              {tab.icon}
            </button>
          );
        })}

        <div className="ml-auto flex flex-wrap items-center gap-1.5">
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search…"
            aria-label="Search items"
            className="w-24 rounded border border-stone-700 bg-stone-900 px-2 py-1 text-xs text-stone-100 placeholder:text-stone-500 focus:border-amber-400 focus:outline-none sm:w-28"
          />
          <label className="flex items-center gap-1 text-[11px] text-stone-400">
            <span className="sr-only">Order by</span>
            <select
              aria-label="Order by"
              data-testid={`${testIdPrefix}-sort`}
              value={sortBy}
              onChange={(e) => {
                const next = e.target.value as SortMode;
                setSortBy(next);
                setSortAsc(next === "name" || next === "type");
              }}
              className="rounded border border-stone-700 bg-stone-900 px-1.5 py-1 text-xs text-stone-100"
            >
              {sortOptions.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  Order: {opt.label}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            title={sortAsc ? "Ascending" : "Descending"}
            aria-label="Toggle sort direction"
            data-testid={`${testIdPrefix}-sort-dir`}
            onClick={() => setSortAsc((prev) => !prev)}
            className="rounded border border-stone-700 bg-stone-900 px-1.5 py-1 text-xs text-stone-300 hover:border-amber-400"
          >
            {sortAsc ? "↑" : "↓"}
          </button>
        </div>
      </div>

      {/* Icon Grid */}
      {visible.length === 0 ? (
        <p className="rounded border border-stone-800 bg-stone-950/60 p-4 text-center text-xs text-stone-400">
          {emptyText}
        </p>
      ) : (
        <div
          className={`grid ${maxGridHeightClass} grid-cols-[repeat(auto-fill,minmax(56px,1fr))] gap-1.5 overflow-y-auto rounded-lg border border-stone-800 bg-[#0d0b09] p-2`}
          role="listbox"
          aria-label="Item grid"
          onMouseLeave={() => onHover?.(null)}
        >
          {visible.map((entry) => {
            const { item } = entry;
            const r = rarityStyle(item.rarity);
            const selected = selectedKey === entry.key;
            const locked = Boolean(item.locked_reason);
            const staged = (entry.stagedQty ?? 0) > 0;
            return (
              <button
                key={entry.key}
                type="button"
                role="option"
                aria-selected={selected}
                aria-label={`${item.name}${item.price_gp !== undefined ? ` — ${item.price_gp} gp` : ""}`}
                title={`${item.name}${entry.disabledHint ? ` (${entry.disabledHint})` : ""}`}
                data-testid={`${testIdPrefix}-tile-${item.id}`}
                onMouseEnter={() => onHover?.(entry)}
                onFocus={() => onHover?.(entry)}
                onClick={() => {
                  onSelect?.(entry);
                  if (!entry.disabled && !locked && onPrimaryAction) {
                    onPrimaryAction(entry);
                  }
                }}
                className={`group relative flex h-14 w-14 items-center justify-center overflow-hidden rounded border-2 transition ${r.border} ${r.glow} ${
                  selected ? "ring-2 ring-amber-300 ring-offset-1 ring-offset-black" : ""
                } ${locked || entry.disabled ? "opacity-45 grayscale-[30%]" : "hover:brightness-125"}`}
              >
                {item.icon_url && !brokenIcons[item.icon_url] ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={item.icon_url}
                    alt=""
                    className="h-11 w-11 object-contain"
                    onError={() => {
                      if (item.icon_url) {
                        setBrokenIcons((prev) => ({ ...prev, [item.icon_url!]: true }));
                      }
                    }}
                  />
                ) : (
                  <span className="text-xl">{categoryGlyph(item.category)}</span>
                )}

                {/* Top-left indicators: Attuned / Unidentified / Equipped / Locked */}
                <span className="pointer-events-none absolute left-0.5 top-0.5 flex gap-0.5 text-[9px] font-bold leading-none">
                  {locked && (
                    <span className="rounded bg-black/80 px-0.5 text-red-300">🔒</span>
                  )}
                  {item.identified === false && (
                    <span className="rounded bg-violet-950/95 px-1 text-violet-200">?</span>
                  )}
                  {item.attuned && (
                    <span className="rounded bg-amber-950/95 px-0.5 text-amber-300">◆</span>
                  )}
                  {item.equipped && (
                    <span className="rounded bg-stone-900/95 px-1 text-amber-200">E</span>
                  )}
                </span>

                {/* Top-right staged cart count or rotating curio marker */}
                {staged ? (
                  <span className="pointer-events-none absolute right-0.5 top-0.5 rounded bg-amber-400 px-1 text-[9px] font-bold text-black shadow">
                    ✓{entry.stagedQty}
                  </span>
                ) : item.rotating ? (
                  <span
                    aria-hidden="true"
                    className="pointer-events-none absolute right-0.5 top-0.5 rounded bg-amber-950/95 px-0.5 text-[9px] font-bold text-amber-300"
                  >
                    ✦
                  </span>
                ) : null}

                {/* Bottom-right quantity / finite stock */}
                {(entry.badgeText || (item.qty && item.qty > 1) || (item.stock !== undefined && item.stock !== null)) && (
                  <span className="pointer-events-none absolute bottom-0.5 right-0.5 rounded bg-black/85 px-1 text-[10px] font-semibold leading-tight text-stone-100">
                    {entry.badgeText ??
                      (item.stock !== undefined && item.stock !== null
                        ? `${item.stock}`
                        : item.qty && item.qty > 1
                          ? `${item.qty}`
                          : "")}
                  </span>
                )}

                {/* Bottom-left price tag */}
                {item.price_gp !== undefined && item.price_gp > 0 && (
                  <span className="pointer-events-none absolute bottom-0.5 left-0.5 rounded bg-black/80 px-0.5 text-[9px] font-medium text-amber-300">
                    {item.price_gp >= 1000 ? `${(item.price_gp / 1000).toFixed(1)}k` : item.price_gp}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
