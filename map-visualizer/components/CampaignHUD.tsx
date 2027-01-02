"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { BarterModal } from "./BarterModal";
import { DistrictScene } from "./DistrictScene";
import { CharacterPortrait } from "./CharacterPortrait";
import { HitPointMaximumLoss } from "./HitPointMaximumLoss";
import { ItemGrid, type GridTileEntry } from "./ItemGrid";
import { ItemTooltip, type ItemCardData } from "./ItemTooltip";
import { LevelUpPanel } from "./LevelUpPanel";
import { SpellChoicesPanel } from "./SpellChoicesPanel";
import {
  BordersArcWorkspace,
  DragonMountainArcWorkspace,
  LegacyArcWorkspace,
  OstrobardArcWorkspace,
  RavenArcWorkspace,
  SmokingBayArcWorkspace,
  VasanArcWorkspace,
  WesternWildsArcWorkspace,
  SouthernFrontierArcWorkspace,
  GreywoodsShireArcWorkspace,
  NortheastWildsArcWorkspace,
  CastleIntrigueArcWorkspace,
  RegionalArcsLauncher,
  RegionalHubHooksSection,
} from "./regions";
import { describeHealingServiceCost, type CampaignView, type CampaignIntent, type HealingCostKind } from "@/lib/campaign";
import { iconForAbility, itemIconUrl, knownAbilityIcon } from "@/lib/assets";
import { useModalDialog } from "@/lib/useModalDialog";

const button = "rounded border border-stone-600 bg-stone-900 px-3 py-2 text-left text-sm text-stone-100 hover:border-amber-300 focus-visible:outline-2 focus-visible:outline-amber-200 disabled:opacity-40";
const box = "rounded-lg border border-stone-700 bg-stone-950/90 p-4";
const label = (value: string) => value.replaceAll("_", " ");
// Item ids name SRD equipment ("potion_of_healing" → "Potion of Healing").
const itemName = (id: string) => id.split("_").map((word, index) =>
  index > 0 && ["of", "and", "the"].includes(word) ? word : word.charAt(0).toUpperCase() + word.slice(1)).join(" ");
const quality = (value?: "dax" | null) => value === "dax" ? " · Dax quality" : "";
// Reviewed labels end in an ellipsis only when a confirmation follows. A
// conditional warning (e.g. noise) may be absent, so the quiet path drops it.
const actionLabel = (row: { label: { text: string }; confirmation: unknown }) =>
  row.confirmation ? row.label.text : row.label.text.replace(/\s*…$/, "");

// Supplemental interface guidance for the two published Life Drain warnings.
// See docs/writing/blackmarsh-life-drain-guidance.md and NOTICE.
const lifeDrainGuidance: Readonly<Partial<Record<string, string>>> = {
  "bmu2.warning.attack_ring": "A hero dies if their maximum HP reaches 0. Keep the specters out of reach or use Turn Undead to interrupt them.",
  "bmu2.warning.attack_castellan": "Thale’s Life Drain requires a Constitution save. Stay out of his melee reach to avoid it. A hero dies if their maximum HP reaches 0.",
};

