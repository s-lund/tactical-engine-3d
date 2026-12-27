"use client";

import { useState } from "react";
import type { CampaignIntent, RavenArcView } from "@/lib/campaign";
import { advanceSlice2Intent } from "@/lib/regional-launch";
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
  btnBase,
  formatLabel,
  variantClasses,
} from "./shared";

const SUPPLY_LABELS: Record<string, string> = {
  "item.oil_flask": "Oil Flask (+5 Fire)",
  "item.alchemists_fire": "Alchemist's Fire (1d4 + Burn)",
  "item.torch": "Lit Torches",
  "item.potion_healing": "Healing Potions",
};

const DOCUMENT_LABELS: Record<string, string> = {
  "item.bmr.rinisar_dispatch": "Rinisar's Hydra-Drive Dispatch",
  "item.bmr.kinkaris_double_ledger": "Kinkaris's Dual Tribute Ledger",
  "item.bmr.scytheback_cipher": "Raven-Scytheback Alliance Cipher",
};

const documentLabel = (id: string) =>
  DOCUMENT_LABELS[id] ?? formatLabel(id.replace(/^item\.bmr\./, ""));

function RavenSupplyGrid({ supplies }: { supplies: Record<string, number> }) {
  const entries = Object.entries(supplies).filter(([, qty]) => qty > 0);
  return (
    <div className="rounded border border-stone-800 bg-stone-900/70 p-2">
      <h3 className="text-[11px] uppercase tracking-wide text-amber-200">
        Wessex Fire &amp; Relief Stores
      </h3>
      {entries.length > 0 ? (
        <ul className="mt-1.5 grid grid-cols-2 gap-1 text-[11px]">
          {entries.map(([key, qty]) => (
            <li
              key={key}
              className="flex items-center justify-between rounded border border-stone-800/80 bg-stone-950/60 px-2 py-1 text-stone-200"
            >
              <span>{SUPPLY_LABELS[key] ?? formatLabel(key.replace(/^item\./, ""))}</span>
              <span className="font-semibold text-amber-200">×{qty}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-1 text-[11px] text-stone-400">
          No extra Fire gear requisitioned — commission Bedewald at 1602 Wessex Keep to unlock half-price oil, torches, and Alchemist&apos;s Fire.
        </p>
      )}
    </div>
  );
}

function RavenHQLeversCard({ raven }: { raven: RavenArcView }) {
  const levers = [
    {
      label: "1. Tribute Network (1911 / 2109 / 2207)",
      done:
        raven.kinkaris_resolution !== "unresolved" &&
        (raven.bateaters_halted || raven.bloodcrushers_halted || raven.suduk_allied),
      detail: `2109 Kinkaris: ${raven.kinkaris_resolution.replaceAll("_", " ")}${raven.kinkaris_skimming_known ? " · Skimming ledger proven" : ""} · 2207 Suduk: ${raven.suduk_allied ? "allied" : raven.bloodcrushers_halted ? "halted" : "active"}`,
    },
    {
      label: "2. Orc Slave Uprising (1807 Stockade)",
      done: raven.slave_revolt_tier >= 3,
      detail: `Tier ${raven.slave_revolt_tier}/3 staged revolt readiness`,
    },
    {
      label: "3. Raven Council Split (1807 Ravines)",
      done: raven.raven_council_split,
      detail: raven.raven_council_split
        ? "Shadow-Wing & Ash-Spear commanders divided"
        : "Shadow-Wing & Ash-Spear coalition intact",
    },
  ];
  return (
    <div className="space-y-1.5 rounded border border-amber-800/40 bg-amber-950/15 p-2">
      <div className="flex items-center justify-between">
        <h3 className="text-[11px] uppercase tracking-wide text-amber-200">
          1807 HQ Bounded Levers ({raven.active_hq_levers}/3)
        </h3>
        <span className="text-[11px] text-stone-400">Bounded tactical ops</span>
      </div>
      {levers.map((lever) => (
        <div key={lever.label} className="rounded border border-stone-800/80 bg-stone-950/60 px-2 py-1">
          <div className="flex items-center justify-between gap-2 text-[11px]">
            <span className="font-medium text-amber-100">{lever.label}</span>
            <span className={lever.done ? "text-emerald-300" : "text-stone-400"}>
              {lever.done ? "Ready" : "Pending"}
            </span>
          </div>
          <p className="text-[10px] text-stone-400">{lever.detail}</p>
        </div>
      ))}
    </div>
  );
}

export function RavenArcWorkspace({
  raven,
  busy,
  onIntent,
}: {
  raven: RavenArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"operations" | "factions" | "clocks">("operations");
  const mainActions = raven.actions.filter((a) => a.category !== "rest");
  const restActions = raven.actions.filter((a) => a.category === "rest");
  const encounterEntries = Object.entries(raven.encounters);

  return (
    <div className="campaign-scene" data-regional-arc="raven">
      <article className="campaign-scene-card overflow-hidden rounded-xl border border-amber-200/20 bg-[#191712]">
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={raven.scene_url}
            alt={raven.location_name}
            data-arc-scene-art="raven"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#191712] to-transparent" />
          <div className="absolute left-3 top-3 flex flex-wrap gap-2">
            <span className="rounded border border-amber-500/60 bg-stone-950/90 px-2.5 py-1 text-xs font-medium text-amber-200">
              Raven Pressure · {raven.slice === "slice1" ? "Slice 1 (L6–8)" : "Slice 2 (L8–10)"}
            </span>
            <span className="rounded border border-stone-600 bg-stone-950/85 px-2.5 py-1 text-xs text-stone-200">
              Arc XP {raven.party_xp} · {raven.party_gp} gp
            </span>
            <span className="rounded border border-stone-600 bg-stone-950/85 px-2.5 py-1 text-xs capitalize text-stone-200">
              Rumor 12: {raven.rumor12_status.replaceAll("_", " ")}
            </span>
            {raven.slice === "slice2" && (
              <span className="rounded border border-emerald-500/60 bg-emerald-950/90 px-2.5 py-1 text-xs text-emerald-200">
                HQ Levers {raven.active_hq_levers}/3
              </span>
            )}
          </div>
          <ArcPortraitsStrip portraits={raven.portraits} />
        </div>
        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Raven scene description"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h1 className="font-serif text-2xl text-amber-100">
              {raven.location_name}
            </h1>
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(raven.quests)
                .filter(([, status]) => status !== "unavailable")
                .map(([qid, status]) => (
                  <span
                    key={qid}
                    className="rounded border border-stone-700 bg-stone-900/90 px-2 py-0.5 text-[11px] capitalize text-stone-300"
                  >
                    {formatLabel(qid)}: {status.replaceAll("_", " ")}
                  </span>
                ))}
            </div>
          </div>
          <p className="max-w-prose text-sm leading-6 text-stone-200">
            {raven.description}
          </p>
          <ArcMessagesCard ariaLabel="Latest Raven update" messages={raven.messages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Raven controls"
        >
          <div className="flex flex-wrap gap-2">
            <ArcReturnButton label="← Castle Blackmarsh" busy={busy} onIntent={onIntent} />
            {raven.can_advance_slice2 && (
              <button
                type="button"
                data-arc-action="hub:advance_raven_slice2"
                disabled={busy}
                className={`${btnBase} ${variantClasses("primary")} flex-1 text-xs`}
                onClick={() => onIntent(advanceSlice2Intent("advance_raven_slice2"))}
              >
                Advance to Slice 2 →
              </button>
            )}
          </div>

          {mainActions.length > 0 && (
            <section aria-label="Raven site actions" className="space-y-2">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">
                Actions
              </h2>
              {mainActions.map((act) => (
                <ArcActionRow
                  key={act.id}
                  action={act}
                  busy={busy}
                  onIntent={onIntent}
                />
              ))}
            </section>
          )}

          {raven.travel_legs.length > 0 && (
            <section aria-label="Regional travel" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">
                Travel routes (K3)
              </h2>
              {raven.travel_legs.map((leg) => (
                <ArcActionRow
                  key={leg.id}
                  action={leg}
                  busy={busy}
                  onIntent={onIntent}
                />
              ))}
            </section>
          )}

          {restActions.length > 0 && (
            <section aria-label="Rest and recovery" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">
                Wessex &amp; Field Rest
              </h2>
              {restActions.map((act) => (
                <ArcActionRow
                  key={act.id}
                  action={act}
                  busy={busy}
                  onIntent={onIntent}
                />
              ))}
            </section>
          )}
        </div>

        <section
          aria-label="Raven operations dossier"
          className="campaign-map-panel crpg-scroll rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <ArcDossierTabs
            tabs={[
              ["operations", "Fire Stores & Ops"],
              ["factions", "K1 Factions & Lore"],
              ["clocks", "K3 Clocks & Map"],
            ] as const}
            active={tab}
            onSelect={setTab}
          />

          {tab === "operations" && (
            <div className="space-y-2.5 text-xs">
              <RavenSupplyGrid supplies={raven.shared_consumables} />
              {raven.slice === "slice2" && <RavenHQLeversCard raven={raven} />}
              <div className="rounded border border-stone-800 bg-stone-900/70 p-2">
                <p className="font-medium text-amber-100">
                  Hydra Drive Status:{" "}
                  <span className="capitalize text-amber-200">
                    {raven.hydra_drive_status.replaceAll("_", " ")}
                  </span>
                </p>
                <p className="mt-0.5 text-[11px] text-stone-400">
                  {Math.round(raven.hydra_drive_elapsed_rounds / 600)}/
                  {Math.round(raven.hydra_drive_deadline_rounds / 600)} hr window ·
                  {raven.fact_rinisar_split ? " Rinisar camp disrupted ·" : ""}
                  {raven.fact_hydra_drive_broken ? " Drive plot broken" : " Monitoring northern marsh"}
                </p>
              </div>
              {raven.documents_collected.length > 0 && (
                <div className="rounded border border-stone-800 bg-stone-900/70 p-2 text-[11px]">
                  <p className="font-medium text-amber-100">Captured Evidence</p>
                  <p className="mt-0.5 text-stone-300">
                    Held: {raven.documents_collected.map(documentLabel).join(", ")}
                    {raven.documents_delivered.length
                      ? ` · Delivered: ${raven.documents_delivered.map(documentLabel).join(", ")}`
                      : ""}
                  </p>
                </div>
              )}
            </div>
          )}

          {tab === "factions" && (
            <div className="space-y-3 text-xs">
              <ArcFactionsList factions={raven.factions} showPriceMultiplier />
              <ArcKnowledgeList
                heading="Knowledge & Rumors"
                items={raven.knowledge}
              />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 text-xs">
              <ArcClocksList heading="Regional Clocks (K3)" clocks={raven.clocks} />
              <ArcMapFigure
                src={raven.map_url}
                alt="Blackmarsh Raven Pressure & Resistance Frontier Map"
                caption="Blackmarsh Northern Reach (1602 · 1905 · 1701 · 1911 · 2109 · 2207 · 1807)"
              />
              {encounterEntries.length > 0 && (
                <div className="space-y-1">
                  <h3 className="text-[11px] uppercase tracking-wide text-amber-200">
                    Encounters
                  </h3>
                  {encounterEntries.map(([eid, status]) => (
                    <p key={eid} className="capitalize text-[11px] text-stone-300">
                      {status && status !== "unresolved" ? "✓" : "○"} {formatLabel(eid)} —{" "}
                      {status.replaceAll("_", " ")}
                    </p>
                  ))}
                </div>
              )}
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
