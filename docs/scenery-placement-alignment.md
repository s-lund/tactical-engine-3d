# Placing scenery on tactical maps

**Live maps 1–21.** Run `game-godot\placements.cmd -- --map 7` to open Holms Ridge. The [viewer](../game-godot/placements.cmd) starts on the live layout. Maps 7–21 use disposable campaign openings. **B** toggles the story notes and **F** traces a route.

On maps 7–14 and 16–18, **Tab** restores the previous 14×12 formation, including its original obstacles and banks. Map 15 compares the same room with and without the table. Maps 19–21 compare their 24×24 formations with the previous open floor. The nine [art review scenes](../game-godot/scripts/scenery.gd) remain available separately.

Select a map in the sidebar or use **← / →**, then click a prop or its group. Drag to orbit, right-drag to pan and scroll to zoom. **Q / E** turn 90°. **Tab** compares layouts at the same camera angle. **F** shows cover cells in gold and model bases and facing in teal. **Hide figures** clears the view. **Escape** restores the whole map.

The first three layouts use one-cell scenery units and props that straddle a dry, level edge. The next three add assemblies along the arena rim and a modular ramp on raised terrain. The server sends an assembly only when the party can see its footprint. Standing positions remain clear.

### Comparing clusters

The viewer opens the live **Clustered** mill and **By guard** mine. Press **C** for **Previous** to compare the earlier layout from the same angle. The cemetery keeps its single row with the undead between the graves and the party. **Previous** and **Behind guard** move cover with the models in disposable comparisons. They never write to a game session or save.

| Layout | Placement | Cover from the default starting positions |
| --- | --- | --- |
| Drowned Mill · live | One close pair beside each bandit, staggered across the water. | All 16 party-to-bandit and bandit-to-party checks match the previous layout. |
| Mine · By guard · live | Chest and tools at (6, 3) and (7, 3). The ore box stays near the zombies. | All 24 checks in both directions match the previous layout. |
| Mine · Behind guard · preview | Shift the pair one tile left to (5, 3) and (6, 3). | The guard and three party members gain half cover against each other. |

These are opening positions only. The new cover locations matter once characters move. The sack units also occupy different ledge tiles.

**Place each object for a reason.** A server unit supplies an occupied footprint. A terrain feature can supply a visual cue on a tile that a character may still enter. The map author can also dress the surroundings. Give each of these a distinct placement policy. Choose the model only after the space and purpose are known.

## Choosing a battlefield size

**Start at 24×24 squares** (about 36×36 m in Godot). Check where the fight actually takes place. Keep a cellar, store, crypt or other bounded room within its walls. For a pass, road, trench or beach, extend the approach along the terrain before adding width. Check whether a larger floor buys a choice of routes or just more time under fire. Keep the 1.5 m square, model scale and creature footprints fixed.

### Size review for maps 1–21

The [server](../engine-backend/campaign_arc_scenery.py) now opens 11 battles on larger grids. Four have the full 24×24 area. Seven follow the size and shape of their setting. The other ten maps retain their dimensions. The regional default stays 14×12 for encounters without an authored formation.

Run `game-godot\size-review.cmd -- --map 7` for the [size viewer](../game-godot/scripts/size_review.gd). **Tab** compares each resized map with its former opening at the same camera angle and scale. **Keep** indicates a map left at its existing size. Both viewers use the same [campaign comparison](../game-godot/tools/scenery/sizes.py). It measures the live game first and reconstructs the earlier floor only in a disposable session. See the [rebuild instructions](../prompts/2027-01-02-scenery-size-review.md) and [panel review](writing/scenery-size-review.md).

The source links describe the setting. The dimensions and placements are design choices. **Approach** is the least movement cost in squares from any starting hero to a legal position adjacent to an enemy, with the other figures in place. Diagonals and terrain costs count. Weapon reach, initiative and turns are outside this measure. **Cover** counts changed opening cover results across both attack directions. A single value for approach means the current size stays.

