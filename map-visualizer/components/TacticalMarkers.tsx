"use client";

import { useFrame } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import { GROUND_LAYER } from "@/components/LayeredRenderPass";
import type { LookConfig } from "@/lib/look.config";
import type { Unit, Vec2 } from "@/lib/types";
import { footprintSize } from "@/lib/types";
import { getVisualTime } from "@/lib/visualClock";

/** Build an L-shaped corner bracket group (4 corners) for crisp threat/strike framing. */
function makeCornerBracketsGeometry(halfSpan: number, armLen: number, thickness: number): THREE.BufferGeometry {
  const positions: number[] = [];
  const addRect = (x0: number, y0: number, x1: number, y1: number) => {
    positions.push(
      x0, y0, 0, x1, y0, 0, x1, y1, 0,
      x0, y0, 0, x1, y1, 0, x0, y1, 0,
    );
  };
  const h = halfSpan;
  const a = armLen;
  const t = thickness;
  // Four corners in XY plane (mesh rotated -PI/2 around X onto XZ ground).
  // Bottom-left (-h, -h)
  addRect(-h, -h, -h + a, -h + t);
  addRect(-h, -h, -h + t, -h + a);
  // Bottom-right (+h, -h)
  addRect(h - a, -h, h, -h + t);
  addRect(h - t, -h, h, -h + a);
  // Top-left (-h, +h)
  addRect(-h, h - t, -h + a, h);
  addRect(-h, h - a, -h + t, h);
  // Top-right (+h, +h)
  addRect(h - a, h - t, h, h);
  addRect(h - t, h - a, h, h);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  return geo;
}

function tileSupportY(
  x: number,
  y: number,
  supportHeights?: Record<string, number>,
): number {
  return ((supportHeights?.[`${x},${y}`] ?? 0) * TILE_SIZE) / 5;
}

export interface TacticalMarkersProps {
  width: number;
  height: number;
  look: LookConfig;
  selectedUnit: Unit | null;
  activeUnit: Unit | null;
  strike: Vec2[];
  attackable: Vec2[];
  blessed: Vec2[];
  warded: Vec2[];
  marked: Vec2[];
  sneak: Vec2[];
  picked: Vec2[];
  hoveredTile: Vec2 | null;
  keyboardFocus?: { kind: "tile" | "unit"; x: number; y: number; w: number; h: number } | null;
  targeting: boolean;
  allyTarget: boolean;
  supportHeights?: Record<string, number>;
}

/**
 * World-XZ tactical ground rings & brackets rendered in GROUND_LAYER (0),
 * strictly beneath sprite feet:
 *  - Pulsing tarnished-gold active/selected unit ring (identifiable in < 1s)
 *  - Rust L-shaped corner brackets for strike_tiles & attackable targets
 *  - Restrained borderland status pips (bless, ward, guiding bolt, sneak, picked)
 */
