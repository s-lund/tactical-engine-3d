"use client";

import { useState } from "react";
import type { CampaignIntent, OstrobardArcView } from "@/lib/campaign";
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

export function OstrobardArcWorkspace({
  ost,
  busy,
  onIntent,
}: {
  ost: OstrobardArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"sites" | "factions" | "clocks">("sites");
  const prepActions = ost.actions.filter((a) => a.category === "prep");
  const supplyActions = ost.actions.filter((a) => a.category === "supply");
  const restActions = ost.actions.filter((a) => a.category === "rest");
  const mainActions = ost.actions.filter(
    (a) => a.category !== "prep" && a.category !== "supply" && a.category !== "rest",
  );
  const extraMessages = ost.messages.filter((m) => m.trim() !== ost.description.trim());
  const stockEntries = Object.entries(ost.supply_stock).filter(([, qty]) => qty > 0);

  return (
    <div
      className="campaign-scene"
      data-regional-arc="ostrobard"
      data-ostrobard-workspace={ost.location_id}
    >
      <article
        className="campaign-scene-card overflow-hidden rounded-xl border border-amber-700/70 bg-[#191712]"
        aria-label="Ostrobard scene"
      >
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={ost.scene_url}
            alt={ost.location_name}
            data-arc-scene-art="ostrobard"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#191712] to-transparent" />
          <div className="absolute inset-x-3 top-3 flex flex-wrap gap-1.5 text-xs">
            <span className="rounded border border-amber-500/60 bg-stone-950/90 px-2.5 py-0.5 font-medium text-amber-200">
              {ost.title} · {ost.slice.toUpperCase()} · Hex {ost.hex_code}
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-amber-200">
              {ost.party_gp.toLocaleString("en-US")} gp · {ost.party_xp.toLocaleString("en-US")} XP
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-stone-200">
              Rations: {ost.rations_days}d
            </span>
            {ost.pyrocantha_armed && (
              <span
                data-ost-buff="pyrocantha"
                className="rounded border border-emerald-600/80 bg-emerald-950/85 px-2 py-0.5 text-emerald-100"
              >
                Pyrocantha Salve (+1 AC)
              </span>
            )}
            {ost.feather_charm_armed && (
              <span
                data-ost-buff="feather_charm"
                className="rounded border border-sky-600/80 bg-sky-950/85 px-2 py-0.5 text-sky-100"
              >
                Feather-Fall Charm Ready
              </span>
            )}
            {ost.camden_cold_iron_forged && (
              <span
                data-ost-buff="cold_iron"
                className="rounded border border-indigo-600/80 bg-indigo-950/85 px-2 py-0.5 text-indigo-100"
              >
                Camden Cold Iron (+1 Atk)
              </span>
            )}
            {ost.roc_distraction_active && (
              <span
                data-ost-buff="roc_distraction"
                className="rounded border border-orange-500/80 bg-orange-950/85 px-2 py-0.5 text-orange-100"
              >
                Dragonbane Ridge Flare Active (1 Roc Isolated)
              </span>
            )}
          </div>
          <ArcPortraitsStrip portraits={ost.portraits} />
        </div>

        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Ostrobard scene description"
        >
          <h1 className="font-serif text-2xl text-amber-100">{ost.location_name}</h1>
          <p className="max-w-prose text-sm leading-6 text-stone-200">{ost.description}</p>

          {ost.ending_text && (
            <div
              data-ost-ending
              className="rounded border border-amber-500/60 bg-amber-950/35 p-3 text-xs leading-5 text-amber-100"
            >
              <p className="mb-1 font-semibold uppercase tracking-wide text-amber-200">
                Heartland Warrant Sealed
              </p>
              <p>{ost.ending_text}</p>
            </div>
          )}

          <ArcMessagesCard ariaLabel="Latest Ostrobard update" messages={extraMessages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Ostrobard controls"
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

          {mainActions.length > 0 && (
            <section aria-label="Ostrobard site actions" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Actions</h2>
              {mainActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {supplyActions.length > 0 && (
            <section aria-label="Ostrobard supplies" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Quartermaster &amp; Supplies</h2>
              {supplyActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {ost.travel_legs.length > 0 && (
            <section aria-label="Ostrobard routes" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">River &amp; Overland Routes (K3)</h2>
              {ost.travel_legs.map((leg) => (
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
          aria-label="Ostrobard dossier"
          className="campaign-map-panel crpg-scroll rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <ArcDossierTabs
            tabs={[
              ["sites", "Sites & Gear"],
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
                  Ostrobard Heartland Ledger (7 Hexes)
                </p>
                <div className="grid grid-cols-2 gap-1 text-[11px] text-stone-300">
                  {Object.entries(ost.site_status).map(([k, v]) => (
                    <div key={k} className="truncate">
                      <span className="text-stone-400">{k.replaceAll("_", " ")}:</span>{" "}
                      <span className="text-amber-100">{v.replaceAll("_", " ")}</span>
                    </div>
                  ))}
                </div>
              </div>
              <div className="rounded border border-stone-800 bg-stone-900/70 p-2 space-y-1">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-emerald-200">
                  Carried Supplies &amp; Readiness
                </p>
                {stockEntries.length > 0 ? (
                  <p className="text-[11px] text-stone-200">
                    {stockEntries.map(([k, v]) => `${k.replaceAll("_", " ")} ×${v}`).join(" · ")}
                  </p>
                ) : (
                  <p className="text-[11px] text-stone-400">
                    No special Ostrobard supplies carried yet (Rednut lure, Pyrocantha salve, Dragonbane flares).
                  </p>
                )}
                <p className="text-[11px] text-stone-400">
                  Dragonbane volley: {ost.dragonbane_volley_enlisted ? "Staged on 1706 ridge" : "Not enlisted"} · Cold iron:{" "}
                  {ost.camden_cold_iron_forged ? "Forged" : "Unforged"}
                </p>
              </div>
            </div>
          )}

          {tab === "factions" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcFactionsList factions={ost.factions} />
              <ArcKnowledgeList heading="Rumors & Verified Lore" items={ost.knowledge} />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcClocksList
                heading="Hook-triggered clocks (K3)"
                clocks={ost.clocks}
                barClass="bg-amber-500"
              />
              <ArcMapFigure
                src={ost.map_url}
                alt="Ostrobard Heartland & Dragonbane regional map"
                caption="Ostrobard Heartland & Dragonbane (1305 · 1002 · 1103 · 1503 · 1302 · 1506 · 1706)"
              />
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
