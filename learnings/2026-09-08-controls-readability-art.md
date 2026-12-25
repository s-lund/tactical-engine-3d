# Formation and presentation acceptance

The accepted adaptation is mouse placement/swapping in the existing 3×3 zone before every combat. Direct resolver fixtures still start in combat so they can exercise their intended rule, while normal start/init and authored encounter transitions enter deployment. Setup validates full footprints, reserves all nine cells, and leaves resources untouched.

An encounter-wide occupancy assertion found that Hollowbeck's dig-floor placement restarted `n` for each creature specification, putting a zombie on a cultist. Use the encounter-wide index for that row.

Refreshing a normal active game previously returned to the menu because only debug queries restored state. Remember active play separately from creator/party drafts, restore server state on refresh, and clear that marker on an explicit return to the menu.

The directional audit found byte-identical South frames in multiple Hollowbeck combat poses, dog variants and Kessel, along with generic bone-pile downed bindings for living species. Inspect both distinct-frame counts and actual body directions: the ghoul's NE head faced forward even though its back was visible. Regenerate the incorrect views; never mirror or change billboard pivots to hide them.

Generated poses with extended limbs can fail the fixed foot anchor when their silhouette reaches a cell edge. Regenerate compact stances or use the intended creature-scale target height, then rerun the unmodified checker. Downed heaps use a deliberately low silhouette; they must not be enlarged into standing-height bodies.

Three.js caches shader programs across materials. A closure-dependent `onBeforeCompile` water variant needs a matching `customProgramCacheKey`; a React key alone does not prevent wet material code being reused for dry heroes. Keep water paint opaque on existing sprite pixels and preserve the ground pivot, nudge and layered render pass.

Undertow resolved displacement before playback, so the client only saw a teleport. Serialize the old defender tile and animate toward the authoritative new tile before the hold. An existing backend Escape action also lacked a HUD entry; expose its availability from the action catalog without creating new escape rules.

The bandit arena is the undercroft, not the grain store (which contains the dogs). Bind outcome art to the authored encounter and location rather than relying on room names from memory.

Full-viewport cover art put Kessel's departure behind the exploration sidebar. Reserve the picture area between portraits and sidebar and use contain sizing; the complete illustration is now visible at both checked desktop sizes. Wait for image decoding or canvas readiness before screenshots: a heading appearing alone can precede the actual scene.

The bundled Python runtime works with the existing venv packages via PYTHONPATH when the venv launcher cannot start. Pytest's default OS temp tree may be inaccessible; use a verified absolute disposable directory under repo `tmp`. QA services copy frontend sources/assets at launch, so a final restart is necessary before judging new output.

The final combined commit check exposed a random lethal critical in the ranged-spell Dodge test. The roll correctly had Disadvantage, but its log reason was reconstructed after damage removed the defeated target's Dodge. Capture reasons before resolution and cover both a miss and a lethal critical with scripted rolls. This changes log context only, not attack resolution.
