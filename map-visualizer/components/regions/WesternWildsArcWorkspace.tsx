"use client";

import { useState } from "react";
import type { CampaignIntent, WesternWildsArcView } from "@/lib/campaign";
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
  "0217_oldan_hold": "0217 Oldan Hold",
  "0318_boar_valley": "0318 Boar Valley",
  "0211_pendar_crags": "0211 Pendar Crags",
  "0413_kobold_grove": "0413 Kobold Grove",
  "0415_nixie_islands": "0415 Three Sisters",
  "0515_lake_king_court": "0515 Lake King's Court",
  "0105_daur_anthar": "0105 Daur Anthar",
  "0616_ruchill_burn": "0616 Ruchill Burn",
  "0214_black_dragon_fen": "0214 Black Dragon Fen",
};

const SITE_STATUS_LABELS: Record<string, string> = {
  unresolved: "Unresolved",
  briefed: "Briefed",
  banquet_honored: "Banquet Honored",
  debriefed: "Chronicle Sealed",
  trail_cleared: "Trail Cleared",
  herd_culled: "Herd Culled",
  usurper_split: "Guards Split",
  graptar_slain: "Graptar Slain",
  grove_truce: "Grove Truce",
  cruk_defeated: "Cruk Defeated",
  sisters_escorted: "Sisters Escorted",
  sisters_defeated: "Sisters Defeated",
  reunion_accord: "Reunion Accord",
  lake_king_defeated: "Court Cleared",
  terran_accord: "Terran Accord",
  guardian_slain: "Guardian Slain",
  gorge_crossed: "Gorge Crossed",
  stealth_vaulted: "Vault Harvested",
  bridge_cleared: "Bridge Cleared",
  tribute_distracted: "Tribute Parley",
  young_slain: "Young Slain",
  adult_slain: "Mother Slain",
  both_slain: "Both Slain",
};

