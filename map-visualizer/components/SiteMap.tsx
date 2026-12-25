"use client";

import { useEffect, useRef, useState } from "react";
import { locationArtUrl } from "@/lib/assets";
import type { SiteMapView } from "@/lib/types";

const SITE_ART: Record<string, string> = Object.fromEntries(
  ["mill", "village", "cemetery", "mine"].map((key) => [key, `/assets/site-maps/${key}.png`]),
);
const SITE_EXTERIOR: Record<string, string> = Object.fromEntries(
  ["mill", "village", "cemetery", "mine"].map((key) => [key,
    `/assets/site-maps/${key}${key === "village" ? "" : "-exterior"}.png`]),
);
interface SiteMapProps { map: SiteMapView; busy: boolean; onTravel: (actionId: string) => void; fit?: boolean; }

/** Paint backend locations, progress and travel permissions; never compute routes here. */
export function SiteMap({ map, busy, onTravel, fit = false }: SiteMapProps) {
  const [hovered, setHovered] = useState<string | null>(null);
  const [expanded, setExpanded] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const expandButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (expanded) dialog.current?.showModal();
    else if (dialog.current?.open) {
      dialog.current.close();
      expandButton.current?.focus();
    }
  }, [expanded]);
  const selected = map.nodes.find((node) => node.id === hovered)
    ?? map.nodes.find((node) => node.current) ?? map.nodes[0];
  const byId = Object.fromEntries(map.nodes.map((node) => [node.id, node]));
  const background = SITE_ART[map.art];
  const exterior = map.art_url ?? SITE_EXTERIOR[map.art];
  const content = <>
    <div className="flex items-center justify-between gap-2 px-3 py-2">
      <div><h2 className="font-serif text-sm tracking-wide text-amber-100">{map.title}</h2>
        <p className="text-[10px] text-stone-400">{map.perspective}</p></div>
      <button ref={expandButton} type="button" onClick={() => setExpanded(!expanded)}
        className="rounded border border-stone-600 px-2 py-1 text-xs text-stone-200 hover:border-amber-300 focus-visible:outline-2 focus-visible:outline-amber-300"
        aria-label={expanded ? "Close expanded site map" : "Expand site map"}>{expanded ? "Close" : "Expand"}</button>
    </div>
    <div className={fit || expanded ? "site-map-fit" : undefined}>
    <div className="relative isolate w-full overflow-hidden border-y border-amber-200/20"
      style={{ aspectRatio: map.aspect_ratio ?? 1.5, ...((fit || expanded) ? { width: `min(100cqw, ${(map.aspect_ratio ?? 1.5) * 100}cqh)` } : {}) }} aria-label="Site map">
      {exterior && <div className="absolute inset-0" style={{ backgroundImage: `url('${exterior}')`, backgroundSize: "100% 100%" }} />}
      {background && map.reveals.map((region, index) => <div key={index}
        data-map-reveal="" className="pointer-events-none absolute inset-0"
        style={{ backgroundImage: `url('${background}')`, backgroundSize: "100% 100%",
          clipPath: `inset(${region.y}% ${100 - region.x - region.width}% ${100 - region.y - region.height}% ${region.x}% round 8px)` }} />)}
      <div className="absolute inset-0 bg-black/20" />
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 h-full w-full" aria-hidden="true">
        {map.edges.map((edge) => {
          const a = byId[edge.a], b = byId[edge.b];
          if (!a || !b) return null;
          const active = selected?.id === a.id || selected?.id === b.id;
          const points = [[a.x, a.y], ...edge.via, [b.x, b.y]].map((point) => point.join(",")).join(" ");
          return <g key={`${edge.a}-${edge.b}`}>
            <polyline points={points} fill="none" stroke="#17130e" strokeWidth={map.art_url ? 0.6 : 1.5} />
            <polyline points={points} fill="none"
              stroke={edge.blocked ? "#e49c67" : active ? "#f8d993" : "#d3c3a0"}
              strokeWidth={map.art_url ? 0.2 : 0.5} strokeDasharray={edge.blocked ? "1.5 1.5" : undefined} />
            {!map.art_url && edge.via.map(([x, y]) => <rect key={`${x}-${y}`} x={x - 1.5} y={y - 2} width={3} height={4} rx={0.7} fill="#211a10" stroke="#f8d993" strokeWidth={0.4} />)}
          </g>;
        })}
      </svg>
      {map.nodes.map((node) => {
        const active = selected?.id === node.id;
        const art = node.image_url ?? (node.mapped && map.art === "mill" ? locationArtUrl(node.art) : null);
        const thumbnail = node.art_source === "interior" ? background : exterior;
        return <button key={node.id} type="button"
          aria-label={`${node.name} — ${node.current ? "current location, " : ""}${node.cleared ? "cleared" : node.visited ? "visited" : "known"}, ${node.level}`}
          aria-current={node.current ? "location" : undefined} aria-disabled={busy || !node.travel_action}
          onMouseEnter={() => setHovered(node.id)} onMouseLeave={() => setHovered(null)}
          onFocus={() => setHovered(node.id)} onBlur={() => setHovered(null)}
          onClick={() => { if (!busy && node.travel_action) { onTravel(node.travel_action); setExpanded(false); } }}
          className="absolute -translate-x-1/2 -translate-y-1/2 rounded-lg border-2 bg-stone-900 shadow-[0_3px_10px_#000c] transition-[border-color,box-shadow] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-amber-200"
          style={{ left: `${node.x}%`, top: `${node.y}%`, width: map.marker_size ? `${map.marker_size}%` : expanded ? "11%" : "14%", minWidth: map.marker_size ? fit && !expanded ? 18 : 28 : 44, aspectRatio: "1.15",
            borderColor: node.current ? "#fbbf24" : active ? "#fef3c7" : node.cleared ? "#8da995" : "#a8997d",
            boxShadow: active ? "0 0 0 3px #fbbf243d, 0 3px 12px #000" : undefined,
            cursor: node.travel_action && !busy ? "pointer" : "default" }}>
          {node.art_source === "unknown" ? <span className="absolute inset-0 rounded-md bg-black bg-cover bg-center" data-unexplored-marker=""
            style={{ backgroundImage: "url('/assets/site-maps/unexplored-hollow.png')" }} /> : <span className="absolute inset-0 rounded-md bg-cover bg-center brightness-125"
            style={{ backgroundImage: `url('${art ?? thumbnail}')`,
              backgroundSize: art ? "cover" : `${10000 / node.art_width}% ${10000 / node.art_height}%`,
              backgroundPosition: art ? "center" : `${100 * (node.art_x - node.art_width / 2) / (100 - node.art_width)}% ${100 * (node.art_y - node.art_height / 2) / (100 - node.art_height)}%` }} />}
          {node.level !== "Ground" && node.level !== "Interior unknown" && <span className="absolute -top-2 left-0 rounded bg-stone-950/95 px-1 text-[9px] leading-3 text-amber-100">
            {node.level === "Upper floor" || node.level === "Visible upper storey" || node.level === "Above the drift" ? "↑" : node.level === "Lower floor" || node.level === "Below ground" || node.level === "Deep workings" ? "↓" : "↔"}
          </span>}
          {node.visited && <span className={`absolute -bottom-1.5 -right-1.5 flex h-4 w-4 items-center justify-center rounded-full border border-stone-800 text-[11px] ${node.cleared ? "bg-emerald-200 text-emerald-950" : "bg-stone-200 text-stone-900"}`} aria-hidden="true">{node.cleared ? "✓" : "●"}</span>}
        </button>;
      })}
    </div></div>
    <div className="px-3 py-2" aria-live="polite" aria-atomic="true">
      <div className="flex items-baseline justify-between gap-2">
        <span className="font-serif text-sm text-amber-200">{selected?.name}</span>
        <span className="text-[10px] text-stone-300">{selected?.level}</span>
      </div>
      <p className="mt-1 min-h-7 text-[11px] leading-[14px] text-stone-300">
        {selected?.current ? "You are here" : selected?.travel_action ? busy ? "Travel unavailable" : "Click to travel" : selected?.travel_reason}
        {selected?.cleared ? " · Cleared" : selected?.visited ? " · Visited" : selected?.mapped ? " · Layout known" : " · Known"}
        {selected?.water && selected.water !== "none" ? ` · ${selected.water}-deep water` : ""}
      </p>
      <div className="flex flex-wrap gap-x-3 gap-y-1 border-t border-stone-700/70 pt-1.5 text-[9px] text-stone-400"
        title="Cleared means visited with its encounter resolved. Loot and conversations may remain.">
        <span>◇ Known</span><span>● Visited</span><span className="text-emerald-200/80">✓ Cleared</span><span>┄ Blocked passage</span>
      </div>
    </div>
  </>;
  return <>
    <section className={`${fit ? "site-map-bounded " : "shrink-0 "}overflow-hidden rounded-lg border border-amber-200/25 bg-[#171510]/95`} aria-label="Illustrated site map">
      {!expanded && content}
    </section>
    <dialog ref={dialog} onCancel={(event) => { event.preventDefault(); setExpanded(false); }}
      className="site-map-expanded fixed inset-0 m-auto h-[90dvh] max-h-[95dvh] w-[min(1200px,94vw)] rounded-xl border border-amber-200/40 bg-[#171510] p-0 text-stone-100 shadow-2xl backdrop:bg-black/75"
      aria-label={`${map.title} expanded map`}>{expanded && content}</dialog>
  </>;
}
