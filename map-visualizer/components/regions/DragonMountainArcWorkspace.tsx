"use client";

import { useState } from "react";
import type { CampaignIntent, DragonMountainArcView } from "@/lib/campaign";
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
  "1506_ethanfeld": "1506 Ethanfeld",
  "1902_silver_mines": "1902 Silver Mines",
  "2105_scytheback": "2105 Scytheback",
  "1307_naomi_island": "1307 Naomi's Island",
  "1309_slopes_viz": "1309 Slopes & Viz",
  "1309_wizards_isle": "1309 Wizard's Isle",
};

const SITE_STATUS_LABELS: Record<string, string> = {
  unresolved: "Unresolved",
  staging: "Staging Base",
  briefed: "Briefed",
  slice1_reported: "Slice 1 Reported",
  debriefed: "Chronicle Sealed",
  stealth_reclaimed: "Stealth Reclaimed",
  combat_reclaimed: "Cleared in Battle",
  raven_pact_broken: "Raven Pact Broken",
  raven_pact_disrupted: "Raven Pact Severed",
  tribute_parley: "Northern Truce",
  young_dragon_slain: "Sub-Adult Slain",
  dakack_slain: "Dakack Slain",
  scytheback_slain: "Scytheback Slain",
  parley_accord: "Parley Accord",
  combat_cleared: "Cleared in Battle",
  perimeter_unscaled: "Cliff Unscaled",
  stealth_harvested: "Viz Harvested",
  escort_accord: "Escort Accord",
  defiance_victory: "Observatory Taken",
};

