"use client";

import type {
  ArcActionButton,
  ArcClockRow,
  ArcCombatBanner,
  ArcFactionRow,
  ArcKnowledgeRow,
  ArcOptionView,
  ArcPortraitView,
  CampaignIntent,
  RegionalArcsView,
} from "@/lib/campaign";
import type { RoadRemarkView } from "@/lib/generated-api";
import {
  arcOptionActionLabel,
  canLaunchArcOption,
  resolveArcLaunchIntent,
  returnToCastleIntent,
} from "@/lib/regional-launch";

const btnChrome =
  "rounded border text-left transition-colors focus-visible:outline-2 focus-visible:outline-amber-200 disabled:opacity-45";

export const btnBase = `${btnChrome} px-3 py-2 text-sm`;

export function variantClasses(variant: ArcActionButton["variant"]): string {
  switch (variant) {
    case "combat":
      return "border-red-700/80 bg-[#2d1310] text-amber-50 hover:border-amber-300 hover:bg-[#3c1914]";
    case "primary":
      return "border-amber-500/80 bg-[#2b2011] text-amber-50 hover:border-amber-200 hover:bg-[#3a2b16]";
    case "travel":
      return "border-teal-700/80 bg-[#122223] text-stone-100 hover:border-amber-200 hover:bg-[#193031]";
    case "warning":
      return "border-orange-600/80 bg-[#2b1a10] text-amber-100 hover:border-amber-200 hover:bg-[#3a2315]";
    default:
      return "border-stone-600 bg-stone-900 text-stone-100 hover:border-amber-300";
  }
}

export const formatLabel = (raw: string) =>
  raw
    .replace(/^quest\.bmr\./, "")
    .replace(/^quest\.bmv\./, "")
    .replace(/^quest\.bmb[12]\./, "")
    .replace(/^quest\.bml\./, "")
    .replace(/^encounter\.bmr\./, "")
    .replace(/^encounter\.bmb[12]\./, "")
    .replace(/^encounter\.bm\.\d+\./, "")
    .replace(/^encounter\.bml\./, "")
    .replace(/^clock\.bm\.\d+\./, "")
    .replace(/^clock\.bm[a-z0-9]*\./, "")
    .replace(/^faction\.bm\./, "")
    .replace(/^fact\.bm\.\d+\./, "")
    .replace(/^rumor\.bm\./, "")
    .replace(/^force\.bm\.\d+\./, "")
    .replace(/^loc\.bmr\./, "")
    .replace(/^loc\.bml\./, "")
    .replaceAll("_", " ");

export function ArcActionRow({
  action,
  busy,
  onIntent,
  compact = false,
  showDetail = true,
}: {
  action: ArcActionButton;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
  compact?: boolean;
  showDetail?: boolean;
}) {
  return (
    <div>
      <button
        type="button"
        data-arc-action={action.id}
        disabled={busy || !action.enabled}
        title={action.detail ? action.detail : undefined}
        className={`${compact ? `${btnChrome} px-2.5 py-1.5 text-xs` : btnBase} ${variantClasses(action.variant)} w-full`}
        onClick={() =>
          onIntent({
            type: "regional_arc",
            arc: action.arc,
            method: action.method,
            params: action.params,
          })
        }
      >
        <span className={`block font-medium ${compact ? "leading-4" : "leading-5"}`}>
          {action.label}
        </span>
        {showDetail && action.detail && (
          <span
            className={`mt-0.5 leading-4 text-stone-300/90 ${
              compact ? "line-clamp-2 text-[11px]" : "block text-xs"
            }`}
          >
            {action.detail}
          </span>
        )}
      </button>
      {action.reason && (
        <p className="mt-1 text-xs text-stone-400">{action.reason}</p>
      )}
    </div>
  );
}

export function ArcReturnButton({
  label,
  busy,
  onIntent,
  className = "flex-1 text-xs",
}: {
  label: string;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
  className?: string;
}) {
  return (
    <button
      type="button"
      data-arc-return="castle"
      disabled={busy}
      className={`${btnBase} ${variantClasses("default")} ${className}`}
      onClick={() => onIntent(returnToCastleIntent())}
    >
      {label}
    </button>
  );
}

