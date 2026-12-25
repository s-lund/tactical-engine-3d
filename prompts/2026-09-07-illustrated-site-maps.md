# Illustrated site map experiment

User request: replace numbered site squares with an immersive site background and small sub-location images. Show visited/cleared progress. Hover highlights the location name below. Keep the current maps compact but support larger maps. Use bird's-eye or side/cutaway views as appropriate, indicate above/below spaces, and allow thumbnail travel only when intermediate locations are cleared.

Implementation interpretation stated to user: cleared = visited and encounter resolved, not every optional item or conversation exhausted. Backend owns visits, clearance, route eligibility and travel execution.

Imagegen prompts: landscape 3:2, finely painted classic fantasy RPG atlas backgrounds, readable at compact site-map size, no text/numbers/labels/UI/borders. Four independent assets:

- Mill: coherent abandoned timber/stone watermill side cutaway; loft, grinding floor, miller's bedroom, lower grain store, sluice, flooded undercroft and waterwheel pit; misty riverbank, moss, warm lamplight.
- Village: elevated tiny medieval settlement; tavern upper right, stone chapel lower left, smoking smithy mid left, muddy main street, birches, peat smoke, muted earth/olive and dusk lamplight.
- Cemetery: elevated walled cemetery with underground crypt cutaway; entrance gate, gravestones, disturbed grave row, wooden toolshed, stairs, moss and misty woodland.
- Mine: hillside cutaway; timber entrance, working galleries, stores, guard alcove, prisoner pen, deep chamber and excavation; lanterns, cool stone, worn supports.

Saved source images: assets/site-maps/. Public copies: map-visualizer/public/assets/site-maps/. Both rich indexes include site_map metadata. Art is original presentation; topology and available actions come from the adventure runtime.
