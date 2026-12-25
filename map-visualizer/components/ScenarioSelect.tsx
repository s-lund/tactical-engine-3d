"use client";

import { FrameButton, FrameShell } from "@/components/FrameShell";
import type { ScenarioView } from "@/lib/frame";

interface ScenarioSelectProps {
  scenarios: ScenarioView[];
  busy: boolean;
  error: string | null;
  onBack: () => void;
  onPick: (scenarioId: string) => void;
}

export function ScenarioSelect({
  scenarios,
  busy,
  error,
  onBack,
  onPick,
}: ScenarioSelectProps) {
  return (
    <FrameShell title="Start a new game" onBack={onBack}>
      {error ? <p className="mb-3 text-sm text-red-300">{error}</p> : null}
      <div className="flex flex-col gap-2">
        {scenarios.map((scenario) => (
          <FrameButton
            key={scenario.id}
            disabled={busy || !scenario.playable}
            onClick={() => onPick(scenario.id)}
            primary
          >
            {scenario.title}
            <span className="mt-1 block text-xs font-normal text-zinc-400">
              {scenario.summary}
            </span>
          </FrameButton>
        ))}
      </div>
    </FrameShell>
  );
}
