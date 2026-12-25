# C2 combat spells and access

Closed **5 December 2026** (opened 15 September 2026). Scope: the ten classes in
PLAN.md, character levels 1–4 and all **135/135** eligible cantrips/level-1/level-2
spells (`0` missing, `0` disabled, `0` enabled defects, `0` cosmetic stubs). Rules
source: Spell Descriptions and Classes in `rules/SRD_CC_v5.2.pdf`, freshly
extracted to `tmp/c2-source.txt`. SRD material is attributed and licensed in
[NOTICE](../NOTICE).

## Accepted adaptations

The user approved all three on 15 September:

- Ignition and thunder noise affect explicitly authored objects/events. General
  environmental simulation remains W4.
- Animal Friendship's 24-hour effect persists through combat, exploration and
  saves using adventure time.
- Illusions and suggestions use explicit backend-supported choices; free-form
  interpretation remains W4.

Existing accepted rules remain: backend-owned optional Use/Skip without timeout,
individual Initiative, no resource spend on cancellation, world-XZ area previews,
and nonblocking legacy choices without resource refunds.

## Shared contract

All spell names, class lists, spell levels, casting costs, saves, damage, durations,
upcasting and condition semantics come from the named PDF entry (`pdf`). Machine
IDs are snake case; REST uses cast/arm/confirm/cancel and backend target lists
(`common-sense`, existing interface). No new frontend rules. Components use the
existing sandbox exemption (`user`). Ritual/world-only consumers remain W4.
Only legal casts spend resources; guaranteed no-effect selections are rejected
before spend (`user`, existing hybrid rule). Partial areas affect each eligible
occupant, including allies where the entry says each creature (`pdf`). Multi-cell
creatures count once if their footprint intersects (`common-sense`). Cover and
typed defenses reuse shared primitives. Concentration replaces the caster's prior
effect and ends through the existing damage/incapacitation lifecycle (`pdf`).
Area geometry is computed on the backend; preview and resolution share it.
Caster attack poses are reused; active spells require dedicated HUD icons and
appropriate impact/persistent presentation. No new character assets are needed.
Current enemy chase AI does not choose these new cast actions. No class feature
or spell is complete merely because its catalog row or art exists.

## First resolver contracts

| Spell / ID | Economy and access (pdf) | Target and resolution (pdf) | Interactions / art |
| --- | --- | --- | --- |
| Burning Hands / burning_hands | L1 Sorcerer/Wizard; Action; instantaneous; +1d6 per higher slot | Self-origin 15-ft Cone, each creature, DEX, 3d6 Fire/half | Exclude origin using existing cone convention; authored flammables ignite; flame impact, no travel/persist |
| Thunderwave / thunderwave | L1 Bard/Druid/Sorcerer/Wizard; Action; instantaneous; +1d8 per higher slot | Self-origin 15-ft Cube, CON, 2d8 Thunder/half; failed save pushes 10 ft away | Existing collision-safe forced movement; unsecured authored objects and 300-ft noise; wave impact, no persistent field |
| Faerie Fire / faerie_fire | L1 Bard/Druid; Action; Concentration 1 minute | 60 ft; 20-ft Cube; objects outlined, creatures DEX or outlined; visible targets grant attack Advantage and cannot benefit from Invisible | Initial targets keep outline after moving; newcomers do not acquire it; color choice; outline persist, no travel |
| Animal Friendship / animal_friendship | L1 Bard/Druid/Ranger; Action; 24 hours; one extra Beast per higher slot | Visible Beast within 30 ft; WIS or Charmed; caster/allied damage ends | No ownership/control conversion; source-owned lifetime; persist through saves; charm impact/status |

Healing/temporary HP, ranged-in-melee and critical hits are n/a for these four:
they use saves and do not heal. Downed/dead eligibility follows each entry and
the engine's existing legal-target contract. Charm immunity applies to Animal
Friendship; Fire/Thunder defenses apply to area damage. Adventure tags are not
SRD conditions. Optional reactions retain the existing decision policy.

## Delivery and verification

