# P — Controls, readability and art

User decisions: keep mouse play; Q/E rotates; defer other keyboard selection. Allow placement/swaps within the existing backend 3×3 zone before every combat. Creator offers indexed art plus saved custom requests. Preserve current identities and finish crossbow/surrender, Kessel water/departure, directional/downed gaps and Starry Wisp.

Implementation prompt: add a backend deployment phase with validated placement/swapping, explicit confirmation, no resource cost, and every normal encounter transition. Paint only backend targets. Restore active play on browser refresh. Keep draft persistence, error feedback and the locked ground-plane hover behavior.

Character-art prompt: show complete indexed player assets after species/class/gear choices; save an editable request on the character, with a South-preview-first acceptance workflow. New custom art must not author mechanics or overwrite a shared kind.

Directional generation template: eight isolated figures in one wide horizontal strip, equal cells on pure black. Same supplied identity, clothing, weapons, body proportions and elevated isometric camera. One held pose rotated S/SW/W/NW/N/NE/E/SE; whole head/torso/hips/feet agree. SW/W/NW point left; NE is a back-right view, not a face over the shoulder. Compact stance, feet beneath pelvis, no extended lunge or clipped weapon. No ground, shadow, labels or new costume. Reference the existing idle sheet.

Crossbow template: existing brown-haired bearded river bandit, worn vest and rolled sleeves; crossbow cradled in idle, aimed in attack, braced in defend and lowered during recoil. Retain the matching existing portrait. Separate from the sandbox short-sword binding.

Downed template: same creature, eyes closed, low compact body curled on its side, head on folded forearms, knees and heels close to the pelvis. All eight views orbit one held pose; no standing/kneeling, ground slab, glow or gore. Preserve species, clothing and fur. Radial defeated rat scatter has no singular facing.

Starry Wisp template: four pulse stages of a small ivory/gold/pale-blue mote with fine star points, pure black, no arrow or fireball. Pack into four 256px cells at the established projectile scale. Rule reference is “Starry Wisp,” page 165, rules/SRD_CC_v5.2.pdf; only the artwork ID changes.

Scene prompts: reference the actual undercroft still and river-bandit identity; one surviving bandit on the dry stone ledge, both hands empty and raised, crossbow discarded on sacks. Reference the wheel-pit still and Kessel identity for departure: waist-deep, walking away into the river, lowered hatchet, seal cord, ripples, no dissolving or invented monster.

Reproduction: source panoramas and cropped directional sources are retained in each asset's source_renders. Use scripts/import_pose_render.py, canonical build_sheet.py/check_sheet.py, rich manifest bindings and scripts/sync_assets.py. Inspect checker contact sheets and actual map output before declaring acceptance.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
