# Hooded male ranger

Lean male human silhouette also suitable for an elf: raised moss-green hood conceals ears and hair, worn leather armor, longbow in left hand, quiver over right shoulder.

Deliverables: four 2048x256 RGBA sheets (idle, attack, defend, hit), each with eight 256x256 frames ordered S, SW, W, NW, N, NE, E, SE. Portrait: `assets/sprites/portraits/ranger/ranger_portrait.png` (384x512). Public copies and both asset indexes are synchronized.

Rebuild from repo root using Python with Pillow:

```powershell
python assets/sprites/characters/player/ranger/prepare_voids.py
foreach ($pose in @('idle','attack','defend','hit')) {
  python .agents/skills/asset-creation/scripts/build_sheet.py --stem ranger --asset-dir assets/sprites/characters/player/ranger --pose $pose
  python .agents/skills/asset-creation/scripts/check_sheet.py --stem ranger --asset-dir assets/sprites/characters/player/ranger --pose $pose
}
```

`prepare_voids.py` removes only reviewed enclosed bow background regions listed in `void_seeds.json`, using preserved `source_originals`. Do not globally key the ranger's dark clothing. `source_renders` are the prepared stitcher inputs. No per-asset changes to the billboard pivot, scale, camera or material pipeline are needed.

Preview: `http://localhost:3000/?check=ranger&zoom=48`; append `&pose=attack`, `&pose=defend`, or `&pose=hit`. Q/E rotates the camera. Preview uses the existing backend ranger kit. New ranger characters use this kind; existing saves keep their saved kind.

Prompt record: `prompts/2026-09-06-male-ranger-assets.md`. Skill evaluation: `learnings/2026-09-06-ranger-asset-skill-evaluation.md`. Original art generated with built-in ImageGen. Downed art is outside this four-pose delivery and uses the existing fallback.
