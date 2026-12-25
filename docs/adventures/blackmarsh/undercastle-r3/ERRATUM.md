# Undercastle revision 3 — study-side statue erratum

Status: authored 29 September 2026 (BM17). Author: Claude (Opus 5.5), primary
agent; reviewed in a separate same-agent pass against
[contract v2](../UNDERCASTLE_CONTRACTS_V2.md). No independent reviewer or new
import trial is claimed. Decision: the user's BM16 grill answer 1
([record](../BM16_RECONCILIATION.md#3-decisions-grill-answered-by-the-user-on-28-september-2026)).

## Finding

In the registered BM13 revision-3 run-01 import (`blackmarsh_undercastle@2`),
the statue search and both disarms stand only in the gallery. The study is a
dead end reached only across the gallery ↔ study edge. The contract resets the
trap after every crossing. An unsearched first crossing therefore forces a
second DC 15 Dexterity save against 2d10 Fire on the way back. BM15 play showed
it: two level-2 heroes dropped to 0 HP.

## Correction

`blackmarsh_undercastle@3` ([candidate](candidate.yaml)) is run-01 plus exactly
these changes. The [patch](run-01-to-r3.patch) is the complete textual
difference, and root Verify checks it
([checker](../../../../scripts/check_undercastle_erratum.py)).

| Change | Content |
| --- | --- |
| Envelope | Candidate contract v4 (`schema_version: 4`, `authored-district-v4`), `package_version: 3`, the reviewed text supplement `blackmarsh_undercastle-r3`, and this document as `source.erratum`. |
| `trap.bmu.statue` | `access: route_ends`: search and disarm are also available from the study, the other end of `route.bmu.gallery_study`. The adaptation note says so. |
| Three mirror actions | `action.bmu.search_passage_study`, `action.bmu.deface_study` and `action.bmu.wedge_study` in the study. Each repeats its gallery original exactly (light, one minute, requirements, effects, result messages); only the ID, evidence, location and label differ. |
| Three mirror scenes | `scene.bmu.study_passage_search`, `scene.bmu.study_deface` and `scene.bmu.study_wedge`, repeating the gallery scenes' conditions in the study. |
| Text | Three new study-side labels in the [supplement](../../../../content/text/supplements/blackmarsh_undercastle-r3.yaml), reviewed in [the writing record](../../../writing/blackmarsh-undercastle-r3.md). Result messages are reused unchanged. |

Unchanged: the SRD 5.2 numbers (Gameplay Toolbox → Traps → Fire-Casting Statue,
`rules/SRD_CC_v5.2.pdf`: DC 15 Dexterity save, 2d10 Fire, half on a success,
Perception 10/15 tiers), the per-crossing reset, the warning, the trigger,
discovery state and all other rooms, encounters, rewards and XP. The run-01
file, its BM13 evidence and every earlier freeze stay byte-identical.

## Review against contract v2

- *Search: 1 minute; needs light; repeatable; the best total across attempts.*
  The mirror uses the same `search_trap` effect and trap record, so a search on
  either side keeps one shared best total and found tiers.
- *Deface / wedge: glyph or plate found; carried weapon or tools; one spike;
  permanent.* Identical requirements and effects. A statue disarmed on one side
  shows no disarm choice on either side.
- *Triggers on the edge in either direction while armed; resets after every
  crossing.* Unchanged. The mirrors never cross or trigger.
- *The warning is shown only while the plate is found and armed.* Unchanged;
  a plate found from the study shows the same warning on the crossing.
- Both-side hazard check ([story-to-game skill](../../../../.agents/skills/story-to-game/SKILL.md)):
  the study side now offers search and both disarms, so a stranded party can
  make the return safe. A deliberate unsearched crossing still fires, twice if
  the party returns unsearched, as the per-crossing reset intends.

Existing expeditions reach `@3` through `upgrade-district-v1:blackmarsh_undercastle@2->3`
at a quiet exploration checkpoint, keeping trap state by stable ID. See the
[BM17 record](../BM17_UPGRADE.md).

Source credit: Blackmarsh text and cartography by Robert S. Conley (CC BY 4.0);
see [SOURCE_REVIEW.md](../SOURCE_REVIEW.md). Rules attribution: [NOTICE](../../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
