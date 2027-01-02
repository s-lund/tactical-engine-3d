# Rules source: SRD 5.2.1

Canonical rules for this project are the **System Reference Document 5.2.1** (“SRD 5.2.1”) in `SRD_CC_v5.2.1.pdf` (Wizards of the Coast LLC). Do not implement combat, spells, monsters, or character math from memory, from the 2014 SRD 5.1, or from books that are not this file.

Official copy: https://www.dndbeyond.com/srd

## Required notice

This work includes material from the System Reference Document 5.2.1 (“SRD 5.2.1”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

That statement is also in the repo-root `NOTICE`. Keep it verbatim. Wizards asks that you **not** add any other attribution to Wizards or its parent or affiliates. You **may** say the project is “compatible with fifth edition” or “5E compatible.”

## What the license allows and forbids

- **Copyright (CC-BY-4.0):** you may copy, adapt, and ship SRD 5.2 content if the notice above is in the work, you link the license, and you say when the material was modified (`NOTICE` does that for this repo).
- **Trademarks are not licensed.** Do not brand the game, HUD, repo title, or assets as Dungeons & Dragons, D&D, or Wizards of the Coast. No official logos or trade dress.
- **Only this SRD.** Forgotten Realms lore, proper names, and rules that appear in print/D&D Beyond but **not** in `SRD_CC_v5.2.1.pdf` stay out of the engine.
- **Do not re-license the SRD.** Original engine code can use its own license later; SRD text and SRD-derived stat numbers remain CC-BY-4.0. A future project `LICENSE` must not stop recipients from using the SRD portions under CC-BY-4.0.
- **In-app credits** (the visualizer's startup-only Credits screen quoting `NOTICE`) are now shipped before any public distribution. The repo notice remains sufficient while this is a private sandbox.

## How agents must cite

When implementing or changing a mechanic:

1. Open `SRD_CC_v5.2.1.pdf` (or a text extract of that same file) and the section named in `engine-mapping.md`.
2. Cite **section title + PDF filename** in code comments, tests, and `learnings/` (example: `SRD 5.2.1 Playing the Game → Attack Rolls, rules/SRD_CC_v5.2.1.pdf`).
3. Quote only the minimum needed to implement. Do not paste chapters into `AGENTS.md` or the HUD.
4. If the PDF and a convenient memory of “5e” disagree, the PDF wins.
5. Engine-only presentation (isometric camera, sprites, REST, playback) is original; mark mechanical deviations in `PLAN.md` as unfinished SRD work, not as silent house rules.

This project is on **SRD 5.2.1** (migrated from SRD 5.2 on 2027-01-02; see `docs/srd-5.2.1-migration.md`). Do not swap the PDF without updating `NOTICE` and this file to that version’s required statement.

When a new SRD version is adopted, follow `.agents/skills/ability-creation/reference.md` → **Changing the SRD version** (retarget this pin, `NOTICE`, `AGENTS.md`, `engine-backend/AGENTS.md`, `scripts/check_invariants.py`, `StartupCredits.tsx`, and `engine-mapping.md`, then re-read shipped abilities).

## Ability pipeline

New spells, cantrips, class features, and item abilities: `.agents/skills/ability-creation/SKILL.md`. Mechanics come from **this** PDF. If the PDF is silent: grill the user when the gap changes play; otherwise common sense that does not contradict the PDF; web search last (presentation/art only — never treat a wiki or a live SRD webpage as this file).

## Pickup

Roadmap: `PLAN.md` (Phase 5 and **Next up**). System map: `engine-mapping.md`. Agent rules: `AGENTS.md`.
