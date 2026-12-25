"use client";

import { startTransition, useEffect, useMemo, useRef, useState, type ReactNode } from "react";

import { FrameButton, FrameShell } from "@/components/FrameShell";
import { CharacterPortrait } from "@/components/CharacterPortrait";
import { AppearancePicker } from "@/components/AppearancePicker";
import { createCharacter, fetchCharacterOptions, fetchSpellOptions, previewCharacter } from "@/lib/api";
import { CharacterSummary } from "@/components/CharacterSummary";
import { SpellPicker, spellSelectionComplete } from "@/components/SpellPicker";
import type {
  AbilityName,
  BackgroundCatalog,
  CharacterDraft,
  CharacterOptions,
  CharacterRecord,
  MagicInitiateAbility,
  MagicInitiateGrant,
  MagicInitiateList,
  MagicInitiateListCatalog,
  SpellChoiceView,
} from "@/lib/frame";
import { scoresStepReady } from "@/lib/scores";
import { ScoreAllocation } from "@/components/ScoreAllocation";

const STEPS = [
  "Name",
  "Species",
  "Class",
  "Background",
  "Scores",
  "Skills",
  "Equipment",
  "Spells",
  "Confirm",
] as const;

const ABILITY_SHORT: Record<AbilityName, string> = {
  strength: "STR",
  dexterity: "DEX",
  constitution: "CON",
  intelligence: "INT",
  wisdom: "WIS",
  charisma: "CHA",
};

function titleLabel(id: string): string {
  return id
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
    .replace(/\bOf\b/g, "of")
    .replace(/\bAnd\b/g, "and");
}

function emptyDraft(): CharacterDraft {
  return {
    name: "",
    species_id: "human",
    lineage: null,
    size: "medium",
    background_id: "soldier",
    background_asi: {
      mode: "plus2_plus1",
      plus2: "strength",
      plus1: "constitution",
    },
    class_id: "fighter",
    score_method: "point_buy",
    scores: null,
    skills: [],
    class_skills: [],
    expertise_skills: [],
    keen_senses_skill: "perception",
    languages: ["common", "elvish", "dwarvish"],
    class_equipment: "A",
    background_equipment: "A",
    cantrips: [],
    prepared: [],
    granted_abilities: [],
    loadout_id: "",
    divine_order: "",
    primal_order: "",
    fighting_style: "",
    subclass: "",
    magic_missile_split: false,
  };
}

interface CharacterCreatorProps {
  onBack: () => void;
  onCreated: (record: CharacterRecord) => void;
}

