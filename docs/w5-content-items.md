# W5 — Existing adventure content and items

## Wand contract

Source: Magic Items → Wand of Magic Missiles (p. 248) and Spell Descriptions →
Magic Missile, `rules/SRD_CC_v5.2.pdf`; source fixture: Hollowbeck, item.wand.

| Property | Contract | Source |
| --- | --- | --- |
| Identity / access | Wand of Magic Missiles; item; existing wizard-carried party grant; no preparation | pdf name/type; existing adaptation |
| IDs / labels | Existing one-charge ID plus `_2` and `_3`; labelled charge choices | common-sense |
| Action / slot / spend | Action; no spell slot; 1–3 charges on legal cast only | pdf |
| Level / upcast / damage | Spell level equals charges; 3/4/5 darts, each 1d4+1 Force | pdf |
| Recovery / destruction | Seven-charge cap; 1d6+1 at dawn; last charge rolls d20, destroyed on 1 | pdf |
| Duration / Concentration / ritual | Instant; no Concentration; no ritual | pdf |
| Components | Existing item casting path; no component UI | sandbox lock |
| Shape / origin / range | Creature, caster origin, 120 feet / 24 squares; no radius | pdf / grid lock |
| Sight / targets / friendly fire | Preserve current visible hostile, single-creature targeting | existing bounded adaptation |
| Attack / save / DC / crit | Automatic hits; no attack, save, DC, crit or melee disadvantage | pdf |
| Defenses / cover | Existing Force defenses and visibility resolver | pdf / existing resolver |
| Heal / temp HP / cure / conditions / movement / terrain | n/a: damage only | pdf |
| Invalid / empty / scenery / downed targets | Existing legal-target list rejects before spend | common-sense |
| Partial area / self-area / overlapping areas | n/a: single creature, no area | existing targeting adaptation |
| Footprints | Existing footprint-aware range and LOS | common-sense |
| Concentration already active / adventure tags | No replacement; existing damage checks; no tag conversion | pdf / existing engine |
| AI | No new AI item choice | common-sense scope |
| Preview / cancel | Backend target lists; existing cancel without spend | common-sense |
| Art / playback | Reuse wand icon, mage_bolt travel, attack pose and hit reaction; no persist | common-sense |

This completes charge selection, not general item ownership/attunement or arbitrary
Magic Missile dart allocation. Existing rules adaptations remain bounded.

## Narrative audit

Mill Part 5 authorizes filling narrative gaps left of the IR. Existing room seeds,
Wren facts and runtime fallback narration are retained or expanded in the fixture.
Kessel's river-bound condition and the eleven illicit crossings get authored
explanations. Completion vignettes distinguish death/departure and Wren's
food/promise/unaided routes, alongside the existing automatic 80-silver settlement.
The loft has no contents or rewards. No new combat statistics or quest gates.

Wren's vignettes report her surviving condition and whether an escort was promised;
they do not silently complete an escort or heal her ankle. The existing runtime's
automatic commission payment is retained, not replaced by an invented reeve visit.

## Source-specific item audit

| Source items | Result |
| --- | --- |
| Mill pry bar, strongbox key | Existing sluice/strongbox alternatives retained; quiet key and chain/pry-bar routes remain covered. No equipment conversion. |
| Mill ledger | Authored crossings now readable from IR; existing peaceful resolution and discovery flag retained. |
| Mill wheel-key | Existing Kessel-resolution gate and one-time wheel restoration/payment retained. |
| Mill sixty silver, foreman's seal | Existing currency/treasure roles retained. The source gives the seal no magic effect. |
| Hollowbeck crypt/pen keys and crowbar | Existing access/rescue/roof-gap alternatives retained. |
| Hollowbeck burial ledger | Restored source `know.merle_fenn` on reading; persists across saves. The existing Name Merle Fenn option now enforces its declared knowledge prerequisite. |
| Hollowbeck grave goods, holy symbol, Vale purse | Existing treasure/currency roles retained. The silver holy symbol has a treasure value, not an authored combat power. |
| Hollowbeck healing potions | Existing shared/personal consumable resolver retained; no second stock or new healing rule. |
| Hollowbeck wand | 1/2/3-charge choices resolve 3/4/5 darts; Action, slot independence, last-charge destruction and dawn behavior retained. |
| Hollowbeck grey sphere | Source explicitly supplies no mechanical effect or value. Stone-door refusal remains intentional. |
| Hollowbeck carried lantern | Acquisition/stock exists, but inventory possession does not drive a general carried-light source. This remains W3/W4 environment/utility work, not a certified item effect. |
| Hanging lantern props | Existing destructible arena props turn on `arena_dark` when all are destroyed. This bounded arena behavior does not certify a general lighting system. |

Sources: `story/fixture-drowned-mill.md` Parts 1/5;
`story/fixture-hollowbeck.md` Part 2 items and Part 6 reward notes;
`docs/equipment-rewards.md` accepted equipment adaptations. Existing wizard party
mapping and single-target wand use remain bounded; this is not a new general magic
item equipping or ownership system.

## Verification

- Root `scripts/verify.py`: **832 passed, 3 skipped**; assets, generated inventories,
  skill mirrors, TypeScript, lint and frontend assertions passed.
- Focused W5/Mill/Hollowbeck suites: **66 passed**, covering alternative Mill routes,
  peaceful arena avoidance, quiet key access, water and wheel gates, conditional
  endings, once-only payment/reload, wand damage/spend/destruction, and ledger access.
- Official Playwright MCP on isolated 3056/8056: three labelled wand choices and
  corrected automatic-hit preview inspected at 1400×900, default yaw. Both Kessel
  completion branches were loaded from disposable pre-restoration checkpoints
  (scripted rolls of 20); the actual wheel-key control produced the matching epilogue
  and settlement. This is focused browser evidence, not a new full R3 journey.
- Screenshots inspected: `tmp/visual-checks/w5-wand.png`, `w5-epilogue.png`,
  `w5-epilogue-dead.png`, `w5-ledger.png`. Epilogue/document text uses the existing scrollable log.
- A final prose-only adjustment made the wheel-pit description remain accurate
  after either resolution. No new artwork was necessary.
- No push was requested; there is no hosted Verify result for these changes.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
