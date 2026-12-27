import type { SiteMapView } from "./types";

export interface DistrictPresentation {
  view: {
    location: string;
    name: { id: string; text: string };
    description: { id: string; text: string };
    paragraphs: { id: string; text: string }[];
  };
  maps: (SiteMapView & { id: string; site: string | null })[];
  scene: { background_url: string | null; portraits: Record<string, string>; portrait_names: Record<string, string>; speaker_names?: Record<string, string>; arrival_actor?: string | null };
}
