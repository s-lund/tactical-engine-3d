# BM31a botanical environment image prompts

4 October 2026. Built-in `image_gen.imagegen` only, one separate generation per scene, followed by targeted built-in edits where actual pixel review found a defect. Every call set `transparent_background: false`. No API/CLI fallback, reference-source illustration, model substitution or deterministic image edit was used.

Prompt writer, art direction and first pixel reviewer: Codex worker `/root/botanical_environment_assets`; exact model identifier is not exposed in this session. Separate source/pixel review: coordinator `/root` personally inspected the six initial proposed source paintings and metadata; four passed, and the coordinator requested a cabinet visibility correction plus a repaired-span variant. Root then personally inspected both requested edits and independently accepted all seven source paintings/metadata on 4 October 2026 for source/pixel preparation only. No independent writing model or player-facing text authoring is claimed.

Authority: [reviewed G1 briefs](../docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md#individually-releasable-asset-briefs), [botanical manuscript](../docs/adventures/blackmarsh/BOTANICAL.md), [source/design](../docs/adventures/blackmarsh/BOTANICAL_DESIGN.md), [scene briefs](../docs/writing/blackmarsh-botanical.md). Original setting text/cartography: Robert S. Conley / Bat in the Attic Games, 2011, CC BY 4.0; these paintings are original visual adaptations of the reviewed additions. See [SOURCE_REVIEW](../docs/adventures/blackmarsh/SOURCE_REVIEW.md). No old booklet illustration or combined regional image was used as an image input.

All generated outputs were inspected with `view_image`. Rejected/intermediate outputs remain in the tool-generated directory; they are not committed. Selected outputs are copied byte-for-byte into [the reserved source directory](../assets/scenes/blackmarsh_botanical/); the [metadata](../assets/scenes/blackmarsh_botanical/proposed-bindings.json) records source/output paths, dimensions, opacity and hashes. No public asset, manifest/catalog or consumer binding is modified.

## Apron/fork initial

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-51f25459-95c4-45f6-bb1a-70664400ac77.png`.

Disposition: selected: apron_fork-v1.png.

```text
Use case: stylized-concept
Asset type: original painted CRPG exploration background for Blackmarsh botanical dwellings, 1536x1024 landscape opaque PNG.
Primary request: arrival apron and path fork of an abandoned marsh research settlement. One complete environment image.
Scene/backdrop: viewpoint from a broad raised apron of fitted grey stone above shallow reed mud, looking north into a bog. Ahead the dry ten-foot-wide stone approach divides: the worn west span on the left, a sound narrow five-foot-wide eastern stone circuit curving on the right. On the west span show a modest five-foot missing interval between equal-height dry stone banks, ample level stone run-up on each side, and shallow mud only two feet lower; not a deep ravine, river or hazardous chasm. Beyond, exactly four separated small research dwelling roof silhouettes, weathered and broken, visible at distance among reeds. Keep their interiors opaque and indistinct. The eastern circuit stays dry and continuous.
Style/medium: polished restrained low fantasy painterly CRPG environment illustration, natural believable materials, detailed weathered stone, muted reeds, grey-brown timber and sparse muted green foliage; cohesive with classic painted RPG location stills. Soft bright exterior daylight, no magical glow.
Composition/framing: eye-height wide establishing view, the arrival stones occupy lower foreground, fork is readable in midground, four distant roofs remain small, spacious scene with no UI. Natural perspective rather than a schematic or battle grid.
Constraints: unaltered initial environment, no installed repair, rope or spikes across the gap; no extra paths beyond the two stated branches; no annex, secret entrance, cache, internal rooms or reveals. No people, animals, monsters, living tree faces, bodies, equipment closeups, loot, containers with visible contents, signboards, text, glyphs, labels, numerals, watermark, border or logo. Do not show a lake shortcut, hills, waterfall, town castle, deep water or flooded dry path. Fully opaque, exactly 1536 by 1024 pixels.
```

## Herbarium initial

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-6a04bacd-936f-4438-b079-231aaa33b462.png`.

Disposition: rejected: workroom below solid gallery and excessive gallery height.

```text
Use case: stylized-concept
Asset type: original painted CRPG exploration background, Blackmarsh botanical herbarium house. Exactly 1536x1024 landscape opaque PNG.
Primary request: a state-safe empty interior of an abandoned plant research residence: broad drawers along the left wall, a bare desk and nearby cabinet, usable shutter frames separating the outer desk area from the inner workroom, and a stone northern gallery at the back.
Geometry: viewpoint looking north from the level south ground floor. A long continuous stone-supported northern gallery occupies the back of a broad room. Its top is exactly ten feet above ground, the flat ceiling underside is twenty feet above ground, leaving ten feet of clear height above the gallery. The support face is solid masonry all the way to the ground, with no usable space or passage underneath. Across that face, exactly two distinct ten-foot-wide, ten-foot-high strips of irregular but ordinary dry handholds, one toward either end; other face sections are solid. No stairs, ladder, ramps or roof opening. Ground floor approaches the desk, drawers, shutter frame and exit without climbing. Ordinary size desk/drawers provide scale.
Composition: wide interior establishing view, show the solid face and gallery top, both handhold strips and a clearly level accessible foreground. Place shutter frames in midground to separate the workroom; view the mutable shutter panels edge-on, partly occluded, so no braced/closed or deliberately opened state is asserted. Show nearby cabinet chiefly from its side, its door face occluded so no lock/open/damaged state is asserted. No doors or access on the gallery to imply a secret route.
Style/medium: detailed painted low fantasy CRPG environment, muted grey-brown stone, old dark timber, dusty drawers, slight static web fibers on the inner workroom corners, restrained natural texture. Subtle off-camera neutral viewing illumination makes architecture readable for a later lit variant; no fixed light source or daylight-filled windows. Enclosed intact dark ceiling and walls.
Constraints: environment alone, no spiders, people, animals, bodies, living tree faces, weapons, carried gear or loot. Bare desk with no ledger, key, paper, book or collectible. No sample closeup, potions, cache contents, labels, written text, glyphs, numbering, watermark, border, logo, magic glow, floor combat web obstacle, hanging web creature or cinematic shafts of sunlight. No roof/ceiling route, balcony underside, stair access or extra climb strips. Gallery support and ceiling clearance must be visibly consistent. Fully opaque 1536 by 1024.
```

## Herbarium solid-support correction

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-4652adcd-3449-404c-b5f1-81cc9968dc73.png`.

Disposition: rejected intermediate: support fixed; gallery/ceiling proportions still needed adjustment.

```text
Use case: precise-object-edit
Edit target: the attached herbarium environment painting. Correct only its architectural gallery geometry and shutter placement while retaining the empty abandoned herbarium, broad drawers, bare desk, worn timber and stone, restrained painted CRPG style, opaque 1536x1024 landscape.
Critical correction: the northern raised stone gallery is a SOLID STONE PLATFORM, not a mezzanine. Remove every opening, room, shutter, shelf, desk and passage presently drawn beneath the rear gallery railing. Replace that entire rear support face with uninterrupted solid masonry from the ground floor to the gallery floor at ten feet high. The top of this solid raised platform must sit halfway between ground and the ceiling underside twenty feet high, leaving the full ten feet of clear space ABOVE the gallery. A low rail may border the top; show a little empty platform surface behind it. Exactly TWO broad strips of stone handholds rise the full ten feet of the solid face, one left of center and one right of center, each ten feet wide. No stairs or roof access.
Place the workroom's wooden shutter arrangement on the SIDE wall at ground level to the right, viewed obliquely/edge-on; its frames and partial edges are readable, but no central open doorway under the gallery and no closed/braced isolation state. Keep all ground-floor desk/shutter access level. Keep cabinet side view at right; do not add a visible lock or contents.
Retain the left broad drawers and bare foreground desk. No ledger, key, paper, potion, container contents, people, animals, spiders, creatures, equipment, labels, text, glyphs, watermarks or fixed lights. No open space underneath the gallery. This correction is essential; rear face must be fully masonry down to the floor.
```

## Herbarium height correction

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-7245a60c-af48-4534-bc87-8faafcffadfe.png`.

Disposition: intermediate: worker-selected geometry correction; coordinator later rejected visible cabinet door fronts.

```text
Use case: precise-object-edit
Edit the attached corrected herbarium painting. Keep the solid ground-to-gallery masonry with no openings beneath it, the two handhold strips, broad left drawers, bare desk, right cabinet side, right-wall shutter edge, materials and all absent people/items/text.
Single correction: lower the rear gallery floor/rail so the stone support height and the empty vertical clearance above it are EQUAL, ten feet each, beneath a ceiling twenty feet above ground. In this composition the north support wall meets ground near image y=700 and its ceiling near y=95. Its gallery floor should meet the support near y=400, halfway between those points, rather than near y=280 as currently shown. The low railing can occupy approximately y=350–400. Extend the bare upper rear wall to the unchanged ceiling, and shorten both broad handhold strips to rise from the unchanged ground to the lowered ten-foot gallery. Keep exactly two ten-foot-wide handhold strips. A little platform surface may be visible behind the rail. No roof opening or stairs; no room under it. Maintain original opaque 1536x1024 painted CRPG still. No labels, text, glyphs, equipment, collectibles, creatures, extra light sources or new routes.
```

## Glasshouse initial

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-36ebb17d-01a3-4ae7-917a-72a5bca0b0c5.png`.

Disposition: rejected: unauthorized distant castle and broad open-water band.

```text
Use case: stylized-concept
Asset type: original painted CRPG exploration background for Blackmarsh botanical glasshouse residence and outdoor research plot. Exactly 1536x1024 landscape opaque PNG.
Primary request: a small ruined former research HOME beside an outdoor plant-research bed and broken glazing/test frame. The dwelling must clearly read as a modest stone-and-timber residence with remnants of its pitched roof and chimney, not merely a greenhouse or a vast castle.
Scene/backdrop: bright natural marsh daylight. The small abandoned residence stands to the left midground beside outdoor beds defined by low stone borders. A collapsed simple glazed research frame and a few broken glazing panels lean against the beds. Weathered grey-brown timber and muted scrub herbs, low ordinary non-anthropomorphic roots in the borders. Dry flat stone courtyard ground and an exceptionally broad clear dry stone passage extend through the right foreground and midground, spacious enough for two large tree-sized occupants to move later; open sky, no canopy or overhead blocker across the passage. Distant bog reeds surround the raised level dry plot. A clear ground route continues off frame toward the next dwelling, without revealing its interior.
Style/medium: polished restrained low fantasy painterly CRPG environment illustration, detailed natural worn materials, pale grey stone, old brown timber, subdued reed-gold and muted green, realistic perspective and gentle daylight.
Composition/framing: eye-height wide establishing shot; small ruined home and research beds occupy left and center; wide empty dry passage visibly dominates right and foreground. No grid, schematic or UI.
Constraints: static environment only. No people, animals, living named monsters, tree faces, moving branch arms, bodies or bark guardians. No six painted guardian trees, no permanent tree occupants. No magical plants, glow, poison aura, medicine, potions, papers, ledger, key, equipment/loot closeups, labels, text, glyphs, signboards, numbered controls, watermark, border or logo. No hidden annex route, entrance or fifth dwelling. No completed repairs, freshly restored glazing, flooded passage, lake shortcut, stairs, ground height changes or closed corridor. Fully opaque, exactly 1536 by 1024.
```

## Glasshouse horizon correction

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-72385766-1b19-4a65-9935-b2b94b24e172.png`.

Disposition: selected: glasshouse-v1.png.

```text
Use case: precise-object-edit
Edit the attached glasshouse residence/plot painting. One background-only correction: remove the distant castle/tower silhouette at the far-right horizon, remove all distant houses/buildings, and remove the long open-water band/lake in the middle-distance. Replace them with a flat, reed-filled marsh with no large visible open-water shortcut and a low tree line at the horizon. No hills or mountains. Preserve the foreground exactly: the small ruined residence with chimney at left, broken glazing/research beds, broad dry flat stone passage, clear open sky and bright subdued daylight. No new objects, routes, annex, creatures, people, collectibles, labels or text. Keep opaque 1536x1024 and detailed restrained painterly CRPG style. This is an isolated research plot in marsh, with no established sightline to a town/castle.
```

## Cistern initial

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-482fca2b-1167-4804-ad93-c1ceaf8dd1cf.png`.

Disposition: selected: cistern-v1.png; coordinator source/pixel PASS.

```text
Use case: stylized-concept
Asset type: original painted CRPG exploration background for Blackmarsh botanical cistern research dwelling. Exactly 1536x1024 landscape opaque PNG.
Primary request: enclosed abandoned small research home with a mineral-stained stone cistern, sample niches on the opposite wall, a bare writing shelf beneath them, and usable ground-level manual controls.
Scene/backdrop: a simple modest domestic stone-and-timber interior, old enclosed ceiling, weathered brown beams, worn grey stone floor entirely dry and level. On the left, an inset stone cistern basin with still dark mundane water, pale chalky mineral stains on its wall and rim. On the right wall, rows of sober shallow sample niches, mostly empty or carrying plain unmarked dull specimen holders; no valuable jars, potions, plants for harvest or hidden contents. Bare writing shelf underneath, no paper/book. Plain mechanical wooden/iron control lever and wheel at human ground-floor reach beside the cistern, no symbols. An ordinary floor-level service passage on the back/right leads onward and disappears out of sight; no stairs, water entrance or exterior annex glimpse.
Style/medium: polished restrained low fantasy painterly CRPG environment illustration; textured worn masonry and timber, quiet muted browns/greys, modest off-camera warm-neutral viewing light for the later lit variant, no fixed visible torch/lantern, no daylight shafts. Deep corners remain dark but architectural details are readable. No magical glow or fantastical liquid.
Composition/framing: eye-height broad view from the doorway, cistern left and sample niches right, a dry unobstructed ground walkway between them, service doorway at back. Clearly a former residence/research room, not a vast underground cavern.
Constraints: environment alone, no people, animals, monsters, tree faces, bodies, loot, key, ledger, finished written record, potions, magic plants, treasure chest, hidden cache or underwater route. No labels, readable text, inscriptions, pictograms, glyphs, numbers, signboards, watermark, border or logo. Sample identification belongs to later truthful text; paint no sample-label content. No annex clue/entrance or secret room. No repair completion or controls deliberately set to a final state. Fully opaque, exactly 1536 by 1024.
```

## Cottage/court initial

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-e8dde848-7a7e-48e9-b7a2-f043776d9924.png`.

Disposition: rejected: broad water band and exposed moving controls.

```text
Use case: stylized-concept
Asset type: original painted CRPG exploration background for Blackmarsh botanical cottage remains and root court. Exactly 1536x1024 landscape opaque PNG.
Primary request: a small ruined research cottage beside a spacious flat dry outdoor court containing weathered test-frame infrastructure and ordinary roots.
Scene/backdrop: small grey-stone cottage remains with remnants of old timber pitched roof on the left, unmistakably a modest former home. It opens at ground level onto the outdoor court. An old timber and iron test frame lies along the far/right edge with ordinary low roots nearby, not a monstrous tree or creature. Fixed manual control infrastructure is arranged in a clear sequence along the court edge: first stone feed-vent housing, then a low stone drain surround with guide posts, then a fixed frame-release mechanism casing beside the old frame. These are plain unlabelled fixed structures, viewed from their backs/sides; conceal moving vent panels, drain shutter surface and movable release handles so no open/closed/released action state is painted. Do not show roots being actively lifted or released from braces. Broad empty level dry fitted-stone court with clear approaches to each fixed housing; open sky and ample empty space for two tree-sized actors later. Reed-filled flat marsh beyond a low perimeter wall; one ordinary ground doorway to the known cottage, no second side trail, doorway, annex entrance or hidden reserve.
Style/medium: detailed restrained low fantasy painterly CRPG environment, weathered grey-brown stone and timber, muted foliage/reeds, bright gentle daylight, no glow or magical plants. Natural architectural perspective.
Composition/framing: wide eye-height establishing view from the court approach; cottage left, fixed sequence and old frame along right/back, ample open court across foreground.
Constraints: static environment only, no people, animals, living monsters, tree faces, branch arms, permanent guardians, bodies, loot, equipment closeup, papers, key or harvested plants. No completed repairs, new boards, finished isolation, flowing victory water or operated controls. No labels, symbols, readable text, numbers, signboards, watermark, border, logo or UI. No annex disclosure, cache entrance, fifth house, lake shortcut, castle, hills, steps, upper tier or overhead canopy blocking the court. Fully opaque, exactly 1536 by 1024.
```

## Cottage/court correction

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-faa3de32-87b9-44df-a001-f851ba175463.png`.

Disposition: selected: cottage_court-v1.png.

```text
Use case: precise-object-edit
Edit target: the attached cottage and root court background. Keep the small ruined cottage, broad dry level stone court, old weathered research frame and ordinary low roots, three existing control infrastructure placements, open sky and restrained painted CRPG style.
Corrections only: remove the broad reflective open-water bands in the background and replace them with continuous dense reed marsh up to a flat low tree line. No lake, castle, additional buildings or hidden route. For the three control structures, leave only fixed stone housings, guide supports and the fixed frame casing visible; conceal/remove exposed movable vent panels, shutter face, release handles or wheels. Use their side/back-facing casing and stone surround so the image does not show any actual open/closed/released state. No new coverings, repaired boards or signs of completed work. Ordinary roots remain nearby without visible force against released braces.
No people, creatures, tree faces, items, bodies, paper, labels, text, symbols, glow, annex entrance or new path. Preserve opaque 1536x1024 landscape and the current cottage/court composition.
```

## Reserve annex initial

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-25f28164-e0d1-48df-ae2e-9d258dbfd6f6.png`.

Disposition: selected: reserve_annex-v1.png.

```text
Use case: stylized-concept
Asset type: original painted CRPG exploration background for the optional Blackmarsh botanical reserve annex. Exactly 1536x1024 landscape opaque PNG.
Primary request: a separately disclosed outdoor reserve outlet and spacious flat dry stone approach beside a low old retaining wall, with peripheral alder roots and drainage shutter infrastructure.
Scene/backdrop: an isolated raised flat dry stone clearing in reed marsh, no dwellings or core research roofs in sight. Low old grey-stone retaining wall at the back/right. A modest drainage outlet is set into this wall. Its fixed wooden/iron guide posts are visible, but view the outlet from an oblique side angle and let the existing stone wall/rim conceal the actual movable shutter surface and handles; show no crooked/reset position and no repaired or newly installed materials. No flowing success water. The channel is a narrow peripheral drainage depression outside the usable dry stone clearing, not an underwater route or flooded arena. Ordinary grey-brown alder roots crowd the far peripheral bank without anthropomorphic trunks, faces, branch arms or permanent tree creatures. Dense reeds fill the background up to a flat low tree line. Bright gentle natural daylight and completely open sky.
Composition/framing: eye-height wide establishing view from the known dry arrival path into a broad empty level approach, visually ample for two later tree-sized actors plus a four-person party; most foreground/midground stays dry and clear. Low retaining wall and outlet at right/back, no stairs or overhead blockers.
Style/medium: polished restrained low fantasy painterly CRPG environment illustration; weathered masonry, old plain timber, muted green/brown and reed-gold, detailed believable materials and quiet light.
Constraints: static environment only. No people, animals, living named monsters, bark faces, six permanent guardians, bodies, loot, gear, papers, key, magic plants or glow. No doors, cellar, secret cache, extra dwelling, castle, high hills, long open-water bands/lake, additional routes, map labels, text, symbols, numbers, signs, UI, border, watermark or logo. No completed intervention, actor revival, respawn or event animation. This image is a separate annex-only source; reveal it only after actual follow-up admission. Fully opaque, exactly 1536 by 1024.
```

Source/pixel acceptance and actual local verification are recorded in [BM31a delivery](../docs/adventures/blackmarsh/BM31A_ENVIRONMENT_ASSETS.md). This source preparation does not complete in-scene/HUD acceptance; the sole visualizer owner handles actual integration, light/disclosure and operation-state checks later.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

## Coordinator-requested herbarium cabinet correction

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-854ff464-c4b6-4ed6-b89d-923e5ea360a0.png`.

Disposition: selected: herbarium-v1.png; coordinator source/pixel PASS.

```text
Use case: precise-object-edit
Edit target: the attached final Blackmarsh herbarium background. Change ONLY the cabinet at the right edge. Its present visible door fronts imply a closed cache; rotate/recompose it into an unmistakable plain wooden SIDE VIEW, with the entire door front turned away to the right and completely out of sight. Show a solid featureless side panel facing the viewer, no paired doors, hinges, handles, lock, keyhole, visible opening, shelves or contents. Do not add a cover or new object.
Preserve ALL other pixels/composition as closely as possible: northern gallery height, full solid masonry support down to ground, twenty-foot ceiling with equal ten-foot support/upper clearance, exactly two handhold groups, bare left desk, broad drawers, peripheral shutter edge, floor and lighting/style. Do not reintroduce a room or passage beneath gallery, stairs or roof route.
Keep no ledger/key/paper, cache contents, creatures, people, symbols/text, glow or fixed light sources. Opaque 1536x1024 landscape painted CRPG still. Only cabinet visibility changes; its mutable open/closed/damaged state must not be painted.
```

## Coordinator-requested repaired-span variant

Tool output: `C:/Users/big10/.codex/generated_images/01a105e5-2b50-7fc3-ab56-e1a1f6951672/exec-64d26294-8a50-4664-a881-67b50085c6ce.png`.

Disposition: selected: apron_fork-repaired-v1.png; original unrepaired file unchanged; coordinator source/pixel PASS.

```text
Use case: precise-object-edit
Edit target: the attached Blackmarsh arrival apron/path fork painting. Create a separate REPAIRED-SPAN state variant. Change ONLY the small missing interval in the west (left) stone span: restore the missing stones into a continuous stable level dry fitted-stone walkway, with no remaining gap, aligned smoothly and safely with the same-height banks and run-up on each side. The repaired section should match the old grey stone material and path width. No wooden bridge, rope left across the path, extra supplies, scaffolding or new railings.
Preserve the original raised apron, two route branches, stable narrow eastern circuit, bog reeds, shallow mud, exactly four distant broken roofs, empty environment, background tree line, natural daylight, camera composition and restrained painterly CRPG style. No other geography or building changes.
No people, monsters, animals, tree faces, bodies, loot, items, labels, text, symbols, UI, watermark, magical effects, annex or interior disclosure. Exactly 1536x1024 landscape opaque PNG. This variant is only for the actual backend repaired-span state; do not alter the original unrepaired file.
```
