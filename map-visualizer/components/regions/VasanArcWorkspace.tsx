"use client";

import { useState } from "react";
import type { CampaignIntent, VasanArcView } from "@/lib/campaign";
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
  formatLabel,
} from "./shared";

const VASAN_STATUS_TONE: Record<string, string> = {
  slain: "text-red-300",
  passed: "text-stone-400",
  yielded: "text-emerald-300",
  truced: "text-emerald-300",
  sober: "text-emerald-300",
  stabilized: "text-emerald-300",
};

function VasanSuccessionCard({ vasan }: { vasan: VasanArcView }) {
  return (
    <div className="space-y-1.5 rounded border border-amber-800/40 bg-amber-950/15 p-2">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-[11px] uppercase tracking-wide text-amber-200">
          Succession &amp; claimants
        </h3>
        <span className="text-[11px] capitalize text-stone-300">
          {vasan.succession_outcome === "unresolved"
            ? "Thingstead undecided"
            : vasan.succession_outcome.replaceAll("_", " ")}
        </span>
      </div>
      <ul className="grid grid-cols-1 gap-1 text-[11px]">
        {Object.entries(vasan.npc_status).map(([name, status]) => (
          <li
            key={name}
            className="flex items-center justify-between rounded border border-stone-800/80 bg-stone-950/60 px-2 py-1"
          >
            <span className="font-medium text-amber-100">{name}</span>
            <span className={`capitalize ${VASAN_STATUS_TONE[status] ?? "text-stone-300"}`}>{status}</span>
          </li>
        ))}
      </ul>
      <p className="text-[10px] text-stone-400">
        Daretop grain: <span className="capitalize text-stone-200">{vasan.grain_pledge}</span> · Royal signet:{" "}
        <span className="capitalize text-stone-200">{vasan.signet_status.replaceAll("_", " ")}</span>
      </p>
    </div>
  );
}

export function VasanArcWorkspace({
  vasan,
  busy,
  onIntent,
}: {
  vasan: VasanArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"politics" | "factions" | "clocks">("politics");
  const mainActions = vasan.actions.filter((a) => a.category !== "rest" && a.category !== "shop");
  const restActions = vasan.actions.filter((a) => a.category === "rest" || a.category === "shop");
  const egil = vasan.large_forces.find((f) => f.force_id === "force.bm.1406.egil_fleet");

  return (
    <div className="campaign-scene" data-regional-arc="vasan">
      <article className="campaign-scene-card overflow-hidden rounded-xl border border-amber-200/20 bg-[#191712]">
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={vasan.scene_url}
            alt={vasan.location_name}
            data-arc-scene-art="vasan"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#191712] to-transparent" />
          <div className="absolute left-3 top-3 flex flex-wrap gap-2">
            <span className="rounded border border-amber-500/60 bg-stone-950/90 px-2.5 py-1 text-xs font-medium text-amber-200">
              {vasan.title} · {vasan.slice === "slice1" ? "Slice 1 (L6–8)" : "Slice 2 (L8–10)"}
            </span>
            <span className="rounded border border-stone-600 bg-stone-950/85 px-2.5 py-1 text-xs text-stone-200">
              Party XP {vasan.party_xp.toLocaleString("en-US")} · {vasan.party_gp} gp · Rations {vasan.rations_days} d
            </span>
          </div>
          <ArcPortraitsStrip portraits={vasan.portraits} />
        </div>
        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Vasan scene description"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h1 className="font-serif text-2xl text-amber-100">{vasan.location_name}</h1>
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(vasan.quests).map(([qid, status]) => (
                <span
                  key={qid}
                  className="rounded border border-stone-700 bg-stone-900/90 px-2 py-0.5 text-[11px] capitalize text-stone-300"
                >
                  {formatLabel(qid)}: {status.replaceAll("_", " ")}
                </span>
              ))}
            </div>
          </div>
          <p className="max-w-prose text-sm leading-6 text-stone-200">{vasan.description}</p>
          {vasan.ending_text && vasan.ending_text !== vasan.description && (
            <section
              aria-label="Vasan arc outcome"
              className="rounded border border-emerald-700/50 bg-emerald-950/20 p-3 text-sm leading-6 text-emerald-50"
            >
              {vasan.ending_text}
            </section>
          )}
          <ArcMessagesCard ariaLabel="Latest Vasan update" messages={vasan.messages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Vasan controls"
        >
          <div className="flex flex-wrap gap-2">
            <ArcReturnButton label="← Castle Blackmarsh" busy={busy} onIntent={onIntent} />
          </div>

          {mainActions.length > 0 && (
            <section aria-label="Vasan site actions" className="space-y-2">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Actions</h2>
              {mainActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {vasan.travel_legs.length > 0 && (
            <section aria-label="Coastal travel" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Coastal charters (K3)</h2>
              {vasan.travel_legs.map((leg) => (
                <ArcActionRow key={leg.id} action={leg} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {restActions.length > 0 && (
            <section aria-label="Rest and provisions" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Rest &amp; provisions</h2>
              {restActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}
        </div>

        <section
          aria-label="Vasan dossier"
          className="campaign-map-panel crpg-scroll rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <ArcDossierTabs
            tabs={[
              ["politics", "Succession & Fleet"],
              ["factions", "K1 Factions & Lore"],
              ["clocks", "K3 Clocks & Chart"],
            ] as const}
            active={tab}
            onSelect={setTab}
          />

          {tab === "politics" && (
            <div className="space-y-2.5 pt-2 text-xs">
              <VasanSuccessionCard vasan={vasan} />
              {egil && (
                <div className="rounded border border-stone-800 bg-stone-900/70 p-2">
                  <p className="font-medium text-amber-100">
                    1406 Egil&apos;s fleet ({egil.nominal_force_size} warriors, bounded stages)
                  </p>
                  <p className="mt-0.5 text-[11px] text-stone-400">
                    Stages {egil.completed_stages.length}/3 · Morale disruption {egil.morale_disruption}
                    {egil.signal_warned ? " · Coast warned" : ""}
                    {egil.resolved ? ` · ${(egil.outcome ?? "resolved").replaceAll("_", " ")}` : ""}
                  </p>
                </div>
              )}
              {vasan.omens_read.length > 0 && (
                <p className="text-[11px] text-stone-400">
                  Kostbera&apos;s omens read: {vasan.omens_read.map((o) => o.replaceAll("_", " ")).join(", ")}
                </p>
              )}
            </div>
          )}

          {tab === "factions" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcFactionsList factions={vasan.factions} />
              <ArcKnowledgeList heading="Knowledge & Rumors" items={vasan.knowledge} />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcClocksList
                heading="Hook-triggered clocks (K3)"
                clocks={vasan.clocks}
                dataAttrPrefix="vasan"
                dormantNote
              />
              <ArcMapFigure
                src={vasan.map_url}
                alt="Vasan coast chart"
                caption="Eastern Grey Sea & Sheltered Bay (2411 · 1515 · 2707 · 2706 · 2015 · 1406 · 2505 · 2509 · 2704)"
              />
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