Dragon's Breath (`pdf`, named Spell Description): L2 Bonus Action, willing
Touch recipient, choose Acid/Cold/Fire/Lightning/Poison, Concentration one
minute. Recipient gains a repeatable Magic action: 15-ft Cone, DEX save, 3d6
chosen damage/half; original caster's save DC. The choice occurs before spending.
The breath action spends no further slot, affects allies in the cone and ends
with its source's Concentration. Existing Dragon's Breath icon and colored area
impact, no travel; the granted action is separate from casting the spell.

Chromatic Orb (`pdf`, named Spell Description): L1 Action, 90 ft, ranged spell
attack, choose Acid/Cold/Fire/Lightning/Poison/Thunder before the roll. 3d8 on
hit, +1d8 per higher slot. Matching d8 faces permit a leap to a different target
within 30 ft of the previous target; roll a new attack/damage, at most slot-level
leaps and never the same target twice. No Concentration. The accepted backend
decision UI chooses damage type before spending, then optional legal leap targets
after each hit. Clear path, attack defenses, critical hits and Shield remain
shared. The component exemption covers the 50-GP diamond. Dedicated icon and
the documented shared orb projectile; no persistent effect.

Web (`pdf`, named Spell Description): L2 Action, 60-ft point, 20-ft Cube,
Concentration one hour. Flat-map casts layer webs across floor cells (5-ft
depth); unsupported air spans/ceilings are outside these measured maps. Webs
are Difficult Terrain and Lightly Obscured. First entry on a turn or starting
a turn inside calls for a DEX save; failure Restrains while in that source's
webs, until Athletics Action escape, or until that source ends. No immediate
save merely because Web appears around a creature. Fire-exposed cells burn for
one round and deal 2d4 Fire to creatures starting there, then disappear. Backend
movement segments stop at entry to resolve the save before further playback;
forced movement/teleportation also enters. Independent sources do not stack
terrain cost. Floor web strands, fire color and existing Web icon are presentation.

Protection from Evil and Good (`pdf`, named Spell Description): L1, Action,
Touch, willing recipient, Concentration up to 10 minutes. Aberrations,
Celestials, Elementals, Fey, Fiends and Undead have Disadvantage on attacks
against the recipient and cannot newly Charm, Frighten or possess it. Existing
effects remain, with Advantage on subsequent saves against those sources.
No save on casting, no damage/healing or upcast improvement. The existing
component exemption applies; the consumed Holy Water economy remains W4.
Backend source types drive the protection. The current engine has no possession
resolver; the shared immunity predicate covers future declared possession.
Dedicated ward icon; touch/buff impact and persistent status, no travel.

Shield contract (`pdf`, Spell Descriptions → Shield): L1 Abjuration,
Sorcerer/Wizard, Reaction on an attack hit or Magic Missile targeting the
caster, Self, one round without Concentration; +5 AC includes the triggering
attack and expires at the start of the caster's next turn. Magic Missile deals
no damage. Critical hits remain hits. Higher slots give no additional benefit.
The accepted backend Use/Skip policy applies (`user`): retain the exact rolled
attack and its pending continuation, offer available L1/L2 slots, spend only
on Use, reject duplicate/stale choices and block unrelated actions. All current
weapon/spell attack consumers and Magic Missile share the pause mechanism.
The barrier is imperceptible (`pdf`); no projectile or new battlefield art.
The textual reaction dialog and status reuse Mage Armor's barrier icon
(`common-sense` presentation reuse); direct casting remains unavailable.

