# Encoded `?check=` parser (same as adventure aliases)

Date: 2026-08-29

## Player report

`?check=sacred_flame` worked. `?check%3Dsacred_flame` (Chrome/Next leaving `=` inside the query **key**) did not map to `sacred_flame_demo=1` and fell through to default sandbox.

## Root cause

`URLSearchParams` treats `check%3Dsacred_flame` as a key named `check=sacred_flame` with an empty value. `params.get("check")` is null. The mill path already had this bug (`?adventure%3Ddrowned_mill`) and fixed it in `adventureIdFromSearch` / `queryValuesFromSearch`.

## Fix

Share `queryValuesFromSearch` for both `adventure` and `check`. Accept:

- `?check=sacred_flame`
- `?check%3Dsacred_flame`
- extra leading `=` (`?check=%3Dsacred_flame`, `?check%3Dsacred_flame=`)
- hyphen/case (`Sacred-Flame` → `sacred_flame`)

Then POST `/game/init?{id}_demo=1`. Tests: `map-visualizer/lib/api.test.ts`. Do not treat this as a kit-mechanics bug.

## Still not this slice

Parser Part 1→2, character creator, remaining class kits.
