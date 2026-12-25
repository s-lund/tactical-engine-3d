# Hollowbeck backgrounds and mill water corrections

Request: replace the 15 crude Hollowbeck environment placeholders with proper backgrounds matching the mill art and the illustrated site maps. Check physical plausibility, including gravity and water.

Method: built-in image_gen, one image per asset, 1536x1024 PNG. References: assets/sprites/environments/mill_floor/mill_floor.png and assets/site-maps/{village,cemetery,mine}.png. Story: story/fixture-hollowbeck.md and story/fixture-drowned-mill.md. Preserve existing runtime keys. No combatants baked into the environment art.

## Shared generation prompt

Use case: illustration-story. Create ONE finished 1536x1024 landscape CRPG environment background. Match reference 1 mill art: detailed grounded painterly realism, weathered stone and oak, muted charcoal/brown/olive, practical warm lanterns with cool ambient light. Readable midtones, restrained atmosphere. Reference 2 is site architectural palette only, not a composition to copy. Wide eye-level or slightly elevated immersive view, not map, diagram or cutaway. No people/monsters, text, labels, UI, collage, modern objects, magical glow. Coherent perspective and construction: beams rest on posts with ground contact, masonry carries weight, ropes taut and attached, lanterns hooked securely, rubble rests on ground, water surface horizontal and gravity-driven downhill only. Scene:

## Per-location prompts

Tavern: The Kettle and Crow common room, poor rural inn matching village timber-and-stone architecture. Stout supported oak posts and beams, real stone hearth and chimney, wooden bar, tables and benches on level floor, tankards, caretaker bedroll; practical lanterns and cool window light. No people, text, UI or floating objects.

### street

Reference site: village.

Hollowbeck muddy village street. Same modest timber-and-stone buildings as village reference: large gabled inn to right, working smithy chimney to left, small slate-roof chapel further along lane, small cottages, birch scrub, low fences. Rutted mud with shallow puddles in low depressions, cloudy autumn daylight, sparse warm windows. Human scale village, no city walls.

### chapel

Reference site: village.

Inside Sister Ilve's small poor village chapel, slate-roof building from map. Rough fieldstone walls, sturdy simple timber roof, worn stone floor, a few plain wooden benches, modest stone altar with candles, clean linen bandages and water basin on side table for treating villagers. Small narrow windows, humble and cared for, no grand cathedral or elaborate religious symbols.

### smithy

Reference site: village.

Hallam Vetch's small working village forge interior, timber and fieldstone building. Stone-built forge hearth against masonry chimney, orange coals inside hearth, bellows beside it, anvil secured on broad wooden stump on ground, hammers and tongs hung on wall hooks, iron stock stacked horizontally, workbench holding crowbar and an unlit lantern. Functional layout, soot beneath chimney hood, no molten streams or fire on floor.

### grounds

Reference site: cemetery.

View from inside unlocked iron cemetery gate, uphill fieldstone-walled village burial ground among birches. Worn graves two centuries old, grassy earth and stable headstones, squat stone crypt at top of rise with timber door beneath low stone arch, small caretaker's timber shed left, path and eastern row of disturbed graves right. Match site reference landmarks, no cutaway underground display.

### desecrated_row

Reference site: cemetery.

Along the cemetery eastern fieldstone wall: nine opened human graves receding in an orderly row, each with neat heap of black earth mixed with grey crushed mine tailings beside it. Old headstones and small grave goods left among spoil. Empty grave holes with credible soil walls and visible bottoms, no bodies or monsters. Birch crowns beyond wall, cold overcast daylight; framing makes the line of nine grave openings legible.

### shed

Reference site: cemetery.

Inside Wat's tiny cemetery caretaker shed, weathered timber walls and supported rafters, simple cot, shovel rake and pick on hooks or leaning securely, small worktable with closed burial ledger and ink pot, oil lantern on tabletop, muddy boots, door opens to cemetery grass and fieldstone wall. Intimate practical poor worker shelter, no people, no readable writing.

