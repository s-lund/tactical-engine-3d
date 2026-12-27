"use client";

import { useState } from "react";
import type { CampaignIntent, GreywoodsShireArcView } from "@/lib/campaign";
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

const SITE_LEDGER_LABELS: Record<string, string> = {
  "0610_greenton_sack": "0610 Greenton & Sack Market",
  "0409_strangeholms": "0409 Strangeholms (Holbein)",
  "0608_ashdown": "0608 Ashdown (Retired Rangers)",
  "0804_stardell_falls": "0804 Stardell Falls & Silvanus",
  "0605_planar_fire_breach": "0605 Planar Fire Breach",
  "0302_rednut_snake_dens": "0302 Rednut River Snake Dens",
};

const SITE_STATUS_LABELS: Record<string, string> = {
  unresolved: "Unresolved",
  briefed: "Briefed",
  dispute_mediated: "Scales Mediated",
  extortion_broken: "Extortion Broken",
  warrant_sealed: "Warrant Sealed",
  debriefed: "Chronicle Sealed",
  seepage_sealed: "Seepage Sealed",
  oozes_purged: "Oozes Purged",
  watch_mustered: "Watch Mustered",
  creek_snakes_cleared: "Creek Cleared",
  audience_held: "Court Audience Held",
  temple_visited: "Silvanus Temple Visited",
  viz_pact_sealed: "Viz Pact Sealed",
  sluice_sealed: "Rift Sealed (Sluice)",
  vanguard_broken: "Flame Host Broken",
  convoy_guided: "Barges Guided",
  brood_cleared: "Brood Cleared",
};

const PAINTING_STATUS_LABELS: Record<GreywoodsShireArcView["holbein_painting_status"], string> = {
  uncommissioned: "Uncommissioned",
  requested: "Commission Accepted",
  sketched_at_falls: "Zenith Sketched at Falls",
  delivered: "Delivered to Holbein",
};

