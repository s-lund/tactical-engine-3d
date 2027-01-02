import { IDLE, TRUNK, POSES, PROJECTILES, ABILITY_ICONS, PORTRAITS, NPC_PORTRAITS, LOCATION_ART, ITEM_ICONS, DOCUMENT_PAGES, GROUND_TILES, LOCALE_GROUND } from "./generated-assets";
import type { SpritePose, UnitKind, WorldView } from "./types";

/** Zoomed-in LOD for trees. Missing entries keep the canopy sheet. */

/** Combat pose sheets. Missing entries fall back to idle + procedural FX. */

export function trunkSheetForKind(kind: UnitKind): string | undefined {
  return TRUNK[kind];
}

export function sheetForKind(
  kind: UnitKind,
  pose: SpritePose = "idle",
): string {
  if (pose !== "idle") {
    const posed = POSES[kind]?.[pose];
    if (posed) return posed;
  }
  // Typed Web and cabinet objects use their dedicated geometry renderers.
  return kind === "monster_web" || kind === "authored_object" ? "" : IDLE[kind];
}

export function hasPoseSheet(kind: UnitKind, pose: SpritePose): boolean {
  if (pose === "idle") return true;
  return Boolean(POSES[kind]?.[pose]);
}

export function registerPoseSheet(
  kind: UnitKind,
  pose: SpritePose,
  url: string,
): void {
  const current = POSES[kind] ?? {};
  current[pose] = url;
  POSES[kind] = current;
}

export function sheetForProjectile(asset: string): string {
  return PROJECTILES[asset] ?? PROJECTILES.mage_bolt;
}

export function iconForAbility(key: string | null | undefined): string | null {
  if (!key) return null;
  return (
    ABILITY_ICONS[key] ?? ITEM_ICONS[key] ?? `/assets/sprites/abilities/icons/${key}.png?v=5`
  );
}

/** Status tags can lack artwork; do not request invented asset paths. */
export function knownAbilityIcon(key: string | null | undefined): string | null {
  return key ? ABILITY_ICONS[key] ?? null : null;
}

/**
 * CRPG HUD bust (3:4). Backend `kind` is the key. Missing kinds return null —
 * do not invent a second portrait path.
 */

export function portraitForKind(kind: UnitKind): string | null {
  return PORTRAITS[kind] ?? null;
}

export function npcPortraitUrl(name: string): string | null {
  return NPC_PORTRAITS[name] ?? null;
}

/** Backend `world.location_art` â†’ still URL. Missing keys: dark viewport, no fake grid. */

export function locationArtUrl(key: string | null | undefined): string | null {
  if (!key) return null;
  return LOCATION_ART[key] ?? null;
}

export function itemIconUrl(itemId: string): string | null {
  return ITEM_ICONS[itemId] ?? null;
}

export function documentPageUrl(key: string | null | undefined): string | null {
  if (!key) return null;
  return DOCUMENT_PAGES[key] ?? null;
}

/** Repeating albedo: one 128px tile per cell (TILE_SIZE 1.5) on world XZ. */

/** Locale fallback when an encounter has no room still. Mill timber, not sandbox gray. */

/**
 * Combat-arena ground. Room still tile when `location_art` maps; else locale
 * tile; else null (sandbox gray checkerboard). Visualizer-only.
 */
export function arenaGroundUrl(
  world: WorldView | null | undefined,
): string | null {
  if (!world) return null;
  const room = GROUND_TILES[world.location_art];
  if (room) return room;
  const adventure = world.adventure_id.replace(/^adv\./, "");
  return LOCALE_GROUND[world.adventure_id] ?? LOCALE_GROUND[adventure] ?? null;
}