export function ArcDossierTabs<T extends string>({
  tabs,
  active,
  onSelect,
}: {
  tabs: readonly (readonly [T, string])[];
  active: T;
  onSelect: (tab: T) => void;
}) {
  return (
    <div className="flex flex-wrap gap-1.5 border-b border-stone-800 pb-2">
      {tabs.map(([key, label]) => (
        <button
          key={key}
          type="button"
          aria-pressed={active === key}
          onClick={() => onSelect(key)}
          className={`rounded border px-2.5 py-1 text-xs ${
            active === key
              ? "border-amber-300 bg-amber-950/40 text-amber-100"
              : "border-stone-700 bg-stone-900 text-stone-300 hover:border-stone-500"
          }`}
        >
          {label}
        </button>
      ))}
    </div>
  );
}

export function ArcPortraitsStrip({ portraits }: { portraits: ArcPortraitView[] }) {
  if (!portraits.length) return null;
  return (
    <div className="absolute bottom-3 left-5 flex gap-3">
      {portraits.map((p) => (
        <figure key={p.id} className="w-20">
          <div className="aspect-[3/4] overflow-hidden rounded border border-amber-100/40 bg-stone-950 shadow-lg">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={p.url}
              alt={p.name}
              data-arc-portrait={p.id}
              className="h-full w-full object-cover object-top"
            />
          </div>
          <figcaption className="mt-1 rounded bg-stone-950/90 px-1 text-center text-[11px] leading-4 text-amber-100">
            {p.name}
          </figcaption>
        </figure>
      ))}
    </div>
  );
}

export function ArcMessagesCard({
  ariaLabel,
  messages,
}: {
  ariaLabel: string;
  messages: string[];
}) {
  if (!messages.length) return null;
  return (
    <section
      aria-label={ariaLabel}
      className="space-y-1 rounded border border-amber-800/50 bg-amber-950/20 p-3"
    >
      <h2 className="text-[11px] uppercase tracking-wide text-amber-200">
        Just now
      </h2>
      {messages.map((msg, idx) => (
        <p key={idx} className="text-xs leading-5 text-stone-200">
          {msg}
        </p>
      ))}
    </section>
  );
}

export function ArcRoadRemarksSection({
  remarks,
}: {
  remarks?: RoadRemarkView[];
}) {
  if (!remarks?.length) return null;
  return (
    <div
      data-road-remarks=""
      className="space-y-2 border-t border-stone-800 pt-2.5"
    >
      {remarks.map((remark) => (
        <section
          key={remark.id}
          data-road-remark={remark.id}
          aria-label={remark.title}
          className="rounded border border-amber-700/70 bg-amber-950/25 p-3"
        >
          <h2 className="mb-1.5 text-xs uppercase tracking-wide text-amber-200">
            {remark.title}
          </h2>
          <div className="flex items-start gap-2.5">
            {remark.portrait_url && (
              /* eslint-disable-next-line @next/next/no-img-element */
              <img
                src={remark.portrait_url}
                alt=""
                className="h-16 w-12 shrink-0 rounded border border-amber-200/30 object-cover object-top"
              />
            )}
            <p className="text-sm leading-6 text-stone-100">{remark.text}</p>
          </div>
        </section>
      ))}
    </div>
  );
}

export function ArcFactionsList({
  factions,
  showPriceMultiplier = false,
}: {
  factions: ArcFactionRow[];
  showPriceMultiplier?: boolean;
}) {
  return (
    <ul className="space-y-1.5">
      {factions.map((f) => (
        <li
          key={f.faction_id}
          className="rounded border border-stone-800 bg-stone-900/70 p-2"
        >
          <div className="flex items-center justify-between gap-2">
            <span className="font-semibold text-amber-100">{f.name}</span>
            <span className="capitalize text-amber-200">
              {f.tier} ({f.reputation >= 0 ? `+${f.reputation}` : f.reputation})
            </span>
          </div>
          {showPriceMultiplier ? (
            <p className="mt-0.5 text-[11px] text-stone-400">
              {f.leader ? `${f.leader} · ` : ""}Vendor price ×
              {f.price_multiplier.toFixed(2)}
            </p>
          ) : (
            f.leader && <p className="mt-0.5 text-[11px] text-stone-400">{f.leader}</p>
          )}
        </li>
      ))}
    </ul>
  );
}

