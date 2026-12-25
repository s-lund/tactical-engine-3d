# Level 1 Dwarf Acolyte Cleric kit — ability contracts

Canonical PDF: `rules/SRD_CC_v5.2.pdf` (pin: `rules/README.md`). Legal: repo-root `NOTICE` / CC-BY-4.0. Grill answers locked 2026-08-22. Do not re-grill.

Sandbox duration clock (`user`): each End Turn cycle = 1 round (~6 seconds). Decrement / check expiry at the **start of the caster’s side**. Guiding Bolt Advantage: rest of this player side + next full player side.

Components V/S/M ignored (`user` sandbox lock). Cover math unimplemented — do not fake Half Cover +2. Ritual n/a.

---

## Divine Order: Protector (`divine_order_protector`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | Divine Order (Protector) | `pdf` |
| SRD section | Classes → Cleric → Level 1: Divine Order, `rules/SRD_CC_v5.2.pdf` | `pdf` |
| Machine `id` | `divine_order_protector` | `common-sense` |
| English `label` | Divine Order: Protector | `pdf` |
| Kind | `class_feature` | `pdf` |
| Source | Cleric level 1 | `pdf` |
| Level | 1 | `pdf` |
| Prepared vs known vs always-on | always-on choice (Protector, not Thaumaturge) | `pdf` + `user` |
| `reuse_key` | n/a (sheet flag, no stem) | `common-sense` |
| Cost | n/a (passive training) | `pdf` |
| Slot level | n/a | `pdf` |
| When slot consumed | n/a | `pdf` |
| Concentration | no | `pdf` |
| Duration | n/a | `pdf` |
| Uses per rest | n/a | `pdf` |
| Ritual | n/a | `user` |
| Components V/S/M | n/a | `user` |
| Shape | n/a (training) | `pdf` |
| Range | n/a | `pdf` |
| Radius / length | n/a | `pdf` |
| Origin | n/a | `pdf` |
| LOS | n/a | `pdf` |
| Valid targets | n/a | `pdf` |
| Friendly fire | n/a | `pdf` |
| Max targets | n/a | `pdf` |
| Preview lists | n/a | `common-sense` |
| Cancel | n/a | `common-sense` |
| Attack vs save vs auto | n/a | `pdf` |
| Save DC | n/a | `pdf` |
| Save ability | n/a | `pdf` |
| Success | n/a | `pdf` |
| Crit | n/a | `pdf` |
| Damage / heal | n/a. Grants Martial weapons + Heavy armor training. Sandbox gear stays Chain Shirt + Shield + Mace; extra training unused until gear changes. Not an extra cantrip (Thaumaturge). | `pdf` + `user` |
| Heal cap | n/a | `pdf` |
| Temp HP | n/a | `pdf` |
| Forced movement / conditions | n/a | `pdf` |
| Terrain | n/a | `pdf` |
| Resist / vuln / immune | n/a | `pdf` |
| Cover | n/a | `pdf` |
| HUD icon | n/a (no extra button unless always-on indicator on the sheet) | `user` |
| Travel / impact / persist | n/a | `common-sense` |
| Caster pose | n/a | `common-sense` |
| Demo init | n/a | `common-sense` |

Interactions: overheal n/a; wrong condition n/a; downed n/a; immune n/a; partial area n/a; ally/enemy n/a; footprint n/a; own area n/a; ranged-in-melee n/a; concentration n/a; overlapping n/a; adventure tags n/a; enemy AI no.

---

