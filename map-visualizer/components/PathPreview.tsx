"use client";

import { Html } from "@react-three/drei";
import { useLayoutEffect, useMemo, useRef } from "react";
import * as THREE from "three";

import { gridToWorld, TILE_SIZE } from "@/lib/gridCoords";
import { GROUND_LAYER } from "@/components/LayeredRenderPass";
import type { LookConfig } from "@/lib/look.config";
import type { ReachableRouteView, Vec2 } from "@/lib/types";

interface PathPreviewProps {
  width: number;
  height: number;
  look: LookConfig;
  hoveredTile: Vec2 | null;
  reachableRoutes?: Record<string, ReachableRouteView>;
  movementRemaining?: number;
  supportHeights?: Record<string, number>;
}

/** Build a flat world-XZ ribbon geometry connecting the exact backend polyline points. */
function buildRibbonGeometry(points: THREE.Vector3[], halfWidth: number): THREE.BufferGeometry {
  const positions: number[] = [];
  for (let i = 0; i < points.length - 1; i += 1) {
    const a = points[i];
    const b = points[i + 1];
    const dx = b.x - a.x;
    const dz = b.z - a.z;
    const len = Math.hypot(dx, dz);
    if (len < 1e-4) continue;
    const px = (-dz / len) * halfWidth;
    const pz = (dx / len) * halfWidth;
    const y = Math.max(a.y, b.y);

    // Quad strip segment in world XZ.
    positions.push(
      a.x - px, y, a.z - pz,
      a.x + px, y, a.z + pz,
      b.x + px, y, b.z + pz,
      a.x - px, y, a.z - pz,
      b.x + px, y, b.z + pz,
      b.x - px, y, b.z - pz,
    );
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  return geo;
}

/** Sample evenly spaced footstep dot positions along a polyline. */
function sampleDotsAlongPath(points: THREE.Vector3[], spacingWorld: number): THREE.Vector3[] {
  const dots: THREE.Vector3[] = [];
  if (points.length < 2 || spacingWorld <= 0.05) return dots;
  let accum = spacingWorld * 0.5;
  for (let i = 0; i < points.length - 1; i += 1) {
    const a = points[i];
    const b = points[i + 1];
    const segLen = a.distanceTo(b);
    if (segLen < 1e-4) continue;
    let dist = accum;
    while (dist <= segLen) {
      const t = dist / segLen;
      dots.push(new THREE.Vector3().lerpVectors(a, b, t));
      dist += spacingWorld;
    }
    accum = dist - segLen;
  }
  return dots;
}

function formatMoveNumber(n: number): string {
  return Number.isInteger(n) ? String(n) : n.toFixed(1).replace(/\.0$/, "");
}

/**
 * Exact backend movement path preview shown when hovering a reachable tile:
 *  - pale-steel world-XZ ribbon tracing `state.reachable_routes["x,y"].path`
 *  - footstep dots every 0.5 tiles
 *  - destination ring & compact dark-panel tabular cost badge ("4 / 6")
 *
 * Zero client pathfinding: renders strictly what the backend sent.
 */
export function PathPreview({
  width,
  height,
  look,
  hoveredTile,
  reachableRoutes,
  movementRemaining,
  supportHeights,
}: PathPreviewProps) {
  const groupRef = useRef<THREE.Group>(null);

  const route = useMemo(() => {
    if (!hoveredTile || !reachableRoutes) return null;
    const found = reachableRoutes[`${hoveredTile.x},${hoveredTile.y}`];
    if (!found || found.path.length < 2) return null;
    return found;
  }, [hoveredTile, reachableRoutes]);

  const { ribbonGeo, dots, endPoint } = useMemo(() => {
    if (!route) return { ribbonGeo: null, dots: [], endPoint: null };
    const worldPts = route.path.map((p) => {
      const [wx, , wz] = gridToWorld(p.x, p.y, width, height);
      const wy = ((supportHeights?.[`${p.x},${p.y}`] ?? 0) * TILE_SIZE) / 5 + 0.032;
      return new THREE.Vector3(wx, wy, wz);
    });
    const halfW = look.overlays.pathWidthTiles * TILE_SIZE * 0.5;
    const geo = buildRibbonGeometry(worldPts, halfW);
    const dotPts = sampleDotsAlongPath(
      worldPts,
      look.overlays.pathDotSpacingTiles * TILE_SIZE,
    );
    return {
      ribbonGeo: geo,
      dots: dotPts,
      endPoint: worldPts[worldPts.length - 1],
    };
  }, [
    route,
    width,
    height,
    supportHeights,
    look.overlays.pathWidthTiles,
    look.overlays.pathDotSpacingTiles,
  ]);

  useLayoutEffect(() => {
    return () => {
      ribbonGeo?.dispose();
    };
  }, [ribbonGeo]);

  useLayoutEffect(() => {
    groupRef.current?.traverse((obj) => obj.layers.set(GROUND_LAYER));
  });

  if (!route || !ribbonGeo || !endPoint) return null;

  const costText =
    movementRemaining != null
      ? `${formatMoveNumber(route.cost)} / ${formatMoveNumber(movementRemaining)}`
      : `${formatMoveNumber(route.cost)}`;

  return (
    <group ref={groupRef} name="path-preview">
      <mesh geometry={ribbonGeo} renderOrder={7} raycast={() => {}}>
        <meshBasicMaterial
          color={look.palette.movement}
          transparent
          opacity={0.78}
          depthWrite={false}
          side={THREE.DoubleSide}
        />
      </mesh>
      {dots.map((pt, idx) => (
        <mesh
          key={idx}
          position={[pt.x, pt.y + 0.004, pt.z]}
          rotation={[-Math.PI / 2, 0, 0]}
          renderOrder={8}
          raycast={() => {}}
        >
          <circleGeometry args={[TILE_SIZE * 0.055, 12]} />
          <meshBasicMaterial
            color={look.palette.textPrimary}
            transparent
            opacity={0.85}
            depthWrite={false}
          />
        </mesh>
      ))}
      <mesh
        position={[endPoint.x, endPoint.y + 0.004, endPoint.z]}
        rotation={[-Math.PI / 2, 0, 0]}
        renderOrder={8}
        raycast={() => {}}
      >
        <ringGeometry args={[TILE_SIZE * 0.14, TILE_SIZE * 0.21, 20]} />
        <meshBasicMaterial
          color={look.palette.movement}
          transparent
          opacity={0.92}
          depthWrite={false}
          side={THREE.DoubleSide}
        />
      </mesh>
      <Html
        position={[endPoint.x, endPoint.y + 0.35, endPoint.z]}
        center
        zIndexRange={[25, 10]}
        style={{ pointerEvents: "none" }}
      >
        <div
          data-testid="path-cost-badge"
          style={{
            background: "rgba(21, 18, 15, 0.92)",
            border: `1px solid ${look.palette.panelBorder}`,
            color: look.palette.textPrimary,
            borderRadius: "2px",
            padding: "1px 6px",
            fontSize: "12px",
            fontWeight: 600,
            fontVariantNumeric: "tabular-nums",
            whiteSpace: "nowrap",
            letterSpacing: "0.02em",
            boxShadow: `inset 0 1px 0 rgba(90, 74, 56, 0.35)`,
          }}
        >
          {costText}
        </div>
      </Html>
    </group>
  );
}