### crypt

Reference site: cemetery.

Inside old Hollowbeck crypt: SINGLE modest vaulted fieldstone chamber under the squat hillside entrance. Eleven individual stone burial shelves built into sturdy thick side walls, eight empty, three with quiet wrapped remains; no gore. Deepest shelf has a small closed lead box and modest grave goods. Stone stair and doorway behind viewpoint, cold dim daylight plus practical lantern. Continuous supported barrel vault, grounded dry dusty slabs, no giant cathedral, no freestanding coffins replacing shelves.

### m1

Reference site: mine.

Old Ridgewater mine adit on birch-covered hillside. A twelve-foot-wide stone-framed opening reinforced by substantial timber posts and lintel; pried-off boarding stacked securely to one side, grey mine tailings bank sloping below entrance, a crate and lantern just inside dark tunnel, tunnel continues inward. Human scale, autumn cool daylight, realistic hillside support. No guards.

### m2

Reference site: mine.

Ridgewater Sorting Floor: wide LOW ore-sorting gallery. Old sorting tables, broken ore on ground. At far western end roof has partially collapsed into a natural pile of angular stone and rotten timber. One sagging beam rests diagonally supported by rubble and remaining upright, leaving a clearly low crawl gap under it toward next passage. No levitating rubble, unsupported huge slabs, water, or expansive high cavern.

### m3

Reference site: mine.

Ridgewater Flooded Drift: timber-supported mine passage descends gently into a forty-foot long knee-deep pool. Water surface is one perfectly horizontal plane, waterline equal along walls, banks of spoil remain dry either side. An anchored wooden ladder on side rises to dry upper passage M4. Dark still murky water, lantern on dry high wall hook, subtle reflections, visible submerged floor near shallow edge. No waterfall, upward stream, stairs made of water, rats or people.

### m4

Reference site: mine.

Ridgewater Winch Head: vertical shaft in rocky chamber with a rotted timber hoist platform, credible heavy winding drum anchored in timber frame on solid ledge, taut rope passing over supported pulley and descending vertically into shaft. Separate fixed ladder continues down wall toward lower drift. Side ventilation adit admits cold daylight from birch hillside. Platform on crossbeams visibly supported at rim, shaft dark and deep. No specter, hanging unattached machinery or impossible bridges.

### m5

Reference site: mine.

Ridgewater Pen: DRY former powder store, compact solid stone chamber with heavy iron door open in thick doorway. Four empty sleeping places of straw and rough blankets, four wall-anchored shackles with chains hanging naturally to floor. Bucket, small water jug, meagre bowls, lantern securely hooked near entrance. Exhausted prisoners represented through possessions only, no people, blood or torture devices. Door has real hinges and latch.

### m6

Reference site: mine.

Ridgewater Dig Floor: end of old mine opened into work cavern, fresh western rock face being excavated, orderly spoil heaps, picks leaning against wall, wheelbarrow on floor. Broad plank ramp on closely spaced trestles goes up a low spoil bank toward work face. Several oil lanterns hang from iron hooks fixed to ramp uprights, lighting below and around it. A narrow worked cut leads beyond toward sealed chamber; not an enormous broken magical portal. No workers, skeletons or bodies; coherent load-bearing ramp and rock structure.

### m7

Reference site: mine.

Ridgewater Sealed Shaft: round dry cold chamber of old stone, at far wall an ordinary heavy ancient stone door fully shut, a SINGLE fist-sized round socket inset at waist height. Bare rock and sparse old masonry, narrow entry passage, vertical shaft opening at side overhead for hoist access, old rope descending at side. Practical modest lantern light, muted cold greys. No altar, glowing symbols, treasure piles or floating sphere: the story's metal sphere is carried by a character and must not be baked into background.

## Correction prompts

### crypt