| Map and source | Previous | Live | Approach | Cover | Reason |
| --- | --- | --- | --- | --- | --- |
| 1 [Drowned Mill](../story/fixture-drowned-mill.md#L222) | 12×10 | 12×10 | 5.66 | — | Two dry ledges face each other across the flooded cellar. A 36 m crossing would greatly extend exposure to the bandits’ crossbows. |
| 2 [Desecrated Row](../story/fixture-hollowbeck.md#L195) | 12×12 | 12×12 | 5.00 | — | Nine opened graves run along a single wall. Both ends of the row are accessible. |
| 3 [Mine entrance](../story/fixture-hollowbeck.md#L265) | 10×10 | 10×10 | 3.00 | — | The guard is sitting on a crate just inside a narrow mouth. Keep the short approach and the space outside the threshold. |
| 4 [Dig floor](../story/fixture-hollowbeck.md#L359) | 16×14 | 16×14 | 6.00 | — | The work face, bench, ramp and spoil occupy one cavern. The heaps already divide the approach. |
| 5 [Pen guard](../story/fixture-hollowbeck.md#L338) | 8×8 | 8×8 | 3.00 | — | The guard stands between the prisoners and the iron door of one powder store. |
| 6 [Old crypt](../story/fixture-hollowbeck.md#L212) | 8×8 | 8×8 | 3.00 | — | Eleven shelves line one small vault. The review party carries a torch. |
| 7 [Holms Ridge](adventures/blackmarsh/greywoods_shire/PLAN.md#L47) | 14×12 | 24×24 | 4.41 → 13.49 | 12/24 | On the [terraced farmland](../content/text/blackmarsh_greywoods_shire_slice1.yaml#L92), a hurdle fence and orchard oak leave a three-square gap on the keep path and a longer route around either end. |
| 8 [Ashdown Creek](adventures/blackmarsh/greywoods_shire/PLAN.md#L48) | 14×12 | 24×24 | 4.00 → 10.90 | 5/24 | Put spare logs by the ford path and a fallen trunk inland. Leave a passage for the 3×3 constrictor between them. The ford stays outside the playable area. |
| 9 [Tave Marshes](../content/text/blackmarsh_southern_frontier_slice2.yaml#L96) | 14×12 | 18×18 | 4.41 → 8.66 | 0/24 | The weretigers emerge on a rocky crest. Keep the channels close and give the flankers separate approaches. |
| 10 [Imperial Fleet](../content/text/blackmarsh_smoking_bay_slice1.yaml#L140) | 14×12 | 24×24 | 4.41 → 13.00 | 9/24 | The wreck field leaves the serpent room around both ends of the broken hull. |
| 11 [Azure Trial](../content/text/blackmarsh_smoking_bay_slice2.yaml#L109) | 14×12 | 18×16 | 5.00 → 8.83 | 5/24 | Stage the trial on one coral terrace. Keep the three-square lane between reef heads. |
| 12 [Crystal Trench](../content/text/blackmarsh_smoking_bay_slice2.yaml#L121) | 14×12 | 18×24 | 4.00 → 12.83 | 5/16 | Extend the trench lengthwise. The ribs stay together between the two vent lines. The stated depth gives no floor width. |
| 13 [Rednut River Snake Dens](../content/text/blackmarsh_greywoods_shire_slice2.yaml#L105) | 14×12 | 24×24 | 4.00 → 11.41 | 8/40 | Show a stretch of the inside bend with space for both 3×3 snakes to turn around the log. |
| 14 [Thornbrush Island](../content/text/blackmarsh_castle_intrigue_slice1.yaml#L203) | 14×12 | 18×18 | 5.00 → 9.41 | 7/32 | Extend the run into the fork. Keep the boar trails close together between blackthorn and shale. |
| 15 [Sunken Blood-Scriptorium](../content/text/blackmarsh_castle_intrigue_slice2.yaml#L86) | 14×12 | 14×12 | 5.83 | — | One dry room already has aisles around the inferred table. The shafts remain shuttered. |
| 16 [Muncaester Wagons](../content/text/blackmarsh_borders.yaml#L268) | 14×12 | 24×18 | 5.00 → 8.00 | 9/16 | Extend the bend across the board. The wagons still obstruct the road and both trolls can pass the central wreck. |
| 17 [Shingle Supply Cove](../content/text/blackmarsh_vasan_slice1.yaml#L286) | 14×12 | 18×24 | 5.83 → 12.24 | 2/40 | Lengthen the beach between the ridge and sea. The screens still face the approach and shield the stores. |
| 18 [Ant Queen’s Chamber](../content/text/blackmarsh_northeast_wilds_slice2.yaml#L79) | 14×12 | 14×16 | 4.00 → 7.41 | 5/40 | Add four rows at the approach for the queen and four guards. Keep the walls tight around the cube and eggs. |
| 19 [Egbert’s Farm](../content/text/blackmarsh_ostrobard_slice1.yaml#L113) | 24×24 | 24×24 | 14.66 | — | The muddy yard gives the flock two routes around the sty. |
| 20 [Scytheback’s Silver Mines](../content/text/blackmarsh_dragon_mountain_slice1.yaml#L76) | 24×24 | 24×24 | 16.41 | — | The fighting takes place in a burned settlement outside the adits, with room for a haul road and foundations. |
| 21 [Daur Anthar Viz-Forge](../content/text/blackmarsh_western_wilds_slice2.yaml#L66) | 24×24 | 24×24 | 16.00 | — | The forge hall accommodates the central anvil, benches and two broad work aisles. |

On the 11 resized maps, the shortest hero approach increased from 4.00–5.83 squares to 7.41–13.49. The viewer also measures the live formation without the solid props. The orchard fence and oak raise the shortest trip from 12.66 to 13.49 squares, the Rednut obstacles from 11.00 to 11.41 and the clay ridges from 7.24 to 7.41. On the other eight maps, the new spacing accounts for the increase in that shortest approach.

All nine deployment squares stay clear of obstacles. Every combatant can reach both selected flank positions and the far edge. Each previously reachable opponent remains approachable. All 304 directed opening sight lines remain clear and 67 change cover. The campaign checks include redeployment, checkpoint restore, an AI round, scripted victory and save/load. These measurements describe the opening and do not predict whole-fight balance.

**Fights already in progress.** The server [replays a saved fight](../engine-backend/campaign_combat.py) from its original launch and checks the resulting game state. Changing the grid and starting positions changes that state. All 11 old 14×12 deployment checkpoints failed this check on the new layouts. Finish an interrupted fight on its original build to keep progress. To restart the fight on the new map, choose **Restore precombat checkpoint** in Godot. This discards the saved fight and its progress. In disposable campaigns all 11 expeditions recovered this way and reopened on the intended grids. Checkpoints created on the new layouts replay normally.

## Live placements

Coordinates from [the arena loader](../engine-backend/adventure/arena.py) are zero-based. All 21 live encounters use the shared [Godot placement code](../game-godot/scripts/scenery_placement.gd). For maps 4–6 the server supplies [room anchors](../engine-backend/adventure/hollowbeck_scenery.py) and Godot [fits the models and supports](../game-godot/scripts/hollowbeck_scenery.gd) to them.

| Encounter | What the backend provides today | Placement |
| --- | --- | --- |
| Drowned Mill · bandits | Sack units and cover at (4, 0), (5, 0), (7, 9) and (8, 9). | Each 0.90 m ledge carries a pair of `loft_sacks` and `harvest_sacks` facing the water. Only the mesh shifts inside its square. |
| Hollowbeck · desecrated row | Five headstone cover cells at x = 1, 3, 5, 7, 9 on y = 2. | Five distinct stones face the southern approach. The row stays straight and the tile centres stay clear. |
| Hollowbeck · mine entrance | Crate cover at (2, 2), (6, 3) and (7, 3). | The shallow ore box shares the first tile with a zombie. The chest and tools sit together beside the guard at (5, 3). |
| Hollowbeck · dig floor | Four spoil cells. The one at (2, 7) shares a workbench interaction. | A bench sits on the north edge. Two low banks form a pair and a third turns toward the east. A plank ramp follows all ten raised tiles. |
| Hollowbeck · pen guard | An iron door cover cell at (4, 1). | The doorway and its two flanking walls share the north perimeter's stone base. A shallow step at (4, 0) faces the guard at (4, 2). The gold guide still marks the original cover square on the approach. |
| Hollowbeck · crypt | The [fixture](../engine-backend/adventure/fixtures/hollowbeck.yaml) names the shelves but the encounter has no shelf cover cells. | Four vaulted recesses around the perimeter carry eleven shelf levels. Eight are empty. The viewer party brings a torch. In live play visibility depends on the party's own light and senses. |

## Regional battles

Maps 7–9 use dry, level ground. The [regional renderer](../game-godot/scripts/region_scenery.gd) checks the active arc, encounter ID and grid dimensions before placing the surroundings. The creek and tidal channels stay beyond the grid. Four hurdles and an oak block 12 squares at Holms Ridge. Two timber stacks and a fallen trunk block seven at Ashdown Creek. They provide directional half cover. Tave Marshes keeps a clear floor. The [campaign checks](../engine-backend/tests/test_ridge_creek_marsh_scenery.py) cover all three layouts.

| Map | Scene | Alignment to inspect |
| --- | --- | --- |
| 7 · Holms Ridge | A retaining wall carries the ruined keep road above the orchard. A basket, loose apples and a loaded cart sit together behind the woven fence. | The farm path meets the stair. The drain passes under the same road, with a stain leading toward the jellies. Fallen paving follows the collapsed east bank. |
| 8 · Ashdown Creek | A ranger pennant marks the timber ford. Two stacks of sawn logs share a dry landing. | The trail meets the deck and both ends of the crossing rest on their banks. Low branches clear the standing positions. |
| 9 · Tave Marshes | The rite-keepers stand before a seamless black stone. Prints lead inland from the tidal channel. | The monolith sits on the crest facing the party. The reed beds and floating lilies follow the shallows. |

## Smoking Bay

The [three dives](../game-godot/tools/scenery/bay_openings.py) retain their underwater rules. **F** traces the shortest hero approach on the displayed layout, which can involve a different hero or destination after resizing. Each enemy still has a passage across the map with its full footprint.

The [campaign](../engine-backend/campaign_arc_scenery.py) supplies the eight obstacles as scenery units before deployment. They block movement and offer directional half cover. [Godot](../game-godot/scripts/smoking_bay_scenery.gd) fits a model to each projected unit and adds the banks and seabed. [Regression tests](../engine-backend/tests/test_smoking_bay_scenery.py) exercise deployment, movement, cover, live checkpoint replay and settlement, including both trench bosses.

| Map and story | Interpretation | Effect from the opening positions |
| --- | --- | --- |
| 10 · [Imperial Fleet](../content/text/blackmarsh_smoking_bay_slice1.yaml#L143) | Broken planking leads from the bow to the exposed hull. Two groups of sealed cargo mark where the hold split. The coins, ingots and sealed crates illustrate the existing treasure, with no extra loot action. | Five blocked cells. The serpent can pass either end of the hull. Cover changes on 9 of 24 directed lines. |
| 11 · [Azure Trial](../content/text/blackmarsh_smoking_bay_slice2.yaml#L112) | The merfolk tend gardens on the terraces. Two staggered coral heads reach into the trial ground and leave a three-cell central aisle. | Eight blocked cells. Cover changes on 5 of 24 directed lines. |
| 12 · [Crystal Trench](../content/text/blackmarsh_smoking_bay_slice2.yaml#L123) | The scattered crystal bones belong to a skeleton drawing itself together. The rib cage and vertebrae follow one line across the mud. The vents are an interpretation of the bubbles and imply no hazard. | Thirteen blocked cells. A one-cell gap lets a smaller swimmer cut through. Cover changes on 5 of 16 directed lines. |

## Greywoods Shire and Castle Intrigue

Maps 13–15 open on **Live**. **Tab** shows the previous layout at the same angle and zoom. **B** toggles the story and tactics notes. **F** traces a route in white.

The [regional campaign](../engine-backend/campaign_arc_scenery.py) reserves nine scenery units before placing enemies, familiars and steeds. Their occupied squares block movement and offer directional half cover. [Godot](../game-godot/scripts/shire_castle_scenery.gd) maps their IDs to models and adds the banks and wall bays outside the playable grid. The earlier [river and island](../game-godot/tools/scenery/sizes.py) layouts retain their obstacles. The [scriptorium comparison](../game-godot/tools/scenery/regional_openings.py) removes the table on the same floor. This adds no actions, hazards or rewards.

| Narration and encounter setup | What the story establishes | Inferred placement and effect |
| --- | --- | --- |
| 13 · [Rednut River Snake Dens](../content/text/blackmarsh_greywoods_shire_slice2.yaml#L105) · [Greywoods Shire, slice 2](../engine-backend/campaign_arcs_greywoods_shire.py#L213) | Crimson groves overhang the amber bend. Constrictors and swarms nest in the clay bank. | Two mouths compress a long stretch of bank into the view. Neither is an exit. The [smoke and raft option](../engine-backend/campaign_arcs_greywoods_shire.py#L865) is a separate choice. A rooted tree and a flood-stranded trunk occupy seven squares. Both 3 × 3 constrictors can round either end of the trunk. |
| 14 · [Thornbrush Island](../content/text/blackmarsh_castle_intrigue_slice1.yaml#L203) · [Castle Intrigue, slice 1](../engine-backend/campaign_arcs_castle_intrigue.py#L189) | Blackthorn shelters boar trails above dark shale. One washed-up crate bears Abrams’s brand. | Six two-square thickets divide the trails. Both 2 × 2 boars fit through either fork. The thorns cause no damage. An A over a wave stands for the unspecified brand. The crate rests above the wash line and represents [existing freight recovery](../engine-backend/campaign_arcs_castle_intrigue.py#L852). |
| 15 · [Sunken Blood-Scriptorium](../content/text/blackmarsh_castle_intrigue_slice2.yaml#L86) · [Castle Intrigue, slice 2](../engine-backend/campaign_arcs_castle_intrigue.py#L230) | The dry room holds faintly luminous Viz retorts and closed brass mirror shafts. | Recessed shelves and shutter housings share bonded walls. The inferred three-square writing table leaves both ends open. Its papers and glass are dressing. This is the [surveyed combat branch](../engine-backend/campaign_arcs_castle_intrigue.py#L928), with no solar prism, sunlight or additional light tiles. Opening the shutters resolves the encounter outside combat. |

### Tactical comparison

See the [size comparison](#size-review-for-maps-121) for maps 13–14. On map 15 the same hero travels from (6, 9) to (6, 3) on each floor. The table raises the trip from 6 to 7.66 squares and changes cover on 7 of 16 lines in each direction. Every sight line stays clear.

The generator checks the nine deployment cells, each actor's route across the arena, access to both flanks, and which opposing figures each actor can stand beside. The stationary front rank already screens the rear rogue from the huge constrictors. The live layouts preserve those opening approaches. [Campaign tests](../engine-backend/tests/test_shire_castle_scenery.py) also confirm deployment, restore live checkpoints, let enemies take their turns and settle each battle.

### Rebuild and review

Use the [Smoking Bay setup](../prompts/2026-12-30-smoking-bay-scenery.md) with the earlier scenery installed. Build the eight additions with the workshop Python environment. The full `--placement` build also includes them.

```powershell
python game-godot/tools/scenery/build.py --shire-castle
godot --headless --path game-godot --import
uv run --project engine-backend --locked python game-godot/tools/scenery/encounters.py
godot --headless --path game-godot res://scenes/placements.tscn -- --check
godot --path game-godot --windowed --resolution 1440x810 res://scenes/placements.tscn -- --shire-castle --views 4 --shots pictures/live-13-angles
game-godot\placements.cmd -- --map 13
```

The [outdoor builders](../game-godot/tools/scenery/river_island.py) add `rednut_tree`, `clay_den`, `flood_log`, `blackthorn` and `abrams_freight`. Existing oak, briar, reed, scrub and stone models fill out both shores. The [room builders](../game-godot/tools/scenery/scriptorium.py) add `retort_bay`, `mirror_shaft` and `scriptorium_table`.

See the [integration checklist](../prompts/2026-12-31-scenery-preview-checks.md) and [panel review](writing/shire-castle-scenery.md).

## Borders, Vasan and Northeast Wilds

Maps 16–18 open on **Live**. The [server](../engine-backend/campaign_arc_scenery.py) reserves ten objects across these three encounters before spawning enemies. [Godot](../game-godot/scripts/wagons_cove_warrens_scenery.gd) fits the models to visible objects and adds the scenery outside the grid. The [comparison tool](../game-godot/tools/scenery/sizes.py) restores the former 14×12 formation and object positions in a disposable battle. **Tab** compares both layouts at the same angle and zoom. **B** toggles the story notes. **F** shows the route, occupied squares, bases and facing.

| Map and source | Story | Interpretation and play |
| --- | --- | --- |
| 16 · [Smashed Muncaester Wagons](../content/text/blackmarsh_borders.yaml#L268) · [Borders 0702](../engine-backend/campaign_arcs_borders.py#L964) | Two trolls tear at four overturned merchant wagons by a smoking pit on a muddy bend. | Three wrecks block 18 squares. A fourth lies on the verge. The broken axle and wheel emblem are interpretations. The pit supplies neither fire damage nor a way to suppress regeneration. Both trolls fit around either end of the middle wagon. |
| 17 · [Shingle Supply Cove](../content/text/blackmarsh_vasan_slice1.yaml#L286) · [Vasan 2015](../engine-backend/campaign_arcs_vasan.py#L1016) | Driftwood screens shelter casks, pork barrels and ash oars near a smoking kettle. | Two screens at right angles and two racks occupy ten squares. Guards can turn between the screens or take the wider inland route. The kettle and stores grant no actions. Bluffing and sabotage remain pre-combat choices. |
| 18 · [Ant Queen’s Chamber](../content/text/blackmarsh_northeast_wilds_slice2.yaml#L79) · [Northeast Wilds 2401](../engine-backend/campaign_arcs_northeast_wilds.py#L789) | A closed metal cube stands among the eggs. One in twenty glows. | The surveyed chamber uses a three-metre cube in the far wall and three clutches of twenty eggs. No light tiles, loot or doors are added. Three inferred clay ribs occupy six squares. The 3 × 3 queen and all four 2 × 2 guards can pass on either side of the middle rib. |

Each solid object blocks movement and grants directional half cover. The [size comparison](#size-review-for-maps-121) records the approach and cover changes. All 96 directed sight lines stay clear. The nine deployment squares, access to opponents and existing interactions remain available on each map.

The [campaign tests](../engine-backend/tests/test_wagons_cove_warrens_scenery.py) cover deployment, checkpoint restore, a round of play, victory and reloading the saved campaign. Other encounters, including the cube sentinel in the same warrens, retain their existing layouts.

See the [build and review instructions](../prompts/2026-12-31-scenery-16-18.md) and [panel review](writing/wagons-cove-warrens.md).

## Ostrobard, Dragon Mountain and Western Wilds

Maps 19–21 open on **Live**. The [server](../engine-backend/campaign_arc_scenery.py) selects 24 × 24 for these three encounters, reserves sixteen static half-cover objects across them and deploys the enemies on the far side. Heroes enter from the south in the usual nine-square zone. [Godot](../game-godot/scripts/farm_mines_forge_scenery.gd) fits solid models to the projected objects and keeps the surroundings beyond the playable area.

Press **Tab** for the previous 14 × 12 deployment at the same camera angle and zoom. The [comparison](../game-godot/tools/scenery/regional_openings.py) takes the live opening from a disposable campaign, measures the same large floor without objects and then reconstructs the former formation for review. The earlier floor is available only in the viewer.

| Map and source | Story and opening | Inferred placement and effect |
| --- | --- | --- |
| 19 · [Egbert’s Farm](../content/text/blackmarsh_ostrobard_slice1.yaml#L113) · [Ostrobard 1503](../engine-backend/campaign_arcs_ostrobard.py#L186) | Nine hippogriffs raid a muddy yard with overturned coops, a broken sty and a low wall sheltering the neighbours. Four hippogriffs enter the encounter. | Cart ruts fork around the sty. Each toppled coop lies beside a hurdle. These five obstacles block 14 squares, with room for both flanks of the flock. The wall stays outside the fight. Bare mud costs no extra movement. |
| 20 · [Scytheback’s Silver Mines](../content/text/blackmarsh_dragon_mountain_slice1.yaml#L76) · [Dragon Mountain 1902](../engine-backend/campaign_arcs_dragon_mountain.py#L183) | A wyvern and manticore patrol a burned town. The glassy foundations, broken carts, collapsed workings and Raven satchel all come from the narration. | A continuous ridge and two slag heaps frame the adit. Matching foundation runs turn at right angles along the haul road. Four footings and two carts block 16 squares. The satchel belongs to the [site survey](../engine-backend/adventure/dragon_mountain_operations.py#L561). The adit is closed and the glass is harmless. |
| 21 · [Daur Anthar Viz-Forge](../content/text/blackmarsh_western_wilds_slice2.yaml#L66) · [Western Wilds 0105](../engine-backend/campaign_arcs_western_wilds.py#L234) | Viz runs through the fractured pit wall of Gamli’s cold forge. The story describes one guardian. Combat includes the guardian and a basalt elemental. | Paired workbenches flank a central anvil on unworked stone. They occupy 12 squares in all. Recessed bays turn the corners and meet the fractured pit wall. The near wall is shown in section. The pit and blind arches are outside play. The seam adds no light tiles or loot. |

The [backend comparison](../game-godot/tools/scenery/regional_openings.py) tests movement from every opening position with everyone else in place. **Nearest** is the least movement cost for any combatant to finish beside an opponent. It is measured in squares and can span turns. It does not predict when a ranged attack or a creature with reach can strike. **Sample** follows the same party member from deployment to the row just south of the central enemies. The three costs separate the effect of resizing and redeployment from the detour around solid scenery.

| Map | Nearest, previous → live | Sample, previous / live coordinates | Sample, previous → open 24 × 24 → live | Enemy → hero cover changes | Hero → enemy cover changes |
| --- | --- | --- | --- | --- | --- |
| 19 | 4.41 → 14.66 | (6, 9) → (6, 4) / (11, 21) → (11, 4) | 5 → 17 → 18.66 | 3/16 | 5/16 |
| 20 | 5 → 16.41 | (7, 9) → (7, 4) / (12, 21) → (12, 5) | 5 → 16 → 16.83 | 2/8 | 3/8 |
| 21 | 5 → 16 | (6, 9) → (6, 4) / (11, 21) → (11, 5) | 5 → 16 → 16.83 | 1/8 | 3/8 |

The last two columns compare previous and live starting positions. Comparing the empty and furnished large boards gives the same counts. All 64 directed sight lines remain clear. Both flanks admit every 2 × 2 creature and every hero. Every previously approachable opponent remains reachable. Each encounter retains nine legal deployment squares, the lighting, available actions and interactions.

See the [build and review instructions](../prompts/2027-01-01-scenery-19-21.md) and [panel review](writing/farm-mines-forge.md).

## Story and tactics brief for each new layout

Identify any feature that might make a player ask who built it, what it contains or where it leads. Cite its story source, explain the inferred arrangement and state what the player can do with it. For example, the [lead box and its contents](../story/fixture-hollowbeck.md#L222) appear in the crypt text. Ashdown's [timber ford](adventures/blackmarsh/greywoods_shire/PLAN.md#L48) has an inferred raised deck and rope rails. A player cannot use the scenery to cross the map boundary.

Consider the centre of the battlefield first. Preserve meaningful open space where it suits the site. Keep walkable squares free of solid decoration. For a proposed obstacle, compare both routes and cover in a disposable game, including deployment and clearance for the largest creature. Review those gameplay changes separately from visual placement before adopting them in play.

## How to place a piece

1. **Identify the anchor.** Existing scenery keeps its unit ID, kind, footprint, position, facing and lifecycle. For terrain, have the backend retain the association between each authored feature and its resolved cells. Expose optional, visibility-filtered placement hints through [GameState](../engine-backend/models.py) with a stable feature ID, family, cells or edge, facing and support type. Keep presentation out of the rules calculation. Older maps and clients can ignore missing hints. Never derive geometry from the prose or the combined cover list.
2. **Describe the physical model.** Extend [generated model cards](../game-godot/tools/scenery/build.py) with a local contact point, front direction, ground outline, upper extent and permitted rotations. Measure the mesh, then review exceptions by hand. Separate a tree's trunk from its crown. Mark shelf backs, door thresholds, wall ends, hanging hooks and waterlines where relevant. Reuse the lantern flame point.
3. **Snap to the map.** Reuse [Battle.spot](../game-godot/scripts/battle.gd) for units and [Land.place](../game-godot/scripts/land.gd) for terrain. One tile spans 1.5 m. Grid x runs east along +X and grid y south along +Z. A 2×1 unit starting at (4, 5) centres on (4.5, 5), or world XZ (−1.5, −0.75) m on a 12×12 board. For an edge anchor, move half a tile along its normal. Rotate the model about its contact point so the chosen anchor stays fixed. Apply the correction to the mesh child, preserving the unit root and footprint.
4. **Seat and test the base.** Check all contact points against solid support, including raised banks. Reject rigid pieces spanning incompatible heights or voids. Use the water surface for floating ice and the bed for coral. Camera cutaways must never change support. Keep the centre of enterable tiles clear for a standing figure. Reserve space for interactions and approaches. Use static clearance so a piece stays put when a character moves.
5. **Choose a stable variant.** Prefer a valid authored choice. Otherwise filter by site, purpose, fit and orientation, then choose deterministically from the remaining models using map and feature IDs. Process connected structures before isolated props and vegetation. Keep scale true. If nothing fits, retain the original unit model or terrain marker. Skip optional decoration. Report the reason in the viewer.

## Alignment by environment

| Site | Direction and spacing |
| --- | --- |
| Keep ruins | Match wall ends and corners by explicit connectors. Maintain staggered stone joints across joins. Leave a deliberate break where ends are incompatible. Align pillars to the same building axes. |
| Cemetery and crypt | Face graves toward the path and shelves into the aisle. Keep shelf backs flush with walls and give doors room to open. |
| Mine and mill | Align crates, sacks and carts with beams or haul routes. Seat posts on the floor and suspend lanterns from a verified hook. Only active light sources emit light. |
| Greywoods | Group shrubs by the path edge. Allow crowns to overlap above head height. Keep trunks clear of paths, fallen birches along verges and woodland pines snow-free. |
| Tave Marshes and Smoking Bay | Break reeds into uneven patches following shallow banks. Cluster coral on submerged ground and keep swim routes readable. |
| Frozen Coast | Seat floes at their waterline. Align ridges with the shore. Only show a traversable-looking bridge where the map provides a crossing. |

## Delivery and acceptance

1. **Fit and inspect.** Add a viewer overlay for cell boundaries, contact outlines, facing arrows and rejected placements. Start with the mill, cemetery and mine. Toggle old and new art at the same camera angle. Keep manual orbit and add four quarter-turn views.
2. **Prove the live path.** Compare identical encounters with placement enabled and disabled. Require unchanged movement, cover, line of sight, targeting, deployment and interaction results. Check fog, destruction, camera fading, save/load and replay. No duplicate props, hidden information, sliding bases or blocked clicks.
3. **Expand by site.** Review the other environments in the same viewer, including a 2×2 tree, a rectangular cart, a wall corner and a shoreline. Check all 22 families across the three collections. Record overrides by stable feature ID. Keep unsuitable pieces available in the gallery until a compatible location exists.