export function ArcKnowledgeList({
  heading,
  items,
  showId = false,
}: {
  heading: string;
  items: ArcKnowledgeRow[];
  showId?: boolean;
}) {
  if (!items.length) return null;
  return (
    <div className="border-t border-stone-800 pt-2">
      <h3 className="mb-1 text-[11px] uppercase tracking-wide text-amber-200">
        {heading}
      </h3>
      <ul className="space-y-1">
        {items.map((k) => (
          <li key={k.knowledge_id} className="text-[11px] text-stone-300">
            {showId && (
              <>
                <span className="font-medium text-amber-100">{k.knowledge_id}</span> ·{" "}
              </>
            )}
            <span className="capitalize text-amber-200">
              {k.status.replaceAll("_", " ")}
            </span>
            <span className="block text-stone-400">{k.summary}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function ArcClocksList({
  heading,
  clocks,
  barClass = "bg-amber-500",
  dataAttrPrefix,
  dormantNote = false,
}: {
  heading: string;
  clocks: ArcClockRow[];
  barClass?: string;
  dataAttrPrefix?: string;
  dormantNote?: boolean;
}) {
  return (
    <div className="space-y-1.5">
      <h3 className="text-[11px] uppercase tracking-wide text-amber-200">
        {heading}
      </h3>
      {clocks.map((c) => {
        const pct =
          c.deadline_rounds > 0
            ? Math.min(100, Math.round((c.elapsed_rounds / c.deadline_rounds) * 100))
            : 0;
        const attrProps =
          dataAttrPrefix === "vasan" ? { "data-vasan-clock": c.clock_id } : {};
        return (
          <div
            key={c.clock_id}
            {...attrProps}
            className="rounded border border-stone-800 bg-stone-900/70 p-2"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-medium text-amber-100">
                {c.label === c.clock_id ? formatLabel(c.label) : c.label}
              </span>
              <span className="capitalize text-amber-200">{c.status}</span>
            </div>
            <div className="mt-1 h-1.5 w-full overflow-hidden rounded bg-stone-800">
              <div className={`h-full ${barClass}`} style={{ width: `${pct}%` }} />
            </div>
            <p className="mt-1 text-[11px] text-stone-400">
              Stage {c.stage}/{c.max_stages} · {Math.round(c.elapsed_rounds / 600)}/
              {Math.round(c.deadline_rounds / 600)} hr
              {dormantNote && c.status === "dormant"
                ? " · ticks only once its hook is discovered"
                : ""}
            </p>
          </div>
        );
      })}
    </div>
  );
}

export function ArcMapFigure({
  src,
  alt,
  caption,
}: {
  src: string;
  alt: string;
  caption: string;
}) {
  return (
    <figure className="overflow-hidden rounded border border-stone-700 bg-black">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={src} alt={alt} className="w-full object-cover" />
      <figcaption className="bg-stone-950/90 px-2 py-1 text-[11px] text-stone-300">
        {caption}
      </figcaption>
    </figure>
  );
}

export function RegionalHubHooksSection({
  regional,
  busy,
  onIntent,
}: {
  regional: RegionalArcsView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  if (!regional.hub_hooks.length) return null;
  return (
    <section
      aria-label="Regional arcs and L5+ commissions"
      className="space-y-1.5 border-t border-amber-700/50 pt-2.5 first:border-t-0 first:pt-0"
    >
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-xs uppercase tracking-wide text-amber-200">
          L5+ Regional Arcs
        </h2>
        <span className="rounded border border-stone-700 bg-stone-900 px-1.5 py-0.5 text-[11px] text-stone-300">
          Party L{regional.party_min_level}
          {regional.party_max_level !== regional.party_min_level
            ? `–${regional.party_max_level}`
            : ""}
        </span>
      </div>
      <div className="flex flex-col gap-1">
        {regional.hub_hooks.map((hook) => (
          <ArcActionRow
            key={hook.id}
            action={hook}
            busy={busy}
            onIntent={onIntent}
            compact
            showDetail={false}
          />
        ))}
      </div>
    </section>
  );
}

export function RegionalArcsLauncher({
  regional,
  busy,
  onIntent,
  onClose,
}: {
  regional: RegionalArcsView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
  onClose: () => void;
}) {
  const enterOption = (opt: ArcOptionView) => {
    const intent = resolveArcLaunchIntent(opt);
    if (!intent) return;
    onIntent(intent);
    onClose();
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-800/50 bg-stone-950/80 p-3 text-sm text-stone-200">
        <p>
          Optional L5+ Blackmarsh regional arcs share your party, gold, XP, and
          Schema-13 faction &amp; travel ledgers with Castle Blackmarsh.
        </p>
        <span className="rounded border border-amber-700/60 bg-amber-950/40 px-2 py-0.5 text-xs text-amber-200">
          {regional.party_min_level === regional.party_max_level
            ? `Party level ${regional.party_min_level}`
            : `Party levels ${regional.party_min_level}–${regional.party_max_level}`}
        </span>
      </div>
      {regional.active_arc !== "none" && (
        <button
          type="button"
          disabled={busy}
          className={`${btnBase} ${variantClasses("travel")} w-full`}
          onClick={() => {
            onIntent(returnToCastleIntent());
            onClose();
          }}
        >
          Return to Castle Blackmarsh Hub (0913)
        </button>
      )}
      <div className="grid gap-4 md:grid-cols-3">
        {regional.available_arcs.map((opt) => {
          const launchable = canLaunchArcOption(opt, busy);
          return (
            <article
              key={opt.id}
              className="flex flex-col overflow-hidden rounded-lg border border-stone-700 bg-stone-950/90"
            >
              <div className="relative aspect-[16/10] w-full overflow-hidden bg-black">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={opt.map_url}
                  alt={opt.title}
                  className="h-full w-full object-cover"
                />
                <span className="absolute right-2 top-2 rounded border border-amber-400/50 bg-stone-950/85 px-2 py-0.5 text-xs text-amber-200">
                  Levels {opt.level_band[0]}–{opt.level_band[1]}
                </span>
                {opt.active && (
                  <span className="absolute left-2 top-2 rounded border border-emerald-400/60 bg-emerald-950/90 px-2 py-0.5 text-xs text-emerald-200">
                    Active
                  </span>
                )}
              </div>
              <div className="flex flex-1 flex-col justify-between gap-3 p-4">
                <div>
                  <h3 className="font-serif text-lg text-amber-100">
                    {opt.title}
                  </h3>
                  <p className="mt-1 text-xs leading-5 text-stone-300">
                    {opt.subtitle}
                  </p>
                </div>
                <button
                  type="button"
                  data-enter-arc={opt.id}
                  disabled={!launchable}
                  className={`${btnBase} ${variantClasses("primary")} w-full`}
                  onClick={() => enterOption(opt)}
                >
                  {arcOptionActionLabel(opt)}
                </button>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}

export function ArcCombatOverlayBanner({
  banner,
  busy,
  onRetreat,
}: {
  banner: ArcCombatBanner;
  busy: boolean;
  onRetreat: () => void;
}) {
  return (
    <section
      aria-label="Regional encounter status"
      className="crpg-panel flex max-w-xs flex-col gap-1.5 px-3 py-2 text-xs text-[#F0E4CA]"
    >
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="crpg-display font-semibold tracking-wide text-[#E2BF6B]">
          {banner.title}
        </span>
        {banner.sunlight_active && (
          <span className="rounded border border-amber-400/70 bg-amber-950/80 px-1.5 py-0.5 text-[10px] text-amber-200">
            {banner.arc === "castle_intrigue" ? "Solar-Prism Sunlight" : "Sun-Shutter Sunlight"}
          </span>
        )}
        {banner.coven_ward_active && (
          <span className="rounded border border-emerald-400/70 bg-emerald-950/80 px-1.5 py-0.5 text-[10px] text-emerald-200">
            Coven Marsh-Ward
          </span>
        )}
      </div>
      {(banner.can_retreat_bluff || banner.can_withdraw) && (
        <button
          type="button"
          data-arc-retreat={banner.can_retreat_bluff ? "bluff_overlook" : "withdraw"}
          disabled={busy}
          className="crpg-btn-gold self-start px-2.5 py-1 text-[11px] font-semibold disabled:opacity-45"
          onClick={onRetreat}
        >
          {banner.can_retreat_bluff
            ? "Retreat to Sunlit Bluff Overlook"
            : "Withdraw & Regroup"}
        </button>
      )}
    </section>
  );
}