Edit this image only to correct burial count. Preserve camera, stone vault, lighting, stairs, lead box and grounded masonry. There must be ONLY THREE wrapped remains total: retain just the three along the top row of the right wall; remove ALL wrapped remains from the middle and bottom rows, leaving dusty bare stone. Do not add bodies elsewhere. No other changes.

### wheel_turning

Edit this running wheel scene, preserve its detailed dark painted realism, stone pit, oak wheel and overall camera framing. CRITICAL story correction: this is an UNDERSHOT waterwheel. REMOVE all water above axle height, all top-fed spill, any overhead flume and water curtains running down the wheel. Show a shallow stream flowing along the BOTTOM of the masonry race, contacting only the lowest paddles below the horizontal axle, continuing down a clear downstream channel. Large vertical wheel properly concentric on a straight horizontal axle supported by solid bearings on masonry piers BOTH sides. Upper wheel dry-ish dark timber, no top cascades. Subtle motion blur restricted to rim, lower ripples downstream, no whirlpool. Simplify incongruous right-side machinery into coherent timber-supported axle drive, no unmeshed floating gears. Lantern safely on dry ledge. Maintain one 1536x1024 landscape environment, no people, text, diagram or cutaway.

### sluice_closed

Edit the supplied closed sluice scene, keep same dark realistic painted style and broad camera layout. Physically coherent oak-and-iron vertical sliding sluice across a narrow stone water channel. Closed gate lowered fully to stone sill, held in two guide grooves. Lifting chains attach to TOP edge of gate and run vertically taut upward to a supported winding drum overhead; remove dangling central chain and unrelated giant gears at right. Show clearly confined horizontal upstream water against gate, quiet damp downstream channel and dry raised stone walkway with lantern safe above water. No water issuing magically from wooden posts, no fountains, no uphill flow. Thick supported gate frame and solid masonry. No people, text, UI. 1536x1024 landscape. Story-specific mechanism: rusted lifting chain runs from gate over anchored pulleys at walkway six feet overhead to a stone counterweight in a guided side recess. Use this counterweight system instead of winding drum. Fine leakage AROUND gate frame is allowed, issuing from actual upstream water pressure, not from wood above water level.

### wheel_turning

Precise edit: remove the entire diagonal cross-shaft that incorrectly branches from the main wheel axle toward the upper-right, and remove its extra bearing on the right-hand masonry pier. Preserve the short straight wheel hub axle ending in its nearest bearing atop foreground pier. There is ONE straight axis perpendicular to wheel plane; no T junction. Rear bearing is hidden behind wheel. Keep wooden wheel, stone race, supported room and lighting identical. Show gentle motion only at bottom paddles and rim and water moving UNDER the wheel, never over top. All water remains below axle. No extra machinery. 1536x1024.

### sluice_open

Create matching OPEN state of this exact sluice. Keep camera, room, lanterns, counterweight mechanism, guide posts and palette identical. Lift the existing oak gate VERTICALLY inside grooves to expose passage beneath. Chains remain taut and shortened on gate side; counterweight at right lowers correspondingly in its guide. Reveal a stone-lined watercourse through the opening sloping gently DOWN away from camera toward lower undercroft; contained water flows from foreground through gate and DOWNSTREAM into distance with mild turbulence below sill. No uphill water, water curtains from posts or waterfalls from gate. One 1536x1024 image, no people or text.

### wheel_jammed

Make the matching JAMMED state of this exact undershot mill wheel scene. Preserve camera, wheel size, straight short hub axle and foreground bearing, masonry, woodwork and light exactly. Wheel stationary and sharp. Add a credible heavy waterlogged broken timber wedged between LOWER paddles and stone race, with accumulated silt and lodged branches at bottom blocking rotation. Dark standing water in pit with slight ripples; keep water below axle. Upper wheel unchanged, no top feed, no cascades, no new gears. Debris grounded and visibly caught, not floating overhead. No people or text. Single 1536x1024 landscape.
