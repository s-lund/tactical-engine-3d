# Character creator TypeScript check

The full frontend check reproduced TS18048 at the expertise selection cap: `klass.expertise_count` is optional, and TypeScript does not preserve the mutable property narrowing inside the skill-list callback.

Capture the selected class's value in the render-local `expertiseCount` constant. Use the same constant for the existing truthiness guard, displayed count, and cap comparison. This preserves rendering and selection behavior while allowing narrowing into the callback, without assertions or weaker types.

Validation from `map-visualizer/`:

- `node_modules/.bin/tsc.cmd --noEmit --incremental false` passed (complete project, without cached results).
- `node_modules/.bin/eslint.cmd components/CharacterCreator.tsx` passed.

No player-visible behavior or styling changed, so no browser visual check was required for this type-narrowing fix. Full frontend lint remains the next separate roadmap item.
