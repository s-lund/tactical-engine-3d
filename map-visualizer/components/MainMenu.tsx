"use client";

import { FrameButton, FrameShell } from "@/components/FrameShell";

interface MainMenuProps {
  hasSaves: boolean;
  error?: string | null;
  onLoad: () => void;
  onCreate: () => void;
  onNewGame: () => void;
  onParties: () => void;
  onContinue?: () => void;
  onSave?: () => void;
  busy?: boolean;
}

export function MainMenu({
  hasSaves,
  error,
  onLoad,
  onCreate,
  onNewGame,
  onParties,
  onContinue,
  onSave,
  busy,
}: MainMenuProps) {
  return (
    <FrameShell title="Tactical Engine">
      <p className="mb-4 text-sm text-zinc-400">
        Load a saved adventure, author a hero, or start a scenario.
      </p>
      {error ? <p className="mb-3 text-sm text-red-300">{error}</p> : null}
      <div className="flex flex-col gap-2">
        {onContinue && <FrameButton onClick={onContinue} primary>Continue current adventure</FrameButton>}
        {onSave && <FrameButton disabled={busy} onClick={onSave} primary>Save game</FrameButton>}
        <FrameButton onClick={onParties} primary>Saved parties</FrameButton>
        <FrameButton onClick={onLoad} disabled={!hasSaves} primary>
          Load game
          {!hasSaves ? (
            <span className="mt-1 block text-xs font-normal text-zinc-500">
              No saved games yet
            </span>
          ) : null}
        </FrameButton>
        <FrameButton onClick={onCreate}>Create character</FrameButton>
        <FrameButton onClick={onNewGame} primary>
          Start a new game
        </FrameButton>
      </div>
    </FrameShell>
  );
}
