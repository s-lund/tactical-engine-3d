# Writing & Continuity Review — Blackmarsh: Smoking Bay Exploration & Viz (L8–12)

Date: 13 December 2026
Author & Continuity Reviewer: Primary agent (same-agent writing pass and separate editorial/continuity review disclosed per `.agents/skills/text-authoring/SKILL.md`).
Catalogs covered:
- `content/text/blackmarsh_smoking_bay_slice1.yaml`
- `content/text/blackmarsh_smoking_bay_slice2.yaml`

---

## 1. Source Authority & Continuity Locks

- Setting text: *Blackmarsh* by Robert S. Conley (2011, Bat in the Attic Games, CC BY 4.0), anchored to `docs/adventures/blackmarsh/intake/extracted/Blackmarsh_Ver_11.rtf.txt` (Viz L43–46, Smoking Bay L97–98, Rumors 7/14/17 L133/L140/L143, Viz Club/Emporium L250–259, Hexes `0909` L216, `1107` L284, `1112` L286, `1816` L355, `1914` L363, `2114` L374, `2410` L386, `2416` L392, `2618` L404, `2714` L414).
- Rules authority: `rules/SRD_CC_v5.2.pdf` exclusively (no trademarks, no D&D/Wizards branding).
- **Epistemic locks checked across every line:**
  - `rumor.bm.07` never states that Lord Mazardan actually pays 1,000 gp/Viz — prose contrasts the harbor rumor (1,000 gp) with the factor's real offer (200 gp/Viz).
  - `rumor.bm.14` keeps the western Smoking Bay maelstrom & seabed treasure factual.
  - `rumor.bm.17` never treats `2618` as an invasion force; Lord Travvarn commands a single Ochre Empire search vessel looking for the lost `1816` scout ship.
  - `2410` six submerged pillars and `2714` rebuilding crystalline skeleton preserve source mystery while clearly describing the authored resonance and reconstruction stages without claiming ungrounded origin legends.
  - `1914` Sleeping Dragon Turtle always warns clearly of lethal danger before provocation and highlights quiet survey, barnacle-viz harvesting, Draconic/Aquan tribute, and withdrawal.

## 2. Speaker Profiles

- **`narrator`**: Restrained present-tense low fantasy; concrete salt, depth, light, current, and stone details; never assumes player feelings.
- **`actor.bmsb.thil`**: Thil the Cowled (102-year-old retired adventurer, Emporium & Viz Club liaison, `0913`). Dry, exact about prices, fair trade, and explorer credentials.
- **`actor.bmsb.neptar`**: King Neptar (`Ftr4`, `1107`). Grieving father of 86 mermen; solemn, dignified, bound by oath against the `0909` Maelstrom.
- **`actor.bmsb.travvarn`**: Lord Travvarn (`Ftr7`, Church of Sarrath, `2618`). Disciplined Ochre Empire myrmidon; stern, lawful, honors recovered records of his lost countrymen.
- **`actor.bmsb.azure_king`**: The Azure King (`Ftr12`, `2416`). Sovereign of 300 mermen; regal, maritime, measures outsiders by deeds toward `1107`, `0909`, and `2114`.
- **`actor.bmsb.sapphire`**: The Sapphire Enchantress (`Mu12`, `2416`). Advisor to the Azure King and current lover of the Wizard of the Isle (`1309`); precise, arcane, guarded about The Mountain That Fell.

## 3. Editorial & Aloud-Read Checklist

- Checked line lengths for narrow and desktop CRPG HUD sidebars (`1280×720` and `1440×900`).
- Verified zero trademark terms (`D&D`, `Dungeons & Dragons`, `Wizards of the Coast` outside `NOTICE`).
- Verified every asset ID matches `campaign_arcs_smoking_bay.py` and both development YAML fixtures.
- Approved SHA-256 digests computed via `scripts/text_assets.py --inspect` after full read-through.
- **Revision Pass (26 December 2026 — B3 Cleanup):** Removed `CR 17` from `bmsb2.loc.dragon_turtle_1914` and replaced `at 2410` with `The six submerged pillars` in `bmsb2.dlg.sapphire_counsel`. Same-agent revision and read-aloud continuity check disclosed; digests refreshed via `scripts/text_assets.py --inspect blackmarsh_smoking_bay_slice2`.