## Sacred Flame (`sacred_flame`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | Sacred Flame | `pdf` |
| SRD section | Spell Descriptions → Sacred Flame, `rules/SRD_CC_v5.2.pdf` | `pdf` |
| Machine `id` | `sacred_flame` | `common-sense` |
| English `label` | Sacred Flame | `pdf` |
| Kind | `cantrip` | `pdf` |
| Source | Cleric spell list (recommended L1) | `pdf` |
| Level | 0 | `pdf` |
| Prepared vs known vs always-on | known cantrip | `pdf` |
| `reuse_key` | new column impact; not `fire_bolt` | `common-sense` |
| Cost | Action | `pdf` |
| Slot level | 0 | `pdf` |
| When slot consumed | n/a (cantrip) | `pdf` |
| Concentration | no | `pdf` |
| Duration | Instantaneous | `pdf` |
| Uses per rest | n/a | `pdf` |
| Ritual | n/a | `user` |
| Components V/S/M | ignored | `user` |
| Shape | one creature you can see | `pdf` |
| Range | 60 ft → 12 squares | `pdf` + grid lock |
| Radius / length | n/a | `pdf` |
| Origin | caster | `pdf` |
| LOS vs line of effect | “you can see” → attack-time LOS (`los.py`). Total Cover cannot be targeted (Spells → Targets). | `pdf` |
| Valid targets | a creature (sandbox: living non-scenery other than empty tiles) | `pdf` + `common-sense` |
| Friendly fire | PDF allows any seen creature; sandbox lists hostiles | `common-sense` |
| Max targets | 1 | `pdf` |
| Preview lists | `strike_tiles` + `attackable_unit_ids` | `common-sense` |
| Cancel | Esc / empty ground / Cancel = no spend | `common-sense` |
| Attack vs save vs auto | Dexterity saving throw | `pdf` |
| Save DC | `8 + PB + WIS` (sandbox cleric 8+2+3 = **13**) | `pdf` |
| Save ability | Dexterity | `pdf` |
| Success | none (no damage) | `pdf` |
| Crit | n/a (not an attack roll) | `pdf` |
| Damage | fail: 1d8 Radiant. Cantrip upgrade at 5/11/17 not in sandbox L1. | `pdf` |
| Heal cap | n/a | `pdf` |
| Temp HP | n/a | `pdf` |
| Forced movement / conditions | n/a | `pdf` |
| Terrain | n/a | `pdf` |
| Resist / vuln / immune | not live | `pdf` (gap) |
| Cover | target gains **no** benefit from Half or Three-Quarters Cover for this save. Engine cover math still unimplemented — do not fake +2. | `pdf` |
| HUD icon | always | `common-sense` |
| Travel | **none** (not a bolt) | `pdf` + taxonomy |
| Impact | column/beam from above | `user` + taxonomy |
| Persist | n/a | `pdf` |
| Caster pose | reuse `attack` | `common-sense` |
| Demo | `?check=sacred_flame` → `sacred_flame_demo=1` | `common-sense` |

Interactions: overheal n/a; wrong condition n/a; downed: still a creature — legal, can finish them; immune n/a; partial area n/a; scenery/empty refuse; footprint origin cell; caster not in own area; ranged-in-melee **does not** apply (save, not ranged attack); concentration n/a; overlapping n/a; adventure tags n/a; enemy AI no.

---

## Guidance (`guidance`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | Guidance | `pdf` |
| SRD section | Spell Descriptions → Guidance, `rules/SRD_CC_v5.2.pdf` | `pdf` |
| Machine `id` | `guidance` | `common-sense` |
| English `label` | Guidance | `pdf` |
| Kind | `cantrip` | `pdf` |
| Source | Cleric spell list (recommended) | `pdf` |
| Level | 0 | `pdf` |
| Known cantrip | yes | `pdf` |
| `reuse_key` | n/a (no travel) | `common-sense` |
| Cost | Action | `pdf` |
| Slot | 0 | `pdf` |
| Slot consumed | n/a | `pdf` |
| Concentration | yes | `pdf` |
| Duration | up to 1 minute → **10** End Turn cycles | `pdf` + `user` |
| Uses per rest | n/a | `pdf` |
| Ritual | n/a | `user` |
| Components | ignored | `user` |
| Shape | willing creature you touch | `pdf` |
| Range | Touch → adjacent (Chebyshev 1), self legal | `pdf` + `common-sense` |
| Radius | n/a | `pdf` |
| Origin | caster | `pdf` |
| LOS | touch | `pdf` |
| Valid targets | willing creature (sandbox: ally or self) | `pdf` + `user` |
| Friendly fire | n/a (willing) | `pdf` |
| Max targets | 1 | `pdf` |
| Preview | `strike_tiles` + `attackable_unit_ids` | `common-sense` |
| Cancel | no spend | `common-sense` |
| Resolution | auto; choose a **skill**; +1d4 to ability checks using that skill until it ends. **Not** +1d4 attacks/saves (that is Bless). | `pdf` |
| Save DC | n/a | `pdf` |
| Crit | n/a | `pdf` |
| Damage / heal | n/a | `pdf` |
| Cover | n/a | `pdf` |
| HUD icon | always (keep the button) | `user` |
| Travel | n/a | taxonomy |
| Impact | n/a if disabled | taxonomy |
| Persist | would be buff chrome if a skill check existed | taxonomy |
| Caster pose | reuse `attack` | `common-sense` |
| Demo | `?check=guidance` | `common-sense` |

