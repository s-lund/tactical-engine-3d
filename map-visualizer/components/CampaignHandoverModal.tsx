"use client";

import { FrameShell } from "@/components/FrameShell";
import { ITEM_ICONS } from "@/lib/generated-assets";
import type { HandoverPreview } from "@/lib/generated-api";

export function CampaignHandoverModal({
  preview,
  wandBearerId,
  busy,
  error,
  onSelectWandBearer,
  onCancel,
  onConfirm,
}: {
  preview: HandoverPreview | null;
  wandBearerId: string | null;
  busy: boolean;
  error: string | null;
  onSelectWandBearer: (heroId: string) => void;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  const blockers = preview?.blockers ?? [];
  const rested = preview?.rested_heroes ?? [];
  const unrested = preview?.unrested_heroes ?? [];
  const potions = preview?.potions ?? [];
  const carried = preview?.carried_items ?? [];
  const keepsakes = preview?.keepsakes ?? [];
  const eaten = preview?.eaten_on_barge ?? [];
  const leftBehind = preview?.left_behind ?? [];
  const outcomes = preview?.outcomes ?? [];
  const wand = preview?.wand ?? null;
  const wandChoices = preview?.wand_bearer_choices ?? [];
  const rem = preview?.remainder_cp ?? 0;

  return (
    <FrameShell
      title="Handover at the Castle Gate"
      onBack={onCancel}
    >
      {error && (
        <p role="alert" className="mb-4 rounded border border-red-800 bg-red-950/70 p-3 text-sm text-red-100">
          {error}
        </p>
      )}
      {!preview ? (
        <p className="text-sm text-stone-300">Sorting supplies for the barge to Castle Blackmarsh…</p>
      ) : (
        <div className="space-y-4 text-sm text-stone-200">
          <p className="text-stone-300">
            Your original party and older saves stay untouched. Castle Blackmarsh receives an independent copy after a day and a night by barge.
          </p>

          {blockers.length > 0 && (
            <section aria-label="Departure blocked" className="rounded border border-red-800 bg-red-950/60 p-3 text-red-100 space-y-1">
              {blockers.map((msg, i) => (
                <p key={i}>{msg}</p>
              ))}
            </section>
          )}

          <section aria-label="Barge passage and rest" className="rounded border border-stone-700 bg-stone-950/70 p-3 space-y-1.5">
            <h3 className="font-serif text-base text-amber-200">Barge Passage &amp; Rest</h3>
            <p>Days: Day {preview.day_before} → Day {preview.day_after} (+1 day through the Black Marshes)</p>
            {rested.length > 0 && (
              <p className="text-emerald-200">Long Rest on the barge (SRD 5.2): {rested.join(", ")}</p>
            )}
            {unrested.length > 0 && (
              <p className="text-amber-300">At 0 HP — no Long Rest recovery: {unrested.join(", ")}</p>
            )}
            <p>
              {rem > 0
                ? `Purse: ${preview.gold_before_gp} gp · ${Math.floor(rem / 10)} sp · ${rem % 10} cp → rounded up to ${preview.gold_after_gp} gp`
                : `Purse: ${preview.gold_after_gp} gp (unchanged)`}
            </p>
          </section>

          {wand && (
            <section aria-label="Wand of Magic Missiles" className="rounded border border-amber-700/60 bg-stone-950/70 p-3 space-y-2">
              <h3 className="font-serif text-base text-amber-200">Wand of Magic Missiles</h3>
              <p>
                {wand.name} · {wand.charges}/{wand.max_charges ?? 7} charges (recharges 1d6 + 1 at dawn).{" "}
                {wand.bearer_name ? `Bearer: ${wand.bearer_name}` : "Choose which hero carries the wand onto the barge:"}
              </p>
              {wandChoices.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {wandChoices.map((ch) => {
                    const active = (wandBearerId ?? wand.bearer_id) === ch.id;
                    return (
                      <button
                        key={ch.id}
                        type="button"
                        disabled={busy}
                        aria-pressed={active}
                        onClick={() => onSelectWandBearer(ch.id)}
                        className={`rounded border px-3 py-1.5 text-xs ${
                          active
                            ? "border-amber-300 bg-amber-900/50 text-amber-100"
                            : "border-stone-600 bg-stone-900 text-stone-300 hover:border-amber-300/60"
                        }`}
                      >
                        {ch.name}
                      </button>
                    );
                  })}
                </div>
              )}
            </section>
          )}

          {(potions.length > 0 || carried.length > 0) && (
            <section aria-label="Moved into personal gear" className="rounded border border-stone-700 bg-stone-950/70 p-3 space-y-1">
              <h3 className="font-serif text-base text-amber-200">Moved Into Personal Gear</h3>
              {potions.map((p) => (
                <p key={p.hero_id}>Potion of Healing ×{p.qty} → {p.hero_name}’s stash</p>
              ))}
              {carried.map((c, idx) => (
                <p key={`${c.id}:${c.hero_id}:${idx}`}>{c.name} ×{c.qty ?? 1} → {c.hero_name}’s carried items</p>
              ))}
            </section>
          )}

          {keepsakes.length > 0 && (
            <section aria-label="Keepsakes" className="rounded border border-stone-700 bg-stone-950/70 p-3 space-y-2">
              <h3 className="font-serif text-base text-amber-200">Keepsakes</h3>
              <p className="text-xs text-stone-400">Shown in Commissions at Castle Blackmarsh (no monetary value or combat effect):</p>
              <ul className="space-y-1.5">
                {keepsakes.map((k) => {
                  const icon = ITEM_ICONS[k.icon_id as keyof typeof ITEM_ICONS];
                  return (
                    <li key={k.id} className="flex items-center gap-2">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      {icon && <img src={icon} alt="" className="h-6 w-6 rounded border border-stone-700 bg-black" />}
                      <span>{k.name}</span>
                    </li>
                  );
                })}
              </ul>
            </section>
          )}

          {(eaten.length > 0 || leftBehind.length > 0) && (
            <section aria-label="Used or left behind" className="rounded border border-stone-700 bg-stone-950/70 p-3 space-y-1">
              <h3 className="font-serif text-base text-amber-200">Used or Left Behind</h3>
              {eaten.map((row) => (
                <p key={row.id} className="text-stone-300">{row.name} ×{row.qty ?? 1} — {row.note}</p>
              ))}
              {leftBehind.map((row) => (
                <p key={row.id} className="text-stone-400">{row.name} ×{row.qty ?? 1} — {row.note}</p>
              ))}
            </section>
          )}

          {outcomes.length > 0 && (
            <section aria-label="What the road remembers" className="rounded border border-stone-700 bg-stone-950/70 p-3 space-y-1">
              <h3 className="font-serif text-base text-amber-200">What the Road Remembers</h3>
              {outcomes.map((line, idx) => (
                <p key={idx}>• {line}</p>
              ))}
            </section>
          )}
        </div>
      )}
      <div className="mt-5 flex items-center justify-between gap-3 border-t border-stone-700 pt-4">
        <button
          type="button"
          disabled={busy}
          onClick={onCancel}
          className="rounded border border-stone-600 bg-stone-900 px-4 py-2 text-sm text-stone-200 hover:border-amber-200/70 disabled:opacity-40"
        >
          Cancel
        </button>
        <button
          type="button"
          disabled={busy || !preview?.can_depart}
          onClick={onConfirm}
          className="rounded border border-amber-400/70 bg-amber-900/50 px-4 py-2 text-sm font-semibold text-amber-100 hover:bg-amber-800/60 disabled:opacity-40"
        >
          Board the barge
        </button>
      </div>
    </FrameShell>
  );
}
