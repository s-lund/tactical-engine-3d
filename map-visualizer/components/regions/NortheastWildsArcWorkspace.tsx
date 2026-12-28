"use client";

import { useState } from "react";
import type { CampaignIntent, NortheastWildsArcView } from "@/lib/campaign";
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
  "2306_crimson_hills": "2306 Crimson Hills Ravine",
  "2203_pixie_village": "2203 Pixie Village",
  "2201_black_stone_castle": "2201 Black-Stone Castle",
  "2401_ant_warrens_cube": "2401 Ant Warrens & Cube",
};

const SITE_STATUS_LABELS: Record<string, string> = {
  unresolved: "Unresolved",
  scouted_rumor18_refuted: "Scouted (Rumor 18 Refuted)",
  parley_relieved: "Relieved (Parley)",
  combat_relieved: "Relieved (Battle)",
  warrant_sealed: "March Warrant Sealed",
  chronicle_sealed: "Chronicle Sealed",
  observed: "Canopy Observed",
  riddle_truce: "Pixie Riddle Truce",
  canopy_broken: "Canopy Cleared",
  inspected: "Ruins Inspected",
  consecrated_banished: "Curse Consecrated",
  host_banished: "Curse Host Banished",
  surveyed: "Warrens Surveyed",
  pollen_infiltrated: "Eggs Culled (Pollen)",
  queen_slain: "Queen Slain",
  sealed_assayed: "Cube Assayed (Sealed)",
  sentinel_defeated: "Cube Sentinel Defeated",
};

