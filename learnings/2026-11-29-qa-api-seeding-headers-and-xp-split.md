# Seeding an isolated QA session through the API: headers and XP split

**Date:** 29 November 2026
**Affected:** ad-hoc Playwright drivers against `scripts/qa.py --serve`

## Symptom
A driver that created characters and started an adventure with `fetch` from the page failed in turn with
`A request identifier is required.` (400), `The engine restarted…` (409), a 422 on `/game/action`, and
`This character is not ready to level up.` for a level-3 Barbarian.

## Root cause
1. `session_runtime.py` treats every non-GET as a mutation: it needs `X-Game-Session`, `X-Request-Id`,
   `X-Game-Incarnation` and `If-Match` (the current state revision). The incarnation/revision come back as
   response headers from `GET /game/state` and every later response.
2. `/game/action` takes `{"action": {...}}`, not the bare action.
3. `/_qa/fighter/xp` awards 2700 XP once to the **party**, split evenly (`WorldSession._award`). Four
   heroes get 675 each (level 2); level 3 needs 900, so use at most three heroes.

## Fix
Mirror `map-visualizer/lib/sessionTransport.ts`: read incarnation/revision from a first `GET /game/state`,
send them on each mutation with a fresh `X-Request-Id`, and update both from every response. Wrap actions
in `action`. Use a three-hero party when one hero must reach level 3 through the fighter XP seed.
