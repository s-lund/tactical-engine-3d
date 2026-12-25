"use client";

import type { CharacterRecord } from "@/lib/frame";

export const characterLabel = (id: string) => id.replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

export function CharacterSummary({ hero, armorClass, showCoins = true }: { hero: CharacterRecord; armorClass?: number | null; showCoins?: boolean }) {
  const list = (values?: string[]) => values?.map(characterLabel).join(", ") || "None";
  return <div className="space-y-3 text-sm text-zinc-300">
    <p className="font-semibold text-zinc-100">{hero.name} — {characterLabel(hero.species_id)} {characterLabel(hero.class_id)}{hero.lineage ? ` (${characterLabel(hero.lineage)})` : ""}</p>
    <p>{characterLabel(hero.background_id ?? "")} · {hero.hp}/{hero.hp_max} HP{armorClass != null ? ` · AC ${armorClass}` : ""}</p>
    <dl className="grid grid-cols-3 gap-2">
      {(["strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma"] as const).map((ability) => {
        const modifier = Math.floor((hero[ability] - 10) / 2);
        return <div key={ability} className="rounded border border-zinc-700 p-2"><dt>{characterLabel(ability)}</dt><dd className="font-semibold">{hero[ability]} ({modifier >= 0 ? "+" : ""}{modifier})</dd></div>;
      })}
    </dl>
    <p>Skills: {list(hero.skills)}</p>
    <p>Expertise: {list(hero.expertise_skills)}</p>
    <p>Tools: {list(hero.tools)} · Languages: {list(hero.languages)}</p>
    {hero.origin_feat && <p>Origin feat: {characterLabel(hero.origin_feat)}</p>}
    {(() => {
      const featEntries = Object.entries(hero.advancement_feats ?? {}).sort(([a], [b]) => Number(a) - Number(b));
      if (featEntries.length > 0) {
        return <p>Feats: {featEntries.map(([lvl, feat]) => `L${lvl} ${characterLabel(feat)}`).join(", ")}</p>;
      }
      return hero.level_four_feat ? <p>Level 4 feat: {characterLabel(hero.level_four_feat)}</p> : null;
    })()}
    {[hero.subclass, hero.fighting_style, hero.divine_order, hero.primal_order, hero.hunters_prey].filter(Boolean).length > 0 && <p>Class choices: {list([hero.subclass, hero.fighting_style, hero.divine_order, hero.primal_order, hero.hunters_prey].filter((s): s is string => !!s))}</p>}
    {(() => {
      const visibleChoices = Object.entries(hero.level_choices ?? {}).filter(
        ([key]) => key !== "species_id" && key !== "species_lineage",
      );
      if (visibleChoices.length === 0) return null;
      return (
        <p>
          Advancement choices:{" "}
          {visibleChoices
            .map(([key, val]) => `${characterLabel(key)}: ${val.split(",").map((part) => characterLabel(part.trim())).join(", ")}`)
            .join(" · ")}
        </p>
      );
    })()}
    {(hero.magical_discoveries?.length ?? 0) > 0 && <p>Magical Discoveries: {list(hero.magical_discoveries)}</p>}
    {(hero.mastery_weapons?.length ?? 0) > 0 && <p>Weapon Mastery: {list(hero.mastery_weapons)}</p>}
    {(hero.metamagic_choices?.length ?? 0) > 0 && <p>Metamagic: {list(hero.metamagic_choices)}</p>}
    {hero.equipped && <p>Equipped: {list([hero.equipped.armor ?? "unarmored", hero.equipped.weapon ?? "unarmed", ...(hero.equipped.shield ? ["shield"] : [])])}</p>}
    <p>Inventory: {hero.carried?.map((item) => `${item.name}${item.qty > 1 ? ` ×${item.qty}` : ""}`).join(", ") || "Empty"}</p>
    {hero.art_prompt && <details className="rounded border border-zinc-600 p-3"><summary>Custom art request</summary>
      <p className="mt-2 whitespace-pre-wrap">{hero.art_prompt}</p>
      <a className="mt-2 inline-block underline" download={`${hero.id}-art-request.txt`}
        href={`data:text/plain;charset=utf-8,${encodeURIComponent(`Character: ${hero.name}\nCharacter ID: ${hero.id}\nCurrent kind: ${hero.kind}\nRequest: ${hero.art_prompt}\n\nGenerate only an idle South preview first. Wait for my acceptance before the eight-direction idle/attack/defend/hit sheets and 3:4 portrait. Preserve character mechanics.`)}`}>Download art request</a>
      <p className="mt-2 text-xs">Ask the agent to generate an idle South preview for character {hero.id}. Approve the preview before requesting the complete sprite set and portrait.</p>
    </details>}
    {showCoins && <p>Starting gold: {hero.gold_gp ?? 0} gp</p>}
    {!!hero.stash?.length && <p>Personal stash: {hero.stash.map((item) => item.name).join(", ")}</p>}
    {hero.spell_selection && <>{hero.spell_selection.cantrips.length > 0 && <p>Cantrips: {list(hero.spell_selection.cantrips)}</p>}
      {hero.spell_selection.spellbook.length > 0 && <p>Spellbook: {list(hero.spell_selection.spellbook)}</p>}
      {(hero.spell_selection.savant?.length ?? 0) > 0 && <p>Evocation Savant: {list(hero.spell_selection.savant)}</p>}
      {(hero.spell_selection.land?.length ?? 0) > 0 && <p>Circle of the Land: {list(hero.spell_selection.land)}</p>}
      {(hero.spell_selection.warrior_cantrips?.length ?? 0) > 0 && <p>Fighting Style cantrips: {list(hero.spell_selection.warrior_cantrips)}</p>}
      {hero.spell_selection.prepared.length > 0 && <p>Prepared spells: {list(hero.spell_selection.prepared)}</p>}</>}
    {hero.magic_initiate?.map((grant) => (
      <p key={grant.spell_list}>
        Magic Initiate ({characterLabel(grant.spell_list)}, {characterLabel(grant.ability)}): {list(grant.cantrips)}; {characterLabel(grant.level_1_spell)} (1 free/Long Rest)
      </p>
    ))}
  </div>;
}