export function NortheastWildsArcWorkspace({
  nw,
  busy,
  onIntent,
}: {
  nw: NortheastWildsArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"sites" | "factions" | "clocks">("sites");
  const prepActions = nw.actions.filter((a) => a.category === "prep");
  const lunarActions = nw.actions.filter((a) => a.category === "lunar");
  const chamberActions = nw.actions.filter((a) => a.category === "chamber");
  const supplyActions = nw.actions.filter((a) => a.category === "supply");
  const restActions = nw.actions.filter((a) => a.category === "rest");
  const mainActions = nw.actions.filter(
    (a) =>
      a.category !== "prep" &&
      a.category !== "lunar" &&
      a.category !== "chamber" &&
      a.category !== "supply" &&
      a.category !== "rest",
  );
  const extraMessages = nw.messages.filter((m) => m.trim() !== nw.description.trim());
  const stockEntries = Object.entries(nw.supply_stock).filter(([, qty]) => qty > 0);
  const atWarrens = nw.location_id === "loc.bmnw.ant_warrens_2401";

  return (
    <div
      className="campaign-scene"
      data-regional-arc="northeast_wilds"
      data-northeast-wilds-workspace={nw.location_id}
      data-warren-view={nw.warren_view}
    >
      <article
        className="campaign-scene-card overflow-hidden rounded-xl border border-rose-700/70 bg-[#191314]"
        aria-label="Northeast Wilds and Crimson Hills scene"
      >
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={nw.scene_url}
            alt={nw.location_name}
            data-arc-scene-art="northeast_wilds"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#191314] to-transparent" />
          <div className="absolute inset-x-3 top-3 flex flex-wrap gap-1.5 text-xs">
            <span className="rounded border border-rose-500/60 bg-stone-950/90 px-2.5 py-0.5 font-medium text-rose-100">
              {nw.title} · {nw.slice.toUpperCase()} · Hex {nw.hex_code}
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-amber-200">
              {nw.party_gp.toLocaleString("en-US")} gp · {nw.party_xp.toLocaleString("en-US")} XP
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-stone-200">
              Rations: {nw.rations_days}d · Shared Viz: {nw.viz_total}
            </span>
            <span
              data-nw-lunar={nw.is_full_moon ? "full_moon" : "waxing_waning"}
              className={
                nw.is_full_moon
                  ? "rounded border border-indigo-400/80 bg-indigo-950/90 px-2 py-0.5 font-medium text-indigo-100"
                  : "rounded border border-stone-600 bg-stone-950/90 px-2 py-0.5 text-stone-200"
              }
            >
              Day {nw.campaign_day} · {nw.lunar_phase} ({nw.lunar_illumination_pct}%)
              {nw.is_full_moon ? " · Full Moon Active" : ` · ${nw.days_until_full_moon}d to Full Moon`}
            </span>
            {atWarrens && (
              <span
                data-nw-warren-view={nw.warren_view}
                className={
                  nw.warren_view === "queens_chamber"
                    ? "rounded border border-cyan-400/80 bg-cyan-950/90 px-2 py-0.5 font-medium text-cyan-100"
                    : "rounded border border-amber-500/70 bg-stone-950/90 px-2 py-0.5 text-amber-100"
                }
              >
                {nw.warren_view === "queens_chamber"
                  ? "Queen's Chamber · Buried 10'×10'×10' Cube"
                  : "Half-Mile River-Valley Ant Warrens"}
              </span>
            )}
            {nw.rumor18_refuted && (
              <span
                data-nw-rumor="rumor18_refuted"
                className="rounded border border-emerald-400/80 bg-emerald-950/90 px-2 py-0.5 text-emerald-100"
              >
                Rumor 18 Refuted (20/20)
              </span>
            )}
            {nw.pixie_pollen_musk_owned && (
              <span
                data-nw-boon="pixie_pollen_musk"
                className="rounded border border-lime-400/80 bg-lime-950/90 px-2 py-0.5 text-lime-100"
              >
                Pixie Pollen-Musk
              </span>
            )}
            {nw.moon_salts_armed && (
              <span
                data-nw-buff="moon_salts"
                className="rounded border border-indigo-400/80 bg-indigo-950/85 px-2 py-0.5 text-indigo-100"
              >
                Moon-Ward Salts Armed
              </span>
            )}
            {nw.pixie_bells_armed && (
              <span
                data-nw-buff="pixie_bells"
                className="rounded border border-emerald-400/80 bg-emerald-950/85 px-2 py-0.5 text-emerald-100"
              >
                Silvered Bells Armed
              </span>
            )}
            {nw.ant_balm_armed && (
              <span
                data-nw-buff="ant_balm"
                className="rounded border border-cyan-400/80 bg-cyan-950/85 px-2 py-0.5 text-cyan-100"
              >
                Formic Ant-Balm Armed
              </span>
            )}
            {nw.cold_iron_pitch_armed && (
              <span
                data-nw-buff="cold_iron_pitch"
                className="rounded border border-orange-500/80 bg-orange-950/85 px-2 py-0.5 text-orange-100"
              >
                Pitch-Torch Brand Armed
              </span>
            )}
          </div>
          <ArcPortraitsStrip portraits={nw.portraits} />
        </div>

        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Northeast Wilds and Crimson Hills scene description"
        >
          <h1 className="font-serif text-2xl text-rose-100">{nw.location_name}</h1>
          <p className="max-w-prose text-sm leading-6 text-stone-200">{nw.description}</p>

          {nw.ending_text && (
            <div
              data-nw-ending
              className="rounded border border-rose-500/60 bg-rose-950/35 p-3 text-xs leading-5 text-rose-100"
            >
              <p className="mb-1 font-semibold uppercase tracking-wide text-rose-200">
                Northeast Wilds &amp; Crimson Hills Chronicle
              </p>
              <p>{nw.ending_text}</p>
            </div>
          )}

          <ArcMessagesCard ariaLabel="Latest Northeast Wilds update" messages={extraMessages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Northeast Wilds controls"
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
            <section aria-label="Full-Moon Black-Stone Castle rites" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-indigo-200">28-Day Lunar Calendar &amp; Curse</h2>
              {lunarActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {chamberActions.length > 0 && (
            <section aria-label="Queen's Chamber and Buried Cube" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-cyan-200">Queen&apos;s Chamber &amp; Buried 10&apos; Cube</h2>
              {chamberActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {mainActions.length > 0 && (
            <section aria-label="Northeast Wilds site actions" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Actions</h2>
              {mainActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {supplyActions.length > 0 && (
            <section aria-label="Crimson Hills Field Outfitter" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Crimson Hills Field Outfitter</h2>
              {supplyActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {nw.travel_legs.length > 0 && (
            <section aria-label="Northeast Wilds routes" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Crimson Hills &amp; Wild North Routes (K3)</h2>
              {nw.travel_legs.map((leg) => (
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
          aria-label="Northeast Wilds dossier"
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
                <p className="text-[11px] font-semibold uppercase tracking-wide text-rose-200">
                  Northeast Wilds Ledger (4 Sites)
                </p>
                <div className="space-y-1 text-[11px] text-stone-300" data-nw-site-ledger>
                  {Object.entries(nw.site_status).map(([k, v]) => (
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
                  Lunar Calendar, 1-in-20 Egg Viz &amp; Stock
                </p>
                <p className="text-[11px] text-stone-200">
                  Phase: {nw.lunar_phase} ({nw.lunar_illumination_pct}%) · Shared Viz: {nw.viz_total}
                </p>
                <p className="text-[11px] text-stone-300">
                  Ant Eggs Sorted: {nw.ant_eggs_sorted} (1-in-20 → +{nw.ant_egg_viz_yielded} Viz) · Rumor 18:{" "}
                  {nw.rumor18_refuted ? "Refuted FALSE" : "Open"}
                </p>
                <p className="text-[11px] text-stone-300">
                  2201 Raven Log: {nw.castle_raven_log_recovered ? "Recovered" : "Unfound"} · 1309/1709 Stone Link:{" "}
                  {nw.castle_stone_linked ? "Verified" : "Unassayed"}
                </p>
                {stockEntries.length > 0 ? (
                  <p className="text-[11px] text-stone-300">
                    Stock: {stockEntries.map(([k, v]) => `${k.replaceAll("_", " ")} ×${v}`).join(" · ")}
                  </p>
                ) : (
                  <p className="text-[11px] text-stone-400">
                    No field kits stocked yet (Moon-Ward Salts, Silvered Bells, Formic Ant-Balm, Pitch-Torch Brand).
                  </p>
                )}
              </div>
            </div>
          )}

          {tab === "factions" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcFactionsList factions={nw.factions} />
              <ArcKnowledgeList heading="Crimson Hills & Wild North Lore" items={nw.knowledge} />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcClocksList
                heading="Hook-triggered clocks (K3)"
                clocks={nw.clocks}
                barClass="bg-rose-500"
              />
              <ArcMapFigure
                src={nw.map_url}
                alt="Northeast Wilds and Crimson Hills regional map"
                caption="Northeast Wilds & Crimson Hills (2306 · 2203 · 2201 · 2401)"
              />
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