Additional named contracts (`pdf`, Spell Descriptions in the same PDF):
Acid Splash is an Action, 60-ft point/5-ft Sphere, DEX or 1d6 Acid (no damage
on success except Potent Cantrip). Poison Spray is a 30-ft ranged spell attack
for 1d12 Poison. Ray of Frost is a 60-ft ranged spell attack for 1d8 Cold and
10-ft Speed reduction until the caster's next turn starts. Chill Touch is a
touch melee spell attack for 1d10 Necrotic and prevents HP recovery until the
caster's next turn ends. All four are cantrips, no slots/Concentration; scaling
above character level 4 is outside this batch. Ray of Sickness is an Action,
L1, 60-ft ranged spell attack, 2d8 Poison and Poisoned until the caster's next
turn ends; upcast adds 1d8. Inflict Wounds is Action/L1/touch/CON, 2d10 Necrotic
or half, +1d10 per higher slot. Spare the Dying is an Action cantrip, 15 ft,
stabilizes a living creature at 0 HP without healing. False Life is Action/L1/
self, 2d4+4 temporary HP, +5 per higher slot, without Concentration. Every
attack uses typed defenses, critical dice and existing ranged-in-melee rules;
on-hit riders do not occur on Potent Cantrip misses. No travel for touch/self
effects; ranged attacks reuse the documented projectile stem until dedicated
art is verified. Existing no-spend cancel and invalid-target rules apply.

- [x] Named area/charm resolvers and persistence.
- [x] Remaining eligible combat spell audit and resolvers.
- [x] Evocation Savant, subclass grants, land and extra-cantrip choices.
- [x] Targeted regression tests, root verification and inspected isolated UI.
- [x] Capability inventory, source/access ledger and final boundary review.

## Implemented and checked so far

- Burning Hands, Thunderwave, Faerie Fire, Animal Friendship and Shatter have
  backend resolvers, access metadata, resource/target validation and regression
  tests. Animal Friendship has encounter-keyed snapshot/time persistence.
- Acid Splash, Poison Spray, Ray of Frost, Chill Touch, Ray of Sickness, Inflict
  Wounds, Spare the Dying and False Life have dedicated icons and consumers.
- Shield pauses existing weapon and spell attacks, including multi-attack spells
  and Magic Missile, without rerolls. Copyable continuations support transactional
  world rollback. The normal HUD offers slots/Skip and restores the choice on refresh.
- Web has floor geometry, entry/start saves, escape, difficult terrain, sight
  obscuration, burning cells and source cleanup. Forced pushes and dragging check
  intervening cells. Dragon's Breath grants an Action using the original caster's
  save DC and selected damage type. Chromatic Orb offers type and legal leap targets.
- Protection from Evil and Good applies source-type attack/save/condition rules.
- Savant, land and fighting-style cantrip selections are persisted and preserve
  spent resources. Extra always-prepared spells are excluded from ordinary
  preparation counts; recommendations offer replacements for legacy duplicates.

The generated [135-spell audit](c2-spell-inventory.md) lists every eligible
class-list entry, including unregistered spells. It caught a truncated `Minor`
entry; the pinned PDF names it **Minor Illusion**. A live catalog row alone still
does not certify a full spell or class journey.

### Local evidence

Isolated Python Playwright fallback was used because the official Playwright MCP
and tactical-skills servers were absent. Screenshots were opened and inspected.
No live player session was reset.

- `c2-spells-8` / `c2-spells-15`: normal Faerie Fire preview/confirmation and four
  yaws on both map sizes (ports 3037 / 3036).
- `c2-web-8` / `c2-web-15`: normal preview/confirmation, floor strands and four
  yaws on both map sizes (3041 / 3040).
- `c2-access`: Savant, Polar land and Blessed Warrior choices, backend persistence
  and no slot refunds (3042, after the always-prepared correction).
- `c2-orb`: type choice, successful first hit, matching-dice leap choice, second
  attack and single-slot spend (3043).
- `c2-breath`: self-target via portrait, Cold choice, Bonus Action/slot spent,
  Action retained, dynamic exhale grant, normal cone preview/confirmation and
  damage without another slot (3047). Original DC and cleanup have backend tests.
- `c2-protection`: portrait targeting, casting, slot spend and persistent ward
  display (3045).
- `c2-shield`: enemy attack pause, refresh recovery and slot choice resume (3046;
  scene-ready screenshot inspected).

