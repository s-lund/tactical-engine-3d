# Human male Fighter with two-handed sword

The `human_male_fighter_two_handed_sword` appearance uses the established human
male Fighter's short dark hair, stubble, charcoal laced leather, chain sleeves,
worn steel shoulder plates, brown trousers and gaitered boots. He carries a
plain steel greatsword with a long leather grip, straight crossguard and round
pommel. The source and runtime sprites use parallel folders named after the
appearance. The existing `fighter` sprites and portrait keep their original paths.

## ImageGen prompts

- **Idle South.** Reference the original Fighter's South render. Preserve the
  person, gear colors and planted stance. Remove the shield and replace the old
  sword with one greatsword held low across the belt, right hand behind the
  crossguard and left hand near the pommel. Use an elevated orthographic camera
  about 40 degrees down and a flat black void. The crown, shoulder, belt and
  lowest sole were about 6%, 19%, 40% and 89% down the South render.
- **Standing turnarounds.** Orbit the same body and sword through S, SW, W,
  NW, N, NE, E and SE. Keep the nose, chest and feet in the same orientation.
  Keep the sword tip inside the frame and above the soles. Allow the torso to
  occlude the blade in rear views. For attack, lean forward into a compact
  downward follow-through. For defend, bring the sword across the chest.
  For hit, recoil backward with flexed knees and both hands still on the
  weapon. Regenerate the southwest idle and hit with a steeper blade angle and
  a narrower stance, and the northeast guard from its matching idle camera.
- **Downed.** Orbit the same supine body, with the crown pointing in the frame
  direction and the sword lying beside the anatomical right hand. Use the
  raised camera and preserve whole-body geometry across the turn.
- **Portrait.** Reference the existing painted Fighter bust and the new idle
  South. Preserve the face and armor. Remove the shield and its strap. Show the
  long leather grip and crossguard near the bottom of the 3:4 composition.

Split the ImageGen turnarounds into one source PNG per direction and run the
asset-creation stitcher for standing poses. The downed sheet uses
`fit_to_mage_cell` with projected heights of 110 pixels for S/N, 102 for
diagonals and 78 for W/E, then the same stitcher and downed check at nominal
height 96. This accounts for the greater width of the body seen side-on.

## Sword geometry revision

The original review missed visible changes in angle at the crossguard and
short projected blades, especially in the guard poses. Review each direction
at source size and in its packed cell. Follow the axis from tip through the
center of the fuller and crossguard to the pommel wherever those landmarks
are visible. Check that the steel blade dominates the weapon's length and that
the handle has room for two closed hands. Compare exposed length to the
crown-to-sole length of the figure in the same view. The weapon is fully
occluded in the straight-back idle view.

- **Idle.** Hold the long blade point-down along the body's midline. Stack
  both hands at chest height, with the guard near the waist and the tip
  hovering above the sole line. Keep this stance through the orbit.
- **Attack and hit.** Keep both hands on one grip. Move the hilt up as needed
  so the long blade clears the boot anchor in the follow-through and recoil.
- **Defend.** Lower the hilt to the hip so the sword can reach beyond the
  shoulder and head on a diagonal. Keep the wide blade readable from the
  rear quarters and the near-profile views.
- **Downed.** Place the entire straight weapon next to the right arm, with
  the pommel closer to the crown and the tip toward the boots. Since the body
  and sword lie parallel on the same plane, their projected lengths can be
  compared directly.

Use the straight downed greatsword as a weapon reference when refining the
standing renders. Separate placement guides show the straight blade and
handle on one axis. Keep the sword outline within the frame before stitching.

### Grip and crossguard recheck

The follow-up crop matched an intermediate South hit draft. On that crop,
the estimated direction changes by 11 degrees across the crossguard, and the
guard-to-pommel segment takes up 36% of the projected sword. The packed set
used a different render, which still had a 27% grip segment in that frame.

Recheck the source and packed cells by direction. Estimate the axes of the
blade and grip using the tip, crossguard midpoint and pommel center. When the
hand or body hides a landmark, check the exposed portion in that view and
compare with neighboring views that show the whole prop. The selected South
hit render brings the grip segment to about 24%, with the two axes within the
error of picking landmarks by eye. Both fists sit next to each other on the
grip. Shorten excess leather in the other affected guard, hit and downed
views. Correct the axis in the west and southeast attacks and in the side
and rear views where the guard junction was offset. Each candidate goes
through the sprite checker before it replaces the previous source.

### Guard hand anatomy

A follow-up crop matched an early southeast attack draft with a kink.
The packed southeast attack frame already used the straight-bladed render.
The other crop matched the current south, southwest, west and southeast
guard panel, where overlapping fists and stray fingers made the grip appear
to have an extra hand.

In the repaired guard poses, draw two adjacent fists around the compact hilt,
with each fist extending from one forearm. Keep stray fingers away from the
pommel. Follow the same axis through the tip, crossguard and pommel after
changing the hand positions. Inspect the enlarged grip and the packed cell.