export function GreywoodsShireArcWorkspace({
  gw,
  busy,
  onIntent,
}: {
  gw: GreywoodsShireArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"sites" | "factions" | "clocks">("sites");
  const prepActions = gw.actions.filter((a) => a.category === "prep");
  const sanctuaryActions = gw.actions.filter((a) => a.category === "sanctuary");
  const supplyActions = gw.actions.filter((a) => a.category === "supply");
  const restActions = gw.actions.filter((a) => a.category === "rest");
  const mainActions = gw.actions.filter(
    (a) =>
      a.category !== "prep" &&
      a.category !== "sanctuary" &&
      a.category !== "supply" &&
      a.category !== "rest",
  );
  const extraMessages = gw.messages.filter((m) => m.trim() !== gw.description.trim());
  const stockEntries = Object.entries(gw.supply_stock).filter(([, qty]) => qty > 0);
  const atStardell = gw.location_id === "loc.bmgw.stardell_falls_0804";

  return (
    <div
      className="campaign-scene"
      data-regional-arc="greywoods_shire"
      data-greywoods-shire-workspace={gw.location_id}
      data-stardell-view={gw.stardell_view}
    >
      <article
        className="campaign-scene-card overflow-hidden rounded-xl border border-emerald-700/70 bg-[#151814]"
        aria-label="Greywoods, Stardell Falls and Halfling Shire scene"
      >
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={gw.scene_url}
            alt={gw.location_name}
            data-arc-scene-art="greywoods_shire"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#151814] to-transparent" />
          <div className="absolute inset-x-3 top-3 flex flex-wrap gap-1.5 text-xs">
            <span className="rounded border border-emerald-500/60 bg-stone-950/90 px-2.5 py-0.5 font-medium text-emerald-100">
              {gw.title} · {gw.slice.toUpperCase()} · Hex {gw.hex_code}
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-amber-200">
              {gw.party_gp.toLocaleString("en-US")} gp · {gw.party_xp.toLocaleString("en-US")} XP
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-stone-200">
              Rations: {gw.rations_days}d · Shared Viz: {gw.viz_total}
            </span>
            {atStardell && (
              <span
                data-gw-stardell-view={gw.stardell_view}
                className={
                  gw.stardell_view === "temple_behind_falls"
                    ? "rounded border border-cyan-400/80 bg-cyan-950/90 px-2 py-0.5 font-medium text-cyan-100"
                    : "rounded border border-slate-400/70 bg-stone-950/90 px-2 py-0.5 text-slate-100"
                }
              >
                {gw.stardell_view === "temple_behind_falls"
                  ? "Behind the Falls · Temple of Silvanus"
                  : "Twin Grey-Stone Towers & 40-ft Falls"}
              </span>
            )}
            {gw.rumor03_closed && (
              <span
                data-gw-rumor="rumor03_closed"
                className="rounded border border-orange-400/80 bg-orange-950/90 px-2 py-0.5 text-orange-100"
              >
                Rumor 03 Confirmed (Planar Rift)
              </span>
            )}
            {gw.rumor04_refuted && (
              <span
                data-gw-rumor="rumor04_refuted"
                className="rounded border border-emerald-400/80 bg-emerald-950/90 px-2 py-0.5 text-emerald-100"
              >
                Rumor 04 Refuted
              </span>
            )}
            {gw.viz_flask_armed && (
              <span
                data-gw-buff="viz_flask"
                className="rounded border border-cyan-400/80 bg-cyan-950/85 px-2 py-0.5 text-cyan-100"
              >
                Stardell Mist-Flask Armed
              </span>
            )}
            {gw.antivenom_armed && (
              <span
                data-gw-buff="antivenom"
                className="rounded border border-lime-500/80 bg-lime-950/85 px-2 py-0.5 text-lime-100"
              >
                Ashdown Antivenom Armed
              </span>
            )}
            {gw.ash_ward_armed && (
              <span
                data-gw-buff="ash_ward"
                className="rounded border border-amber-500/80 bg-amber-950/85 px-2 py-0.5 text-amber-100"
              >
                Grey Ash-Ward Armed
              </span>
            )}
            {gw.alkali_lime_armed && (
              <span
                data-gw-buff="alkali_lime"
                className="rounded border border-stone-400/80 bg-stone-900/90 px-2 py-0.5 text-stone-100"
              >
                Holbein Quicklime Kit Armed
              </span>
            )}
          </div>
          <ArcPortraitsStrip portraits={gw.portraits} />
        </div>

        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Greywoods, Stardell Falls and Halfling Shire scene description"
        >
          <h1 className="font-serif text-2xl text-emerald-100">{gw.location_name}</h1>
          <p className="max-w-prose text-sm leading-6 text-stone-200">{gw.description}</p>

          {gw.ending_text && (
            <div
              data-gw-ending
              className="rounded border border-emerald-500/60 bg-emerald-950/35 p-3 text-xs leading-5 text-emerald-100"
            >
              <p className="mb-1 font-semibold uppercase tracking-wide text-emerald-200">
                Greywoods &amp; Halfling Shire Chronicle
              </p>
              <p>{gw.ending_text}</p>
            </div>
          )}

          <ArcMessagesCard ariaLabel="Latest Greywoods and Shire update" messages={extraMessages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Greywoods and Shire controls"
        >
          <div className="flex flex-wrap gap-2">
            <ArcReturnButton label="← Castle Blackmarsh" busy={busy} onIntent={onIntent} />
          </div>

          {prepActions.length > 0 && (
            <section aria-label="Tactical preparation" className="space-y-2">
              <h2 className="text-xs uppercase tracking-wide text-emerald-200">Tactical Preparation</h2>
              {prepActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {sanctuaryActions.length > 0 && (
            <section aria-label="Stardell Falls and Silvanus Sanctuary" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-cyan-200">Stardell Falls &amp; Temple of Silvanus</h2>
              {sanctuaryActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {mainActions.length > 0 && (
            <section aria-label="Greywoods and Shire site actions" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Actions</h2>
              {mainActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {supplyActions.length > 0 && (
            <section aria-label="Greenton and Sack Market Outfitter" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Greenton &amp; Sack Outfitter</h2>
              {supplyActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {gw.travel_legs.length > 0 && (
            <section aria-label="Greywoods and Shire routes" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Shire, Greywoods &amp; Rednut Routes (K3)</h2>
              {gw.travel_legs.map((leg) => (
                <ArcActionRow key={leg.id} action={leg} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {restActions.length > 0 && (
            <section aria-label="Rest" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Rest</h2>
              {restActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}
        </div>

        <section
          aria-label="Greywoods and Shire dossier"
          className="campaign-map-panel crpg-scroll rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <ArcDossierTabs
            tabs={[
              ["sites", "Sites & Viz"],
              ["factions", "K1 Factions & Lore"],
              ["clocks", "K3 Clocks & Map"],
            ] as const}
            active={tab}
            onSelect={setTab}
          />

          {tab === "sites" && (
            <div className="space-y-2.5 pt-2 text-xs">
              <div className="rounded border border-stone-800 bg-stone-900/70 p-2 space-y-1">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-emerald-200">
                  Greywoods &amp; Shire Ledger (6 Sites)
                </p>
                <div className="space-y-1 text-[11px] text-stone-300" data-gw-site-ledger>
                  {Object.entries(gw.site_status).map(([k, v]) => (
                    <div key={k} className="flex items-baseline justify-between gap-2">
                      <span className="text-stone-400">{SITE_LEDGER_LABELS[k] ?? k.replaceAll("_", " ")}</span>
                      <span className="text-right font-medium text-amber-100">
                        {SITE_STATUS_LABELS[v] ?? v.replaceAll("_", " ")}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded border border-stone-800 bg-stone-900/70 p-2 space-y-1">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-cyan-200">
                  Stardell Viz, Holbein Painting &amp; Stock
                </p>
                <p className="text-[11px] text-stone-200">
                  Shared Viz: {gw.viz_total} · Silvanus Sanctuary:{" "}
                  {gw.silvanus_temple_visited ? "Visited" : "Unvisited"}
                </p>
                <p className="text-[11px] text-stone-300" data-gw-holbein-painting={gw.holbein_painting_status}>
                  Holbein Commission: {PAINTING_STATUS_LABELS[gw.holbein_painting_status]}
                </p>
                <p className="text-[11px] text-stone-300">
                  Rumor 03 (Planar Rift): {gw.rumor03_closed ? "Confirmed TRUE" : "Open"} · Rumor 04:{" "}
                  {gw.rumor04_refuted ? "Refuted FALSE" : "Open"}
                </p>
                {stockEntries.length > 0 ? (
                  <p className="text-[11px] text-stone-300">
                    Stock: {stockEntries.map(([k, v]) => `${k.replaceAll("_", " ")} ×${v}`).join(" · ")}
                  </p>
                ) : (
                  <p className="text-[11px] text-stone-400">
                    No Shire or Stardell field kits stocked yet (Mist-Flask, Antivenom, Grey Ash-Ward, Quicklime Kit).
                  </p>
                )}
              </div>
            </div>
          )}

          {tab === "factions" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcFactionsList factions={gw.factions} />
              <ArcKnowledgeList heading="Greywoods & Shire Intelligence" items={gw.knowledge} />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcClocksList
                heading="Hook-triggered clocks (K3)"
                clocks={gw.clocks}
                barClass="bg-emerald-500"
              />
              <ArcMapFigure
                src={gw.map_url}
                alt="Greywoods, Stardell Falls and Halfling Shire regional map"
                caption="Greywoods, Stardell Falls & Halfling Shire (0804 · 0605 · 0608 · 0610 · 0409 · 0302)"
              />
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
