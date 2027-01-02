"use client";

import { useEffect, useMemo, useState } from "react";
import { CharacterPortrait } from "./CharacterPortrait";
import { ItemGrid, type GridTileEntry } from "./ItemGrid";
import { ItemTooltip, type ItemCardData } from "./ItemTooltip";
import { fetchCampaignMerchant } from "@/lib/api";
import type {
  CampaignIntent,
  CampaignShopOffer,
  CampaignShopView,
  CampaignView,
} from "@/lib/campaign";
import type { CarriedItemRow } from "@/lib/equipment";
import type { UnitKind } from "@/lib/types";

interface StagedBuy {
  offer: CampaignShopOffer;
  qty: number;
}

interface StagedSell {
  heroId: string;
  heroName: string;
  item: CarriedItemRow;
  unitPrice: number;
  qty: number;
}

function carriedToCard(item: CarriedItemRow): ItemCardData {
  return {
    id: item.id,
    name: item.name,
    category: item.category,
    slot: item.slot,
    rarity: item.rarity,
    sell_gp: item.sell_gp,
    weight_lb: item.weight,
    qty: item.qty,
    quality: item.quality,
    icon_url: item.icon_url,
    description: item.description,
    stats_lines: item.stats_lines,
    magic: item.magic,
    identified: item.identified,
    requires_attunement: item.requires_attunement,
    attuned: item.attuned,
    attune_reason: item.attune_reason,
    charges: item.charges,
    max_charges: item.max_charges,
    equipped: item.equipped,
    acquired_round: item.acquired_round,
    acquired_seq: item.acquired_seq,
    model_status: item.model_status,
  };
}

function offerToCard(offer: CampaignShopOffer): ItemCardData {
  return {
    id: offer.item,
    name: offer.name,
    category: offer.category,
    slot: offer.slot,
    rarity: offer.rarity,
    price_gp: offer.price_gp,
    weight_lb: offer.weight_lb,
    qty: offer.qty,
    quality: offer.quality,
    icon_url: offer.icon_url,
    description: offer.description,
    stats_lines: offer.stats_lines,
    identified: offer.identified,
    requires_attunement: offer.requires_attunement,
    charges: offer.charges,
    max_charges: offer.max_charges,
    stock: offer.stock,
    max_stock: offer.max_stock,
    locked_reason: offer.locked_reason,
    from_buyback: offer.from_buyback,
    rotating: offer.rotating,
    model_status: offer.model_status,
  };
}

