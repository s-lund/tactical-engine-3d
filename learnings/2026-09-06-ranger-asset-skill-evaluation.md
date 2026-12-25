# Male ranger: asset-creation evaluation

Scope: lean hooded male human/elf-compatible longbow hero; idle, attack, defend, hit (eight directions each), 384x512 portrait, real backend kind and live preview. Skill read: `.agents/skills/asset-creation/SKILL.md`, its reference, and visualizer-playwright. Implementation helpers are the `.cursor` copies named by the skill.

## Observed results

- 43 ImageGen calls, 33 accepted image deliverables, ten replaced outputs. This is one asset run, not a general model success-rate benchmark.
- South-first identity reference preserved hood, palette and equipment well. One master camera correction was needed.
- Visual review caught idle W bow below boot soles, attack SW pointing right, an extra arrow in attack N, and incorrect rear recoil clothing/facing in N/NE.
- First pixel build passed idle/hit and rejected four attack/defend frames for silhouette-center offset. Compact stance regeneration fixed these with the checker unchanged.
- All four sheets passed before gray-background review revealed another issue: enclosed bow/string voids remained opaque. Binary alpha and bounding-box checks alone therefore did not establish visual correctness.
- Root cause: edge-connected background flood cannot reach a black region enclosed by a bow, string, arrow and arm. The ranger-local preparation script uses reviewed background seeds and preserves original renders. It does not globally remove dark clothing pixels, change camera/feet, or weaken the checker.
- Existing class-kit tests: 40 passed. Frontend TypeScript check passed. Final map/portrait verification recorded below after completion.

## Suggested skill improvements, in priority order

1. **Support enclosed background regions.** Accept an optional per-frame seed manifest in the stitcher, with seed-on-background validation and a preview. Add a gray/checkerboard contact sheet before map checks. Never globally key dark pixels: this asset also has legitimately dark armor regions.
2. **Add ranged pose contracts.** Specify bow hand, draw hand, one nocked arrow, string connection, aim versus facing, and front/rear occlusion. A generic committed strike prompt is underspecified for archery.
3. **Separate body scale from weapon extent.** The 210px bounding box includes tall bows, so body height can vary across held poses. Define approved body landmarks and weapon margins; keep the foot anchor explicit. Prompt compact boot placement before generation, rather than after four center-offset failures.
4. **Use direction references as well as pose references.** South alone worked for most frames, but idle N/NE plus the pose lock corrected rear-view errors; idle SW plus attack W corrected the wrong aim. Document this as the default repair strategy for asymmetric equipment.
5. **Update wiring examples.** The mage is no longer at (7,7), and `combat.py KIND_STATS` no longer exists. Current stats flow through `srd/sheets.py` and class kits. Include `srd/classes.py KIND_TO_KIT` and `srd/character.py CLASS_KIND`, and use a dedicated debug spawn relative to the live mage instead of editing the normal party.
6. **Add runtime preflight.** Check working Python/Pillow, source/public paths, server health and actual listener processes before generation. Here the sandbox could not launch the backend environment; bundled Python handled Pillow and elevated access handled backend tests. Next was hung and the backend later stopped, both requiring recovery.
7. **Consolidate skill copies and stale reference text.** `.agents` entry points to `.cursor` scripts; portrait stand-ins in reference.md disagree with current art. One canonical implementation and generated links would reduce drift. The current engine also supports downed sheets although this skill mandates four poses; explicitly define whether new heroes require downed art or accept the existing fallback.
8. **Ask only missing identity questions.** Player role was already explicit in this request; movement/LOS behavior is not an art choice for an ordinary hero. The ancestry/build, weapon and hood questions were useful. Avoid requiring three questions when fewer facts are missing.

The strongest part is the create/check/fix loop with mandatory in-game inspection. Its main weakness is that the automated PASS is narrower than the visual contract, particularly for enclosed negative space and weapon/body scale. Recommendations above are based on observed failures. They were subsequently implemented at the user's request; see the implementation record below.

## Final verification

- Final standard `check_sheet.py`: PASS for idle, attack, defend and hit after seed preparation; 32 RGBA cells, four 2048x256 sheets, binary alpha.
- Inspected the final SW/SE gray contact sheet: correct left/right facing and clean bow negative space; armor/cloak remain opaque.
- Official Playwright MCP captures read: `tmp/visual-checks/ranger_yaw0.png` through `ranger_yaw3.png`, plus `ranger_attack.png`, `ranger_defend.png`, `ranger_hit.png`. Captures use default camera yaw for poses and zoom 48 for readable placement. Ranger is beside mage, fighter retained, feet on tile, consistent identity and visible silhouette, no body ghost or black bow patches. Matching portrait appears in the left party bar with selection frame and HP.
- All 12 encounter/approach preview checks passed: ranger adjacent to mage, unoccupied tile, existing Longbow attack and ranger kit, and party entry.
- TypeScript `tsc --noEmit` passed; existing L1/L2 kit pytest suite passed 40 tests. Browser showed zero errors during the completed captures.
- New characters use ranger art via `CLASS_KIND`; existing saved character appearances are not migrated. The four required held-pose sheets are delivered; downed continues to use the renderer's existing missing-pose fallback.

## Skill improvements implemented

Canonical implementation: `.cursor/skills/asset-creation/`; `.agents` is a generated byte-matched mirror. `scripts/sync_skill.py` checks drift by default; `--write` updates changed files and leaves unexpected mirror files for manual review.

- `build_sheet.py --void-seeds` now consumes a reviewed per-source manifest, rejects malformed coordinates, missing source names and foreground seeds, and clears only selected connected background regions. Source images stay unchanged. All eight sources validate before output frames are replaced.
- Every build emits an all-direction gray/checker contact sheet. `--contact-sheet` sets its location; `--no-public-copy` supports local trials.
- Reference guidance now defines archery hand/projectile/occlusion constraints, matching idle-direction plus pose references, compact foot placement and body landmarks separately from full weapon bounds. Landmarks remain visual checks; no anatomy detector or per-asset renderer scaling was introduced.
- Current kit/appearance wiring and relative debug placement replace obsolete fixed mage coordinates and stats paths. Historical portrait stand-ins were removed; optional downed art and fallback disclosure are explicit.
- Read-only preflight verifies the executing Python/Pillow, index files and source/public paths. Optional server probes have 5-second HTTP timeouts and bounded Windows listener inventory; it does not start or stop services.
- Asset identity questions now cover only missing consequential preferences. A narrow matching exception in AGENTS.md prevents the general fixed-count grill from overriding this behavior; ambiguous mechanics still use the grill.

Validation: four regression tests cover isolated-region cleanup, preservation of dark armor and source bytes, repeated application, rejected foreground/malformed seeds, binary-alpha/foot layout and preview dimensions. Runtime preflight passed with authorized listener access and rejected a path outside assets. The skill-creator validator passed using the YAML-capable backend interpreter with `-X utf8` (the bundled art interpreter lacks PyYAML). Ranger trial rebuilds use retained originals plus the existing reviewed manifest in `tmp/visual-checks/ranger-skill-trial/`, without updating shipped assets. Automated pixel PASS is still not a guarantee that every unseeded black region is semantically correct; the contact-sheet review is mandatory.

Final helper verification: all four ranger trial sheets passed the unchanged pixel checker; the attack gray/checker preview was opened and inspected. Canonical/mirror drift check passed. No player-visible files were changed by these trials, so the prior live map validation remains applicable to shipped art.
