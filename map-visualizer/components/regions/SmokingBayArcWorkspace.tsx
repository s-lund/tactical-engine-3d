"use client";

import { useState } from "react";
import type { CampaignIntent, SmokingBayArcView } from "@/lib/campaign";
import {
  ArcActionRow,
  ArcClocksList,
  ArcDossierTabs,
  ArcFactionsList,
  ArcKnowledgeList,
  ArcMapFigure,
  ArcMessagesCard,
  ArcPortraitsStrip,
  ArcReturnButton,
} from "./shared";

export function SmokingBayArcWorkspace({
  sb,
  busy,
  onIntent,
}: {
  sb: SmokingBayArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"viz" | "factions" | "clocks">("viz");
  const prepActions = sb.actions.filter((a) => a.category === "prep");
  const restActions = sb.actions.filter((a) => a.category === "rest");
  const mainActions = sb.actions.filter((a) => a.category !== "prep" && a.category !== "rest");
  const extraMessages = sb.messages.filter((m) => m.trim() !== sb.description.trim());

  return (
    <div
      className="campaign-scene"
      data-regional-arc="smoking_bay"
      data-smoking-bay-workspace={sb.location_id}
    >
      <article
        className="campaign-scene-card overflow-hidden rounded-xl border border-teal-800/70 bg-[#191712]"
        aria-label="Smoking Bay scene"
      >
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={sb.scene_url}
            alt={sb.location_name}
            data-arc-scene-art="smoking_bay"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#191712] to-transparent" />
          <div className="absolute inset-x-3 top-3 flex flex-wrap gap-1.5 text-xs">
            <span className="rounded border border-teal-500/60 bg-stone-950/90 px-2.5 py-0.5 font-medium text-teal-200">
              {sb.title} · {sb.slice.toUpperCase()} · Hex {sb.hex_code}
            </span>
            <span
              data-sb-lunar-badge={sb.is_full_moon ? "full_moon" : "phase"}
              className={`rounded border px-2 py-0.5 ${
                sb.is_full_moon
                  ? "border-amber-400 bg-amber-950/85 text-amber-100"
                  : "border-teal-700 bg-stone-950/90 text-teal-200"
              }`}
            >
              Day {sb.campaign_day} · {sb.lunar_phase} ({sb.lunar_illumination_pct}%)
              {sb.is_full_moon ? " ★ FULL MOON" : ` · ${sb.days_until_full_moon}d to Full`}
            </span>
            <span
              data-sb-viz-badge
              className="rounded border border-indigo-600/80 bg-indigo-950/85 px-2 py-0.5 text-indigo-100"
            >
              Viz: {sb.viz_total} · Pillars {sb.pillars_infused}/6
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-amber-200">
              {sb.party_gp.toLocaleString("en-US")} gp · {sb.party_xp.toLocaleString("en-US")} XP
            </span>
            {sb.depth_feet > 0 && (
              <span
                className={`rounded border px-2 py-0.5 ${
                  sb.water_breathing_active
                    ? "border-emerald-600/80 bg-emerald-950/85 text-emerald-100"
                    : "border-orange-600/80 bg-orange-950/85 text-orange-100"
                }`}
              >
                Depth {sb.depth_feet} ft · {sb.water_breathing_active ? "Water Breathing Active" : "Held Breath"}
              </span>
            )}
          </div>
          <ArcPortraitsStrip portraits={sb.portraits} />
        </div>

        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Smoking Bay scene description"
        >
          <h1 className="font-serif text-2xl text-amber-100">{sb.location_name}</h1>
          <p className="max-w-prose text-sm leading-6 text-stone-200">{sb.description}</p>

          {sb.dive_warnings.length > 0 && (
            <div
              data-sb-dive-warnings
              className="space-y-1 rounded border border-orange-700/70 bg-orange-950/35 p-2.5 text-xs text-orange-100"
            >
              <p className="font-semibold uppercase tracking-wide text-orange-200">
                Underwater Readiness (SRD 5.2 pp. 16, 189)
              </p>
              {sb.dive_warnings.map((w, idx) => (
                <p key={idx}>• {w}</p>
              ))}
            </div>
          )}

          <ArcMessagesCard ariaLabel="Latest Smoking Bay update" messages={extraMessages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-2 rounded-lg border border-stone-700 bg-stone-950/90 p-2.5"
          aria-label="Smoking Bay controls"
        >
          <div className="flex flex-wrap gap-1.5">
            <ArcReturnButton
              label="← Castle Blackmarsh"
              busy={busy}
              onIntent={onIntent}
              className="flex-1 !px-2.5 !py-1.5 text-xs"
            />
          </div>

          {prepActions.length > 0 && (
            <section aria-label="Underwater preparation" className="space-y-1.5">
              <h2 className="text-[11px] uppercase tracking-wide text-teal-200">Underwater Prep &amp; Viz Casting</h2>
              {prepActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {mainActions.length > 0 && (
            <section aria-label="Smoking Bay site actions" className="space-y-1.5 border-t border-stone-800 pt-2">
              <h2 className="text-[11px] uppercase tracking-wide text-amber-200">Actions</h2>
              {mainActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {sb.travel_legs.length > 0 && (
            <section aria-label="Smoking Bay charters" className="space-y-1.5 border-t border-stone-800 pt-2">
              <h2 className="text-[11px] uppercase tracking-wide text-amber-200">Maritime Charters (K3)</h2>
              {sb.travel_legs.map((leg) => (
                <ArcActionRow key={leg.id} action={leg} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {restActions.length > 0 && (
            <section aria-label="Rest aboard vessel" className="space-y-1.5 border-t border-stone-800 pt-2">
              <h2 className="text-[11px] uppercase tracking-wide text-amber-200">Rest</h2>
              {restActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}
        </div>

        <section
          aria-label="Smoking Bay dossier"
          className="campaign-map-panel crpg-scroll rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <ArcDossierTabs
            tabs={[
              ["viz", "Viz, Lunar & Sites"],
              ["factions", "K1 Factions & Lore"],
              ["clocks", "K3 Clocks & Chart"],
            ] as const}
            active={tab}
            onSelect={setTab}
          />

          {tab === "viz" && (
            <div className="space-y-2.5 pt-2 text-xs">
              <div className="rounded border border-indigo-800/60 bg-indigo-950/30 p-2">
                <p className="font-semibold text-indigo-100">
                  Viz Ledger: {sb.viz_total} Viz · {sb.pillar_tier_title}
                </p>
                <p className="mt-0.5 text-[11px] text-stone-300">
                  Viz Club: {sb.viz_club_member ? "Member" : sb.viz_club_invited ? "Invited (fee waived)" : "Non-member (1,000 gp fee)"}
                </p>
                {Object.keys(sb.viz_by_form).length > 0 && (
                  <p className="mt-1 text-[11px] text-indigo-200">
                    Forms:{" "}
                    {Object.entries(sb.viz_by_form)
                      .map(([k, v]) => `${k.replaceAll("_", " ")} (${v})`)
                      .join(" · ")}
                  </p>
                )}
              </div>
              <div className="rounded border border-stone-800 bg-stone-900/70 p-2 space-y-1">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-amber-200">
                  Smoking Bay Site Ledger (10 Hexes)
                </p>
                <div className="grid grid-cols-2 gap-1 text-[11px] text-stone-300">
                  {Object.entries(sb.site_status).map(([k, v]) => (
                    <div key={k} className="truncate">
                      <span className="text-stone-400">{k.replaceAll("_", " ")}:</span>{" "}
                      <span className="text-amber-100">{v.replaceAll("_", " ")}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {tab === "factions" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcFactionsList factions={sb.factions} />
              <ArcKnowledgeList heading="Rumors & Verified Lore" items={sb.knowledge} />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcClocksList
                heading="Hook-triggered clocks (K3)"
                clocks={sb.clocks}
                barClass="bg-teal-500"
              />
              <ArcMapFigure
                src={sb.map_url}
                alt="Smoking Bay chart"
                caption="Smoking Bay (0909 · 1107 · 1112 · 1816 · 2618 · 2114 · 2410 · 2416 · 2714 · 1914)"
              />
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
