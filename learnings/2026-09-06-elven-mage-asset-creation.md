# Elven mage: improved asset skill evaluation

The improved skill delivered 32 distinct directional frames, four sheets and a matching portrait, with public copies and rich indexes synchronized. Runtime appearance uses existing wizard/sorcerer kits. No new rules were implemented.

## What worked

- Preflight found the usable Pillow runtime, server availability and rich indexes before generation/build work.
- Every initial sheet passed the existing pixel checker. The compact stance and bounded staff guidance prevented weapon extents from shrinking the body after two source endpoint repairs.
- Automatic gray/checker contact sheets exposed enclosed black gaps. Eight reviewed frame entries in the shared seed manifest cleared background inside staff/arm silhouettes while preserving dark clothing. Original source renders stayed intact; no per-asset cleanup script was needed.
- Four live idle yaws, attack/defend/hit and the HUD portrait confirmed placement, opacity, scale and mapping. Pixel validation alone would not have caught wrong directions or hands.

## Remaining friction and suggested refinements

- Two references (matching idle plus South pose) pulled all three initial W poses toward a frontal view. Using only matching idle plus the pose contract fixed direction. Recommend making this the explicit repair path when a pose reference overpowers camera direction.
- Anatomical left-hand ownership drifted on SE attack and NE defend. Repairs named both anatomical ownership and its expected screen position. Recommend per-view hand/weapon checkpoints in the prompt template.
- North casting initially read as a sideways gesture. A foreshortened away-facing casting arm fixed it. Rear-view pose instructions should describe expected occlusion, not merely repeat a front-view action.
- Some generation requests failed at the service, and a rejecting Promise.all batch obscured a sibling result. Independent result handling with allSettled preserved subsequent successes. Recommend this orchestration pattern whenever frame calls run concurrently.

The build/cleanup improvements reduced custom scripting and made reproducibility much better. Visual generation still required targeted repairs; checker success should continue to be reported separately from artistic approval. These are evaluation suggestions, not additional skill edits in this asset turn.

## Validation

Four final seeded builds passed check_sheet.py. All 32 packed frames were reviewed on gray/checker contact sheets. Official Playwright screenshots were saved under tmp/visual-checks/elf_mage_yaw0..3.png and elf_mage_attack_map.png, elf_mage_defend_map.png, elf_mage_hit_map.png and read directly. They show the new selected party portrait, correct staff-bearing figure, opaque clothing and feet on the selected tile. Scratch screenshots follow the existing pruning policy.

Fourteen backend appearance/placement cases pass across both caster kits and all 12 encounter/approach combinations. Forty existing L1/L2 kit tests and TypeScript checking pass. The initial new test incorrectly referenced an ac field; it was corrected to compare complete serialized kit data excluding identity. Downed uses the existing fallback; existing saved character kinds are not migrated.
