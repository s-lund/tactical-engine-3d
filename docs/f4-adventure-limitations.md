# F4 adventure-facing contract

Scope approved 16 September 2026: make owned mundane light usable, describe
darkness and offer available sources; retain undefined Mill consequences without
inventing penalties; defer complete equipment timing to W7. See [NOTICE](../NOTICE).
This is feature evidence, not the F5 normal-play journey acceptance.

## Lighting contract (before implementation)

| Property | Contract | Source |
| --- | --- | --- |
| Identity / section | Torch, Hooded Lantern, Lamp, Oil, Tinderbox; Equipment in `rules/SRD_CC_v5.2.pdf` | pdf |
| IDs / labels / kind | `torch`, `hooded_lantern`, `lamp`; named item controls, kind item | pdf / common-sense |
| Access / level / preparation | Owned equipment; no class, level, preparation, slot, ritual or concentration requirement | pdf |
| Starting supply | Unpack the light supplies already contained in Explorer's, Dungeoneer's, Burglar's and Priest's Packs; keep remaining contents and total weight. No repeated adventure-entry refill | pdf |
| Older records | A player-selected, once-only kit (2 torches, oil, tinderbox; four pounds) is offered to older heroes with no light/pack and no prior supply marker. It is a catch-up grant, not an inferred original equipment choice | user / common-sense |
| Hallam's lantern | Treat the source's unspecified lantern as a Hooded Lantern; transfer the existing quest inventory item to a chosen hero's physical equipment | common-sense |
| Cost | Tinderbox ignition Bonus Action; extinguish oil Utilize Action; hood Bonus Action. Exploration uses the existing six-second action clock. Equipment changes stay exploration-only | pdf / user |
| Fuel / duration | Torch 600 rounds; oil 3,600 rounds per flask, paused while extinguished. No rest refill. Extinguished torches retain remaining fuel as an explicit bounded adaptation | pdf / common-sense |
| Hands / targets | Equip in a main or off hand; same hand cannot also hold a shield or weapon. Two-handed weapon needs both hands. Lighting targets the held item; no attack roll or save | pdf |
| Shape / origin / range | Torch bright 4 + dim 4 squares; lantern 6 + 6; lamp 3 + 6; lowered lantern dim 1. World-XZ radius follows bearer, blocked by scenery LOS | pdf / common-sense |
| Sight / friendly fire / maximum | All creatures share the illumination; one lit source per bearer; no damage from lighting, no automatic ignition of scenery | pdf / common-sense |
| Torch attack | Lit torch uses Attack action as Simple Melee weapon, Strength + proficiency vs AC, reach 5 feet, fixed 1 Fire on hit. No Light-property bonus attack. Unlit improvised attacks deferred | pdf |
| Damage / healing / saves / forced movement | No healing, temp HP, saving throw, forced movement, condition, upcast or terrain damage. Torch crit has no dice to double | pdf |
| Persistence / cancellation | Fuel, lit state and hood survive checkpoints and party continuity. Invalid ownership, hands, fuel, economy or playback rejects before spending. Ordinary attack cancellation spends nothing | common-sense |
| Fireplaces / objects / detection | Existing tavern peat fire can kindle held fuel in exploration. No invented fireplace, free-text spell adjudication, generic ignition or detection spell consumer | user / authored source |
| Presentation / reuse / playback | Backend world controls and darkness prose; existing warm tile illumination, weapon attack poses/playback. No new billboard or projectile; inventory supplies use text labels | common-sense |

The raw fixtures name Hallam's lantern and the tavern fire without defining a
lantern subtype. Hooded Lantern is the bounded mapping. The tavern fire is already
burning; no unlit fireplaces were invented. Source item positions and sources are
unchanged. Pack contents are exposed with an explicit action; unexposed remaining
contents stay in the pack remainder. Fighter/Sorcerer package A (and Fighter B),
Rogue A and Cleric A now include the packs their SRD entries require; unrelated
starting-equipment omissions are not certified as resolved.

