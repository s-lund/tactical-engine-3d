"use client";

import { useState } from "react";
import type { CampaignIntent, CastleIntrigueArcView } from "@/lib/campaign";
import type { RoadRemarkView } from "@/lib/generated-api";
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
  ArcRoadRemarksSection,
} from "./shared";

const SITE_LEDGER_LABELS: Record<string, string> = {
  merry_legs_hall: "Merry Legs Banquet Hall",
  temple_of_thoth: "Temple of Thoth Library",
  emporium_arcane: "Emporium of the Strange & Arcane",
  abrams_caravan_quarter: "Abrams Wharves & Adventurers' Yard",
  honorable_men_cellar: "Company of Honorable Men Cellars",
  driftwood_isle: "Driftwood Isle Shipwreck Spit",
  thornbrush_island: "Thornbrush Island Bramble Maze",
  sandstone_island: "Sandstone Island Smuggler Chasms",
  deep_vault_gallery: "Deeper Undercastle — Construct Gallery",
  deep_vault_scriptorium: "Deeper Undercastle — Blood-Scriptorium",
  deep_vault_crucible: "Deeper Undercastle — Sealed Viz Crucible",
};

const SITE_STATUS_LABELS: Record<string, string> = {
  unresolved: "Unresolved",
  briefed: "Hearth Briefed",
  alcove_traced: "Alcove Whisperers Traced",
  tally_deciphered: "Vault Tally Deciphered",
  seal_authenticated: "Royal Seal Verified",
  thil_consulted: "Thil Consulted",
  rare_signet_claimed: "Rare Signet Claimed",
  ledger_audited: "Caravan Ledger Audited",
  coaster_chartered: "Coaster Chartered",
  truce_pact: "Civic Truce Sealed",
  raided_combat: "Cellar Raided",
  royal_seal_recovered: "Royal Seal Recovered",
  trails_calmed: "Boars Skirted",
  boars_cleared: "Boars Cleared",
  chasms_infiltrated: "Chasms Infiltrated",
  smugglers_cleared: "Smugglers Cleared",
  passphrase_bound: "Constructs Bound",
  combat_cleared: "Cleared in Battle",
  mirror_banished: "Banished by Daylight",
  stabilized_shutdown: "Crucible Stabilized",
  sentinel_defeated: "Sentinel Defeated",
  accord_sealed: "Civic Accord Sealed",
};

