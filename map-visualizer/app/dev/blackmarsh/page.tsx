import { readFile } from "node:fs/promises";
import path from "node:path";
import { notFound } from "next/navigation";
import Link from "next/link";
import type { DistrictPresentation } from "@/components/DistrictScene";
import { Preview } from "./Preview";
import type { GameState } from "@/lib/types";
import type { CampaignView } from "@/lib/campaign";

export const dynamic = "force-dynamic";

/** Authoring evidence only; production builds expose no preview or fixture data. */
export default async function BlackmarshPreview({ searchParams }: {
  searchParams: Promise<{ scene?: string; chapter?: string }>;
}) {
  if (process.env.NODE_ENV !== "development") notFound();
  const { scene = "fresh", chapter } = await searchParams;
  const undercastle = chapter === "undercastle";
  const lowerWorks = chapter === "undercastle_l2";
  const desktop = undercastle || lowerWorks;
  const preview = lowerWorks ? "undercastle-l2" : undercastle ? "undercastle" : "blackmarsh";
  let evidence: { scenes: (DistrictPresentation & { id: string; combat?: GameState; campaign?: CampaignView })[] };
  try {
    const directory = process.env.BLACKMARSH_PREVIEW_ROOT ?? path.resolve(process.cwd(), "../tmp");
    evidence = JSON.parse(await readFile(path.join(directory, `${preview}-preview.json`), "utf8"));
  } catch {
    return <main className="p-8 text-stone-200">Generate the preview with scripts/preview_{preview.replaceAll("-", "_")}.py first.</main>;
  }
  const selected = evidence.scenes.find((row) => row.id === scene);
  if (!selected) notFound();
  // Send only this filtered snapshot, never future discoveries, to the client.
  const data: DistrictPresentation = { view: selected.view, maps: selected.maps, scene: selected.scene };
  return <div className={desktop ? "campaign-shell bg-[#100f0c] text-stone-200" : "min-h-screen bg-[#100f0c] p-4 text-stone-200 md:p-8"}>
    <div className={desktop ? "flex min-h-0 flex-1 flex-col gap-3" : "mx-auto max-w-[1440px] space-y-6"}>
      <header className="space-y-3 border-b border-stone-700 pb-4">
        <p className="text-xs uppercase tracking-[0.2em] text-amber-200">Blackmarsh · {lowerWorks ? "BM22" : undercastle ? "BM14" : "BM07"} art and discovery review</p>
        <p className="text-sm text-stone-400">Recorded backend states. Travel is disabled in this development preview.{desktop && " Later rooms use seeded encounter outcomes for art review."}</p>
        <nav aria-label="Review snapshots" className="flex flex-wrap gap-2">
          {evidence.scenes.map(({ id }) => <Link key={id} prefetch={false} href={`?scene=${id}${desktop ? `&chapter=${chapter}` : ""}`}
            aria-current={scene === id ? "page" : undefined}
            className={`rounded border px-3 py-1 text-xs ${scene === id ? "border-amber-300 text-amber-100" : "border-stone-700 text-stone-400"}`}>{id}</Link>)}
        </nav>
      </header>
      <Preview key={`${chapter}-${scene}`} data={data} desktop={desktop} combat={selected.combat} campaign={selected.campaign} />
      <footer className="max-w-4xl text-xs leading-5 text-stone-400">
        Blackmarsh text and source maps © 2011 Robert S. Conley / Bat in the Attic Games, adapted under {" "}
        <a className="underline" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
        {" "}Painted maps, scene art and opening interiors are modified or original adaptations.
        Regional and town images are illustrations; routes and discovery come from the backend.
      </footer>
    </div>
  </div>;
}
