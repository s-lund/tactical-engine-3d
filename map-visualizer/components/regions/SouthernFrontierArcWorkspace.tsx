"use client";

import { useState } from "react";
import type { CampaignIntent, SouthernFrontierArcView } from "@/lib/campaign";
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
  "1518_norbury_castle": "1518 Norbury Castle",
  "1217_hill_giant_steading": "1217 Hill Giant Steading",
  "1306_smuggler_isles": "1306 Smuggler Isles",
  "1014_chimera_island": "1014 Chimera Island",
  "1609_shelleater_clans": "1609 Shelleater Clans",
  "1709_weretiger_monolith": "1709 Weretiger Monolith",
};

const SITE_STATUS_LABELS: Record<string, string> = {
  unresolved: "Unresolved",
  briefed: "Briefed",
  maracan_audited: "Dispatches Audited",
  charter_sealed: "Charter Sealed",
  debriefed: "Chronicle Sealed",
  herd_stampeded: "Raids Disrupted",
  giants_slain: "Steading Broken",
  channel_truce: "Channel Truce",
  excise_report: "Excise Filed",
  cove_raided: "Cove Raided",
  smoke_salvaged: "Hoard Salvaged",
  chimerae_slain: "Brood Broken",
  clans_arbitrated: "Clans Arbitrated",
  ambush_broken: "Ambush Broken",
  monolith_accord: "Monolith Accord",
  weretigers_defeated: "Rite-Keepers Routed",
};

