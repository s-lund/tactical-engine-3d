"use client";

import { portraitForKind } from "@/lib/assets";
import type { UnitKind } from "@/lib/types";

interface CharacterPortraitProps {
  kind: UnitKind;
  name: string;
  className?: string;
}

/** Painted 3:4 HUD bust. Null if this kind has no portrait (scenery). */
export function CharacterPortrait({
  kind,
  name,
  className = "h-full w-full object-cover object-top",
}: CharacterPortraitProps) {
  const src = portraitForKind(kind);
  if (!src) return null;
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={src} alt={`${name} portrait`} className={className} />
  );
}
