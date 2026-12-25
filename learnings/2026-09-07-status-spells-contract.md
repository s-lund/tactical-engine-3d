# Status spells and map visibility

Source: Spell Descriptions and Rules Glossary in `rules/SRD_CC_v5.2.pdf`,
read from a fresh text extraction of that exact PDF on 2026-09-07. SRD material
is covered by the attribution and license in root NOTICE.

## Shared contract

Identity/level/class access/preparation: PDF; existing class spell lists and saved
spell selection remain authoritative. These are spells, not automatic grants to
saved characters. IDs are existing catalog IDs (common-sense). Components remain
the accepted sandbox omission; ritual is n/a. Uses are spell slots, not rest-use
counters. Slots/actions are consumed only after validation; preview and Cancel
are free. Concentration replaces the caster's previous spell (PDF). Existing
side-based duration clock is retained; explicit end-of-turn saves/expiry occur at
side end. No higher than level-2 slots exist; level-1 upcasts use level-2 slots.

Backend owns affected creatures, preview cells, saves, conditions and durations.
Range uses the existing 5-foot grid. Areas intersect creature footprints once;
scenery is not a creature. Color Spray affects allies; Sleep uses an editable
creature selection. Immunities succeed/no-effect without substitutions. Dead
targets cannot be selected; these spells do not heal or resurrect. Heal caps,
temporary HP and ranged-in-melee are n/a (no healing or ranged attack rolls).
Resistance applies to Ensnaring Strike damage and poison damage. Cover modifiers
remain a separately documented engine gap. Area overlap is source-owned; removing
one source preserves others. AI respects conditions but does not gain a spell
selection policy. No terrain changes or forced movement. Sleep causes Prone and
Unconscious; waking leaves Prone. New contextual wake, escape/help and stand
controls are ordinary actions/movement, not spells.

## Per-spell differences (mechanics: PDF)

| ID / label | Level / cost | Target / range | Resolution | Duration / concentration |
|---|---|---|---|---|
| protection_from_poison / Protection from Poison | 2 / Action | creature / touch | end Poisoned; poison resistance; Advantage to avoid/end Poisoned | 1 hour / no |
| blindness_deafness / Blindness/Deafness | 2 / Action | seen creature / 120 ft | chosen Blinded or Deafened, CON; repeat at target turn end | 1 minute / no |
| ensnaring_strike / Ensnaring Strike | 1 / Bonus immediately after weapon hit | hit creature / self | STR, Large+ Advantage; Restrained, 1d6 Piercing at target turn start; action Athletics escape/help | 1 minute / yes |
| mirror_image / Mirror Image | 2 / Action | self | 3 duplicates; on hit roll d6 per duplicate, any 3+ destroys one instead; Blinded/Blindsight/Truesight ignore | 1 minute / no |
| charm_person / Charm Person | 1 / Action | seen Humanoid / 30 ft | WIS, Advantage when fighting caster/allies; Charmed/Friendly to caster; allied damage ends; awareness on end | 1 hour / no |
| color_spray / Color Spray | 1 / Action | 15-ft cone from caster | CON or Blinded | end of caster's next turn / no |
| invisibility / Invisibility | 2 / Action | creature / touch | Invisible; ends after target attack roll, damage dealt or spell cast | 1 hour / yes |
| see_invisibility / See Invisibility | 2 / Action | self | observer sees Invisible and Ethereal | 1 hour / no |
| sleep / Sleep | 1 / Action | chosen creatures in 5-ft sphere / 60 ft | WIS or Incapacitated; next turn end WIS or Unconscious; damage/shaking ends; non-sleepers/Exhaustion immunity succeed | 1 minute / yes |

Successful saves cause no condition; no critical hits or direct damage except
Ensnaring Strike's recurring dice. Protection is useful on a non-poisoned target
because it grants prevention. Recasts refresh rather than stack identical spell
benefits. Sight is observer-specific; seeing an invisible enemy in the party
camera does not give other party members magical sight. Ethereal encounters do
not currently exist; retain the sensing capability without inventing encounters.

## Presentation (user approved 2026-09-07)

Up to three status icons above combatants, overflow +N, tooltip with label and
duration; camera-readable and following movement. Invisible allies translucent;
concealed enemies reveal neither sprites nor icons. Tile preview then Confirm
for area spells, Esc cancels. Contextual wake and restraint escape/help buttons.
Existing dedicated spell icons and attack poses are reused; no projectile is
required. Area impact paints backend cells, persistent status uses icons.

## Verification tracker

- [x] Source and accepted interaction contract
- [x] Source-owned conditions and consistent rolls/targeting/AI
- [x] Nine spell resolvers and normal spell-selection access
- [x] Map status UI, area preview/selection/confirmation, contextual actions
- [x] Backend regressions and frontend checks
- [x] Isolated Playwright interaction and inspected screenshots, including yaw
- [x] Generated capabilities and PLAN reconciled

## Verification and fixes

The complete backend suite passes: 547 tests, including 30 status regressions.
Repository verification covers TypeScript, zero-warning ESLint, frontend
assertions, generated capabilities/fixtures/asset mappings and 692 image decodes.
The isolated `status-spells` fixture uses seed 1705; official Playwright MCP
operated only ports 3041/8041, viewport 1440x1000, zoom 36, yaws 0 and 3.
All screenshots below were opened and visually inspected.

- `tmp/visual-checks/status-final-area-yaw.png`: rotated Sleep sphere, three
  selected bandits; Confirm spends one slot and applies Incapacitated to all three.
- `tmp/visual-checks/status-final-sleep.png`: their subsequent failed saves apply
  Unconscious, Prone and dropped weapons; living targets use the lying-down pose.
- `tmp/visual-checks/status-final-wake.png`: Cleric moves to (8,8), then Wake on
  Bandit 3 spends the Action, removes Sleep and leaves Prone.
- `tmp/visual-checks/status-final-choice.png`: choose Blinded or Deafened after
  selecting a target; Cast: Deafened applies Deafened and spends one L2 slot.
- `tmp/visual-checks/status-final-cone.png`: backend Color Spray cone preview;
  Esc removes the preview without spending a slot or Action.
- `tmp/visual-checks/status-final-tooltip.png`: three badges plus +2 with hover
  details, selected-unit effects, translucent invisible ally. Final fresh page:
  no browser errors and no canvas asset errors.

Visual QA found badge DOM buttons intercepting ground clicks. Forwarding their
pointer coordinates to the existing canvas picker preserves hover/keyboard
tooltips and ordinary tile clicking; a click through the Invisible badge now
moves the Cleric to the requested tile and settles normally. No reachability or
grid rules moved into the frontend. Generic condition tags also exposed a
nonexistent Dodge icon URL in the selected-unit HUD: both status views now use
registered artwork only and retain readable text when art is absent.

Rules regressions caught two ownership details: elf-looking sprite kinds must
not assign saved-character ancestry, and friendly Sleep targets need the next
full side turn before their second save. Species traits derive from character
records (or explicit sandbox sheets), and Sleep records the remaining side ends.
Ending the last Sleep/Invisibility/Ensnaring source now releases its caster's
concentration; independent overlapping sources survive removal.