export function SouthernFrontierArcWorkspace({
  sf,
  busy,
  onIntent,
}: {
  sf: SouthernFrontierArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"sites" | "factions" | "clocks">("sites");
  const prepActions = sf.actions.filter((a) => a.category === "prep");
  const lunarActions = sf.actions.filter((a) => a.category === "lunar");
  const supplyActions = sf.actions.filter((a) => a.category === "supply");
  const restActions = sf.actions.filter((a) => a.category === "rest");
  const mainActions = sf.actions.filter(
    (a) =>
      a.category !== "prep" &&
      a.category !== "lunar" &&
      a.category !== "supply" &&
      a.category !== "rest",
  );
  const extraMessages = sf.messages.filter((m) => m.trim() !== sf.description.trim());
  const stockEntries = Object.entries(sf.supply_stock).filter(([, qty]) => qty > 0);

  return (
    <div
      className="campaign-scene"
      data-regional-arc="southern_frontier"
      data-southern-frontier-workspace={sf.location_id}
    >
      <article
        className="campaign-scene-card overflow-hidden rounded-xl border border-amber-700/70 bg-[#191712]"
        aria-label="Southern Frontier and Swamp Monolith scene"
      >
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={sf.scene_url}
            alt={sf.location_name}
            data-arc-scene-art="southern_frontier"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#191712] to-transparent" />
          <div className="absolute inset-x-3 top-3 flex flex-wrap gap-1.5 text-xs">
            <span className="rounded border border-amber-500/60 bg-stone-950/90 px-2.5 py-0.5 font-medium text-amber-200">
              {sf.title} · {sf.slice.toUpperCase()} · Hex {sf.hex_code}
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-amber-200">
              {sf.party_gp.toLocaleString("en-US")} gp · {sf.party_xp.toLocaleString("en-US")} XP
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-stone-200">
              Rations: {sf.rations_days}d · Shared Viz: {sf.viz_total}
            </span>
            <span
              data-sf-lunar={sf.is_full_moon ? "full_moon" : "waxing_waning"}
              className={
                sf.is_full_moon
                  ? "rounded border border-indigo-400/80 bg-indigo-950/90 px-2 py-0.5 font-medium text-indigo-100"
                  : "rounded border border-stone-600 bg-stone-950/90 px-2 py-0.5 text-stone-200"
              }
            >
              Day {sf.campaign_day} · {sf.lunar_phase} ({sf.lunar_illumination_pct}%)
              {sf.is_full_moon ? " · Full Moon Active" : ` · ${sf.days_until_full_moon}d to Full Moon`}
            </span>
            {sf.fire_ward_armed && (
              <span
                data-sf-buff="fire_ward"
                className="rounded border border-orange-500/80 bg-orange-950/85 px-2 py-0.5 text-orange-100"
              >
                Fire-Ward Oil Armed
              </span>
            )}
            {sf.silver_edge_armed && (
              <span
                data-sf-buff="silver_edge"
                className="rounded border border-slate-400/80 bg-slate-900/90 px-2 py-0.5 text-slate-100"
              >
                Silvered Moon-Oil Armed
              </span>
            )}
            {sf.giant_bane_armed && (
              <span
                data-sf-buff="giant_bane"
                className="rounded border border-amber-500/80 bg-amber-950/85 px-2 py-0.5 text-amber-100"
              >
                Giant-Bane Kit Armed
              </span>
            )}
            {sf.bog_waders_armed && (
              <span
                data-sf-buff="bog_waders"
                className="rounded border border-emerald-600/80 bg-emerald-950/85 px-2 py-0.5 text-emerald-100"
              >
                Bog-Waders Armed
              </span>
            )}
            {sf.smuggler_tide_chart_owned && (
              <span
                data-sf-buff="tide_chart"
                className="rounded border border-sky-500/80 bg-sky-950/85 px-2 py-0.5 text-sky-100"
              >
                Smuggler Tide Chart
              </span>
            )}
          </div>
          <ArcPortraitsStrip portraits={sf.portraits} />
        </div>

        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Southern Frontier and Swamp Monolith scene description"
        >
          <h1 className="font-serif text-2xl text-amber-100">{sf.location_name}</h1>
          <p className="max-w-prose text-sm leading-6 text-stone-200">{sf.description}</p>

          {sf.ending_text && (
            <div
              data-sf-ending
              className="rounded border border-amber-500/60 bg-amber-950/35 p-3 text-xs leading-5 text-amber-100"
            >
              <p className="mb-1 font-semibold uppercase tracking-wide text-amber-200">
                Southern Frontier &amp; Swamp Monolith Chronicle
              </p>
              <p>{sf.ending_text}</p>
            </div>
          )}

          <ArcMessagesCard ariaLabel="Latest Southern Frontier update" messages={extraMessages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Southern Frontier controls"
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

          {lunarActions.length > 0 && (
            <section aria-label="Lunar Calendar monolith rites" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-indigo-200">28-Day Lunar Calendar &amp; Rites</h2>
              {lunarActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {mainActions.length > 0 && (
            <section aria-label="Southern Frontier site actions" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Actions</h2>
              {mainActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {supplyActions.length > 0 && (
            <section aria-label="Norbury Castle Quartermaster" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Norbury Castle Quartermaster</h2>
              {supplyActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {sf.travel_legs.length > 0 && (
            <section aria-label="Southern Frontier routes" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Southern Frontier &amp; Tave Routes (K3)</h2>
              {sf.travel_legs.map((leg) => (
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
          aria-label="Southern Frontier dossier"
          className="campaign-map-panel crpg-scroll rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <ArcDossierTabs
            tabs={[
              ["sites", "Sites & Lunar"],
              ["factions", "K1 Factions & Lore"],
              ["clocks", "K3 Clocks & Map"],
            ] as const}
            active={tab}
            onSelect={setTab}
          />

          {tab === "sites" && (
            <div className="space-y-2.5 pt-2 text-xs">
              <div className="rounded border border-stone-800 bg-stone-900/70 p-2 space-y-1">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-amber-200">
                  Southern Frontier Ledger (6 Sites)
                </p>
                <div className="space-y-1 text-[11px] text-stone-300" data-sf-site-ledger>
                  {Object.entries(sf.site_status).map(([k, v]) => (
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
                <p className="text-[11px] font-semibold uppercase tracking-wide text-indigo-200">
                  Lunar Calendar, Monolith Stone &amp; Stock
                </p>
                <p className="text-[11px] text-stone-200">
                  Phase: {sf.lunar_phase} ({sf.lunar_illumination_pct}%) · Shared Viz: {sf.viz_total}
                </p>
                <p className="text-[11px] text-stone-300">
                  1309 Stone Link: {sf.mountain_1309_stone_linked ? "Verified (Mountain That Fell)" : "Unexamined"} ·
                  All-Race Rites: {sf.all_races_weretigers_witnessed ? "Witnessed" : "Unwitnessed"}
                </p>
                {stockEntries.length > 0 ? (
                  <p className="text-[11px] text-stone-300">
                    Stock: {stockEntries.map(([k, v]) => `${k.replaceAll("_", " ")} ×${v}`).join(" · ")}
                  </p>
                ) : (
                  <p className="text-[11px] text-stone-400">
                    No Norbury Castle supplies stocked yet (Fire-Ward Oil, Silvered Moon-Oil, Giant-Bane Kit, Bog-Waders).
                  </p>
                )}
              </div>
            </div>
          )}

          {tab === "factions" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcFactionsList factions={sf.factions} />
              <ArcKnowledgeList heading="Frontier Intelligence & Monolith Lore" items={sf.knowledge} />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcClocksList
                heading="Hook-triggered clocks (K3)"
                clocks={sf.clocks}
                barClass="bg-amber-500"
              />
              <ArcMapFigure
                src={sf.map_url}
                alt="Southern Frontier and Tave Marshes regional map"
                caption="Southern Frontier & Swamp Monolith (1518 · 1217 · 1306 · 1014 · 1609 · 1709)"
              />
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