| Interaction | Outcome / source |
| --- | --- |
| Overheal / cure / temp HP / concentration | n/a; mundane items do none of these |
| Downed bearer / incapacitated / transformed | Cannot operate the light; fuel still burns. Transformation suppresses held-light projection (existing melded gear boundary) |
| Torch immunity / resistance / vulnerability | Existing typed Fire damage resolver; base 1, no Strength damage modifier or critical dice |
| Allies / enemies / scenery / empty targets | Illumination benefits everyone in coverage; torch Attack uses existing enemy targeting. Generic object/fire attacks are not added |
| Partial / overlapping light areas | Union of coverage; Bright Light overrides Dim Light; an extinguished source does not remove another source |
| Multi-tile targets / origin | Existing occupied cells determine sight; source tile is included explicitly; no self damage |
| Cover / LOS | Existing cover and weapon attack rules; scenery blocks emitted light. Darkness does not block a ray to a lit target |
| Ranged-in-melee | n/a; Torch is melee |
| AI | Existing AI consumes visibility/attack modifiers; it does not independently ignite, hood or extinguish carried lights |
| Art | Ordinary weapon action UI and existing attack poses; no spell button or dedicated magical icon. World supply controls are text, persistent illumination uses existing tile overlays |

## Retained boundaries

- Full draw/stow and armor don/doff timing remain W7. Existing equipment options
  reject untrained armor; wearing it with SRD consequences is not offered.
- Mill `noise_penalty` has no authored magnitude, trigger or recipient. It stays
  inert metadata. Explicit strongbox noise and authored combat alerts still work.
- `injured_shoulder` remains a persisted narrative tag, without disadvantage,
  damage, healing requirement or invented duration. The sluice's raw-strength
  option uses a declared Strength check; generic obstacles must name a check.
- Light, Mage Hand, Detect Magic and other utility spells have no new story
  consumer. Existing keys, locks, traps, clue alternatives, loot, traversal and
  the destructible hanging lantern encounter remain supported.
- No generic climbing/falling, fire spreading, underwater fire, dropping a lit
  light onto an arbitrary map tile, or equipment-specific sprite art is promised.
- Loaded lights must be used up before physical transfer/drop; unloaded lights
  and loose fuel use ordinary equipment transfer. One loaded source of each item
  type per bearer and one actively lit source per bearer are the bounded model.
  Torch fuel pauses when extinguished (a retained adaptation); no remaining-fuel
  refill occurs on relighting. Complete simultaneous item-instance tracking is W7.
- Exploration descriptions and illustrations disclose darkness (the illustration
  dims); existing authored clue, reading and obstacle alternatives are not newly
  gated by sight. Tactical visibility, attack modifiers and Darkvision range do
  consume the light. This is not a general world perception/detection engine.

## Evidence

Sixteen focused backend cases cover pack weight/ownership, legacy supply once,
lamp oil access, Hallam assignment, fuel expiry/pause, loaded-light rejection,
hand conflicts, deployment guards, hood/radius/movement, dark enemy visibility,
typed torch attack/cancel, hanging-lantern independence, untrained armor rejection,
raw Strength and the narrative-only shoulder tag. Checkpoint JSON and the next
adventure preserve fuel and inventories.

`scripts/qa.py --case f4-lighting --frontend-port 3037 --backend-port 8037`
passes from seed 1618 at 1440×1000. It uses the exact fresh F1 records at a seeded
dark location, normal unpack/equip/ignite controls, travel into the authored
Winch Head, formation/Alert controls, torch targeting/cancel, Action extinction
and Bonus Action relighting. Readback confirms enemies disappear/reappear and
light tiles/economy agree. It does not claim a torch attack hit through the UI
or an earned route to the seeded location.

Manual Playwright MCP inspection uses `tmp/visual-checks/f4-dark.png`,
`f4-supplies.png`, `f4-map-yaw0.png`, `f4-map-yaw1.png`, and
`f4-extinguished.png`. These gitignored screenshots supplement the tracked
regression and do not constitute F5 acceptance. Full verification and exact-push
hosted CI status are reported with the delivered commit.

Final local `scripts/verify.py` passed: **1,131 backend tests, three existing
skips**, frontend TypeScript/lint/assertions, generated inventories and skill
mirrors, 818 image decodes. The F4 browser regression passed separately, and its
screenshots were visually inspected; GitHub Verify now runs that regression and
uploads the F4 screenshots on every push. `git diff --check` passed.
