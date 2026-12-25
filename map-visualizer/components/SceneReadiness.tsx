"use client";

import { useProgress } from "@react-three/drei";
import { useFrame, useThree } from "@react-three/fiber";
import { useLayoutEffect, useRef } from "react";
import { OrthographicCamera } from "three";

import { DEFAULT_ORTHO_ZOOM } from "@/components/IsometricCamera";
import type { GameState } from "@/lib/types";
import { activePlayback } from "@/lib/types";

/** Read-only QA evidence, published after the layered render pass (priority 2). */
export function SceneReadiness({
  state,
  yaw,
  defaultZoom = DEFAULT_ORTHO_ZOOM,
}: {
  state: GameState;
  yaw: number;
  defaultZoom?: number;
}) {
  const { gl } = useThree();
  const frames = useRef(0);
  const lastLoaded = useRef(-1);
  const lastViewport = useRef("");
  useLayoutEffect(() => {
    frames.current = 0;
    gl.domElement.setAttribute("data-scene-ready", "false");
    return () => {
      gl.domElement.removeAttribute("data-scene-ready");
    };
  }, [state, yaw, gl]);
  useFrame(({ camera, scene, size }) => {
    const progress = useProgress.getState();
    const mounted = new Set<string>();
    let pendingAssets = 0;
    scene.traverse((object) => {
      if (object.userData.assetPending) pendingAssets++;
      if (
        object.visible &&
        object.userData.unitId &&
        (object.userData.spriteSheet || object.userData.objectGeometry)
      ) {
        mounted.add(object.userData.unitId);
      }
    });
    const spritesCommitted = state.units
      .filter(
        (unit) =>
          !unit.concealed &&
          !((unit.kind === "monster_web" || unit.kind === "authored_object") && unit.hp <= 0),
      )
      .every((unit) => mounted.has(unit.id));
    const viewportKey = `${size.width}x${size.height}`;
    const resized = viewportKey !== lastViewport.current;
    lastViewport.current = viewportKey;
    frames.current =
      resized ||
      progress.active ||
      progress.loaded !== lastLoaded.current ||
      pendingAssets > 0 ||
      !spritesCommitted
        ? 0
        : frames.current + 1;
    lastLoaded.current = progress.loaded;
    const canvas = gl.domElement;
    canvas.setAttribute(
      "data-scene-ready",
      String(frames.current >= 2 && !progress.active && progress.errors.length === 0),
    );
    canvas.setAttribute("data-asset-errors", JSON.stringify(progress.errors));
    canvas.setAttribute("data-assets-loaded", String(progress.loaded));
    canvas.setAttribute("data-sprites-mounted", String(mounted.size));
    canvas.setAttribute("data-assets-pending", String(pendingAssets));
    canvas.setAttribute("data-playback", activePlayback(state)?.kind ?? "idle");
    canvas.setAttribute("data-playback-id", String(activePlayback(state)?.id ?? ""));
    canvas.setAttribute("data-state-revision", String(state.state_revision ?? 0));
    canvas.setAttribute("data-yaw", String(((yaw % 4) + 4) % 4));
    canvas.setAttribute("data-default-zoom", String(defaultZoom));
    canvas.setAttribute(
      "data-zoom",
      camera instanceof OrthographicCamera ? String(camera.zoom) : "",
    );
    canvas.setAttribute("data-viewport", `${size.width}x${size.height}`);
  }, 2);
  return null;
}
