"use client";

import { Html } from "@react-three/drei";
import { useThree } from "@react-three/fiber";
import { useState, type PointerEvent as ReactPointerEvent } from "react";

import { knownAbilityIcon } from "@/lib/assets";
import { LOOK } from "@/lib/look.config";
import type { UnitEffectView } from "@/lib/types";

function StatusIcon({ effect }: { effect: UnitEffectView }) {
  const [failed, setFailed] = useState(false);
  const url = knownAbilityIcon(effect.icon);
  return url && !failed ? (
    // Existing game asset URLs, same as the action bar.
    // eslint-disable-next-line @next/next/no-img-element
    <img src={url} alt="" onError={() => setFailed(true)} className="h-full w-full object-cover" />
  ) : (
    <span className="text-[10px] font-bold">{effect.label.slice(0, 2).toUpperCase()}</span>
  );
}

export function UnitStatusIcons({
  effects,
  name,
  hpBar,
}: {
  effects: UnitEffectView[];
  name: string;
  hpBar?: { hp: number; hpMax: number; isHostile: boolean } | null;
}) {
  const { gl } = useThree();
  // Keep tooltip hover/focus, while ground picking still receives the original
  // screen coordinates. Status badges must not create dead tiles under them.
  const forwardPointer = (event: ReactPointerEvent) => {
    gl.domElement.dispatchEvent(
      new PointerEvent(event.type, {
        clientX: event.clientX,
        clientY: event.clientY,
        button: event.button,
        buttons: event.buttons,
        pointerId: event.pointerId,
        pointerType: event.pointerType,
      }),
    );
  };
  if (!effects.length && !hpBar) return null;
  const description = (effect: UnitEffectView) =>
    `${effect.label}${effect.remaining_rounds != null ? ` · ${effect.remaining_rounds} ${effect.remaining_rounds === 1 ? "round" : "rounds"} remaining` : ""}. ${effect.detail}`;
  const hpPct =
    hpBar && hpBar.hpMax > 0
      ? Math.max(0, Math.min(100, (hpBar.hp / hpBar.hpMax) * 100))
      : 0;

  return (
    <Html center position={[0, 0.96, 0]} zIndexRange={[30, 10]} style={{ pointerEvents: "none" }}>
      <div className="flex flex-col items-center gap-1">
        {effects.length > 0 ? (
          <div
            aria-label={`${name} statuses`}
            className="flex gap-0.5 whitespace-nowrap"
            onPointerDown={forwardPointer}
            onPointerUp={forwardPointer}
            onPointerMove={forwardPointer}
          >
            {effects.slice(0, 3).map((effect) => (
              <button
                key={effect.id}
                type="button"
                aria-label={description(effect)}
                title={description(effect)}
                style={{
                  background: "rgba(21, 18, 15, 0.9)",
                  borderColor: LOOK.palette.panelBorder,
                  color: LOOK.palette.textPrimary,
                  borderRadius: "2px",
                }}
                className="group relative flex h-5 w-5 items-center justify-center border pointer-events-auto focus:outline-2 focus:outline-[#C9A24A]"
              >
                <StatusIcon effect={effect} />
                <span
                  role="tooltip"
                  style={{
                    background: "rgba(21, 18, 15, 0.95)",
                    borderColor: LOOK.palette.panelBorder,
                    color: LOOK.palette.textPrimary,
                    borderRadius: "2px",
                  }}
                  className="pointer-events-none absolute bottom-7 left-1/2 hidden w-52 -translate-x-1/2 whitespace-normal border p-2 text-left text-xs group-hover:block group-focus-visible:block"
                >
                  {description(effect)}
                </span>
              </button>
            ))}
            {effects.length > 3 && (
              <button
                type="button"
                aria-label={effects.slice(3).map(description).join("\n")}
                title={effects.slice(3).map(description).join("\n")}
                style={{
                  background: "rgba(21, 18, 15, 0.9)",
                  borderColor: LOOK.palette.panelBorder,
                  color: LOOK.palette.textPrimary,
                  borderRadius: "2px",
                }}
                className="group relative h-5 border px-1 text-[10px] pointer-events-auto"
              >
                +{effects.length - 3}
                <span
                  role="tooltip"
                  style={{
                    background: "rgba(21, 18, 15, 0.95)",
                    borderColor: LOOK.palette.panelBorder,
                    color: LOOK.palette.textPrimary,
                    borderRadius: "2px",
                  }}
                  className="pointer-events-none absolute bottom-7 left-1/2 hidden w-56 -translate-x-1/2 whitespace-normal border p-2 text-left text-xs group-hover:block group-focus-visible:block"
                >
                  {effects.slice(3).map(description).join(" · ")}
                </span>
              </button>
            )}
          </div>
        ) : null}
        {hpBar ? (
          <div
            aria-label={`${name} HP ${hpBar.hp}/${hpBar.hpMax}`}
            style={{
              width: "42px",
              height: "5px",
              background: "rgba(21, 18, 15, 0.92)",
              border: `1px solid ${LOOK.palette.panelBorder}`,
              borderRadius: "1px",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                width: `${hpPct}%`,
                height: "100%",
                background: hpBar.isHostile ? LOOK.palette.bloodFresh : LOOK.palette.heal,
              }}
            />
          </div>
        ) : null}
      </div>
    </Html>
  );
}
