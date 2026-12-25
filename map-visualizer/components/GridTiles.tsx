"use client";

import { useThree } from "@react-three/fiber";
import {
  Suspense,
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import * as THREE from "three";

import { AmbientMist } from "@/components/AmbientMist";
import { MeasuredStructures } from "@/components/MeasuredStructures";
import { PathPreview } from "@/components/PathPreview";
import { PitShaft } from "@/components/PitShaft";
import { TacticalMarkers } from "@/components/TacticalMarkers";
import { TerrainGround } from "@/components/TerrainGround";
import { TerrainScatter } from "@/components/TerrainScatter";
import type { AmbientProfileId, LookConfig } from "@/lib/look.config";
import { gridToWorld, TILE_SIZE, worldToGrid } from "@/lib/gridCoords";
import type { ReachableRouteView, Unit, Vec2 } from "@/lib/types";

export { gridToWorld, TILE_SIZE, worldToGrid };

interface GridTilesProps {
  width: number;
  height: number;
  look: LookConfig;
  profileId: AmbientProfileId;
  units: Unit[];
  selectedUnit: Unit | null;
  activeUnit: Unit | null;
  reachable: Vec2[];
  reachableRoutes?: Record<string, ReachableRouteView>;
  movementRemaining?: number;
  strike?: Vec2[];
  attackable?: Vec2[];
  ability?: Vec2[];
  deployment?: Vec2[];
  water?: Vec2[];
  elevation?: Vec2[];
  cover?: Vec2[];
  difficult?: Vec2[];
  voidTiles?: Vec2[];
  darkWithoutLight?: boolean;
  visibleTiles?: Vec2[] | null;
  discoveredTiles?: Vec2[];
  interactive?: Vec2[];
  crosshairTiles?: Vec2[];
  targeting?: boolean;
  allyTarget?: boolean;
  blessed?: Vec2[];
  warded?: Vec2[];
  picked?: Vec2[];
  sneak?: Vec2[];
  marked?: Vec2[];
  armedActionId?: string | null;
  /** Repeating painted adventure ground URL. Wrapped in the lit PBR terrain shader. */
  groundTextureUrl?: string | null;
  supportHeights?: Record<string, number>;
  footHeights?: Record<string, number>;
  onHoverTile?: (tile: Vec2 | null) => void;
  keyboardFocus?: { kind: "tile" | "unit"; x: number; y: number; w: number; h: number } | null;
  onTileClick: (x: number, y: number) => void;
  onTileRightClick?: (x: number, y: number) => void;
}

function tileKey(x: number, y: number): string {
  return `${x},${y}`;
}

/**
 * Pick tiles from the Y=0 ground plane so sprite billboards cannot steal
 * hover or click (they are larger than one cell).
 */
function GroundPointerTracker({
  width,
  height,
  pointerSet,
  crosshairSet,
  onHover,
  onTileClick,
  onTileRightClick,
  supportHeights,
}: {
  width: number;
  height: number;
  pointerSet: Set<string>;
  crosshairSet: Set<string>;
  onHover: (tile: Vec2 | null) => void;
  onTileClick: (x: number, y: number) => void;
  onTileRightClick?: (x: number, y: number) => void;
  supportHeights?: Record<string, number>;
}) {
  const { camera, gl } = useThree();
  const pointerRef = useRef(pointerSet);
  const crosshairRef = useRef(crosshairSet);
  const onHoverRef = useRef(onHover);
  const onClickRef = useRef(onTileClick);
  const onRightClickRef = useRef(onTileRightClick);
  const supportsRef = useRef(supportHeights);
  useLayoutEffect(() => {
    pointerRef.current = pointerSet;
    crosshairRef.current = crosshairSet;
    onHoverRef.current = onHover;
    onClickRef.current = onTileClick;
    onRightClickRef.current = onTileRightClick;
    supportsRef.current = supportHeights;
  }, [pointerSet, crosshairSet, onHover, onTileClick, onTileRightClick, supportHeights]);

  useEffect(() => {
    const el = gl.domElement;
    const raycaster = new THREE.Raycaster();
    const ndc = new THREE.Vector2();
    const hit = new THREE.Vector3();
    const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
    let downTile: Vec2 | null = null;
    let rightDownTile: Vec2 | null = null;

    const toTile = (event: PointerEvent): Vec2 | null => {
      const rect = el.getBoundingClientRect();
      if (rect.width === 0 || rect.height === 0) return null;
      ndc.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      ndc.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(ndc, camera);
      const supports = supportsRef.current;
      if (supports && Object.keys(supports).length) {
        let nearest: Vec2 | null = null;
        let distance = Infinity;
        for (const feet of new Set(Object.values(supports))) {
          plane.constant = (-feet * TILE_SIZE) / 5;
          if (raycaster.ray.intersectPlane(plane, hit) == null) continue;
          const tile = worldToGrid(hit.x, hit.z, width, height);
          if (supports[tileKey(tile.x, tile.y)] !== feet) continue;
          const depth = raycaster.ray.origin.distanceToSquared(hit);
          if (depth < distance) {
            nearest = tile;
            distance = depth;
          }
        }
        return nearest;
      }
      plane.constant = 0;
      if (raycaster.ray.intersectPlane(plane, hit) == null) return null;
      const { x, y } = worldToGrid(hit.x, hit.z, width, height);
      if (x < 0 || y < 0 || x >= width || y >= height) return null;
      return { x, y };
    };

    const onMove = (event: PointerEvent) => {
      const tile = toTile(event);
      onHoverRef.current(tile);
      const key = tile ? tileKey(tile.x, tile.y) : null;
      if (key != null && crosshairRef.current.has(key)) {
        el.style.cursor = "crosshair";
      } else if (key != null && pointerRef.current.has(key)) {
        el.style.cursor = "pointer";
      } else {
        el.style.cursor = "default";
      }
    };
    const onDown = (event: PointerEvent) => {
      if (event.button === 0) {
        downTile = toTile(event);
      } else if (event.button === 2) {
        rightDownTile = toTile(event);
      }
    };
    const onUp = (event: PointerEvent) => {
      if (event.button === 0) {
        const tile = toTile(event);
        if (
          tile &&
          downTile &&
          tile.x === downTile.x &&
          tile.y === downTile.y
        ) {
          onClickRef.current(tile.x, tile.y);
        }
        downTile = null;
      } else if (event.button === 2) {
        const tile = toTile(event);
        if (
          tile &&
          rightDownTile &&
          tile.x === rightDownTile.x &&
          tile.y === rightDownTile.y
        ) {
          onRightClickRef.current?.(tile.x, tile.y);
        }
        rightDownTile = null;
      }
    };
    const onContextMenu = (event: MouseEvent) => {
      if (onRightClickRef.current) {
        event.preventDefault();
      }
    };
    const onLeave = () => {
      downTile = null;
      rightDownTile = null;
      onHoverRef.current(null);
      el.style.cursor = "default";
    };

    el.addEventListener("pointermove", onMove);
    el.addEventListener("pointerdown", onDown);
    el.addEventListener("pointerup", onUp);
    el.addEventListener("contextmenu", onContextMenu);
    el.addEventListener("pointerleave", onLeave);
    return () => {
      el.removeEventListener("pointermove", onMove);
      el.removeEventListener("pointerdown", onDown);
      el.removeEventListener("pointerup", onUp);
      el.removeEventListener("contextmenu", onContextMenu);
      el.removeEventListener("pointerleave", onLeave);
      el.style.cursor = "default";
    };
  }, [camera, gl, width, height]);

  return null;
}

export function GridTiles({
  width,
  height,
  look,
  profileId,
  units,
  selectedUnit,
  activeUnit,
  reachable,
  reachableRoutes,
  movementRemaining,
  strike = [],
  attackable = [],
  ability = [],
  deployment = [],
  water = [],
  elevation = [],
  cover = [],
  difficult = [],
  voidTiles = [],
  darkWithoutLight = false,
  visibleTiles,
  discoveredTiles = [],
  interactive,
  crosshairTiles,
  targeting = false,
  allyTarget = false,
  blessed = [],
  warded = [],
  picked = [],
  sneak = [],
  marked = [],
  armedActionId,
  groundTextureUrl = null,
  supportHeights,
  footHeights,
  onHoverTile,
  keyboardFocus = null,
  onTileClick,
  onTileRightClick,
}: GridTilesProps) {
  const [hovered, setHovered] = useState<Vec2 | null>(null);

  const crosshairSet = useMemo(() => {
    const set = new Set<string>();
    for (const tile of crosshairTiles ?? []) set.add(tileKey(tile.x, tile.y));
    return set;
  }, [crosshairTiles]);

  const pointerSet = useMemo(() => {
    if (interactive) {
      const set = new Set<string>();
      for (const tile of interactive) set.add(tileKey(tile.x, tile.y));
      return set;
    }
    const set = new Set<string>();
    for (const tile of reachable) set.add(tileKey(tile.x, tile.y));
    for (const tile of attackable) set.add(tileKey(tile.x, tile.y));
    for (const tile of ability) set.add(tileKey(tile.x, tile.y));
    return set;
  }, [interactive, reachable, attackable, ability]);

  const handleHover = useCallback((tile: Vec2 | null) => {
    setHovered((prev) => {
      if (tile == null) return prev == null ? prev : null;
      if (prev && prev.x === tile.x && prev.y === tile.y) return prev;
      return tile;
    });
  }, []);

  useEffect(() => {
    onHoverTile?.(hovered);
  }, [hovered, onHoverTile]);

  const hoverInteractive =
    hovered != null && pointerSet.has(tileKey(hovered.x, hovered.y));
  const hasSelection =
    reachable.length > 0 || deployment.length > 0 || ability.length > 0;

  return (
    <group name="battlefield-ground">
      <GroundPointerTracker
        width={width}
        height={height}
        pointerSet={pointerSet}
        crosshairSet={crosshairSet}
        onHover={handleHover}
        onTileClick={onTileClick}
        onTileRightClick={onTileRightClick}
        supportHeights={supportHeights}
      />
      <Suspense fallback={<group userData={{ assetPending: true }} />}>
        <TerrainGround
          width={width}
          height={height}
          look={look}
          profileId={profileId}
          units={units}
          reachable={reachable}
          deployment={deployment}
          ability={ability}
          cover={cover}
          water={water}
          elevation={elevation}
          difficult={difficult}
          voidTiles={voidTiles}
          visibleTiles={visibleTiles}
          discoveredTiles={discoveredTiles}
          supportHeights={supportHeights}
          hoveredTile={hovered}
          hoverInteractive={hoverInteractive}
          hasSelection={hasSelection}
          armedActionId={armedActionId}
          groundTextureUrl={groundTextureUrl}
        />
      </Suspense>
      <TerrainScatter
        width={width}
        height={height}
        look={look}
        profileId={profileId}
        units={units}
        voidTiles={voidTiles}
        waterTiles={water}
        visibleTiles={visibleTiles}
        supportHeights={supportHeights}
      />
      <PitShaft
        voidTiles={voidTiles}
        width={width}
        height={height}
        darkWithoutLight={darkWithoutLight}
      />
      <MeasuredStructures
        supportHeights={supportHeights}
        width={width}
        height={height}
        units={units}
        footHeights={footHeights}
        visibleTiles={visibleTiles}
      />
      <TacticalMarkers
        width={width}
        height={height}
        look={look}
        selectedUnit={selectedUnit}
        activeUnit={activeUnit}
        strike={strike}
        attackable={attackable}
        blessed={blessed}
        warded={warded}
        marked={marked}
        sneak={sneak}
        picked={picked}
        hoveredTile={hovered}
        keyboardFocus={keyboardFocus}
        targeting={targeting}
        allyTarget={allyTarget}
        supportHeights={supportHeights}
      />
      <PathPreview
        width={width}
        height={height}
        look={look}
        hoveredTile={hovered}
        reachableRoutes={targeting ? undefined : reachableRoutes}
        movementRemaining={movementRemaining}
        supportHeights={supportHeights}
      />
      <AmbientMist
        width={width}
        height={height}
        look={look}
        visibleTiles={visibleTiles}
      />
    </group>
  );
}
