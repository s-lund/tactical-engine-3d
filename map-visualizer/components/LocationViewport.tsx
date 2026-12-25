"use client";

interface LocationViewportProps {
  artUrl: string | null;
  dark?: boolean;
}

/** Explore still. Combat hides this and shows BattleScene instead. */
export function LocationViewport({ artUrl, dark = false }: LocationViewportProps) {
  return (
    <div className="absolute inset-y-0 left-24 right-[25rem] bg-zinc-950">
      {artUrl ? (
        // Location stills are not Next Image routes; public /assets URLs.
        // eslint-disable-next-line @next/next/no-img-element
        <img src={artUrl} alt="" className="h-full w-full object-contain transition-[filter]" style={{ filter: dark ? 'brightness(0.15)' : undefined }} />
      ) : null}
    </div>
  );
}
