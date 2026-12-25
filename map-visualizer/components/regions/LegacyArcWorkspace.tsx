"use client";

import { useState } from "react";
import type { CampaignIntent, LegacyArcView } from "@/lib/campaign";
import {
  ArcActionRow,
  ArcDossierTabs,
  ArcMapFigure,
  ArcMessagesCard,
  ArcPortraitsStrip,
  ArcReturnButton,
  formatLabel,
} from "./shared";

export function LegacyArcWorkspace({
  legacy,
  busy,
  onIntent,
}: {
  legacy: LegacyArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"shutters" | "scrolls" | "map">("shutters");

  return (
    <div className="campaign-scene" data-regional-arc="legacy">
      <article className="campaign-scene-card overflow-hidden rounded-xl border border-amber-200/20 bg-[#191712]">
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={legacy.scene_url}
            alt={legacy.location_name}
            data-arc-scene-art="legacy"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#191712] to-transparent" />
          <div className="absolute left-3 top-3 flex flex-wrap gap-2">
            <span className="rounded border border-amber-500/60 bg-stone-950/90 px-2.5 py-1 text-xs font-medium text-amber-200">
              Atacyl&apos;s Legacy · Slice 1 (0918 / 1214)
            </span>
            <span className="rounded border border-stone-600 bg-stone-950/85 px-2.5 py-1 text-xs text-stone-200">
              Rumor 13: {legacy.rumor13_status.replaceAll("_", " ")}
            </span>
            {legacy.coven_ward_boon && (
              <span className="rounded border border-emerald-500/60 bg-emerald-950/90 px-2.5 py-1 text-xs text-emerald-200">
                {legacy.coven_ward_consumed
                  ? "Coven Ward Used"
                  : legacy.active_ward_encounter
                    ? "Coven Ward Active"
                    : "Coven Marsh-Ward Ready"}
              </span>
            )}
          </div>
          <ArcPortraitsStrip portraits={legacy.portraits} />
        </div>
        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Legacy scene description"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h1 className="font-serif text-2xl text-amber-100">
              {legacy.location_name}
            </h1>
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(legacy.quests).map(([qid, status]) => (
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
            {legacy.description}
          </p>
          <ArcMessagesCard ariaLabel="Latest Legacy update" messages={legacy.messages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Legacy controls"
        >
          <ArcReturnButton
            label="← Return to Castle Blackmarsh Hub"
            busy={busy}
            onIntent={onIntent}
            className="w-full text-xs"
          />

          {legacy.restoration_needed_heroes.length > 0 && (
            <div className="rounded border border-violet-700/80 bg-violet-950/40 p-2.5 text-xs text-violet-100">
              <p className="font-semibold">Life Drain Max-HP Loss Active</p>
              <p className="mt-0.5 text-violet-200/90">
                {legacy.restoration_needed_heroes
                  .map((h) => `${h.name} (-${h.hp_max_reduction} Max HP)`)
                  .join(", ")}{" "}
                — restore at Temple of Thor (120 gp), Coven Shrine (60 gp), or
                Scholar&apos;s Inn Long Rest.
              </p>
            </div>
          )}

          {legacy.actions.length > 0 && (
            <section aria-label="Legacy actions" className="space-y-2">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">
                Actions
              </h2>
              {legacy.actions.map((act) => (
                <ArcActionRow
                  key={act.id}
                  action={act}
                  busy={busy}
                  onIntent={onIntent}
                />
              ))}
            </section>
          )}

          {legacy.local_exits.length > 0 && (
            <section aria-label="Legacy travel" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">
                Travel routes
              </h2>
              {legacy.local_exits.map((ex) => (
                <ArcActionRow
                  key={ex.id}
                  action={ex}
                  busy={busy}
                  onIntent={onIntent}
                />
              ))}
            </section>
          )}
        </div>

        <section
          aria-label="Conclave dossier"
          className="campaign-map-panel crpg-scroll rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <ArcDossierTabs
            tabs={[
              ["shutters", "Sun-Shutters & Ward"],
              ["scrolls", "Temple Scrolls"],
              ["map", "Conclave Map"],
            ] as const}
            active={tab}
            onSelect={setTab}
          />

          {tab === "shutters" && (
            <div className="space-y-2.5 text-xs">
              <h3 className="text-[11px] uppercase tracking-wide text-amber-200">
                0918 Skylight Sun-Shutters
              </h3>
              {legacy.shutters.map((sh) => (
                <div
                  key={sh.shutter_id}
                  className="rounded border border-stone-800 bg-stone-900/70 p-2"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="capitalize font-medium text-amber-100">
                      {formatLabel(sh.location)}
                    </span>
                    <span
                      className={
                        sh.opened ? "text-amber-300 font-semibold" : "text-stone-400"
                      }
                    >
                      {sh.opened ? "Open (Sunlight Active)" : `Closed · DC ${sh.dc}`}
                    </span>
                  </div>
                  {sh.heroes_on_cooldown.length > 0 && (
                    <p className="mt-1 text-[11px] text-orange-300">
                      Short-Rest cooldown: {sh.heroes_on_cooldown.join(", ")}
                    </p>
                  )}
                </div>
              ))}
              <div className="rounded border border-stone-800 bg-stone-900/70 p-2">
                <p className="font-medium text-amber-100">
                  1214 Coven Marsh-Ward Charm
                </p>
                <p className="mt-0.5 text-[11px] text-stone-300">
                  {!legacy.coven_ward_boon
                    ? "Parley with Elder Maren Vael at 1214 Coven Shrine to earn a one-encounter Aura of Life ward."
                    : legacy.coven_ward_consumed
                      ? "Consumed in sanctified battle."
                      : legacy.active_ward_encounter
                        ? `Active for ${formatLabel(legacy.active_ward_encounter)}.`
                        : "Ready to activate before any 0918 undead battle."}
                </p>
              </div>
              <div className="rounded border border-stone-800 bg-stone-900/70 p-2">
                <p className="font-medium text-amber-100">
                  Rumor 13 Epistemic Status
                </p>
                <p className="mt-0.5 text-[11px] text-stone-300 capitalize">
                  {legacy.rumor13_status.replaceAll("_", " ")} (SRD/Blackmarsh canon: strictly false — Sir Autse Darkheart commands 0918 alone).
                </p>
              </div>
            </div>
          )}

          {tab === "scrolls" && (
            <div className="space-y-2 text-xs">
              <p className="text-[11px] text-stone-400">
                SRD 5.2 Spell Scrolls require the spell on the caster&apos;s class list (or a DC 10 + spell level ability check).
              </p>
              {legacy.scroll_shop.map((sc) => (
                <div
                  key={sc.spell_id}
                  className="rounded border border-stone-800 bg-stone-900/70 p-2"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium text-amber-100">{sc.label}</span>
                    <span className="text-amber-200">
                      {sc.price_gp} gp · {sc.stock} in stock
                    </span>
                  </div>
                  <p className="mt-0.5 text-[11px] text-stone-400">
                    {sc.eligible_heroes.length > 0
                      ? `Legal casters: ${sc.eligible_heroes.join(", ")}`
                      : "No party caster currently has this spell on their SRD 5.2 list."}
                  </p>
                </div>
              ))}
            </div>
          )}

          {tab === "map" && (
            <div className="space-y-3 text-xs">
              <ArcMapFigure
                src={legacy.map_url}
                alt="Atacyl's Legacy 0918 Conclave & 1214 Coven Map"
                caption="0918 Bluff Conclave & 1214 Coven Marsh Sanctuary"
              />
              <div className="space-y-1">
                <h3 className="text-[11px] uppercase tracking-wide text-amber-200">
                  Encounters
                </h3>
                {Object.entries(legacy.encounters).map(([eid, status]) => (
                  <p key={eid} className="capitalize text-[11px] text-stone-300">
                    {status === "resolved" ? "✓" : "○"} {formatLabel(eid)} — {status}
                  </p>
                ))}
              </div>
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
