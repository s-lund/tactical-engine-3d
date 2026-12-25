# Male elven mage asset prompts — 2026-09-06

User: male elven mage with staff, wizard or sorcerer; uncovered head and silver hair.

Built-in ImageGen generated individual source renders. Existing mage South supplied camera/style guidance for the new South master. The new master then owned identity: adult male elf, visible pointed ears, silver hair tied at nape, angular clean-shaven face, slate-blue robes, charcoal/brown mantle, leather belt and boots, carved wooden staff in anatomical LEFT hand, right casting hand. No luminous effects.

## Shared idle prompt

One isolated full-body male elven mage. Exact same identity as reference: silver hair tied at nape, pointed ears, angular clean-shaven male face, slate-blue robes, charcoal brown mantle, leather belt and boots. SAME staff in ANATOMICAL LEFT hand, right relaxed. Elevated orthographic isometric camera looks 40 degrees down, visible hair crown/shoulders and boot tops. Pure BLACK #000000 void; no floor, shadows, glow, text, grids or extra figures. Compact stance and no motion, staff tips at crown and sole levels, never below soles; entire staff and boots within generous margins. Consistent head-to-foot proportions, not shrinking body to fit a large weapon. Photorealistic worn muted grimdark PBR style. Generate one square image only.

## Pose contracts

### attack

Held SPELLCASTING ATTACK pose: left hand keeps staff upright beside left hip, top never above hair crown; right arm extends forward toward target at chest height with open palm and deliberate casting fingers, elbow slightly bent. Slight weight forward, boots compact at same depth, no step or lunge. No visible magic effect. Clearly active casting instead of idle.

### defend

Held DEFEND pose: knees subtly flex, chin tucks, left hand grips staff close to torso with modest inward diagonal tilt, right forearm raised protectively across chest and near face, right palm inward. Compact brace against incoming strike, not spellcasting forward, not injury recoil. Both boots close and planted.

### hit

Held HIT RECOIL pose: torso leans back slightly from an impact, shoulders recoil, head tilted back a little with pained expression, right hand flinches open close to chest, left retains staff at side. Both boots planted close at same depth, still standing upright; not casting, not guarding, not fallen, no blood.

## Direction constraints

- SW: Front three-quarter toward BOTTOM LEFT; nose and feet point left, front robe/belt visible. Casting (if attack) aims bottom-left.
- W: Strict LEFT PROFILE, nose torso and toes LEFT. Casting (if attack) aims LEFT.
- NW: Rear three-quarter toward UPPER LEFT, back of mantle and hair, no frontal chest. Casting (if attack) aims upper-left, naturally partly obscured.
- N: Direct REAR, head torso feet straight AWAY. Back of mantle/hair, no face or front belt buckle. Casting (if attack) aims away and right hand is mostly obscured by body.
- NE: Rear three-quarter toward UPPER RIGHT, back of mantle/hair, no frontal chest. Casting (if attack) aims upper-right.
- E: Strict RIGHT PROFILE, nose torso and toes RIGHT. Casting (if attack) aims RIGHT.
- SE: Front three-quarter toward BOTTOM RIGHT, nose feet RIGHT, front robe/belt visible. Casting (if attack) aims bottom-right.

## Matching-direction edit template

Edit this exact isometric game sprite. Preserve the reference identity, camera and precise direction: {DIRECTION} SAME male elf hair clothes staff proportions. Change only pose: {POSE} Do NOT rotate him toward viewer. Staff stays in anatomical left hand as in input. Boots planted very close at same depth, compact silhouette. Staff remains at head height or below and lower tip above soles. Elevated isometric camera and pure black background unchanged, no ground shadow, no effects, no text.

Initially matching idle plus South pose references worked for SW but pulled W back toward a frontal view. W repairs and subsequent views used only the matching idle image and the text pose contract. Repair prompts explicitly fixed staff ownership on SE attack and NE defend; N attack needed a foreshortened casting hand directed away. Two idle staff endpoint repairs prevented weapon extent from reducing body scale.

Portrait: painted classic CRPG 3:4 head-and-shoulders bust of this exact uncovered silver-haired male elf from idle South; retain ears, face, slate robes and worn mantle; dark painted background, no black void, no text. Source preserved beside the resized 384x512 runtime portrait.

Selected full-resolution inputs remain in source_renders. Reviewed enclosed background gaps are recorded in void_seeds.json and cleared by the shared builder without changing source images. See assets/sprites/characters/player/elf_mage/README.md for rebuild commands.