export function BarterModal({
  data,
  initialShop,
  busy,
  onIntent,
}: {
  data: CampaignView;
  initialShop: CampaignShopView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [activeShopId, setActiveShopId] = useState(initialShop.id);
  const [fetchedShop, setFetchedShop] = useState<CampaignShopView | null>(null);
  const [loadingShopId, setLoadingShopId] = useState<string | null>(null);
  const [heroId, setHeroId] = useState(data.eligible_heroes[0]?.id ?? data.equipment[0]?.id ?? "");
  const [merchantTab, setMerchantTab] = useState<"stock" | "buyback">("stock");
  const [stagedBuys, setStagedBuys] = useState<Record<string, StagedBuy>>({});
  const [stagedSells, setStagedSells] = useState<Record<string, StagedSell>>({});
  const [inspected, setInspected] = useState<ItemCardData | null>(null);
  const [selectedKey, setSelectedKey] = useState<string | null>(null);

  const inlineShop =
    data.merchant?.id === activeShopId
      ? data.merchant
      : data.view.shop?.id === activeShopId
        ? data.view.shop
        : null;
  const shop = inlineShop ?? (fetchedShop?.id === activeShopId ? fetchedShop : initialShop);
  const loadingShop = !inlineShop && loadingShopId === activeShopId;

  // Fetch non-default hub merchant asynchronously when switching tabs or after campaign revision updates
  useEffect(() => {
    if (inlineShop) return;
    let cancelled = false;
    fetchCampaignMerchant(data.id, activeShopId)
      .then((next) => {
        if (!cancelled && next) setFetchedShop(next);
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoadingShopId((cur) => (cur === activeShopId ? null : cur));
      });
    return () => {
      cancelled = true;
    };
  }, [data.id, data.revision, activeShopId, inlineShop]);

  const activeHero = useMemo(
    () => data.equipment.find((e) => e.id === heroId) ?? data.equipment[0],
    [data.equipment, heroId],
  );
  const activePartyMember = useMemo(
    () => data.party.find((p) => p.unit.id === activeHero?.id) ?? data.party[0],
    [data.party, activeHero],
  );

  // Compute comparison item (what active hero currently wears in the hovered item's slot)
  const equippedCompare = useMemo<ItemCardData | null>(() => {
    if (!inspected?.slot || !activeHero) return null;
    const eq = activeHero.equipped;
    let eqId: string | null = null;
    if (inspected.slot === "main_hand" || inspected.slot === "off_hand") {
      const set = eq.weapon_sets[eq.active_set];
      eqId = (set?.[inspected.slot] as string | null) ?? null;
    } else if (inspected.slot === "ring") {
      eqId = (eq.ring_left as string | null) ?? (eq.ring_right as string | null) ?? null;
    } else {
      eqId = (eq[inspected.slot] as string | null) ?? null;
    }
    if (!eqId) return null;
    const found = activeHero.carried.find((c) => c.id === eqId);
    return found ? carriedToCard(found) : null;
  }, [inspected, activeHero]);

  // Build Hero Left-Pane Grid Entries
  const heroEntries = useMemo<GridTileEntry[]>(() => {
    if (!activeHero) return [];
    const saleMap = new Map<string, number>();
    for (const s of shop.sales) {
      if (s.hero !== activeHero.id) continue;
      const k = s.instance_id ? `inst:${s.instance_id}` : `id:${s.item}:${s.quality ?? ""}`;
      saleMap.set(k, s.price_gp);
    }
    return activeHero.carried.map((item, idx) => {
      const key = item.instance_id
        ? `hero:${activeHero.id}:inst:${item.instance_id}`
        : `hero:${activeHero.id}:id:${item.id}:${item.quality ?? ""}:${idx}`;
      const lookup = item.instance_id
        ? `inst:${item.instance_id}`
        : `id:${item.id}:${item.quality ?? ""}`;
      const sellPrice = saleMap.get(lookup) ?? item.sell_gp ?? null;
      const canSell = sellPrice !== null && sellPrice > 0 && !item.attuned && !item.equipped;
      const disabledHint = item.attuned
        ? "Unattune before selling"
        : item.equipped
          ? "Unequip before selling"
          : sellPrice == null
            ? "Cannot be sold"
            : undefined;
      return {
        key,
        item: { ...carriedToCard(item), sell_gp: sellPrice },
        stagedQty: stagedSells[key]?.qty ?? 0,
        disabled: !canSell,
        disabledHint,
      };
    });
  }, [activeHero, shop.sales, stagedSells]);

  // Build Merchant Right-Pane Grid Entries
  const merchantOffers = useMemo(
    () => (merchantTab === "buyback" ? (shop.buyback ?? []) : shop.offers),
    [merchantTab, shop.buyback, shop.offers],
  );
  const merchantEntries = useMemo<GridTileEntry[]>(
    () =>
      merchantOffers.map((offer) => {
        const key = `shop:${offer.from_buyback ? "bb:" : ""}${offer.id}`;
        const outOfStock = offer.stock !== null && offer.stock !== undefined && offer.stock <= 0;
        return {
          key,
          item: offerToCard(offer),
          stagedQty: stagedBuys[key]?.qty ?? 0,
          disabled: Boolean(offer.locked_reason) || outOfStock,
          disabledHint: offer.locked_reason ?? (outOfStock ? "Out of stock" : undefined),
        };
      }),
    [merchantOffers, stagedBuys],
  );

  const stageBuy = (entry: GridTileEntry) => {
    const offer = merchantOffers.find(
      (o) => `shop:${o.from_buyback ? "bb:" : ""}${o.id}` === entry.key,
    );
    if (!offer || offer.locked_reason) return;
    setStagedBuys((prev) => {
      const cur = prev[entry.key]?.qty ?? 0;
      const limit = offer.stock ?? 99;
      if (cur >= limit) return prev;
      return { ...prev, [entry.key]: { offer, qty: cur + 1 } };
    });
  };

  const stageSell = (entry: GridTileEntry) => {
    if (!activeHero || entry.disabled) return;
    const item = activeHero.carried.find((c, idx) => {
      const k = c.instance_id
        ? `hero:${activeHero.id}:inst:${c.instance_id}`
        : `hero:${activeHero.id}:id:${c.id}:${c.quality ?? ""}:${idx}`;
      return k === entry.key;
    });
    if (!item || !entry.item.sell_gp) return;
    setStagedSells((prev) => {
      const cur = prev[entry.key]?.qty ?? 0;
      const maxQty = item.instance_id ? 1 : item.qty;
      if (cur >= maxQty) return prev;
      return {
        ...prev,
        [entry.key]: {
          heroId: activeHero.id,
          heroName: activeHero.name,
          item,
          unitPrice: entry.item.sell_gp!,
          qty: cur + 1,
        },
      };
    });
  };

  const totalBuyGp = Object.values(stagedBuys).reduce(
    (sum, line) => sum + line.offer.price_gp * line.qty,
    0,
  );
  const totalSellGp = Object.values(stagedSells).reduce(
    (sum, line) => sum + line.unitPrice * line.qty,
    0,
  );
  const netPlayerPays = totalBuyGp - totalSellGp;
  const partyGold = data.view.currency_gp;
  const merchantGold = shop.gold_gp ?? 999999;
  const hasCart = Object.keys(stagedBuys).length > 0 || Object.keys(stagedSells).length > 0;
  const insufficientPartyGold = netPlayerPays > partyGold;
  const insufficientMerchantGold = netPlayerPays < 0 && -netPlayerPays > merchantGold;
  const canConfirm =
    hasCart && !busy && !loadingShop && Boolean(activeHero) && !insufficientPartyGold && !insufficientMerchantGold;

  const confirmTrade = () => {
    if (!canConfirm || !activeHero) return;
    onIntent({
      type: "barter",
      shop: shop.id,
      buyer_hero: activeHero.id,
      buy: Object.values(stagedBuys).map((b) => ({
        offer: b.offer.id,
        qty: b.qty,
        from_buyback: Boolean(b.offer.from_buyback),
        instance_id: b.offer.instance_id ?? null,
      })),
      sell: Object.values(stagedSells).map((s) => ({
        hero: s.heroId,
        item: s.item.id,
        qty: s.qty,
        quality: s.item.quality ?? null,
        instance_id: s.item.instance_id ?? null,
      })),
    });
    setStagedBuys({});
    setStagedSells({});
  };

  const merchantsList = data.available_merchants ?? [];
  const portraitKind = (shop.portrait_url ?? "npc_hessian") as UnitKind;

  return (
    <div className="space-y-2" data-testid="barter-modal">
      {/* Hub Merchant Switcher Tabs */}
      {merchantsList.length > 1 && (
        <nav
          aria-label="Available merchants"
          className="flex flex-wrap gap-2 border-b border-stone-800 pb-2"
        >
          {merchantsList.map((m) => (
            <button
              key={m.id}
              type="button"
              data-testid={`merchant-tab-${m.id}`}
              aria-pressed={activeShopId === m.id}
              onClick={() => {
                setActiveShopId(m.id);
                setLoadingShopId(m.id);
                setStagedBuys({});
                setStagedSells({});
                setMerchantTab("stock");
                setInspected(null);
              }}
              className={`rounded-lg border px-3 py-1.5 text-left text-xs transition ${
                activeShopId === m.id
                  ? "border-amber-400 bg-amber-950/50 text-amber-100"
                  : "border-stone-700 bg-stone-900 text-stone-300 hover:border-stone-500"
              }`}
            >
              <span className="block font-semibold">{m.name}</span>
              {m.subtitle && <span className="block text-[10px] text-stone-400">{m.subtitle}</span>}
            </button>
          ))}
        </nav>
      )}

      {/* 3-Column BG3-Style Barter Layout */}
      <div className="grid gap-3 lg:grid-cols-[1fr_270px_1fr]">
        {/* LEFT PANE: Party Hero Inventory */}
        <section
          aria-label="Party inventory"
          className="flex flex-col gap-2.5 rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <div className="flex items-center justify-between gap-2 border-b border-stone-800 pb-2">
            <div className="flex items-center gap-2">
              {activePartyMember && (
                <div className="h-12 w-10 shrink-0 overflow-hidden rounded border border-amber-500/60">
                  <CharacterPortrait
                    kind={activePartyMember.unit.kind}
                    name={activePartyMember.record.name}
                  />
                </div>
              )}
              <div>
                <h3 className="font-serif text-sm font-semibold text-amber-100">
                  {activeHero?.name ?? "Party"}
                </h3>
                <p className="text-xs font-semibold text-amber-300" data-testid="party-gold">
                  {partyGold.toLocaleString()} gp
                </p>
                {activeHero && (
                  <p className="text-[10px] text-stone-400">
                    {activeHero.weight.toFixed(1)} / {activeHero.capacity} lb · Attuned{" "}
                    {activeHero.attuned_count ?? 0}/{activeHero.max_attunement_slots ?? 3}
                  </p>
                )}
              </div>
            </div>
            {/* 4-Hero Switcher */}
            <div className="flex flex-wrap justify-end gap-1" role="tablist" aria-label="Choose hero">
              {data.equipment.map((eq) => (
                <button
                  key={eq.id}
                  type="button"
                  role="tab"
                  aria-selected={activeHero?.id === eq.id}
                  onClick={() => setHeroId(eq.id)}
                  className={`whitespace-nowrap rounded border px-1.5 py-0.5 text-[11px] ${
                    activeHero?.id === eq.id
                      ? "border-amber-300 bg-amber-950/50 text-amber-100"
                      : "border-stone-700 bg-stone-900 text-stone-300 hover:border-stone-500"
                  }`}
                >
                  {eq.name}
                </button>
              ))}
            </div>
          </div>

          <p className="text-[11px] text-stone-400">
            Click any unequipped, unattuned item to stage it for sale (50% base value).
          </p>

          <ItemGrid
            entries={heroEntries}
            selectedKey={selectedKey}
            includeInventorySorts
            defaultSort="date_found"
            maxGridHeightClass="max-h-[212px]"
            testIdPrefix="barter-hero-grid"
            emptyText="No carried items match this filter."
            onHover={(entry) => setInspected(entry?.item ?? null)}
            onSelect={(entry) => {
              setSelectedKey(entry.key);
              setInspected(entry.item);
            }}
            onPrimaryAction={stageSell}
          />
        </section>

        {/* CENTER PANE: Staged Barter Cart & Balance */}
        <section
          aria-label="Barter cart"
          className="flex flex-col justify-between gap-2.5 rounded-lg border border-amber-700/60 bg-[#18130d] p-3"
        >
          <div className="space-y-2">
            <div className="text-center">
              <p className="text-[10px] font-semibold uppercase tracking-widest text-amber-300">
                Staged Barter Cart
              </p>
              <div
                className={`mt-1 rounded border px-2 py-1.5 text-sm font-bold ${
                  insufficientPartyGold || insufficientMerchantGold
                    ? "border-red-600 bg-red-950/50 text-red-200"
                    : netPlayerPays > 0
                      ? "border-amber-500/70 bg-amber-950/40 text-amber-200"
                      : netPlayerPays < 0
                        ? "border-emerald-500/70 bg-emerald-950/40 text-emerald-200"
                        : "border-stone-700 bg-stone-900/70 text-stone-200"
                }`}
                data-testid="barter-balance"
              >
                {netPlayerPays > 0
                  ? `You Pay ${netPlayerPays.toLocaleString()} gp`
                  : netPlayerPays < 0
                    ? `Merchant Pays ${(-netPlayerPays).toLocaleString()} gp`
                    : "Even Barter (0 gp)"}
              </div>
              {insufficientPartyGold && (
                <p className="mt-1 text-[11px] text-red-300">
                  Party needs {(netPlayerPays - partyGold).toLocaleString()} more gp.
                </p>
              )}
              {insufficientMerchantGold && (
                <p className="mt-1 text-[11px] text-red-300">
                  Merchant only has {merchantGold.toLocaleString()} gp in purse.
                </p>
              )}
            </div>

            {/* Staged Buying */}
            <div className="rounded border border-stone-800 bg-stone-950/80 p-2">
              <p className="mb-1 flex justify-between text-[11px] font-semibold text-sky-300">
                <span>Buying ({Object.values(stagedBuys).reduce((s, b) => s + b.qty, 0)})</span>
                <span>-{totalBuyGp.toLocaleString()} gp</span>
              </p>
              {Object.keys(stagedBuys).length === 0 ? (
                <p className="text-[11px] text-stone-500">Click merchant tiles →</p>
              ) : (
                <ul className="max-h-28 space-y-1 overflow-y-auto text-[11px]">
                  {Object.entries(stagedBuys).map(([key, line]) => (
                    <li key={key} className="flex items-center justify-between gap-1">
                      <span className="truncate text-stone-200">
                        {line.offer.name} ×{line.qty}
                      </span>
                      <span className="flex shrink-0 items-center gap-1">
                        <span className="text-amber-300">{line.offer.price_gp * line.qty}g</span>
                        <button
                          type="button"
                          aria-label={`Remove ${line.offer.name}`}
                          onClick={() =>
                            setStagedBuys((prev) => {
                              const next = { ...prev };
                              if (next[key].qty > 1) next[key] = { ...next[key], qty: next[key].qty - 1 };
                              else delete next[key];
                              return next;
                            })
                          }
                          className="rounded border border-stone-700 px-1 text-stone-400 hover:border-red-400 hover:text-red-200"
                        >
                          −
                        </button>
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            {/* Staged Selling */}
            <div className="rounded border border-stone-800 bg-stone-950/80 p-2">
              <p className="mb-1 flex justify-between text-[11px] font-semibold text-emerald-300">
                <span>Selling ({Object.values(stagedSells).reduce((s, b) => s + b.qty, 0)})</span>
                <span>+{totalSellGp.toLocaleString()} gp</span>
              </p>
              {Object.keys(stagedSells).length === 0 ? (
                <p className="text-[11px] text-stone-500">← Click party tiles</p>
              ) : (
                <ul className="max-h-28 space-y-1 overflow-y-auto text-[11px]">
                  {Object.entries(stagedSells).map(([key, line]) => (
                    <li key={key} className="flex items-center justify-between gap-1">
                      <span className="truncate text-stone-200">
                        {line.item.name} ×{line.qty}
                      </span>
                      <span className="flex shrink-0 items-center gap-1">
                        <span className="text-emerald-300">+{line.unitPrice * line.qty}g</span>
                        <button
                          type="button"
                          aria-label={`Remove ${line.item.name}`}
                          onClick={() =>
                            setStagedSells((prev) => {
                              const next = { ...prev };
                              if (next[key].qty > 1) next[key] = { ...next[key], qty: next[key].qty - 1 };
                              else delete next[key];
                              return next;
                            })
                          }
                          className="rounded border border-stone-700 px-1 text-stone-400 hover:border-red-400 hover:text-red-200"
                        >
                          −
                        </button>
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <button
              type="button"
              data-testid="confirm-barter-btn"
              disabled={!canConfirm}
              onClick={confirmTrade}
              className="w-full rounded border border-amber-400 bg-amber-900/70 px-3 py-2 text-sm font-semibold text-amber-50 hover:bg-amber-800/80 disabled:opacity-40"
            >
              Confirm Barter
            </button>
            <button
              type="button"
              disabled={!hasCart || busy}
              onClick={() => {
                setStagedBuys({});
                setStagedSells({});
              }}
              className="w-full rounded border border-stone-700 bg-stone-900 px-3 py-1.5 text-xs text-stone-300 hover:border-stone-500 disabled:opacity-40"
            >
              Clear Cart
            </button>
          </div>
        </section>

        {/* RIGHT PANE: Merchant Stock & Buyback */}
        <section
          aria-label="Merchant stock"
          className="flex flex-col gap-2.5 rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <div className="flex items-center justify-between gap-2 border-b border-stone-800 pb-2">
            <div className="flex items-center gap-2">
              <div className="h-12 w-10 shrink-0 overflow-hidden rounded border border-stone-600">
                <CharacterPortrait kind={portraitKind} name={shop.merchant_name || "Merchant"} />
              </div>
              <div>
                <h3 className="font-serif text-sm font-semibold text-amber-100">
                  {shop.merchant_name || "Merchant"}
                </h3>
                <p className="text-xs font-semibold text-amber-300" data-testid="merchant-gold">
                  {shop.gold_gp != null ? `${shop.gold_gp.toLocaleString()} gp` : "Open Purse"}
                  {shop.max_gold_gp && (shop.gold_gp ?? 0) <= shop.max_gold_gp
                    ? ` / ${shop.max_gold_gp.toLocaleString()}`
                    : ""}
                </p>
                <p className="text-[10px] text-stone-400" data-testid="merchant-restock-meta">
                  {shop.tier_label || `Tier ${shop.party_tier ?? 1}`}
                  {shop.offers.some((o) => o.rotating)
                    ? ` · ${shop.offers.filter((o) => o.rotating).length} rotating curios`
                    : ""}
                  {shop.days_until_refresh ? ` · Restocks in ${shop.days_until_refresh}d` : ""}
                </p>
              </div>
            </div>
            {/* Stock / Buyback Sub-Tabs */}
            <div className="flex gap-1" role="tablist" aria-label="Merchant inventory tabs">
              <button
                type="button"
                role="tab"
                aria-selected={merchantTab === "stock"}
                onClick={() => setMerchantTab("stock")}
                className={`rounded border px-2 py-1 text-[11px] ${
                  merchantTab === "stock"
                    ? "border-amber-300 bg-amber-950/50 text-amber-100"
                    : "border-stone-700 bg-stone-900 text-stone-300"
                }`}
              >
                Stock ({shop.offers.length})
              </button>
              <button
                type="button"
                role="tab"
                data-testid="buyback-tab"
                aria-selected={merchantTab === "buyback"}
                onClick={() => setMerchantTab("buyback")}
                className={`rounded border px-2 py-1 text-[11px] ${
                  merchantTab === "buyback"
                    ? "border-teal-400 bg-teal-950/50 text-teal-100"
                    : "border-stone-700 bg-stone-900 text-stone-300"
                }`}
              >
                Buyback ({(shop.buyback ?? []).length})
              </button>
            </div>
          </div>

          <p className="text-[11px] text-stone-400">
            {loadingShop
              ? "Loading merchant ledger…"
              : "Click any unlocked item to stage for purchase. Locked items unlock at higher party tiers."}
          </p>

          <ItemGrid
            entries={merchantEntries}
            selectedKey={selectedKey}
            defaultSort="rarity"
            maxGridHeightClass="max-h-[212px]"
            testIdPrefix="barter-merchant-grid"
            emptyText={
              merchantTab === "buyback"
                ? "No items sold to this merchant yet."
                : "No merchant wares match this filter."
            }
            onHover={(entry) => setInspected(entry?.item ?? null)}
            onSelect={(entry) => {
              setSelectedKey(entry.key);
              setInspected(entry.item);
            }}
            onPrimaryAction={stageBuy}
          />
        </section>
      </div>

      {/* Bottom Inspector & Equipped Slot Comparison */}
      <div className="min-h-[148px]">
        <ItemTooltip item={inspected} equippedCompare={equippedCompare} />
      </div>
    </div>
  );
}
