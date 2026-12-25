"use client";

import type { GameState } from "@/lib/types";

/**
 * Visibility Fog of War and Hollowbeck Pit Shafts are now rendered seamlessly
 * inside TerrainGround (soft bilinear Fog of War shader), AmbientMist (dark
 * fog veil over unseen tiles), and PitShaft (recessed 3D stone shaft).
 * Kept as a no-op export for API stability.
 */
export function TacticalVisibility({ state: _state }: { state: GameState }) {
  void _state;
  return null;
}
