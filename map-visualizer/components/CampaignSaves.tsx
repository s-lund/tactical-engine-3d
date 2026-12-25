"use client";
import type { CampaignSummary } from "@/lib/campaign";
import { recoveryChoices, recoveryRequest } from "@/lib/campaign-recovery";
import type { ResumeRequest } from "@/lib/generated-api";
import { FrameButton } from "./FrameShell";

export interface CampaignSaveProblem { id: string; message: string }

export function CampaignSaves({ rows, busy, pendingId, problem, onResume, onAutosave, activeCombatId, onContinue }: {
  rows: CampaignSummary[]; busy: boolean; pendingId?: string | null; problem?: CampaignSaveProblem | null;
  onResume: (id: string, request: ResumeRequest) => void;
  onAutosave: (id: string, enabled: boolean) => void;
  activeCombatId?: string; onContinue?: () => void;
}) {
  if (!rows.length) return null;
  return <section aria-label="Blackmarsh expeditions" className="mb-6 space-y-3">
    <h2 className="text-lg text-amber-100">Blackmarsh expeditions</h2>
    {rows.map(row => {
      const { live, precombat, plainResume } = recoveryChoices(row);
      const active = row.id === activeCombatId && Boolean(onContinue);
      return <article key={row.id} aria-busy={pendingId === row.id} className="rounded border border-amber-900 bg-stone-950 p-3">
        <h3 className="font-semibold text-amber-100">{row.party_name || "Blackmarsh expedition"}</h3>
        <p className="my-2 text-sm text-stone-300">{(row.hero_names ?? []).join(", ")}</p>
        {row.unavailable_reason ? <p role="alert" className="text-sm text-amber-200">{row.unavailable_reason}</p> : <div className="space-y-3">
          {problem?.id === row.id && <p role="alert" className="rounded border border-red-800 bg-red-950 p-2 text-sm text-red-100">{problem.message}</p>}
          {pendingId === row.id && <p role="status" className="text-sm text-stone-300">Working on this expedition…</p>}
          {active ? <div>
            <p className="mb-2 text-sm text-stone-300">This fight is open in the current session.</p>
            <FrameButton disabled={busy} onClick={onContinue}>Continue combat</FrameButton>
          </div> : <>
            {row.interrupted_combat && <p className="text-sm text-amber-200">Combat was interrupted. Choose how to continue.</p>}
            {live && (live.available ? <div>
              <p className="mb-2 text-sm text-stone-300">The saved fight restarts after its last saved action.</p>
              <FrameButton disabled={busy} onClick={() => onResume(row.id, recoveryRequest(live))}>Resume saved fight</FrameButton>
            </div> : <p className="text-sm text-amber-200"><span className="font-semibold">Saved fight unavailable.</span> {live.reason}</p>)}
            {precombat && <div>
              <p className="mb-2 text-sm text-stone-300">Return to the moment before this fight. All progress in the fight is lost{live ? ", and its saved fight is deleted" : ""}.</p>
              <FrameButton disabled={busy} onClick={() => onResume(row.id, recoveryRequest(precombat))}>Restore precombat checkpoint</FrameButton>
            </div>}
            {plainResume && <FrameButton disabled={busy} onClick={() => onResume(row.id, {})}>Resume expedition</FrameButton>}
          </>}
          <label className="flex items-start gap-2 border-t border-stone-800 pt-3 text-sm text-stone-200">
            <input type="checkbox" className="mt-1" checked={row.live_combat_autosave ?? false} disabled={busy}
              onChange={event => onAutosave(row.id, event.target.checked)} />
            <span>Autosave live combat
              <span className="block text-xs text-stone-400">Saves your fight as you play, so it can be resumed after a restart. Turning this off deletes the saved fight.</span>
            </span>
          </label>
        </div>}
      </article>;
    })}
  </section>;
}
