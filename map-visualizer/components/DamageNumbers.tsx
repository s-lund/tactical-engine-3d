"use client";

import { useEffect, useRef, useState, useSyncExternalStore, type RefObject } from "react";
import * as THREE from "three";

import {
  getFloatingNumbersVersion,
  pruneAndGetFloatingNumbers,
  subscribeFloatingNumbers,
} from "@/lib/combatJuice";
import type { LookConfig } from "@/lib/look.config";
import { isVisualQA } from "@/lib/visualClock";

export interface CameraProjectionSnapshot {
  matrixWorldInverse: THREE.Matrix4;
  projectionMatrix: THREE.Matrix4;
  width: number;
  height: number;
  ready: boolean;
}

export function createCameraProjectionSnapshot(): CameraProjectionSnapshot {
  return {
    matrixWorldInverse: new THREE.Matrix4(),
    projectionMatrix: new THREE.Matrix4(),
    width: 1440,
    height: 900,
    ready: false,
  };
}

interface RenderedNumber {
  id: string;
  text: string;
  sublabel?: string;
  x: number;
  y: number;
  opacity: number;
  scale: number;
  color: string;
  fontSizePx: number;
  critical: boolean;
}

const OUTLINE_SHADOW =
  "-2px -2px 0 #0D0B0A, 2px -2px 0 #0D0B0A, -2px 2px 0 #0D0B0A, 2px 2px 0 #0D0B0A, 0 -3px 0 #0D0B0A, 0 3px 0 #0D0B0A, -3px 0 0 #0D0B0A, 3px 0 0 #0D0B0A, 0 4px 8px rgba(13,11,10,0.75)";

/**
 * Floating world-anchored combat numbers overlay (Phase 5):
 * - Alegreya SC 800, 22px (32px + "!" on crit), 3px #0D0B0A outline, tabular numerals
 * - Semantic colours from look.palette (enemy hit, crit gold, party hurt, heal, miss/save)
 * - 30px ease-out rise over 900ms, fade over final 300ms, seeded horizontal jitter, vertical stacking
 * - Projects cleanly through the live orthographic camera across all four 90-degree yaws
 */
export function DamageNumbers({
  projectionRef,
  look,
}: {
  projectionRef: RefObject<CameraProjectionSnapshot>;
  look: LookConfig;
}) {
  const version = useSyncExternalStore(
    subscribeFloatingNumbers,
    getFloatingNumbersVersion,
    () => 0,
  );
  const [rendered, setRendered] = useState<RenderedNumber[]>([]);
  const vecRef = useRef(new THREE.Vector3());

  useEffect(() => {
    if (isVisualQA()) return;
    let rafId = 0;

    const tick = () => {
      const proj = projectionRef.current;
      const items = pruneAndGetFloatingNumbers(Boolean(proj?.ready));
      if (!proj?.ready || items.length === 0) {
        setRendered((prev) => (prev.length === 0 ? prev : []));
        if (items.length === 0) return;
        rafId = window.requestAnimationFrame(tick);
        return;
      }

      const now = performance.now();
      const next: RenderedNumber[] = [];
      const v = vecRef.current;

      for (const item of items) {
        const startMs = item.firstRenderedAtMs ?? now;
        const elapsed = Math.max(0, now - startMs);
        if (elapsed >= item.durationMs) continue;
        const t = elapsed / item.durationMs;
        const easeOut = 1 - Math.pow(1 - t, 3);
        const fadeStart = Math.max(0, item.durationMs - item.fadeMs);
        const opacity =
          elapsed < fadeStart
            ? 1
            : Math.max(0, 1 - (elapsed - fadeStart) / Math.max(1, item.fadeMs));
        const popScale =
          item.critical && elapsed < 140
            ? 1 + 0.28 * Math.sin((elapsed / 140) * Math.PI)
            : elapsed < 90
              ? 0.85 + 0.15 * (elapsed / 90)
              : 1;

        v.set(item.worldX, item.worldY, item.worldZ);
        v.applyMatrix4(proj.matrixWorldInverse);
        v.applyMatrix4(proj.projectionMatrix);

        const sx = (v.x * 0.5 + 0.5) * proj.width + item.jitterX;
        const sy =
          (-v.y * 0.5 + 0.5) * proj.height -
          easeOut * item.risePx -
          item.stackIndex * 28;

        next.push({
          id: item.id,
          text: item.text,
          sublabel: item.sublabel,
          x: sx,
          y: sy,
          opacity,
          scale: popScale,
          color: item.color,
          fontSizePx: item.critical ? look.juice.numbers.critSizePx : look.juice.numbers.sizePx,
          critical: item.critical,
        });
      }

      setRendered(next);
      if (next.length > 0) {
        rafId = window.requestAnimationFrame(tick);
      }
    };

    const current = pruneAndGetFloatingNumbers();
    if (current.length > 0) {
      rafId = window.requestAnimationFrame(tick);
    } else {
      rafId = window.requestAnimationFrame(() => {
        setRendered((prev) => (prev.length === 0 ? prev : []));
      });
    }

    return () => {
      if (rafId) window.cancelAnimationFrame(rafId);
    };
  }, [version, projectionRef, look.juice.numbers.sizePx, look.juice.numbers.critSizePx]);

  if (rendered.length === 0) return null;

  return (
    <div
      data-testid="floating-damage-numbers"
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 z-20 overflow-hidden select-none"
    >
      {rendered.map((item) => (
        <div
          key={item.id}
          className="absolute flex flex-col items-center whitespace-nowrap tabular-nums leading-none"
          style={{
            left: `${item.x}px`,
            top: `${item.y}px`,
            opacity: item.opacity,
            transform: `translate(-50%, -100%) scale(${item.scale.toFixed(3)})`,
            color: item.color,
            fontFamily: "var(--font-display), Georgia, serif",
            fontWeight: 800,
            fontSize: `${item.fontSizePx}px`,
            textShadow: OUTLINE_SHADOW,
            letterSpacing: item.critical ? "0.04em" : "0.02em",
          }}
        >
          <span>{item.text}</span>
          {item.sublabel ? (
            <span
              style={{
                fontFamily: "var(--font-ui), sans-serif",
                fontWeight: 700,
                fontSize: "11px",
                letterSpacing: "0.08em",
                textTransform: "uppercase",
                color: "#EAE0CA",
                backgroundColor: "rgba(13, 11, 10, 0.82)",
                border: "1px solid rgba(90, 74, 56, 0.7)",
                borderRadius: "2px",
                padding: "2px 6px",
                marginTop: "4px",
                textShadow: "none",
              }}
            >
              {item.sublabel}
            </span>
          ) : null}
        </div>
      ))}
    </div>
  );
}