Combat sandbox has no skill checks. Hybrid no-op: **refuse before spend**, English `reason`: “No skill checks in this fight.” Do not apply a fake attack/save bonus.

---

## Thaumaturgy (`thaumaturgy`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | Thaumaturgy | `pdf` |
| SRD section | Spell Descriptions → Thaumaturgy, `rules/SRD_CC_v5.2.pdf` | `pdf` |
| Machine `id` | `thaumaturgy` | `common-sense` |
| English `label` | Thaumaturgy | `pdf` |
| Kind | `cantrip` | `pdf` |
| Source | Cleric spell list (recommended) | `pdf` |
| Level | 0 | `pdf` |
| Known | yes | `pdf` |
| `reuse_key` | n/a | `common-sense` |
| Cost | Action | `pdf` |
| Slot | 0 | `pdf` |
| Concentration | no (duration up to 1 minute on some options; not C) | `pdf` |
| Duration | up to 1 minute / instantaneous by option | `pdf` |
| Shape | point / self within range | `pdf` |
| Range | 30 ft → 6 squares | `pdf` |
| Valid targets | a point within range (Phantom Sound) | `pdf` |
| Max targets | one effect; up to three 1-minute effects if recast | `pdf` |
| Preview | self-cast; no unit list required | `common-sense` |
| Resolution | manifest one listed minor wonder. Combat sandbox has no doors/flames/Intimidation skill checks. **Phantom Sound** is honestly representable: instantaneous sound from the caster’s tile, combat-log English, no invented mechanics. | `pdf` + `common-sense` |
| HUD icon | always | `user` |
| Travel | n/a | taxonomy |
| Impact | brief (sound) | `common-sense` |
| Persist | n/a for Phantom Sound | `pdf` |
| Demo | `?check=thaumaturgy` | `common-sense` |

Not a no-op: the sound is the effect. Keep enabled unless Action spent.

---

## Bless (`bless`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | Bless | `pdf` |
| SRD section | Spell Descriptions → Bless, `rules/SRD_CC_v5.2.pdf` | `pdf` |
| Machine `id` | `bless` | `common-sense` |
| English `label` | Bless | `pdf` |
| Kind | `spell` | `pdf` |
| Source | Cleric prepared L1 (recommended) | `pdf` |
| Level | 1 | `pdf` |
| Prepared | yes (4 prepared; this is one) | `pdf` |
| `reuse_key` | persist chrome | `common-sense` |
| Cost | Action | `pdf` |
| Slot level | 1 | `pdf` |
| When slot consumed | legal confirm only; never on cancel / toggle | `pdf` + `user` |
| Concentration | yes | `pdf` |
| Duration | up to 1 minute → **10** End Turn cycles | `pdf` + `user` |
| Uses per rest | 2 first-level slots (L1 Cleric Features table) | `pdf` |
| Ritual | n/a | `user` |
| Components | ignored (Holy Symbol 5+ GP listed) | `user` |
| Shape | up to three creatures within range | `pdf` |
| Range | 30 ft → 6 squares | `pdf` |
| Origin | caster | `pdf` |
| LOS | clear path; Total Cover cannot be targeted | `pdf` |
| Valid targets | creatures; HUD: allies/self in range | `pdf` + `user` |
| Friendly fire | n/a | `pdf` |
| Max targets | 3 at L1 (upcast +1/slot; L1 only, no upcast) | `pdf` + `user` |
| Preview | `strike_tiles` + `attackable_unit_ids`; selected membership backend-owned | `user` |
| Cancel | no spend | `user` |
| Resolution | auto. Each target adds **1d4** to attack rolls and saving throws until it ends. Same spell does not stack (Combining Spell Effects). | `pdf` |
| Save / attack | n/a to cast | `pdf` |
| Cover | gap | `pdf` |
| HUD | click up to three, then confirm | `user` |
| Travel | n/a | taxonomy |
| Impact | buff | taxonomy |
| Persist | unit/tile chrome from backend conditions | `user` |
| Demo | `?check=bless` | `common-sense` |

