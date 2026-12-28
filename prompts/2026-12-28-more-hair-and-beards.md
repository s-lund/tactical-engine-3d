# Fifteen more hairstyles and beards for the 3D creator

Look at the 3D hair and beards that exist and at the images of characters and
NPCs. Create five hairstyles for men, five for women and five beards. Begin with
what the images show and the 3D models lack. Where the images run out, add what
is standard in a medieval or fantasy setting. Nothing outlandish. Show the
result in something like a character creation screen.

This follows the [first fifteen](2026-12-27-portrait-hairstyles.md), which count
as existing here.

## What was missing

| Choice | ID | Reference or design |
|---|---|---|
| Short, brushed up | `brushed_up` | Chief Bjarni, Lord Octa: clipped sides, the top pushed off the brow |
| Loose curls | `loose_curls` | Ealdorman Paddock, Mayor Holbein: locks that coil over the ears |
| Thinning, long | `thinning` | Shaman Gmung: bare brow, long behind, one thin braid |
| Half tied up | `half_tail` | The elf mage: high tie, the rest straight down the back |
| Crest, shaved sides | `crest` | Fantasy standard |
| Low bun | `nape_bun` | Bettan and the human cleric: middle part, knot at the nape |
| Half-crown braids | `half_crown` | Lady Aerindel: a plait from each temple over loose hair |
| Braided rows | `braided_rows` | The Sapphire Enchantress: rows with rings that swing free |
| Ragged bob | `ragged_bob` | Wren: uneven ends and a broken fringe |
| Coiled braids | `ear_coils` | Medieval standard: plaits coiled over the ears |
| Three braids | `three_braids` | The dwarf paladin, Lord Mazardan |
| Wild beard | `wild` | King Neptar, the Lake King |
| Curly beard | `curly` | The sorcerer |
| Handlebar beard | `handlebar` | Duke Caedwine |
| Chin curtain | `chin_curtain` | Medieval standard: jaw only, bare lip |

All ten cuts fit all three faces, the beards fit male and dwarf faces. Existing
portraits, saves and styles stay as they are.

## Try it

`game-godot/hairstyles.cmd` opens the fitting room with the new fifteen. **Earlier**
at the top right shows the first fifteen. In the game: **Create character →
Appearance → Hair** and **Beard**. Beards have a page of their own now, because 33
cuts and 18 beards no longer fit on one.

## Rebuild

As in the [first prompt](2026-12-27-portrait-hairstyles.md#rebuild), with these IDs:

```text
python scripts/hero_styles/build.py <IDs from the table>
```

While working on one style, build one face and look at that alone:

```text
python workshop-3d/heads/tools/heads.py styles female/half_crown
G --path game-godot --resolution 640x640 res://tests/hairstyles.tscn -- --review --group 1 --only half_crown --out <absolute-folder>
```

`--cards` and `--review` take `--set`, `--group` and `--only`, so several windows
can share the work. `--review --face dwarf` shows a cut on another face.

## Wording review

Claude (Opus 5.6) wrote and reviewed the labels in separate passes as the same
agent. Inputs were the portraits, the names already in the list and the rendered
cards. The labels describe what is seen, and avoid "moustache", which the list
spells the British way. They have no adventure text catalog consumer.