export function CastleIntrigueArcWorkspace({
  ci,
  busy,
  onIntent,
  roadRemarks = [],
}: {
  ci: CastleIntrigueArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
  roadRemarks?: RoadRemarkView[];
}) {
  const [tab, setTab] = useState<"sites" | "factions" | "clocks">("sites");
  const prepActions = ci.actions.filter((a) => a.category === "prep");
  const supplyActions = ci.actions.filter((a) => a.category === "supply" || a.category === "viz");
  const accordActions = ci.actions.filter((a) => a.category === "accord");
  const restActions = ci.actions.filter((a) => a.category === "rest");
  const mainActions = ci.actions.filter(
    (a) =>
      a.category !== "prep" &&
      a.category !== "supply" &&
      a.category !== "viz" &&
      a.category !== "accord" &&
      a.category !== "rest",
  );
  const extraMessages = ci.messages.filter((m) => m.trim() !== ci.description.trim());
  const stockEntries = Object.entries(ci.supply_stock).filter(([, qty]) => qty > 0);
  const isDeepVault = ci.location_id.startsWith("loc.bmci.deep_vault_");

  return (
    <div
      className="campaign-scene"
      data-regional-arc="castle_intrigue"
      data-castle-intrigue-workspace={ci.location_id}
      data-castle-intrigue-slice={ci.slice}
    >
      <article
        className="campaign-scene-card overflow-hidden rounded-xl border border-amber-700/70 bg-[#171412]"
        aria-label="Castle Blackmarsh Intrigue and Deeper Undercastle scene"
      >
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={ci.scene_url}
            alt={ci.location_name}
            data-arc-scene-art="castle_intrigue"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#171412] to-transparent" />
          <div className="absolute inset-x-3 top-3 flex flex-wrap gap-1.5 text-xs">
            <span className="rounded border border-amber-500/60 bg-stone-950/90 px-2.5 py-0.5 font-medium text-amber-100">
              {ci.title} · {isDeepVault ? "Deeper Undercastle" : ci.hex_code === "Grey Sea" ? "Grey Sea" : "Castle Blackmarsh"}
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-amber-200">
              {ci.party_gp.toLocaleString("en-US")} gp · {ci.party_xp.toLocaleString("en-US")} XP
            </span>
            <span className="rounded border border-stone-700 bg-stone-950/90 px-2 py-0.5 text-cyan-200">
              Shared Viz: {ci.viz_total}
              {ci.viz_club_member ? " · Viz Club Member" : ""}
            </span>
            {ci.abrams_charter_active && (
              <span
                data-ci-flag="abrams_charter"
                className="rounded border border-sky-400/80 bg-sky-950/90 px-2 py-0.5 text-sky-100"
              >
                Abrams Coaster Chartered
              </span>
            )}
            {ci.royal_seal_recovered && (
              <span
                data-ci-flag="royal_seal"
                className="rounded border border-amber-400/80 bg-amber-950/90 px-2 py-0.5 text-amber-100"
              >
                {ci.royal_seal_verified ? "Royal Seal Verified" : "Grand Kingdom Royal Seal"}
              </span>
            )}
            {ci.deep_vault_wax_key_owned && (
              <span
                data-ci-flag="vault_key"
                className="rounded border border-violet-400/80 bg-violet-950/90 px-2 py-0.5 text-violet-100"
              >
                {ci.deep_vault_unsealed ? "Deep Vaults Unsealed" : "Wax Deep-Vault Key"}
              </span>
            )}
            {ci.antitoxin_armed && (
              <span
                data-ci-buff="antitoxin"
                className="rounded border border-emerald-400/80 bg-emerald-950/85 px-2 py-0.5 text-emerald-100"
              >
                Antitoxin Tonic Armed
              </span>
            )}
            {ci.sun_lens_armed && (
              <span
                data-ci-buff="sun_lens"
                className="rounded border border-yellow-400/80 bg-yellow-950/85 px-2 py-0.5 text-yellow-100"
              >
                Solar-Prism Lantern Armed
              </span>
            )}
            {ci.vault_anchor_armed && (
              <span
                data-ci-buff="vault_anchor"
                className="rounded border border-violet-400/80 bg-violet-950/85 px-2 py-0.5 text-violet-100"
              >
                Vault-Anchor Charm Armed
              </span>
            )}
            {ci.alchemist_tinder_armed && (
              <span
                data-ci-buff="alchemist_tinder"
                className="rounded border border-orange-500/80 bg-orange-950/85 px-2 py-0.5 text-orange-100"
              >
                Alchemical Fire-Flasks Armed
              </span>
            )}
          </div>
          <ArcPortraitsStrip portraits={ci.portraits} />
        </div>

        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Castle Blackmarsh Intrigue scene description"
        >
          <h1 className="font-serif text-2xl text-amber-100">{ci.location_name}</h1>
          <p className="max-w-prose text-sm leading-6 text-stone-200">{ci.description}</p>

          {ci.ending_text && (
            <div
              data-ci-ending
              className="rounded border border-amber-500/60 bg-amber-950/35 p-3 text-xs leading-5 text-amber-100"
            >
              <p className="mb-1 font-semibold uppercase tracking-wide text-amber-200">
                Castle Blackmarsh Civic Accord
              </p>
              <p>{ci.ending_text}</p>
            </div>
          )}

          <ArcMessagesCard ariaLabel="Latest Castle Blackmarsh update" messages={extraMessages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Castle Blackmarsh Intrigue controls"
        >
          <div className="flex flex-wrap gap-2">
            <ArcReturnButton label="← Castle Blackmarsh Harbor" busy={busy} onIntent={onIntent} />
          </div>

          <ArcRoadRemarksSection remarks={roadRemarks} />

          {prepActions.length > 0 && (
            <section aria-label="Tactical preparation" className="space-y-2">
              <h2 className="text-xs uppercase tracking-wide text-emerald-200">Tactical Preparation</h2>
              {prepActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {mainActions.length > 0 && (
            <section aria-label="Quarter and vault actions" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Actions</h2>
              {mainActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {supplyActions.length > 0 && (
            <section aria-label="Establishment supplies and Viz Club" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-cyan-200">Establishment Supplies &amp; Viz Club</h2>
              {supplyActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} compact />
              ))}
            </section>
          )}

          {accordActions.length > 0 && (
            <section aria-label="Governor Tyrilas Civic Accord" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Governor Tyrilas&apos;s Civic Accord</h2>
              {accordActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {ci.travel_legs.length > 0 && (
            <section aria-label="Quarters, Grey Sea and Vault routes" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Quarters, Grey Sea &amp; Deep Vault Routes</h2>
              {ci.travel_legs.map((leg) => (
                <ArcActionRow key={leg.id} action={leg} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}

          {restActions.length > 0 && (
            <section aria-label="Merry Legs Banquet Hall rest" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">Rest</h2>
              {restActions.map((act) => (
                <ArcActionRow key={act.id} action={act} busy={busy} onIntent={onIntent} />
              ))}
            </section>
          )}
        </div>

        <section
          aria-label="Castle Blackmarsh Intrigue dossier"
          className="campaign-map-panel crpg-scroll rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <ArcDossierTabs
            tabs={[
              ["sites", "Sites & Stock"],
              ["factions", "Factions & Lore"],
              ["clocks", "Clocks & Map"],
            ] as const}
            active={tab}
            onSelect={setTab}
          />

          {tab === "sites" && (
            <div className="space-y-2.5 pt-2 text-xs">
              <div className="rounded border border-stone-800 bg-stone-900/70 p-2 space-y-1">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-amber-200">
                  Establishments, Isles &amp; Deep Vaults
                </p>
                <div className="space-y-1 text-[11px] text-stone-300" data-ci-site-ledger>
                  {Object.entries(ci.site_status).map(([k, v]) => (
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
                  Shared Viz, Seals &amp; Field Stock
                </p>
                <p className="text-[11px] text-stone-200">
                  Shared Viz: {ci.viz_total} · Viz Club: {ci.viz_club_member ? "Member" : "Non-Member"}
                </p>
                <p className="text-[11px] text-stone-300">
                  Royal Seal: {ci.royal_seal_verified ? "Verified at Thoth" : ci.royal_seal_recovered ? "Recovered" : "Unfound"} · Wax Vault Key:{" "}
                  {ci.deep_vault_wax_key_owned ? "Owned" : "Unfound"}
                </p>
                {stockEntries.length > 0 ? (
                  <p className="text-[11px] text-stone-300">
                    Stock: {stockEntries.map(([k, v]) => `${k.replaceAll("_", " ")} ×${v}`).join(" · ")}
                  </p>
                ) : (
                  <p className="text-[11px] text-stone-400">
                    No field kits stocked yet (Antitoxin Tonic, Solar-Prism Lantern, Vault-Anchor Charm, Alchemical Fire-Flasks).
                  </p>
                )}
              </div>
            </div>
          )}

          {tab === "factions" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcFactionsList factions={ci.factions} />
              <ArcKnowledgeList heading="Castle Quarters, Grey Sea & Vault Lore" items={ci.knowledge} />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 pt-2 text-xs">
              <ArcClocksList
                heading="Hook-triggered clocks"
                clocks={ci.clocks}
                barClass="bg-amber-500"
              />
              <ArcMapFigure
                src={ci.map_url}
                alt="Castle Blackmarsh Quarters, Grey Sea Isles, and Deeper Undercastle map"
                caption="Castle Blackmarsh Quarters, Outer Grey Sea Isles & Deeper Undercastle"
              />
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