export function WesternWildsArcWorkspace({
  ww,
  busy,
  onIntent,
}: {
  ww: WesternWildsArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"sites" | "factions" | "clocks">("sites");
  const prepActions = ww.actions.filter((a) => a.category === "prep");
  const vizActions = ww.actions.filter((a) => a.category === "viz");
  const supplyActions = ww.actions.filter((a) => a.category === "supply");
  const restActions = ww.actions.filter((a) => a.category === "rest");
  const mainActions = ww.actions.filter(
    (a) =>
      a.category !== "prep" &&
      a.category !== "viz" &&
      a.category !== "supply" &&
      a.category !== "rest",
  );
  const extraMessages = ww.messages.filter((m) => m.trim() !== ww.description.trim());
  const stockEntries = Object.entries(ww.supply_stock).filter(([, qty]) => qty > 0);
  const vizForms = Object.entries(ww.viz_by_form).filter(([, qty]) => qty > 0);

  return (
    <div
      className="campaign-scene"
      data-regional-arc="western_wilds"
      data-western-wilds-workspace={ww.location_id}
    >
      <article
        className="campaign-scene-card overflow-hidden rounded-xl border border-amber-700/70 bg-[#191712]"
        aria-label="Western Wilds and Oldan Hold scene"
      >
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={ww.scene_url}
            alt={ww.location_name}
            data-arc-scene-art="western_wilds"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#191712] to-transparent" />
          <div className="absolute inset-x-3 top-3 flex flex-wrap gap-1.5 text-xs">
            <span className="rounded border border-amber-500/60 bg-stone-950/90 px-2.5 py-0.5 font-medium text-amber-200">
              {ww.title} · {ww.slice.toUpperCase()} · Hex {ww.hex_code}
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-amber-200">
              {ww.party_gp.toLocaleString("en-US")} gp · {ww.party_xp.toLocaleString("en-US")} XP
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-stone-200">
              Rations: {ww.rations_days}d · Shared Viz: {ww.viz_total}
            </span>
            {ww.acid_resistance_armed && (
              <span
                data-ww-buff="acid_resistance"
                className="rounded border border-lime-500/80 bg-lime-950/85 px-2 py-0.5 text-lime-100"
              >
                Acid Resistance Armed
              </span>
            )}
            {ww.thunder_bomb_armed && (
              <span
                data-ww-buff="thunder_bomb"
                className="rounded border border-sky-500/80 bg-sky-950/85 px-2 py-0.5 text-sky-100"
              >
                Thunder-Chime Bomb Primed
              </span>
            )}
            {ww.viz_alloy_edge_armed && (
              <span
                data-ww-buff="viz_alloy_edge"
                className="rounded border border-indigo-500/80 bg-indigo-950/85 px-2 py-0.5 text-indigo-100"
              >
                Viz-Alloy / +1 Edge
              </span>
            )}
            {ww.sword_of_law_blessing && (
              <span
                data-ww-buff="sword_blessing"
                className="rounded border border-amber-500/80 bg-amber-950/85 px-2 py-0.5 text-amber-100"
              >
                Sword of Law Blessing
              </span>
            )}
            {ww.ruchill_0616_crossed && (
              <span
                data-ww-buff="gorge_crossed"
                className="rounded border border-emerald-600/80 bg-emerald-950/85 px-2 py-0.5 text-emerald-100"
              >
                0616 Gorge Bridged ({ww.ruchill_0616_cross_method.replaceAll("_", " ")})
              </span>
            )}
          </div>
          <ArcPortraitsStrip portraits={ww.portraits} />
        </div>

        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Western Wilds and Oldan Hold scene description"
        >
          <h1 className="font-serif text-2xl text-amber-100">{ww.location_name}</h1>
          <p className="max-w-prose text-sm leading-6 text-stone-200">{ww.description}</p>

          {ww.ending_text && (
            <div
              data-ww-ending
              className="rounded border border-amber-500/60 bg-amber-950/35 p-3 text-xs leading-5 text-amber-100"
            >
              <p className="mb-1 font-semibold uppercase tracking-wide text-amber-200">
                Western Wilds &amp; Northern Company Chronicle
              </p>
              <p>{ww.ending_text}</p>
            </div>
          )}

          <ArcMessagesCard ariaLabel="Latest Western Wilds update" messages={extraMessages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Western Wilds controls"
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
            <section aria-label="Western Wilds site actions" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Actions</h2>
              {mainActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {vizActions.length > 0 && (
            <section aria-label="Shared Viz economy and Bolzak commissions" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-sky-200">Oldan Hold Viz Market &amp; Bolzak Craft</h2>
              {vizActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {supplyActions.length > 0 && (
            <section aria-label="Oldan Hold market supplies" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Oldan Hold Quartermaster</h2>
              {supplyActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {ww.travel_legs.length > 0 && (
            <section aria-label="Western Wilds routes" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Western Frontier Routes (K3)</h2>
              {ww.travel_legs.map((leg) => (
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
          aria-label="Western Wilds dossier"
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
                <p className="text-[11px] font-semibold uppercase tracking-wide text-amber-200">
                  Western Wilds Ledger (9 Sites)
                </p>
                <div className="space-y-1 text-[11px] text-stone-300" data-ww-site-ledger>
                  {Object.entries(ww.site_status).map(([k, v]) => (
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
                <p className="text-[11px] font-semibold uppercase tracking-wide text-sky-200">
                  Shared Viz Ledger &amp; Gear
                </p>
                <p className="text-[11px] text-stone-200">
                  Raw Viz: {ww.viz_total} ({ww.viz_sold} sold at 200 gp/Viz)
                  {vizForms.length > 0
                    ? ` · ${vizForms.map(([k, v]) => `${k.replaceAll("_", " ")} ×${v}`).join(", ")}`
                    : ""}
                </p>
                {ww.bolzak_commissions_owned.length > 0 && (
                  <p className="text-[11px] text-emerald-200">
                    Bolzak Craft: {ww.bolzak_commissions_owned.map((c) => c.replaceAll("_", " ")).join(" · ")}
                  </p>
                )}
                {stockEntries.length > 0 ? (
                  <p className="text-[11px] text-stone-300">
                    Stock: {stockEntries.map(([k, v]) => `${k.replaceAll("_", " ")} ×${v}`).join(" · ")}
                  </p>
                ) : (
                  <p className="text-[11px] text-stone-400">
                    No Oldan Hold market consumables stocked yet (Acid-Ward Elixir, Thunder-Chime Bomb, Gorge Pitons, Cold-Iron Chime).
                  </p>
                )}
              </div>
            </div>
          )}

          {tab === "factions" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcFactionsList factions={ww.factions} />
              <ArcKnowledgeList heading="Rumors & Verified Lore" items={ww.knowledge} />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcClocksList
                heading="Hook-triggered clocks (K3)"
                clocks={ww.clocks}
                barClass="bg-amber-500"
              />
              <ArcMapFigure
                src={ww.map_url}
                alt="Western Wilds and Oldan Hold regional map"
                caption="Western Wilds & Oldan Hold (0217 · 0318 · 0211 · 0413 · 0415 · 0515 · 0105 · 0616 · 0214)"
              />
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