function ConfirmAction({ text, detail, busy, onConfirm, onClose }: {
  text: string; detail?: string; busy: boolean; onConfirm: () => void; onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useModalDialog(dialog);
  return <dialog ref={dialog} aria-label="Confirm action" onCancel={event => { event.preventDefault(); if (!busy) onClose(); }}
    className="fixed inset-0 m-auto max-w-md rounded-xl border border-amber-600 bg-stone-950 p-6 text-stone-100 backdrop:bg-black/75">
    <p className="mb-5 leading-6">{text}</p>
    {detail && <p className="mb-5 text-sm leading-5 text-amber-200">{detail}</p>}
    <div className="flex gap-3"><button className={button} disabled={busy} onClick={onConfirm}>Confirm</button>
      <button className={button} disabled={busy} onClick={onClose}>Cancel</button></div>
  </dialog>;
}

function BargeArrivalModal({ title, text, artUrl, onClose }: {
  title: string; text: string; artUrl: string; onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useModalDialog(dialog);
  return <dialog ref={dialog} aria-label={title} onCancel={event => { event.preventDefault(); onClose(); }}
    className="fixed inset-0 m-auto max-w-2xl rounded-xl border border-amber-500/70 bg-[#171510] p-6 text-stone-100 shadow-2xl backdrop:bg-black/80">
    <h2 className="mb-3 font-serif text-2xl text-amber-100">{title}</h2>
    {/* eslint-disable-next-line @next/next/no-img-element */}
    {artUrl && <img src={artUrl} alt={title} className="mb-4 aspect-[3/2] w-full rounded-lg border border-stone-700 object-cover" />}
    <p className="mb-5 text-sm leading-6 text-stone-200">{text}</p>
    <div className="flex justify-end">
      <button type="button" className={`${button} border-amber-400/70 bg-amber-950/60 text-amber-100`} onClick={onClose}>Step onto the quay</button>
    </div>
  </dialog>;
}

function CampaignPanel({ title, wide = false, children, onClose }: { title: string; wide?: boolean; children: ReactNode; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useModalDialog(dialog);
  return <dialog ref={dialog} aria-label={title} onCancel={event => { event.preventDefault(); onClose(); }}
    className={`campaign-dialog rounded-xl border border-amber-200/30 bg-[#171510] p-0 text-stone-100 shadow-2xl backdrop:bg-black/75 ${wide ? "h-[min(92dvh,780px)] w-[min(96vw,1320px)] max-w-none" : ""}`}>
    <header className="flex shrink-0 items-center justify-between gap-4 border-b border-stone-700 p-4">
      <h2 className="font-serif text-xl text-amber-100">{title}</h2>
      <button className={button} onClick={onClose}>Close</button>
    </header>
    <div className="min-h-0 overflow-y-auto p-4">{children}</div>
  </dialog>;
}

const HEAL_COST_BADGE_STYLE: Record<HealingCostKind, string> = {
  free: "border-emerald-500/50 bg-emerald-950/70 text-emerald-200",
  slot: "border-sky-400/50 bg-sky-950/60 text-sky-200",
  potion: "border-amber-400/50 bg-amber-950/60 text-amber-200",
};

// BM18: every heal row, target list, cost rank and refusal reason is backend-owned; this only groups them by target.
function CampaignHealing({ data, busy, onIntent }: {
  data: CampaignView; busy: boolean; onIntent: (intent: CampaignIntent) => void;
}) {
  const lockedRef = useRef(false);
  useEffect(() => {
    if (!busy) lockedRef.current = false;
  }, [busy, data.revision]);

  const rows = data.services.filter(service => service.intent.type === "heal");
  if (!rows.length) return null;
  const targets = [...new Set(rows.map(row => row.intent.type === "heal" ? row.intent.target : ""))];

  const handleSelect = (intent: CampaignIntent) => {
    if (busy || lockedRef.current) return;
    lockedRef.current = true;
    onIntent(intent);
  };

  return <section className={`${box} mt-4 space-y-3`} aria-label="Healing">
    <div><h3 className="font-semibold">Healing</h3>
      <p className="text-xs text-stone-400">Each heal takes one round and spends only the free cast, listed spell slot or potion shown below. Closing without selecting spends nothing.</p></div>
    {targets.map(target => {
      const member = data.party.find(row => row.unit.id === target);
      const hp = member ? `${member.unit.hp} / ${member.unit.hp_max} HP${member.unit.hp <= 0 ? " · down" : ""}` : "";
      return <div key={target} className="space-y-2 border-t border-stone-700 pt-2">
        <p className="text-sm text-amber-100">{member?.record.name ?? target} · {hp}</p>
        {rows.filter(row => row.intent.type === "heal" && row.intent.target === target).map(row => {
          const icon = iconForAbility(row.icon);
          const cost = describeHealingServiceCost(row, data.party);
          return <div key={row.id} data-testid={`heal-option-${row.id}`}>
            <button
              type="button"
              className={`${button} flex w-full items-center justify-between gap-2`}
              disabled={busy || !row.enabled}
              onClick={() => handleSelect(row.intent)}
            >
              <span className="flex min-w-0 items-center gap-2">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                {icon && <img src={icon} alt="" className="h-8 w-8 shrink-0 rounded border border-stone-700 bg-black" />}
                <span className="min-w-0">
                  <span className="block">{row.label}</span>
                  {cost?.detail && <span className="block text-xs text-stone-400">{cost.detail}</span>}
                </span>
              </span>
              {cost && (
                <span
                  data-testid={`heal-cost-${cost.kind}`}
                  className={`shrink-0 rounded border px-1.5 py-0.5 text-[11px] font-medium ${HEAL_COST_BADGE_STYLE[cost.kind]}`}
                >
                  {cost.badge}
                </span>
              )}
            </button>
            {row.reason && <p className="mt-1 text-xs text-stone-400">{row.reason}</p>}
          </div>;
        })}
      </div>;
    })}
  </section>;
}

const UTILITY_CATEGORY_ORDER: readonly { key: string; title: string }[] = [
  { key: "utility:active", title: "Active spell choices" },
  { key: "utility:divination", title: "Detection & divination" },
  { key: "utility:locks", title: "Locks, traps & manipulation" },
  { key: "utility:survival", title: "Survival, rest & summons" },
  { key: "utility:restoration", title: "Restoration & healing" },
  { key: "utility:buffs", title: "Buffs, wards & social" },
];

function CampaignUtilitySpells({ data, busy, onSelect }: {
  data: CampaignView; busy: boolean;
  onSelect: (service: CampaignView["services"][number]) => void;
}) {
  const rows = data.services.filter(service => service.intent.type === "utility_spell" && service.category !== "light");
  if (!rows.length) {
    return <p className="text-sm text-stone-400">No exploration utility spells or rituals are currently available.</p>;
  }
  const knownKeys = new Set(UTILITY_CATEGORY_ORDER.map(group => group.key));
  const groups = [
    ...UTILITY_CATEGORY_ORDER.map(group => ({
      key: group.key,
      title: group.title,
      items: rows.filter(row => row.category === group.key),
    })),
    {
      key: "utility:other",
      title: "Other utility spells",
      items: rows.filter(row => !row.category || !knownKeys.has(row.category)),
    },
  ].filter(group => group.items.length > 0);
  return <div className="space-y-4">
    {data.view.messages.length > 0 && <section aria-label="Latest spell result" className="rounded border border-amber-800/70 bg-amber-950/30 p-3 space-y-1">
      <h3 className="text-xs uppercase tracking-wide text-amber-200">Just now</h3>
      {data.view.messages.map((row, index) => <p key={`${row.id}:${index}`} className="text-sm leading-5 text-stone-100">{row.text}</p>)}
    </section>}
    <p className="text-xs text-stone-400">
      Cast prepared exploration spells, cantrips, and rituals. Rituals spend extra exploration time instead of a spell slot.
    </p>
    {groups.map(group => <section
      key={group.key}
      className={`${box} space-y-2 ${group.key === "utility:active" ? "border-amber-500/70 bg-amber-950/20" : ""}`}
      aria-label={group.title}
    >
      <h3 className={`text-sm font-semibold ${group.key === "utility:active" ? "text-amber-200" : "text-amber-100"}`}>{group.title}</h3>
      {group.items.map(service => {
        const icon = knownAbilityIcon(service.icon);
        return <div key={service.id}>
          <button className={`${button} flex w-full items-center gap-2`} disabled={busy || !service.enabled} onClick={() => onSelect(service)}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            {icon && <img src={icon} alt="" className="h-8 w-8 shrink-0 rounded border border-stone-700 bg-black" />}
            <span>{service.label}{service.confirmation ? " …" : ""}</span>
          </button>
          {service.reason && <p className="mt-1 text-xs text-stone-400">{service.reason}</p>}
        </div>;
      })}
    </section>)}
  </div>;
}

export function CampaignHUD({ data, busy, error, onIntent, onMenu, onRoomMap }: {
  data: CampaignView; busy: boolean; error: string | null;
  onIntent: (intent: CampaignIntent) => void; onMenu: () => void;
  onRoomMap?: (hero?: string, action?: string) => void;
}) {
  const [panel, setPanel] = useState<"Commissions" | "Supplies & rest" | "Utility spells" | "Equipment & carried items" | "Regional arcs" | "Trade" | null>(null);
  const [hero, setHero] = useState("");
  const [advancing, setAdvancing] = useState<string | null>(null);
  const [confirmation, setConfirmation] = useState<{ text: string; detail?: string; intent: CampaignIntent } | null>(null);
  const [dismissedArrival, setDismissedArrival] = useState<string | null>(null);
  const documentRef = useRef<HTMLElement>(null);
  const arrivalRequest = useRef<string | null>(null);
  useEffect(() => {
    const actor = data.scene.arrival_actor;
    if (!actor) { arrivalRequest.current = null; return; }
    if (busy || error || data.view.pending_check || data.view.mode !== "explore") return;
    const key = `${data.id}:${data.view.revision}:${actor}`;
    if (arrivalRequest.current === key) return;
    arrivalRequest.current = key;
    onIntent({ type: "talk", actor });
  }, [data.id, data.scene.arrival_actor, data.view.revision, data.view.pending_check, data.view.mode, busy, error, onIntent]);
  const openDocument = data.view.document?.id;
  // A newly opened document starts at its first line inside the scrolling column.
  useEffect(() => { if (openDocument) documentRef.current?.scrollIntoView({ block: "start" }); }, [openDocument]);
  const selected = data.eligible_heroes.find(row => row.id === hero)?.id ?? data.eligible_heroes[0]?.id;
  const pending = data.view.pending_check;
  const blocked = busy || !!pending || data.view.mode !== "explore";
  const advance = data.advancement.find(row => row.unit_id === advancing);
  const member = data.party.find(row => row.unit.id === advancing);
  const name = (id: string | null) => data.party.find(row => row.unit.id === id)?.record.name ?? "Party";
  const travel = (route: string) => {
    const exit = data.view.exits.find(row => row.id === route);
    if (exit?.confirmation) setConfirmation({ text: exit.confirmation.text, intent: { type: "travel", route, confirmed: true } });
    else onIntent({ type: "travel", route });
  };
  const site = data.maps.findLast(map => map.nodes.some(node => node.current))?.title;
  const shop = data.merchant ?? data.view.shop;
  const hasTrade = Boolean(shop || (data.available_merchants?.length ?? 0) > 0);
  const utilityServices = data.services.filter(service => service.intent.type === "utility_spell" && service.category !== "light");
  const templeSupplies = data.services.filter(service => service.category === "temple_supply");
  const visibleTempleSupplies = selected
    ? templeSupplies.filter(service => service.intent.type === "temple_supply" && service.intent.hero === selected)
    : templeSupplies;
  const selectService = (service: CampaignView["services"][number]) => {
    if (service.confirmation && service.intent.type === "utility_spell") {
      setConfirmation({
        text: service.confirmation,
        intent: { ...service.intent, confirmed: true },
      });
      return;
    }
    onIntent(service.intent);
  };
  const needsMaximumHpRecovery = data.view.mode === "explore" && data.party.some(({ unit }) =>
    !unit.dead && (unit.hp_max_reduction ?? 0) > 0);
  const execute = (action: CampaignView["view"]["actions"][number]) => {
    if (action.room_map) {
      onRoomMap?.(selected, action.id);
      return;
    }
    const intent: CampaignIntent = { type: "execute", action: action.id,
      ...(action.hero_required ? { hero: selected } : {}) };
    if (action.confirmation) setConfirmation({ text: action.confirmation.text,
      detail: lifeDrainGuidance[action.confirmation.id], intent: { ...intent, confirmed: true } });
    else onIntent(intent);
  };
  const controls = <div className="rounded-lg border border-stone-700 bg-stone-950/90 p-3 space-y-2.5" aria-label="Scene controls">
      {data.view.mode === "defeated" && <section className={`${box} border-red-800`}>
        <h2 className="mb-2 text-lg text-red-200">Expedition defeated</h2>
        <p className="mb-3 text-sm">{data.can_recover ? "Restore the checkpoint from before the encounter. Combat progress will be discarded." : "There is no precombat checkpoint for this defeat."}</p>
        {data.can_recover && <button disabled={busy} className={button} onClick={() => onIntent({ type: "recover" })}>Restore precombat checkpoint</button>}
      </section>}
      {pending && <section aria-label="Optional check resource" className={`${box} border-amber-700`}>
        <h2 className="capitalize text-amber-100">{name(pending.hero)} · {label(pending.kind)}</h2>
        <p className="my-2 text-sm">{pending.total !== null ? `Check total ${pending.total}` : "An optional resource is available"}{pending.dc !== null ? ` · DC ${pending.dc}` : ""}</p>
        <div className="flex gap-2">{pending.options.map(option => <button key={option} disabled={busy} className={button} onClick={() => onIntent({ type: "decide_check", decision: pending.id, option })}>{option === "use" ? "Use resource" : "Skip"}</button>)}
          <button disabled={busy} className={button} onClick={() => onIntent({ type: "cancel" })}>Cancel check</button></div>
      </section>}

    {data.view.messages.length > 0 && <section aria-label="Just now" className="space-y-2 border-b border-stone-700 pb-3">
      <h2 className="text-xs uppercase tracking-wide text-amber-200">Just now</h2>
      {data.view.messages.map((row, index) => <p key={`${row.id}:${index}`} className="text-sm leading-6 text-stone-200">{row.text}</p>)}
    </section>}
    {(data.road_remarks?.length ?? 0) > 0 && <div className="space-y-2 border-b border-stone-700 pb-3">
      {data.road_remarks?.map(remark => <section key={remark.id} aria-label={remark.title} className="rounded border border-amber-700/70 bg-amber-950/25 p-3">
        <h2 className="mb-1.5 text-xs uppercase tracking-wide text-amber-200">{remark.title}</h2>
        <div className="flex items-start gap-2.5">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          {remark.portrait_url && <img src={remark.portrait_url} alt="" className="h-16 w-12 shrink-0 rounded border border-amber-200/30 object-cover" />}
          <p className="text-sm leading-6 text-stone-100">{remark.text}</p>
        </div>
      </section>)}
    </div>}
    {data.view.document && <section ref={documentRef} aria-label="Document" className="rounded border border-amber-900 bg-amber-950/20 p-3">
      <p className="whitespace-pre-line leading-6">{data.view.document.text}</p>
      <button className={`${button} mt-3`} disabled={blocked} onClick={() => onIntent({ type: "close_document" })}>Close document</button>
    </section>}
    {onRoomMap && <button className={button} disabled={blocked || !!openDocument || !!shop}
      onClick={() => onRoomMap(selected)}>Room map</button>}
    {(data.view.actions.some(row => row.hero_required) || data.view.containers.length > 0 || templeSupplies.length > 0) && <label className="block text-sm text-stone-300">Acting hero
      <select aria-label="Acting hero" className="ml-3 max-w-full rounded bg-stone-800 p-2" value={selected ?? ""} disabled={blocked} onChange={event => setHero(event.target.value)}>
        {data.eligible_heroes.map(row => <option key={row.id} value={row.id}>{row.name}</option>)}
      </select>
    </label>}
    {(data.view.speakers.length > 0 || data.view.actions.length > 0) && <div className="flex flex-col gap-2">
      {data.view.speakers.map(actor => <button key={actor} className={button} disabled={blocked} onClick={() => onIntent({ type: "talk", actor })}>Talk to {data.scene.speaker_names?.[actor] ?? data.scene.portrait_names[actor] ?? label(actor)}</button>)}
      {data.view.actions.map(action => <button key={action.id} className={button} disabled={blocked || (action.hero_required && !selected) || (action.room_map && !onRoomMap)} onClick={() => execute(action)}>{actionLabel(action)}</button>)}
    </div>}
    {data.view.containers.map(box => <section key={box.id} aria-label={box.name.text} className="space-y-2 border-t border-stone-700 pt-3">
      <h2 className="text-sm text-amber-100">{box.name.text}</h2>
      <p className="text-sm text-stone-300">{[...(box.gp ? [`${box.gp} gp`] : []), ...box.items.map(itemName)].join(", ")}</p>
      <button className={button} disabled={blocked || !selected} onClick={() => selected && onIntent({ type: "collect_container", container: box.id, hero: selected })}>Take the contents — {name(selected ?? null)}</button>
    </section>)}
    {visibleTempleSupplies.length > 0 && <section aria-label="Temple supplies" className="space-y-2 border-t border-stone-700 pt-3">
      <h2 className="text-xs uppercase tracking-wide text-amber-200">Temple supplies</h2>
      {visibleTempleSupplies.map(service => {
        const icon = knownAbilityIcon(service.icon);
        return <div key={service.id}>
          <button className={`${button} flex w-full items-center gap-2`} disabled={blocked || !service.enabled} onClick={() => selectService(service)}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            {icon && <img src={icon} alt="" className="h-7 w-7 shrink-0 rounded border border-stone-700 bg-black" />}
            <span>{service.label}</span>
          </button>
          {service.reason && <p className="mt-1 text-xs text-stone-400">{service.reason}</p>}
        </div>;
      })}
    </section>}
    {hasTrade && <button data-testid="scene-trade-btn" className={`${button} w-full border-amber-500/70 text-amber-100`} disabled={blocked} onClick={() => setPanel("Trade")}>Trade — {shop?.merchant_name ? shop.merchant_name : "buy and sell"}</button>}
    {data.regional_arcs && data.regional_arcs.active_arc === "none" && (
      <RegionalHubHooksSection regional={data.regional_arcs} busy={blocked} onIntent={onIntent} />
    )}
    {data.view.exits.length > 0 && <nav aria-label="Travel" className="space-y-2">
      <h2 className="text-xs uppercase tracking-wide text-amber-200">Travel</h2>
      {data.view.exits.map(exit => <div key={exit.id}>
        <button className={`${button} block w-full`} disabled={blocked || !!exit.blocked_reason} onClick={() => travel(exit.id)}>
          {exit.label.text}{exit.confirmation ? " …" : ""}
        </button>
        {exit.blocked_reason && <p className="mt-1 text-xs text-amber-200/90">{exit.blocked_reason}</p>}
      </div>)}
    </nav>}
  </div>;

  return <main className="campaign-shell bg-[#100f0c] text-stone-100">
      <header className="campaign-header flex flex-wrap items-center justify-between gap-3 border-b border-stone-800 pb-3">
        <div><p className="text-xs uppercase tracking-widest text-amber-200">Blackmarsh{site ? ` · ${site}` : ""}</p>
          <h2 className="mt-1 text-xl">{data.party_name || "Expedition"}</h2>
          <p className="mt-1 text-xs text-stone-400">Day {Math.floor(data.view.elapsed_rounds / 14400) + 1} · {data.view.currency_gp} gp · Progress autosaves</p></div>
        <nav aria-label="Expedition management" className="flex flex-wrap gap-2">
          {(["Commissions", "Supplies & rest", ...(utilityServices.length > 0 ? ["Utility spells" as const] : []), "Equipment & carried items", ...(hasTrade ? ["Trade" as const] : []), ...(data.regional_arcs?.available_arcs.length ? ["Regional arcs" as const] : [])] as const).map(title => <button key={title} data-testid={`nav-${title.toLowerCase().replace(/[^a-z]+/g, "-")}`} className={`${button} ${title === "Trade" ? "border-amber-500/80 text-amber-100" : ""}`} onClick={() => setPanel(title)}>{title}</button>)}
          <button className={button} disabled={busy} onClick={onMenu}>Menu</button>
        </nav>
      </header>
      {data.notice && <p className="campaign-notice text-xs text-stone-400">{data.notice}</p>}
      {error && <p role="alert" className="rounded border border-red-800 bg-red-950 p-3 text-red-100">{error}</p>}
      <div className="campaign-play-area">
      <section aria-label="Expedition party" className="campaign-party">
        {data.party.map(({record, unit, resources}) => <article key={unit.id} className="flex items-start gap-3 rounded-lg border border-stone-700 bg-stone-950/90 p-3">
          <div className="h-20 w-15 shrink-0 overflow-hidden rounded"><CharacterPortrait kind={unit.kind} name={record.name} /></div>
          <div className="min-w-0 text-sm"><h3 className="font-semibold text-amber-100">{record.name}</h3>
            <p className="capitalize text-stone-300">{record.class_id} · Level {record.class_level ?? 1}</p>
            <p>{unit.hp}/{unit.hp_max} HP · {record.xp ?? 0} XP</p>
            <HitPointMaximumLoss reduction={unit.hp_max_reduction} />
            {!!unit.conditions?.length && <p className="capitalize text-amber-200">{unit.conditions.map(label).join(", ")}</p>}
            <details className="mt-1 text-xs text-stone-400"><summary className="cursor-pointer">Resources</summary>
              <dl>{resources?.map(row => <div key={row.label} className="mt-1"><dt className="inline">{row.label}: </dt><dd className="inline">{row.value}</dd></div>)}</dl>
            </details>
            <button className="mt-2 text-xs text-amber-200 underline disabled:opacity-40" disabled={blocked} onClick={() => setAdvancing(unit.id)}>
              {data.advancement.find(row => row.unit_id === unit.id)?.ready ? "Level up / choices" : "Progression"}</button>
          </div>
        </article>)}
      </section>
      {data.regional_arcs?.active_arc === "borders" && data.regional_arcs.borders ? (
        <BordersArcWorkspace borders={data.regional_arcs.borders} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "legacy" && data.regional_arcs.legacy ? (
        <LegacyArcWorkspace legacy={data.regional_arcs.legacy} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "raven" && data.regional_arcs.raven ? (
        <RavenArcWorkspace raven={data.regional_arcs.raven} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "vasan" && data.regional_arcs.vasan ? (
        <VasanArcWorkspace vasan={data.regional_arcs.vasan} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "smoking_bay" && data.regional_arcs.smoking_bay ? (
        <SmokingBayArcWorkspace sb={data.regional_arcs.smoking_bay} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "ostrobard" && data.regional_arcs.ostrobard ? (
        <OstrobardArcWorkspace ost={data.regional_arcs.ostrobard} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "dragon_mountain" && data.regional_arcs.dragon_mountain ? (
        <DragonMountainArcWorkspace dm={data.regional_arcs.dragon_mountain} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "western_wilds" && data.regional_arcs.western_wilds ? (
        <WesternWildsArcWorkspace ww={data.regional_arcs.western_wilds} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "southern_frontier" && data.regional_arcs.southern_frontier ? (
        <SouthernFrontierArcWorkspace sf={data.regional_arcs.southern_frontier} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "greywoods_shire" && data.regional_arcs.greywoods_shire ? (
        <GreywoodsShireArcWorkspace gw={data.regional_arcs.greywoods_shire} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "northeast_wilds" && data.regional_arcs.northeast_wilds ? (
        <NortheastWildsArcWorkspace nw={data.regional_arcs.northeast_wilds} busy={blocked} onIntent={onIntent} />
      ) : data.regional_arcs?.active_arc === "castle_intrigue" && data.regional_arcs.castle_intrigue ? (
        <CastleIntrigueArcWorkspace ci={data.regional_arcs.castle_intrigue} busy={blocked} onIntent={onIntent} roadRemarks={data.road_remarks ?? []} />
      ) : (
        <DistrictScene key={data.view.location} data={data} busy={blocked} onTravel={travel} controls={controls} desktop roadRemarks={data.road_remarks ?? []} />
      )}

    </div>
    {panel && <CampaignPanel title={panel} wide={panel === "Trade" || panel === "Equipment & carried items"} onClose={() => setPanel(null)}>
      {panel === "Commissions" && <>
        <section className={box} aria-label="Quests">
          {!data.view.quests.length && <p className="text-sm text-stone-400">No commissions accepted.</p>}
          {data.view.quests.map(quest => <article key={quest.id} className="mb-4 border-t border-stone-700 pt-3">
            <h3 className="font-semibold">{quest.title.text}</h3><p className="my-1 text-sm text-stone-300">{quest.objective.text}</p>
            <p className="mb-2 text-xs capitalize text-amber-200">{label(quest.status)}</p>
            <ul className="space-y-1 text-sm">{quest.progress.map(row => <li key={row.id}>{row.done ? "✓" : "○"} {row.text.text}</li>)}</ul>
          </article>)}
        </section>
        {data.view.documents.length > 0 && <section className={`${box} mt-4 space-y-3`} aria-label="Documents">
          <h3 className="font-semibold">Documents</h3>
          {data.view.documents.map(doc => <div key={doc.id} className="border-t border-stone-700 pt-2">
            <p className="line-clamp-2 text-sm text-stone-300">{doc.text.text}</p>
            <button className={`${button} mt-2`} disabled={blocked} onClick={() => { onIntent({ type: "read_document", document: doc.id }); setPanel(null); }}>Read</button>
            {data.services.filter(service => service.intent.type === "study_document" && service.intent.document === doc.id).map(service => <div key={service.id} className="mt-2">
              <button className={button} disabled={busy || !service.enabled} onClick={() => onIntent(service.intent)}>{service.label}</button>
              {service.reason && <p className="mt-1 text-xs text-stone-400">{service.reason}</p>}
            </div>)}
          </div>)}
        </section>}
        {(data.keepsakes?.length ?? 0) > 0 && <section className={`${box} mt-4 space-y-3`} aria-label="Keepsakes">
          <h3 className="font-semibold">Keepsakes</h3>
          {data.keepsakes?.map(k => {
            const icon = itemIconUrl(k.icon_id);
            return <div key={k.id} className="flex items-center gap-3 border-t border-stone-700 pt-2">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              {icon && <img src={icon} alt="" className="h-8 w-8 shrink-0 rounded border border-stone-700 bg-black" />}
              <div>
                <p className="text-sm font-medium text-stone-100">{k.name}</p>
                <p className="text-xs text-stone-400">Keepsake from the road north · no monetary value</p>
              </div>
            </div>;
          })}
        </section>}
      </>}
      {panel === "Supplies & rest" && <>
        <section className={`${box} space-y-3`} aria-label="Party supplies and rest">
          {needsMaximumHpRecovery && <p className="text-sm leading-5 text-violet-200">
            {data.rest.long_rest_gp != null
              ? "Take a Long Rest here to restore surviving heroes’ maximum HP. Healing fills only up to the reduced maximum."
              : "Return to the inn and take a Long Rest to restore surviving heroes’ maximum HP. Healing fills only up to the reduced maximum."}
          </p>}
          {data.services.filter(service => service.intent.type !== "heal" && service.intent.type !== "study_document" && service.category !== "temple_supply" && !(service.intent.type === "utility_spell" && service.category !== "light")).map(service => {
            const icon = service.intent.type === "utility_spell" ? knownAbilityIcon(service.icon) : iconForAbility(service.icon);
            return <div key={service.id}><button className={`${button} flex items-center gap-2`} disabled={busy || !service.enabled} onClick={() => selectService(service)}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            {icon && <img src={icon} alt="" className="h-8 w-8 shrink-0 rounded border border-stone-700 bg-black" />}
            <span>{service.label}{service.intent.type === "rest" && service.intent.kind === "long" ? " · 8 hours" : ""}</span></button>
            {service.intent.type === "rest" && service.intent.kind === "long" && data.rest.wait_rounds > 0 && <p className="mt-1 text-xs text-amber-200">Includes a further {Math.ceil(data.rest.wait_rounds / 10)} minutes of waiting before the rest begins.</p>}
            {service.reason && <p className="mt-1 text-xs text-stone-400">{service.reason}</p>}</div>;
          })}
          {data.sources.map(source => <div key={source.id} className="border-t border-stone-700 pt-2 text-sm">
            <p>{source.name} · {source.weight} lb{source.carrier ? ` · Carried by ${name(source.carrier)}` : " · Available here"}</p>
            {source.carrier && <select aria-label={`Carry ${source.name}`} value="" disabled={blocked} className="mt-2 max-w-full rounded bg-stone-800 p-2" onChange={event => onIntent({ type: "transfer_source", source: source.id, hero: event.target.value })}>
              <option value="">Give to…</option>{data.eligible_heroes.map(row => <option key={row.id} value={row.id}>{row.name}</option>)}
            </select>}
            {source.carrier && <button className={`${button} ml-2`} disabled={blocked} onClick={() => onIntent({ type: "leave_source", source: source.id })}>Return to pickup location</button>}
          </div>)}
          {data.caches.filter(cache => !cache.collected).map(cache => <div key={cache.id}>
            <button disabled={blocked || !cache.can_collect} className={button} onClick={() => onIntent({ type: "collect_cache", cache: cache.id })}>Collect {cache.name}</button>
            {cache.reason && <p className="mt-1 text-xs text-stone-400">{cache.reason}</p>}
          </div>)}
          {data.salvage.map(source => <div key={source.encounter} className="space-y-2 border-t border-stone-700 pt-2"><p className="text-sm text-amber-100">Salvage</p>
            {source.items.map(item => <button key={item.id} className={button} disabled={blocked} onClick={() => onIntent({ type: "collect_salvage", encounter: source.encounter, item: item.id })}>Take {item.name} · {item.qty} available</button>)}
          </div>)}
        </section>
        <CampaignHealing data={data} busy={blocked} onIntent={onIntent} />
      </>}
      {panel === "Utility spells" && <CampaignUtilitySpells data={data} busy={blocked} onSelect={selectService} />}
      {panel === "Equipment & carried items" && <CampaignEquipment data={data} busy={blocked} onIntent={onIntent} />}
      {panel === "Regional arcs" && data.regional_arcs && (
        <RegionalArcsLauncher regional={data.regional_arcs} busy={blocked} onIntent={onIntent} onClose={() => setPanel(null)} />
      )}
      {panel === "Trade" && (shop ? <BarterModal data={data} initialShop={shop} busy={blocked} onIntent={onIntent} /> : <p className="text-sm text-stone-400">There is no one to trade with here.</p>)}
    </CampaignPanel>}
    {data.road_arrival && dismissedArrival !== data.id && (
      <BargeArrivalModal
        title={data.road_arrival.title}
        text={data.road_arrival.text}
        artUrl={data.road_arrival.art_url}
        onClose={() => setDismissedArrival(data.id)}
      />
    )}
    {confirmation && <ConfirmAction text={confirmation.text} detail={confirmation.detail} busy={busy} onClose={() => setConfirmation(null)} onConfirm={() => { onIntent(confirmation.intent); setConfirmation(null); if (confirmation.intent.type === "utility_spell") setPanel(null); }} />}
    {advance && member && <LevelUpPanel key={`${advance.unit_id}:${advance.revision}`} view={advance} kind={member.unit.kind} busy={busy} error={error}
      onClose={() => setAdvancing(null)} onConfirm={(selection, choices) => { onIntent({ type: "level_up", action: { type: "level_up", unit_id: advance.unit_id, target_level: advance.target_level, revision: advance.revision, selection, choices } }); setAdvancing(null); }} />}
    {!(data.road_arrival && dismissedArrival !== data.id) && !advance && data.spell_choices[0] && <SpellChoicesPanel key={`${data.spell_choices[0].unit_id}:${data.spell_choices[0].revision}`} view={data.spell_choices[0]} busy={busy} error={error}
      onConfirm={selection => onIntent({ type: "spell_choices", action: { type: "spell_choices", unit_id: data.spell_choices[0].unit_id, revision: data.spell_choices[0].revision, selection } })} />}
  </main>;
}

function CampaignEquipment({ data, busy, onIntent }: { data: CampaignView; busy: boolean; onIntent: (intent: CampaignIntent) => void }) {
  const [heroId, setHeroId] = useState(data.equipment[0]?.id);
  const [selectedKey, setSelectedKey] = useState<string | null>(null);
  const [hoveredItem, setHoveredItem] = useState<ItemCardData | null>(null);
  const [useTarget, setUseTarget] = useState<string>("");
  const selectedEquipment = data.equipment.find(row => row.id === heroId) ?? data.equipment[0];
  const slots = ["head", "neck", "cloak", "armor", "hands", "belt", "boots", "ring_left", "ring_right"];

  const carriedEntries: GridTileEntry[] = (selectedEquipment?.carried ?? []).map((item, idx) => {
    const key = item.instance_id ? `eq:inst:${item.instance_id}` : `eq:id:${item.id}:${item.quality ?? ""}:${idx}`;
    return {
      key,
      item: {
        id: item.id,
        name: item.name,
        category: item.category,
        slot: item.slot,
        rarity: item.rarity,
        price_gp: item.base_gp,
        sell_gp: item.sell_gp,
        weight_lb: item.weight,
        qty: item.qty,
        quality: item.quality,
        icon_url: item.icon_url,
        description: item.description,
        stats_lines: item.stats_lines,
        magic: item.magic,
        identified: item.identified,
        requires_attunement: item.requires_attunement,
        attuned: item.attuned,
        attune_reason: item.attune_reason,
        charges: item.charges,
        max_charges: item.max_charges,
        equipped: item.equipped,
        acquired_round: item.acquired_round,
        acquired_seq: item.acquired_seq,
        model_status: item.model_status,
      },
    };
  });

  const selectedRowIdx = selectedEquipment
    ? selectedEquipment.carried.findIndex((item, idx) => {
        const key = item.instance_id ? `eq:inst:${item.instance_id}` : `eq:id:${item.id}:${item.quality ?? ""}:${idx}`;
        return key === selectedKey;
      })
    : -1;
  const selectedCarried = selectedRowIdx >= 0 && selectedEquipment ? selectedEquipment.carried[selectedRowIdx] : null;
  const inspectedCard: ItemCardData | null =
    hoveredItem ?? (selectedKey ? carriedEntries.find(e => e.key === selectedKey)?.item ?? null : null);

  const equippedCompare: ItemCardData | null = (() => {
    if (!inspectedCard?.slot || !selectedEquipment) return null;
    const eq = selectedEquipment.equipped;
    let eqId: string | null = null;
    if (inspectedCard.slot === "main_hand" || inspectedCard.slot === "off_hand") {
      eqId = (eq.weapon_sets[eq.active_set]?.[inspectedCard.slot] as string | null) ?? null;
    } else if (inspectedCard.slot === "ring") {
      eqId = (eq.ring_left as string | null) ?? (eq.ring_right as string | null) ?? null;
    } else {
      eqId = (eq[inspectedCard.slot] as string | null) ?? null;
    }
    if (!eqId) return null;
    const found = carriedEntries.find(e => e.item.id === eqId);
    return found?.item ?? null;
  })();

  const identifyCaster = data.party.find(p =>
    (p.unit.granted_abilities?.includes("identify") || p.record.class_id === "wizard" || p.record.class_id === "bard")
    && p.unit.hp > 0 && !p.unit.dead
  )?.unit.id ?? selectedEquipment?.id;

  return <div className="space-y-4" data-testid="equipment-grid-panel">
    <nav aria-label="Equipment hero" className="sticky top-0 z-10 flex flex-wrap gap-2 bg-[#171510] pb-3">
      {data.equipment.map(row => {
        const partyRow = data.party.find(p => p.unit.id === row.id);
        return <button key={row.id} className={`${button} flex items-center gap-2 aria-pressed:border-amber-200 aria-pressed:bg-amber-100/10 aria-pressed:text-amber-100`}
          aria-pressed={selectedEquipment?.id === row.id} onClick={() => { setHeroId(row.id); setSelectedKey(null); setHoveredItem(null); }}>
          {partyRow && <span className="h-7 w-6 shrink-0 overflow-hidden rounded"><CharacterPortrait kind={partyRow.unit.kind} name={row.name} /></span>}
          <span>{row.name}</span>
          <span className="rounded border border-amber-600/60 bg-amber-950/60 px-1.5 py-0.5 text-[10px] text-amber-200">
            ◆ {row.attuned_count ?? 0}/{row.max_attunement_slots ?? 3}
          </span>
        </button>;
      })}
    </nav>

    {selectedEquipment && <div className="grid gap-4 lg:grid-cols-[1.05fr_1fr]">
      {/* Left: Equipped Body & Weapon Slots */}
      <section className="rounded-lg border border-stone-700 bg-stone-950/90 p-3 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-800 pb-2">
          <h3 className="font-serif text-base font-semibold text-amber-100">
            {selectedEquipment.name} · {(Math.round(selectedEquipment.weight * 10) / 10).toFixed(1)} / {selectedEquipment.capacity} lb
          </h3>
          <span className="rounded border border-amber-500/70 bg-amber-950/60 px-2 py-0.5 text-xs text-amber-200" data-testid="attunement-counter">
            Attuned {selectedEquipment.attuned_count ?? 0} / {selectedEquipment.max_attunement_slots ?? 3}
          </span>
        </div>

        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
          {slots.map(slot => <label key={slot} className="text-xs capitalize text-stone-300">{label(slot)}
            <select aria-label={`${selectedEquipment.name} ${label(slot)}`} disabled={busy || !selectedEquipment.can_manage}
              className="mt-1 block w-full rounded border border-stone-700 bg-stone-900 p-1.5 text-xs"
              value={String(selectedEquipment.equipped[slot] ?? "")}
              onChange={event => onIntent({ type: "equip", hero: selectedEquipment.id, slot, item: event.target.value || null })}>
              <option value="">Empty</option>
              {selectedEquipment.options[slot]?.map(option => <option key={option.id} value={option.id}>{option.name}</option>)}
            </select>
          </label>)}
        </div>

        <div className="grid gap-2.5 sm:grid-cols-2">
          {selectedEquipment.equipped.weapon_sets.map((set, index) => <div key={index} className="rounded border border-stone-700 bg-stone-900/50 p-2.5 text-xs">
            <p className="font-semibold text-amber-100">Weapon set {index + 1}{selectedEquipment.equipped.active_set === index ? " · Active" : ""}</p>
            {(["main_hand", "off_hand"] as const).map(hand => <label key={hand} className="mt-2 block capitalize text-stone-300">{label(hand)}
              <select aria-label={`${selectedEquipment.name} set ${index + 1} ${label(hand)}`} disabled={busy || !selectedEquipment.can_manage}
                className="mt-1 block w-full rounded border border-stone-700 bg-stone-900 p-1.5 text-xs" value={set[hand] ?? ""}
                onChange={event => onIntent({ type: "equip", hero: selectedEquipment.id, slot: hand, item: event.target.value || null, preset: index as 0 | 1 })}>
                <option value="">Empty</option>
                {selectedEquipment.options[hand]?.map(option => <option key={option.id} value={option.id}>{option.name}</option>)}
              </select>
            </label>)}
            {selectedEquipment.equipped.active_set !== index && <button className={`${button} mt-2 w-full py-1 text-xs`} disabled={busy || !selectedEquipment.can_switch}
              onClick={() => onIntent({ type: "switch_weapons", hero: selectedEquipment.id, preset: index as 0 | 1 })}>Switch to set {index + 1}</button>}
          </div>)}
        </div>
      </section>

      {/* Right: BG3-Style Carried Icon Grid + Inspector + Magic Item Controls */}
      <section className="rounded-lg border border-stone-700 bg-stone-950/90 p-3 space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="font-serif text-base font-semibold text-amber-100">Carried Pack ({selectedEquipment.carried.length})</h3>
          <span className="text-[11px] text-stone-400">Sort by Weight, Date Found, Price, Rarity</span>
        </div>

        <ItemGrid
          entries={carriedEntries}
          selectedKey={selectedKey}
          includeInventorySorts
          defaultSort="date_found"
          maxGridHeightClass="max-h-[225px]"
          testIdPrefix="equipment-carried-grid"
          emptyText="No carried items match this filter."
          onHover={entry => setHoveredItem(entry?.item ?? null)}
          onSelect={entry => { setSelectedKey(entry.key); setHoveredItem(null); }}
        />

        <div className="min-h-[205px]">
        <ItemTooltip
          item={inspectedCard}
          equippedCompare={equippedCompare}
          actions={selectedCarried && selectedEquipment.can_manage && (!hoveredItem || hoveredItem.id === selectedCarried.id) ? <>
            {/* Equip / Unequip */}
            {selectedCarried.slot && (
              <button
                type="button"
                disabled={busy}
                className="rounded border border-amber-500/80 bg-amber-950/60 px-2.5 py-1 text-xs text-amber-100 hover:bg-amber-900/70 disabled:opacity-40"
                onClick={() => {
                  const targetSlot = selectedCarried.slot === "ring" ? "ring_left" : selectedCarried.slot!;
                  const isWeaponHand = targetSlot === "main_hand" || targetSlot === "off_hand";
                  onIntent({
                    type: "equip",
                    hero: selectedEquipment.id,
                    slot: targetSlot,
                    item: selectedCarried.equipped ? null : selectedCarried.id,
                    ...(isWeaponHand ? { preset: selectedEquipment.equipped.active_set as 0 | 1 } : {}),
                  });
                }}
              >
                {selectedCarried.equipped ? "Unequip" : "Equip"}
              </button>
            )}

            {/* Identify (Spell or Short Rest) */}
            {selectedCarried.identified === false && <>
              {selectedEquipment.can_identify_spell && identifyCaster && (
                <button
                  type="button"
                  data-testid="identify-spell-btn"
                  disabled={busy}
                  className="rounded border border-violet-400 bg-violet-950/70 px-2.5 py-1 text-xs text-violet-100 hover:bg-violet-900/70 disabled:opacity-40"
                  onClick={() => onIntent({
                    type: "identify_item",
                    hero: identifyCaster,
                    owner_hero: selectedEquipment.id,
                    item: selectedCarried.id,
                    instance_id: selectedCarried.instance_id ?? null,
                    method: "spell",
                  })}
                >
                  Identify (Spell)
                </button>
              )}
              <button
                type="button"
                data-testid="identify-rest-btn"
                disabled={busy}
                className="rounded border border-sky-500/80 bg-sky-950/60 px-2.5 py-1 text-xs text-sky-100 hover:bg-sky-900/70 disabled:opacity-40"
                onClick={() => onIntent({
                  type: "identify_item",
                  hero: selectedEquipment.id,
                  owner_hero: selectedEquipment.id,
                  item: selectedCarried.id,
                  instance_id: selectedCarried.instance_id ?? null,
                  method: "short_rest",
                })}
              >
                Identify (Short Rest · 1h)
              </button>
            </>}

            {/* Attune / Unattune */}
            {selectedCarried.requires_attunement && selectedCarried.identified !== false && (
              <button
                type="button"
                data-testid={selectedCarried.attuned ? "unattune-btn" : "attune-btn"}
                disabled={busy || (!selectedCarried.attuned && !selectedCarried.can_attune)}
                className="rounded border border-amber-400 bg-amber-900/60 px-2.5 py-1 text-xs text-amber-100 hover:bg-amber-800/70 disabled:opacity-40"
                onClick={() => onIntent({
                  type: selectedCarried.attuned ? "unattune" : "attune",
                  hero: selectedEquipment.id,
                  item: selectedCarried.id,
                  instance_id: selectedCarried.instance_id ?? null,
                })}
              >
                {selectedCarried.attuned ? "End Attunement" : "◆ Attune"}
              </button>
            )}

            {/* Use Consumable / Pearl of Power */}
            {selectedCarried.can_use && (
              <div className="flex items-center gap-1.5">
                <select
                  aria-label="Use item target"
                  value={useTarget || selectedEquipment.id}
                  onChange={e => setUseTarget(e.target.value)}
                  className="rounded border border-stone-700 bg-stone-900 px-1.5 py-1 text-xs text-stone-100"
                >
                  {data.party.map(p => <option key={p.unit.id} value={p.unit.id}>{p.record.name} ({p.unit.hp}/{p.unit.hp_max})</option>)}
                </select>
                <button
                  type="button"
                  data-testid="use-item-btn"
                  disabled={busy}
                  className="rounded border border-emerald-500 bg-emerald-950/70 px-2.5 py-1 text-xs text-emerald-100 hover:bg-emerald-900/70 disabled:opacity-40"
                  onClick={() => onIntent({
                    type: "use_item",
                    hero: selectedEquipment.id,
                    item: selectedCarried.id,
                    target: useTarget || selectedEquipment.id,
                    instance_id: selectedCarried.instance_id ?? null,
                  })}
                >
                  Use
                </button>
              </div>
            )}

            {/* Transfer to another hero */}
            <select
              aria-label={`Transfer ${selectedCarried.name}${quality(selectedCarried.quality)} from ${selectedEquipment.name}`}
              disabled={busy || selectedCarried.equipped || selectedCarried.attuned}
              value=""
              className="rounded border border-stone-700 bg-stone-900 px-2 py-1 text-xs text-stone-200 disabled:opacity-40"
              onChange={event => event.target.value && onIntent({
                type: "transfer_gear",
                sender: selectedEquipment.id,
                item: selectedCarried.id,
                recipient: event.target.value,
                quality: selectedCarried.quality ?? null,
              })}
            >
              <option value="">Give one to…</option>
              {data.equipment.filter(other => other.id !== selectedEquipment.id).map(other => <option key={other.id} value={other.id}>{other.name}</option>)}
            </select>
          </> : undefined}
        />
        </div>

        {/* Legacy accessible transfer list kept inside details for screen readers & existing tests */}
        <details className="text-xs text-stone-400">
          <summary className="cursor-pointer">List view ({selectedEquipment.carried.length} stacks)</summary>
          {selectedEquipment.carried.map((item, index) => <div key={`${item.id}:${index}`} className="mt-1.5 flex items-center justify-between border-t border-stone-800 pt-1.5">
            <span>{item.name}{quality(item.quality)}{item.charges != null ? ` · ${item.charges}/${item.max_charges ?? 7} charges` : ""} ×{item.qty} · {(item.weight * item.qty).toFixed(1)} lb</span>
            <select aria-label={`List transfer ${item.name} from ${selectedEquipment.name}`} disabled={busy || !selectedEquipment.can_manage} value="" className="rounded bg-stone-800 p-1 text-xs"
              onChange={event => event.target.value && onIntent({ type: "transfer_gear", sender: selectedEquipment.id, item: item.id, recipient: event.target.value, quality: item.quality ?? null })}>
              <option value="">Give one to…</option>
              {data.equipment.filter(other => other.id !== selectedEquipment.id).map(other => <option key={other.id} value={other.id}>{other.name}</option>)}
            </select>
          </div>)}
        </details>
      </section>
    </div>}
  </div>;
}
