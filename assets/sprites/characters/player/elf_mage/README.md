# Male elven mage

Uncovered silver-haired male elf, pointed ears, slate-blue robes and worn charcoal/brown mantle. Wooden staff stays in his anatomical left hand; the right hand casts.

Four 2048x256 RGBA sheets: idle, attack, defend and hit. Each contains eight distinct 256x256 frames in S, SW, W, NW, N, NE, E, SE order. Portrait: `assets/sprites/portraits/elf_mage/elf_mage_portrait.png` (384x512). Source renders, 32 packed frames, public copies and both rich indexes are included.

Rebuild from repo root with Python and Pillow:

```powershell
foreach ($pose in @('idle','attack','defend','hit')) {
  python .agents/skills/asset-creation/scripts/build_sheet.py --stem elf_mage --asset-dir assets/sprites/characters/player/elf_mage --pose $pose --void-seeds assets/sprites/characters/player/elf_mage/void_seeds.json
  python .agents/skills/asset-creation/scripts/check_sheet.py --stem elf_mage --asset-dir assets/sprites/characters/player/elf_mage --pose $pose
}
```

The builder clears only reviewed enclosed background regions from `void_seeds.json`; source renders remain unchanged. Gray/checker previews go to `tmp/visual-checks/`. Review them before accepting a rebuild. Renderer pivot, scale and material contracts are unchanged.

Preview: `http://localhost:3000/?check=elf_mage&zoom=48`; append `&pose=attack`, `&pose=defend`, or `&pose=hit`. Q/E rotates the camera. The backend places a temporary wizard beside the existing mage without relocating the party. New elf wizard and sorcerer characters use this appearance with their existing class kits. Saved characters retain their stored kind.

All four sheets passed pixel checks; all directions were reviewed on gray/checker backgrounds. Live Playwright checks covered four idle camera yaws, three combat poses and the party portrait. Backend validation: 14 appearance/placement cases and 40 existing kit tests; TypeScript check passed. Downed art is outside this four-pose delivery and uses the existing fallback.

Prompts: `prompts/2026-09-06-male-elven-mage-assets.md`. Skill evaluation: `learnings/2026-09-06-elven-mage-asset-creation.md`.
