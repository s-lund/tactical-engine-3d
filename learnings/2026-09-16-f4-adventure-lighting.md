# F4: make light an owned resource

The quartet's class starting packages omitted their SRD packs. Exposing pack
contents alone therefore offered no light to the actual F1 party. Restore the
Fighter/Sorcerer Dungeoneer's, Rogue Burglar's and Cleric Priest's Packs on new
characters. An explicit once-only older-hero supply kit handles records whose
original package choice was not saved. Never refill on adventure entry.

Fuel belongs to the character record; equipment snapshots and library/party
capture must preserve it. Arena light is a projection of the held item, not a
second stock. Oil pauses when extinguished. Torch attacks need the flat-damage
attack guard, which previously only admitted Unarmed Strike without damage dice.

Lighting LOS originally omitted the source tile because a zero-length ray
returns false. Include the origin explicitly. Darkness checks the target tile,
not intervening dark air; a creature can see a lit object across a dark room.
Shared sight and discovery must refresh light coverage after bearer movement.

Mill's source describes raw strength. Athletics proficiency and party-wide
shoulder disadvantage were ungrounded additions. Declare Strength in IR and
keep injured_shoulder as narrative only. No meaning was invented for noise_penalty.

Sources: Equipment → Torch, Hooded Lantern, Lamp, Oil, Tinderbox and starting
packs; Classes → Core Fighter/Rogue/Sorcerer/Cleric Traits; Playing the Game →
Vision and Light / Ability Checks, `rules/SRD_CC_v5.2.pdf`. See [NOTICE](../NOTICE).
The existing story fixtures define room light and the tavern peat fire.

Hosted Verify also caught two browser fixture assumptions: the capacity case
must include the restored 55 lb starting pack in its initial load, and F3 target
projection must wait for ResizeObserver/camera frames after closing the spell
panel. Keep the capacity conservation assertions and wait for stable canvas
geometry before the normal pointer click.

The next hosted run passed every browser assertion but hit ENOTEMPTY during
scratch cleanup. Killing the owned process group is asynchronous; allow bounded
retries for this specific temporary-directory race, while surfacing other errors.

The full W7 journey also reached a carrier with starting and looted armor in
separate stacks. Their identical transfer controls send the same item-ID action;
scope the journey to the owner and select its first stack, retaining inventory
conservation and equipped-AC assertions.