Replacing an existing Concentration spell is legal (Rules Glossary → Concentration: you lose the previous the moment you start casting another Concentration spell).

---

## Cure Wounds (`cure_wounds`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | Cure Wounds | `pdf` |
| SRD section | Spell Descriptions → Cure Wounds; Playing the Game → Healing; Dropping to 0 Hit Points, `rules/SRD_CC_v5.2.pdf` | `pdf` |
| Machine `id` | `cure_wounds` | `common-sense` |
| English `label` | Cure Wounds | `pdf` |
| Kind | `spell` | `pdf` |
| Source | Cleric prepared L1 | `pdf` |
| Level | 1 | `pdf` |
| `reuse_key` | heal impact, no bolt | `common-sense` |
| Cost | Action | `pdf` |
| Slot | 1; spend on legal cast only | `pdf` |
| Concentration | no | `pdf` |
| Duration | Instantaneous | `pdf` |
| Shape | creature you touch | `pdf` |
| Range | Touch → adjacent or self | `pdf` + `common-sense` |
| Valid targets | a creature (sandbox: ally or self) | `pdf` + `common-sense` |
| Max targets | 1 | `pdf` |
| Resolution | auto heal **2d8 + spellcasting ability modifier** (WIS). Healing: add to current HP; cannot exceed HP maximum (excess lost). Temp HP not mixed in. | `pdf` |
| Heal cap | `min(rolled, hp_max - hp)` | `pdf` + `common-sense` |
| Downed (`hp <= 0`) | restoring any HP ends Unconscious in the PDF. Death saves are not live. This spell restores HP — if hp was 0, raising hp above 0 stands them up. Not Spare the Dying (stabilize at 0). | `pdf` |
| Hybrid no-op | full HP → refuse before spend | `user` / skill lock |
| HUD icon | always | `common-sense` |
| Travel | n/a | taxonomy |
| Impact | heal flash on target | taxonomy |
| Persist | n/a | `pdf` |
| Demo | `?check=cure_wounds` | `common-sense` |

---

## Guiding Bolt (`guiding_bolt`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | Guiding Bolt | `pdf` |
| SRD section | Spell Descriptions → Guiding Bolt, `rules/SRD_CC_v5.2.pdf` | `pdf` |
| Machine `id` | `guiding_bolt` | `common-sense` |
| English `label` | Guiding Bolt | `pdf` |
| Kind | `spell` | `pdf` |
| Source | Cleric prepared L1 | `pdf` |
| Level | 1 | `pdf` |
| Cost | Action | `pdf` |
| Slot | 1 | `pdf` |
| Concentration | no | `pdf` |
| Duration | 1 round (Advantage until end of caster’s next turn) | `pdf` |
| Clock | rest of this player side + next full player side; also consumed by the next attack roll against the target | `pdf` + `user` |
| Shape | one creature | `pdf` |
| Range | 120 ft → 24 squares | `pdf` |
| LOS | yes (spell attack) | `pdf` |
| Valid targets | a creature (sandbox: living hostile) | `pdf` + `common-sense` |
| Max targets | 1 | `pdf` |
| Resolution | ranged **spell attack** (d20 vs AC, +WIS+PB). Hit: 4d6 Radiant + next attack roll against that target has Advantage. Miss: overshoot one tile. | `pdf` |
| Crit | attack rolls only; double dice | `pdf` |
| Ranged-in-melee Disadvantage | yes (ranged attack) | `pdf` |
| Cover | unimplemented; do not fake | `pdf` (gap) |
| HUD icon | always | `common-sense` |
| Travel | bolt of light (new stem; not `fire_bolt` flames) | `user` |
| Impact | hit/defend on target | taxonomy |
| Persist | Advantage mark until consumed/expiry | `pdf` |
| Demo | `?check=guiding_bolt` | `common-sense` |

