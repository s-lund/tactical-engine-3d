# Blackmarsh BM07 prompts and implementation split

User: "Go BM07 :)" after exact-commit BM06 hosted Verify passed.

Core implementation prompt: implement a separate package-driven map/scene
presentation manifest against unchanged candidate v2 run-01. Derive disclosure
from durable known/visited locations; never mutate BM06 save shape, fingerprints,
or frozen candidate/text inputs. Keep gameplay routes authoritative and art/labels
separate. Register no normal scenario before BM08. Primary owns art/frontend;
inherited-primary subagent `bm07_map_audit` owns backend projector, manifest,
tests and recorded-intent preview generation. It also reviewed the frontend
read-only; primary addressed its findings. No Luna run is claimed.

## ImageGen core prompts

All images were separate built-in ImageGen calls. The final images are copied
into `assets/blackmarsh/`, with synchronized public copies and rich index entries.

- Region: authoritative standalone blank source map plus existing painted village
  style reference. Keep north-up coast/islands/rivers/forest/mountains; remove
  grid, labels, secrets, settlement symbols and borders. Muted olive/ochre land,
  blue-grey water. First output invented a western sea; corrective call explicitly
  restored continuous western land, western mountains and the missing southwest
  river mouth. The corrected regional painting is used; it is not an exact hex
  chart. Source identities remain separately bound.
- Castle: authoritative blank town map plus village style reference. Portrait
  footprint; northern castle, east docks, west gardens, central streets, southern
  walls and Greenfield hamlet. No interiors, labels, grid or route lines.
- Lighthouse exterior: landscape 3:2; old round tower on river-mouth bank, stone
  landing and worn path, pulled-up rowboat, empty windows, unlit beacon. No
  cutaway, lower-room topology, actors, secrets or loot.
- Tower: one circular stone ground room, wall stair upward, opposite low arch
  with descending steps into darkness, traversable clear floor, no other room.
- Beacon: one upper room, empty metal beacon mounting, crooked shutter, damaged
  edge boards, safe stair head. Initial output invented a barrel; image edit
  removed it and clarified the damaged boards. Final image contains no container.
- Lower: dim stair foot, slight light through outer wall, fully rubble-blocked
  forward passage; narrower doorway kept outside framing so the movable rack
  cannot contradict before/after clearance. No layout beyond either doorway.
- Store: small room, empty workbench and shallow shelves, dust, light entering
  from outside frame. No visible light-source object, bundle, blue cord, cache,
  weapons or containers. Never delivered to the client without current light.
- Harbor: stone quay, ropes/mooring posts, town wall and roofs, broad lane inward,
  subdued daylight; no charter-specific state or people.
- Temple: practical hall, benches, petition table, plain sleeping pallets in
  side room, restrained hammer relief; no people or quest items.
- Inn: quiet book-lined common room, steward desk, simple furniture and unlit
  hearth; no people, readable clue text or quest items.
- Mara: 3:4 painted bust; attentive practical woman around forty, dark tied hair,
  muted green/grey linen and understated hammer brooch; Ilve style-only reference,
  distinct younger identity. No combat costume or magical effects.
- Oren: 3:4 painted bust; man around fifty-five, receding chestnut/grey hair,
  short beard, dry attentive expression, plain ochre/brown wool; Ilve style-only
  reference. No weapons, readable books or magic.

## UI wording / editorial pass

Applied text-authoring skill and writing guide. Primary performed the dedicated
writing pass, then a separate same-agent continuity/editing pass. Frozen approved
scene prose and name labels are reused unchanged. No independent prose writer is
claimed. New developer-only copy clearly identifies recorded states and disabled
travel; it makes no gameplay promises. Existing frontend dynamic copy remains
outside catalog consumers: the short `Travel unavailable` message accurately
replaces `Click to travel` while busy. Map captions/levels use existing interface
terminology, with upper/lower labels disclosed only for visited rooms.

The source credit identifies Conley, date, source maps, CC BY 4.0 and modification.
No new rules, clues, rewards, historical assertions or voiced dialogue were added.
Visual checks and actual test counts belong in the delivery record.
