# F2: adventure rewards without a Wizard

## Accepted access contract

One party-owned Wand of Magic Missiles has one player-selected bearer. Any
class is eligible. Assignment and transfer are available only in exploration,
including after completing an adventure. Acquisition leaves it unassigned so
the player chooses; older saves with no bearer do the same without refilling.
Reacquiring the reward while owning it preserves the existing stock and charges.
A destroyed wand can be earned anew. These engine adaptations were accepted by
the user on 16 September 2026.

The assigned bearer holds the wand when activating it. This retains the existing
bounded draw/stow abstraction; it does not implement general hand occupancy,
combat handoffs, or changes to weapon-set switching (F4/W7). It grants no weapon,
armor, spellcasting, or attunement proficiency.

## Ability contract

Rules source: Magic Items → Wand of Magic Missiles (p. 248), Spells → Magic
Missile, Rogue → Thief → Fast Hands, `rules/SRD_CC_v5.2.pdf`. SRD-derived
mechanics and summaries use the attribution and license in [NOTICE](../NOTICE).

| Contract row | Behavior | Source |
| --- | --- | --- |
| Identity / section / label / kind / source | Wand of Magic Missiles; sections above; item; existing `wand_magic_missiles` and 2/3-charge variants | pdf / common-sense IDs |
| Level / preparation / known | Item casts level 1–3 Magic Missile; no preparation, known-spell or class gate, no attunement requirement | pdf |
| Ownership / access | One stock, one selected bearer, exploration-only transfer, repeat reward preserves stock | user |
| Cost | Magic action; eligible level-3 Thief may use existing Fast Hands Bonus Action variants | pdf |
| Slots / spend timing | No spell slot; charges spent only on valid activation, never targeting/cancel | pdf / existing engine cancellation |
| Concentration / duration | None; instantaneous | pdf |
| Uses / recovery / destruction | 7 maximum; 1–3 per activation; 1d6+1 each dawn capped at 7; last charge rolls d20, 1 destroys | pdf |
| Ritual / components | Not a ritual; existing magic-item casting component rules retained | pdf |
| Shape / range / radius / origin | Creature targeting; 120 ft / 24 squares from bearer; no area radius | pdf / grid lock |
| Sight / valid targets / friendly fire / maximum | Existing visible-creature resolver and target lists retained; current bounded resolver puts all 3–5 darts on one hostile creature | pdf / retained W5 targeting slice |
| Preview / cancel | Backend lists; existing target cancel has no spend | common-sense |
| Resolution / save / DC / crit | Automatic hits, no attack roll, save, DC or critical | pdf |
| Damage / upcast | Each dart 1d4+1 Force; 3/4/5 darts for 1/2/3 charges | pdf |
| Healing / temporary HP / movement / conditions / terrain | n/a: damages only | pdf |
| Defenses / cover | Existing Force defenses and total-cover targeting retained; no attack-roll cover modifier | pdf / existing resolver |
| Overheal / wrong condition | n/a: neither healing nor condition removal | common-sense |
| Downed / immune / resistant / vulnerable | Existing resolver eligibility, damage and defenses retained | pdf / existing resolver |
| Partial area / overlapping areas / own area | n/a: no area | common-sense |
| Allies / enemies / scenery / empty / footprint | Existing unit targeting retained; invalid targets reject without spend; footprint does not multiply hits | common-sense / retained resolver |
| Ranged-in-melee / existing Concentration | No ranged attack disadvantage; does not replace Concentration | pdf |
| Adventure tags / AI | No tag reinterpretation; adventure grant is for party bearer only | common-sense |
| Art / reuse key / icon / travel / impact / pose | Reuse existing wand icon, Magic Missile projectile and attack pose; no new art or persistent VFX | common-sense |
| Persistence | World snapshot and saved party store bearer and charges; arena receives one projection; durable hero copies strip item grants | common-sense |

## Other rewards and equipment audit

| Reward | Quartet access and retained limits |
| --- | --- |
| Healing potions | Shared consumable stock and personal stashes already support all four classes; no Wizard restriction. |
| Mill silver / Hollowbeck payment, grave goods and Vale purse | Shared currency; survives saved-party transitions. No class requirement. |
| Mill ledger / keys / pry bar; Hollowbeck burial ledger / keys / crowbar | Authored reading, clue and obstacle consumers use party possession. No Wizard gate. |
| Rope, rations, Thieves' Tools | Existing authored obstacle, food, lock/trap consumers; the F1 Rogue owns tools and training. |
| Silver Holy Symbol / Foreman's Seal / Grey Sphere | Treasure or plot items; no invented combat powers. |
| Carried lantern | Existing authored item; general carried-light behavior is an explicit F4 limitation. |
| Curated equipment caches / actual enemy salvage | Existing party-fit selection, carrying capacity, ownership, armor-training and weapon-set controls. Studded Leather benefits the Rogue; weapons provide compatible alternatives for this quartet. Apparel is cosmetic; no invented bonuses. |

F2 feature checks do not certify the unassisted F5 adventure journeys or close
F3/F4, exhaustive class completion, or general magic-item support.

## Verification evidence

- `engine-backend/tests/test_f2_rewards.py`: 19 focused tests. Published quartet
  at level three; each class uses 1/2/3 charges; Thief spends Bonus Action only;
  acquisition uses seeded Vale combat/aftermath; transfers retain stock; real
  JsonStore reload and Hollowbeck → Mill preserve bearer/charges; last-charge
  destruction or survival, dawn refill, destroyed-party transition, legacy
  unassigned saves, invalid assignment and useful curated rewards are covered.
- `scripts/qa.py --case f2-rewards`: seed 1616, 1440×1000, yaw 0, zoom 24.
  Isolated Mill fixture contains an earned 4-charge wand and the F1 level-three
  quartet. Normal HUD assigns Ada then Shade, enters the dogs encounter,
  confirms formation, skips Alert swaps, cancels targeting without spending,
  and casts the two-charge Fast Hands variant. Result: 2 charges, Action ready,
  Bonus Action spent. Backend readback agrees; browser reports no errors.
- Playwright MCP inspection and PNG reads: `tmp/visual-checks/f2-bearer.png`,
  `f2-wand-actions.png`, `f2-fast-hands.png`; repeatable driver also captures
  `qa-3044-f2-rewards.png` and its JSON report. These are disposable evidence, not assets.
- Root `scripts/verify.py`: backend, assets, generated inventories, skill mirrors,
  TypeScript, zero-warning lint and frontend assertions. F2 is also included in
  `--browser` so hosted Verify exercises the new access path.

Hosted status is reported for the exact pushed commit in the task closeout;
older green commits do not certify this change.
