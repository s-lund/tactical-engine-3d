# BM19 asset brief — the lower works

Status: final manifest, 30 September 2026 (BM19). It replaces the provisional
image table in [BM16 §7](BM16_RECONCILIATION.md#7-image-work-c-for-later-milestones).
This is the work for plan step **BM19a** (user-created images). Integration,
checks and wiring stay with the primary agent in BM19a's handoff and BM22.
Identities and rules come from [UNDERCASTLE_L2.md](UNDERCASTLE_L2.md) and
[UNDERCASTLE_L2_CONTRACTS.md](UNDERCASTLE_L2_CONTRACTS.md); art never changes
stats, footprints, blocking or disclosure.

**Delivery update, 30 September 2026:** the seven room paintings, unsealed chapel
and entrance-only schematic are delivered and indexed in
`assets/blackmarsh/undercastle_l2/`, with byte-identical public copies.
The Wight South master and its non-graphic revision were rejected at that time.
**Completion update, 2 October 2026:** BM22 delivered all five directional sheets
and the portrait through built-in ImageGen, with pixel, four-yaw, held-pose and
live HUD checks. BM19a's asset prerequisite is complete. BM22 also supplies the
presentation bindings and disclosure checks. See [the asset delivery record](BM19A_ASSETS.md)
and [BM22 evidence](BM22_PRESENTATION.md).

## What is needed

| # | Asset | Kind / role | Size | New or reuse |
| --- | --- | --- | --- | --- |
| 1 | Wight combatant (Castellan Voryn Thale) | `wight`: idle, attack, defend, hit, downed sheets | 2048×256 each (8 cells of 256×256) | **new** |
| 2 | Wight portrait | `wight` portrait, also Thale's dialogue portrait | 384×512 (3:4) | **new** |
| 3 | Seven room paintings | scene backgrounds | 1536×1024 each | **new** |
| 4 | Chapel, unsealed | scene background variant for level one's chapel | 1536×1024 | **new** |
| 5 | Lower-works schematic | map background | 1536×1024 | **new** |
| — | Skeleton, Zombie, Ghoul, Specter | existing `burial_skeleton`, `zombie`, `ghoul`, `specter` sheets and busts | — | reuse, no work |
| — | Warden Ilvaren Sael | existing `ilvaren.png` bust | — | reuse, no work |

The Wight is the only new creature. Grill answer (30 September): add only
creatures the Blackmarsh source names. Locale 0918 lists Atacyl's forces as
"skeletons, zombies, wights, and lesser wraiths" (RTF line 274). The Wraith
(CR 5) is too strong for a level-3 party and is deferred to a later district.

## 1–2. Wight: Castellan Voryn Thale

**Where it appears.** One fight: `encounter.bmu2.castellan` in the castellan's
hall, at tile (7,2) facing south, with two ghouls and four zombies. He also
speaks once on the party's first arrival (`bmu2.thale.challenge`), shown with his
portrait in the dialogue panel. On the grid he is an ordinary Medium enemy with a
1×1 footprint, the same cell scale as the mage and fighter.

**Identity lock (one line).** A tall, gaunt human corpse who was once the officer
of Atacyl's guard: grey-brown skin dried tight over the skull, sunken eyes with
dull pale pupils (no glow), long lank grey hair, a century-dead soldier still
standing to attention. He wears dark **studded leather armor** with iron studs,
worn and cracked, over a faded dark-red tabard or sash (his only rank mark).
He holds a plain **steel longsword** with a pitted, blackened blade. A **longbow**
and quiver are slung across his back. Muted earth tones, grimdark, no magical
glow, no smoke or aura: his Necrotic damage is not drawn.

**Silhouette versus existing undead.** Upright and armored, unlike the stooped
bare-limbed ghoul, the shambling zombie or the rag-robed burial skeleton. He is
flesh, not bone, and solid, not the translucent grey robes of the existing
specter. The bow over his shoulder makes him readable at a glance.

**Sheets** (asset-creation contract,
[SKILL.md](../../../.agents/skills/asset-creation/SKILL.md)):

| Pose | Held pose | Notes |
| --- | --- | --- |
| idle | Standing guard, sword point-down in front of him, both hands on the hilt | Bow on back in every direction |
| attack | Committed overhead or diagonal sword cut | One held pose, used for sword, bow and Life Drain alike (the visualizer has one attack pose per kind). Do not draw a bow shot. |
| defend | Sword raised across the body in a guard | Same person and gear |
| hit | Recoil, head and shoulders thrown back | Not a death crumple |
| downed | Collapsed on his back or side, sword fallen beside him | Existing undead in this campaign all have a downed sheet |

Eight directions per sheet, in order `S, SW, W, NW, N, NE, E, SE`. Each cell is
256×256 RGBA with binary alpha, figure height 210, top pad 31, foot gap 15, and
the body centered near x=128. Render on pure `#000000`. Elevated isometric
camera about 40° down. SW/W/NW face left, SE/E/NE face right, N shows the back
of the head. He holds the sword in his right hand; do not mirror it.

**Portrait.** A 384×512 painted head-and-shoulders bust of the same man: studded
leather collar, the dark-red sash at the shoulder, bow stave visible behind one
shoulder. Dark painted background, not a `#000000` void, and no glow. Classic CRPG
party-bar style, as the existing
[specter bust](../../../map-visualizer/public/assets/sprites/portraits/specter/specter_portrait.png)
(which he must not resemble).

**What you deliver.** Either finished sheets, or 1024×1024 source renders named
`wight_{i}_{DIR}.png` and `wight_{pose}_{i}_{DIR}.png` (with `i` 0–7 in the order
above), plus the portrait. The primary agent then stitches and checks them.

**Files and code this touches** (primary agent, BM19a handoff):

| Place | Change |
| --- | --- |
| `assets/sprites/enemies/undead/wight/` | `source_renders/`, `raw_frames/`, `wight_spritesheet_2048x256.png`, `wight_{attack,defend,hit,downed}_spritesheet_2048x256.png` (built with `.agents/skills/asset-creation/scripts/build_sheet.py --stem wight --asset-dir assets/sprites/enemies/undead/wight`) |
| `assets/sprites/enemies/undead/catalog.json` | New variant `{kind: wight, loadout: wight, stem: wight}` |
| `assets/sprites/portraits/wight/wight_portrait.png` | Portrait; copied to `map-visualizer/public/assets/sprites/portraits/wight/` |
| `map-visualizer/public/assets/sprites/enemies/undead/wight/` | Public copies of the sheets |
| `assets_index.json` and `map-visualizer/public/assets/assets_index.json` | Merge (never overwrite) five sheet entries (`role` idle/attack/defend/hit/downed, `frontend_bindings` IDLE/POSES) and a portrait entry (`role: "portrait"`, `aspect: "3:4"`) |
| `engine-backend/models.py`, `map-visualizer/lib/types.ts` | Add `"wight"` to the unit kind unions |
| `map-visualizer/lib/assets.ts` | Idle and pose URLs, `portraitForKind("wight")`, cache-bust query |
| `engine-backend/adventure/srd_ref.py` | `"Wight": "wight"` (BM20 adds the exact stat block in `srd/monsters.py`) |
| Speaker portrait | Thale's dialogue portrait maps `actor.bmu2.thale` to kind `wight` through the level-two presentation bindings (BM22) |
| Debug spawn | `?check=wight` in `engine-backend/game.py` / `main.py` for the battle-map check |

**Acceptance** (asset-creation Check): `check_sheet.py` PASS on all five sheets;
contact sheets inspected; battle map beside the mage at all four camera yaws
with no grid showing through; one default-camera crop per combat pose; portrait
in the HUD inspect panel. BM22 then checks the castellan fight at four yaws.

## 3–4. Room paintings and the unsealed chapel

Style reference: the BM14 paintings in
`map-visualizer/public/assets/blackmarsh/undercastle/` (for example `chapel.png`,
`study.png`). The same painted, candle-and-torchlit stone look, with the camera
at standing eye height looking into the room. **Empty architecture only:** no
people, creatures, bodies, loot, documents, open or closed containers, trap
details or anything that changes with game state. Darkness is handled by the
game (it hides the picture without a light), so paint each room as if lit by
a torch held at the doorway.

| File (`.../blackmarsh/undercastle_l2/`) | Room | Paint | Leave out |
| --- | --- | --- | --- |
| `descent.png` | Broken stair | Narrow stone steps spiralling down, worn hollow in the middle; a hooded elven lamp on an iron hook at the top; broken slab edges at the top landing | Sentries, the rooms below |
| `hall.png` | Hall of oaths | Long vaulted hall; stone tablets on both walls cut with rows of names; stone benches beneath them; heavy double doors at the far end with empty iron bar brackets | Skeletons, zombies, bones, bars in place |
| `archive.png` | Archive | Small vaulted room; shelves on three walls with books rotted into grey lumps; an empty wooden reading stand facing the door; a length of chain bolted to the wall | The ledger, the coffer, dart holes, any passage detail |
| `ring.png` | Binding room | Bare square room; a ring of silver inlaid in the floor, about three strides across, scored with small marks all round; cold grey stone | Specters, the notes bundle, any break in the ring |
| `cistern.png` | Cistern | Low vault on squat pillars over still black water, knee-deep; a stone ledge along one side; a doorway on the far side above the waterline | Ghouls, zombies, anything in the water |
| `castellan.png` | Castellan's hall | Narrow hall; a high-backed stone or dark-wood chair against the far wall; a doorway behind it in shadow (neither clearly open nor shut) | The castellan, ghouls, zombies, bodies |
| `workroom.png` | Workroom | A long stone table with channels cut into its top running to a floor drain; iron rings set in the table's sides; at the back, a stair opening packed solid with fallen rubble | The chest, bodies, blood, instruments |

**Chapel, unsealed** (`chapel_unsealed.png`): the same chapel as level one's
`undercastle/chapel.png` (same columns, altar and candle niches), but the arched
slab behind the altar is broken into three pieces lying on the altar steps, with
a narrow stair opening behind it and a hooded lamp on a hook beside the opening.
No sentries, no loyalists, no crawlway detail. The game shows it only after the
party accepts the second commission.

## 5. Lower-works schematic

`lower_works.png`, 1536×1024: a map background in the style of level one's
`undercastle/undercastle.png`. It shows **only** the broken stair's entrance on an
otherwise empty field. Rooms, names and passages are added by the game as the
party visits them. No room outlines or labels are painted, because they would
reveal the level before it is explored.

## Handoff after you deliver

1. The primary agent stitches and checks the Wight (asset-creation loop), wires the
   files in the table above and merges both indexes. Any failed check goes back to
   you with the contact sheet and the failing frame named.
2. The room paintings, the chapel variant and the schematic are copied to
   `map-visualizer/public/assets/blackmarsh/undercastle_l2/` and bound in
   `engine-backend/adventure/fixtures/blackmarsh_undercastle_l2.presentation.json`
   (BM22). BM22 checks disclosure (dark rooms, unvisited rooms), desktop sizes and
   the four combat yaws.
3. Until the Wight art exists, BM20's combat tests can run with the idle fallback;
   BM22 and BM23 cannot pass without it.

Source credit: Blackmarsh text and cartography by Robert S. Conley (CC BY 4.0);
see [SOURCE_REVIEW.md](SOURCE_REVIEW.md). The Wight's game statistics come from
SRD 5.2 (Monsters → Wight, `rules/SRD_CC_v5.2.pdf`); its appearance here is original.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