export function DragonMountainArcWorkspace({
  dm,
  busy,
  onIntent,
}: {
  dm: DragonMountainArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"sites" | "factions" | "clocks">("sites");
  const prepActions = dm.actions.filter((a) => a.category === "prep");
  const supplyActions = dm.actions.filter((a) => a.category === "supply");
  const restActions = dm.actions.filter((a) => a.category === "rest");
  const mainActions = dm.actions.filter(
    (a) => a.category !== "prep" && a.category !== "supply" && a.category !== "rest",
  );
  const extraMessages = dm.messages.filter((m) => m.trim() !== dm.description.trim());
  const stockEntries = Object.entries(dm.supply_stock).filter(([, qty]) => qty > 0);
  const crossArcBadges = [
    dm.raven_cipher_known ? "1807 Raven Cipher" : null,
    dm.fallen_dragon_known ? "1706 Fallen Young Dragon" : null,
    dm.sapphire_bond_known ? "2416 Sapphire Bond" : null,
  ].filter((x): x is string => x !== null);

  return (
    <div
      className="campaign-scene"
      data-regional-arc="dragon_mountain"
      data-dragon-mountain-workspace={dm.location_id}
    >
      <article
        className="campaign-scene-card overflow-hidden rounded-xl border border-amber-700/70 bg-[#191712]"
        aria-label="Dragon Alliances and the Mountain scene"
      >
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={dm.scene_url}
            alt={dm.location_name}
            data-arc-scene-art="dragon_mountain"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#191712] to-transparent" />
          <div className="absolute inset-x-3 top-3 flex flex-wrap gap-1.5 text-xs">
            <span className="rounded border border-amber-500/60 bg-stone-950/90 px-2.5 py-0.5 font-medium text-amber-200">
              {dm.title} · {dm.slice.toUpperCase()} · Hex {dm.hex_code}
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-amber-200">
              {dm.party_gp.toLocaleString("en-US")} gp · {dm.party_xp.toLocaleString("en-US")} XP
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-stone-200">
              Rations: {dm.rations_days}d · Viz: {dm.viz_collected}
            </span>
            {dm.fire_resistance_armed && (
              <span
                data-dm-buff="fire_resistance"
                className="rounded border border-orange-500/80 bg-orange-950/85 px-2 py-0.5 text-orange-100"
              >
                Fire Resistance Armed
              </span>
            )}
            {dm.anchor_bolts_armed && (
              <span
                data-dm-buff="anchor_bolts"
                className="rounded border border-indigo-500/80 bg-indigo-950/85 px-2 py-0.5 text-indigo-100"
              >
                Silvered Anchor-Bolts (+1 Atk)
              </span>
            )}
            {dm.dragon_scale_ward_owned && (
              <span
                data-dm-buff="dragon_scale_ward"
                className="rounded border border-red-600/80 bg-red-950/85 px-2 py-0.5 text-red-100"
              >
                Dragon-Scale Ward
              </span>
            )}
            {dm.naomi_tide_chart_owned && (
              <span
                data-dm-buff="tide_chart"
                className="rounded border border-emerald-600/80 bg-emerald-950/85 px-2 py-0.5 text-emerald-100"
              >
                Naomi&apos;s 1309 Tide-Chart
              </span>
            )}
            {dm.slopes_1309_ascended && (
              <span
                data-dm-buff="perimeter_scaled"
                className="rounded border border-sky-600/80 bg-sky-950/85 px-2 py-0.5 text-sky-100"
              >
                1309 Cliff Anchored ({dm.slopes_1309_ascent_method.replaceAll("_", " ")})
              </span>
            )}
          </div>
          <ArcPortraitsStrip portraits={dm.portraits} />
        </div>

        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Dragon Alliances and the Mountain scene description"
        >
          <h1 className="font-serif text-2xl text-amber-100">{dm.location_name}</h1>
          <p className="max-w-prose text-sm leading-6 text-stone-200">{dm.description}</p>

          {dm.ending_text && (
            <div
              data-dm-ending
              className="rounded border border-amber-500/60 bg-amber-950/35 p-3 text-xs leading-5 text-amber-100"
            >
              <p className="mb-1 font-semibold uppercase tracking-wide text-amber-200">
                Dragonbone &amp; Mountain Chronicle Sealed
              </p>
              <p>{dm.ending_text}</p>
            </div>
          )}

          <ArcMessagesCard ariaLabel="Latest Dragon Mountain update" messages={extraMessages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Dragon Alliances and the Mountain controls"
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
            <section aria-label="Dragon Mountain site actions" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Actions</h2>
              {mainActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {supplyActions.length > 0 && (
            <section aria-label="Ethanfeld quartermaster" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Ethanfeld Outfitter &amp; Supplies</h2>
              {supplyActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {dm.travel_legs.length > 0 && (
            <section aria-label="Dragon Mountain routes" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Dragonbone &amp; Smoking Bay Routes (K3)</h2>
              {dm.travel_legs.map((leg) => (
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
          aria-label="Dragon Mountain dossier"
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
                  Dragonbone &amp; Mountain Ledger (6 Sites)
                </p>
                <div className="space-y-1 text-[11px] text-stone-300" data-dm-site-ledger>
                  {Object.entries(dm.site_status).map(([k, v]) => (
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
                <p className="text-[11px] font-semibold uppercase tracking-wide text-emerald-200">
                  Expedition Gear &amp; Cross-Arc Intel
                </p>
                {stockEntries.length > 0 ? (
                  <p className="text-[11px] text-stone-200">
                    {stockEntries.map(([k, v]) => `${k.replaceAll("_", " ")} ×${v}`).join(" · ")}
                  </p>
                ) : (
                  <p className="text-[11px] text-stone-400">
                    No special Ethanfeld supplies stocked yet (Fire-Resistance Draught, Anchor-Bolts, Cliff Piton Kit, Smoke-Ward Incense).
                  </p>
                )}
                <p className="text-[11px] text-stone-400">
                  Cross-arc intel: {crossArcBadges.length > 0 ? crossArcBadges.join(" · ") : "None carried yet"}
                </p>
                <p className="text-[11px] text-stone-400">
                  Rumor 6 (Wizard riddle): {dm.riddle_06_refuted ? "Refuted FALSE at 1309" : "Unverified tavern tale"}
                </p>
              </div>
            </div>
          )}

          {tab === "factions" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcFactionsList factions={dm.factions} />
              <ArcKnowledgeList heading="Rumors & Verified Lore" items={dm.knowledge} />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcClocksList
                heading="Hook-triggered clocks (K3)"
                clocks={dm.clocks}
                barClass="bg-amber-500"
              />
              <ArcMapFigure
                src={dm.map_url}
                alt="Dragon Alliances and the Mountain regional map"
                caption="Dragonbone Peaks & Smoking Bay (1506 · 1902 · 2105 · 1307 · 1309)"
              />
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
