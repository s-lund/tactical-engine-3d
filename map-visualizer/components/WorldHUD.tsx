"use client";

import { CombatLogPanel } from "@/components/CombatLogPanel";
import { EquipmentPanel } from "@/components/EquipmentPanel";
import { SiteMap } from "@/components/SiteMap";
import { CharacterPortrait } from "@/components/CharacterPortrait";
import { knownAbilityIcon, locationArtUrl, npcPortraitUrl, portraitForKind, itemIconUrl, documentPageUrl } from "@/lib/assets";
import type { CombatLogEntry, UnitKind, WorldView } from "@/lib/types";

interface WorldHUDProps {
  controlsHeight?: number;
  world: WorldView;
  busy: boolean;
  combat: boolean;
  combatLog?: CombatLogEntry[];
  canSave?: boolean;
  saveBusy?: boolean;
  saveNotice?: string | null;
  onSave?: () => void;
  onMenu?: () => void;
  onWorldAction: (actionId: string) => void;
}

export function WorldHUD({
  controlsHeight = 112,
  world,
  busy,
  combat,
  combatLog = [],
  canSave = false,
  saveBusy = false,
  saveNotice = null,
  onSave,
  onMenu,
  onWorldAction,
}: WorldHUDProps) {
  const quest = world.quests[0];
  const logNew = world.log_new ?? [];
  const logNewHeading = (world.log_new_heading ?? "").trim();
  const thumb = combat ? null : locationArtUrl(world.location_art);
  const speakerKind = world.dialogue
    ? dialoguePortraitKind(world.dialogue.speaker)
    : null;
  const speakerPortrait = world.dialogue
    ? npcPortraitUrl(world.dialogue.speaker_name)
    : null;
  return (
    <div className="pointer-events-none absolute inset-x-0 top-0 z-20 flex justify-end p-4" style={{ bottom: combat ? controlsHeight : 112 }}>
      <div className="pointer-events-auto flex max-h-full w-full max-w-sm flex-col gap-2 overflow-y-auto">
        {!combat && world.utility_prompt ? (
          <div
            data-testid="utility-spell-prompt"
            className="sticky top-0 z-20 shrink-0 rounded border border-indigo-400 bg-indigo-950/95 px-3 py-2 text-sm text-indigo-50 shadow-xl backdrop-blur-sm"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="font-semibold text-indigo-100">{world.utility_prompt.title}</div>
              <button
                type="button"
                disabled={busy}
                onClick={() => onWorldAction(world.utility_prompt!.cancel_action_id)}
                className="rounded border border-indigo-400/60 bg-indigo-900 px-2 py-0.5 text-xs text-indigo-100 hover:bg-indigo-800 disabled:opacity-40"
              >
                Cancel
              </button>
            </div>
            <p className="mt-1 text-xs leading-5 text-indigo-200/90">
              {world.utility_prompt.description}
            </p>
            <div className="mt-2 flex max-h-56 flex-col gap-1 overflow-y-auto">
              {world.utility_prompt.options.map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  disabled={busy || !opt.enabled}
                  title={opt.reason ?? undefined}
                  onClick={() => onWorldAction(opt.id)}
                  className="rounded border border-indigo-500/60 bg-zinc-900/95 px-3 py-1.5 text-left text-xs text-zinc-100 hover:bg-indigo-900/80 disabled:opacity-40"
                >
                  {opt.label}
                  {opt.reason ? <span className="block text-[11px] text-zinc-400">{opt.reason}</span> : null}
                </button>
              ))}
            </div>
          </div>
        ) : null}
        <EquipmentPanel rows={world.equipment ?? []} loot={world.loot_sources ?? []} busy={busy} onAction={onWorldAction} />
        {onMenu || onSave ? (
          <div className="flex gap-1">
            {onMenu ? (
              <button
                type="button"
                onClick={onMenu}
                className="rounded border border-zinc-600 bg-zinc-800 px-3 py-2 text-sm text-zinc-100 hover:bg-zinc-700"
              >
                Menu
              </button>
            ) : null}
            {onSave ? (
              <button
                type="button"
                disabled={busy || saveBusy || !canSave}
                title={
                  combat
                    ? "Cannot save during combat"
                    : canSave
                      ? "Write this explore checkpoint"
                      : "No active save slot"
                }
                onClick={onSave}
                className="rounded border border-zinc-600 bg-zinc-800 px-3 py-2 text-sm text-zinc-100 hover:bg-zinc-700 disabled:opacity-40"
              >
                {saveBusy ? "Saving…" : "Save"}
              </button>
            ) : null}
          </div>
        ) : null}
        {saveNotice ? (
          <p className="rounded border border-zinc-700 bg-zinc-950/90 px-3 py-1 text-xs text-zinc-300">
            {saveNotice}
          </p>
        ) : null}
        <div className="rounded border border-zinc-600 bg-zinc-950/90 px-3 py-2 text-sm text-zinc-200">
          <div className="flex gap-2">
            {thumb ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={thumb}
                alt=""
                className="h-16 w-24 shrink-0 rounded border border-zinc-700 object-cover"
              />
            ) : null}
            <div className="min-w-0">
              <h1 className="text-base font-semibold text-zinc-50">{world.title}</h1>
              <div className="mt-1 text-zinc-100">{world.location_name}</div>
              {world.clock_day != null ? (
                <div className="mt-1 text-xs text-zinc-400">Day {world.clock_day}</div>
              ) : null}
            </div>
          </div>
          <div className="mt-3">
            <div className="text-[10px] font-semibold uppercase tracking-wide text-zinc-300">
              Description
            </div>
            <p className="mt-1 text-sm leading-5 text-zinc-100">{world.description}</p>
          </div>
        </div>

        {!combat && (world.reactions?.length ?? 0) > 0 ? (
          <div
            data-testid="world-reactions"
            className="rounded border border-amber-700/80 bg-zinc-950/90 px-3 py-2 text-xs text-zinc-200"
          >
            <div className="text-[10px] font-semibold uppercase tracking-wide text-amber-200">
              Witness alertness
            </div>
            <div className="mt-1.5 flex flex-col gap-1">
              {world.reactions!.map((row) => {
                const badgeClass =
                  row.alert_level === "hostile"
                    ? "border-red-600/80 bg-red-950/80 text-red-200"
                    : row.alert_level === "alerted"
                      ? "border-orange-500/80 bg-orange-950/80 text-orange-200"
                      : "border-amber-500/80 bg-amber-950/80 text-amber-200";
                return (
                  <div
                    key={row.witness_id}
                    className="flex flex-wrap items-center justify-between gap-1.5 rounded border border-zinc-800 bg-zinc-900/80 px-2 py-1"
                  >
                    <span className="font-medium text-zinc-100">{row.witness_name}</span>
                    <span className="flex flex-wrap items-center gap-1">
                      <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${badgeClass}`}>
                        {row.alert_level}
                      </span>
                      {row.refused_dialogue ? (
                        <span className="rounded border border-red-700/70 bg-red-950/60 px-1.5 py-0.5 text-[10px] text-red-200">
                          Refuses dialogue
                        </span>
                      ) : null}
                    </span>
                    {row.note ? (
                      <span className="w-full text-[11px] text-zinc-400">{row.note}</span>
                    ) : null}
                  </div>
                );
              })}
            </div>
          </div>
        ) : null}

        {!combat && world.site_map ? <SiteMap map={world.site_map} busy={busy} onTravel={onWorldAction} /> : null}

        {world.dialogue ? (
          <div className="rounded border border-zinc-600 bg-zinc-900/95 px-3 py-2 text-sm text-zinc-200">
            <div className="flex gap-2">
              {speakerPortrait ? (
                <div className="h-16 w-12 shrink-0 overflow-hidden rounded border border-zinc-700">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={speakerPortrait}
                    alt={`${world.dialogue.speaker_name} portrait`}
                    className="h-full w-full object-cover object-top"
                  />
                </div>
              ) : speakerKind ? (
                <div className="h-16 w-12 shrink-0 overflow-hidden rounded border border-zinc-700">
                  <CharacterPortrait
                    kind={speakerKind}
                    name={world.dialogue.speaker_name}
                  />
                </div>
              ) : null}
              <div className="min-w-0">
                <div className="text-zinc-100">{world.dialogue.speaker_name}</div>
                <p className="mt-1 text-xs leading-5 text-zinc-400">
                  {world.dialogue.text}
                </p>
              </div>
            </div>
          </div>
        ) : null}

        {!combat ? (
          <div className="flex flex-col gap-1">
            {world.actions.filter(action => action.verb !== 'light' && action.verb !== 'utility_spell' && action.verb !== 'utility_prompt').map((action) => (
              <button
                key={action.id}
                type="button"
                disabled={busy || !action.enabled}
                title={action.reason ?? undefined}
                onClick={() => onWorldAction(action.id)}
                className="rounded border border-zinc-600 bg-zinc-800 px-3 py-2 text-left text-sm text-zinc-100 hover:bg-zinc-700 disabled:opacity-40"
              >
                {action.label}
                {action.reason ? (
                  <span className="block text-xs text-zinc-500">{action.reason}</span>
                ) : null}
              </button>
            ))}
          </div>
        ) : (
          <div className="flex flex-col gap-1">
            {world.actions.filter(action => action.verb !== 'light' && action.verb !== 'utility_spell' && action.verb !== 'utility_prompt').map((action) => (
              <button
                key={action.id}
                type="button"
                disabled={busy || !action.enabled}
                onClick={() => onWorldAction(action.id)}
                className="rounded border border-sky-700 bg-sky-900/70 px-3 py-2 text-left text-sm text-sky-100 hover:bg-sky-800/80 disabled:opacity-40"
              >
                {action.label}
              </button>
            ))}
          </div>
        )}

        {world.actions.some(action => action.verb === 'light') ? (
          <details className="rounded border border-amber-900 bg-zinc-900 p-3">
            <summary className="cursor-pointer text-sm text-amber-200">Light and supplies</summary>
            <p className="my-2 text-xs text-zinc-400">Cast a light spell or unpack and equip a held torch or lantern. Fuel and spell durations advance during travel, rests and combat.</p>
            <div className="flex flex-col gap-1">
              {world.actions.filter(action => action.verb === 'light').map(action => (
                <button key={action.id} type="button" disabled={busy || !action.enabled}
                  onClick={() => onWorldAction(action.id)} title={action.reason ?? undefined}
                  className="rounded border border-zinc-600 bg-zinc-800 px-3 py-2 text-left text-sm text-zinc-100 hover:bg-zinc-700 disabled:opacity-40">
                  {action.label}
                  {action.reason ? <span className="block text-xs text-zinc-400">{action.reason}</span> : null}
                </button>
              ))}
            </div>
          </details>
        ) : null}

        {!combat && world.actions.some(action => action.verb === 'utility_spell') ? (
          <details className="rounded border border-indigo-900 bg-zinc-900 p-3">
            <summary className="cursor-pointer text-sm text-indigo-200">Utility spells &amp; features</summary>
            <p className="my-2 text-xs text-zinc-400">Cast prepared exploration spells, cantrips and rituals, or channel exploration class features. Rituals take 10 minutes without spending a spell slot.</p>
            <div className="flex flex-col gap-1">
              {world.actions.filter(action => action.verb === 'utility_spell').map(action => {
                const icon = action.id.startsWith("spell-w5:") ? knownAbilityIcon(action.id.split(":")[1]) : null;
                return (
                <button key={action.id} type="button" disabled={busy || !action.enabled}
                  onClick={() => onWorldAction(action.id)} title={action.reason ?? undefined}
                  className="rounded border border-zinc-600 bg-zinc-800 px-3 py-2 text-left text-sm text-zinc-100 hover:bg-zinc-700 disabled:opacity-40">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  {icon && <img src={icon} alt="" className="float-left mr-2 h-8 w-8 rounded bg-black" />}
                  {action.label}
                  {action.reason ? <span className="block text-xs text-zinc-400">{action.reason}</span> : null}
                </button>
                );
              })}
            </div>
          </details>
        ) : null}

        {logNew.length > 0 ? (
          <div className="rounded border border-zinc-400 bg-zinc-900/95 px-3 py-2 text-sm text-zinc-100">
            {logNewHeading ? (
              <div className="inline-block rounded bg-blue-950 px-2 py-0.5 text-[10px] font-semibold tracking-wide text-white">
                {logNewHeading}
              </div>
            ) : null}
            <div
              className={`${logNewHeading ? "mt-1" : ""} max-h-48 space-y-1 overflow-y-auto text-sm leading-5 text-zinc-50`}
            >
              {logNew.map((line, index) => (
                <p key={`${index}-${line.slice(0, 24)}`}>{line}</p>
              ))}
            </div>
          </div>
        ) : null}

        {world.log.length > 0 || combatLog.length > 0 ? (
          <CombatLogPanel storyLines={world.log} entries={combatLog} />
        ) : null}

        {quest ? (
          <div className="rounded border border-amber-900/70 bg-zinc-950/90 px-3 py-2 text-sm">
            <div className="text-amber-200">
              {quest.failed
                ? "Failed"
                : quest.complete
                  ? "Complete"
                  : (quest.title || world.title)}
            </div>
            <ul className="mt-1 space-y-1 text-xs text-zinc-300">
              {quest.objectives.map((objective) => (
                <li key={objective.id}>
                  <span className={objective.done ? "text-emerald-400" : "text-zinc-400"}>
                    {objective.done ? "✓" : "○"}
                  </span>{" "}
                  {objective.summary}
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        {world.document_page && documentPageUrl(world.document_page) ? (
          <div className="rounded border border-zinc-600 bg-zinc-950/90 px-3 py-2 text-sm text-zinc-200">
            <div className="flex gap-2">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={documentPageUrl(world.document_page) ?? ""}
                alt=""
                className="h-28 w-20 shrink-0 rounded border border-zinc-700 object-cover"
              />
              <p className="min-w-0 text-xs leading-5 text-zinc-300">
                {world.document_text}
              </p>
            </div>
          </div>
        ) : null}

        <div className="rounded border border-zinc-700 bg-zinc-950/90 px-3 py-2 text-xs text-zinc-300">
          <div>
            {world.currency_display ? "Shared purse" : (world.currency_label ?? "Silver")}:{" "}
            <span className="tabular-nums text-zinc-100">{world.currency_display ?? world.currency}</span>
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-1">
            <span>Party stock:</span>
            {world.inventory.length === 0 ? (
              <span>empty</span>
            ) : (
              world.inventory.map((item) => {
                const icon = itemIconUrl(item.id);
                return (
                  <span
                    key={item.id}
                    className="inline-flex items-center gap-1 rounded border border-zinc-700 bg-zinc-900 px-1 py-0.5"
                  >
                    {icon ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={icon} alt="" className="h-4 w-4 object-contain" />
                    ) : null}
                    <span>
                      {item.qty > 1 ? `${item.name} ×${item.qty}` : item.name}
                    </span>
                  </span>
                );
              })
            )}
          </div>
          {world.wand ? (
            <section aria-label="Wand bearer" className="mt-3 border-t border-zinc-700 pt-2">
              <p className="text-zinc-100">Wand of Magic Missiles · {world.wand.charges}/7 charges</p>
              <p className="mt-1">Bearer: {world.wand.bearer_name ?? "Unassigned — choose a bearer"}</p>
              <p className="mt-1 text-zinc-400">Any class can use it. Change bearers during exploration. Charges recover at dawn.</p>
              <div className="mt-2 flex flex-wrap gap-1">
                {world.wand.actions.map((action) => (
                  <button key={action.id} type="button" disabled={busy || !action.enabled}
                    title={action.reason ?? undefined} onClick={() => onWorldAction(action.id)}
                    className="rounded border border-zinc-600 bg-zinc-800 px-2 py-1.5 text-left text-zinc-100 hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-40">
                    {action.label}
                  </button>
                ))}
              </div>
            </section>
          ) : null}
          {(world.stashes ?? []).length > 0 ? (
            <details className="mt-3 border-t border-zinc-700 pt-2">
              <summary className="cursor-pointer text-zinc-100">Personal stashes</summary>
              <p className="mt-2 text-zinc-400">
                Four individual items per character. Shared stock is used first.
                Stashes save immediately and travel with the character.
                {combat ? " Transfers are available outside combat." : " Move one item at a time."}
              </p>
              {(world.stashes ?? []).map((stash) => (
                <section key={stash.character_id} aria-label={`${stash.name}'s stash`} className="mt-3">
                  <h3 className="font-medium text-zinc-100">
                    {stash.name} · {stash.items.length}/{stash.capacity}
                  </h3>
                  <ul className="mt-1 space-y-1 text-zinc-300">
                    {stash.items.length === 0 ? <li>Empty</li> : stash.items.map((item, index) => (
                      <li key={`${item.id}-${index}`}>{index + 1}. {item.name}</li>
                    ))}
                  </ul>
                  {!combat ? <div className="mt-2 flex flex-wrap gap-1">
                    {stash.actions.map((action) => (
                      <button
                        key={action.id}
                        type="button"
                        disabled={busy || !action.enabled}
                        title={action.reason ?? undefined}
                        onClick={() => onWorldAction(action.id)}
                        className="rounded border border-zinc-600 bg-zinc-800 px-2 py-1.5 text-left text-zinc-100 hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        {action.label}
                      </button>
                    ))}
                  </div> : null}
                </section>
              ))}
            </details>
          ) : null}
          {world.party_conditions.length > 0 ? (
            <div className="mt-1 text-orange-300">
              {world.party_conditions.join(", ")}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}

/** Dialogue speakers that already have a combatant kind. Wren uses npcPortraitUrl. */
function dialoguePortraitKind(speaker: string): UnitKind | null {
  const stem = speaker.replace(/^actor\./, "").replace(/^creature\./, "");
  const mapped: Record<string, UnitKind> = { kessel: "kessel" };
  const kind = mapped[stem];
  if (!kind) return null;
  return portraitForKind(kind) ? kind : null;
}