export function CharacterCreator({ onBack, onCreated }: CharacterCreatorProps) {
  const [options, setOptions] = useState<CharacterOptions | null>(null);
  const [draft, setDraft] = useState<CharacterDraft>(emptyDraft);
  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [retry, setRetry] = useState(0);
  const [spellError, setSpellError] = useState<string | null>(null);
  const [preview, setPreview] = useState<Awaited<ReturnType<typeof previewCharacter>> | null>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [restored, setRestored] = useState(false);
  const initializedSpells = useRef("");
  useEffect(() => {
    startTransition(() => {
    try {
      const saved = JSON.parse(sessionStorage.getItem("character-creation-v1") || "null");
      if (saved?.draft?.name != null && saved.draft.class_id && saved.draft.background_asi && Number.isInteger(saved.step)) {
        setDraft({ ...emptyDraft(), ...saved.draft });
        setStep(Math.max(0, Math.min(8, saved.step)));
        initializedSpells.current = saved.spellKey || "";
      }
    } catch { /* A corrupt or unavailable cache must not block character creation. */ }
    setRestored(true);
    });
  }, []);
  useEffect(() => {
    if (!restored) return;
    try { sessionStorage.setItem("character-creation-v1", JSON.stringify({ draft, step, spellKey: initializedSpells.current })); } catch { /* Storage may be disabled. */ }
  }, [draft, step, restored]);
  const [spellView, setSpellView] = useState<{ key: string; view: SpellChoiceView } | null>(null);
  const spellKey = `${draft.class_id}:${draft.divine_order}:${draft.primal_order}`;
  useEffect(() => {
    if (!restored) return;
    let cancelled = false;
    startTransition(() => setSpellError(null));
    void fetchSpellOptions(draft.class_id, draft.divine_order, draft.primal_order).then((view) => {
      if (cancelled) return;
      setSpellView({ key: spellKey, view });
      setSpellError(null);
      if (initializedSpells.current !== spellKey) {
        initializedSpells.current = spellKey;
        setDraft((current) => ({ ...current, ...view.recommended }));
      }
    }).catch((err) => { if (!cancelled) setSpellError(`Could not load spell choices: ${err instanceof Error ? err.message : "Connection failed"}`); });
    return () => { cancelled = true; };
  }, [draft.class_id, draft.divine_order, draft.primal_order, spellKey, retry, restored]);
  const spellChoice = { cantrips: draft.cantrips, prepared: draft.prepared, spellbook: draft.spellbook ?? [] };

  useEffect(() => {
    if (!restored) return;
    let cancelled = false;
    (async () => {
      try {
        const next = await fetchCharacterOptions();
        if (!cancelled) {
          setOptions(next); setError(null);
          setDraft((current) => {
            const klass = next.classes.find((item) => item.id === current.class_id);
            return { ...current,
              score_method: "point_buy",
              scores: current.scores ?? klass?.suggested_scores ?? null,
              fighting_style: current.fighting_style || klass?.fighting_styles.find((item) => item.selectable)?.id || "",
              divine_order: current.divine_order || klass?.divine_orders[0]?.id || "",
              primal_order: current.primal_order || klass?.primal_orders[0]?.id || "",
            };
          });
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load options");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [retry, restored]);



  const species = options?.species.find((item) => item.id === draft.species_id);
  const klass = options?.classes.find((item) => item.id === draft.class_id);
  const expertiseCount = klass?.expertise_count;
  const background = options?.backgrounds.find(
    (item) => item.id === draft.background_id,
  );
  const miList: MagicInitiateList | null =
    background?.feat === "magic_initiate_cleric"
      ? "cleric"
      : background?.feat === "magic_initiate_druid"
        ? "druid"
        : background?.feat === "magic_initiate_wizard"
          ? "wizard"
          : null;
  const miCatalog: MagicInitiateListCatalog | null =
    miList && options?.magic_initiate_options ? options.magic_initiate_options[miList] ?? null : null;
  const classSpellIds = useMemo(
    () =>
      new Set([
        ...draft.cantrips,
        ...draft.prepared,
        ...(draft.spellbook ?? []),
        ...(spellView?.view.always_prepared ?? []),
      ]),
    [draft.cantrips, draft.prepared, draft.spellbook, spellView],
  );
  const effectiveMi: MagicInitiateGrant | null = useMemo(() => {
    if (!miCatalog) return null;
    if (draft.magic_initiate && draft.magic_initiate.spell_list === miCatalog.spell_list) {
      return draft.magic_initiate;
    }
    return defaultMagicInitiate(miCatalog, classSpellIds);
  }, [miCatalog, draft.magic_initiate, classSpellIds]);
  const miOk =
    !miCatalog ||
    (!!effectiveMi &&
      effectiveMi.cantrips.length === 2 &&
      new Set(effectiveMi.cantrips).size === 2 &&
      Boolean(effectiveMi.level_1_spell) &&
      !effectiveMi.cantrips.some((id) => classSpellIds.has(id)) &&
      !classSpellIds.has(effectiveMi.level_1_spell));
  const miSpellIds = useMemo(
    () => (effectiveMi ? [...effectiveMi.cantrips, effectiveMi.level_1_spell].filter(Boolean) : []),
    [effectiveMi],
  );
  const submitDraft = useMemo<CharacterDraft>(
    () => ({
      ...draft,
      magic_initiate: miCatalog ? effectiveMi : null,
    }),
    [draft, miCatalog, effectiveMi],
  );

  useEffect(() => {
    if (step !== 8 || !restored) return;
    let cancelled = false;
    startTransition(() => { setPreview(null); setPreviewError(null); });
    void previewCharacter(submitDraft).then((result) => { if (!cancelled) setPreview(result); })
      .catch((err) => { if (!cancelled) setPreviewError(err instanceof Error ? err.message : "Could not review character."); });
    return () => { cancelled = true; };
  }, [step, submitDraft, restored, retry]);

  const lineageChoices = species
    ? species.lineages.length
      ? species.lineages
      : species.ancestries
    : [];

  const selectableClasses = useMemo(
    () => options?.classes.filter((item) => item.selectable) ?? [],
    [options],
  );

  const scoresOk =
    !options ||
    scoresStepReady(
      draft.score_method,
      draft.scores,
      options.abilities,
      options.standard_array,
      options.point_buy_costs,
      options.point_buy_points,
    );
  const backgroundAsiOk =
    draft.background_asi.mode === "plus1_all" ||
    Boolean(
      draft.background_asi.plus2 &&
        draft.background_asi.plus1 &&
        draft.background_asi.plus2 !== draft.background_asi.plus1,
    );
  const canAdvance =
    (step !== 0 || !!draft.name.trim()) &&
    (step !== 5 || ((draft.class_skills?.length ?? 0) === 0 || draft.class_skills?.length === klass?.skill_count)) &&
    (step !== 5 || !draft.expertise_skills?.length || draft.expertise_skills.length === expertiseCount) &&
    (step !== 3 || backgroundAsiOk) && (step !== 4 || scoresOk) &&
    (step !== 7 || (spellView?.key === spellKey && spellSelectionComplete(spellView.view, spellChoice) && miOk));

  function patch(update: Partial<CharacterDraft>) {
    setError(null);
    setPreview(null);
    setDraft((current) => ({ ...current, ...update }));
  }

  async function submit() {
    if (!draft.name.trim()) {
      setError("Name is required.");
      setStep(0);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const record = await createCharacter(submitDraft);
      try { sessionStorage.removeItem("character-creation-v1"); } catch { /* Storage may be disabled. */ }
      onCreated(record);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create character");
    } finally {
      setBusy(false);
    }
  }

  if (!options) {
    return (
      <FrameShell title="Create character" onBack={onBack}>
        <p className="text-sm text-zinc-400">{error ?? "Loading options…"}</p>
        {error && <FrameButton onClick={() => setRetry((value) => value + 1)}>Retry loading options</FrameButton>}
      </FrameShell>
    );
  }

  return (
    <FrameShell title={`Create character — ${STEPS[step]}`} onBack={onBack}>
      {error ? <p className="mb-3 text-sm text-red-300">{error}</p> : null}

      {step === 0 ? (
        <label className="block text-sm text-zinc-300">
          Name
          <input
            autoFocus
            value={draft.name}
            onChange={(event) => patch({ name: event.target.value })}
            className="mt-1 w-full rounded border border-zinc-600 bg-zinc-950 px-3 py-2 text-zinc-100"
          />
        </label>
      ) : null}

      {step === 1 && species ? (
        <div className="space-y-3 text-sm">
          <Field label="Species">
            <select
              value={draft.species_id}
              onChange={(event) => {
                const next = options.species.find((item) => item.id === event.target.value);
                const first = next?.lineages[0]?.id ?? next?.ancestries[0]?.id ?? null;
                patch({
                  species_id: event.target.value,
                  lineage: first,
                  size: next?.sizes[0] ?? "medium",
                  rogue_language: "",
                  expertise_skills: [],
                });
              }}
            >
              {options.species.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </Field>
          {lineageChoices.length > 0 ? (
            <Field label={species.ancestry_label || "Lineage"}>
              <select
                value={draft.lineage ?? ""}
                onChange={(event) => patch({ lineage: event.target.value || null })}
              >
                {lineageChoices.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            </Field>
          ) : null}
          {species.sizes.length > 1 ? (
            <Field label="Size">
              <select
                value={draft.size}
                onChange={(event) =>
                  patch({ size: event.target.value as CharacterDraft["size"] })
                }
              >
                {species.sizes.map((size) => (
                  <option key={size} value={size}>
                    {size}
                  </option>
                ))}
              </select>
            </Field>
          ) : null}
          {/* Character Creation: Choose Languages, rules/SRD_CC_v5.2.pdf. */}
          <fieldset className="space-y-2">
            <legend>Languages</legend>
            <p>Common is included. Choose two additional standard languages.</p>
            {[1, 2].map((slot) => (
              <label key={slot} className="block">
                Standard language {slot}
                <select
                  aria-label={`Standard language ${slot}`}
                  className="ml-2 rounded border border-zinc-600 bg-zinc-950 px-2 py-1"
                  value={draft.languages[slot] ?? ""}
                  onChange={(event) => {
                    const languages = [...draft.languages];
                    languages[slot] = event.target.value;
                    patch({ languages, rogue_language: languages.includes(draft.rogue_language ?? "") ? "" : draft.rogue_language });
                  }}
                >
                  {options.languages.filter((language) => language !== "common").map((language) => (
                    <option key={language} value={language} disabled={draft.languages[slot === 1 ? 2 : 1] === language}>
                      {titleLabel(language)}
                    </option>
                  ))}
                </select>
              </label>
            ))}
          </fieldset>
        </div>
      ) : null}

      {step === 2 && klass ? (
        <div className="space-y-3 text-sm">
          <Field label="Class">
            <select
              value={draft.class_id}
              onChange={(event) => {
                const next = options.classes.find((item) => item.id === event.target.value);
                patch({
                  class_id: event.target.value,
                  scores: draft.scores_edited ? draft.scores : next?.suggested_scores ?? draft.scores,
                  class_skills: [],
                  skills: [],
                  rogue_language: "",
                  expertise_skills: [],
                  class_equipment: "A",
                  spellbook: [],
                  cantrips: [],
                  prepared: [],
                  granted_abilities: [],
                  loadout_id: next?.default_loadout_id ?? "",
                  divine_order: next?.divine_orders[0]?.id ?? "",
                  mastery_weapons: null,
                  primal_order: next?.primal_orders[0]?.id ?? "",
                  fighting_style:
                    next?.fighting_styles.find((item) => item.selectable)?.id ?? "",
                  magic_missile_split: Boolean(next?.magic_missile_split),
                });
              }}
            >
              {selectableClasses.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </Field>
          {klass.divine_orders.length > 0 ? (
            <Field label="Divine Order">
              <select
                value={draft.divine_order}
                onChange={(event) => patch({ divine_order: event.target.value })}
              >
                {klass.divine_orders.map((item) => (
                  <option key={item.id} value={item.id} disabled={item.selectable === false}>
                    {item.name}
                    {item.reason ? ` (${item.reason})` : ""}
                  </option>
                ))}
              </select>
            </Field>
          ) : null}
          {klass.primal_orders.length > 0 ? (
            <Field label="Primal Order">
              <select
                value={draft.primal_order}
                onChange={(event) => patch({ primal_order: event.target.value })}
              >
                {klass.primal_orders.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                    {item.reason ? ` (${item.reason})` : ""}
                  </option>
                ))}
              </select>
            </Field>
          ) : null}
          {klass.fighting_styles.some((item) => item.selectable) ? (
            <Field label="Fighting Style">
              <select
                value={draft.fighting_style}
                onChange={(event) => patch({ fighting_style: event.target.value })}
              >
                {klass.fighting_styles.map((item) => (
                  <option key={item.id} value={item.id} disabled={item.selectable === false}>
                    {item.name}
                    {item.reason ? ` (${item.reason})` : ""}
                  </option>
                ))}
              </select>
            </Field>
          ) : null}
          {(klass.mastery_count ?? 0) > 0 && <fieldset className="space-y-2">
            <legend className="text-zinc-200">Weapon Mastery — choose {klass.mastery_count}</legend>
            <p className="text-sm text-zinc-400">These choices unlock mastery properties when you use those weapons.</p>
            <div className="flex flex-wrap gap-3">{(klass.mastery_options ?? []).map(weapon => {
              const picks = draft.mastery_weapons ?? klass.mastery_recommended ?? [];
              return <label key={weapon} className="flex items-center gap-1 text-sm">
                <input type="checkbox" checked={picks.includes(weapon)}
                  disabled={!picks.includes(weapon) && picks.length >= (klass.mastery_count ?? 0)}
                  onChange={() => patch({mastery_weapons: picks.includes(weapon) ? picks.filter(p => p !== weapon) : [...picks, weapon]})} />
                {weapon.replaceAll('_', ' ')}
              </label>;
            })}</div>
          </fieldset>}
          {klass.magic_missile_split ? (
            <label className="flex items-center gap-2 text-zinc-300">
              <input
                type="checkbox"
                checked={draft.magic_missile_split}
                onChange={(event) =>
                  patch({ magic_missile_split: event.target.checked })
                }
              />
              Split Magic Missile across targets
            </label>
          ) : null}
          <p className="text-xs text-zinc-500">
            {klass.cantrip_count || klass.prepare_count ? "Choose spells on the Spells step. Recommendations are editable; current combat limitations are shown beside each spell." : "This class does not choose spells at creation."}
          </p>
        </div>
      ) : null}

      {step === 3 && background ? (
        <BackgroundStep
          backgrounds={options.backgrounds}
          selected={background}
          asi={draft.background_asi}
          onPick={(item) =>
            patch({
              background_id: item.id,
              class_skills: [],
              skills: [],
              expertise_skills: [],
              background_asi: {
                mode: "plus2_plus1",
                plus2: item.abilities[0],
                plus1: item.abilities[1],
              },
              origin_feat: item.feat,
              magic_initiate: null,
            })
          }
          onAsi={(background_asi) => patch({ background_asi })}
        />
      ) : null}

      {step === 4 ? <ScoreAllocation draft={draft} options={options} onScores={(scores) => patch({ scores, scores_edited: true })} /> : null}

      {step === 5 && klass && background ? (
        <div className="space-y-2 text-sm text-zinc-300">
          <p className="text-xs text-zinc-500">
            Background gives {background.skills.map(titleLabel).join(" and ")}. Choose{" "}
            {klass.skill_count} from the class list ({draft.class_skills?.length ?? 0}/{klass.skill_count}). Leave empty to use a default set, shown on Confirm.
            Hide, Search, and mill checks roll these.
          </p>
          {draft.species_id === "elf" ? (
            <Field label="Keen Senses">
              <select
                value={draft.keen_senses_skill ?? "perception"}
                onChange={(event) => {
                  const keen = event.target.value;
                  patch({ keen_senses_skill: keen, expertise_skills: [] });
                }}
              >
                {(options.keen_senses_skills ?? ["insight", "perception", "survival"]).map(
                  (skill) => (
                    <option key={skill} value={skill}>
                      {titleLabel(skill)}
                    </option>
                  ),
                )}
              </select>
            </Field>
          ) : null}
          <div className="grid max-h-56 grid-cols-2 gap-1 overflow-y-auto">
            {klass.skill_list.map((skill) => {
              const locked = background.skills.includes(skill);
              const picks = draft.class_skills ?? [];
              const on = picks.includes(skill) || locked;
              return (
                <label key={skill} className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={on}
                    disabled={locked || (!on && picks.length >= klass.skill_count)}
                    onChange={() => {
                      const next = picks.includes(skill)
                        ? picks.filter((item) => item !== skill)
                        : [...picks, skill];
                      const proficient = [...new Set([...next, ...background.skills])];
                      patch({
                        class_skills: next,
                        expertise_skills: (draft.expertise_skills ?? []).filter((item) =>
                          proficient.includes(item),
                        ),
                      });
                    }}
                  />
                  {titleLabel(skill)}
                </label>
              );
            })}
          </div>
          {draft.class_id === "rogue" && <Field label="Thieves’ Cant — additional language">
            <p className="text-xs text-zinc-400">Thieves’ Cant is automatic. Choose another language, or choose later.</p>
            <select value={draft.rogue_language || ""} onChange={event => patch({ rogue_language: event.target.value })}>
              <option value="">Choose later</option>
              {(options?.rogue_languages ?? []).filter(key => key !== "thieves_cant" && !draft.languages.includes(key)).map(key =>
                <option key={key} value={key}>{titleLabel(key)}</option>)}
            </select>
          </Field>}
          {expertiseCount ? (
            <div className="space-y-1">
              <p className="text-xs text-zinc-500">
                Expertise: choose {expertiseCount} skills you are proficient in.
                Stealth and Sleight of Hand are the recommended pair.
              </p>
              <div className="grid max-h-40 grid-cols-2 gap-1 overflow-y-auto">
                {[...new Set([...(draft.class_skills ?? []), ...background.skills, ...(draft.species_id === "elf" ? [draft.keen_senses_skill || "perception"] : [])])].map((skill) => {
                  const picked = (draft.expertise_skills ?? []).includes(skill);
                  const atCap =
                    (draft.expertise_skills ?? []).length >= expertiseCount && !picked;
                  return (
                    <label key={`exp-${skill}`} className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={picked}
                        disabled={atCap}
                        onChange={() => {
                          const current = draft.expertise_skills ?? [];
                          const next = picked
                            ? current.filter((item) => item !== skill)
                            : [...current, skill];
                          patch({ expertise_skills: next });
                        }}
                      />
                      {titleLabel(skill)}
                    </label>
                  );
                })}
              </div>
            </div>
          ) : null}
        </div>
      ) : null}

      {step === 6 && klass && background ? (
        <div className="space-y-3 text-sm">
          <Field label="Class package">
            <select
              value={draft.class_equipment}
              onChange={(event) =>
                patch({
                  class_equipment: event.target.value as CharacterDraft["class_equipment"],
                })
              }
            >
              {klass.equipment_packages.map((pack) => (
                <option key={pack} value={pack}>
                  Package {pack}
                </option>
              ))}
            </select>
          </Field>
          <p className="text-zinc-300">{klass.equipment_details?.find((pack) => pack.id === draft.class_equipment)?.items.join(", ") ?? "Package details unavailable; retry loading options."}</p>
          <p className="text-xs text-zinc-400">Class starting gold: {klass.equipment_details?.find((pack) => pack.id === draft.class_equipment)?.gold_gp ?? "—"} gp. Final equipment and AC appear on Confirm.</p>
          <Field label="Background package">
            <select
              value={draft.background_equipment}
              onChange={(event) =>
                patch({
                  background_equipment: event.target.value as "A" | "B",
                })
              }
            >
              <option value="A">A — starting gear</option>
              <option value="B">B — {background.equipment_b_gp} gp</option>
            </select>
          </Field>
          <p className="text-xs text-zinc-400">
            {draft.background_equipment === "B"
              ? `${background.equipment_b_gp} gp added to starting gold.`
              : `Added to inventory: ${gearNames(background).join(", ")}.`}
          </p>
        </div>
      ) : null}

      {step === 7 ? (spellError ? <div role="alert" className="space-y-3 text-sm text-red-300"><p>{spellError}</p><FrameButton onClick={() => setRetry((value) => value + 1)}>Retry spell choices</FrameButton></div> : spellView?.key === spellKey
        ? <div className="space-y-6">
            <SpellPicker key={spellKey} view={spellView.view} value={spellChoice} excludedIds={miSpellIds} onChange={(value) => patch(value)} />
            {miCatalog && effectiveMi && (
              <MagicInitiatePicker
                catalog={miCatalog}
                value={effectiveMi}
                excludedIds={classSpellIds}
                onChange={(next) => patch({ magic_initiate: next })}
              />
            )}
          </div>
        : <p>Loading spell choices…</p>) : null}

      {step === 8 ? (
        <div className="space-y-2 text-sm text-zinc-300">
          <AppearancePicker draft={draft} suggested={preview?.record.kind} onChange={patch} />
          {previewError ? <div role="alert"><p className="text-red-300">{previewError}</p><FrameButton onClick={() => setRetry((value) => value + 1)}>Retry review</FrameButton></div> : !preview ? <p>Reviewing character…</p> : <CharacterSummary hero={preview.record} armorClass={preview.armor_class} />}
          {preview ? (
            <div className="h-32 w-24 overflow-hidden rounded border border-zinc-700">
              <CharacterPortrait
                kind={preview.record.kind}
                name={draft.name || "Hero"}
              />
            </div>
          ) : null}
        </div>
      ) : null}

      <div className="mt-6 flex gap-2">
        {step > 0 ? (
          <FrameButton onClick={() => setStep((value) => value - 1)}>
            Previous
          </FrameButton>
        ) : null}
        {step < STEPS.length - 1 ? (
          <FrameButton
            primary
            disabled={!canAdvance}
            onClick={() => setStep((value) => value + 1)}
          >
            Next
          </FrameButton>
        ) : (
          <FrameButton primary disabled={busy || !preview || !!previewError} onClick={() => void submit()}>
            {busy ? "Saving…" : "Create"}
          </FrameButton>
        )}
      </div>
    </FrameShell>
  );
}

function defaultMagicInitiate(
  catalog: MagicInitiateListCatalog,
  excluded: Set<string>,
): MagicInitiateGrant {
  const cantrips = catalog.cantrips
    .filter((option) => !excluded.has(option.id))
    .sort((a, b) => Number(Boolean(a.limitation)) - Number(Boolean(b.limitation)))
    .slice(0, 2)
    .map((option) => option.id);
  const spell = catalog.level_1_spells
    .filter((option) => !excluded.has(option.id))
    .sort((a, b) => Number(Boolean(a.limitation)) - Number(Boolean(b.limitation)))[0]?.id ?? "";
  return {
    spell_list: catalog.spell_list,
    ability: catalog.default_ability,
    cantrips,
    level_1_spell: spell,
  };
}

function MagicInitiatePicker({
  catalog,
  value,
  excludedIds,
  onChange,
}: {
  catalog: MagicInitiateListCatalog;
  value: MagicInitiateGrant;
  excludedIds: Set<string>;
  onChange: (next: MagicInitiateGrant) => void;
}) {
  const availableCantrips = catalog.cantrips.filter((opt) => !excludedIds.has(opt.id)).length;
  const availableL1 = catalog.level_1_spells.filter((opt) => !excludedIds.has(opt.id)).length;
  return (
    <section aria-label={catalog.label} className="space-y-4 rounded border border-amber-800/70 bg-zinc-950/70 p-4 text-sm text-zinc-300">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="font-semibold text-amber-100">{catalog.label}</h3>
          <p className="text-xs text-zinc-400">
            Choose your spellcasting ability, two cantrips, and one always-prepared level-1 spell (1 free cast per Long Rest, plus any owned spell slots). Cannot duplicate class spells.
          </p>
        </div>
        <button
          type="button"
          className="rounded border border-zinc-600 px-3 py-1 text-xs hover:bg-zinc-800"
          onClick={() => onChange(defaultMagicInitiate(catalog, excludedIds))}
        >
          Use recommended Magic Initiate
        </button>
      </div>
      {(availableCantrips < 2 || availableL1 < 1) && (
        <p role="alert" className="rounded bg-red-950 p-2 text-xs text-red-200">
          Not enough distinct wired {titleLabel(catalog.spell_list)} spells remain alongside this class build. Choose another background or class option.
        </p>
      )}
      <Field label="Spellcasting ability">
        <select
          aria-label={`${catalog.label} spellcasting ability`}
          value={value.ability}
          onChange={(event) => onChange({ ...value, ability: event.target.value as MagicInitiateAbility })}
        >
          {catalog.abilities.map((ability) => (
            <option key={ability} value={ability}>
              {titleLabel(ability)}
            </option>
          ))}
        </select>
      </Field>
      <fieldset className="space-y-2">
        <legend className="mb-1 font-semibold text-amber-100">
          {catalog.label} cantrips — {value.cantrips.length}/2
        </legend>
        <div className="max-h-48 overflow-y-auto rounded border border-zinc-700 p-2">
          {catalog.cantrips.map((option) => {
            const checked = value.cantrips.includes(option.id);
            const blocked = excludedIds.has(option.id);
            const disabled = blocked || (!checked && value.cantrips.length >= 2);
            return (
              <label key={option.id} className={`mb-1 flex items-start gap-2 rounded p-2 ${blocked ? "opacity-50" : "hover:bg-zinc-800"}`}>
                <input
                  type="checkbox"
                  checked={checked}
                  disabled={disabled}
                  aria-label={`${catalog.label} cantrip: ${option.label}`}
                  onChange={() =>
                    onChange({
                      ...value,
                      cantrips: checked
                        ? value.cantrips.filter((id) => id !== option.id)
                        : [...value.cantrips, option.id],
                    })
                  }
                  className="mt-1"
                />
                <span>
                  <span className="text-zinc-100">{option.label}</span>
                  <span className="block text-xs text-zinc-400">{option.description}</span>
                  {option.limitation && <span className="block text-xs text-amber-300">Currently unavailable in combat: {option.limitation}</span>}
                  {blocked && <span className="block text-xs text-amber-200">Already chosen in class spells.</span>}
                </span>
              </label>
            );
          })}
        </div>
      </fieldset>
      <fieldset className="space-y-2">
        <legend className="mb-1 font-semibold text-amber-100">
          {catalog.label} level-1 spell — {value.level_1_spell ? 1 : 0}/1
        </legend>
        <div className="max-h-48 overflow-y-auto rounded border border-zinc-700 p-2">
          {catalog.level_1_spells.map((option) => {
            const checked = value.level_1_spell === option.id;
            const blocked = excludedIds.has(option.id);
            return (
              <label key={option.id} className={`mb-1 flex items-start gap-2 rounded p-2 ${blocked ? "opacity-50" : "hover:bg-zinc-800"}`}>
                <input
                  type="radio"
                  name={`mi-l1-${catalog.spell_list}`}
                  checked={checked}
                  disabled={blocked}
                  aria-label={`${catalog.label} level-1 spell: ${option.label}`}
                  onChange={() => onChange({ ...value, level_1_spell: option.id })}
                  className="mt-1"
                />
                <span>
                  <span className="text-zinc-100">{option.label}</span>
                  <span className="block text-xs text-zinc-400">{option.description}</span>
                  {option.limitation && <span className="block text-xs text-amber-300">Currently unavailable in combat: {option.limitation}</span>}
                  {blocked && <span className="block text-xs text-amber-200">Already chosen in class spells.</span>}
                </span>
              </label>
            );
          })}
        </div>
      </fieldset>
    </section>
  );
}

function gearNames(background: BackgroundCatalog): string[] {
  return background.equipment_a_names?.length
    ? background.equipment_a_names
    : background.equipment_a.map(titleLabel);
}

function abilityLine(background: BackgroundCatalog): string {
  return background.abilities.map(titleLabel).join(", ");
}

function nextAsiValue(
  abilities: AbilityName[],
  current: CharacterDraft["background_asi"],
  slot: "plus2" | "plus1",
  value: AbilityName,
): CharacterDraft["background_asi"] {
  const otherSlot = slot === "plus2" ? "plus1" : "plus2";
  const otherValue = current[otherSlot];
  const nextOther =
    otherValue === value
      ? abilities.find((ability) => ability !== value) ?? otherValue
      : otherValue;
  return { ...current, [slot]: value, [otherSlot]: nextOther };
}

function BackgroundStep({
  backgrounds,
  selected,
  asi,
  onPick,
  onAsi,
}: {
  backgrounds: BackgroundCatalog[];
  selected: BackgroundCatalog;
  asi: CharacterDraft["background_asi"];
  onPick: (item: BackgroundCatalog) => void;
  onAsi: (asi: CharacterDraft["background_asi"]) => void;
}) {
  const featName = selected.feat_name || titleLabel(selected.feat);
  const toolName = selected.tool_name || titleLabel(selected.tool);
  return (
    <div className="space-y-4 text-sm">
      <div
        role="group"
        aria-label="Background"
        className="grid grid-cols-2 gap-2"
      >
        {backgrounds.map((item) => {
          const on = item.id === selected.id;
          return (
            <button
              key={item.id}
              type="button"
              aria-pressed={on}
              aria-label={item.name}
              onClick={() => onPick(item)}
              className={`rounded border px-3 py-2 text-left ${
                on
                  ? "border-zinc-400 bg-zinc-800 text-zinc-100"
                  : "border-zinc-700 bg-zinc-950 text-zinc-300 hover:border-zinc-500"
              }`}
            >
              <span className="block font-medium">{item.name}</span>
              <span className="mt-1 block text-xs text-zinc-400">
                {item.abilities.map((ability) => ABILITY_SHORT[ability]).join(" · ")}
              </span>
              <span className="mt-0.5 block text-xs text-zinc-500">
                {item.skills.map(titleLabel).join(", ")}
              </span>
            </button>
          );
        })}
      </div>

      <div className="space-y-3 rounded border border-zinc-700 bg-zinc-950 px-3 py-3">
        <p className="text-xs font-medium uppercase tracking-wide text-zinc-400">
          What {selected.name} changes
        </p>
        <Consequence
          label="Ability scores"
          status="Used in combat"
        >
          {abilityLine(selected)}. Assign +2 and +1 to two of them, or +1 to
          all three. Applied after the Scores step.
        </Consequence>
        <Consequence
          label="Skills"
          status="Used for supported skill checks"
        >
          {selected.skills.map(titleLabel).join(" and ")}
        </Consequence>
        <Consequence label="Tool" status="Stored">
          {toolName}
        </Consequence>
        <Consequence
          label="Origin feat"
          status={
            selected.feat_wired
              ? "Implemented in combat"
              : "Stored — effect not implemented"
          }
        >
          {featName}
        </Consequence>
        <Consequence
          label="Starting gear"
          status="Inventory or gold"
        >
          {gearNames(selected).join(", ")}
          {", or "}
          {selected.equipment_b_gp} gp. Chosen on the Equipment step.
        </Consequence>
      </div>

      <Field label="Ability increases">
        <select
          value={asi.mode}
          onChange={(event) =>
            onAsi({
              ...asi,
              mode: event.target.value as "plus2_plus1" | "plus1_all",
            })
          }
        >
          <option value="plus2_plus1">+2 and +1</option>
          <option value="plus1_all">+1 to all three</option>
        </select>
      </Field>
      {asi.mode === "plus2_plus1" ? (
        <div className="grid grid-cols-2 gap-2">
          <Field label="+2">
            <select
              value={asi.plus2 ?? ""}
              onChange={(event) =>
                onAsi(
                  nextAsiValue(
                    selected.abilities,
                    asi,
                    "plus2",
                    event.target.value as AbilityName,
                  ),
                )
              }
            >
              {selected.abilities.map((ability) => (
                <option key={ability} value={ability}>
                  {titleLabel(ability)}
                </option>
              ))}
            </select>
          </Field>
          <Field label="+1">
            <select
              value={asi.plus1 ?? ""}
              onChange={(event) =>
                onAsi(
                  nextAsiValue(
                    selected.abilities,
                    asi,
                    "plus1",
                    event.target.value as AbilityName,
                  ),
                )
              }
            >
              {selected.abilities.map((ability) => (
                <option key={ability} value={ability}>
                  {titleLabel(ability)}
                </option>
              ))}
            </select>
          </Field>
        </div>
      ) : (
        <p className="text-xs text-zinc-400">
          +1 to {abilityLine(selected)}.
        </p>
      )}
    </div>
  );
}

function Consequence({
  label,
  status,
  children,
}: {
  label: string;
  status: string;
  children: ReactNode;
}) {
  return (
    <div>
      <p className="flex flex-wrap items-baseline gap-x-2 text-zinc-200">
        <span>{label}</span>
        <span className="text-xs text-zinc-500">{status}</span>
      </p>
      <p className="mt-0.5 text-xs text-zinc-400">{children}</p>
    </div>
  );
}

function Field({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <label className="block text-zinc-300">
      {label}
      <div className="mt-1 [&_select]:w-full [&_select]:rounded [&_select]:border [&_select]:border-zinc-600 [&_select]:bg-zinc-950 [&_select]:px-3 [&_select]:py-2 [&_select]:text-zinc-100">
        {children}
      </div>
    </label>
  );
}
