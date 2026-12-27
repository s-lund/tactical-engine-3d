"use client";

import { useState } from "react";
import type { BordersArcView, CampaignIntent } from "@/lib/campaign";
import {
  advanceSlice2Intent,
  filterBordersClocks,
  filterBordersForces,
  filterHeardKnowledge,
} from "@/lib/regional-launch";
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

export function BordersArcWorkspace({
  borders,
  busy,
  onIntent,
}: {
  borders: BordersArcView;
  busy: boolean;
  onIntent: (intent: CampaignIntent) => void;
}) {
  const [tab, setTab] = useState<"factions" | "clocks" | "camp">("factions");
  const mainActions = borders.actions.filter((a) => a.category !== "camp");
  const campActions = borders.actions.filter((a) => a.category === "camp");
  const heardKnowledge = filterHeardKnowledge(borders.knowledge);
  const visibleClocks = filterBordersClocks(borders.clocks);
  const sigrunForces = filterBordersForces(borders.large_forces);
  const factionName = (id: string) =>
    borders.factions.find((f) => f.faction_id === id)?.name ?? formatLabel(id);
  const subjectLabel = (id: string) =>
    borders.knowledge.find((k) => k.knowledge_id === id)?.summary ?? formatLabel(id);

  return (
    <div className="campaign-scene" data-regional-arc="borders">
      <article className="campaign-scene-card overflow-hidden rounded-xl border border-amber-200/20 bg-[#191712]">
        <div className="campaign-scene-art relative overflow-hidden bg-black">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={borders.scene_url}
            alt={borders.location_name}
            data-arc-scene-art="borders"
            className="h-full w-full object-cover object-center"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#191712] to-transparent" />
          <div className="absolute left-3 top-3 flex flex-wrap gap-2">
            <span className="rounded border border-amber-500/60 bg-stone-950/90 px-2.5 py-1 text-xs font-medium text-amber-200">
              Rangers &amp; Disputed Borders ·{" "}
              {borders.slice === "slice1" ? "Slice 1" : "Slice 2"}
            </span>
            <span className="rounded border border-stone-600 bg-stone-950/85 px-2.5 py-1 text-xs text-stone-200">
              Arc XP {borders.party_xp} · {borders.party_gp} gp
            </span>
          </div>
          <ArcPortraitsStrip portraits={borders.portraits} />
        </div>
        <div
          className="campaign-scene-copy crpg-scroll space-y-3 p-5 pt-2"
          tabIndex={0}
          aria-label="Borders scene description"
        >
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h1 className="font-serif text-2xl text-amber-100">
              {borders.location_name}
            </h1>
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(borders.quests).map(([qid, status]) => (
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
            {borders.description}
          </p>
          <ArcMessagesCard ariaLabel="Latest Borders update" messages={borders.messages} />
        </div>
      </article>

      <aside className="campaign-scene-sidebar">
        <div
          className="campaign-scene-controls crpg-scroll space-y-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3.5"
          aria-label="Borders controls"
        >
          <div className="flex flex-wrap gap-2">
            <ArcReturnButton label="← Castle Blackmarsh" busy={busy} onIntent={onIntent} />
            {borders.can_advance_slice2 && (
              <button
                type="button"
                data-arc-action="hub:advance_slice2"
                disabled={busy}
                className={`${btnBase} ${variantClasses("primary")} flex-1 text-xs`}
                onClick={() => onIntent(advanceSlice2Intent("advance_borders_slice2"))}
              >
                Advance to Slice 2 →
              </button>
            )}
          </div>

          {mainActions.length > 0 && (
            <section aria-label="Site actions" className="space-y-2">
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

          {borders.local_exits.length > 0 && (
            <section aria-label="Local exits" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">
                Local movement
              </h2>
              {borders.local_exits.map((ex) => (
                <ArcActionRow
                  key={ex.id}
                  action={ex}
                  busy={busy}
                  onIntent={onIntent}
                />
              ))}
            </section>
          )}

          {borders.travel_legs.length > 0 && (
            <section aria-label="Regional travel" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">
                Regional travel (K3)
              </h2>
              {borders.travel_legs.map((leg) => (
                <ArcActionRow
                  key={leg.id}
                  action={leg}
                  busy={busy}
                  onIntent={onIntent}
                />
              ))}
            </section>
          )}

          {campActions.length > 0 && (
            <section aria-label="Wilderness camp" className="space-y-2 border-t border-stone-800 pt-2.5">
              <h2 className="text-xs uppercase tracking-wide text-amber-200">
                Wilderness camp rest
              </h2>
              {campActions.map((act) => (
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
          aria-label="Frontier ledger"
          className="campaign-map-panel crpg-scroll rounded-lg border border-stone-700 bg-stone-950/90 p-3"
        >
          <ArcDossierTabs
            tabs={[
              ["factions", "K1 Factions"],
              ["clocks", "K3 Clocks & Signals"],
              ["camp", "Camp & Map"],
            ] as const}
            active={tab}
            onSelect={setTab}
          />

          {tab === "factions" && (
            <div className="space-y-3 text-xs">
              <ArcFactionsList factions={borders.factions} showPriceMultiplier />
              {borders.witness_reports.length > 0 && (
                <div className="border-t border-stone-800 pt-2">
                  <h3 className="mb-1 text-[11px] uppercase tracking-wide text-amber-200">
                    Witness reports
                  </h3>
                  {borders.witness_reports.map((r) => (
                    <div
                      key={r.report_id}
                      className="rounded border border-stone-800 bg-stone-900/70 p-2 text-[11px] text-stone-300"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-amber-100">
                          {factionName(r.recipient_faction)}
                        </span>
                        <span className="capitalize text-amber-200">
                          {r.stance.replaceAll("_", " ")}
                        </span>
                      </div>
                      <p className="mt-0.5 text-stone-400">
                        {subjectLabel(r.subject_id)}
                      </p>
                    </div>
                  ))}
                </div>
              )}
              <ArcKnowledgeList
                heading="Knowledge & rumors"
                items={heardKnowledge}
              />
            </div>
          )}

          {tab === "clocks" && (
            <div className="space-y-3 text-xs">
              <ArcClocksList heading="Away-time clocks" clocks={visibleClocks} />

              <div className="space-y-1.5 border-t border-stone-800 pt-2">
                <h3 className="text-[11px] uppercase tracking-wide text-amber-200">
                  Signal towers (0912)
                </h3>
                {borders.signals.map((s) => (
                  <div
                    key={s.signal_id}
                    className="rounded border border-stone-800 bg-stone-900/70 p-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-amber-100">
                        Hex {s.origin_hex} Beacon
                      </span>
                      <span className="capitalize text-amber-200">{s.status}</span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-stone-400">
                      Relays: {s.relay_destinations.join(", ")}
                      {s.arrived_destinations.length
                        ? ` · Arrived: ${s.arrived_destinations.join(", ")}`
                        : ""}
                    </p>
                  </div>
                ))}
              </div>

              {sigrunForces.length > 0 && (
                <div className="space-y-1.5 border-t border-stone-800 pt-2">
                  <h3 className="text-[11px] uppercase tracking-wide text-amber-200">
                    0107 Sigrun&apos;s March (3-Stage Skirmish)
                  </h3>
                  {sigrunForces.map((f) => (
                    <div
                      key={f.force_id}
                      className="rounded border border-stone-800 bg-stone-900/70 p-2"
                    >
                      <p className="font-medium text-amber-100">
                        {f.nominal_force_size} brigands ·{" "}
                        {f.resolved
                          ? `Resolved (${f.outcome ?? "broken"})`
                          : `${f.completed_stages.length}/3 stages complete`}
                      </p>
                      <p className="mt-0.5 text-[11px] text-stone-400">
                        Morale disruption: {f.morale_disruption}
                        {f.signal_warned ? " · Signal warned" : ""}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {tab === "camp" && (
            <div className="space-y-3 text-xs">
              <div className="rounded border border-stone-800 bg-stone-900/70 p-2.5">
                <p className="font-medium text-amber-100">
                  Provisions: {borders.camp.rations_days}d rations ·{" "}
                  {borders.camp.water_days}d water
                </p>
                <div className="mt-1.5 flex flex-wrap gap-1">
                  {borders.camp.tiny_hut_active && (
                    <span className="rounded border border-emerald-600/60 bg-emerald-950/60 px-1.5 py-0.5 text-[11px] text-emerald-200">
                      Tiny Hut
                    </span>
                  )}
                  {borders.camp.rope_trick_active && (
                    <span className="rounded border border-emerald-600/60 bg-emerald-950/60 px-1.5 py-0.5 text-[11px] text-emerald-200">
                      Rope Trick
                    </span>
                  )}
                  {borders.camp.alarm_active && (
                    <span className="rounded border border-amber-600/60 bg-amber-950/60 px-1.5 py-0.5 text-[11px] text-amber-200">
                      Alarm ({borders.camp.alarm_mode ?? "audible"})
                    </span>
                  )}
                  {borders.camp.goodberries_available > 0 && (
                    <span className="rounded border border-lime-600/60 bg-lime-950/60 px-1.5 py-0.5 text-[11px] text-lime-200">
                      Goodberry ×{borders.camp.goodberries_available}
                    </span>
                  )}
                  {borders.camp.create_food_active && (
                    <span className="rounded border border-sky-600/60 bg-sky-950/60 px-1.5 py-0.5 text-[11px] text-sky-200">
                      Create Food &amp; Water
                    </span>
                  )}
                  {!borders.camp.tiny_hut_active &&
                    !borders.camp.rope_trick_active &&
                    !borders.camp.alarm_active &&
                    borders.camp.goodberries_available === 0 &&
                    !borders.camp.create_food_active && (
                      <span className="text-[11px] text-stone-400">
                        No SRD 5.2 camp spells active (standard watch).
                      </span>
                    )}
                </div>
                {borders.camp.last_camp_note && (
                  <p className="mt-1.5 text-[11px] text-stone-300">
                    {borders.camp.last_camp_note}
                  </p>
                )}
              </div>
              <ArcMapFigure
                src={borders.map_url}
                alt="Blackmarsh Disputed Borders Regional Map"
                caption="Blackmarsh Disputed Borders (0407 · 0702 · 0912 · 1113 · 0309 · 0107 · 1316)"
              />
            </div>
          )}
        </section>
      </aside>
    </div>
  );
}
