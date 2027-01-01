# Movements

The game plays `idle`, `walk`, `attack`, `attack_2`, `defend`, `hit`, `down`, `rise`. The card names seconds and the moments of the blows (`hit`), at which the game shows the damage.

## An attack worth looking at

One nod is not an attack. Two to four beats, 2.0 to 2.9 s in all:

| Part | Time | What happens |
|---|---|---|
| Wind-up | .25-.55 s | weight back and down, then up; the striking limb far from the target; mouth opens; wings or tail as counterweight |
| Blow | .12-.18 s | fastest part. The whole body carries it: feet, hip, chest, shoulder, hand, in this order. The root moves 300-600 mm ahead. |
| Follow-through | .10-.20 s | past the target, mouth closes, tail and wings arrive late (`lag`) |
| Next beat | .30-.50 s | starts from the end of the last one, with the other side or another weapon; never back to rest in between |
| Recovery | .50-.80 s | steps back, settles |

- **At the first blow the figure must look like the drawn attack pose**, seen from the camera of the game. This camera looks down about 39°: a limb that points level ahead appears to hang. Aim it 15-20° higher.
- When the chest is turned, aim the striking arm back at the target; the target stands straight ahead.
- Feet stand or step; they never slide (`step(...)` with the same places before and after).
- Jaw 45-55° for a bite or roar. Wings half open at a blow; fully open only in the wind-up, or they cover everything and leave the picture.
- Both arms at once never mirrored: the hands meet in the middle and go through each other. One higher, one lower.
- A second attack differs in kind (leap, breath, tail, wing), not in speed.
- Breath, spit and shots need `points.shoot` on the card.

Others: `idle` 3.5-4.5 s with breath, a look around, an uneven rhythm of tail and wings. `walk` with real steps; the speed on the card fits the step. `defend` shows the drawn guard and holds it at least .5 s. `hit` starts at once (.12 s). `down` ends lying on real points of the body, wings and tail flat. `rise` ends exactly in the rest pose.

## Limits of the game test

- Lowest point not below -6 cm; not above 30 cm in attack, attack_2, defend, hit, down, rise and walk; not above 4 cm in idle. 13 moments are looked at.
- `down` ends with the lowest point within 4 cm of the ground.

Builders print ground contact per movement: aim for -10 to +25 mm except in leaps.

## Parts that go through each other

Pictures hide it, `A through` finds it. When it does, search instead of guessing (`scripts/poses.py`): give the pairs of parts, a start pose and what must be true ("wrists past the middle"), two seeds side by side, 40 s each. Then build and run `through` again: it also sees the moments between the key poses.

Hands that touch thighs or flanks in the rest pose are melted to them in the clay and pull skin like chewing gum as soon as they move (`check` says "skin is pulled out"). Move the hand 30-60 mm away from the body, do not repair the binding.
