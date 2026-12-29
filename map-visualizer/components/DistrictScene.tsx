"use client";

import { useState, type ReactNode } from "react";
import { SiteMap } from "@/components/SiteMap";
import type { DistrictPresentation } from "@/lib/district-presentation";
import type { RoadRemarkView } from "@/lib/generated-api";
export type { DistrictPresentation } from "@/lib/district-presentation";

/** Render one backend projection. Local state selects a map, never a destination. */
export function DistrictScene({ data, busy, onTravel, controls, desktop = false, roadRemarks = [] }: {
  data: DistrictPresentation; busy: boolean; onTravel: (id: string) => void; controls?: ReactNode; desktop?: boolean; roadRemarks?: RoadRemarkView[];
}) {
  const currentMap = data.maps.findLast((map) => map.nodes.some((node) => node.current));
  const [mapId, setMapId] = useState(currentMap?.id ?? data.maps[0]?.id);
  const map = data.maps.find((row) => row.id === mapId) ?? currentMap;
  const portraitEntries: [string, string, string][] = Object.entries(data.scene.portraits).map(([actor, url]) => [
    actor,
    url,
    data.scene.portrait_names[actor] ?? actor,
  ]);
  const seenPortraitNames = new Set(portraitEntries.map(([, , label]) => label));
  if (data.view.location === "loc.bm.harbor") {
    for (const r of roadRemarks) {
      if (r.speaker_name && r.portrait_url && !seenPortraitNames.has(r.speaker_name)) {
        seenPortraitNames.add(r.speaker_name);
        portraitEntries.push([r.speaker ?? r.id, r.portrait_url, r.speaker_name]);
      }
    }
  }
  return <div className={desktop ? "campaign-scene" : "grid items-start gap-6 lg:grid-cols-[minmax(0,1.35fr)_minmax(300px,0.8fr)]"}>
    <article className={`${desktop ? "campaign-scene-card " : ""}overflow-hidden rounded-xl border border-amber-200/20 bg-[#191712]`}>
      <div role="img" aria-label={data.view.name.text} data-district-background=""
        className={`${desktop ? "campaign-scene-art" : "aspect-[3/2]"} relative bg-black bg-cover bg-center`}
        style={data.scene.background_url ? { backgroundImage: `url('${data.scene.background_url}')` } : undefined}>
        <div className="absolute inset-x-0 bottom-0 h-24 bg-gradient-to-t from-[#191712] to-transparent" />
        <div className="absolute bottom-3 left-5 flex gap-3">
          {portraitEntries.map(([actor, url, caption]) => <figure key={actor} className="w-20">
            <div role="img" aria-label={caption}
              data-actor-portrait={actor} className="aspect-[3/4] rounded border border-amber-100/40 bg-cover bg-center shadow-lg"
              style={{ backgroundImage: `url('${url}')` }} />
            <figcaption className="mt-1 rounded bg-stone-950/90 px-1 text-center text-xs text-amber-100">{caption}</figcaption>
          </figure>)}
        </div>
      </div>
      <div className={`${desktop ? "campaign-scene-copy " : ""}space-y-4 p-6 pt-2`} tabIndex={desktop ? 0 : undefined} aria-label="Scene description">
        <h1 className="font-serif text-3xl text-amber-100">{data.view.name.text}</h1>
        <p className="max-w-prose text-base leading-7 text-stone-200">{data.view.description.text}</p>
        {data.view.paragraphs.map((row) => <p key={row.id} className="max-w-prose text-sm leading-6 text-stone-300">{row.text}</p>)}
      </div>
    </article>
    <aside className={desktop ? "campaign-scene-sidebar" : "min-w-0 space-y-3"}>
      <div className={desktop ? "campaign-scene-controls crpg-scroll" : undefined}>{controls}</div>
      <div className={desktop ? "campaign-map-panel crpg-scroll" : "space-y-3"}>
      <div className="flex flex-wrap gap-2">
        {data.maps.map((row) => <button key={row.id} type="button" onClick={() => setMapId(row.id)}
          aria-pressed={map?.id === row.id}
          className={`rounded border px-3 py-2 text-xs ${map?.id === row.id ? "border-amber-200 text-amber-100" : "border-stone-600 text-stone-300"}`}>{row.title}</button>)}
      </div>
      {map && <SiteMap key={map.id} map={map} busy={busy} onTravel={onTravel} fit={desktop} />}
      </div>
    </aside>
  </div>;
}
