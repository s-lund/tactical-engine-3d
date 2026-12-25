"use client";

import { DistrictScene, type DistrictPresentation } from "@/components/DistrictScene";
import { BattleScene } from "@/components/BattleScene";
import { useRef, useState } from "react";
import type { GameState, Vec2 } from "@/lib/types";
import { CampaignHUD } from "@/components/CampaignHUD";
import type { CampaignView } from "@/lib/campaign";

export function Preview({ data, desktop = false, combat, campaign }: { data: DistrictPresentation; desktop?: boolean; combat?: GameState; campaign?: CampaignView }) {
  const [yaw, setYaw] = useState(0);
  const stop = useRef<Vec2 | null>(null);
  if (combat) return <div className="relative min-h-0 flex-1">
    <BattleScene state={combat} rotationSteps={yaw} cancelStopRef={stop}
      onTileClick={() => undefined} onPlaybackComplete={() => undefined} />
    <div className="absolute left-3 top-3 flex gap-2">
      {[0, 1, 2, 3].map(step => <button key={step} type="button" aria-pressed={yaw === step}
        className="rounded border border-stone-500 bg-stone-950 px-3 py-2 text-amber-100"
        onClick={() => setYaw(step)}>{step * 90}°</button>)}
    </div>
  </div>;
  if (campaign) return <div className="min-h-0 flex-1 overflow-y-auto">
    <CampaignHUD data={campaign} busy={true} error={null} onIntent={() => undefined} onMenu={() => undefined} />
  </div>;
  return <div className={desktop ? "grid min-h-0 flex-1" : undefined}>
    <DistrictScene data={data} busy={true} onTravel={() => undefined} desktop={desktop} />
  </div>;
}