---

## Shield of Faith (`shield_of_faith`)

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | Shield of Faith | `pdf` |
| SRD section | Spell Descriptions → Shield of Faith; Playing the Game → Bonus Actions; Rules Glossary → Bonus Action / Concentration / Magic [Action], `rules/SRD_CC_v5.2.pdf` | `pdf` |
| Machine `id` | `shield_of_faith` | `common-sense` |
| English `label` | Shield of Faith | `pdf` |
| Kind | `spell` | `pdf` |
| Source | Cleric prepared L1 | `pdf` |
| Level | 1 | `pdf` |
| Cost | **Bonus Action** (one BA per turn; independent of Action) | `pdf` + `user` |
| Slot | 1 | `pdf` |
| Concentration | yes | `pdf` |
| Duration | up to 10 minutes → **100** End Turn cycles | `pdf` + `user` |
| Shape | one creature of your choice | `pdf` |
| Range | 60 ft → 12 squares | `pdf` |
| Valid targets | a creature (sandbox: ally or self) | `pdf` + `user` |
| Max targets | 1 | `pdf` |
| Resolution | auto: +2 AC for the duration | `pdf` |
| HUD group | `spell` (not Attack) | `user` |
| Cannot cast | BA already spent; no slot; invalid target | `pdf` + `user` |
| Concentration already up | replacing Bless/Guidance/SoF is **legal** | `pdf` |
| HUD icon | always | `common-sense` |
| Travel | n/a | taxonomy |
| Impact | buff | taxonomy |
| Persist | AC chrome | `user` |
| Demo | `?check=shield_of_faith` | `common-sense` |

Cancel = no spend (`user`).

---

## Fire Bolt regroup (`fire_bolt`)

Already resolves as a ranged spell attack. This pass: HUD `group: "spell"`, `type: "cast"`, dedicated icon. Wizard L1: 2 first-level slots (Wizard Features table) — Fire Bolt does not spend them. Starry Wisp stays on shaman AI attack resolver.

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | Fire Bolt | `pdf` |
| SRD section | Spell Descriptions → Fire Bolt, `rules/SRD_CC_v5.2.pdf` | `pdf` |
| `id` / `label` | `fire_bolt` / Fire Bolt | `common-sense` / `pdf` |
| Kind | `cantrip` | `pdf` |
| Cost | Action | `pdf` |
| Range | 120 ft | `pdf` |
| Resolution | ranged spell attack; 1d10 Fire | `pdf` |
| `reuse_key` | `fire_bolt` orb | `common-sense` |

---

## Shared primitives (this pass)

| Primitive | Implementation |
| --- | --- |
| Spell slots | L1 Cleric and L1 Wizard: 2× 1st-level. Remnant on `detail`/`reason`. Cantrips do not spend. |
| Saving throws | Sacred Flame DEX vs DC 8+PB+WIS. Never vs AC. |
| Concentration | one per caster; new Concentration spell drops the previous; duration tick at start of caster’s side; ends if caster is downed. Damage CON save (DC 10 or half damage) when a concentrating caster takes damage. |
| Bonus Action | `bonus_available`; Shield of Faith spends it; one per turn. |
| Heal cap | `min(rolled, hp_max - hp)` |
| Playback | column / heal / buff / projectile light bolt |
| Guiding Bolt Advantage | next attack against that target (any attacker), or expiry clock |

Sandbox slots cite Cleric Features / Wizard Features tables (level 1 column: 2 first-level slots), `rules/SRD_CC_v5.2.pdf`.