Final root `scripts/verify.py` passed: **961 tests, three skips**. Assets,
frontend types/lint/assertions, fixture catalog, capability/importer/C2 inventories
and skill mirrors passed. The subsequent changes extend only the isolated
Dragon's Breath browser driver and its scripted dice fixture; that journey and
the fixture/inventory checks passed afterward. `git diff --check`
passed. These are local working-tree results, not hosted CI or full C2 acceptance.

### Exhaustive audit & Wave A update (27 November 2026)

See the [exhaustive 135-spell audit](c2-spell-audit.md) for the complete per-spell reconciliation against `rules/SRD_CC_v5.2.pdf` and live code (all 135 eligible L0–L2 class-list entries plus subclass, fighting-style, Magic Initiate, and species off-list grants):

- **Delivered since 15 September:** `Command` and `Alter Self` shipped in [F3](f3-class-spell-paths.md); `Magic Initiate` shipped in C1 (`srd/magic_initiate.py`); `Aid` campaign persistence and `Sorcerous Burst` 7-type choice + exploding 8s shipped in C5; `Cure Wounds` / `Healing Word` exploration casts shipped in BM18.
- **Wave A delivered (27 November 2026):** All **18** enabled-spell SRD 5.2 defects/gaps identified in the audit are now fixed and covered by `engine-backend/tests/test_c2_wave_a.py` (18 tests) + 16 existing spell/combat suites (360 tests) + `map-visualizer/lib/assets.test.ts`: `magic_weapon` (non-Concentration Touch `ally_or_self`, recast replacement), `spiritual_weapon` (20-ft move + 5-ft reach cap with atomic pre-spend check), `ray_of_enfeeblement` (STR attack/save/Athletics Disadvantage + end-of-turn repeat CON save), `dissonant_whispers` (forced Reaction flee), `heroism` (Frightened immunity + L2+ multi-target), `scorching_ray` (multi-target ray splitting), `magic_missile` (Sorcerer & Magic Initiate split defaults + Creator UI), `invisibility` (Bonus Action spell break), `hunters_mark` (free Bonus Action quarry transfer on 0 HP), `mind_spike` (upcast + anti-Hide/anti-Invisible tracking), `starry_wisp` (10-ft Dim Light + anti-Invisible until caster next turn end), `divine_smite`/`searing_smite` (critical-hit die doubling, slot-rank scaling, `searing_smite` CON save metadata), `blur` (Blindsight/Truesight immunity), `barkskin` (dedicated tests), `produce_flame`/`flame_blade` (`light_cells` wiring), and `lesser_restoration` (multi-condition player choice + Skip). Live Playwright visual inspection on isolated ports `3055`/`8055` caught and fixed 77 unbound `ABILITY_ICONS` entries in `assets_index.json` / `generated-assets.ts` so overhead & HUD status badges render painted PNG icons instead of 2-letter text fallbacks, and verified Sorcerer Creator, `Scorching Ray` multi-target arming, and `Magic Weapon` cast/badges with 0 console/network errors.
- **Wave B delivered (28 November 2026):** All **10** art-ready L2 combat spells (`warding_bond`, `pass_without_trace`, `silence`, `spike_growth`, `enhance_ability`, `calm_emotions`, `enlarge_reduce`, `flaming_sphere`, `gust_of_wind`, `moonbeam`) plus 3 dynamic later-turn controls (`move_flaming_sphere`, `redirect_gust_of_wind`, `move_moonbeam`) are now enabled and verified in `engine-backend/srd/wave_b.py`, `engine-backend/game_wave_b.py`, `engine-backend/tests/test_c2_wave_b.py` (12 tests), and `map-visualizer/components/PersistentAreas.tsx` / `BattleScene.tsx` / `BattleHUD.tsx` / `ImpactVfx.tsx`. User-approved Wave B adaptations: (1) SRD 5.2 Verbal-component flags enforced by `Silence` (`Mind Spike` and Sorcerer `Subtle Spell` bypass `Silence`; full S/M enforcement stays deferred), (2) `Calm Emotions` single mode choice per cast with Indifferent enemies holding back until they or an ally take damage, (3) `Enlarge/Reduce` expands Medium → Large to a real 2×2 grid footprint when space allows (otherwise keeps 1×1 with Large size rules) plus scaled billboard (creatures only in combat; unattended objects remain W4), and (4) `Flaming Sphere` as a persistent 1-cell blocking fire-orb hazard with 20/20-ft light, web ignition, end-of-turn burns, and Bonus Action 30-ft move/ram. Isolated Playwright visual inspection (`3056`/`8056`, real canvas clicks, 0 console/network errors) verified `Flaming Sphere` (both yaws, blocked stopping tile, `Move Flaming Sphere`), `Enlarge/Reduce` (decision modal with icon, 2×2 Large Fighter, painted badge), and `Gust of Wind` (60×10-ft Line wind streaks, `Redirect Gust of Wind`), catching and fixing four real integration defects (`blocks_movement` on scenery, `BattleHUD` `emptyAreaAllowed`, `Gust of Wind` LOS aim filtering, and decision-modal icon 404s).
- **Wave C delivered (28 November 2026):** All **11** cantrip & L1 combat spells (`resistance`, `shillelagh`, `true_strike`, `bane`, `divine_favor`, `expeditious_retreat` + `expeditious_dash`, `grease`, `hideous_laughter`, `ice_knife`, `longstrider`, `sanctuary`) are now enabled and verified in `engine-backend/srd/wave_c.py`, `engine-backend/game_wave_c.py`, `engine-backend/tests/test_c2_wave_c.py` (12 tests), `PersistentAreas.tsx` (`Grease` procedural 3D dark oil-slick mesh), `BattleHUD.tsx` (`emptyAreaAllowed`), and `ImpactVfx.tsx`. User-approved Wave C adaptations: (1) `Sanctuary` failed-WIS-save AI auto-redirect to another legal target in range (else lose attack) and player lose-attack/lose-spell with HUD badge (AoEs bypass; ends on attack, spell cast, or dealing damage), (2) `True Strike` (Radiant) and `Shillelagh` (Force) auto-pick their upgraded damage type and fall back to the weapon's normal physical type if target resists or is immune, and (3) dedicated painted 256×256 RGBA HUD icons for all 11 Wave C spells + `Ice Knife` reusing `mage_bolt` with Cold burst `ImpactVfx`. Preserved non-Concentration `Grease` areas across Concentration casts/drops (fixing `caster.area_effects = [...]` overwrites in `game.py`, `game_status.py`, and `game_wave_b.py`) and fixed `expeditious_dash` source-activation slot retention in `game_c5_slots.py`. Isolated Playwright visual inspection (`3057`/`8057`, full Title Menu → Sandbox → 4-hero custom Wave C party → Deployment → Combat flow, real canvas clicks, 0 console/page/HTTP errors) verified all 11 HUD icons, `Grease` 3D oil slick + 90° yaw + Prone slip, `Divine Favor` badge, `Sanctuary` ward & break-on-cast, and `Resistance` 11-type decision dialog & painted badge.
- **Wave D1 delivered (28 November 2026):** Shipped **7** Wave D1 spells (`darkness`, `darkvision`, `heat_metal`, `suggestion`, `jump`, `prayer_of_healing`, `levitate`) plus 3 dynamic follow-ups (`heat_metal_burn`, `jump_leap`, `levitate_altitude`) in `engine-backend/srd/wave_d.py`, `engine-backend/game_wave_d.py`, `engine-backend/adventure/world.py`, `engine-backend/adventure/resources.py`, `engine-backend/tests/test_c2_wave_d1.py` (9 tests), `PersistentAreas.tsx` (seamless wispy `DarknessCloud` shader), `BattleScene.tsx` (`Levitate` ground shadow & indigo ring under elevated billboards), `BattleHUD.tsx`, and `ImpactVfx.tsx`, plus a new painted 256×256 RGBA HUD icon for `jump.png`. User-approved Wave D1 adaptations: (1) `Heat Metal` backend classification table for metal weapons & Medium/Heavy metal armors, prompting Armor vs Weapon when a target wears/holds both (armor cannot be dropped, forcing Disadvantage; weapon drops on failed CON save), (2) `Suggestion` 3 bounded tactical choices (`Retreat`, `Stand Down`, `Drop & Withdraw`) with AI obedience and allied-damage/completion break, (3) `Levitate` flat-map + 3D elevation (`flight_altitude_feet=20`, `hover_z=2`, out of 5-ft melee reach, scenery-only climbing movement lock, dynamic `levitate_altitude` toggle, gentle 0-damage descent on Concentration end), and (4) `Prayer of Healing` disabled in combat with truthful 10-minute exploration reason and wired as a 10-minute (100-round) `WorldSession` exploration rest action granting Short Rest + `(slot)d8` HP (+ Disciple of Life) with 1/Long Rest per-creature tracking cleared on Long Rest. Isolated Playwright visual inspection (`3058`/`8058`, 0 console/page/HTTP errors) verified `Darkness` void shroud + enemy concealment + 90° yaw (catching and replacing per-tile rings with a seamless shader), `Levitate` 20-ft aloft billboard + ground ring + scenery-only reachable tiles, `Suggestion` 3-mode decision modal, `Jump` painted HUD icon + `Jump Leap` across the grid, and `Prayer of Healing` combat disabled state.
- **Spider Climb + C1 Sorcerer Subtle Spell V/S/M delivered (28 November 2026):** Shipped `spider_climb` (Touch Conc 1h, +1 creature/slot, Twinnable; authoritative Climb Speed = Speed across `Grid.climb_cost`, `botanical_navigation`, and `botanical_volume_navigation`, hands stay free) and bounded V/S/M spellcasting component enforcement (`srd/components.py`, `game_reactions.py`, `tests/test_c1_subtle_and_spider_climb.py`, isolated Playwright QA on `3059`/`8059`), closing C1 Sorcerer.
- **C2 Class Spell Access & L1→L4 Journeys delivered (28 November 2026):** Audited and fixed L1→L4 sequential advancement across all 7 caster classes (`Wizard`, `Cleric`, `Bard`, `Sorcerer`, `Druid`, `Paladin`, `Ranger`) in `tests/test_c2_class_journeys.py` (13 tests) and isolated Playwright visual QA (`3060`/`8060`): fixed L1→L2 `Blessed Warrior` / `Druidic Warrior` deferred Fighting Style cantrip selection and L3 style swap-out in both `WorldSession` and `district_progression`, fixed `produce_flame`→`hurl_flame` granting for Druidic Warrior, fixed `WorldSession` cross-adventure `spell_selection_level` persistence, extended starter-shield casting leeway in `srd/components.py` to default-equipped Druids (`sickle + shield`) until W7 draw/stow lands, wired `LevelUpPanel.tsx` Magic Initiate overlap exclusion into `SpellPicker.tsx`, landed `SpellPicker.tsx` directly on the `Fighting Style cantrips` tab when newly unlocked, and added `Evocation Savant`, `Circle of the Land`, and `Fighting Style cantrips` to `CharacterSummary.tsx`.
- **W4 Exploration & Tactical Utility Batch 1 delivered (28 November 2026):** Shipped all **7** core icon-ready W4 utility spells (`light`, `dancing_lights` + Bonus Action `move_dancing_lights` + 3D hovering golden wisps, `detect_magic` with slot + 10-min Ritual + Wizard `Ritual Adept` from spellbook + Hollowbeck lead-box shielding + combat aura/unseen-Illusion scan, `speak_with_animals` with slot + 10-min Ritual + combat `parley_beasts` SRD Influence check with rations Advantage prompt & authored Beast intel, `mage_hand` for 30-ft safe trap opening & combat dropped-weapon pickup ≤10 lb, `knock` for Mill strongbox & sluice gate with 300-ft audible knock alerting Kessel, and `find_traps` sensing Hollowbeck Crypt's spring blade while excluding M2's natural mine roof) in `srd/w4_utility.py`, `game_w4.py`, `adventure/w4_spells.py`, `adventure/lighting.py`, `WorldHUD.tsx`, `BattleHUD.tsx`, `PersistentAreas.tsx`, and `tests/test_w4_utility_spells.py` (10 tests). Also converted `Unit.last_weapon_hit_critical` to a `feature_uses`-backed property in `models.py` so BM15/BM26a recursive snapshot migration (`SCHEMA5_UNIT_DEFAULTS`) stays 100% intact. Isolated Playwright visual QA (`3061`/`8061`, 6 screenshots inspected, 0 console/page/HTTP errors) verified `Light and supplies` & `Utility spells` drawers, `Parley with Beasts` decision modal & peaceful Grain Store clear, inline Sluice Gate `Knock`, Hollowbeck Crypt `Light`/`Detect Magic`/`Find Traps`/`Mage Hand`, and dark M3 `Dancing Lights` 3D wisps + revealed rats at both yaws.
- **Wave D2 delivered (2 December 2026):** Closed the final `4` icon/sprite-gated combat spells (`goodberry` + `eat_goodberry`, `feather_fall` combat & pit-trap Reaction, `find_familiar` shared Owl familiar + `familiar_help` + Touch delivery, and `unseen_servant` + `command_unseen_servant` + Ritual safe container opening) in `srd/wave_d2.py`, `game_wave_d2.py`, `adventure/w4_spells.py`, `tests/test_c1_druid_and_wave_d2.py`, with painted HUD icons, 8-direction Owl & Unseen Servant sheets/portraits, and isolated Playwright live playtests (`3069`/`8069`, `3071`/`8071`, `3073`/`8073`).
- **W4 Batches 2 & A–E delivered (29 November – 5 December 2026):** Closed all `3` cosmetic stubs (`thaumaturgy`, `prestidigitation`, `druidcraft`) and all `28` remaining W4 utility/ritual/sensory/illusion spells: Batch A (`detect_evil_and_good`, `detect_poison_and_disease`, `identify`, `comprehend_languages`, `augury`, `locate_object`, `locate_animals_or_plants`; `tests/test_w4_batch_a.py`, Playwright `3077`/`8077`), Batch B (`purify_food_and_drink`, `create_or_destroy_water`, `mending`, `gentle_repose`, `continual_flame`, `floating_disk`, `rope_trick`; `tests/test_w4_batch_b.py`, Playwright `3078`/`8078`), Batch C (`alarm`, `arcane_lock`, `magic_mouth`, `nystuls_magic_aura`; `tests/test_w4_batch_c.py`, Playwright `3079`/`8079`), Batch D (`message`, `illusory_script`, `animal_messenger`, `detect_thoughts`, `zone_of_truth`, `enthrall`; `tests/test_w4_batch_d.py`, Playwright `3080`/`8080`), and Batch E (`elementalism`, `minor_illusion`, `disguise_self`, `silent_image` + `move_silent_image` + 3D illusion meshes; `tests/test_w4_batch_e.py`, Playwright `3081`/`8081`), each with dedicated painted 256×256 RGBA HUD icons and truthful combat/exploration availability.
- **Final C2 closeout breakdown (5 December 2026 — 135 eligible spells):** `135` verified bounded-complete (`V`), `0` enabled with audit defects (`G`), `0` enabled cosmetic stubs (`S`), `0` disabled art-ready L2 combat spells (`D1`), `0` disabled primitive-gated spells (`D2`), `0` missing art-only combat spells (`M1`), `0` missing icon/sprite-gated spells (`M2`), and `0` remaining catalog-level `W4` utility/ritual gaps. See [c2-spell-audit.md](c2-spell-audit.md) and [c2-spell-inventory.md](c2-spell-inventory.md).
- **Retained explicit boundaries:** Frozen Blackmarsh district W4 extensions, future authored NPC/guard reactions to disguises/illusions/casting, Wizard scroll transcription, C3 expanded Druid Wild Shape forms beyond Wolf, species innate spells, and L3+ spells (C5). Existing approved adaptations remain in force.
