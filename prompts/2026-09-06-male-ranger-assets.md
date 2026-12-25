# Male ranger asset prompts

User: use asset-creation for a male ranger hero and evaluate the skill. Clarifications: human with a lean enough build to also suit an elf, longbow, raised hood concealing ancestry.

Generated with the built-in ImageGen tool. 43 image calls produced 32 accepted directional source renders and one portrait; ten outputs were replaced during visual and pixel review. No art API fallback or generated stand-in drawing was used.

Identity: lean adult male, narrow shoulders and angular shadowed face, ears/hair concealed by a raised moss-green hood, worn fitted brown leather armor and bracers, green split cloak, charcoal trousers, brown boots, quiver above anatomical right shoulder, wooden longbow in anatomical left hand. No shield, helmet, heavy armor, glow, ornament, or second character.

Sprite composition: one centered full body, elevated camera looking approximately 40 degrees down, top of hood/shoulders and both boots visible, pure black void, no floor, shadow, text, or border, generous margins around bow. Bow tips above soles and preferably below hood crown. The mage South raw frame was used only to correct the master camera angle.

Idle: neutral planted stance, left hand holds relaxed upright bow, right hand relaxed. Generate South first, then orbit the accepted South.

Direction suffixes, ordered S/SW/W/NW/N/NE/E/SE: front toward viewer; front three-quarter bottom-left and nose left; strict left profile; rear upper-left; straight back with no face; rear upper-right; strict right profile; front bottom-right and nose right. Head, hips and feet agree; preserve hand and quiver sides, do not mirror.

Attack: compact planted archery shot, left arm aims bow toward target, right hand draws one nocked arrow and string to cheek. Arrow points along gaze. No melee swing, lunge, or extra arrow. Each direction uses attack South as pose reference. Repair SW from idle SW plus attack W: arrowhead explicitly points bottom-left, see front and left side, rotate the profile only 45 degrees toward viewer. Repair N from idle N plus attack S: aim straight away, foreshortened arrow mostly obscured by hood, no sideways or floating extra arrow.

Defend: knees slightly bent, chin tucked, right bracer guards chest/face, left hand holds undrawn bow close across body. No nocked arrow, shot, or recoil. Generate South from idle South, then orbit.

Hit: shoulders recoil backward, head tilts slightly up within hood, right hand flinches open, left retains relaxed bow, both feet planted and upright. No death or kneeling. Generate South then orbit. Repair N and NE from the corresponding idle direction: green cloak covers the back, no front laced armor on back; NE boots point upper-right.

Portrait: same male, same concealed ears and raised hood, readable shadowed face, leather shoulder armor, bronze cloak clasp and quiver fletchings. Painted 3:4 head-and-shoulders CRPG bust, textured dark olive-charcoal background, no full body, text, border, or glow. Resize to 384x512.

Stance repair (attack NW/E, defend S/SE): keep direction and pose meaning; bring boots close under torso at approximately the same image Y, no large forward stagger. Tighten weapon silhouette; modestly bend bow elbow and shorten projected arrow length for attack. These corrections passed the original pixel checker without relaxing its tolerances.

Packaging: run the asset-local `prepare_voids.py` before the existing `.cursor/skills/asset-creation/scripts/build_sheet.py` for each pose, then `check_sheet.py`. `void_seeds.json` records visually reviewed enclosed black background regions inside bows. Original generated images are retained in `source_originals`; prepared inputs are in `source_renders`. This fixes background extraction, not the billboard renderer.

Preview: `http://localhost:3000/?check=ranger`; `&pose=attack`, `&pose=defend`, `&pose=hit`; optional `&zoom=48`. Existing ranger class mechanics are reused.