export function TacticalMarkers({
  width,
  height,
  look,
  selectedUnit,
  activeUnit,
  strike,
  attackable,
  blessed,
  warded,
  marked,
  sneak,
  picked,
  hoveredTile,
  keyboardFocus = null,
  targeting,
  allyTarget,
  supportHeights,
}: TacticalMarkersProps) {
  const groupRef = useRef<THREE.Group>(null);
  const pulseRef = useRef<THREE.Mesh>(null);

  const strikeBracketGeo = useMemo(
    () => makeCornerBracketsGeometry(TILE_SIZE * 0.41, TILE_SIZE * 0.19, TILE_SIZE * 0.042),
    [],
  );
  const targetBracketGeo = useMemo(
    () => makeCornerBracketsGeometry(TILE_SIZE * 0.46, TILE_SIZE * 0.22, TILE_SIZE * 0.055),
    [],
  );
  const focusBracketBackingGeo = useMemo(
    () => makeCornerBracketsGeometry(TILE_SIZE * 0.495, TILE_SIZE * 0.25, TILE_SIZE * 0.088),
    [],
  );
  const focusBracketGeo = useMemo(
    () => makeCornerBracketsGeometry(TILE_SIZE * 0.485, TILE_SIZE * 0.24, TILE_SIZE * 0.052),
    [],
  );

  useLayoutEffect(() => {
    return () => {
      strikeBracketGeo.dispose();
      targetBracketGeo.dispose();
      focusBracketBackingGeo.dispose();
      focusBracketGeo.dispose();
    };
  }, [strikeBracketGeo, targetBracketGeo, focusBracketBackingGeo, focusBracketGeo]);

  useLayoutEffect(() => {
    groupRef.current?.traverse((obj) => obj.layers.set(GROUND_LAYER));
  });

  // Gentle tarnished-gold pulse on the active/selected unit ring (frozen in visualQA).
  useFrame(({ clock }) => {
    const mesh = pulseRef.current;
    if (!mesh) return;
    const t = getVisualTime(clock.elapsedTime);
    const period = Math.max(0.5, look.overlays.selectionPulseSec);
    const wave = 0.5 + 0.5 * Math.sin((t / period) * Math.PI * 2);
    const scale = 1.0 + wave * 0.055;
    mesh.scale.set(scale, scale, 1);
    const mat = mesh.material as THREE.MeshBasicMaterial;
    mat.opacity = 0.62 + wave * 0.32;
  });

  // Emphasize selected unit (or active unit if none selected).
  const focusUnit = selectedUnit ?? activeUnit;
  const focusPos = useMemo(() => {
    if (!focusUnit || focusUnit.concealed) return null;
    const { w, h } = footprintSize(focusUnit);
    const span = Math.max(w, h);
    const [wx, , wz] = gridToWorld(
      focusUnit.position.x + (w - 1) / 2,
      focusUnit.position.y + (h - 1) / 2,
      width,
      height,
    );
    const wy = tileSupportY(focusUnit.position.x, focusUnit.position.y, supportHeights);
    const radius =
      (span >= 2
        ? look.overlays.selectionRingRadius.large
        : look.overlays.selectionRingRadius.small) * TILE_SIZE;
    return { wx, wy, wz, radius };
  }, [
    focusUnit,
    width,
    height,
    supportHeights,
    look.overlays.selectionRingRadius.small,
    look.overlays.selectionRingRadius.large,
  ]);

  // If another unit is active in initiative while player inspects a sibling, give active a subtle ring too.
  const secondaryActivePos = useMemo(() => {
    if (!activeUnit || !selectedUnit || activeUnit.id === selectedUnit.id || activeUnit.concealed) {
      return null;
    }
    const { w, h } = footprintSize(activeUnit);
    const span = Math.max(w, h);
    const [wx, , wz] = gridToWorld(
      activeUnit.position.x + (w - 1) / 2,
      activeUnit.position.y + (h - 1) / 2,
      width,
      height,
    );
    const wy = tileSupportY(activeUnit.position.x, activeUnit.position.y, supportHeights);
    const radius =
      (span >= 2
        ? look.overlays.selectionRingRadius.large
        : look.overlays.selectionRingRadius.small) * TILE_SIZE;
    return { wx, wy, wz, radius };
  }, [
    activeUnit,
    selectedUnit,
    width,
    height,
    supportHeights,
    look.overlays.selectionRingRadius.small,
    look.overlays.selectionRingRadius.large,
  ]);

  const attackableKeySet = useMemo(
    () => new Set(attackable.map((t) => `${t.x},${t.y}`)),
    [attackable],
  );

  return (
    <group ref={groupRef} name="tactical-markers">
      {/* Active / Selected unit pulsing tarnished-gold ring */}
      {focusPos ? (
        <group position={[focusPos.wx, focusPos.wy + 0.022, focusPos.wz]}>
          <mesh
            ref={pulseRef}
            rotation={[-Math.PI / 2, 0, 0]}
            renderOrder={6}
            raycast={() => {}}
          >
            <ringGeometry args={[focusPos.radius * 0.84, focusPos.radius, 36]} />
            <meshBasicMaterial
              color={look.palette.selection}
              transparent
              opacity={0.88}
              depthWrite={false}
              side={THREE.DoubleSide}
            />
          </mesh>
          <mesh
            position={[0, -0.002, 0]}
            rotation={[-Math.PI / 2, 0, 0]}
            renderOrder={5}
            raycast={() => {}}
          >
            <ringGeometry args={[focusPos.radius * 0.68, focusPos.radius * 0.74, 36]} />
            <meshBasicMaterial
              color={look.palette.selection}
              transparent
              opacity={0.34}
              depthWrite={false}
              side={THREE.DoubleSide}
            />
          </mesh>
        </group>
      ) : null}

      {/* Secondary ring when inspecting another unit during active hero's turn */}
      {secondaryActivePos ? (
        <mesh
          position={[secondaryActivePos.wx, secondaryActivePos.wy + 0.02, secondaryActivePos.wz]}
          rotation={[-Math.PI / 2, 0, 0]}
          renderOrder={5}
          raycast={() => {}}
        >
          <ringGeometry args={[secondaryActivePos.radius * 0.88, secondaryActivePos.radius, 32]} />
          <meshBasicMaterial
            color={look.palette.selection}
            transparent
            opacity={0.48}
            depthWrite={false}
            side={THREE.DoubleSide}
          />
        </mesh>
      ) : null}

      {/* Strike / area-aim tiles: crisp rust L-shaped corner brackets */}
      {strike.map((tile) => {
        const key = `${tile.x},${tile.y}`;
        const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
        const wy = tileSupportY(tile.x, tile.y, supportHeights);
        return (
          <mesh
            key={`strike:${key}`}
            geometry={strikeBracketGeo}
            position={[wx, wy + 0.024, wz]}
            rotation={[-Math.PI / 2, 0, 0]}
            renderOrder={4}
            raycast={() => {}}
          >
            <meshBasicMaterial
              color={look.palette.threat}
              transparent
              opacity={targeting ? 0.9 : 0.68}
              depthWrite={false}
              side={THREE.DoubleSide}
            />
          </mesh>
        );
      })}

      {/* Attackable target tiles: rust threat brackets + ring (or sage/gold for allies) */}
      {attackable.map((tile) => {
        const key = `${tile.x},${tile.y}`;
        const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
        const wy = tileSupportY(tile.x, tile.y, supportHeights);
        const isHover = hoveredTile?.x === tile.x && hoveredTile?.y === tile.y;
        const col = allyTarget ? look.palette.heal : look.palette.threat;
        return (
          <group key={`atk:${key}`} position={[wx, wy + 0.026, wz]}>
            <mesh
              geometry={targetBracketGeo}
              rotation={[-Math.PI / 2, 0, 0]}
              renderOrder={5}
              raycast={() => {}}
            >
              <meshBasicMaterial
                color={col}
                transparent
                opacity={isHover ? 0.96 : 0.82}
                depthWrite={false}
                side={THREE.DoubleSide}
              />
            </mesh>
            {isHover ? (
              <mesh
                position={[0, 0.002, 0]}
                rotation={[-Math.PI / 2, 0, 0]}
                renderOrder={6}
                raycast={() => {}}
              >
                <ringGeometry args={[TILE_SIZE * 0.34, TILE_SIZE * 0.42, 28]} />
                <meshBasicMaterial
                  color={col}
                  transparent
                  opacity={0.78}
                  depthWrite={false}
                  side={THREE.DoubleSide}
                />
              </mesh>
            ) : null}
          </group>
        );
      })}

      {/* Restrained buff/mark/sneak/picked indicators */}
      {blessed.map((tile) => {
        const key = `${tile.x},${tile.y}`;
        if (attackableKeySet.has(key)) return null;
        const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
        const wy = tileSupportY(tile.x, tile.y, supportHeights);
        return (
          <mesh
            key={`bless:${key}`}
            position={[wx, wy + 0.018, wz]}
            rotation={[-Math.PI / 2, 0, 0]}
            renderOrder={3}
            raycast={() => {}}
          >
            <ringGeometry args={[TILE_SIZE * 0.38, TILE_SIZE * 0.43, 24]} />
            <meshBasicMaterial
              color={look.damageType.radiant}
              transparent
              opacity={0.55}
              depthWrite={false}
              side={THREE.DoubleSide}
            />
          </mesh>
        );
      })}

      {warded.map((tile) => {
        const key = `${tile.x},${tile.y}`;
        if (attackableKeySet.has(key)) return null;
        const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
        const wy = tileSupportY(tile.x, tile.y, supportHeights);
        return (
          <mesh
            key={`ward:${key}`}
            position={[wx, wy + 0.019, wz]}
            rotation={[-Math.PI / 2, 0, 0]}
            renderOrder={3}
            raycast={() => {}}
          >
            <ringGeometry args={[TILE_SIZE * 0.4, TILE_SIZE * 0.44, 6]} />
            <meshBasicMaterial
              color={look.palette.movement}
              transparent
              opacity={0.58}
              depthWrite={false}
              side={THREE.DoubleSide}
            />
          </mesh>
        );
      })}

      {marked.map((tile) => {
        const key = `${tile.x},${tile.y}`;
        if (attackableKeySet.has(key)) return null;
        const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
        const wy = tileSupportY(tile.x, tile.y, supportHeights);
        return (
          <mesh
            key={`mark:${key}`}
            position={[wx, wy + 0.02, wz]}
            rotation={[-Math.PI / 2, 0, 0]}
            renderOrder={3}
            raycast={() => {}}
          >
            <ringGeometry args={[TILE_SIZE * 0.36, TILE_SIZE * 0.43, 4]} />
            <meshBasicMaterial
              color={look.damageType.radiant}
              transparent
              opacity={0.72}
              depthWrite={false}
              side={THREE.DoubleSide}
            />
          </mesh>
        );
      })}

      {sneak.map((tile) => {
        const key = `${tile.x},${tile.y}`;
        const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
        const wy = tileSupportY(tile.x, tile.y, supportHeights);
        return (
          <mesh
            key={`sneak:${key}`}
            position={[wx, wy + 0.028, wz]}
            rotation={[-Math.PI / 2, 0, 0]}
            renderOrder={6}
            raycast={() => {}}
          >
            <ringGeometry args={[TILE_SIZE * 0.46, TILE_SIZE * 0.51, 24]} />
            <meshBasicMaterial
              color={look.palette.torch}
              transparent
              opacity={0.85}
              depthWrite={false}
              side={THREE.DoubleSide}
            />
          </mesh>
        );
      })}

      {picked.map((tile) => {
        const key = `${tile.x},${tile.y}`;
        const [wx, , wz] = gridToWorld(tile.x, tile.y, width, height);
        const wy = tileSupportY(tile.x, tile.y, supportHeights);
        return (
          <mesh
            key={`picked:${key}`}
            position={[wx, wy + 0.027, wz]}
            rotation={[-Math.PI / 2, 0, 0]}
            renderOrder={6}
            raycast={() => {}}
          >
            <ringGeometry args={[TILE_SIZE * 0.41, TILE_SIZE * 0.48, 28]} />
            <meshBasicMaterial
              color={look.palette.selection}
              transparent
              opacity={0.92}
              depthWrite={false}
              side={THREE.DoubleSide}
            />
          </mesh>
        );
      })}

      {/* Keyboard focus bracket: crisp parchment-over-peat outer frame in world XZ */}
      {keyboardFocus ? (() => {
        const span = Math.max(keyboardFocus.w, keyboardFocus.h);
        const [wx, , wz] = gridToWorld(
          keyboardFocus.x + (keyboardFocus.w - 1) / 2,
          keyboardFocus.y + (keyboardFocus.h - 1) / 2,
          width,
          height,
        );
        const wy = tileSupportY(keyboardFocus.x, keyboardFocus.y, supportHeights);
        const scale = span >= 2 ? span : 1;
        return (
          <group
            name="keyboard-focus-marker"
            position={[wx, wy + 0.032, wz]}
          >
            <mesh
              geometry={focusBracketBackingGeo}
              rotation={[-Math.PI / 2, 0, 0]}
              scale={[scale, scale, 1]}
              renderOrder={7}
              raycast={() => {}}
            >
              <meshBasicMaterial
                color={look.palette.peat}
                transparent
                opacity={0.78}
                depthWrite={false}
                side={THREE.DoubleSide}
              />
            </mesh>
            <mesh
              geometry={focusBracketGeo}
              position={[0, 0.002, 0]}
              rotation={[-Math.PI / 2, 0, 0]}
              scale={[scale, scale, 1]}
              renderOrder={8}
              raycast={() => {}}
            >
              <meshBasicMaterial
                color={look.palette.textPrimary}
                transparent
                opacity={0.96}
                depthWrite={false}
                side={THREE.DoubleSide}
              />
            </mesh>
            {keyboardFocus.kind === "unit" ? (
              <mesh
                position={[0, 0.003, 0]}
                rotation={[-Math.PI / 2, 0, 0]}
                scale={[scale, scale, 1]}
                renderOrder={8}
                raycast={() => {}}
              >
                <ringGeometry args={[TILE_SIZE * 0.42, TILE_SIZE * 0.455, 4]} />
                <meshBasicMaterial
                  color={look.palette.textPrimary}
                  transparent
                  opacity={0.82}
                  depthWrite={false}
                  side={THREE.DoubleSide}
                />
              </mesh>
            ) : null}
          </group>
        );
      })() : null}
    </group>
  );
}
