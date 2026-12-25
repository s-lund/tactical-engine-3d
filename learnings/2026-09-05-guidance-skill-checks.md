# Guidance cantrip — ability contract

Canonical PDF: `rules/SRD_CC_v5.2.pdf` (pin: `rules/README.md`). Spell Descriptions → Guidance. Legal: repo-root `NOTICE` / CC-BY-4.0.

Sandbox duration clock (`user`): each End Turn cycle = 1 round. Concentration ticks at the start of the caster’s side (already shipped with Bless). Components V/S ignored (`user` sandbox lock).

## Identity

| Field | Fill | Source |
| --- | --- | --- |
| SRD name | Guidance | `pdf` |
| SRD section | Spell Descriptions → Guidance, `rules/SRD_CC_v5.2.pdf` | `pdf` |
| Machine `id` | `guidance` | `common-sense` |
| English `label` | Guidance | `pdf` |
| Kind | `cantrip` | `pdf` |
| Source | Cleric, Druid spell lists (sandbox: Cleric kit) | `pdf` |
| Level | 0 | `pdf` |
| Prepared vs known vs always-on | known cantrip | `pdf` |
| `reuse_key` | existing HUD icon `guidance` | `common-sense` |

## Economy

| Field | Fill | Source |
| --- | --- | --- |
| Cost | Action | `pdf` |
| Slot level | 0 | `pdf` |
| When slot consumed | n/a (cantrip) | `pdf` |
| Concentration | yes | `pdf` |
| Duration | up to 1 minute → 10 sandbox rounds | `pdf`; clock `user` |
| Uses per rest | n/a | `pdf` |
| Ritual | n/a | `user` |
| Components V/S/M | ignored | `user` |

## Targeting

| Field | Fill | Source |
| --- | --- | --- |
| Shape | willing creature (touch) | `pdf` |
| Range | Touch → 1 square | `pdf` + grid lock |
| Radius / length | n/a | `pdf` |
| Origin | caster | `pdf` |
| LOS vs line of effect | touch; no extra LOS flag | `pdf` |
| Valid targets | ally or self (`ally_or_self`) | `pdf` + `common-sense` (willing) |
| Friendly fire | n/a (allies only) | `pdf` |
| Max targets | 1 | `pdf` |
| Preview lists | `strike_tiles` + `attackable_unit_ids`; then backend `skill_choices` | `common-sense` |
| Cancel | Esc / empty ground / Cancel = no spend until skill chosen | `common-sense` |

## Resolution

| Field | Fill | Source |
| --- | --- | --- |
| Attack vs save vs auto vs contest | auto buff; next matching ability check +1d4 | `pdf` |
| Save DC | n/a | `pdf` |
| Save ability | n/a | `pdf` |
| Success | n/a | `pdf` |
| Crit | n/a (not an attack) | `pdf` |
| Damage dice / type / upcast | n/a | `pdf` |
| Heal cap | n/a | `pdf` |
| Temp HP | n/a | `pdf` |
| Forced movement / conditions | Concentration; `guidance_skill` on caster | `pdf` + `common-sense` |
| Terrain change | n/a | `pdf` |
| Resistance / vulnerability / immunity | n/a | `pdf` |
| Cover | n/a | `pdf` (unimplemented) |

## Interactions

| Case | Outcome |
| --- | --- |
| Overheal / already full HP | n/a |
| Wrong condition | n/a |
| Downed target | refuse (not a legal willing combat target) |
| Immune / resist / vuln | n/a |
| Partial area | n/a |
| Ally / enemy / scenery / empty tile | ally or self only; enemy/scenery refuse |
| Multi-tile footprint | n/a (Medium) |
| Caster in own area | self is legal |
| Ranged-in-melee Disadvantage | n/a (not an attack) |
| Concentration already up | new Guidance replaces it |
| Overlapping areas | n/a |
| Adventure tags | n/a (mill clears the arena; combat-only is enough) |
| Enemy AI may choose this? | no |

Hybrid no-effect: used to refuse because skill checks did not exist. Skill checks are live, so the hybrid disable is gone. Until a skill is chosen, the Action is not spent.

## Art

HUD icon already shipped (Cleric kit). No travel / impact / persist sheets. Caster pose reuses `attack`. Demo: `?check=guidance`.
